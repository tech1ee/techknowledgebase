---
title: "Database Monitoring and Security: Observe Work, Enforce Boundaries"
created: 2025-12-22
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/databases
  - monitoring
  - topic/security
  - postgresql
  - performance
  - type/concept
  - level/intermediate
related:
  - "databases-overview.md"
  - "database-design-optimization.md"
  - "../security/security-overview.md"
  - "../devops/observability.md"
  - "databases-backup-recovery.md"
prerequisites:
  - "databases-sql-fundamentals.md"
  - "databases-transactions-acid.md"
reading_time: 30
difficulty: 7
lang: en
---

# Database Monitoring and Security: Observe Work, Enforce Boundaries

A slow database request can be waiting for a connection, executing a costly plan, blocked behind another transaction, or waiting for storage. A successful query can also be a security failure if it returns another tenant's data. Monitoring asks what the system is doing and whether the service meets its contract; security determines which actions are permitted and which failure or compromise boundaries remain protected.

This chapter connects PostgreSQL statistics, lock diagnosis, privileges, row-level security, encryption, and audit evidence. The [local security experiment](examples/postgres_security_lab.py) uses real PostgreSQL 17.11 sessions and Node 25.4.0 with `pg` 8.23.1. Primary documentation was checked on 2026-10-28. The fixture has separate restricted logins and private Unix sockets; it exercises database authorization and query behavior, while the network authentication and TLS sections explain separately sourced deployment requirements.

## Begin with service symptoms and a resource hypothesis

An application needs measurements of successful and failed request latency, throughput, and correctness. Database metrics help explain those outcomes but do not replace them. A high cache-hit ratio does not establish that a checkout meets its latency objective, and low CPU usage does not establish that queries are progressing rather than waiting on locks.

Brendan Gregg's [USE method](https://www.brendangregg.com/usemethod.html) asks about **utilization**, **saturation**, and **errors** for each resource. Throughput is a useful additional workload measurement, not a fourth letter in USE. For CPU, utilization measures how busy it is; runnable work waiting for CPU indicates saturation. For a connection pool, occupied slots and queued acquisition requests answer different questions. For storage, capacity, latency, queueing, throughput, and errors each reveal a different limitation.

PostgreSQL's buffer-cache hit ratio is a reuse measurement rather than CPU or memory utilization. A shared-buffer miss may still be served by the operating-system cache. A lower hit ratio can be reasonable for a large sequential scan, while a high ratio can coexist with expensive CPU work or blocking. There is no universal requirement that every workload remain above 99%. Interpret the measure with query mix and the working set.

Track the resource boundaries that can stop the service: connection and worker capacity, transaction and lock age, temporary-file spills, data/WAL storage, archive backlog, replication progress, and vacuum/freeze health. Dead-tuple estimates are not exact physical bloat measurements. A long-lived snapshot can prevent cleanup even when the vacuum process is working. [Database Internals Complete](database-internals-complete.md) explains these mechanics, while [Databases Replication Sharding](databases-replication-sharding.md) explains why a single replication-lag number can be misleading.

## Know whether a measurement is a counter, gauge, or distribution

A cumulative transaction count is a counter. Compute a rate from a difference over a time interval and account for resets or a changed server identity. A reset interval with incomplete history is unknown, not evidence of zero activity. Current active connections are a gauge and should not be interpreted as a monotonically increasing event count. Latency percentiles require an appropriate distribution or individual measurements; they cannot be recovered from a mean alone.

The [monitoring arithmetic model](examples/monitoring_models.py) calculates reset-aware rates and distinguishes an empty cache-hit observation from a zero hit fraction. It also demonstrates why averages must be weighted. If one query group spends 100 seconds over 100 calls and another spends 100 seconds over one call, the combined mean is $200/101$ seconds, about 1.98 seconds. Averaging the two group means gives 50.5 seconds and answers a different question. Neither value gives the 99th percentile.

Keep units explicit. PostgreSQL execution-time statistics are commonly reported in milliseconds; a monitoring system may expose seconds. A rate of accumulated query-seconds is aggregate execution time per elapsed second, not the duration of one query. Concurrent requests can make it exceed one without implying an impossible clock measurement. Likewise, execution time can include waiting and is not simply CPU consumption.

