---
title: "Kotlin Flow on Android: From Data Source to Screen"
aliases:
  - Android Flow Guide
created: 2026-02-14
modified: 2026-11-07
type: deep-dive
status: published
confidence: high
tags:
  - topic/android
  - topic/kotlin
  - type/deep-dive
  - level/intermediate
related:
  - "[[kotlin-flow]]"
  - "[[android-coroutines-guide]]"
  - "[[android-state-management]]"
  - "[[android-room-deep-dive]]"
  - "[[android-datastore-guide]]"
  - "[[android-async-testing]]"
prerequisites:
  - "[[kotlin-flow]]"
  - "[[android-coroutines-guide]]"
reading_time: 35
difficulty: 6
---

# Kotlin `Flow` on Android: From Data Source to Screen

A database query changes, a user types into search, or a connectivity callback arrives. In each case, the application needs to move values through several layers without tying storage to a screen, doing blocking work on the main thread, or delivering stale results after the user has moved on. Kotlin `Flow` gives Kotlin code a composable representation for values that arrive over time. It does not decide who owns the work, whether every value matters, or how long collection should continue. Those decisions remain architectural responsibilities.

This guide follows a value from a data source through a repository and a `ViewModel` to a lifecycle-aware UI collector. It explains where a cold `Flow` is useful, when `StateFlow` or `SharedFlow` changes the contract, how dispatchers and lifecycle scopes affect work, and how to test the result. The central principle is simple: **make the data and lifetime contract explicit before choosing an operator.** A stream of durable state, a transient user effect, and a sensor measurement are different products even when all three can be represented as `Flow<T>`.

> **Scope and freshness.** The Android and Kotlin API claims in this guide were checked against first-party documentation on 2026-11-07. Library behavior and suggested patterns can evolve; verify dependency versions and platform constraints for the app you are shipping. The examples illustrate boundaries and contracts. Android-specific snippets need the named Android APIs and permissions, while the executable contract tests linked in the audit exercise only the coroutine/`Flow` semantics stated here.

## Learning path

After this chapter, you should be able to:

1. distinguish cold flows, hot flows, state, and event delivery;
2. expose database and settings observations without leaking Android details upward;
3. `combine` and transform streams while preserving loading and error states;
4. select a sharing policy from the actual owner and subscriber lifetime;
5. `collect` in Compose or a View only while the screen should observe;
6. adapt callback APIs with cleanup and a deliberate `buffer` policy; and
7. test emissions, cancellation, time, and sharing without relying on wall-clock sleeps.

If `flow`, suspend, `CoroutineScope`, and `StateFlow` are unfamiliar, begin with [[kotlin-flow]] and [[android-coroutines-guide]]. This article concentrates on Android architecture and operational semantics rather than cataloging every `Flow` operator.

## Start with the contract

Before selecting an API, ask four questions.

| Question | Example answer | Design consequence |
|---|---|---|
| Is this a snapshot, a stream, or a command? | “Show the latest rows” is state; “save this row” is a command. | Use an observable read for state and a suspending function for a one-time operation. |
| Who owns the work? | A screen model owns screen state; a repository may expose durable data; `WorkManager` owns deferrable persistent work. | Put the coroutine scope at the narrowest owner that matches the required lifetime. |
| Can intermediate values be dropped? | A search field usually needs the latest query; an audit record may need every accepted event. | Choose cancellation, conflation, buffering, or durable storage deliberately. |
| What should a new observer see? | A recreated screen needs current UI state; a snackbar effect may not be replayed. | Choose `StateFlow`, a configured `SharedFlow`, or explicit persisted state based on semantics. |

A suspend function is not automatically a background function. A `Flow` is not automatically shared, lifecycle-aware, or buffered. `StateFlow` does not persist through process death. `viewModelScope` is structured and lifecycle-bound, but it does not make a non-idempotent retry safe. A correct design names these limits instead of relying on an operator's name to imply a guarantee.

~~~mermaid
flowchart LR
    SOURCE[Room, settings, network, callback] --> REPO[Repository: source of truth and policy]
    REPO --> DOMAIN[Optional domain transformation]
    DOMAIN --> VM[ViewModel: screen state]
    VM --> SCREEN[Lifecycle-aware UI collector]
    SCREEN --> ACTION[User action]
    ACTION --> VM
    VM --> COMMAND[Repository command]
    COMMAND --> REPO
~~~

The arrows upward carry observations or derived state; the user-intent path travels back down as an explicit action. A repository is not merely a pass-through wrapper: it is a useful place to define the source of truth, transform storage models, and coordinate cache and network policy. A domain use case is valuable when it names reusable business behavior, not because every `map` needs another class. Android's architecture guidance describes these as choices to apply consistently, not mandatory layers for every app.[^1]

## The model `Flow` gives you

A normal `Flow<T>` describes a computation that can `emit` values and complete or fail. Most flows are cold: the body starts when a terminal operator collects it, and a second collection starts another execution. `Flow` operators are sequential by default, unless an operator explicitly introduces concurrency or a channel boundary. This makes a chain readable, but the phrase “`flow` of values” alone does not tell a caller whether collection repeats work.[^2]

~~~kotlin
val latestTasks: Flow<List<Task>> = dao.observeTasks()
    .map { rows -> rows.map(TaskEntity::toDomain) }
    .distinctUntilChanged()
~~~

If two independent consumers `collect` this cold value, each collection may run the DAO observation and mapping again. That may be entirely correct; it is not automatically a bug. Share the work only if the consumers should observe the same running upstream and the sharing scope is a suitable owner.

`StateFlow<T>` is a hot state holder with a current value. New collectors observe the latest value, and equal values according to Any.equals are conflated rather than emitted again. A collector may skip intermediate updates if a newer state arrives before it processes the old one; that is appropriate for state snapshots, not for a record of every event. `SharedFlow<T>` is a configurable hot broadcast stream with replay and `buffer` settings. With the default replay = 0, an emission is not retained for a future subscriber. A channel instead represents communication through a queue with one receiver taking each element; that is not the same as a durable, acknowledged delivery system.[^3]

| Type | What a new collector can expect | Common use | Important limit |
|---|---|---|---|
| Cold `Flow<T>` | Runs the `flow` for that collection. | Observe or calculate data for one consumer. | Multiple collectors can duplicate upstream work. |
| `StateFlow<T>` | Immediately sees current state, then later state changes. | UI state and in-process current values. | Equality conflation drops intermediate states; it is not durable storage. |
| `SharedFlow<T>` | Sees replayed values, if any, plus future emissions. | Broadcast when replay/`buffer` behavior is intentional. | replay = 0 does not queue for a collector that is absent. |
| `Channel<T>` | One receiver consumes each queued element. | Internal coroutine communication with a single-consumer contract. | Buffer and process lifetime are finite; no automatic persistence or acknowledgement. |

