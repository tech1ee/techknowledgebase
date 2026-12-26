---
title: "Kotlin Coroutines on Android: A Practical Guide"
created: 2026-02-14
modified: 2026-11-07
type: deep-dive
status: published
confidence: high
tags:
  - topic/android
  - type/deep-dive
  - level/intermediate
related:
  - "[[kotlin-coroutines]]"
  - "[[android-threading]]"
  - "[[android-coroutines-mistakes]]"
  - "[[android-flow-guide]]"
  - "[[android-viewmodel-internals]]"
prerequisites:
  - "[[kotlin-coroutines]]"
  - "[[android-threading]]"
reading_time: 42
difficulty: 6
---

# Kotlin Coroutines on Android: A Practical Guide

Kotlin coroutines as a language feature and coroutines inside an Android application are related subjects, but they answer different questions. The language-level guide, [[kotlin-coroutines]], explains suspension, jobs, contexts, and structured concurrency. This chapter applies those ideas to Android ownership boundaries: which component owns a task, what happens when a screen stops or is destroyed, how data libraries expose asynchronous work, and how to test the resulting behavior.

A reliable design starts with four questions:

1. **Who owns the work?** A screen model, a visible UI, an application service, or Android's persistent-work scheduler?
2. **What must cancel it?** Leaving a screen, stopping a view, shutting down the process, or an explicit user action?
3. **Where may blocking work execute?** A suspend function is not automatically off the main thread.
4. **How does the result reach the UI?** A one-time value, durable data, or a stream of state?

Those questions are more useful than memorizing a rule such as “always use this scope” or “always switch to IO.”

> **Scope.** This guide covers Android lifecycle scopes, Flow collection, Jetpack integrations, dependency injection, cancellation, UI state, and testing. It does not repeat the language-level treatment in [[kotlin-coroutines]] or the detailed failure catalog in [[android-coroutines-mistakes]]. State delivery is explored further in [[android-state-management]].

## A working mental model

