---
title: "Mobile Databases: Local State, Migrations, and Offline Authority"
created: 2025-12-30
modified: 2026-10-29
technical_review: 2026-10-29
type: guide
status: published
confidence: high
lang: en
tags:
  - topic/databases
  - type/guide
  - level/intermediate
related:
  - "../../200-platforms/android/08-data/android-data-persistence.md"
  - "../../200-platforms/ios/06-data/ios-core-data.md"
  - "../../200-platforms/kotlin-multiplatform/05-libraries/kmp-sqldelight-database.md"
prerequisites:
  - "databases-sql-fundamentals.md"
  - "databases-transactions-acid.md"
reading_time: 29
difficulty: 5
---

# Mobile Databases: Local State, Migrations, and Offline Authority

A person edits a note while offline, closes the app, installs an update, and later reconnects. A useful persistence design must retain the edit, migrate its representation, resume its upload, and explain whether the server accepted it. Showing the new text on screen proves none of those later steps by itself.

This chapter follows that journey across Android, Apple platforms, and shared client stacks. It separates database transactions from object-context changes, query observation from server acknowledgement, and local storage from a synchronization protocol. Read [Databases Overview](databases-overview.md), [Sql Databases Complete](sql-databases-complete.md), and [Databases Transactions Acid](databases-transactions-acid.md) first. [Nosql Databases Complete](nosql-databases-complete.md) supplies the complementary conflict/replication route; platform chapters provide deeper API-specific work with their own review dates.

The examples newly executed here use Swift 6.4, the macOS 27 SDK, actual Core Data and SwiftData stores, and standard-library SQLite models. Android, Flutter, React Native, cloud sync, encryption, and physical-device behavior are documented rather than runtime-certified by these fixtures. That boundary is part of the evidence, not a reason to treat every listed library as interchangeable.

## Identify what the local store is authoritative about

A local database can be the application's read source and the authority for an unsent draft. It need not be the authority for a server-managed account, shared inventory, access permission, or accepted payment. “UI reads local data” is an architectural choice about a read path; “the server accepted the change” is a different fact.

Represent those facts separately. A screen may have no cached data yet, cached data with unknown freshness, a locally committed pending edit, an accepted upload, or an unresolved conflict. A network timeout means the outcome is unknown, not necessarily that the server rejected the operation. An app that always displays the optimistic text as fully synchronized conceals that distinction from the person using it.

A stable local identity lets the UI retain an entity before a remote ID exists. Scope it to the correct account and preserve the mapping after acknowledgement. Keep local revision/generation, server revision, pending operation identity, and display order as separate concepts. A device wall-clock timestamp is not a reliable total order across devices; clock corrections, timezone representation, and delayed delivery can defeat a casual last-write-wins rule.

SQLite underlies many client persistence stacks, but not all mobile databases are SQLite wrappers. Core Data is an object-graph/context framework with supported store mechanisms; Room generates access code around SQLite; SQLDelight generates typed APIs from SQL; Realm and ObjectBox have their own engines and lifecycle contracts. A shared use of SQLite would not imply shared schema files, transaction APIs, observation semantics, or encryption integration.

## Keep local data and its upload obligation in one transaction

If the app changes the note and then separately enqueues an upload, it can stop between those steps. The UI shows the edit, but nothing records that it must be sent. Reverse the order and the worker can upload a change that the local transaction never retained. The row change and durable publication obligation belong in one local transaction when that is the intended workflow.

The [offline outbox model](examples/mobile_outbox_lab.py) uses separate SQLite files for a client and server authority. The client increments its local revision and records an immutable edit with a stable operation ID and expected server version. An injected failure before outbox insertion rolls the whole local change back. Reopening preserves the pending operation rather than relying on a live coroutine or in-memory queue.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from mobile_outbox_lab import Client, Server

with TemporaryDirectory() as folder:
    client = Client(Path(folder) / "client.db")
    server = Server(Path(folder) / "server.db")
    client.edit("op-1", "account-a", "note-1", "An offline draft")
    operation = client.operation("op-1")
    assert client.read("account-a", "note-1")["pending"] == 1
    decision = server.apply(operation, authorized_tenant="account-a")
    client.decision(operation.operation, *decision)
    assert client.read("account-a", "note-1")["server"] == 1
    assert client.read("account-a", "note-1")["pending"] == 0