`Flow` and the Reactive Streams specification solve related but distinct problems. Reactive Streams defines a protocol with explicit downstream demand (request(n)) and cancellation. Kotlin `Flow`'s ordinary `emit` suspends and is sequential by default; operators such as `buffer`, `conflate`, `collectLatest`, and `flatMapMerge` alter where and how producer and collector work interact. Do not describe suspend as the Reactive Streams request protocol or assume every `Flow` pipeline offers a bounded queue. See [[kotlin-flow]] for the language-level semantics and [[android-rxjava]] for the RxJava comparison.[^2][^4]

### Context and fusion are not magic thread switches

`Flow` preserves context downstream. `flowOn`(context) affects upstream operators that do not establish their own context; operators below it continue in the collector's context. Changing dispatcher can introduce a channel and concurrent upstream/downstream coroutines. Adjacent `buffer`, `flowOn`, channelFlow, and produceIn applications can fuse; multiple adjacent `flowOn` contexts are combined, with earlier context elements taking precedence when keys conflict. Therefore, “the last `flowOn` always wins” is an unsafe rule. Place the boundary where the expensive or blocking upstream operation is defined, and understand that cancellation across a dispatcher boundary can discard an in-flight value.[^5]

~~~kotlin
val models: Flow<Model> = rawRows
    .map(::decode)                         // upstream work
    .flowOn(Dispatchers.Default)           // moves decode upstream
    .map(::toUiModel)                      // remains in collector context
~~~

Prefer a main-safe repository API: a repository that performs blocking I/O should move that operation to an injected dispatcher internally. Do not add `flowOn`(`Dispatchers.IO`) merely because a chain contains a `Flow`; many libraries already provide suspending, non-blocking APIs. Keep CPU-heavy transformations off the main thread when measurement and the operation justify it. This distinction connects `Flow` to [[android-coroutines-guide]] and [[android-coroutines-mistakes]].

## Trace a value through the app

A typical unidirectional path looks like this:

~~~mermaid
sequenceDiagram
    participant DB as Room database
    participant Repo as Repository
    participant VM as ViewModel
    participant UI as Lifecycle-aware screen
    UI->>VM: collect uiState
    VM->>Repo: collect observation
    Repo->>DB: execute observable query
    DB-->>Repo: rows
    Repo-->>VM: domain values
    VM-->>UI: Loading or Content state
    DB-->>Repo: observed table invalidated
    Repo-->>VM: refreshed rows
    VM-->>UI: updated state
~~~

The `first` collection and each later database invalidation are distinct causes of emissions. Collection of a cold `Flow` does not by itself guarantee that a network request has already completed, and a `StateFlow` initial value is not evidence that a database or network has returned data. Model loading, stale data, success, and failure as values when the UI must distinguish them.

### `Room`: observable reads versus one-shot work

`Room` separates one-shot writes, one-shot reads, and observable reads. Kotlin DAO writes and one-shot reads can be suspending functions. Observable reads can return `Flow<T>`. For a query that observes a table, `Room` reruns the query when the observed table is invalidated and emits the result. The invalidation signal is table-oriented, so a write to a row outside the query's `filter` can still trigger a rerun whose result is unchanged. This does not mean `Room` promises an emission for every individual row operation: transaction and invalidation behavior, equality, and result shape matter.[^6]

~~~kotlin
@Dao
interface TaskDao {
    @Query("SELECT * FROM tasks WHERE completed = 0 ORDER BY updated_at DESC")
    fun observeOpenTasks(): Flow<List<TaskEntity>>

    @Query("SELECT * FROM tasks WHERE id = :id")
    suspend fun getTask(id: Long): TaskEntity?

    @Insert
    suspend fun insertTask(task: TaskEntity)

    @Query("UPDATE tasks SET completed = 1 WHERE id = :id")
    suspend fun markCompleted(id: Long)
}
~~~

Use an observable read when callers need to react to later database changes. Use a suspending read when the operation needs one snapshot. A write is a command, not a stream, unless the product explicitly models write progress or repeated outcomes.

If equal query results cause costly mapping or UI work, `distinctUntilChanged`() can suppress equal results downstream. That comparison has a cost of its own, and correctness depends on the entity equality definition. Avoid reflexively adding it to every query. For large tables, prefer a query that returns the needed projection and paging rather than repeatedly materializing a huge list. Paging integrates with `Flow` through `Pager.flow`; see [[android-room-deep-dive]] for storage design and the Paging guide in the official sources below.[^6][^7]

~~~kotlin
class TaskRepository(private val dao: TaskDao) {
    fun observeOpenTasks(): Flow<List<Task>> = dao.observeOpenTasks()
        .distinctUntilChanged()
        .map { entities -> entities.map(TaskEntity::toDomain) }
}
~~~

### `DataStore`: small durable settings, observed as values

`DataStore` exposes its data as a `Flow`; Preferences `DataStore` uses typed keys, while Proto `DataStore` exposes a typed message. Updates are suspending transactions. `DataStore` is intended for small datasets and settings, not relational queries or large collections where a database is more appropriate. Keep key definitions stable and `map` storage values into an app-owned settings model at the repository boundary.[^8]

~~~kotlin
private val DARK_MODE = booleanPreferencesKey("dark_mode")
private val FONT_SIZE = intPreferencesKey("font_size")

data class AppSettings(val darkMode: Boolean, val fontSize: Int)

class SettingsRepository(private val store: DataStore<Preferences>) {
    val settings: Flow<AppSettings> = store.data
        .map { values ->
            AppSettings(
                darkMode = values[DARK_MODE] ?: false,
                fontSize = values[FONT_SIZE] ?: 16,
            )
        }
        .distinctUntilChanged()

    suspend fun setDarkMode(enabled: Boolean) {
        store.edit { values -> values[DARK_MODE] = enabled }
    }
}
~~~

`distinctUntilChanged` here is useful if the mapped settings object is equal after an unrelated preference changes. It is not a persistence guarantee: `DataStore` owns persistence; `Flow` communicates observed values. For transactional relationships, joins, or many records, use `Room` and see [[android-datastore-guide]] and [[android-room-deep-dive]].

### Network APIs: one response or a stream?

Most HTTP calls are one-shot requests. A suspending Retrofit endpoint is normally a clearer contract than wrapping one response in `Flow`. Use a stream for a genuinely long-lived protocol or callback source—such as WebSocket messages or server-sent events—and then specify reconnection, parsing, `buffer`, and cancellation behavior. `callbackFlow` adapts a multi-shot callback; `suspendCancellableCoroutine` is usually the right shape for a single callback result.[^9]

