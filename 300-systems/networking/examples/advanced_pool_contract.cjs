// Run only through advanced_diagnosis_postgres.py against its private cluster.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { Pool, Client } = require(process.argv[2]);
const settings = {host: process.argv[3], user: process.argv[4], database: 'postgres', port: 5432};
const pool = new Pool({...settings, max: 1, connectionTimeoutMillis: 1000,
  application_name: 'owned-pool-boundary'});
const observer = new Client({...settings, application_name: 'owned-observer'});
const worker = new Client({...settings, application_name: 'owned-lock-worker'});
const checks = [];
const observations = {};
const idleErrors = [];
pool.on('error', error => idleErrors.push(error.message));
function check(name, condition) { assert.ok(condition, name); checks.push(name); }
async function until(test, description) {
  const deadline = performance.now() + 5000;
  while (performance.now() < deadline) {
    const result = await test();
    if (result) return result;
    await new Promise(resolve => setTimeout(resolve, 10));
  }
  throw new Error('timed out: ' + description);
}
async function errorOf(promise) {
  try { await promise; throw new Error('operation unexpectedly succeeded'); }
  catch (error) { return error; }
}

async function main() {
  let held = null;
  let released = false;
  try {
    await observer.connect();
    await worker.connect();
    held = await pool.connect();
    const heldPid = (await held.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
    const borrow = pool.connect().then(client => {client.release(); return null;}, error => error);
    check('driver queue contains the second borrower', pool.waitingCount === 1);
    const state = (await observer.query(`SELECT state,wait_event_type,wait_event
      FROM pg_stat_activity WHERE pid=$1`, [heldPid])).rows[0];
    check('held backend is idle while the caller waits in the client pool', state.state === 'idle');
    check('idle backend waits for its client rather than a database lock', state.wait_event_type === 'Client');
    const sessions = (await observer.query(`SELECT count(*)::int AS n
      FROM pg_stat_activity WHERE application_name='owned-pool-boundary'`)).rows[0].n;
    check('queued borrower has not created a second server session', sessions === 1);
    const failure = await borrow;
    check('borrow deadline returns a driver connection-timeout error', failure instanceof Error && /timeout/.test(failure.message));
    check('pool-borrow timeout has no PostgreSQL SQLSTATE', failure.code === undefined);
    check('timed-out borrower is removed from the pool wait queue', pool.waitingCount === 0);
    observations.pool_wait = {backend_pid: heldPid, state, server_sessions: sessions,
      driver_total: pool.totalCount, driver_idle: pool.idleCount,
      timed_out_message: failure.message, sqlstate: failure.code ?? null};
    held.release();
    released = true;
    check('releasing the held lease restores useful query work', (await pool.query('SELECT 7 AS n')).rows[0].n === 7);

    const lease = await pool.connect();
    try {
      await lease.query('CREATE TABLE owned_lock_row(id integer PRIMARY KEY,value integer NOT NULL); INSERT INTO owned_lock_row VALUES(1,0)');
      await lease.query('BEGIN');
      await lease.query('UPDATE owned_lock_row SET value=1 WHERE id=1');
      const blockerPid = (await lease.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
      const waiterPid = (await worker.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
      await worker.query('BEGIN');
      // Attach rejection handling immediately; cancellation is expected later.
      const blocked = worker.query('UPDATE owned_lock_row SET value=2 WHERE id=1').then(
        () => null, error => error);
      const waiting = await until(async () => {
        const row = (await observer.query(`SELECT state,wait_event_type,wait_event,
          pg_blocking_pids(pid) AS blockers FROM pg_stat_activity WHERE pid=$1`, [waiterPid])).rows[0];
        return row.wait_event_type === 'Lock' ? row : null;
      }, 'owned worker row-lock wait');
      check('server-visible blocked query has active state and Lock wait', waiting.state === 'active' && waiting.wait_event_type === 'Lock');
      check('blocking graph points to this fixture held transaction', waiting.blockers.includes(blockerPid));
      const blockerState = (await observer.query('SELECT state,xact_start IS NOT NULL AS in_tx FROM pg_stat_activity WHERE pid=$1', [blockerPid])).rows[0];
      check('blocker is idle in transaction rather than busy executing a query', blockerState.state === 'idle in transaction' && blockerState.in_tx);
      check('cancellation targets only the PID returned by the owned worker', (await observer.query('SELECT pg_cancel_backend($1) AS canceled', [waiterPid])).rows[0].canceled === true);
      const canceled = await blocked;
      check('canceled blocked query returns PostgreSQL 57014', canceled?.code === '57014');
      const aborted = await errorOf(worker.query('SELECT 1'));
      check('explicit transaction remains aborted until rollback', aborted.code === '25P02');
      await worker.query('ROLLBACK');
      check('rollback restores the worker connection', (await worker.query('SELECT 11 AS n')).rows[0].n === 11);
      await lease.query('ROLLBACK');
      check('rolled-back blocker and canceled waiter leave original row intact', (await observer.query('SELECT value FROM owned_lock_row WHERE id=1')).rows[0].value === 0);
      observations.lock_wait = {blocker_pid: blockerPid, waiter_pid: waiterPid,
        waiting, blocker_state: blockerState, canceled_sqlstate: canceled.code,
        aborted_transaction_sqlstate: aborted.code};
    } finally {
      let discard = false;
      try { await lease.query('ROLLBACK'); }
      catch { discard = true; }
      finally { lease.release(discard); }
    }
    await worker.query("SET statement_timeout='50ms'");
    const statementFailure = await errorOf(worker.query('SELECT pg_sleep(5)'));
    check('server statement timeout also returns PostgreSQL 57014', statementFailure.code === '57014');
    await worker.query('RESET statement_timeout');
    check('statement timeout outside an explicit transaction leaves the session usable', (await worker.query('SELECT 13 AS n')).rows[0].n === 13);
    observations.statement_timeout = {sqlstate: statementFailure.code, message: statementFailure.message};
    const queryText = fs.readFileSync(process.argv[5], 'utf8');
    const results = await observer.query(queryText);
    observations.chapter_queries = results.map(result => ({fields: result.fields.map(field => field.name), rows: result.rows}));
    check('settings example reads actual pg_settings setting values', results[0].rows.some(row => row.name === 'max_connections' && Number(row.setting) > 1));
    check('activity example includes this fixture server sessions', results[1].rows.some(row => row.application_name === 'owned-observer'));
    check('no unexpected pool idle error occurred', idleErrors.length === 0);
  } finally {
    if (held && !released) held.release();
    await Promise.allSettled([worker.end(), observer.end()]);
    await pool.end();
  }
  console.log(JSON.stringify({checks: checks.length, passed: checks, observations,
    node: process.version, pg: require(process.argv[2] + '/package.json').version,
    scope: 'Real driver and private PostgreSQL over a private Unix socket. Client-pool queue versus database lock/statement cancellation. No production database, TCP path, proxy, packet loss, performance benchmark or real incident claim.'}, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