```

These are public fixture identifiers, not production bearer credentials. The model's server atomically applies a supported edit and stores its receipt. Repeating the same operation returns the same decision/version; changing its body under the same ID is refused. An authorization boundary is represented by a trusted tenant argument, but the model does not implement authentication, TLS, a remote service, or a complete permission system.

```mermaid
flowchart LR
    E[Edit accepted by local application] --> T[Transaction stores row and outbox intent]
    T --> P[UI shows locally saved and pending]
    P --> U[Upload stable operation identity]
    U --> A[Server decision and receipt]
    A --> C[Reconcile only that operation]
    C --> N[Newer local edits remain pending]
    A --> F[Conflict remains visible for resolution]
```

A lost acknowledgement leaves the client pending even if the server committed the change. Retrying the stable operation reconciles that ambiguity. If the person edits again while the first upload is in flight, the first acknowledgement must not mark the newer body synchronized. The [16 tests](examples/test_mobile_outbox_lab.py) reproduce that interleaving, concurrent retries, reopening, changed intent, tenant isolation, and visible conflict decisions.

A newer queued edit can still carry an older base version. It may need ordered submission, explicit rebasing, or user/domain conflict resolution after the first decision. The model intentionally demonstrates rejection of that stale base rather than silently calling every retry successful. It covers body edits only: deletion, attachments, compaction, operation cancellation, multi-worker leasing, and schema evolution require additional contracts.

A local transaction also cannot compel an operating system to run a worker immediately. Android scheduling, iOS background execution, battery constraints, connectivity, process termination, and user settings affect opportunities to synchronize. Persist recoverable intent and make foreground recovery work. “Eventually retry” is not a delivery deadline or a guarantee that an app with revoked credentials can continue uploading.

## Android Room: generated SQL access still needs transaction design

Room maps entities and DAO operations to SQLite and validates supported queries during compilation. The [release page](https://developer.android.com/jetpack/androidx/releases/room) listed stable **2.8.5**, released September 9, 2026, when checked. The old `2.7.0-alpha01` snippets are not an appropriate current dependency recommendation. Align the runtime/compiler/plugin, Kotlin/KSP and supported SQLite driver rather than mixing unrelated version fragments.

An entity's identity, nullability, defaults, unique constraints, foreign keys, and indexes have distinct jobs. `@Relation` describes loading a relationship; it does not itself create a foreign-key constraint. A multi-query relationship load needs the appropriate transaction/snapshot if the result must be coherent. The [relationship guide](https://developer.android.com/training/data-storage/room/relationships) explains how the loading model fits the schema.

For a recent-notes query, scope by account and use a deterministic order such as `updated_at_ms DESC, local_id ASC`. A tie-breaker prevents unstable page boundaries, but a paging strategy still needs a mutation/refresh contract. An unrestricted `Flow<List<...>>` is not bounded paging just because observation is asynchronous. Select the fields and result size that the screen actually needs.

[Room's observable-query guidance](https://developer.android.com/training/data-storage/room/async-queries) also distinguishes table invalidation from changes to the exact result a screen displays. Queries can rerun when affected tables change; equality filtering can suppress repeated equivalent emissions, but is not a substitute for a reasonable query. A one-shot suspend DAO operation, a Flow subscription, and a business transaction are different boundaries.

Avoid treating `OnConflictStrategy.REPLACE` as an ordinary in-place update. The executed SQLite engine exercise in [Sql Databases Complete](sql-databases-complete.md) demonstrates replacement deleting a parent and cascading to children, while an appropriate UPSERT update preserves them. Pick insert/update/upsert and conflict behavior according to identity and relationships, not because one annotation minimizes boilerplate.

A correct shared database instance needs initialization and lifetime ownership. The former singleton omitted its second check inside synchronization, allowing redundant construction under contention. More generally, keep database creation, executor/dispatcher configuration, account changes, and closure outside arbitrary UI recomposition. Do not hide an initialization failure behind a new empty database that erases unsent work.

## Room KMP and SQLDelight share code through explicit platform boundaries

Room's [Kotlin Multiplatform guide](https://developer.android.com/kotlin/multiplatform/room) documents supported shared use; it is no longer accurate to describe Room as Android-only while simultaneously showing KMP setup. The current route includes generated database constructors, platform file locations, selected SQLite drivers, coroutine configuration, and target-specific limitations. A common Kotlin class alone does not install a compatible driver on every target.

The KMP transaction route also differs from copying Android-only helpers into common code. The guide describes `useWriterConnection` with its transactor's transaction APIs, including immediate transactions, while Android compatibility paths have their own APIs. Treat the driver and transaction surface as a tested combination, particularly for native targets and shared schema/migration behavior.

SQLDelight is SQL-first: schema and named queries generate Kotlin APIs under a selected dialect and platform driver. Its [multiplatform documentation](https://sqldelight.github.io/sqldelight/2.1.0/multiplatform_sqlite/) explains driver placement. Query generation does not mean that Android's SQLite version, an Apple system SQLite, a bundled native driver, and a browser-backed target all expose identical features. Compile-time dialect acceptance and runtime feature availability are separate tests.

Time units must survive adapters. An SQL expression that stores Unix seconds and a Kotlin converter that reads epoch milliseconds can return plausible but wrong dates. State the representation and precision, test old persisted values, and keep wall-clock display separate from ordering/version authority. Money similarly needs deliberate amount/currency/rounding rules; an unqualified `Double total` is not a complete financial representation.

ObjectBox is another option with generated model code and its own store/query/transaction and optional sync features. Use its [primary documentation](https://docs.objectbox.io/) for the selected target and product. Do not label it the automatic performance winner without a comparable workload. Engine-specific IDs, indexes, query ownership and migration/model evolution still need validation even when the application API looks object-oriented.

## Core Data: context state, parent saves, and store commits

Core Data manages model objects, relationships, identity, changes, faults, validation, and persistent stores. It is not a public raw-SQL schema API over which an application should freely issue its own SQLite mutations. A managed object belongs to its context's queue. [Apple's background-use guide](https://developer.apple.com/documentation/coredata/using-core-data-in-the-background) explains main/private contexts and their access methods; transfer supported identifiers or immutable data rather than casually sharing managed objects between queues.

A context can contain changed objects before the persistent store changes. Saving a child context can push changes into its parent without saving that parent to the store. An independent context backed directly by the store can therefore still see no row. This is an important counterexample to a UI message that equates any successful `save()` call with a root-store commit or a server acknowledgement.

```mermaid
sequenceDiagram
    participant C as Child context on its queue
    participant P as Parent context on its queue
    participant S as Persistent store
    participant R as Independent reader context
    C->>C: Insert and validate local object
    C->>P: Save changes into parent
    R->>S: Fetch committed records
    S-->>R: Child-only change not yet present
    P->>S: Save parent changes
    R->>S: Fetch through a fresh or reconciled context
    S-->>R: Committed record is available
