---
title: "Database Backup and Recovery: Prove the Recovery Path"
created: 2025-12-22
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/databases
  - backup
  - recovery
  - disaster-recovery
  - postgresql
  - type/concept
  - level/intermediate
related:
  - "databases-overview.md"
  - "databases-replication-sharding.md"
  - "../cloud/cloud-disaster-recovery.md"
  - "database-internals-complete.md"
prerequisites:
  - "databases-transactions-acid.md"
  - "databases-replication-sharding.md"
reading_time: 28
difficulty: 6
lang: en
---

# Database Backup and Recovery: Prove the Recovery Path

A backup is one input to recovery. To restore service, an operator also needs a usable database version, the right recovery history, keys and permissions, enough infrastructure, and a way to establish that the recovered data is the intended data. A successful copy command proves much less than a successful application-level recovery drill.

Consider a publishing service whose latest deployment accidentally deletes its documents. A healthy replica can faithfully reproduce that deletion. A backup taken yesterday preserves older data, but omits today's valid work. Point-in-time recovery can combine a suitable physical backup with later write-ahead log records to stop before the deletion, provided that the required history is complete and the target is reachable. It restores the database state at that boundary, including the consequences for other transactions; it does not selectively undo one harmful statement while preserving every later good change.

Read [Database Internals Complete](database-internals-complete.md) for WAL and crash recovery and [Databases Replication Sharding](databases-replication-sharding.md) for failover and durable acknowledgements. The executable lab in this chapter uses PostgreSQL 17.11, including native incremental backups. Primary documentation was checked on 2026-10-28; the retrieved current PostgreSQL manual identifies itself as version 18.

## Define the loss and outage objectives separately

The **recovery point objective**, or RPO, specifies how far back in time the organization can tolerate losing recoverable data after a particular disruption. The **recovery time objective**, or RTO, specifies the targeted time to restore the required service. Both need a defined scope. A database accepting connections is not necessarily a working checkout service, and restoring one database does not necessarily make its state consistent with an external payment system.

Suppose an incident happens at 14:00 and the latest independently recoverable transaction is from 13:55. The demonstrated recovery-point gap is five minutes. A nightly full backup does not necessarily imply a day of loss if a complete later WAL archive exists. Conversely, a backup scheduled every hour does not prove a one-hour recovery point if the last three jobs failed or the repository is inaccessible under the incident's failure conditions.

Measure the outage from the agreed event boundary through detection, decision, provisioning, data transfer, recovery processing, validation, and routing or application restart. Some phases overlap, but none should disappear from the budget. At a sustained 100 MB/s, transferring 500 GB takes about 5,000 seconds, or 83 minutes, using decimal units. That excludes decompression, storage contention, index creation, log replay, validation, and application warm-up. A restore plan that consumes the entire RTO in ideal transfer time has no operational margin.

Neither objective follows automatically from a product choice. A standby can shorten recovery after a machine failure, but it can already contain a damaging deletion. Synchronous replication can protect acknowledged writes against specified failures when promotion respects the acknowledgement policy; it is not a universal zero-loss guarantee against deletion, credential compromise, or loss of all acknowledged copies. Set objectives for named scenarios and then test those scenarios.

## Choose the representation you need to recover

| Representation | What it preserves | Useful recovery role | Dependencies to retain |
|---|---|---|---|
| Logical dump | Schema and data expressed through logical objects | Migration, selective restoration, an additional recovery representation | Roles and ownership decisions, compatible SQL/extensions, restore capacity |
| Physical base backup | A coordinated copy of cluster files | Starting a compatible cluster and replaying WAL | Required WAL, tablespaces, matching storage/version assumptions |
| Physical incremental backup | Changed relation blocks plus other required files and metadata | Reducing repeated backup transfer and storage | The predecessor chain, manifests, reconstruction tooling, WAL |
| Continuous WAL archive | Recovery history after and during a base backup | Extending a physical backup to reachable later recovery targets | A suitable base, a gap-free required log range, timeline history |
| Coordinated storage snapshot | A storage-level image under defined consistency rules | Fast capture or provisioning in an appropriate architecture | All relevant volumes and PostgreSQL consistency/recovery requirements |