The data layer should not pretend that “latest response” is a durable source of truth. For a screen that must work offline, a common design is: database observation supplies UI data; a refresh command fetches remote changes; the repository validates and writes them transactionally; the observed query then emits the new snapshot. Conflict resolution, freshness metadata, retry, and mutation replay are separate policies, not properties of `Flow`. See [[android-repository-pattern]] and [[android-room-deep-dive]].

### Adapting callbacks safely

`callbackFlow` is cold: its block is invoked for each collection. It is thread-safe for callback sends, uses a channel `buffer`, and the `flow` remains active only while the producer block stays open. `awaitClose` keeps the adapter alive and runs cleanup when collection is cancelled or the channel closes. Returning from the block while the callback is still registered is an error; the API throws to expose this leak risk. Check `trySend`'s result and select the `buffer` policy according to whether every event or only the latest value matters.[^10]

~~~kotlin
fun observeSensor(manager: SensorManager): Flow<FloatArray> = callbackFlow {
    val sensor = manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        ?: run {
            close(IllegalStateException("Accelerometer unavailable"))
            return@callbackFlow
        }

    val listener = object : SensorEventListener {
        override fun onSensorChanged(event: SensorEvent) {
            // Copy the callback-owned array before retaining a sensor snapshot.
            val result = trySend(event.values.copyOf())
            if (result.isFailure && !isClosedForSend) {
                // Choose logging, dropping, or a different buffer policy deliberately.
            }
        }
        override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit
    }

    if (!manager.registerListener(listener, sensor, SensorManager.SENSOR_DELAY_UI)) {
        close(IllegalStateException("Could not register sensor listener"))
        return@callbackFlow
    }

    awaitClose { manager.unregisterListener(listener) }
}.buffer(Channel.CONFLATED)
~~~

The conflated `buffer` above says that a slow UI needs the newest sensor reading, not a backlog of every sample. That is reasonable for a display gauge and wrong for a measurement recorder. An unlimited `buffer` is not a delivery guarantee: if the producer outpaces the consumer, memory can grow without bound. A bounded `buffer` with an explicit overflow strategy is safer when the product can tolerate a known drop policy. `trySendBlocking` may block a callback thread and should not be used casually.

A location adapter follows the same lifecycle pattern, but permissions and service failures are part of the contract. Check runtime permission before registering; do not silence a missing-permission lint warning and call that security. Handle failed registration tasks, remove updates on cancellation, and choose accuracy/frequency with battery and product needs in mind. Each collector of a cold adapter can register another callback, so share it only when multiple consumers genuinely need the same sensor session.[^11]

~~~kotlin
fun observeLocation(
    client: FusedLocationProviderClient,
    request: LocationRequest,
): Flow<Location> = callbackFlow {
    val callback = object : LocationCallback() {
        override fun onLocationResult(result: LocationResult) {
            result.lastLocation?.let { location ->
                trySend(location).onFailure { /* collection ended or buffer policy rejected it */ }
            }
        }
    }
    val registration = client.requestLocationUpdates(request, callback, Looper.getMainLooper())
    registration.addOnFailureListener { close(it) }
    awaitClose { client.removeLocationUpdates(callback) }
}
~~~

This sketch assumes permission was checked and the selected Play services API version provides the shown overload. A production adapter should also define whether to `emit` a cached location before live updates and what a normal service shutdown means. Bluetooth APIs evolve across Android releases; prefer the callback overload supported by the app's compileSdk, account for runtime Bluetooth permissions, copy mutable byte arrays before retaining them, and disable notifications/close the connection at the owner that opened it.[^12]

Connectivity deserves a semantic name. `NET_CAPABILITY_INTERNET` means a network is configured for Internet access; it does not prove a public endpoint can be reached. `NET_CAPABILITY_VALIDATED` is a better system signal that Android validated Internet connectivity, but it still cannot prove that a particular API, DNS name, account, or backend is healthy. Network callbacks can observe multiple networks and capability changes, so modeling a single Boolean isOnline may be too weak for routing decisions. Treat connectivity as a hint to attempt work, then handle the request result.[^13]

## Transform streams without erasing meaning

The domain and presentation layers often transform source values into a smaller model for a screen. The best operator chain says what changed and why; it should not turn an error into a plausible success value merely to keep collection alive.

### Combine sources with an explicit loading state

`combine` emits after each upstream has produced at least one value, then recomputes when any source changes. A `StateFlow` already has a current value; a cold database `flow` or network `flow` may not have emitted yet. If a source is slow, represent that absence rather than pretending a default is confirmed data.[^14]

~~~kotlin
sealed interface DashboardState {
    data object Loading : DashboardState
    data class Content(val tasks: List<Task>, val displayName: String) : DashboardState
    data class Failed(val cause: UiFailure) : DashboardState
}

fun dashboard(
    tasks: Flow<List<Task>>,
    displayName: Flow<String>,
): Flow<DashboardState> = combine(
    tasks.map { value -> Loadable.Ready(value) as Loadable<List<Task>> }
        .onStart { emit(Loadable.Loading) },
    displayName.map { value -> Loadable.Ready(value) as Loadable<String> }
        .onStart { emit(Loadable.Loading) },
) { taskState, nameState ->
    when {
        taskState is Loadable.Ready && nameState is Loadable.Ready ->
            DashboardState.Content(taskState.value, nameState.value)
        else -> DashboardState.Loading
    }
}

sealed interface Loadable<out T> {
    data object Loading : Loadable<Nothing>
    data class Ready<T>(val value: T) : Loadable<T>
}
~~~

This small example treats both sources as one all-or-nothing load. A real screen may show partial content or retain stale data while refreshing; model those choices in the state type instead of adding magic sentinel values. If the transformation becomes hard to read, `combine` related sources into a named model before combining that model with more inputs. That improves type safety and debugging; it does not impose an arbitrary maximum number of flows.

### Search: latest intent wins

A search field is a good use for `debounce` and `flatMapLatest`: wait for a short pause, normalize or ignore blank input, cancel collection of the previous request when a newer query arrives, and retain an explicit error state. Cancellation is cooperative. It stops the previous `Flow` collection, but cannot guarantee that a remote server has undone work already received.

~~~kotlin
sealed interface SearchState {
    data object Empty : SearchState
    data object Loading : SearchState
    data class Results(val items: List<Product>) : SearchState
    data class Failed(val message: String) : SearchState
}

fun search(queries: Flow<String>): Flow<SearchState> = queries
    .map(String::trim)
    .debounce(300)
    .distinctUntilChanged()
    .flatMapLatest { query ->
        if (query.isBlank()) {
            flowOf(SearchState.Empty)
        } else {
            repository.search(query)
                .map<List<Product>, SearchState> { products -> SearchState.Results(products) }
                .onStart { emit(SearchState.Loading) }
                .catch { error ->
                    if (error is CancellationException) throw error
                    emit(SearchState.Failed(error.message ?: "Search failed"))
                }
        }
    }
~~~