The [PostgreSQL statistics manual](https://www.postgresql.org/docs/current/monitoring-stats.html) explains update timing, snapshot behavior, permissions, and field definitions. Some cumulative statistics are updated when work completes and may be cached within an observing transaction. Repeatedly querying from one long observer transaction can therefore produce a misleadingly static view. Record reset timestamps and observation windows, and use a suitable fresh snapshot when diagnosing changes.

## Use aggregate query statistics to choose the next investigation

`pg_stat_statements` groups normalized statement executions and exposes call counts, elapsed execution totals, rows, and block activity. It requires compatible extension installation and preload configuration; `CREATE EXTENSION` alone does not replace the server startup requirement. Its tracking settings, entry limits, eviction, and permissions determine what is actually visible, so “it records every query forever” is false.

The diagnostic in [Database Design Optimization](database-design-optimization.md) uses current fields such as `total_exec_time` and `mean_exec_time`. Rank by aggregate time when looking for a large share of workload cost, by frequency when looking for repeated round trips, and by a carefully interpreted latency distribution when investigating user-visible tail latency. A normalized statement can cover both a small tenant and a large tenant, so its average can hide parameter-sensitive behavior.

Block hits and reads help characterize work, but a read is not necessarily a physical disk access. Temporary blocks indicate spill-related work that may warrant investigating memory and query shape. Checkpoint, WAL, and vacuum activity also consume resources outside the apparent foreground query. An index change that improves one read can increase write and maintenance work elsewhere.

Use `EXPLAIN` and, in a suitable environment, `EXPLAIN (ANALYZE, BUFFERS)` to test the hypothesis suggested by the statistics. The latter executes the statement. It is a plan and execution observation, not a distributed trace or a risk-free production inspection. Application traces should separately connect pool acquisition, database calls, retries, and other service dependencies. A query ID is useful correlation data within its documented scope, not a globally permanent identity across all servers and versions.

Resetting query statistics is a state change that destroys part of the observation window. Do it deliberately when a controlled measurement requires it, not as a routine first step during an incident. Preserve the evidence needed to compare before and after a deployment.

## Read session state and wait state together

`pg_stat_activity` reports sessions and their current or most recent activity. The session state `active` does not mean “currently consuming CPU”: an active statement can be waiting for a lock or I/O. An `idle in transaction` session is not executing a statement, but can still retain locks or an old snapshot. An ordinary `idle` pooled connection has different implications.

This query separates statement age from transaction age for client backends:

```sql
SELECT pid, usename, application_name, state,
       wait_event_type, wait_event,
       clock_timestamp() - query_start AS statement_age,
       clock_timestamp() - xact_start AS transaction_age
FROM pg_stat_activity
WHERE backend_type = 'client backend'
  AND pid <> pg_backend_pid()
ORDER BY xact_start NULLS LAST;
```

For an idle session, `query_start` refers to its last query rather than a currently running statement; interpret the age with `state`. `clock_timestamp()` supplies the current wall time rather than a transaction-fixed `now()`. Permissions may hide other users' details. A dedicated monitoring role using appropriately scoped predefined privileges is preferable to distributing superuser credentials. [Predefined monitoring roles](https://www.postgresql.org/docs/current/predefined-roles.html) explain the access supplied by `pg_monitor` and its related roles.

To identify lock blockers, use the database's blocking relationship rather than guessing from a large joined lock table:

```sql
SELECT blocked.pid AS blocked_pid,
       blocked.application_name AS blocked_application,
       blocking.pid AS blocking_pid,
       blocking.state AS blocking_state
FROM pg_stat_activity AS blocked
JOIN pg_stat_activity AS blocking
  ON blocking.pid = ANY(pg_blocking_pids(blocked.pid))
WHERE blocked.wait_event_type = 'Lock';
```

The local experiment starts one transaction that updates a row and then waits for its next command. Another session attempts to update the same row. The monitoring connection observes the second session as active with a lock wait and the first as idle in transaction. The blocker is therefore the session that appears to be doing less foreground work.

```mermaid
sequenceDiagram
    participant H as Holder
    participant W as Waiter
    participant M as Monitor
    H->>H: BEGIN and update row
    H->>H: Wait for next command<br/>transaction remains open
    W->>W: Update same row waits
    M->>W: Inspect state and blocking PID
    M->>H: Identify idle transaction holding lock
    M->>W: Cancel this fixture statement
    W-->>M: SQLSTATE 57014<br/>connection remains usable
    H->>H: ROLLBACK releases lock
```

`pg_cancel_backend()` requests cancellation of the current statement; `pg_terminate_backend()` terminates the session. Neither should be applied indiscriminately to every old session. Understand the owner, operation, transaction state, retry behavior, and expected impact first. The fixture cancels only its known waiter and verifies SQLSTATE `57014`, continued connection use, and release of the holder's uncommitted change after rollback. Inside an explicit transaction, an error may leave that transaction aborted until rollback even though the connection itself remains alive.

## Alerts should identify an actionable condition

Alert on user impact and on credible precursors to failure. A low-space warning should measure available bytes on the actual filesystem or volume holding data, WAL, or temporary files. `pg_database_size()` divided by an invented `data_directory_size` setting is not a filesystem-capacity measurement. The [node exporter](https://github.com/prometheus/node_exporter) exposes filesystem measurements on supported systems; labels, mount selection, reserved space, and exporter versions need to match the deployment.

A connection alert should consider usable capacity, reserved access, pool queues, and sustained demand. An arbitrary count of one hundred has little meaning across different deployments. Replication alerts should distinguish stale reads, retained WAL, and replica eligibility, while archive alerts should connect failure/backlog to the recovery objective. An old last-replayed timestamp on an idle replica is not by itself proof of a freshness problem.

Prometheus expressions must use metrics that the installed exporter actually emits. A rule can parse correctly while matching no series because its metric or labels were guessed. Validate syntax and representative series, then test firing and resolution. The [alerting-rule documentation](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) explains persistence through `for` and labels; that duration is a policy choice, not a substitute for an incident response.

Every actionable alert needs an owner and a next diagnostic step. Include the affected instance, failure boundary, and relevant context without exposing sensitive query text. Test missing telemetry as well as threshold crossings. An exporter that cannot connect to the database can otherwise leave a dashboard looking calm because no fresh values are arriving.

## Separate connection authentication from database authorization

Network controls determine which clients can reach the server. PostgreSQL's `pg_hba.conf` selects an authentication rule from connection type, address, database, and role. The first matching rule is used; authentication failure does not fall through to a later rule. A `hostssl` entry permits matching TLS connections, but an earlier or separate broad `host` entry can still permit non-TLS traffic. Adding one secure-looking line does not establish the whole policy. [Client authentication rules](https://www.postgresql.org/docs/current/auth-pg-hba-conf.html) define this behavior.

SCRAM-SHA-256 is the preferred password authentication method among PostgreSQL's documented password mechanisms, subject to client compatibility. The retrieved current manual marks MD5 password support deprecated. Changing `password_encryption` affects newly set passwords; it does not magically rewrite every existing verifier. Plan credential rotation and client compatibility together. [Password authentication](https://www.postgresql.org/docs/current/auth-password.html) explains the transition.

Authentication answers which database identity connected. Authorization answers which actions that identity can perform. The runtime role should receive the privileges its workload needs on specific objects. Schema `USAGE`, table privileges, sequence privileges where required, function execution, and database connection privileges are separate. `GRANT ALL ON DATABASE` does not grant all table privileges, and granting `CREATE` on a schema does not make a migration role owner of every existing table.

Owners can alter or drop their objects and control their policies, so application runtime access should normally be separate from object ownership and migration authority. A read-only reporting role and a monitoring role also need different access: reading business tables is not the same privilege as reading statistics. [Object privileges](https://www.postgresql.org/docs/current/ddl-priv.html) define these distinctions.

Default privileges apply to future objects created by the specified/current creator role under the documented scope. They do not retroactively fix existing tables, nor automatically inherit every role membership's default policy at object creation. An application can therefore work until a migration creates a new table under a different owner. Review grants and ownership as part of migration verification. [Default privileges](https://www.postgresql.org/docs/current/sql-alterdefaultprivileges.html) provide the exact rules.

## Row-level security adds a predicate, not an identity provider

Row-level security, or RLS, can filter rows and reject writes even when an application query omits a tenant predicate. It supplements ordinary privileges: a role still needs permission to access the table. When RLS is enabled and no applicable policy exists, ordinary access is default-deny. Policies can apply to specific commands and roles.

The fixture uses a single policy on `lesson.document`:

```sql
CREATE POLICY tenant_rows ON lesson.document
USING (
    tenant_id = nullif(current_setting('app.tenant_id', true), '')::integer
)
WITH CHECK (
    tenant_id = nullif(current_setting('app.tenant_id', true), '')::integer
);
```

`USING` determines which existing rows can be seen or targeted. `WITH CHECK` constrains the row being inserted or the new row produced by an update. The missing-setting argument and `nullif` make absent or reset-to-empty context evaluate without matching tenant rows in this integer example. Malformed nonempty context produces an error; it is not a reason to allow broader access. The surrounding fixture creates the table, role grants, and enabled RLS state before this statement.

```mermaid
flowchart LR
    Q[Statement under a database role] --> G{Object privilege granted?}
    G -->|No| X[Reject]
    G -->|Yes| P[Apply policies for this command]
    P -->|Existing rows| U[USING selects visible or target rows]
    U --> R[Permitted read or existing target]
    P -->|New row| C{WITH CHECK accepts new row?}
    C -->|No| X
    C -->|Yes| W[Accept permitted write]
```

The diagram describes an ordinary role subject to the policy; read-only statements do not take the new-row branch. The [RLS documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) and [policy reference](https://www.postgresql.org/docs/current/sql-createpolicy.html) define command-specific behavior.

A tenant setting is only as trustworthy as the component allowed to set it. The restricted application login in the lab can set `app.tenant_id` to another value and then see that tenant's rows. This deliberately demonstrates that a mutable session setting is not authenticated identity. Such a policy can defend against accidentally missing a filter when trusted application code derives the context from authenticated authorization; it does not isolate mutually hostile direct SQL users who can choose that same context. Stronger boundaries require an identity and privilege design that those users cannot forge.

For a shared connection pool, set context locally within the transaction on the same checked-out connection, before relevant queries. The fixture uses parameterized `set_config(..., true)` and verifies that transaction-local context expires afterward. A session-wide `SET` can survive release to the next borrower. Clearing a setting is useful hygiene, but it does not repair a design that trusts caller-supplied tenant identity. [Database Design Optimization](database-design-optimization.md) demonstrates the underlying pool behavior.

### Test the bypasses and combinations explicitly

Table owners normally bypass RLS. `FORCE ROW LEVEL SECURITY` makes an ordinary owner subject to it, but superusers and roles with `BYPASSRLS` still bypass the row-security system. The fixture verifies all three cases. The owner also retains authority to change policy, so using the owner as the runtime identity defeats the intended separation even when one query appears filtered.

Multiple permissive policies combine through `OR`; adding a broad `USING (true)` read policy can widen access unexpectedly. Restrictive policies constrain applicable permissive access through `AND`, but do not independently grant access without a permissive policy. The experiment temporarily adds a broad policy to demonstrate the exposure, then adds a restrictive tenant guard and observes the narrower result. It removes those temporary policies afterward.

RLS does not govern every operation. Table-wide `TRUNCATE` and `REFERENCES` privileges are outside its row filtering, and integrity checks can expose information through errors. The runtime role in the lab is denied `TRUNCATE` by ordinary privileges. Views, privileged functions, partition access paths, backup identities, and replication paths deserve separate review rather than assuming every route has the same current role and policy context.

A `SECURITY DEFINER` function executes with its owner's privileges and can deliberately cross a boundary. Its implementation needs a trusted `search_path`, controlled inputs, and restricted execution grants. PostgreSQL's [function-security guidance](https://www.postgresql.org/docs/current/sql-createfunction.html) explains why writable schemas and the temporary schema must not let an attacker replace referenced objects, and why default `PUBLIC` execution rights may need revocation in the creation transaction. RLS is not a substitute for reviewing those privileged entry points.

## Parameter binding preserves the boundary between data and SQL

A query template and its bound values are separate inputs to the database protocol. The fixture sends a title containing quotes, a Boolean expression, and a destructive-looking statement as a parameter. It returns no matching rows and leaves the table intact. The text is a value, not an extension of the SQL grammar.

This does not mean that parameter binding handles every dynamic fragment. Table names, column names, and sort keywords generally need an allowlisted structural choice or the driver's safe identifier-composition mechanism. Concatenating an untrusted identifier into a query is not repaired by binding its other values. An ORM's raw-query escape hatch can also reintroduce injection. [OWASP's SQL injection prevention guidance](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) distinguishes parameterized values, safe structural choices, and least privilege.

RLS may limit the damage of a query-construction bug under a properly constrained identity, but it is not SQL injection prevention. Injection can alter the query's behavior within granted privileges, call accessible functions, change writable session state, or consume resources. Use both a safe query interface and a deliberate privilege boundary, then test unauthorized operations rather than relying on a slogan such as “the ORM makes it safe.”

## Encryption protects a particular exposure boundary

TLS protects data in transit when the client and server negotiate the intended connection and authenticate the endpoint appropriately. With libpq, `sslmode=verify-full` verifies the certificate chain and server hostname against the configured trust. `sslmode=require` is not a clear substitute for explicit hostname verification; its compatibility behavior around an existing root certificate should not be relied upon as policy. [libpq TLS documentation](https://www.postgresql.org/docs/current/libpq-ssl.html) explains the modes.

Server-side TLS configuration, client trust roots, hostname/SAN matching, credential rotation, and network access rules must agree. Encrypting traffic to an unverified endpoint can leave a man-in-the-middle opportunity. Password challenge-response such as SCRAM also does not encrypt all subsequent query data by itself. A private local Unix socket has a different protection boundary from a remote TCP connection; the lab deliberately uses the former and makes no TLS-handshake claim.

Disk or filesystem encryption protects storage under its stated key and access assumptions, such as loss of an unmounted device. Once mounted, the operating system presents decrypted data to authorized processes. It does not stop a database administrator from issuing an allowed query, nor automatically encrypt an exported dump, a copied log, or a backup stored elsewhere. [PostgreSQL encryption options](https://www.postgresql.org/docs/current/encryption-options.html) explain the distinction.

Transparent data encryption is also a distribution/version-specific capability. Do not imply that every stock PostgreSQL installation has an interchangeable built-in TDE switch. For example, the current [Percona pg_tde documentation](https://docs.percona.com/pg-tde/) states that it relies on Percona Server for PostgreSQL patches and is packaged with its supported distribution. Evaluate coverage of table/index/WAL/temp data, backup behavior, key rotation, and restore dependencies for the actual implementation.

Server-side `pgcrypto` receives plaintext and keys while executing its functions. Keeping the key in an application configuration file does not prevent a privileged server operator from encountering it when the application sends it to that server. The [pgcrypto documentation](https://www.postgresql.org/docs/current/pgcrypto.html) explicitly requires trust in system and database administrators for this use; if that is outside the threat model, encryption must occur outside that trust boundary. The fixture encrypts and decrypts dummy text through server-side functions to make the boundary tangible.

Client-side or application-level encryption can keep plaintext keys away from the database, but it changes search, indexing, validation, key recovery, and rotation. Deterministic representations or auxiliary search tokens can leak equality or other patterns. Encryption should therefore be designed around the data's use and threat model, not presented as a universally free layer that makes every compromised administrator harmless. Password verification also needs a password-hashing design rather than reversible encryption merely because an encryption function is available.

## Audit evidence is different from performance telemetry

`pg_stat_statements` aggregates execution statistics. It is not a complete chronology of who changed every business record. A slow-query log captures executions selected by a threshold, not every security-relevant operation. Application traces connect request activity but may be sampled. Audit requirements need their own event model and coverage decisions.

pgAudit supplies detailed database audit logging under configured statement classes and object settings. It requires compatible installation and preload configuration; `CREATE EXTENSION` participates in its DDL auditing setup. Its [project documentation](https://github.com/pgaudit/pgaudit) explains parameter logging, role behavior, limitations, and configuration. Decide which events are needed and where they are retained, then test those events, including denied attempts where the relevant facility supports them.

A logged statement is not necessarily a committed business effect. A later rollback can undo its database changes, while an attempted operation may still be useful audit evidence. Correlate database events with transaction outcomes and authenticated application identities without assuming that a shared database login identifies the human actor. Privileged operators can also affect local logging, so an evidence design may require independent collection, restricted retention controls, and detection of gaps.

Logs can contain secrets in SQL literals, bound parameters, errors, object definitions, or application annotations. Changing `log_statement` from `all` to `ddl` is not automatic redaction: DDL and other configuration statements can contain sensitive values too. Parameter binding prevents SQL grammar injection but does not guarantee that parameters are never logged. Configure logging and parameter limits deliberately, test representative sensitive flows with dummy values, and protect the resulting logs as sensitive data.

A legal or contractual audit requirement cannot be reduced to “install pgAudit and compliance is complete.” Determine required events, access restrictions, retention, deletion rules, and evidence integrity in the actual context. This chapter establishes technical capabilities and boundaries rather than certifying a deployment against a regulation.

## Reproduce the boundary tests

Install the pinned Node driver in a disposable directory, then run the owned-cluster fixture from the vault root:

```bash
npm install --prefix /tmp/tech-security-runtime --ignore-scripts --no-audit --no-fund pg@8.23.1
python3 300-systems/databases/examples/postgres_security_lab.py \
  --node-pg /tmp/tech-security-runtime/node_modules/pg
python3 -m unittest discover -s 300-systems/databases/examples \
  -p test_recovery_monitoring.py -v
```

The [Node contract](examples/postgres_security_contract.cjs) passes twenty-six actual checks: denied table access and owner-role escalation, default-deny RLS, missing context, tenant filtering, rejected cross-tenant insertion and movement, hidden foreign rows, an allowed update, denied truncate/DDL, owner and superuser behavior, permissive/restrictive composition, mutable-context impersonation, context expiry, bound hostile-looking data, table survival, server-side encryption, observed blocking, targeted cancellation, connection reuse, and rollback. The helper creates separate application and denied logins inside a private temporary cluster and removes it after stopping the server. No user database or external service is contacted.

The eleven standard-library tests combine four archive-publication cases from [Databases Backup Recovery](databases-backup-recovery.md) with seven monitoring-arithmetic cases. They verify units and negative cases; they do not validate a particular exporter, alert deployment, TLS configuration, or audit collector. Extend the real fixture with the privilege and context transitions your application actually uses rather than assuming these cases exhaust every access path.

For a practical review, trace one request from authenticated application identity to its database role, tenant context, SQL construction, row policy, and returned representation. Then trace a failure from user-visible latency to pool wait, session state, lock or I/O wait, and the diagnostic evidence. An effective design can explain both paths without granting the monitoring service the application's data privileges or treating a successful SQL statement as proof of authorization.

Saltzer and Schroeder's [*The Protection of Information in Computer Systems*](https://web.mit.edu/Saltzer/www/publications/protection/) provides the roots of least privilege and related protection principles. Gregg's *Systems Performance* supplies a disciplined resource-analysis framework. Continue with [Security Fundamentals](../security/security-fundamentals.md), [Security Overview](../security/security-overview.md), and [Observability](../devops/observability.md) for the wider methods, [Database Design Optimization](database-design-optimization.md) for query and pool design, and [Databases Backup Recovery](databases-backup-recovery.md) for recovery evidence. [Cloud Databases Complete](cloud-databases-complete.md) and [Databases Overview](databases-overview.md) connect these responsibilities to managed services and the broader learning route.
