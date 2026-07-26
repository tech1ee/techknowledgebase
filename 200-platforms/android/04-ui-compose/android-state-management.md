---
title: "Управление состоянием в Android"
created: 2025-01-15
modified: 2026-02-13
type: deep-dive
status: published
cs-foundations: [state-machine, reactive-streams, single-source-of-truth, event-sourcing]
tags:
  - topic/android
  - topic/state-management
  - topic/kotlin
  - type/deep-dive
  - level/intermediate
related:
  - "[[android-viewmodel-internals]]"
  - "[[android-architecture-patterns]]"
  - "[[android-coroutines-mistakes]]"
  - "[[kotlin-flow]]"
prerequisites:
  - "[[android-overview]]"
  - "[[android-activity-lifecycle]]"
  - "[[android-architecture-patterns]]"
reading_time: 51
difficulty: 6
---

# Android State Management: StateFlow, SharedFlow, Channel и Compose State

> Как правильно управлять состоянием UI: StateFlow для состояния, Channel для событий

---

## Теоретические основы

> **State management** — задача управления **mutable state** в интерактивной системе. Формально: определение множества допустимых состояний S, множества событий E и функции переходов `δ: S × E → S` — это конечный автомат (Hopcroft/Ullman, 1979). Каждый UI-экран может быть формализован как FSM с состояниями (Loading, Content, Error) и переходами (Load → Success/Failure).

Эволюция state management в Android отражает переход от **mutable shared state** (прямые мутации View) к **unidirectional data flow** (однонаправленный поток данных):

| Поколение | Паттерн | Модель | Проблема, которую решает |
|-----------|---------|--------|--------------------------|
| I (2008) | Прямые мутации View | `textView.text = data` | — |
| II (2017) | LiveData + ViewModel | Observer pattern (GoF) | Configuration change survival |
| III (2021) | StateFlow + Compose | Reactive streams (Meijer, 2012) | Lifecycle-aware, thread-safe |
| IV (2024) | MVI / Circuit / Molecule | Event Sourcing (Fowler, 2005) | Predictable state transitions |

> **Unidirectional Data Flow (UDF)** — архитектурный принцип, при котором данные движутся в одном направлении: `UI → Event → Reducer → State → UI`. Формализован в архитектуре Flux (Facebook, 2014) и вдохновлён **Elm Architecture** (Czaplicki, 2012): `Model → Update → View` — чистый функциональный цикл без побочных эффектов.

**StateFlow** реализует паттерн **Conflated BroadcastChannel** из реактивного программирования: горячий поток с семантикой «последнее значение» (replay = 1) и **structural equality** для дедупликации. Это формализация **Observable** из Reactive Extensions (Meijer, 2012), адаптированная для Kotlin корутин.

Проблема **one-time events** (навигация, toast) vs **persistent state** (данные экрана) восходит к различию между **commands** и **queries** в CQRS (Fowler, 2011): state — это query (идемпотентное чтение), event — это command (одноразовое действие). `StateFlow` моделирует query (replay последнего значения), `Channel` моделирует command (FIFO, доставка ровно одному потребителю).

**SavedStateHandle** решает проблему **persistence boundary** — различие между process memory (ViewModel, RAM) и persistent storage (Bundle, disk). Это реализация паттерна **Memento** (Gamma et al., 1994): состояние сериализуется для восстановления после process death, сохраняя инкапсуляцию ViewModel.

---

## Зачем это нужно

**Проблема:** Android UI имеет сложный lifecycle. Данные должны:
- Переживать rotation (configuration change)
- Не теряться при уходе в background
- Корректно обрабатывать one-time events (toast, navigation)
- Не вызывать memory leaks

**Типичные ошибки без понимания state management:**
- **Toast показывается повторно** после rotation — event хранился в StateFlow
- **Утечка памяти** — observe LiveData в ViewModel
- **Потеря events** — SharedFlow(replay=0) без активного collector
- **Race conditions** — несколько источников изменяют state одновременно

**Решение:** Разделение State и Events:
- **State (StateFlow)** — текущее состояние UI, replay=1, новый подписчик получает последнее значение
- **Events (Channel)** — one-time действия (toast, navigation), каждый collector получает своё

**Результат:** Предсказуемое поведение UI, корректная работа с lifecycle, отсутствие дублирования событий.

### Актуальность 2024-2025

| Год | Рекомендация Google | Статус |
|-----|---------------------|--------|
| 2019 | LiveData | Устарело |
| 2021 | StateFlow + Flow | Текущий стандарт |
| 2024 | StateFlow + SavedStateHandle + Compose | Best Practice |
| 2025 | Molecule + Circuit (эксперименты) | Новые подходы |

**Ключевые изменения:**
- **collectAsStateWithLifecycle()** — стандарт для Compose (добавлен в lifecycle-runtime-compose)
- **SavedStateHandle** — обязателен для выживания process death
- **repeatOnLifecycle** — правильный способ collect в Fragment/Activity
- **MutableStateFlow.update{}** — атомарные обновления (вместо .value =)

---

## Терминология

| Термин | Определение |
|--------|-------------|
| **State** | Текущее состояние UI, долгоживущее |
| **Event** | Одноразовое действие (toast, navigation) |
| **StateFlow** | Hot Flow с текущим значением (replay = 1) |
| **SharedFlow** | Configurable hot Flow (любой replay) |
| **Channel** | Для one-time events (каждый collector получает своё) |
| **LiveData** | Устаревший Android-specific observable |
| **State Hoisting** | Подъём состояния вверх в Compose |
| **UDF** | Unidirectional Data Flow — данные в одном направлении |
| **Side Effect** | Действие, выходящее за пределы Composition |

---