`flatMapLatest` cancels the prior inner collection; the `catch` is inside that inner `Flow` so one failed request becomes a failed state without terminating the outer query stream. `catch` is transparent to cancellation and does not `catch` exceptions thrown downstream from the `catch` operator. Do not `map` every error to an empty result: “no matches” and “could not search” mean different things to a user and to telemetry.

### Errors and retries are product behavior

A `Flow` can complete normally, fail, or be cancelled. Handle expected failures at a boundary that can make a meaningful decision—often a repository or use case—and expose a typed outcome. Rethrow `CancellationException`; cancellation is control `flow`, not a network error. `catch` only observes upstream failures. A failure in `collect` { ... } is downstream and must be handled by the collector's owner.

`retryWhen` recollects the upstream after a matching failure. That means upstream side effects can happen again. Retry safe reads or idempotent commands, `filter` for transient failures, cap attempts and delays, use jitter for fleets of clients, and respect server retry hints such as Retry-After where applicable. Never blanket-retry a payment or create operation without an idempotency contract. The `Flow` retry operator does not provide offline persistence or a guaranteed schedule.[^15]

~~~kotlin
fun observeCatalog(): Flow<CatalogState> = flow {
    emit(CatalogState.Loading)
    emit(CatalogState.Content(api.fetchCatalog()))
}.retryWhen { cause, attempt ->
    val transient = cause is IOException
    if (transient && attempt < 3) {
        val base = 500L * (1L shl attempt.toInt())
        delay(base.coerceAtMost(4_000L) + jitterMillis())
        true
    } else {
        false
    }
}.catch { cause ->
    if (cause is CancellationException) throw cause
    emit(CatalogState.Failed(toUiFailure(cause)))
}
~~~

For a polling stream, put the delay after a successful response and keep retry delay separate. A `catch` that emits an empty list can falsely tell the UI that the server returned no items. Preserve the distinction between stale cached data, empty data, and a failed refresh.

### Mutable state: publish snapshots, not live objects

A `StateFlow` is safe to `update` concurrently through `update` { }, but the transformation must be pure: the implementation may evaluate the lambda more than once under contention. Do not log, increment external counters, or perform other side effects inside it. Build a new immutable snapshot so readers cannot mutate data behind the `flow`'s equality check.[^16]

~~~kotlin
data class CartState(val quantities: Map<String, Int> = emptyMap())

private val _cart = MutableStateFlow(CartState())
val cart: StateFlow<CartState> = _cart.asStateFlow()

fun add(productId: String) {
    _cart.update { old ->
        val next = old.quantities.toMutableMap()
        next[productId] = (next[productId] ?: 0) + 1
        CartState(next.toMap())
    }
}
~~~

A mutable `map`.values view is not a snapshot. Publishing it can expose concurrent mutation and may fail to `emit` because the collection compares equal to itself. Kotlin persistent collections are an option for efficient structural sharing, but immutable snapshots with ordinary collections are often sufficient. ConcurrentHashMap makes selected `map` operations thread-safe; it does not make a multi-step read/transform/publish protocol atomic, and it does not make an exposed mutable view immutable. See [[kotlin-coroutines]] for shared-state protection and [[android-compose-performance]] for stability and recomposition.[^16]

## Turn an upstream into screen state

A `ViewModel` is a natural owner for state that belongs to a screen model across configuration recreation. Expose a read-only `StateFlow` and keep the mutable producer private. `stateIn` converts a `Flow` into a shared state holder in a supplied scope; it needs a scope, a start policy, and an initial value. If the upstream can fail, convert expected errors into state before `stateIn`; an uncaught upstream exception is not transformed into a Failed value for collectors.

~~~kotlin
sealed interface TasksUiState {
    data object Loading : TasksUiState
    data class Content(val tasks: List<Task>) : TasksUiState
    data class Failed(val message: String) : TasksUiState
}

class TasksViewModel(repository: TaskRepository) : ViewModel() {
    val uiState: StateFlow<TasksUiState> = repository.observeOpenTasks()
        .map<List<Task>, TasksUiState> { tasks -> TasksUiState.Content(tasks) }
        .onStart { emit(TasksUiState.Loading) }
        .catch { error ->
            if (error is CancellationException) throw error
            emit(TasksUiState.Failed(error.message ?: "Could not load tasks"))
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(stopTimeoutMillis = 5_000),
            initialValue = TasksUiState.Loading,
        )
}
~~~

`WhileSubscribed`(5_000) starts when a subscriber appears and stops upstream after the last subscriber has been absent for five seconds. The timeout is often used to bridge short gaps such as configuration recreation; it is not a universal Android constant and does not mean “stop five seconds after the app backgrounds” in every navigation/lifecycle arrangement. The upstream can remain active while any collector still subscribes. The replayed `StateFlow` value remains available by default even while upstream collection is stopped. Choose Eagerly when work should begin as soon as the sharing scope exists and remain active for that scope; choose Lazily when it should begin at the `first` subscriber and continue thereafter. None is inherently wrong—the owner and resource contract decide.[^17]

A common counterexample is to put `stateIn` inside a getter that constructs a new `flow` every time. Each call creates another sharing coroutine. Declare it once as a property or cache the result. Also remember that `viewModelScope` ends when the `ViewModel` is cleared; it is not process-death persistence. If state must be restored after process recreation, use saved state for suitable small UI inputs and durable storage for durable app data. See [[android-state-management]] and [[android-viewmodel-internals]].

### Sharing work with `shareIn`

Use `shareIn` when several consumers should observe the same cold upstream and duplicate subscriptions are materially undesirable. Its scope defines the maximum lifetime of the shared work; its start policy and replay define subscription behavior. A repository-level `shareIn` backed by an application scope can outlive a screen, but then it can also keep a database listener or network connection alive beyond that screen. Application scope is not automatically better than `viewModelScope`; it is a longer lease with a resource cost.

~~~kotlin
class NotificationsRepository(
    dao: NotificationDao,
    applicationScope: CoroutineScope,
) {
    val unread: StateFlow<List<Notification>> = dao.observeUnread()
        .map { rows -> rows.map(NotificationEntity::toDomain) }
        .stateIn(
            applicationScope,
            SharingStarted.WhileSubscribed(stopTimeoutMillis = 2_000),
            emptyList(),
        )
}
~~~

For UI state, `StateFlow` is usually clearer than a `SharedFlow`(replay = 1) because it requires an initial value and exposes the current value. Share only at the scope where consumers truly overlap. A single `ViewModel` can often derive once and expose a `StateFlow`; across independent consumers, dependency injection should make the scope and singleton lifetime visible. Sharing is not a guarantee that a particular database or HTTP implementation deduplicates all lower-level work.[^3]

## Collect only while the UI should observe