These categories do not imply fixed speed rankings. A logical restore may rebuild indexes and constraints, while a physical restore copies their existing representation. Compression, parallelism, object counts, bandwidth, storage, and the amount of WAL can dominate different phases. “Use logical below 100 GB and physical above it” is not a general design rule.

A live recursive copy of a PostgreSQL data directory is not a coordinated physical backup: files can be copied at incompatible points in their updates. Use supported backup APIs or a snapshot procedure whose consistency assumptions cover the database, WAL, and tablespaces. A backup's “hot” or “cold” description refers to whether the source is running during capture; it is separate from whether a standby accepts queries or is ready for failover.

### Logical dumps are consistent exports, not copies of everything

`pg_dump` takes a consistent snapshot of one database while ordinary activity continues. A plain dump is SQL text consumed by `psql`; custom and directory formats are archive formats consumed by `pg_restore`. A custom-format dump is therefore not something to inspect as a plain SQL file. Directory format supports parallel dumping; custom and directory archives support parallel restoration under the documented restrictions. [The pg_dump manual](https://www.postgresql.org/docs/current/app-pgdump.html) and [pg_restore manual](https://www.postgresql.org/docs/current/app-pgrestore.html) describe the options.

A database dump does not include cluster-wide roles and tablespaces as complete global definitions. Capture those separately, for example with `pg_dumpall --globals-only`, and decide how ownership and privileges should be mapped during restoration. Multiple database dumps are not automatically one atomic snapshot of the whole cluster. Extension definitions in a dump also do not supply the extension's executable libraries on the target host.

Selective restoration needs dependency awareness. Restoring one table can require its type definitions, sequences, referenced rows, and application interpretation. Copying old orders into a live database with newer customers or reused identities can violate invariants even when the import command succeeds. A safer recovery pattern is often to restore into an isolated environment, inspect the historical records, then perform a separately designed reconciliation into the live system.

A logical dump is often useful across major versions, but compatibility is directional and subject to documented client/server and SQL behavior. Test the intended upgrade path. Physical files are not a substitute for a major-version upgrade procedure. A usable dump can also contain executable SQL chosen by its source's administrators; restoring an untrusted archive is not a harmless data-only operation.

The lab uses a custom-format dump, restores it into a new empty database, verifies a known row, and verifies that an invalid row is rejected by the restored constraint. It separately captures a fixture role in the global dump. Restoration uses `--exit-on-error`; a process that continues past errors should not be reported as a clean recovery merely because it reaches the end of its input. Restoring the same archive twice into the same populated target is not a sound way to measure a second clean restore.

### Physical backups include a consistency boundary

`pg_basebackup` coordinates a physical backup of the cluster. Its WAL options determine how the WAL needed to make that backup consistent is obtained. The lab uses plain format with `-X stream`, retaining the required WAL during the backup. A fast checkpoint makes this tiny disposable experiment bounded; on a busy server, that choice can create an I/O burst and needs an operational decision.

The earliest usable recovery state is constrained by backup consistency. A backup that finishes after the desired historical target cannot necessarily be replayed backward to that target. Start from a suitable earlier backup and replay forward through a continuous required history. Tablespaces and configuration located outside the data directory require deliberate handling, and recovery hosts must have compatible binaries, extensions, file ownership, and storage layout.

`pg_verifybackup` checks a manifest and backup contents and, for supported formats, the WAL needed to make the backup consistent. It catches many missing or changed files, but cannot prove all the checks a running server and application will perform. The lab verifies a physical backup, deliberately changes its copied `PG_VERSION` file, and confirms that verification rejects it. It then actually starts a restored cluster. [Backup verification](https://www.postgresql.org/docs/current/app-pgverifybackup.html) explicitly recommends test restores in addition to file verification.

Checksums also do not establish that a backup is the desired business state, or that a hostile actor has not replaced both data and its manifest. Protect repository access and metadata as well as checking integrity. A verified backup containing yesterday's already-corrupted application data is still the wrong recovery point for an earlier corruption.

## Native incremental backups introduce a dependency chain

PostgreSQL 17 introduced native incremental physical backups through `pg_basebackup --incremental`, using the manifest of a previous backup. The server needs WAL summaries covering the required interval to identify changed blocks. Summaries are metadata about changes; they are not a replacement for the WAL required for recovery. If the required summaries are unavailable, a later incremental backup cannot simply infer the missing history. [PostgreSQL's incremental-backup documentation](https://www.postgresql.org/docs/17/continuous-archiving.html#BACKUP-INCREMENTAL-BACKUP) describes the prerequisites.

An incremental directory can contain files named `INCREMENTAL.*` that require reconstruction. It is not directly interchangeable with a normal data directory. `pg_combinebackup` consumes the necessary predecessor backups in order and writes a synthetic full backup suitable for subsequent use. Keeping an incremental while deleting its required predecessor can make it unusable. The [combination tool](https://www.postgresql.org/docs/current/app-pgcombinebackup.html) defines the chain and manifest requirements.

The lab enables WAL summarization, takes a full base backup, inserts another document, takes an incremental referencing the base manifest, and combines the chain. It verifies the resulting backup and starts a separate cluster from it, checking that both documents are present. This establishes the native workflow on the tested version; it does not benchmark the space or transfer benefit of a large production database.

Backup tools may use different definitions and implementations of incremental and differential backups. A differential commonly depends on a full backup, while an incremental can depend on the immediately preceding relevant backup. File-level versus block-level changes, compression, bundling, and repository deduplication can further change the physical representation. Read the chosen tool's dependency and expiration rules instead of applying a generic deletion schedule to every repository.

## WAL archiving is a delivery protocol with a correctness contract

PostgreSQL normally archives completed WAL segments. Segment size is commonly 16 MiB, but it is configurable at cluster initialization; it is not an immutable constant. `archive_timeout` can force segment switching when there is activity, helping bound the time before a partly filled segment becomes archivable. It does not guarantee repository availability, upload completion, zero backlog, or a business RPO. Early-switched segments can also occupy a full segment's storage before compression.

The archive command must report success only after it has met the repository's durability contract. PostgreSQL may then recycle the source segment. A command that exits successfully before an asynchronous upload is durable can create an unrecoverable gap. A command must also handle retries: an identical already-stored segment should be acceptable, while a different payload under the same archive identity must not silently overwrite the earlier object. See [continuous archiving](https://www.postgresql.org/docs/current/continuous-archiving.html) for the required exit-status and collision behavior.

A bare `cp %p /archive/%f` leaves important questions unanswered: can it overwrite another cluster's object, expose a partially copied file, or acknowledge before persistence? The lab's [local archive helper](examples/archive_file.py) writes a temporary file, flushes it, atomically publishes a hard link without overwriting an existing name, and flushes the directory. Identical retries succeed; conflicting bytes fail. Four tests exercise publication, retry, collision refusal, and a missing source. This is a local-filesystem teaching helper, not an object-storage client or a substitute for a maintained backup tool.

Archive identities need cluster and timeline context. Separate unrelated clusters' namespaces, retain timeline-history files, and make repository ownership explicit. Monitor the oldest unarchived work, failures, backlog, retained WAL, and free space. A repeatedly failing archive command can cause WAL accumulation until the source runs out of space. Suppressing the error or deleting required WAL makes the monitoring graph look better while damaging recovery.

Retention must preserve a recovery graph, not just files newer than an arbitrary date. For each retained recovery window, keep a usable base or complete incremental chain and the WAL needed to reach its supported targets. A policy retaining four weeks of bases but only seven days of necessary WAL may preserve some individual backups while destroying the promised four-week PITR window. Let the backup catalog manage dependencies and validate expiration behavior before relying on it.

## Reach the intended target, then decide whether to resume writes

PostgreSQL can target a time, transaction ID, LSN, or named restore point under the relevant recovery settings. A named point is useful before a planned risky operation, but it cannot be created retroactively before an accident. Time targets require an unambiguous timezone and careful interpretation of transaction boundaries; a transaction can start before the target and commit afterward. Transaction IDs are assigned before commit and do not provide a simple wall-clock commit order.

A restore begins from the chosen backup, obtains WAL through `restore_command`, and runs with `recovery.signal` present. A restore command must return failure for an unavailable requested file; it must not fabricate success or conceal corruption. The correct recovery timeline matters after earlier promotions or recoveries because history can branch. Choose a timeline consistent with the incident and backup lineage rather than assuming that the numerically latest history is always the desired one. [Recovery-target settings](https://www.postgresql.org/docs/current/runtime-config-wal.html#RUNTIME-CONFIG-WAL-RECOVERY-TARGET) define inclusivity, timelines, and target actions.

```mermaid
flowchart LR
    B[Consistent base backup] --> W[Replay complete WAL history]
    W --> T[Reach named target before deletion]
    T --> P[Pause and inspect recovered rows]
    P --> D{Correct business state?}
    D -->|Yes| N[End recovery and begin new history]
    D -->|No| R[Choose another valid target<br/>and restore again]
```

For the lab, the recovery configuration uses this target action:

```conf
recovery_target_name = 'before_mistake'
recovery_target_action = 'pause'
```

The runner writes an owned local `restore_command`, creates `recovery.signal`, and starts the restore on its own private socket. It waits until replay is actually paused at the target, checks that three documents exist, and confirms that writes are still rejected. The original source has zero documents after the deliberate deletion. This proves that the restore includes valid work after the base backup while excluding the later deletion.

Calling `pg_wal_replay_resume()` after the configured target has been reached ends this targeted recovery and allows a new writable history; it does not mean “ignore the target and apply the harmful remainder.” The lab then inserts a fourth document into that recovered history. Choosing `promote` instead of `pause` automates the transition but removes that inspection opportunity. A `shutdown` action has its own restart/configuration handling and should be tested in the selected workflow.

Readiness is a weaker condition than target completion. In the negative case, the runner asks for a restore-point name that was never created. PostgreSQL can briefly become available for hot-standby reads after reaching a consistent state, then fail when recovery ends without reaching the configured target. The test waits for the failure and verifies its diagnostic. An open port or a successful `pg_ctl start` would have been the wrong success criterion.

PITR acts on the recovered physical cluster's history, not one selected business record. Before promoting it into service, reconcile external effects and dependent systems. Search indexes may need rebuilding, caches invalidation, event consumers repositioning, and application identifiers checked for reuse or divergence. If only a few deleted rows are needed, recovering a separate historical cluster and extracting those rows can avoid replacing the entire live history, but the merge still needs a correctness plan.

## Protect the recovery path from correlated failure

The 3-2-1 mnemonic encourages multiple copies, different storage arrangements, and an off-site copy. It is a useful design prompt, not a mathematical guarantee that three copies survive any two disasters. Three copies accessible through one compromised administrator account can be deleted together. Two nominal media types can still depend on the same power, storage controller, identity provider, or encryption key.

Offline or suitably immutable copies reduce some ransomware and accidental-deletion risks. Their retention modes, administrative overrides, encryption keys, and restore access need testing. An immutable encrypted object is unusable if the only key was lost with the production environment. Separate the authority to write backups from the authority to expire them where practical, and preserve a documented emergency access path under the failure assumptions.

Capture configuration and dependencies alongside data: server and extension versions, tablespaces, authentication rules, ownership mappings, repository configuration, deployment artifacts, and the location and recovery procedure for keys. Sensitive configuration and global-role dumps must be stored appropriately; committing every secret-bearing file to source control is not a recovery strategy. A schema-only dump can record extension declarations but does not package extension binaries or every external dependency.

Define retention from the period in which problems may be discovered as well as from storage cost. A corruption found a month later can predate every backup in a one-week retention window. Recovery exercises should include finding a usable point, not merely restoring the newest object. Longer retention also increases storage, access-control, and data-governance responsibilities, which should be explicit in the policy.

## Use maintained tools to manage the repository and its lifecycle

`pg_basebackup`, WAL archiving, and verification utilities provide important primitives. A production backup system also needs scheduling, catalogs, expiration, repository authentication, monitoring, and recovery procedures. **pgBackRest** combines full, differential, and incremental backup workflows with archive management and repository features. Its [user guide](https://pgbackrest.org/user-guide.html) explains stanzas, retention, repository encryption, restore behavior, and cloud-storage support. A short configuration example without those surrounding decisions is insufficient for a production recommendation.

**Barman** is another PostgreSQL backup and recovery manager, with capabilities depending on its version and selected backup method. The retrieved [Barman 3.20.1 user guide](https://docs.pgbarman.org/release/3.20.1/user_guide/) documents streaming, rsync, snapshot, and incremental backup paths. Test the chosen recovery workflow; the label “enterprise” does not establish suitability or replace an evaluation. Neither tool is a universal replacement for logical exports, nor does installing one prove that the recovery objectives are met.

Managed services move some responsibilities to a provider while retaining others for the operator. For example, [RDS point-in-time restoration](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html) creates a restored instance rather than silently rewinding the original. The application still needs validation and a connection/routing transition. Confirm the available restore window, region/account failure assumptions, encryption-key access, permissions, service quotas, and actual recovery time. Avoid carrying a provider's feature name into an unsupported promise about cross-region or cross-account recovery.

## Run a recovery drill that can fail meaningfully

From the vault root, with PostgreSQL 17 or later server and backup binaries on `PATH`:

```bash
python3 300-systems/databases/examples/postgres_recovery_lab.py
python3 -m unittest discover -s 300-systems/databases/examples \
  -p test_recovery_monitoring.py -v
```

The [recovery runner](examples/postgres_recovery_lab.py) passed fourteen checks on PostgreSQL 17.11: global-role capture, logical contents and constraints, physical verification, deliberate corruption rejection, incremental-file creation and combination, a running combined restore, an actual destructive source change, named-target pause and contents, read-only inspection, transition to a new history, and unreachable-target failure. It creates only owned private Unix-socket clusters, ignores inherited `PG*` connection settings, and stops and removes its clusters. Its local trust authentication is confined to private temporary sockets; it is not an example of network authentication policy.

An operational drill should identify its source, backup IDs, target, expected records and invariants, dependencies, and acceptance criteria before restoration. Measure elapsed phases and record failures as well as success. Check application behavior, ownership and privileges, extensions, sequences, constraints, and required integrations. Row counts and checksum agreement are useful but insufficient: equal counts can hide different rows, and a perfectly restored database can still be paired with the wrong application configuration.

Choose drill frequency according to risk and change rate. Exercise after material database, extension, backup-tool, credential, or storage changes; also test the failure of a normally available dependency. Restore into an environment that cannot accidentally send customer messages or duplicate external effects. A tiny local drill proves mechanisms and catches procedural errors, while a representative capacity drill is needed to establish an RTO.

Gray and Reuter's *Transaction Processing: Concepts and Techniques* develops recovery foundations, while Mohan and colleagues' ARIES work explains an influential WAL-based recovery design. PostgreSQL's specific recovery model should be read through its own manuals and [Database Internals Complete](database-internals-complete.md). Continue with [Databases Monitoring Security](databases-monitoring-security.md) for the signals and privileges protecting the recovery path, [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md) for wider infrastructure failures, and [Devops Incident Management](../devops/devops-incident-management.md) for incident coordination. [Cloud Databases Complete](cloud-databases-complete.md) and [Databases Overview](databases-overview.md) connect the topic to managed services and the rest of the database route.