## State vs Events: Ключевое отличие

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      STATE VS EVENTS                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  STATE (состояние)                    EVENTS (одноразовые события)         │
│  ─────────────────                    ────────────────────────────         │
│                                                                             │
│  • Текущее значение                   • Происходит один раз                │
│  • Можно прочитать в любой момент     • Пропущенное = потерянное           │
│  • Новый collector получает           • Новый collector НЕ получает        │
│    последнее значение                   старые события                     │
│  • Сохраняется при rotation           • НЕ должно повторяться              │
│                                                                             │
│  Примеры State:                       Примеры Events:                      │
│  ┌────────────────────────┐           ┌────────────────────────┐           │
│  │ • isLoading: Boolean   │           │ • ShowToast(message)   │           │
│  │ • users: List<User>    │           │ • NavigateTo(screen)   │           │
│  │ • searchQuery: String  │           │ • ShowDialog()         │           │
│  │ • selectedTab: Int     │           │ • HideKeyboard()       │           │
│  │ • error: String?       │           │ • PlaySound()          │           │
│  └────────────────────────┘           └────────────────────────┘           │
│                                                                             │
│  Используйте:                         Используйте:                         │
│  StateFlow                            Channel или SharedFlow(replay=0)     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Проблема Events как State

```kotlin
// ❌ ПЛОХО: Event как State
data class UiState(
    val users: List<User> = emptyList(),
    val showToast: String? = null  // ❌ Это event, не state!
)

class BadViewModel : ViewModel() {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state.asStateFlow()

    fun deleteUser(userId: Long) {
        viewModelScope.launch {
            repository.deleteUser(userId)
            _state.update { it.copy(showToast = "User deleted") }

            // Проблема 1: Как сбросить?
            delay(100)
            _state.update { it.copy(showToast = null) }
            // Проблема 2: Race condition при быстрых кликах
        }
    }
}

@Composable
fun UsersScreen(viewModel: BadViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()

    // Проблема 3: Toast показывается снова при rotation
    state.showToast?.let { message ->
        Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
    }
}
```

```kotlin
// ✅ ХОРОШО: Events через Channel
sealed class UiEvent {
    data class ShowToast(val message: String) : UiEvent()
    data class NavigateTo(val route: String) : UiEvent()
}

class GoodViewModel : ViewModel() {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state.asStateFlow()

    private val _events = Channel<UiEvent>()
    val events: Flow<UiEvent> = _events.receiveAsFlow()

    fun deleteUser(userId: Long) {
        viewModelScope.launch {
            repository.deleteUser(userId)
            _events.send(UiEvent.ShowToast("User deleted"))
            // Не нужно сбрасывать, Channel сам удаляет после receive
        }
    }
}

@Composable
fun UsersScreen(viewModel: GoodViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val context = LocalContext.current

    // Обработка events — не повторяется при rotation
    LaunchedEffect(Unit) {
        viewModel.events.collect { event ->
            when (event) {
                is UiEvent.ShowToast -> {
                    Toast.makeText(context, event.message, Toast.LENGTH_SHORT).show()
                }
                is UiEvent.NavigateTo -> {
                    // Navigate
                }
            }
        }
    }
}
```

---

## StateFlow vs SharedFlow vs Channel

### Сравнение

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                  STATEFLOW VS SHAREDFLOW VS CHANNEL                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                     StateFlow       SharedFlow       Channel                │
│  ────────────────────────────────────────────────────────────────────────  │
│  Hot/Cold           Hot             Hot              Hot                   │
│                                                                             │
│  Имеет текущее      ✅ Да           Зависит от      ❌ Нет                 │
│  значение           (.value)        replay                                 │
│                                                                             │
│  Replay             1 (всегда)      Настраивается    0                     │
│  (для новых                         (0, 1, N)                              │
│  collectors)                                                                │
│                                                                             │
│  Множественные      Все получают    Все получают    Каждый получает       │
│  collectors         одинаково       одинаково        своё (fan-out)        │
│                                                                             │
│  Conflation         Да (только      Настраивается   Нет                   │
│  (пропуск старых)   последнее)      (onBufferOverflow)                    │
│                                                                             │
│  Null значения      ❌ Нет           ✅ Да            ✅ Да                  │
│                                                                             │
│  Использование      UI State        Hot events,      One-time events      │
│                                     broadcast                              │
│                                                                             │
│  Пример             isLoading,      Location         ShowToast,           │
│                     users           updates          Navigate             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### StateFlow

```kotlin
// StateFlow — для UI State
class UsersViewModel : ViewModel() {

    // Создание
    private val _uiState = MutableStateFlow(UsersUiState())
    val uiState: StateFlow<UsersUiState> = _uiState.asStateFlow()

    // Обновление через update (atomic)
    fun setLoading(isLoading: Boolean) {
        _uiState.update { currentState ->
            currentState.copy(isLoading = isLoading)
        }
    }

    // Или через value (не atomic)
    fun setLoadingUnsafe(isLoading: Boolean) {
        _uiState.value = _uiState.value.copy(isLoading = isLoading)
        // ⚠️ Race condition если несколько coroutines обновляют
    }

    // Получение текущего значения
    fun getCurrentUsers(): List<User> {
        return _uiState.value.users
    }
}

// Collect в Compose
@Composable
fun UsersScreen(viewModel: UsersViewModel) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()

    // uiState автоматически обновляется
    if (uiState.isLoading) {
        LoadingIndicator()
    }
}

// Collect в Activity/Fragment
class UsersFragment : Fragment() {
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.uiState.collect { state ->
                    // Update UI
                }
            }
        }
    }
}
```

### SharedFlow