```

The [Core Data contract](examples/coredata_context_contract.swift) constructs a programmatic model and private SQLite store, uses queue-confined contexts, and passes an object ID to another context. Its eleven native checks cover temporary/permanent identity, child/parent save boundaries, fresh reads, required-value validation, rollback, and persistent history. The rejection check requires the actual missing-mandatory-property validation error, not just any thrown exception.

Persistent history can help consumers determine which committed transactions matter to their view or import pipeline. [Apple's history guide](https://developer.apple.com/documentation/coredata/consuming-relevant-store-changes) explains that mechanism. It does not itself implement a remote synchronization protocol. Enabling remote-change notifications is also not the command that enables SQLite WAL; the old example mislabeled `NSPersistentStoreRemoteChangeNotificationPostOptionKey` that way.

Batch operations and background saves can require explicit view-context reconciliation according to the selected APIs and merge policy. Observing an event, changing an in-memory object, and committing a persistent store are separate milestones. Handle save errors through an application recovery path; printing the error and letting the screen announce success loses the contract the user needs.

## SwiftData: explicit persistence and versioned schema examples

SwiftData models and contexts integrate persistence with Swift code and SwiftUI. That reduces some setup work; it does not make every in-memory edit a durable or server-accepted change. [Apple's ModelContext documentation](https://developer.apple.com/documentation/swiftdata/modelcontext) distinguishes tracking models from writing them to persistent storage. Implicit autosave has a lifecycle, and a critical workflow can require an explicit save with error handling.

The [SwiftData fixture](examples/mobile_persistence_contract.swift) defines `VersionedSchema` types `V1` and `V2`, a migration plan, and file-backed configurations with CloudKit explicitly disabled. The following excerpt illustrates its persistence boundary; the complete model and entry point are in that compiled file:

```swift
let configuration = ModelConfiguration(url: storeURL, cloudKitDatabase: .none)
let container = try ModelContainer(
    for: V2.Note.self,
    migrationPlan: Plan.self,
    configurations: configuration
)
let context = ModelContext(container)
context.autosaveEnabled = false
context.insert(V2.Note(localID: "draft-1", title: "Local edit", pending: true))
try context.save()
```

The actual fixture demonstrates that its writer can fetch an unsaved insertion while an independent context cannot. A fresh context fetches it after explicit save. A stored `pending` flag still does not prove what any server did. The migrated schema's default `pending=false` is only a migration-default example; a real legacy-data migration must not infer server acceptance from a newly introduced boolean.

The [native runner](examples/check_mobile_apple.py) starts separate processes to seed version 1, migrate to version 2, and reopen the result. Identity and title survive, and the added field receives its declared default. It also checks discarded insertion and stored state after rollback. The initial fixture wrongly expected a retained model reference to immediately show a restored title; the corrected evidence queries persisted state through a fresh context rather than claiming a general UI/object-refresh guarantee.

Together, the SwiftData and Core Data fixtures pass **24 native checks**. Both compile in Swift 6 mode with warnings treated as errors. A thread-safe trace recorder keeps Core Data's private queues from mutating main-actor-owned test state. These are actual macOS framework/store tests, not an iOS device, SwiftUI observation, background scheduler, CloudKit sync, or power-loss experiment.

For SQL-oriented Apple applications, [GRDB](https://github.com/groue/GRDB.swift) offers direct SQLite access with queue/pool, transaction, record and observation facilities. An observation callback can represent a different point from final transaction commitment; inspect the supported commit/rollback hooks and observation contract. Keep cancellables and database access owners alive for the intended lifetime, then release them deliberately. A successful GRDB API call still needs the SQLite durability and migration decisions described in [Sql Databases Complete](sql-databases-complete.md).

## Migrations must preserve more than a row count

Persisted data outlives application code and can arrive from several older releases through backups or long upgrade gaps. A migration needs both an intended schema and a data transformation. Adding a default, renaming a field, changing identity, splitting a table, changing a timestamp unit, and modifying an encryption format are different tasks. Automatic migration cannot infer every business meaning.

Test the actual supported upgrade paths with representative old data, including nulls, duplicates, large values, unsent operations, tombstones and foreign-key relationships. Validate transformed values, constraints and indexes as well as row counts. Reopen the result in a fresh process so that a live object's memory cannot masquerade as a successful migration. A fixture created directly at the latest version does not test an upgrade.

[Room's migration guide](https://developer.android.com/training/data-storage/room/migrating-db-versions) explains exported schemas, automatic/manual migration rules, and testing. The old example combined an automatic declaration with a separate manual story without stating which path was selected, and its test called methods not defined by the shown DAO/helper. Keep the migration registration, exported histories, generated API and test fixture consistent.

A destructive fallback can be a deliberate policy for a rebuildable cache. It is a very different choice for drafts or an outbox containing operations whose remote outcomes remain unknown. “The server has the data” is not enough if those operations were never uploaded. Preserve recovery artifacts and diagnostic information instead of silently converting a migration/open failure into an empty successful account.

Test a sign-out/account switch too. Which local records are deleted, retained, encrypted, or unavailable? Can a background job for the old account access the new account's token or database? Namespacing local IDs and pending work is part of correctness, not merely file naming. [Auth Sessions Jwt Tokens](../security/auth-sessions-jwt-tokens.md) and [Auth Authorization Models](../security/auth-authorization-models.md) connect that lifecycle to current authority.

## Flutter, React Native, and sync products need their own integration evidence

Drift generates typed Dart access around supported SQLite execution backends. Its [setup guide](https://drift.simonbinder.eu/setup/) covers current runtime/generator and platform choices. A background isolate, native library or web backend has ownership, initialization, cancellation, and migration constraints; a partial sample missing imports and generated code is not a complete application. Reactive query results also need deliberate subscription lifetime and bounded result size.

WatermelonDB provides a model/observable client layer and synchronization protocol expectations. Its [sync introduction](https://watermelondb.dev/docs/Sync/Intro) does not supply an arbitrary application's backend automatically. Match schema fields, writers/batches, change tracking, pull/push cursors, deletion and conflict handling with a compatible server implementation. An observed model list is not necessarily an immutable snapshot of all displayed fields; choose the supported observation/component pattern for updates and clean up subscriptions.

PowerSync similarly combines local database behavior with a defined synchronization/upload integration. Its [Kotlin documentation](https://docs.powersync.com/client-sdk-references/kotlin) should replace old artifact guesses and placeholder connectors. A backend connector must implement authentication, upload authorization, retry and acknowledgement behavior. “Connect it to the backend” is not a finished consistency or access-control design, and Room or another library must use a supported sharing/integration path rather than independently assuming control of the same file.

A vendor migration table labelled “low/medium/high effort” hides the important work: IDs, queries, relationships, transactions, subscriptions, encryption, schema history, attachments, conflict rules, operational ownership and export/import validation. Evaluate those concrete paths in a representative application. A library's platform list is not evidence that your entire data layer compiles and behaves identically across every listed target.

## Realm local storage and hosted synchronization have different lifecycles

MongoDB's [official deprecation notice](https://www.mongodb.com/docs/atlas/device-sdks/deprecation.md) dates Atlas Device SDK deprecation to September 2024 and the end-of-life/removal date to **September 30, 2025**. It distinguishes the on-device database from Atlas Device Sync and identifies community branches that remove Sync functionality. The [Realm Swift community branch](https://github.com/realm/realm-swift/tree/community) is a concrete local-library route to inspect.

It is therefore inaccurate to collapse the notice into “all Realm databases stopped working” or to assert that every local branch is unmaintained without inspecting that branch. Conversely, local-library availability does not restore the hosted sync service or establish active support for every SDK/platform. Check the actual dependency, release/community policy, supported platform and service contract before choosing a continuation or migration plan.

A migration away from hosted sync must replace both client storage assumptions and the server protocol/lifecycle. It needs a plan for users who return after months offline with pending changes. Exporting visible winning objects can also lose conflicts or metadata needed for recovery. The tested branch/merge example in [Nosql Databases Complete](nosql-databases-complete.md) explains why representation and synchronization are separate projects.

## Encryption is a key lifecycle, not one database option

SQLCipher encrypts supported database storage under its configuration, but the application still owns key generation, storage, access, backup, restore, rotation and loss handling. Its [Android guide](https://www.zetetic.net/sqlcipher/sqlcipher-for-android/) and [current source README](https://github.com/sqlcipher/sqlcipher-android) describe native-library initialization and the `SupportOpenHelperFactory` integration path. Do not build a fictional Room factory around unrelated classes or assume an Android support-helper adapter works with every KMP driver.

Android Keystore protects cryptographic keys, not arbitrary bearer strings or a database passphrase merely by naming them “in Keystore.” A design can wrap an encryption secret with an appropriate protected key, subject to device, backup and authentication policies. The previously reviewed security chapter also records the deprecation of security-crypto APIs; the old `EncryptedSharedPreferences`/`MasterKey` recipe is not a universal current default.

On Apple platforms, [Keychain accessibility/protection](https://support.apple.com/guide/security/keychain-data-protection-secb0694df1a/web), file Data Protection, device backup and synchronization classes have distinct behavior. [Android Keystore guidance](https://developer.android.com/privacy-and-security/keystore) likewise describes device/configuration-dependent protection. Neither platform makes every secret inaccessible to a compromised application that is authorized to use it.

Persist a recoverable key reference under a deliberate policy before treating database creation as complete. Restoring an encrypted file without its required key is not repaired by deleting the file and generating another key. Test database/key backup compatibility, device migration, locked-device background access, sign-out, rotation failure and key invalidation. Include WAL/sidecars, temporary copies, exports, logs and attachments in the data-handling analysis. No encryption integration or hardware-key runtime test is claimed here.

## Optimize the measured client work and test the lifecycle

WAL, batching, indexes and background work are mechanisms rather than mandatory magic settings. A small workload can fit rollback journaling; WAL can improve reader/writer concurrency but still has writer contention, checkpoint and durability choices. A fixed speedup, library size, database-size ceiling or percentage of crashes was not supported by the old chapter's evidence. [Sql Databases Complete](sql-databases-complete.md) supplies actual snapshot, checkpoint, replacement and synchronization-setting experiments.

Measure cold/open and warm query behavior, decoding/materialization, observed-result recomputation, main-thread work, write bursts, memory, battery and disk growth under the actual app lifecycle. Large local imports can still block a serial executor even when callers use suspend/async syntax. Batch boundaries must fit memory, cancellation, transaction duration and retry behavior, not simply maximize the number of rows per call.

The [offline-first architecture guide](https://developer.android.com/topic/architecture/data-layer/offline-first) is a useful primary reading route, paired with actual framework transaction/migration documentation. A local read source should improve resilience while still showing empty, stale, pending, rejected and unavailable states honestly. CRDTs and event sourcing can help particular designs, but neither automatically supplies delivery, authorization, storage recovery, or every business invariant.

To reproduce the native checks, compile both linked Swift files with `swiftc -swift-version 6 -warnings-as-errors -parse-as-library`, then pass the resulting binary paths to `check_mobile_apple.py` using `--swiftdata` and `--coredata`. The runner owns private directories, launches fresh migration/reopen processes, disables CloudKit in SwiftData, and removes its stores. The standard-library outbox tests run through unittest discovery in `examples/`. These checks establish their named boundaries rather than certifying an entire mobile product.

1. A note is visible in the UI, but the app stops before a worker runs. Identify the durable local facts that distinguish a recoverable pending edit from lost work.
2. A Core Data child saves successfully while its parent has not saved. Explain what another store-backed context can observe and what “saved” should mean in that screen.
3. An older upload is acknowledged after a newer local edit. Explain which operation can be cleared and why the new body may still conflict with the server version.
4. An upgrade adds a field with default `false`. Explain why that default alone cannot establish a server-acceptance or authorization fact for legacy rows.
5. An encrypted backup opens without its key after device migration. Separate key availability, database integrity, local pending work and recovery policy before proposing a reset.
6. A library advertises KMP or sync support. List the driver, generated-code, transaction, migration, authentication and operating-system behaviors that still require your own target-specific evidence.

Continue to [Android Data Persistence](../../200-platforms/android/08-data/android-data-persistence.md), [Ios Core Data](../../200-platforms/ios/06-data/ios-core-data.md), [Kmp Sqldelight Database](../../200-platforms/kotlin-multiplatform/05-libraries/kmp-sqldelight-database.md), [Cross Data Persistence](../../200-platforms/cross-platform/04-platform/cross-data-persistence.md) and [Android Architecture](../../200-platforms/android/01-fundamentals/android-architecture.md) for platform implementation depth. Their links identify the learning route, not a claim that every target is already reviewed. [Cloud Databases Complete](cloud-databases-complete.md) and [Aiml Databases Complete](aiml-databases-complete.md) develop the next specialized database contexts in the ongoing whole-vault work.