A coroutine is a unit of work with a context and a lifetime. Suspending lets it pause without blocking the thread; a dispatcher determines where coroutine code is resumed. A call to `suspend` does **not** itself move work to a background thread. A suspend function that performs blocking file access on `Dispatchers.Main` can still freeze the UI. The layer that performs blocking work should make that operation main-safe, commonly with `withContext` around the blocking part. This lets callers use the API without needing to know its implementation details. [Android coroutine best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices), [Android coroutine performance guide](https://developer.android.com/kotlin/coroutines/coroutines-adv)

```kotlin
class FileRepository(
    private val ioDispatcher: CoroutineDispatcher,
    private val file: File,
) {
    suspend fun readText(): String = withContext(ioDispatcher) {
        file.readText() // Blocking operation runs away from the main thread.
    }
}
```

By contrast, a library whose suspend API already performs asynchronous work may not need an extra dispatcher switch. Retrofit's suspend adapter, for example, uses its HTTP call machinery; Room's suspend DAO methods are already asynchronous and Room disallows main-thread database access. Avoid wrapping every suspend call in `withContext(Dispatchers.IO)` by habit. Put dispatcher changes at the boundary that knows which work is blocking or CPU-intensive. [Room asynchronous DAO queries](https://developer.android.com/training/data-storage/room/async-queries)

A lifecycle collector has a different lifetime from the ViewModel producer:

```mermaid
flowchart LR
    STARTED[Lifecycle reaches STARTED] -->|start inner collection| COLLECT[Collect UI state]
    COLLECT -->|lifecycle falls below STARTED| CANCEL[Cancel inner collector]
    CANCEL -->|later reaches STARTED again| NEW[Start a fresh collection]
    NEW --> COLLECT
    OWNER[Lifecycle destroyed] -->|cancel parent lifecycleScope| DONE[No more collection]
```

A one-shot action and an observation stream also have different delivery contracts:

```mermaid
flowchart TD
    UI[Screen] -->|one request / one result| ACTION[suspend repository action]
    ACTION -->|result or typed failure| UI
    DB[Database] -->|ongoing snapshots| STREAM[Flow of changes]
    STREAM -->|collect only while visible| STATE[ViewModel state]
    STATE -->|current value| UI
```

A useful ownership picture is:

```mermaid
flowchart TD
    UI[Visible UI] -->|user intent| VM[Screen ViewModel]
    VM -->|viewModelScope| Screen[Screen-bound work and UI state]
    UI -->|repeatOnLifecycle / Compose state collection| VM
    VM -->|repository API| Repo[Repository]
    Repo -->|main-safe suspend / Flow| Data[Room, network, DataStore]
    VM -. explicit handoff for work that may outlive screen .-> App[Injected application scope]
    Android[WorkManager scheduler] -->|persistent, deferrable work| Worker[CoroutineWorker]
```

The arrows indicate responsibility, not a mandatory architecture. A `ViewModel` owns work that is useful while that screen's model remains alive. A lifecycle scope owns UI-specific jobs. A deliberately injected external scope can own short process-bound tasks that must outlive a screen. Work that must be scheduled and retried across process death belongs to a durable mechanism such as WorkManager, subject to its constraints and platform scheduling; an application coroutine scope is not durable storage or a guarantee that the process will remain alive. [Android coroutine best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices), [persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent)

## Choosing a scope by lifetime

| Owner | Ends when | Good fit | Not a promise of |
|---|---|---|---|
| `viewModelScope` | Its `ViewModel` is cleared | Screen state, screen requests, transformations | Surviving process death |
| `lifecycleScope` | Its `Lifecycle` is destroyed | UI work whose owner lifetime is the whole Activity/Fragment lifecycle; parent for restartable collection | Being stopped automatically whenever the UI is not visible |
| `viewLifecycleOwner.lifecycleScope` | A Fragment's view lifecycle is destroyed | Work that touches that view or binding | Surviving `onDestroyView()` |
| `rememberCoroutineScope()` | Its call site leaves the Compose composition | A coroutine launched in response to a UI event, such as showing a snackbar | Owning business state or process-persistent work |
| Injected external scope | The application process ends or its owner cancels it | Explicitly handed-off, process-bound work | Surviving process death or being automatically retried |
| WorkManager | Work completes, is cancelled, or is otherwise stopped by platform policy | Deferrable work that should be scheduled persistently | Exact execution time, immediate execution, or unbounded execution |

Android's `viewModelScope` is cancelled when its ViewModel is cleared. It normally survives a configuration recreation because the same ViewModel can be retained, but it cannot survive process death. `lifecycleScope` is cancelled at `DESTROYED`; it does not automatically stop at `STOPPED`. That distinction explains why a long-running Flow collector should usually be nested in `repeatOnLifecycle`. [Lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines)

### ViewModel work and UI collection

A ViewModel should expose immutable state and launch screen work in its scope. Catch expected failures at the operation that can decide how to recover, and do not turn cancellation into an ordinary error state.

```kotlin
sealed interface ProfileUiState {
    data object Loading : ProfileUiState
    data class Ready(val name: String) : ProfileUiState
    data class Failed(val message: String) : ProfileUiState
}

class ProfileViewModel(
    private val repository: ProfileRepository,
) : ViewModel() {
    private val _uiState = MutableStateFlow<ProfileUiState>(ProfileUiState.Loading)
    val uiState: StateFlow<ProfileUiState> = _uiState.asStateFlow()

    fun load(id: String) {
        viewModelScope.launch {
            _uiState.value = ProfileUiState.Loading
            try {
                _uiState.value = ProfileUiState.Ready(repository.loadName(id))
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: IOException) {
                _uiState.value = ProfileUiState.Failed("Check your connection and retry.")
            }
        }
    }
}
```

The snippet leaves HTTP/domain-specific failures out intentionally: production code should map errors into a domain-appropriate result rather than show arbitrary exception text. A broad `catch (Exception)` can catch `CancellationException`, so cancellation must be rethrown when translating failures. For reusable functions, a typed result may be appropriate, but do not wrap every possible exception in a `Result` just to hide where recovery belongs. See [[android-coroutines-mistakes]] for common cancellation and exception traps.

For Views, launch a parent coroutine in the view lifecycle and restart collection only while the UI is at least `STARTED`:

```kotlin
class ProfileFragment : Fragment(R.layout.profile) {
    private val viewModel: ProfileViewModel by viewModels()

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.uiState.collect(::render)
            }
        }
    }
}
```

Use `viewLifecycleOwner`, not the Fragment's own lifecycle, when the collector touches a Fragment view. A Fragment may remain on the back stack after `onDestroyView`; retaining a collector against the Fragment can outlive its old binding. `repeatOnLifecycle(STARTED)` cancels the inner block below `STARTED` and starts a new one when the lifecycle returns. For multiple independent flows, launch one child collector per flow inside the block. `flowWithLifecycle` is a convenient alternative for one flow. The older `launchWhenStarted` family is deprecated because suspending the coroutine can leave upstream work active; prefer restartable collection. [Lifecycle-aware coroutine APIs](https://developer.android.com/topic/libraries/architecture/coroutines), [LifecycleCoroutineScope reference](https://developer.android.com/reference/kotlin/androidx/lifecycle/LifecycleCoroutineScope)

```kotlin
viewLifecycleOwner.lifecycleScope.launch {
    viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
        launch { viewModel.profile.collect(::renderProfile) }
        launch { viewModel.messages.collect(::renderMessages) }
    }
}
```

A cold Flow may stop doing work when its collector is cancelled, depending on how it is built. A hot `StateFlow` may continue to be updated by its producer; cancelling the UI collector stops that UI subscription, not necessarily the producer. Thus the precise claim is “stop this collection while the UI is stopped,” not “all upstream work always stops.”

### Configuration recreation and process death

Configuration recreation and process death are different events. A ViewModel can survive activity recreation; process memory, jobs, scopes, and ordinary in-memory `StateFlow` values do not survive process death. Saved state is for small UI restoration inputs, not a database. Its size is constrained by the platform transaction budget, so do not assume an arbitrary numeric capacity or put large lists and domain objects into a saved-state bundle. Persist durable app data in Room/DataStore/files and let the screen reload it. Use WorkManager for work that should be rescheduled according to persistent-work policy. “Persistent” means the scheduler can restore the request, not that execution is immediate or absolutely guaranteed under every platform condition. [ViewModel saved state](https://developer.android.com/topic/libraries/architecture/viewmodel-savedstate), [Compose state and saved state](https://developer.android.com/develop/ui/compose/state), [persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent)

| State or work | Activity recreation | Process death | App data cleared/uninstalled |
|---|---:|---:|---:|
| `viewModelScope` coroutine | Usually retained with the ViewModel | No | No |
| `lifecycleScope` coroutine | Old owner is destroyed/cancelled | No | No |
| `StateFlow` in a ViewModel | Retained while that ViewModel is retained | No | No |
| Saved UI inputs | Restored when saved state is available | May be restored for system-initiated recreation | No general durability guarantee |
| Room/DataStore data | Yes | Yes | Usually removed with app data |
| WorkManager request | Yes | Designed for persistent scheduling across process restarts/reboots | Depends on app/system state and platform policy |

The word “usually” matters: configuration behavior depends on how the owner is created and retained, and saved state is only available when Android has saved it. If a search query must be restored, save the query and reconstruct the result from the repository instead of trying to persist the entire result list.

## Jetpack data and networking APIs

The library boundary determines the right asynchronous shape. A one-time read is naturally a `suspend` function; ongoing observation is a `Flow`; UI state is often a `StateFlow` derived within a screen model. These are contracts, not interchangeable syntax.

### Room: snapshot versus observation

Room does not allow database access on the main thread. For Kotlin, one-shot DAO reads and writes use `suspend`; observable queries return `Flow`. Room's Flow query can rerun when referenced tables are invalidated, including changes that do not alter the particular result rows; apply `distinctUntilChanged()` when equality semantics make that useful. [Room asynchronous DAO queries](https://developer.android.com/training/data-storage/room/async-queries)

```kotlin
@Dao
interface ArticleDao {
    @Query("SELECT * FROM article WHERE id = :id")
    suspend fun find(id: Long): Article?

    @Query("SELECT * FROM article ORDER BY publishedAt DESC")
    fun observeAll(): Flow<List<Article>>

    @Upsert
    suspend fun upsertAll(articles: List<Article>)
}

class ArticleRepository(
    private val dao: ArticleDao,
    private val api: ArticleApi,
) {
    fun observeArticles(): Flow<List<Article>> = dao.observeAll().distinctUntilChanged()

    suspend fun refresh() {
        val latest = api.fetchArticles()
        dao.upsertAll(latest)
    }
}
```

For an offline-first screen, observe the local database as the UI's source of truth, then refresh it deliberately. Avoid hiding an untracked process-scope launch inside a cold flow's `onStart`; repeated collectors can trigger repeated refreshes, and the caller cannot observe that job's result. Make refresh an explicit ViewModel action, a repository operation awaited by its caller, or persistent scheduled work when the requirements call for it. Use `RoomDatabase.withTransaction` when a set of database operations must commit atomically:

```kotlin
suspend fun moveBookmark(articleId: Long, folderId: Long) = db.withTransaction {
    dao.removeBookmark(articleId)
    dao.addBookmark(articleId, folderId)
}
```

If either DAO operation fails, the transaction rolls back instead of exposing a half-applied update.

### Retrofit and suspend functions

A Retrofit suspend endpoint is already an asynchronous API. Do not add `withContext(IO)` solely because the function is named `suspend`. If the repository then performs blocking CPU or file work, move that specific work to an appropriate injected dispatcher. Retrofit errors also need deliberate modeling: HTTP error responses, transport failures, parsing failures, and cancellation are not the same case. [Retrofit declarations and coroutine support](https://square.github.io/retrofit/)

```kotlin
interface ArticleApi {
    @GET("articles/{id}")
    suspend fun article(@Path("id") id: Long): Article
}

suspend fun loadArticle(id: Long): Article = api.article(id) // no blanket IO wrapper
```

### DataStore

DataStore exposes reads as `Flow<T>` and updates as suspending transactional operations. Preferences DataStore is suitable for small key-value settings; typed DataStore uses a serializer/schema. It is not a replacement for a relational database when the app needs large datasets, partial updates, or referential integrity. [DataStore guide](https://developer.android.com/topic/libraries/architecture/datastore)

```kotlin
val Context.settingsDataStore by preferencesDataStore("settings")
private val darkModeKey = booleanPreferencesKey("dark_mode")

class SettingsRepository(private val dataStore: DataStore<Preferences>) {
    val darkMode: Flow<Boolean> = dataStore.data
        .map { it[darkModeKey] ?: false }

    suspend fun setDarkMode(enabled: Boolean) {
        dataStore.edit { it[darkModeKey] = enabled }
    }
}
```

Handle read errors where the repository can choose a recovery policy. Do not convert every exception to default settings: rethrow failures that are not the documented recoverable case, and consider whether replacing corrupted data is safe for the product.

### WorkManager and `CoroutineWorker`

Use a coroutine for work owned by an active app component. Use WorkManager when the requirement is deferrable work that should be scheduled persistently, with constraints/retry policy handled by the scheduler. It is not a precise alarm or a promise of immediate execution. `CoroutineWorker.doWork()` is suspending and defaults to `Dispatchers.Default`; move blocking work to an appropriate context. WorkManager cancels the coroutine when work is stopped, so do not swallow cancellation in a broad catch. [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent), [CoroutineWorker threading](https://developer.android.com/develop/background-work/background-tasks/persistent/threading/coroutineworker)

```kotlin
class RefreshWorker(
    appContext: Context,
    params: WorkerParameters,
    private val repository: ArticleRepository,
) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result = try {
        repository.refresh()
        Result.success()
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (temporary: IOException) {
        Result.retry()
    } catch (permanent: InvalidArticleException) {
        Result.failure()
    }
}
```

Only return `retry()` for failures that may plausibly recover, and configure constraints/backoff to match the task. WorkManager's attempt count and retry schedule should not be used as a substitute for server idempotency. If a worker can be interrupted after a remote side effect, use an idempotency key or make the operation safe to repeat.

### Paging

Paging 3 separates the source (`PagingSource` or a `RemoteMediator` for network plus local storage), the `Pager` stream, and the UI collector. `PagingSource.load` is suspending, but application code should not rely on an undocumented dispatcher choice. `cachedIn(viewModelScope)` shares/caches paging data for that scope; it does not make a data source durable across process death. [Paging overview](https://developer.android.com/topic/libraries/architecture/paging/v3-overview), [load and display paged data](https://developer.android.com/topic/libraries/architecture/paging/v3-paged-data)

```kotlin
val pages: Flow<PagingData<Article>> = Pager(
    config = PagingConfig(pageSize = 30),
    pagingSourceFactory = { articleDao.pagingSource() },
).flow.cachedIn(viewModelScope)
```

## Hilt, dispatchers, and external scopes

Inject a dispatcher when a component makes an explicit dispatcher decision, especially for blocking or CPU-bound work that needs deterministic tests. You do not need four qualifiers in every application just to mirror every standard dispatcher; define only the dependencies your architecture uses. Android's coroutine guidance recommends dispatcher injection and main-safe suspend functions. `viewModelScope` itself uses Main by default, and tests can replace Main with `Dispatchers.setMain`. [Android coroutine best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)

```kotlin
@Qualifier
@Retention(AnnotationRetention.BINARY)
annotation class IoDispatcher

@Qualifier
@Retention(AnnotationRetention.BINARY)
annotation class DefaultDispatcher

@Module
@InstallIn(SingletonComponent::class)
object CoroutineModule {
    @Provides
    @IoDispatcher
    fun ioDispatcher(): CoroutineDispatcher = Dispatchers.IO

    @Provides
    @DefaultDispatcher
    fun defaultDispatcher(): CoroutineDispatcher = Dispatchers.Default
}

class ImportRepository @Inject constructor(
    @IoDispatcher private val io: CoroutineDispatcher,
    private val parser: BlockingParser,
) {
    suspend fun import(bytes: ByteArray): Import = withContext(io) {
        parser.parse(bytes)
    }
}
```

An application scope is an explicit escape from screen ownership, not a “guaranteed execution” mechanism. Name and document its owner, dispatcher, cancellation policy, and error handling. Prefer an injected scope over `GlobalScope` so tests and callers can control it. If it is used for a best-effort event, say so. If losing the task is unacceptable, persist/schedule it rather than keeping an in-memory coroutine alive and hoping the process survives.

```kotlin
@Qualifier
@Retention(AnnotationRetention.BINARY)
annotation class ApplicationScope

@Module
@InstallIn(SingletonComponent::class)
object ApplicationCoroutineModule {
    @Provides
    @Singleton
    @ApplicationScope
    fun provideApplicationScope(
        @DefaultDispatcher dispatcher: CoroutineDispatcher,
    ): CoroutineScope = CoroutineScope(SupervisorJob() + dispatcher)
}
```

A `SupervisorJob` isolates sibling cancellation; it does not process exceptions for you. Each launched operation still needs an explicit outcome/error policy. In-memory scope work is best-effort if Android kills the process.

Hilt worker integration uses assisted parameters supplied by WorkManager and injected application dependencies. A worker is created by WorkManager, so it is not just another constructor-injected ViewModel. Configure `HiltWorkerFactory` on the WorkManager configuration as well as annotating the worker. Only dependencies available in Hilt's singleton component can be injected into a worker; the exact Gradle plugin and compiler setup depends on the project's KSP/KAPT and library versions. Follow the [current Hilt/WorkManager guide](https://developer.android.com/training/dependency-injection/hilt-jetpack#workmanager) rather than copying an old dependency matrix. Keep `Context` and `WorkerParameters` as runtime-supplied assisted values. Make worker side effects idempotent and cancellation-aware.

```kotlin
@HiltWorker
class RefreshWorker @AssistedInject constructor(
    @Assisted appContext: Context,
    @Assisted params: WorkerParameters,
    private val repository: ArticleRepository,
) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result = repository.refreshForWorker()
}

@HiltAndroidApp
class App : Application(), Configuration.Provider {
    @Inject lateinit var workerFactory: HiltWorkerFactory
    override fun getWorkManagerConfiguration(): Configuration =
        Configuration.Builder().setWorkerFactory(workerFactory).build()
}
```

Check the exact `Configuration.Provider` property/function signature against the WorkManager version used by the project. The sample communicates the required factory handoff; a version-specific signature should not be copied without compiling it.

## Failure handling, cancellation, and results

Exception behavior follows the Job hierarchy. A failure in `coroutineScope` normally cancels sibling children and is rethrown to the caller; that is useful when a result is meaningful only if every required operation succeeds. `supervisorScope` prevents one child failure from automatically cancelling its siblings, but a failed `launch` still needs local handling or an appropriate top-level handler. An `async` failure is observed through its `Deferred` and `await`, while parent cancellation rules still apply. Choose a policy based on the product result, not on a blanket preference for `launch` or `async`.

`CoroutineExceptionHandler` is a last-resort handler for uncaught exceptions in a coroutine that has no caller to receive the exception. It is not a replacement for `try/catch`, does not turn a failed operation into a successful result, and cannot recover a child failure already handled by a structured parent. Put recovery next to the decision: retry a retryable network operation, show cached data, expose a typed error, or let the failure propagate. [Kotlin coroutine exception handling](https://kotlinlang.org/docs/exception-handling.html)

```kotlin
suspend fun loadSummary(): Summary = coroutineScope {
    val profile = async { profileRepository.load() }
    val articles = async { articleRepository.load() }
    // Both are required. If either fails, the caller receives failure.
    Summary(profile.await(), articles.await())
}

suspend fun loadOptionalPanels(): Panels = supervisorScope {
    val profile = async { profileRepository.load() }
    val recommendations = async {
        runCatching { recommendationRepository.load() }
            .getOrElse { emptyList() }
    }
    // Only the recommendations panel has an explicit fallback.
    Panels(profile.await(), recommendations.await())
}
```

The second example is simplified: `runCatching` catches cancellation too, so production code should explicitly rethrow `CancellationException` or use a helper that preserves it. This illustrates why a generic result wrapper can be dangerous when it hides cancellation. `CancellationException` is control flow: a screen no longer owns the operation, a timeout expired, or the parent was cancelled. Rethrow it unless handling a specific timeout at the boundary that created the timeout.

For a repository API, either document thrown failures or expose a typed result. Do not mix an undocumented exception path with a result wrapper that catches arbitrary `Throwable`:

```kotlin
sealed interface Outcome<out T> {
    data class Success<T>(val value: T) : Outcome<T>
    data class Failure(val cause: IOException) : Outcome<Nothing>
}

suspend fun fetch(): Outcome<Article> = try {
    Outcome.Success(api.fetch())
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (network: IOException) {
    Outcome.Failure(network)
}
```

### Interoperating with RxJava

A migration does not require changing every module at once. Retrofit and Room can expose different async contracts, but adapt at a clear boundary and keep cancellation/disposal semantics visible. The mapping below is conceptual, not one-to-one: RxJava has explicit backpressure distinctions and operators that do not map exactly to Flow.

| RxJava concept | Common Kotlin coroutine/Flow counterpart | Important difference |
|---|---|---|
| `Single<T>` / `Maybe<T>` | A `suspend` function returning `T` / nullable or explicit result | One call result; caller owns cancellation |
| `Completable` | `suspend fun` returning `Unit` | Cancellation follows coroutine Job hierarchy |
| `Observable<T>` | `Flow<T>` | Flow is cold by default; Rx observables may be hot or cold |
| `BehaviorSubject<T>` | `StateFlow<T>` | StateFlow requires an initial current value and conflates equal/latest state |
| `PublishSubject<T>` | `SharedFlow<T>` with explicit replay/buffer policy | Replay and buffering must be chosen; default is not “durable event delivery” |
| `Disposable` | A Job/owning scope | Cancellation is structured when the Job is a child of the owner |

Use official `kotlinx-coroutines-rx` adapters only where they simplify a staged migration; avoid converting back and forth through multiple layers. First migrate repository contracts and tests, then UI owners, and remove RxJava only when all consumers and operators have been accounted for. See [[kotlin-flow]] and [[android-state-management]].

## Compose effects and lifecycle

Composable functions should describe UI, not launch arbitrary work during recomposition. Use the effect whose ownership matches the operation:

| API | Use it for | Lifetime / key behavior |
|---|---|---|
| `LaunchedEffect(key)` | A suspend side effect driven by composition inputs | Starts for the call site; restarts when keys change; cancelled when call site leaves composition |
| `rememberCoroutineScope()` | A coroutine launched from an event callback | Scope is tied to that composition call site; caller controls each launch |
| `collectAsStateWithLifecycle()` | Convert a Flow into Compose state while lifecycle is active | Lifecycle-aware collection for UI state |

For example, use `rememberCoroutineScope` for a snackbar launched by a button click, not as the owner of repository synchronization. Use `LaunchedEffect(articleId)` only when changing the key should cancel the old effect and start the new one. Do not call a ViewModel method from an effect merely to hide a business action; the action should have a clear owner and idempotent behavior. [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects), [State and Compose](https://developer.android.com/develop/ui/compose/state), [lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines)

```kotlin
@Composable
fun FeedScreen(viewModel: FeedViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    FeedContent(state, onRefresh = viewModel::refresh)
}
```

The lifecycle-aware adapter is the recommended default for Android screen state. Platform-agnostic Compose code can use `collectAsState` when Android lifecycle integration is not desired.

```kotlin
@Composable
fun SaveNotice(onSave: suspend () -> Unit) {
    val scope = rememberCoroutineScope()
    Button(onClick = { scope.launch { onSave() } }) {
        Text("Save")
    }
}
```

In a screen, prefer `collectAsStateWithLifecycle()` for a ViewModel `StateFlow`. The older `collectAsState()` is not categorically “wrong”: it collects according to Compose composition rather than Android lifecycle. The lifecycle-aware API is generally the better default for screen state when the screen should stop collecting below its chosen lifecycle state. [Lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines)

### Hilt ViewModels

Hilt provides constructor dependencies to a `@HiltViewModel`; it does not create a special coroutine scope. `viewModelScope` is supplied by the AndroidX ViewModel API and is cancelled when that ViewModel is cleared. Keep the ViewModel independent of `Activity`, `View`, and lifecycle-owner references, and pass repositories or use cases instead. [Hilt with Jetpack](https://developer.android.com/training/dependency-injection/hilt-jetpack), [ViewModel API](https://developer.android.com/reference/androidx/lifecycle/ViewModel)

```kotlin
@HiltViewModel
class ArticleViewModel @Inject constructor(
    private val repository: ArticleRepository,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {
    private val articleId: Long = checkNotNull(savedStateHandle["articleId"])
    // Start screen-owned work in viewModelScope; expose immutable state.
}
```

### Unidirectional state and event contracts

For complex screens, separate user intents from rendered state. This does not require a particular MVI library. Keep state updates centralized and model transient effects with an explicit delivery policy; a channel or shared flow is not automatically durable or exactly-once.

```kotlin
sealed interface FeedIntent {
    data object Refresh : FeedIntent
    data class Bookmark(val articleId: Long) : FeedIntent
}

fun onIntent(intent: FeedIntent) {
    when (intent) {
        FeedIntent.Refresh -> refresh()
        is FeedIntent.Bookmark -> viewModelScope.launch {
            repository.toggleBookmark(intent.articleId)
        }
    }
}
```

`MutableStateFlow.update {}` is atomic for a state transformation, but do not perform suspending or externally visible side effects inside its retryable transform lambda. Keep network/database work outside and publish the resulting state afterward.

## State, events, and structured parallelism

Unidirectional data flow keeps a single, inspectable state model: UI sends an intent, a screen model coordinates work, and the UI renders an immutable state. The exact architecture can be MVVM, reducer-based, or another tested design; “UDF” is a data-flow property, not a requirement to adopt a framework.

```kotlin
sealed interface FeedState {
    data object Loading : FeedState
    data class Ready(val items: List<Article>, val refreshing: Boolean = false) : FeedState
    data class Error(val message: String) : FeedState
}

class FeedViewModel(private val repository: FeedRepository) : ViewModel() {
    private val _state = MutableStateFlow<FeedState>(FeedState.Loading)
    val state: StateFlow<FeedState> = _state.asStateFlow()

    fun refresh() = viewModelScope.launch {
        val previous = _state.value as? FeedState.Ready
        if (previous != null) _state.value = previous.copy(refreshing = true)
        try {
            _state.value = FeedState.Ready(repository.refresh())
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: IOException) {
            _state.value = previous?.copy(refreshing = false)
                ?: FeedState.Error("Could not load the feed")
        }
    }
}
```

`MutableStateFlow.update {}` is useful for atomic state transformations when multiple concurrent updates are possible. State is durable only as long as its owner; represent durable facts in a data source and reconstruct UI state from it.

For independent requests that are all required, `coroutineScope` expresses fail-together semantics. If parts can fail independently, handle each expected failure and return a partial-result model; `supervisorScope` alone does not turn child failures into values or automatically handle their exceptions.

```kotlin
suspend fun dashboard(): Dashboard = coroutineScope {
    val account = async { accountRepository.load() }
    val activity = async { activityRepository.load() }
    Dashboard(account.await(), activity.await())
}
```

Do not start `async` and then forget its `Deferred`; awaiting it is where a result is observed, and structured parent failure rules still matter. [[android-coroutines-mistakes]] explores `launch`, `async`, and supervision in detail.

## State and event delivery


A `StateFlow` is appropriate when a new collector must receive the current state immediately. A `SharedFlow` is a broadcast stream whose replay, buffering, and overflow policy must be selected; it does not promise that a stopped UI will later receive every one-off event. A channel is a queue with competing receivers, not a broadcast bus or durable log. Decide what happens when no UI is collecting: should the event be dropped, replayed, represented as state until acknowledged, or persisted? [[android-state-management]] compares these delivery contracts. The precise replay/conflation rules are defined by [StateFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) and [SharedFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/).

```kotlin
private val _uiState = MutableStateFlow<CheckoutState>(CheckoutState.Ready)
val uiState: StateFlow<CheckoutState> = _uiState.asStateFlow()

// A navigation event delivered only while a collector exists is best-effort.
private val _effects = MutableSharedFlow<CheckoutEffect>()
val effects: SharedFlow<CheckoutEffect> = _effects.asSharedFlow()
```

For a payment result or a message that must not be lost, do not assume a no-replay shared flow is enough. Persist the state of the operation and render from that durable state. One-time UI effects are a UX delivery decision, not a reason to misrepresent a hot stream's guarantees.

## Common flow patterns

### Latest-query-wins search

Debounce the input, suppress duplicates, and cancel the previous search when the query changes. The repository's search flow must cooperate with cancellation; a network server may continue processing a request even after the client stops awaiting its response.

```kotlin
private val query = MutableStateFlow("")

val results: StateFlow<SearchState> = query
    .debounce(300)
    .map(String::trim)
    .distinctUntilChanged()
    .flatMapLatest { text ->
        if (text.length < 2) flowOf(SearchState.Empty)
        else repository.search(text)
            .map<SearchResult, SearchState> { SearchState.Ready(it) }
            .catch { error ->
                if (error is CancellationException) throw error
                emit(SearchState.Failed)
            }
    }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), SearchState.Empty)
```

`flatMapLatest` cancels the prior inner flow. It does not prove the server never received that request, nor should every search error be silently replaced by an empty list; represent useful error/loading states when the UI needs them. `WhileSubscribed(5_000)` is an optional stop timeout, not a universal magic value. It can smooth brief collector gaps, but choose it based on the source's startup cost and desired behavior. The system may still recreate the process; a five-second in-memory grace period does not preserve work.

### Retry only transient failures

Retries need a bounded attempt count, a delay policy, cancellation propagation, and a list of errors that are safe to retry. In real clients, include jitter and respect server retry hints/rate limits where appropriate. Never blindly repeat a non-idempotent operation such as charging a card.

```kotlin
suspend fun <T> retryIo(
    attempts: Int = 3,
    initialDelayMs: Long = 250,
    operation: suspend () -> T,
): T {
    require(attempts > 0)
    var wait = initialDelayMs
    repeat(attempts - 1) {
        try {
            return operation()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: IOException) {
            delay(wait)
            wait = (wait * 2).coerceAtMost(4_000)
        }
    }
    return operation()
}
```

This is a teaching example, not a universal retry policy. It retries only `IOException`, uses no jitter, and assumes repeating the operation is safe. Production policy should be injected and tested.

### Timeouts are cancellation

`withTimeout` cancels its block and throws a `TimeoutCancellationException`, a cancellation exception. If the caller needs a timeout value, `withTimeoutOrNull` can represent the timeout created by that call while external cancellation still propagates. Prefer an explicit result type when the UI needs to distinguish timeout from user cancellation or network failure. See the [withTimeoutOrNull API contract](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/with-timeout-or-null.html).

```kotlin
sealed interface LoadResult<out T> {
    data class Value<T>(val value: T) : LoadResult<T>
    data object TimedOut : LoadResult<Nothing>
}

suspend fun loadWithinDeadline(): LoadResult<Article> {
    val result = withTimeoutOrNull(5_000) {
        LoadResult.Value(repository.loadArticle())
    }
    return result ?: LoadResult.TimedOut
}
```

Be careful: timeout is still cancellation of the timed block. Do not catch every `CancellationException` and translate it to a timeout. If the parent cancels the operation, that cancellation must propagate. Test both deadline and parent-cancellation paths.

## Dispatcher decisions

Choose a dispatcher based on the work, not on the library name:

| Dispatcher | Intended work | Important limit |
|---|---|---|
| `Main` | Short UI work and Android UI access | Blocking it causes jank/ANR risk |
| `IO` | Blocking I/O | Does not make a non-cancellable blocking call magically cancellable |
| `Default` | CPU-intensive computation | Keep UI state updates on Main |
| `Main.immediate` | Main-thread execution that may start inline when already on Main | Inline execution can affect reentrancy/order; do not rely on it casually |
| `limitedParallelism(n)` | Bound concurrent execution through a dispatcher view | Not a mutex for arbitrary shared mutable state unless the access model guarantees confinement |

Exact dispatcher implementation and pool behavior are library details that can change. Do not teach fixed thread counts as application guarantees. `Dispatchers.IO` and `Dispatchers.Default` can share underlying resources; the semantic distinction is the intended workload and scheduling policy, not “two independent pools of a fixed size.” [Kotlin dispatcher guidance](https://kotlinlang.org/docs/coroutines-basics.html), [Android performance with coroutines](https://developer.android.com/kotlin/coroutines/coroutines-adv)

Use `withContext(dispatcher)` when the current suspend operation must perform a piece of work elsewhere and return a value. Use `launch` when starting a separately owned child job whose lifetime and result handling are explicit. “Fire and forget” is not a reason to detach work from its owner.

## Testing Android coroutine behavior

Test the contract: state transitions, cancellation, retry decisions, and which work is requested. Inject dispatchers at the boundary where the app chooses them. Use `runTest` and a shared `TestCoroutineScheduler`; virtual time advances only for coroutines using its test dispatchers. A hard-coded real dispatcher or blocking call defeats deterministic virtual-time testing. Android's `viewModelScope` uses Main by default, so JVM tests that exercise it should replace Main with a test dispatcher and reset it afterward. See [[android-async-testing]] and [Android coroutine best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices).

```kotlin
@OptIn(ExperimentalCoroutinesApi::class)
class MainDispatcherRule(
    val dispatcher: TestDispatcher = StandardTestDispatcher(),
) : TestWatcher() {
    override fun starting(description: Description) {
        Dispatchers.setMain(dispatcher)
    }
    override fun finished(description: Description) {
        Dispatchers.resetMain()
    }
}
```

Use one scheduler for the test and injected test dispatchers. `StandardTestDispatcher` queues work until the scheduler is advanced; `UnconfinedTestDispatcher` enters eagerly and can make ordering tests less representative. Select deliberately rather than calling one universally simpler. For Flow assertions, a collector test library can make item expectations readable, but the test still needs to control collection lifetime and virtual time.

A useful test set for a screen repository includes:

- cached data is exposed before/while refresh runs;
- a transient network failure does not erase valid local state;
- a new query cancels or supersedes the old result;
- a cancelled request does not become an ordinary error state;
- stopped UI collection does not keep a lifecycle-bound collector active;
- retry is returned only for retryable, repeat-safe operations.

### Limited parallelism and dispatcher injection

`limitedParallelism(n)` can cap how many tasks execute concurrently through a dispatcher view. It is useful for a constrained resource, but it is not a general-purpose lock and does not make shared mutable objects safe if access can happen from other dispatchers. Prefer a library's own connection limits or a `Mutex`/`Semaphore` when that is the actual resource contract. Do not rely on a hard-coded thread count: dispatcher implementation details are not a stable application-level capacity promise. [Dispatcher limited parallelism](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-main-coroutine-dispatcher/limited-parallelism.html)

Inject the dispatcher where your code chooses to switch context so a test can supply a test dispatcher. Avoid injecting and threading dispatchers through every class that calls already-main-safe suspend functions. A repository should own its blocking implementation boundary; its callers should not need to know which thread happens to run the HTTP library.

### Why `Main.immediate` can affect ordering

The ViewModel scope's default context uses `SupervisorJob` and `MainCoroutineDispatcher.immediate`. When already on Main, an immediate dispatcher may start work inline rather than queueing it. This can reduce an unnecessary dispatch, but also creates reentrancy/order effects: a launched block can update observable state before the current callback returns. Do not depend on a specific inline ordering unless it is an explicit part of your API and tested. [ViewModel API](https://developer.android.com/reference/androidx/lifecycle/ViewModel)

## A compact decision procedure

1. **Screen-specific request or state?** Start it in `viewModelScope`; expose immutable `StateFlow` or `Flow` as appropriate.
2. **Touches a Fragment view?** Collect from `viewLifecycleOwner.lifecycleScope` inside `repeatOnLifecycle`.
3. **Compose state from a Flow?** Prefer `collectAsStateWithLifecycle` for lifecycle-aware screen state.
4. **Work should outlive the screen but only within this process?** Pass an explicitly owned external scope, document loss-on-process-death, and handle errors.
5. **Work must be scheduled across app/process restarts?** Persist a request and use an Android background-work API such as WorkManager when its deferrable semantics fit.
6. **Blocking operation?** Make its suspend wrapper main-safe with an injected dispatcher. Async library APIs may already provide that boundary.
7. **Need one result or continuous updates?** `suspend` for a snapshot/action; `Flow` for observation; `StateFlow` for current state with an initial value.
8. **Can work fail independently?** Model partial success explicitly; supervision controls cancellation propagation, not error reporting.

## Check your understanding

<details>
<summary>Why is a Fragment view collector tied to viewLifecycleOwner?</summary>

A Fragment can outlive its view on the back stack. A collector that captures the old binding must stop at `onDestroyView`; the Fragment lifecycle is too long. Use the view lifecycle and `repeatOnLifecycle(STARTED)` for visibility-aware collection.
</details>

<details>
<summary>Does moving a call into a suspend function make it safe on Main?</summary>

No. `suspend` permits suspension, but a blocking implementation can still block the thread. The implementation that owns blocking work should move that portion to an appropriate dispatcher. Conversely, a suspend API backed by asynchronous I/O often needs no extra IO switch.
</details>

<details>
<summary>Will an application-level CoroutineScope finish an upload after process death?</summary>

No. It is in-memory process work. Use persistent scheduling or another durable protocol if the product requirement includes process restart, and make remote side effects safe to retry.
</details>

<details>
<summary>Why should cancellation not be mapped to “network error”?</summary>

Cancellation communicates that the owner no longer wants the work. Treating it as an ordinary failure can update a stale screen or start recovery work after its lifecycle has ended. Rethrow cancellation unless the code is specifically handling a timeout it created.
</details>

## Computer science connections

- **Structured concurrency:** parent/child lifetime and failure propagation; see [[kotlin-coroutines]].
- **Event loops and dispatch:** Android's main thread processes UI work serially; see [[android-threading]].
- **Finite-state models:** explicit UI state makes loading, success, failure, and refresh behavior testable; see [[android-state-management]].
- **Persistence versus execution:** durable data and a durable work request solve different problems; see [[android-background-work]].
- **Backpressure and observation:** Flow operators define what happens when producers outpace consumers; see [[kotlin-flow]].

## Further reading

### Official documentation and API references

- [Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines)
- [Best practices for coroutines in Android](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)
- [Coroutine performance and main-safety](https://developer.android.com/kotlin/coroutines/coroutines-adv)
- [Lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines)
- [Lifecycle-aware coroutines for Views](https://developer.android.com/topic/libraries/architecture/views/coroutines-views)
- [StateFlow and SharedFlow on Android](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow)
- [Room asynchronous DAO queries](https://developer.android.com/training/data-storage/room/async-queries)
- [DataStore](https://developer.android.com/topic/libraries/architecture/datastore)
- [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent)
- [CoroutineWorker threading](https://developer.android.com/develop/background-work/background-tasks/persistent/threading/coroutineworker)
- [Defining WorkRequests, constraints, and backoff](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work)
- [Hilt with WorkManager](https://developer.android.com/training/dependency-injection/hilt-jetpack#workmanager)
- [ViewModel API and viewModelScope](https://developer.android.com/reference/androidx/lifecycle/ViewModel)
- [Paging 3 overview](https://developer.android.com/topic/libraries/architecture/paging/v3-overview)
- [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects)
- [Compose state](https://developer.android.com/develop/ui/compose/state)
- [Android architecture recommendations](https://developer.android.com/topic/architecture/recommendations)
- [Kotlin coroutines guide](https://kotlinlang.org/docs/coroutines-guide.html)
- [Coroutine contexts and dispatchers](https://kotlinlang.org/docs/coroutine-context-and-dispatchers.html)
- [StateFlow API semantics](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/)
- [SharedFlow API semantics](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/)
- [Dispatcher limitedParallelism](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-main-coroutine-dispatcher/limited-parallelism.html)
- [withTimeoutOrNull API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/with-timeout-or-null.html)
- [Retrofit repository](https://github.com/square/retrofit)
- [Kotlin coroutine exception handling](https://kotlinlang.org/docs/exception-handling.html)

## Further study

The official platform and library references above should take precedence for API details. These books provide deeper background on the language and concurrency model:

- Marcin Moskala, *Kotlin Coroutines: Deep Dive* (Kt. Academy, 2022): coroutine contexts, structured concurrency, cancellation, and Flow.
- Dmitry Jemerov and Svetlana Isakova, *Kotlin in Action*, 2nd edition (Manning, 2024): modern Kotlin language features and coroutine usage.

## Where to go next

| If you need to learn… | Continue with |
|---|---|
| Kotlin coroutine mechanics, jobs, and context | [[kotlin-coroutines]] |
| The ten failure patterns and corrected examples | [[android-coroutines-mistakes]] |
| Testing with virtual time and test dispatchers | [[android-async-testing]] |
| Durable and deferrable background work | [[android-background-work]] |
| StateFlow, SharedFlow, and UI event contracts | [[android-state-management]] |
| Android main thread, Handler, Looper, and ANRs | [[android-threading]], [[android-handler-looper]] |
| ViewModel and saved-state internals | [[android-viewmodel-internals]] |
| Activity recreation and lifecycle | [[android-activity-lifecycle]] |
| Android testing and UI testing | [[android-testing]] |
| Paging, architecture, and dependency injection | [[android-flow-guide]], [[android-architecture-patterns]], [[android-dependency-injection]] |