```kotlin
// SharedFlow — для broadcast events
class LocationService {

    // Все collectors получают одинаковые updates
    private val _locationUpdates = MutableSharedFlow<Location>(
        replay = 1,  // Новый collector получает последнее значение
        extraBufferCapacity = 64,
        onBufferOverflow = BufferOverflow.DROP_OLDEST
    )
    val locationUpdates: SharedFlow<Location> = _locationUpdates.asSharedFlow()

    suspend fun emitLocation(location: Location) {
        _locationUpdates.emit(location)
    }
}

// SharedFlow для events (replay = 0)
class AnalyticsManager {

    private val _events = MutableSharedFlow<AnalyticsEvent>(
        replay = 0,  // Пропущенные events потеряны
        extraBufferCapacity = 64,
        onBufferOverflow = BufferOverflow.DROP_OLDEST
    )
    val events: SharedFlow<AnalyticsEvent> = _events.asSharedFlow()

    // Все subscribers получают event
    suspend fun track(event: AnalyticsEvent) {
        _events.emit(event)
    }
}
```

### Channel

```kotlin
// Channel — для one-time events (fan-out)
class UsersViewModel : ViewModel() {

    // Каждый event получает только один collector
    private val _events = Channel<UiEvent>(Channel.BUFFERED)
    val events: Flow<UiEvent> = _events.receiveAsFlow()

    fun showToast(message: String) {
        viewModelScope.launch {
            _events.send(UiEvent.ShowToast(message))
        }
    }

    // Или без suspend (если не нужно ждать)
    fun showToastTrySend(message: String) {
        _events.trySend(UiEvent.ShowToast(message))
    }
}

// Collect events
@Composable
fun UsersScreen(viewModel: UsersViewModel) {
    val context = LocalContext.current

    LaunchedEffect(Unit) {
        viewModel.events.collect { event ->
            when (event) {
                is UiEvent.ShowToast -> {
                    Toast.makeText(context, event.message, Toast.LENGTH_SHORT).show()
                }
            }
        }
    }
}
```

---

## LiveData vs StateFlow

### Почему StateFlow лучше для новых проектов

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     LIVEDATA VS STATEFLOW                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                        LiveData              StateFlow                      │
│  ───────────────────────────────────────────────────────────────────────   │
│  Платформа            Android-only           Kotlin Multiplatform           │
│                                                                             │
│  Null значения        ✅ Да                   ❌ Нет                         │
│                       (может быть null)       (начальное обязательно)       │
│                                                                             │
│  Начальное значение   Опционально             Обязательно                   │
│                                                                             │
│  Трансформации        Transformations.map()   flow operators                │
│                       (ограничены)            (богатый набор)               │
│                                                                             │
│  Combine              MediatorLiveData        combine() operator            │
│                       (boilerplate)           (простой)                     │
│                                                                             │
│  Testing              InstantTaskExecutor     runTest                       │
│                       Rule нужен              (стандартный)                  │
│                                                                             │
│  Lifecycle aware      Автоматически           repeatOnLifecycle             │
│                                               (явно)                        │
│                                                                             │
│  distinctUntilChanged Нет (по умолчанию)      Да (встроен)                  │
│                                                                             │
│  debounce, map, etc.  Нет                     Да (flow operators)           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миграция с LiveData на StateFlow

```kotlin
// LiveData (старый код)
class OldViewModel : ViewModel() {
    private val _users = MutableLiveData<List<User>>()
    val users: LiveData<List<User>> = _users

    private val _isLoading = MutableLiveData<Boolean>()
    val isLoading: LiveData<Boolean> = _isLoading

    fun loadUsers() {
        _isLoading.value = true
        viewModelScope.launch {
            _users.value = repository.getUsers()
            _isLoading.value = false
        }
    }
}

// StateFlow (новый код)
class NewViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(UsersUiState())
    val uiState: StateFlow<UsersUiState> = _uiState.asStateFlow()

    init {
        loadUsers()
    }

    private fun loadUsers() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            val users = repository.getUsers()
            _uiState.update { it.copy(isLoading = false, users = users) }
        }
    }
}

data class UsersUiState(
    val isLoading: Boolean = false,
    val users: List<User> = emptyList()
)

// Observe в Fragment
// LiveData
viewModel.users.observe(viewLifecycleOwner) { users ->
    // Update UI
}

// StateFlow
viewLifecycleOwner.lifecycleScope.launch {
    viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
        viewModel.uiState.collect { state ->
            // Update UI
        }
    }
}

// Compose (одинаково для обоих)
// LiveData
val users by viewModel.users.observeAsState(emptyList())

// StateFlow
val state by viewModel.uiState.collectAsStateWithLifecycle()
```

---

## Compose State Management

### State Hoisting

```kotlin
// State Hoisting — подъём состояния вверх
// Composable становится stateless → легко тестировать и переиспользовать

// ❌ ПЛОХО: State внутри Composable
@Composable
fun BadSearchBar() {
    var query by remember { mutableStateOf("") }  // State внутри

    TextField(
        value = query,
        onValueChange = { query = it }
    )
    // Нельзя контролировать извне
    // Сложно тестировать
}

// ✅ ХОРОШО: State hoisted
@Composable
fun GoodSearchBar(
    query: String,                    // State приходит сверху
    onQueryChange: (String) -> Unit   // Events уходят вверх
) {
    TextField(
        value = query,
        onValueChange = onQueryChange
    )
}

// Использование
@Composable
fun SearchScreen(viewModel: SearchViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()

    GoodSearchBar(
        query = state.query,
        onQueryChange = viewModel::onQueryChange
    )
}
```

### remember vs rememberSaveable

```kotlin
@Composable
fun ExampleScreen() {
    // remember — сохраняет при recomposition
    // Теряется при configuration change!
    var count1 by remember { mutableStateOf(0) }

    // rememberSaveable — сохраняет при configuration change
    // Использует onSaveInstanceState
    var count2 by rememberSaveable { mutableStateOf(0) }

    // Для сложных объектов нужен Saver
    var user by rememberSaveable(stateSaver = UserSaver) {
        mutableStateOf(User.default())
    }

    Column {
        Text("remember: $count1")      // Сбросится при rotation
        Text("rememberSaveable: $count2")  // Сохранится
    }
}

// Custom Saver
val UserSaver = run {
    val idKey = "id"
    val nameKey = "name"

    mapSaver(
        save = { mapOf(idKey to it.id, nameKey to it.name) },
        restore = { User(it[idKey] as Long, it[nameKey] as String) }
    )
}
```