A UI collector often exists only while a screen is visible. Lifecycle-aware collection controls observation and can stop collection when the lifecycle falls below a chosen state. It does not automatically stop work that has another subscriber or runs in an application scope.

### Compose

For state rendered by an Android Compose screen, `collectAsStateWithLifecycle()` is the usual lifecycle-aware bridge from `Flow`/`StateFlow` to Compose State. This lets Compose recompose when a new value arrives and avoids collecting for an inactive lifecycle. `collectAsState()` remains appropriate in contexts without Android lifecycle or when collection should follow composition alone, such as some multiplatform screens. Neither function makes a hot producer durable.[^18][^25]

~~~kotlin
@Composable
fun TasksScreen(viewModel: TasksViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    when (val current = state) {
        TasksUiState.Loading -> LoadingIndicator()
        is TasksUiState.Content -> TaskList(current.tasks)
        is TasksUiState.Failed -> RetryPanel(current.message)
    }
}
~~~

Use `LaunchedEffect(key)` when a coroutine is genuinely owned by a composition instance and should restart when a key changes. Use `rememberCoroutineScope()` for a callback-triggered UI coroutine whose lifetime is that composition. These APIs are not substitutes for a `ViewModel`'s state pipeline or a persistent work scheduler.[^19]

### Views and multiple streams

For a Fragment view, `collect` inside viewLifecycleOwner.`repeatOnLifecycle`. The block is cancelled below the target state and relaunched when the lifecycle becomes active again. This is especially useful for collecting several flows concurrently: `launch` a child coroutine for each stream inside the repeating block.

~~~kotlin
viewLifecycleOwner.lifecycleScope.launch {
    viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
        launch { viewModel.uiState.collect(::render) }
        launch { viewModel.effects.collect(::handleBestEffortEffect) }
    }
}
~~~

`collect` is suspending and normally does not return, so sequentially collecting two never-ending flows inside one block means the second is never reached. `flowWithLifecycle` can be convenient for one stream; with multiple independent streams, `repeatOnLifecycle` makes the child collection and cancellation structure explicit. Older launchWhenStarted APIs suspend their coroutine at lifecycle transitions rather than cancelling and restarting the collection in the same way; suspended upstream work can continue consuming resources. Use the current lifecycle APIs recommended by AndroidX and verify the exact API available in the lifecycle library version you use.[^20]

~~~mermaid
flowchart TD
    STOPPED[Below STARTED] -->|owner reaches STARTED| RUN[Child collectors running]
    RUN -->|owner falls below STARTED: cancel children| STOPPED
    RUN -->|owner is destroyed| DONE[Collection ends permanently]
~~~

## State and one-time effects need different contracts

UI state answers “what should the screen render now?” A one-time effect answers “what should the currently active UI do in response to this outcome?” Android's architecture guidance emphasizes that events which must not be lost across lifecycle changes are often better represented as state and acknowledged by the UI than as fire-and-forget effects. For example, if a successful save must navigate even after rotation, the saved result or destination should be represented so the recreated UI can derive the correct screen. A transient snackbar may be intentionally best-effort.[^21]

A `SharedFlow`(replay = 0) can lose an emission when there is no active collector. A channel can queue within its configured capacity for one receiver while the process and channel owner remain alive, but that does not make it durable, acknowledged, or exactly-once across process death, collector restarts, or retries. Select a mechanism based on the product requirement rather than a blanket “`Channel` is always better” rule.

| Requirement | Suitable direction | Why |
|---|---|---|
| Current screen must render the latest data after recreation | `StateFlow<UiState>` derived from repository state | A new collector receives current in-process state; durable data remains in storage. |
| Best-effort transient message for the currently visible screen | Lifecycle-aware effect stream, with explicit replay/`buffer` choice | Loss while no screen is active may be acceptable. |
| A result must survive rotation and be handled consistently | Encode the result/destination in state, then acknowledge if needed | Recreated UI can still derive what should happen. |
| Work must be retried after process death | Persist a request/command and use an appropriate scheduler or durable queue | An in-memory `Flow`/channel cannot provide this guarantee. |

Avoid a generic event bus where unrelated components publish stringly typed events. It hides ownership, creates accidental global coupling, and makes tests order-dependent. A screen-scoped effect interface can still be useful when its lifetime and best-effort semantics are explicit. For navigation and UI state trade-offs, continue with [[android-state-management]] and [[android-navigation]].

## Patterns that solve recurring problems

### Offline-`first` observation and refresh

The database is the source the UI observes; a refresh is a separate command. This keeps the screen useful while the network is unavailable and makes a successful local write visible through the same query. The repository should define cache freshness, remote error handling, transaction boundaries, and conflict policy. A single refresh() call does not make the system offline-`first` by itself.

~~~kotlin
sealed interface RefreshStatus {
    data object Idle : RefreshStatus
    data object Running : RefreshStatus
    data object Complete : RefreshStatus
    data class Failed(val message: String) : RefreshStatus
}

class TasksViewModel(private val repository: TaskRepository) : ViewModel() {
    val tasks: StateFlow<List<Task>> = repository.observeOpenTasks()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    private val _refresh = MutableStateFlow<RefreshStatus>(RefreshStatus.Idle)
    val refresh: StateFlow<RefreshStatus> = _refresh.asStateFlow()

    fun refresh() = viewModelScope.launch {
        _refresh.value = RefreshStatus.Running
        _refresh.value = try {
            repository.refreshAndPersist()
            RefreshStatus.Complete
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: IOException) {
            RefreshStatus.Failed(error.message ?: "Refresh failed")
        }
    }
}
~~~

The repository's suspending refresh should perform blocking work on an appropriate dispatcher, validate the response, and commit a consistent `update`. If the user can trigger repeated refreshes, decide whether to cancel, queue, coalesce, or reject a second request. Avoid hiding refresh failure by emitting an empty list; the `Room` stream remains the data state while refresh status describes the command outcome.

### Paging large result sets

A manually incremented page integer is easy to teach but omits duplicate requests, concurrent load guards, refresh keys, errors, and dataset changes. For large lists, use Paging 3. A `Pager` exposes `Flow<PagingData<T>>`; `RemoteMediator` can coordinate network fetching with a local database, keeping the database as the UI source of truth. In a `ViewModel`, `cachedIn`(viewModelScope) shares the paging generation within that scope; it is not a general-purpose `Flow` cache.[^7]

~~~kotlin
val pagingData: Flow<PagingData<Task>> = Pager(
    config = PagingConfig(pageSize = 30, enablePlaceholders = false),
    remoteMediator = TasksRemoteMediator(api, database),
    pagingSourceFactory = { database.taskDao().pagingSource() },
).flow.cachedIn(viewModelScope)
~~~

This assumes a `PagingSource` and `RemoteMediator` whose keys, database transaction, and refresh semantics match the backend. See [[android-room-deep-dive]] before implementing a custom paginator.

