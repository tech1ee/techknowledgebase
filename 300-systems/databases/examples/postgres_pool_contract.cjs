// Invoked by postgres_design_lab.py against its disposable private socket.
// node postgres_pool_contract.cjs /absolute/node_modules/pg /private/socket user
const assert = require('node:assert/strict');
const { Pool } = require(process.argv[2]);
const pool = new Pool({host: process.argv[3], user: process.argv[4], database: 'postgres',
  port: 5432, max: 1, connectionTimeoutMillis: 2000});
const idleErrors = [];
pool.on('error', error => idleErrors.push(error));

async function transaction(callback) {
  const client = await pool.connect();
  let discard = false;
  try {
    await client.query('BEGIN');
    const result = await callback(client);
    await client.query('COMMIT');
    return result;
  } catch (error) {
    try { await client.query('ROLLBACK'); }
    catch { discard = true; }
    throw error; // An uncertain COMMIT must be reconciled by the application.
  } finally {
    client.release(discard);
  }
}

async function main() {
  let passed = 0;
  function check(label, condition) { assert.ok(condition, label); passed++; console.log('PASS', label); }
  await pool.query('CREATE TABLE pool_account(id integer PRIMARY KEY,balance integer NOT NULL); INSERT INTO pool_account VALUES(1,100);');
  const first = (await pool.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
  check('sequential queries reuse an available backend',
    (await pool.query('SELECT pg_backend_pid() AS pid')).rows[0].pid === first);
  await assert.rejects(transaction(async client => {
    await client.query('UPDATE pool_account SET balance=75 WHERE id=1');
    throw new Error('injected application failure');
  }), /injected application failure/);
  check('failed transaction rolls back before returning the connection',
    (await pool.query('SELECT balance FROM pool_account WHERE id=1')).rows[0].balance === 100);
  await transaction(async client => client.query('UPDATE pool_account SET balance=90 WHERE id=1'));
  check('successful transaction commits on one checked-out connection',
    (await pool.query('SELECT balance FROM pool_account WHERE id=1')).rows[0].balance === 90);
  const held = await pool.connect();
  const waiting = pool.query('SELECT 42 AS n');
  try {
    check('pool exhaustion queues a request rather than creating unlimited connections', pool.waitingCount === 1);
  } finally { held.release(); }
  assert.equal((await waiting).rows[0].n, 42);
  const session = await pool.connect();
  try { await session.query("SET application_name='session-state-survives'"); }
  finally { session.release(); }
  check('returning a connection does not reset arbitrary session state',
    (await pool.query('SHOW application_name')).rows[0].application_name === 'session-state-survives');
  await transaction(async client => {
    await client.query("SET LOCAL application_name='transaction-only'");
    assert.equal((await client.query('SHOW application_name')).rows[0].application_name, 'transaction-only');
  });
  check('SET LOCAL expires at transaction end',
    (await pool.query('SHOW application_name')).rows[0].application_name === 'session-state-survives');
  await pool.query('RESET application_name');
  assert.deepEqual(idleErrors, []);
  console.log(JSON.stringify({node: process.version, pg: require(process.argv[2]+'/package.json').version, checks: passed}));
}
main().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => pool.end());