### derivedStateOf

`derivedStateOf` решает одну задачу: **вход меняется часто, выход — редко**. Он не про «дорогое вычисление» — про сокращение частоты уведомлений.

```kotlin
// ✅ ПО НАЗНАЧЕНИЮ: вход — пиксели скролла (каждый кадр), выход — Boolean (редко)
val showScrollToTop by remember {
    derivedStateOf { listState.firstVisibleItemIndex > 0 }
}
```

Читатели `showScrollToTop` рекомпозируются только в момент переключения `false ↔ true`, а не на каждом кадре скролла.

```kotlin
@Composable
fun FilteredList(items: List<Item>, searchQuery: String) {
    // ❌ пересчитывается при каждой рекомпозиции
    val filteredItems = items.filter { it.name.contains(searchQuery) }

    // ❌ РАСПРОСТРАНЁННОЕ ЗАБЛУЖДЕНИЕ: derivedStateOf здесь лишний.
    //    Ключи remember уже инвалидируют кэш при смене items/searchQuery,
    //    а выход меняется ровно так же часто, как вход — экономить нечего.
    //    Остаются только накладные расходы на снапшот-объект.
    val filteredItems by remember(items, searchQuery) {
        derivedStateOf { items.filter { it.name.contains(searchQuery) } }
    }

    // ✅ обычная мемоизация по ключам — то, что здесь нужно
    val filteredItems = remember(items, searchQuery) {
        items.filter { it.name.contains(searchQuery) }
    }

    LazyColumn {
        items(filteredItems) { item -> ItemRow(item) }
    }
}
```

| Инструмент | Когда | Критерий |
|---|---|---|
| `remember(keys)` | Дорогое вычисление, зависящее от известных ключей | Выход меняется так же часто, как вход |
| `derivedStateOf` | Частый сигнал → редкий результат | Вход меняется **чаще**, чем выход |

> ⚠️ Google отдельно документирует, что `derivedStateOf` — самый неправильно применяемый API Compose. Проверка одна: если частота изменения результата равна частоте изменения входа, `derivedStateOf` только добавляет расходы.

### produceState

```kotlin
// Конвертация Flow в Compose State
@Composable
fun UserProfile(userId: Long) {
    // produceState для async операций
    val user by produceState<User?>(initialValue = null, userId) {
        value = repository.getUser(userId)
    }

    // Или через collectAsStateWithLifecycle
    val userFlow = remember(userId) {
        repository.getUserFlow(userId)
    }
    val user by userFlow.collectAsStateWithLifecycle(initialValue = null)

    user?.let { UserCard(it) }
}
```

---

## Side Effects в Compose

### LaunchedEffect

```kotlin
// LaunchedEffect — для coroutines в Compose
@Composable
fun UserScreen(userId: Long) {
    // Запускается когда userId меняется
    LaunchedEffect(userId) {
        // Coroutine отменяется при выходе из composition
        // или когда userId меняется
        viewModel.loadUser(userId)
    }

    // Для one-time setup (Unit не меняется)
    LaunchedEffect(Unit) {
        viewModel.events.collect { event ->
            // Handle events
        }
    }
}
```

### SideEffect и DisposableEffect

```kotlin
// SideEffect — вызывается после каждого successful recomposition
@Composable
fun AnalyticsScreen(screenName: String) {
    SideEffect {
        // Не suspend, выполняется синхронно
        analytics.setCurrentScreen(screenName)
    }
}

// DisposableEffect — с cleanup
@Composable
fun LocationScreen() {
    val context = LocalContext.current

    DisposableEffect(Unit) {
        val locationManager = context.getSystemService<LocationManager>()
        val listener = LocationListener { /* ... */ }

        locationManager.requestLocationUpdates(
            LocationManager.GPS_PROVIDER,
            1000L,
            10f,
            listener
        )

        onDispose {
            // Cleanup при выходе из composition
            locationManager.removeUpdates(listener)
        }
    }
}
```

### rememberCoroutineScope

```kotlin
// Для launch из callbacks (onClick и т.д.)
@Composable
fun ButtonScreen() {
    val scope = rememberCoroutineScope()

    Button(
        onClick = {
            scope.launch {
                // Coroutine привязан к lifecycle Composable
                doSomethingSuspend()
            }
        }
    ) {
        Text("Click me")
    }
}
```

---

## SavedStateHandle и Process Death

### Проблема Process Death

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PROCESS DEATH LIFECYCLE                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Сценарий: Пользователь сворачивает приложение, система убивает процесс    │
│                                                                             │
│  App → Background → System kills process → User returns → App recreated    │
│                                                                             │
│  ЧТО СОХРАНЯЕТСЯ:                                                          │
│  ├── onSaveInstanceState() Bundle ✅                                        │
│  ├── SavedStateHandle ✅                                                    │
│  ├── rememberSaveable ✅                                                    │
│  └── Persistent storage (Room, DataStore) ✅                               │
│                                                                             │
│  ЧТО ТЕРЯЕТСЯ:                                                             │
│  ├── ViewModel data (если не в SavedStateHandle) ❌                         │
│  ├── remember { } ❌                                                        │
│  ├── In-memory cache ❌                                                     │
│  └── StateFlow/LiveData values ❌                                           │
│                                                                             │
│  ВАЖНО: Configuration change (rotation) НЕ убивает ViewModel!              │
│         Process death УБИВАЕТ ViewModel полностью!                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### SavedStateHandle