### Form validation

Validation can be derived from input flows. Keep the raw input as the source state; derive error messages and form eligibility so the UI cannot drift between independently mutated booleans. Do not treat “blank has no error yet” as “valid to submit.” The submit command must validate again at its boundary.

~~~kotlin
val email = MutableStateFlow("")
val password = MutableStateFlow("")
val confirmation = MutableStateFlow("")

val canSubmit: Flow<Boolean> = combine(email, password, confirmation) { e, p, c ->
    e.isNotBlank() && e.contains('@') && p.length >= 12 && p == c
}.distinctUntilChanged()
~~~

For real applications, use a proper email policy and server-side validation. Client validation improves feedback; it is not a security boundary.

### Pull to refresh

A refresh indicator must return to idle on success, failure, and cancellation. State should be updated in a finally block or represented by a request state machine whose transitions include all outcomes. If errors are converted into state, do not also throw them to a global handler unless that double report is intended.

~~~kotlin
fun refresh() = viewModelScope.launch {
    _isRefreshing.value = true
    try {
        repository.refreshAndPersist()
        _refreshError.value = null
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (error: IOException) {
        _refreshError.value = error.message ?: "Refresh failed"
    } finally {
        _isRefreshing.value = false
    }
}
~~~

### Countdown and timers

A loop that subtracts one every second measures scheduler wakeups, not elapsed time. The app may be backgrounded, delayed, or suspended. Store a target instant (or monotonic deadline for an in-process duration), then recompute remaining time from the clock on each tick and when the screen resumes. For a user-visible timer that must survive process death or device restart, persist the deadline and define which clock semantics the product requires. A `Flow` can drive display refreshes; it should not be the sole source of timing truth.

## Failure modes worth recognizing

### Collecting without a lifecycle owner

Launching a permanent collector from an Activity or Fragment can retain a view or continue UI work after the view is gone. For a Fragment, bind the collector to viewLifecycleOwner; for Compose, use lifecycle-aware collection when collection should track screen visibility. The exception is intentional application- or process-scoped observation, whose owner must then clean it up.

### Assuming collection is shared

Two collectors of a cold `Room` or transformation `Flow` can create two subscriptions. Profile the cost and share only if both should observe the same upstream lifetime. Applying `shareIn`(`viewModelScope`, ...) to solve duplicate work is counterproductive if the sharing scope dies before another consumer needs it.

### Moving the wrong work with `flowOn`

Putting `flowOn(Dispatchers.IO)` after a repository call may not make an already-blocking API main-safe if the call happens before the returned `Flow` is collected. Put dispatcher control around the actual blocking operation, commonly inside a suspending repository method with `withContext(ioDispatcher)`. Conversely, adding dispatcher switches to every non-blocking operation adds boundaries without benefit.

### Treating `WhileSubscribed`(5_000) as a universal recipe

It can bridge a brief subscriber gap, but the delay consumes resources and does not define a product lifetime on its own. The scope, number of collectors, screen navigation, replay expiration, and desired freshness all matter. Use Eagerly when always-on sharing is intentional; use Lazily when start-once behavior is intentional; use `WhileSubscribed` when subscriber count should govern upstream work.

### Publishing a mutable object as `StateFlow` state

If the same mutable list is modified in place, equality may say the state is unchanged and a collector may retain a reference that changes behind its back. Publish an immutable snapshot or use a well-defined persistent collection. Also keep `update` { } pure because contention can cause the transform to be re-evaluated.

### Swallowing failures into success-looking defaults

An empty list can mean “there are no records,” “the cache has not loaded,” or “the network failed and we discarded the old data.” Model those states explicitly. This also makes analytics and retry behavior testable.

### Forgetting callback cleanup or result policy

`awaitClose` should unregister exactly the callback registered by that collection. Check failed registration, failed `trySend`, permission and `buffer` conditions. Be clear whether the adapter is cold and creates one listener per collector or shared at a longer-lived owner.

### Treating a channel as a durable event log

Channels and SharedFlows are in-memory communication primitives. They do not survive process death, confirm that a UI effect completed, or guarantee exactly-once delivery through arbitrary failure. Persist a command or represent important outcomes in state when correctness requires recovery.

## Test behavior, not operator names

`Flow` tests are strongest when they assert externally observable contracts: what arrives, in what order, what cancellation stops, whether a retry repeats a safe operation, and whether an adapter unregisters its listener. Use runTest and a shared test scheduler for virtual time. A cold finite `Flow` can be collected directly. A hot state `flow` needs an active collector when its sharing strategy is `WhileSubscribed`; an infinite job belongs in backgroundScope, which is cancelled at the end of the test.[^22]

Android's `Flow` testing guide recommends asserting values rather than relying on implementation details, and notes that a `StateFlow` represents a conflated state holder: a test should not assume it observes every rapid intermediate `update`. Turbine is a popular third-party test library that offers suspending assertions, but it is a dependency, not part of Kotlin or AndroidX.[^23]

~~~kotlin
@Test
fun searchUsesLatestQuery() = runTest {
    val queries = MutableSharedFlow<String>()
    val seen = mutableListOf<String>()
    val job = backgroundScope.launch {
        queries.debounce(300).toList(seen)
    }

    queries.emit("ca")
    advanceTimeBy(250)
    queries.emit("cat")
    advanceTimeBy(299)
    assertTrue(seen.isEmpty())
    advanceTimeBy(1)
    runCurrent()
    assertEquals(listOf("cat"), seen)

    job.cancel()
}
~~~

The test observes the `debounce` contract, not an Android screen. For a `ViewModel` exposing `stateIn`(`WhileSubscribed`(...)), start a collector in the test and drive it with runCurrent()/virtual time. Do not call advanceUntilIdle() on a deliberately infinite stream: the scheduler may never become idle. For testing platform callback adapters, inject a small callback-source interface and assert both emitted values and the cleanup call when collection is cancelled.

A compact JVM contract suite accompanies this chapter. It checks cold recollection, `combine`'s `first` emission requirement, `flatMapLatest` cancellation, and `callbackFlow` cleanup using coroutine test virtual time. It does not claim to test `Room`, Android lifecycle behavior, sensor permissions, rendering, or a real network. Android integration tests should cover those platform boundaries with the corresponding test APIs. See [[android-async-testing]] and [[android-testing]].

## A debugging sequence

When a `Flow`-backed screen is stale, duplicated, or unexpectedly expensive, inspect it in this order:

1. **Find the source.** Is it a `Room` query, `DataStore`, network request, callback, or in-memory state? Is that source cold or hot?
2. **Count collectors.** Does each collector create a listener, query, or request? Is that intentional?
3. **Trace ownership.** Which scope starts and cancels collection? Does a UI lifecycle collector control only observation, or also the producer?
4. **Inspect context boundaries.** Where does blocking or CPU-heavy work actually execute? What does each `flowOn` affect?
5. **Check equality and mutability.** Is a `StateFlow` value immutable? Are equal values intentionally conflated?
6. **Separate data state from command status.** Does a refresh error overwrite cached data or masquerade as empty success?
7. **Check the delivery contract.** Is dropping, replaying, buffering, or cancellation acceptable for this value?
8. **Test the boundary.** Can a fake source prove the sequence and cleanup without a device? Which behavior still requires Android integration testing?

This sequence follows the `flow` from its origin, rather than adding `shareIn`, `flowOn`, or retry operators until the symptoms appear to stop.

## Connections to broader computer science and Android topics

| Concept | Connection | The useful distinction |
|---|---|---|
| Observer pattern | Collectors react to emitted changes. | Observation alone says nothing about lifetime, buffering, or persistence. |
| Producer/consumer | A producer creates values and a collector processes them. | Queue capacity and overflow policy determine whether producers wait, values are dropped, or memory grows. |
| Structured concurrency | A coroutine scope owns child collection. | Scope cancellation is in-process cancellation, not durable job scheduling. |
| Database invalidation | `Room` reruns observable queries when observed tables change. | A table invalidation can cause an unchanged result; query result and invalidation signal are not identical. |
| Unidirectional data `flow` | User intent changes state through a defined owner. | A UI event and the resulting durable state have different replay requirements. |
| Immutability and equality | `StateFlow` suppresses equal current values. | In-place mutation can hide a change; immutable snapshots make comparison meaningful. |
| Functional transformation | `map`, `filter`, `combine` derive values. | Pure transforms are easier to replay and test; side effects need an explicit owner. |
| Backpressure and buffering | Producers and consumers may run at different rates. | `Flow`'s suspending defaults, channels, conflation, and Reactive Streams demand are related but not interchangeable protocols. |

~~~mermaid
flowchart TD
    COLD[Cold Flow: new collection runs upstream] --> SHARE[stateIn or shareIn: scope + start policy]
    SHARE --> STATE[StateFlow: latest equal-distinct state]
    SHARE --> BROADCAST[SharedFlow: replay and buffer configured]
    STATE --> LIFE[UI collector follows lifecycle]
    BROADCAST --> LIFE
    STORE[Room, DataStore, or durable scheduler] -->|"persistence boundary"| RESTORE[State after process recreation]
~~~

This diagram distinguishes in-memory sharing from durable storage. `stateIn` and `shareIn` can share work and cache values while their scope exists; they do not replace `Room`, `DataStore`, or a persistent scheduler. For deeper connections, continue with [[kotlin-flow]], [[android-state-management]], [[android-coroutines-guide]], [[android-room-deep-dive]], [[android-datastore-guide]], [[android-compose]], [[android-navigation]], [[android-room-deep-dive]], and [[android-async-testing]].

## Check your understanding

1. A search request starts for "ca", then the user types "cat". Which part of `flatMapLatest` cancels, and what can it not guarantee about the server?
2. Why can `Room` rerun a filtered query after an `update` that does not change its result? When is `distinctUntilChanged`() useful, and what does its equality comparison cost?
3. What is the difference between `StateFlow` retaining a current in-process value and a database retaining data across process death?
4. When does `WhileSubscribed`(5_000) stop upstream collection? What other subscribers or scope decisions can keep the work alive?
5. Why is `NET_CAPABILITY_INTERNET` not proof that the app's API is reachable?
6. What must a `callbackFlow` adapter do if its callback registration fails, if `trySend` fails, and when collection is cancelled?
7. Give one example where conflation is appropriate and one where dropping intermediate values would corrupt the result.
8. Why can retrying a POST be unsafe even if the `Flow` operator itself works correctly?
9. Which of the following should be represented as screen state, and which may be best-effort: cached task list, refresh spinner, "saved successfully" destination, transient snackbar? Explain the product contract.
10. What does `flowOn(Dispatchers.Default)` move in `source.map(::decode).flowOn(...).map(::toUi)`? What remains in the collector context?

## Key cards

**Cold versus shared**
- **Question:** Why can two collectors repeat a repository `Flow`?
- **Answer:** Most flows are cold; collection starts the upstream for that collector. Use `stateIn` or `shareIn` only when a shared upstream and its scope match the consumer contract.

**State versus event**
- **Question:** Why is `StateFlow` a natural UI state holder?
- **Answer:** A new collector can read current in-process state, and equal updates are conflated. It is not a durable event log, so persist important outcomes separately.

**Lifecycle collection**
- **Question:** What does `repeatOnLifecycle(STARTED)` do?
- **Answer:** It launches the collection block while the owner is at least STARTED, cancels it below that state, and launches it again when active. It does not cancel an independent application-scoped producer.

**Callback adapter**
- **Question:** Why use `awaitClose` in `callbackFlow`?
- **Answer:** It keeps the callback adapter open and provides the cancellation/close point where the registered listener is removed. Pair it with checked sends and an intentional `buffer` policy.

**Search**
- **Question:** What does each operator contribute to `debounce` → `distinctUntilChanged` → `flatMapLatest`?
- **Answer:** Debounce waits for a pause, distinct suppresses repeated queries, and `flatMapLatest` cancels the prior inner collection when a new query arrives. None can undo server-side work already performed.

## Where to go next

- [[kotlin-flow]] — builders, operators, cold/hot semantics, context, buffering, and testing.
- [[android-state-management]] — state, effects, unidirectional `flow`, saved state, and Compose state.
- [[android-coroutines-guide]] — scopes, dispatchers, cancellation, and main-safe APIs.
- [[android-room-deep-dive]] and [[android-datastore-guide]] — persistence contracts and observable reads.
- [[android-async-testing]] and [[android-testing]] — deterministic coroutine tests and Android boundaries.
- [[android-room-deep-dive]] — paged data streams and database/network coordination.
- [[android-background-work]] — work that must outlive a screen and may need persistent scheduling.

## Sources and further reading

The first-party references below support the API and behavior claims in this chapter. The Kotlin and AndroidX dependency versions in an app still determine the exact signatures and annotations available at compile time.

1. Android Developers, [Kotlin flows on Android](https://developer.android.com/kotlin/flow).
2. Android Developers, [`StateFlow` and `SharedFlow`](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow).
3. Kotlin API reference, [`Flow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/).
4. Reactive Streams, [JVM specification](https://github.com/reactive-streams/reactive-streams-jvm).
5. Kotlin API reference, [`flowOn`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/flow-on.html).
6. Android Developers, [Asynchronous DAO queries](https://developer.android.com/training/data-storage/room/async-queries).
7. Android Developers, [Paging 3 overview](https://developer.android.com/topic/libraries/architecture/paging/v3-overview).
8. Android Developers, [`DataStore`](https://developer.android.com/topic/libraries/architecture/datastore).
9. Android Developers, [Use Kotlin coroutines with lifecycle-aware components](https://developer.android.com/topic/libraries/architecture/coroutines).
10. Kotlin API reference, [`callbackFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html).
11. Android Developers, [Request location updates](https://developer.android.com/develop/sensors-and-location/location/request-updates); [Sensors overview](https://developer.android.com/develop/sensors-and-location/sensors/sensors_overview).
12. Android API reference, [BluetoothGattCallback](https://developer.android.com/reference/android/bluetooth/BluetoothGattCallback).
13. Android Developers, [Read network state](https://developer.android.com/develop/connectivity/network-ops/reading-network-state).
14. Android Developers, [UI state production](https://developer.android.com/topic/architecture/ui-layer/state-production).
15. Kotlin API reference, [`Flow` operators](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/).
16. Kotlin API reference, [`MutableStateFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-mutable-state-flow/).
17. Android Developers, [UI state production](https://developer.android.com/topic/architecture/ui-layer/state-production); Kotlin API reference, [`SharingStarted`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-sharing-started/).
18. AndroidX Lifecycle API reference, [`collectAsStateWithLifecycle`](https://developer.android.com/reference/kotlin/androidx/lifecycle/compose/package-summary).
19. Android Developers, [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects).
20. Android Developers, [Lifecycle-aware coroutines in Views](https://developer.android.com/topic/libraries/architecture/views/coroutines-views); AndroidX Lifecycle API reference, [`repeatOnLifecycle`](https://developer.android.com/reference/kotlin/androidx/lifecycle/Lifecycle).
21. Android Developers, [UI events](https://developer.android.com/topic/architecture/ui-layer/events).
22. Kotlin API reference, [runTest](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/kotlinx.coroutines.test/run-test.html).
23. Android Developers, [Testing Kotlin flows](https://developer.android.com/kotlin/flow/test); Cash App, [Turbine](https://github.com/cashapp/turbine). Turbine is a third-party test dependency.
24. Android Developers, [LiveData](https://developer.android.com/topic/libraries/architecture/livedata).
25. Android Developers, [Compose state](https://developer.android.com/develop/ui/compose/state).
26. Android API reference, [SensorEvent](https://developer.android.com/reference/android/hardware/SensorEvent).
27. Android Developers, [Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions).

[^1]: Android's architecture guides describe recommended separation of concerns and data `flow`; the exact layer count is an app design choice. See [Data layer](https://developer.android.com/topic/architecture/data-layer) and [UI layer](https://developer.android.com/topic/architecture/ui-layer).
[^2]: The `Flow` API describes default sequential execution, coldness as the usual behavior, and the hot `SharedFlow` subtype. See the [Kotlin `Flow` API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/).
[^3]: See Android's [`StateFlow` and `SharedFlow` guide](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow) and the [Kotlin `SharedFlow` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/).
[^4]: Reactive Streams defines explicit subscription demand. Its [JVM specification](https://github.com/reactive-streams/reactive-streams-jvm) is separate from Kotlin `Flow`'s suspending emission model.
[^5]: See the Kotlin [`flowOn` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/flow-on.html), including context preservation, dispatcher boundaries, buffering, fusion, and cancellation behavior.
[^6]: Android's [`Room` asynchronous query guide](https://developer.android.com/training/data-storage/room/async-queries) distinguishes observable reads, one-shot reads, and writes.
[^7]: See Android's [Paging 3 overview](https://developer.android.com/topic/libraries/architecture/paging/v3-overview).
[^8]: See the Android [`DataStore` guide](https://developer.android.com/topic/libraries/architecture/datastore), including Preferences and Proto `DataStore`.
[^9]: Android recommends coroutines for Kotlin asynchronous work in its [lifecycle-aware components guide](https://developer.android.com/topic/libraries/architecture/coroutines).
[^10]: The Kotlin [`callbackFlow` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html) defines cold collection, channel buffering, `awaitClose`, and callback cleanup.
[^11]: See Android's [location update guidance](https://developer.android.com/develop/sensors-and-location/location/request-updates), [sensor overview](https://developer.android.com/develop/sensors-and-location/sensors/sensors_overview), and [SensorEvent API reference](https://developer.android.com/reference/android/hardware/SensorEvent).
[^12]: Check the app's target and compile SDK against the Android [BluetoothGattCallback reference](https://developer.android.com/reference/android/bluetooth/BluetoothGattCallback) and [Bluetooth permission guide](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions).
[^13]: See Android's [network state guide](https://developer.android.com/develop/connectivity/network-ops/reading-network-state), which distinguishes INTERNET from validated connectivity.
[^14]: See Android's [UI state production guide](https://developer.android.com/topic/architecture/ui-layer/state-production) and Kotlin's [`combine` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/combine.html).
[^15]: See the Kotlin [`Flow` operator API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/), especially `catch` and `retryWhen` semantics.
[^16]: The `MutableStateFlow`.`update` API documents its atomic `update` operation and notes that the function may be evaluated multiple times under contention: [API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/update.html).
[^17]: See the Android [UI state production guide](https://developer.android.com/topic/architecture/ui-layer/state-production) and the Kotlin [`SharingStarted` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-sharing-started/).
[^18]: See the AndroidX [Lifecycle Compose API reference](https://developer.android.com/reference/kotlin/androidx/lifecycle/compose/package-summary).
[^19]: See Android's [Compose side-effects guide](https://developer.android.com/develop/ui/compose/side-effects).
[^20]: See the Android guides for [lifecycle-aware `Flow` collection in Views](https://developer.android.com/topic/libraries/architecture/views/coroutines-views) and the [`repeatOnLifecycle` API](https://developer.android.com/reference/kotlin/androidx/lifecycle/Lifecycle).
[^21]: Android's [UI events guide](https://developer.android.com/topic/architecture/ui-layer/events) discusses reducing one-off events by modeling outcomes as state where appropriate.
[^22]: The Kotlin [runTest API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/kotlinx.coroutines.test/run-test.html) documents virtual time, single-threaded test execution, and backgroundScope cancellation.
[^23]: See Android's [`Flow` testing guide](https://developer.android.com/kotlin/flow/test) and Cash App's [Turbine repository](https://github.com/cashapp/turbine). Turbine is a third-party test dependency.

[^25]: See Android's [Compose state documentation](https://developer.android.com/develop/ui/compose/state) for the composition-only state bridge and lifecycle-aware collection distinctions.
[^26]: The Android [SensorEvent API](https://developer.android.com/reference/android/hardware/SensorEvent) describes event values and their array-backed payload. Copy data before retaining a callback snapshot.
[^27]: Check runtime permission requirements in Android's [Bluetooth permissions guide](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions) for the app's target SDK and platform version.