```kotlin
// SavedStateHandle — интеграция ViewModel с onSaveInstanceState
class SearchViewModel(
    private val savedStateHandle: SavedStateHandle
) : ViewModel() {

    // Способ 1: Делегат (рекомендуется для простых типов)
    var searchQuery: String by savedStateHandle.saveable { "" }

    // Способ 2: StateFlow из SavedStateHandle (2024 best practice)
    private val _searchQuery = savedStateHandle.getStateFlow("query", "")
    val searchQuery: StateFlow<String> = _searchQuery

    fun updateQuery(query: String) {
        savedStateHandle["query"] = query  // Автоматически сохраняется
    }

    // Способ 3: MutableStateFlow с синхронизацией
    private val _uiState = MutableStateFlow(
        savedStateHandle.get<SearchUiState>("state") ?: SearchUiState()
    )
    val uiState: StateFlow<SearchUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            _uiState.collect { state ->
                savedStateHandle["state"] = state  // Сохраняем при каждом изменении
            }
        }
    }
}

// Hilt integration
@HiltViewModel
class HiltSearchViewModel @Inject constructor(
    private val repository: SearchRepository,
    private val savedStateHandle: SavedStateHandle  // Автоматически inject
) : ViewModel() {
    // ...
}
```

### Ограничения SavedStateHandle

```kotlin
// ⚠️ ОГРАНИЧЕНИЯ SavedStateHandle
// Только простые типы и Parcelable/Serializable

// ✅ Поддерживается
savedStateHandle["id"] = 123L                  // Long
savedStateHandle["name"] = "John"              // String
savedStateHandle["items"] = arrayListOf(1, 2)  // ArrayList
savedStateHandle["user"] = userParcelable      // Parcelable

// ❌ НЕ поддерживается напрямую
savedStateHandle["list"] = listOf(1, 2, 3)     // List → конвертировать в ArrayList
savedStateHandle["set"] = setOf("a", "b")      // Set → конвертировать
savedStateHandle["largeData"] = bigBitmap      // Большие данные → в storage

// Лимит Bundle: ~500KB (TransactionTooLargeException)

// Для сложных объектов — Parcelable
@Parcelize
data class SearchUiState(
    val query: String = "",
    val filters: List<Filter> = emptyList()
) : Parcelable
```

### Полный паттерн с Process Death

```kotlin
// Современный подход: StateFlow + SavedStateHandle + Room

@HiltViewModel
class UsersViewModel @Inject constructor(
    private val repository: UserRepository,
    private val savedStateHandle: SavedStateHandle
) : ViewModel() {

    // UI State переживает process death
    private val searchQuery = savedStateHandle.getStateFlow("search", "")
    private val selectedFilter = savedStateHandle.getStateFlow("filter", Filter.ALL)

    // Данные из Room (переживают всё)
    private val usersFlow = repository.getUsersFlow()

    // Combine: reactive UI state
    val uiState: StateFlow<UsersUiState> = combine(
        searchQuery,
        selectedFilter,
        usersFlow
    ) { query, filter, users ->
        UsersUiState(
            searchQuery = query,
            filter = filter,
            users = users
                .filter { it.name.contains(query, ignoreCase = true) }
                .filter { filter.matches(it) },
            isLoading = false
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5000),
        initialValue = UsersUiState(isLoading = true)
    )

    // Actions
    fun onSearchQueryChange(query: String) {
        savedStateHandle["search"] = query
    }

    fun onFilterChange(filter: Filter) {
        savedStateHandle["filter"] = filter
    }
}
```

### Тестирование Process Death

```kotlin
// Как протестировать process death:

// Способ 1: Developer Options → Don't keep activities
// Settings → Developer Options → Don't keep activities ✓

// Способ 2: ADB команда
// adb shell am kill com.example.app

// Способ 3: Android Studio Profiler → Terminate Process

// Способ 4: Программно (для unit tests)
@Test
fun `state survives process death`() = runTest {
    // Given: ViewModel с начальным состоянием
    val savedStateHandle = SavedStateHandle(
        mapOf("query" to "test")
    )
    val viewModel = SearchViewModel(savedStateHandle)

    // When: "Process death" — создаём новый ViewModel с тем же handle
    val newSavedStateHandle = SavedStateHandle(
        savedStateHandle.keys().associateWith { savedStateHandle.get<Any>(it) }
    )
    val restoredViewModel = SearchViewModel(newSavedStateHandle)

    // Then: State восстановлен
    assertEquals("test", restoredViewModel.searchQuery.value)
}
```

---

## Паттерны State Management

### Single State vs Multiple States

```kotlin
// Подход 1: Single UiState (рекомендуется)
data class UsersUiState(
    val isLoading: Boolean = false,
    val users: List<User> = emptyList(),
    val searchQuery: String = "",
    val error: String? = null,
    val selectedUserId: Long? = null
)

class UsersViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(UsersUiState())
    val uiState: StateFlow<UsersUiState> = _uiState.asStateFlow()
}

// Преимущества:
// + Атомарные обновления (всё или ничего)
// + Легко тестировать (один assert)
// + Нет рассинхрона между states

// Недостатки:
// - Большой data class для сложных экранов
// - Частые recomposition всего UI


// Подход 2: Multiple StateFlows
class UsersViewModel : ViewModel() {
    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private val _users = MutableStateFlow<List<User>>(emptyList())
    val users: StateFlow<List<User>> = _users.asStateFlow()

    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error.asStateFlow()
}

// Преимущества:
// + Granular updates (меньше recomposition)
// + Проще для простых экранов

// Недостатки:
// - Возможен рассинхрон (isLoading=false, users=old)
// - Сложнее тестировать
// - Boilerplate
```

### Sealed Class State

```kotlin
// Подход 3: Sealed class для mutually exclusive states
sealed class UsersUiState {
    object Loading : UsersUiState()
    data class Success(val users: List<User>) : UsersUiState()
    data class Error(val message: String) : UsersUiState()
}

class UsersViewModel : ViewModel() {
    private val _uiState = MutableStateFlow<UsersUiState>(UsersUiState.Loading)
    val uiState: StateFlow<UsersUiState> = _uiState.asStateFlow()

    private fun loadUsers() {
        viewModelScope.launch {
            _uiState.value = UsersUiState.Loading

            repository.getUsers()
                .onSuccess { _uiState.value = UsersUiState.Success(it) }
                .onFailure { _uiState.value = UsersUiState.Error(it.message ?: "Error") }
        }
    }
}

@Composable
fun UsersScreen(viewModel: UsersViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()

    when (state) {
        is UsersUiState.Loading -> LoadingIndicator()
        is UsersUiState.Success -> UserList((state as UsersUiState.Success).users)
        is UsersUiState.Error -> ErrorMessage((state as UsersUiState.Error).message)
    }
}

// Преимущества:
// + Явные состояния
// + Exhaustive when (compiler проверяет)
// + Нет impossible states (isLoading=true + error!=null)

// Недостатки:
// - Сложнее для комбинированных состояний
// - Smart cast или is check нужен
```

### Combine для сложных states

```kotlin
class SearchViewModel(
    private val repository: UserRepository
) : ViewModel() {

    private val searchQuery = MutableStateFlow("")
    private val sortOrder = MutableStateFlow(SortOrder.NAME)
    private val filterActive = MutableStateFlow(false)

    // Combine multiple flows
    val uiState: StateFlow<SearchUiState> = combine(
        searchQuery,
        sortOrder,
        filterActive,
        repository.getUsersFlow()
    ) { query, order, active, users ->
        val filtered = users
            .filter { it.name.contains(query, ignoreCase = true) }
            .filter { if (active) it.isActive else true }
            .sortedWith(order.comparator)

        SearchUiState(
            query = query,
            sortOrder = order,
            filterActive = active,
            users = filtered
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5000),
        initialValue = SearchUiState()
    )

    fun onQueryChange(query: String) {
        searchQuery.value = query
    }

    fun onSortOrderChange(order: SortOrder) {
        sortOrder.value = order
    }
}
```

---

## Common Mistakes и Anti-patterns

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    STATE MANAGEMENT ANTI-PATTERNS                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ❌ 1. Mutable collections в State                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  data class UiState(                                                │   │
│  │      val users: MutableList<User> = mutableListOf()  // ❌          │   │
│  │  )                                                                  │   │
│  │                                                                     │   │
│  │  // Проблема: мутация не триггерит recomposition                   │   │
│  │  _state.value.users.add(newUser)  // UI не обновится!              │   │
│  │                                                                     │   │
│  │  // ✅ Решение: immutable collections                              │   │
│  │  data class UiState(val users: List<User> = emptyList())           │   │
│  │  _state.update { it.copy(users = it.users + newUser) }             │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ❌ 2. Collect без lifecycle awareness                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  // ❌ Утечка памяти, collect продолжается в background            │   │
│  │  lifecycleScope.launch {                                            │   │
│  │      viewModel.uiState.collect { state ->                           │   │
│  │          updateUI(state)                                            │   │
│  │      }                                                              │   │
│  │  }                                                                  │   │
│  │                                                                     │   │
│  │  // ✅ Правильно                                                   │   │
│  │  lifecycleScope.launch {                                            │   │
│  │      repeatOnLifecycle(Lifecycle.State.STARTED) {                   │   │
│  │          viewModel.uiState.collect { state ->                       │   │
│  │              updateUI(state)                                        │   │
│  │          }                                                          │   │
│  │      }                                                              │   │
│  │  }                                                                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ❌ 3. Event как State                                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  data class UiState(                                                │   │
│  │      val showToast: String? = null,  // ❌ Это event!              │   │
│  │      val navigateTo: String? = null  // ❌ Это event!              │   │
│  │  )                                                                  │   │
│  │                                                                     │   │
│  │  // ✅ Решение: Channel для events                                 │   │
│  │  sealed class UiEvent {                                             │   │
│  │      data class ShowToast(val message: String) : UiEvent()          │   │
│  │  }                                                                  │   │
│  │  private val _events = Channel<UiEvent>()                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ❌ 4. State update не через update/copy                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  // ❌ Race condition                                              │   │
│  │  _state.value = _state.value.copy(isLoading = true)                 │   │
│  │                                                                     │   │
│  │  // ✅ Атомарное обновление                                        │   │
│  │  _state.update { it.copy(isLoading = true) }                        │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ❌ 5. SharedFlow вместо Channel для one-time events                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  // ❌ Если 2 collectors — оба получат toast                       │   │
│  │  private val _events = MutableSharedFlow<UiEvent>()                 │   │
│  │                                                                     │   │
│  │  // ✅ Channel — только один collector получит                     │   │
│  │  private val _events = Channel<UiEvent>()                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Decision Tree: Что использовать

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     DECISION TREE: STATE MANAGEMENT                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Нужно хранить текущее состояние UI?                                       │
│  ├── ДА ─────────────────────────────────────────────────────────┐         │
│  │                                                               │         │
│  │   Нужен null как валидное значение?                          │         │
│  │   ├── ДА → SharedFlow(replay=1) или StateFlow<T?>            │         │
│  │   │                                                           │         │
│  │   └── НЕТ → StateFlow (рекомендуется)                        │         │
│  │                                                               │         │
│  └── НЕТ (это event) ────────────────────────────────────────────┤         │
│                                                                   │         │
│      Несколько collectors должны получить?                        │         │
│      ├── ДА → SharedFlow(replay=0)                               │         │
│      │        (broadcast events, analytics)                      │         │
│      │                                                           │         │
│      └── НЕТ → Channel (рекомендуется для UI events)            │         │
│                (toast, navigation)                               │         │
│                                                                             │
│                                                                             │
│  Для Compose:                                                               │
│  ├── State с ViewModel → collectAsStateWithLifecycle()                     │
│  ├── Local UI state → remember { mutableStateOf() }                        │
│  ├── Survive rotation → rememberSaveable { mutableStateOf() }              │
│  └── Expensive computation → derivedStateOf                                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Мифы и заблуждения

| Миф | Реальность |
|-----|-----------|
| "LiveData устарел" | LiveData всё ещё поддерживается и работает. StateFlow рекомендуется для новых проектов из-за KMP и операторов Flow, но LiveData не deprecated. Миграция не обязательна. |
| "StateFlow заменяет все LiveData use cases" | StateFlow требует начальное значение, что не всегда нужно. Для nullable-by-design используйте `stateIn()` с `SharingStarted.WhileSubscribed()` или оберните в sealed class. |
| "SharedFlow с replay=1 = StateFlow" | **Почти, но не совсем.** StateFlow имеет distinctUntilChanged встроенный, SharedFlow(replay=1) — нет. StateFlow требует initial value, SharedFlow — нет. Семантика разная. |
| "Channel — лучший способ для events" | Channel имеет проблемы: events теряются если collector не активен. Лучше использовать SharedFlow(replay=0) + Lifecycle для one-time events, или Orbit MVI pattern. |
| "ViewModel.viewModelScope достаточно для всего" | viewModelScope cancels при ViewModel.onCleared(). Для операций, которые должны пережить ViewModel (например, запись в БД), используйте ProcessLifecycleOwner или WorkManager. |
| "remember сохраняет между rotations" | `remember` сохраняет только между recompositions. Для rotation/process death используйте `rememberSaveable`. Для ViewModel state — `SavedStateHandle`. |
| "SavedStateHandle переживает process death навсегда" | SavedStateHandle сохраняет только при Activity.onStop(). Если process death произошёл во время активной работы — данные не сохранятся. Критичные данные → persistent storage. |
| "Compose State и ViewModel State — одно и то же" | **Разные уровни.** Compose State (remember) — для UI-only state (scroll position, expanded state). ViewModel State — для business state, переживающего config changes. |
| "MutableStateFlow thread-safe, можно писать из любого потока" | Да, но `update {}` atomicity гарантируется только для одной операции. Для сложных multi-step updates нужна дополнительная синхронизация или Mutex. |
| "collectAsStateWithLifecycle заменяет repeatOnLifecycle" | `collectAsStateWithLifecycle` — для Compose UI. `repeatOnLifecycle` — для View system. В Compose используйте первое, в View/Fragment — второе. |

---

## CS-фундамент

| CS-концепция | Применение в State Management |
|--------------|-------------------------------|
| **Observer pattern** | StateFlow/LiveData — это Observable. Collectors/Observers подписываются и получают updates. Отписка при уничтожении lifecycle owner. |
| **Unidirectional Data Flow** | State flows вниз (ViewModel → UI), Events вверх (UI → ViewModel). Предсказуемость, легче debugging, нет циклов. |
| **Immutability** | State должен быть immutable (`val`, `copy()`). Мутация коллекций не триггерит updates. Новый объект = новое notification. |
| **State Machine** | UI State = finite set of states (Loading, Success, Error). Transitions управляются events. MVI формализует это. |
| **Memoization** | Мемоизация в Compose — это `remember(keys)`: пересчёт при смене ключей. `derivedStateOf` — не мемоизация, а фильтр частоты уведомлений: пересчитывает при каждом изменении зависимости, но будит читателей, только если результат изменился. |
| **Serialization** | SavedStateHandle сериализует state в Bundle (Parcelable/Serializable). Ограничение 1MB. Для больших данных — persistent storage. |
| **Hot vs Cold streams** | StateFlow = Hot (всегда активен, имеет current value). Flow = Cold (выполняется при collect). SharedFlow = Hot multicast. |
| **Backpressure** | StateFlow conflated — только последнее значение. Channel и Flow имеют buffer strategies (SUSPEND, DROP_OLDEST, DROP_LATEST). |
| **Reference equality vs Structural equality** | StateFlow использует `equals()` для distinctUntilChanged. Compose State — reference equality для skipping. Выбор влияет на recomposition. |
| **Publish-Subscribe** | SharedFlow = pub-sub pattern. Один publisher, multiple subscribers. replay определяет сколько событий получат новые subscribers. |

---

## Связь с другими темами

### [[android-viewmodel-internals]]
ViewModel — основной контейнер для UI state в современном Android. Понимание внутреннего устройства ViewModel (ViewModelStore, NonConfigurationInstance, SavedStateHandle) объясняет, почему StateFlow в ViewModel переживает configuration change, но не process death. Без знания ViewModel internals невозможно правильно выбрать между in-memory state и persisted state. Рекомендуется изучить state management первым, затем углубиться в ViewModel internals.

### [[android-architecture-patterns]]
MVVM и MVI паттерны определяют, как state управляется на архитектурном уровне. В MVVM ViewModel экспонирует StateFlow, а View подписывается через collectAsStateWithLifecycle(). В MVI state — единый объект, а изменения происходят через reducer. Понимание архитектурных паттернов даёт контекст для выбора между StateFlow, SharedFlow и Channel. Изучите архитектурные паттерны перед углублением в конкретные механизмы state management.

### [[android-coroutines-mistakes]]
Типичные ошибки при работе с Flow и корутинами напрямую влияют на state management: неправильный scope приводит к утечкам, отсутствие repeatOnLifecycle — к обновлениям невидимого UI, а SharedFlow без replay — к потере событий. Эта заметка документирует конкретные антипаттерны, которые возникают при неправильном использовании инструментов state management. Читайте параллельно с текущей заметкой.

### [[kotlin-flow]]
Flow — реактивный примитив Kotlin, лежащий в основе StateFlow и SharedFlow. Понимание операторов Flow (map, combine, flatMapLatest), горячих и холодных потоков, а также backpressure необходимо для эффективной трансформации и комбинирования state. Без знания Flow API невозможно написать сложную логику state management с несколькими источниками данных. Изучите основы Flow перед StateFlow/SharedFlow.

### [[android-bundle-parcelable]]
Bundle и Parcelable — механизм сохранения state при process death через savedInstanceState. SavedStateHandle в ViewModel использует Bundle под капотом для персистентного хранения. Понимание ограничений Bundle (размер ~500KB, только Parcelable/Serializable типы) критично для правильного выбора, какие данные сохранять в SavedStateHandle, а какие перезагружать из сети/БД.

---

## Источники

### Теоретические основы

- **Hopcroft J., Ullman J. (1979). Introduction to Automata Theory.** — Конечные автоматы для моделирования UI state
- **Meijer E. (2012). Your Mouse is a Database.** — Reactive Streams и Observable паттерн
- **Czaplicki E. (2012). Elm: Concurrent FRP for Functional GUIs.** — Elm Architecture (Model-Update-View)
- **Fowler M. (2005). Event Sourcing.** — Основа MVI: state как результат применения событий
- **Gamma E. et al. (1994). Design Patterns.** — Memento (SavedStateHandle), Observer (LiveData/StateFlow)

### Практические руководства

| # | Источник | Тип | Вклад |
|---|----------|-----|-------|
| 1 | [StateFlow and SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow) | Docs | Основы StateFlow vs SharedFlow |
| 2 | [Compose State](https://developer.android.com/jetpack/compose/state) | Docs | State hoisting, remember |
| 3 | [A safer way to collect flows](https://medium.com/androiddevelopers/a-safer-way-to-collect-flows-from-android-uis-23080b1f8bda) | Article | repeatOnLifecycle |
| 4 | [Save UI states](https://developer.android.com/topic/libraries/architecture/saving-states) | Docs | Полный гайд |
| 5 | [Molecule by Cash App](https://github.com/cashapp/molecule) | GitHub | Альтернативный подход 2024 |

- **Moskala M. (2022). Kotlin Coroutines Deep Dive.** — Flow, StateFlow, SharedFlow, structured concurrency
- **Phillips B. et al. (2022). Android Programming: The Big Nerd Ranch Guide.** — ViewModel, LiveData, SavedStateHandle

---

---

## Проверь себя

> [!question]- Почему для UI state рекомендуется StateFlow, а не LiveData в Compose?
> StateFlow: 1) Kotlin-first, работает с корутинами. 2) Всегда имеет начальное значение. 3) Использует structural equality для фильтрации дубликатов. 4) Thread-safe из коробки. LiveData: привязан к lifecycle (не нужен в Compose -- collectAsStateWithLifecycle это делает), Java-centric API, не поддерживает операторы flow.

> [!question]- Сценарий: при повороте экрана показывается Snackbar повторно, хотя событие уже обработано. Как исправить?
> Проблема: событие хранится в StateFlow и при resubscribe после rotation доставляется повторно. Решение: использовать Channel с receiveAsFlow() для one-time events. Channel FIFO -- событие доставляется один раз. Альтернатива: SharedFlow(replay=0) или Event wrapper с consumed flag.

> [!question]- Почему MVI предпочтительнее MVVM для сложных экранов?
> MVI: single state object, unidirectional data flow (Intent -> Reducer -> State -> UI). Преимущества для сложных экранов: 1) Все состояние в одном месте -- проще debug. 2) State transitions предсказуемы (pure reducer). 3) Time-travel debugging возможен. 4) Легче тестировать. Недостаток: больше boilerplate для простых экранов.


---

## Ключевые карточки

Чем StateFlow отличается от SharedFlow?
?
StateFlow: всегда имеет значение (replay=1), conflated (новое заменяет старое), structural equality. SharedFlow: настраиваемый replay, extraBufferCapacity, onBufferOverflow. StateFlow для state, SharedFlow для events.

Что такое collectAsStateWithLifecycle()?
?
Extension для безопасного сбора Flow в Compose. Привязан к lifecycle: собирает когда UI видим (STARTED+), останавливает когда невидим. Экономит ресурсы. Заменяет collectAsState() + repeatOnLifecycle.

Что такое UDF (Unidirectional Data Flow)?
?
Паттерн: данные текут в одном направлении. UI -> Event -> ViewModel -> State -> UI. Упрощает отладку: всегда понятно откуда пришло состояние. Основа MVI и Compose state management.

Как организовать UI State в ViewModel?
?
Один sealed interface/data class для всего состояния экрана. StateFlow<ScreenState> в ViewModel. UI подписывается через collectAsStateWithLifecycle(). Events через sealed class + Channel или SharedFlow.

Что такое derived state в Compose?
?
derivedStateOf {} -- превращает часто меняющийся сигнал в редко меняющийся результат: читатели рекомпозируются, только если результат реально изменился. Применяется, когда вход меняется ЧАЩЕ выхода. Пример: derivedStateOf { listState.firstVisibleItemIndex > 0 } — пиксели скролла на входе, Boolean на выходе. Для дорогих вычислений с той же частотой изменения нужен remember(keys), а не derivedStateOf.


---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Следующий шаг | [[android-viewmodel-internals]] | Как ViewModel хранит state через config changes |
| Углубиться | [[android-compose-internals]] | Snapshot System -- основа state в Compose |
| Смежная тема | [[ios-state-management]] | State management в SwiftUI и iOS |
| Обзор | [[android-overview]] | Вернуться к карте раздела |


*Проверено: 2026-01-09 | Обновлено с Мифами и CS-фундаментом*
