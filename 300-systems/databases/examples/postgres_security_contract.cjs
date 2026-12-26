// All roles, data, sessions and cancellation targets belong to the disposable fixture.
const assert = require('node:assert/strict');
const {Client} = require(process.argv[2]);
const config = {host:process.argv[3],user:process.argv[4],database:'postgres',port:5432};
const admin = new Client({...config,application_name:'lesson_admin'});
const app = new Client({...config,user:'lesson_app',application_name:'lesson_app'});
const denied = new Client({...config,user:'lesson_denied',application_name:'lesson_denied'});
const holder = new Client({...config,application_name:'lesson_holder'});
const waiter = new Client({...config,application_name:'lesson_waiter'});
const passed=[];
const predicate = "tenant_id = nullif(current_setting('app.tenant_id', true), '')::integer";
function check(label, condition) { assert.ok(condition,label); passed.push(label); console.log('PASS',label); }
async function fail(client, sql, code) { await assert.rejects(client.query(sql),e=>e.code===code); }
async function count(client) {return Number((await client.query('SELECT count(*) AS n FROM lesson.document')).rows[0].n);}
async function until(predicate) {
  const deadline=Date.now()+5000;
  while(Date.now()<deadline) {if(await predicate())return; await new Promise(r=>setTimeout(r,20));}
  throw new Error('condition did not become true');
}
async function main() {
  await Promise.all([admin.connect(),app.connect(),denied.connect(),holder.connect(),waiter.connect()]);
  const version=(await admin.query('SHOW server_version')).rows[0].server_version;
  await fail(denied,'SELECT * FROM lesson.document','42501');check('schema access alone does not grant table access',true);
  assert.equal((await app.query('SELECT current_user AS u,session_user AS s')).rows[0].s,'lesson_app');
  await fail(app,'SET ROLE lesson_owner','42501');check('runtime login cannot assume the owner role',true);
  check('enabled RLS without an applicable policy denies all rows',await count(app)===0);
  await admin.query(`CREATE POLICY tenant_rows ON lesson.document USING (${predicate}) WITH CHECK (${predicate})`);
  check('missing tenant context returns no rows',await count(app)===0);
  await app.query("SET app.tenant_id='1'");
  check('tenant predicate filters an unqualified SELECT',await count(app)===2);
  await fail(app,"INSERT INTO lesson.document VALUES(4,2,'forbidden')",'42501');check('WITH CHECK rejects insertion into another tenant',true);
  await fail(app,'UPDATE lesson.document SET tenant_id=2 WHERE id=1','42501');check('WITH CHECK rejects moving an owned row to another tenant',true);
  check('USING hides another tenant from updates',(await app.query("UPDATE lesson.document SET title='forbidden' WHERE id=2")).rowCount===0);
  check('allowed same-tenant update succeeds',(await app.query("UPDATE lesson.document SET title='updated' WHERE id=1")).rowCount===1);
  await fail(app,'TRUNCATE lesson.document','42501');check('table-wide TRUNCATE is excluded by privileges',true);
  await fail(app,'DROP TABLE lesson.document','42501');check('runtime role cannot exercise owner DDL',true);
  await admin.query("SET ROLE lesson_owner; SET app.tenant_id='1'");
  check('table owner normally bypasses RLS',await count(admin)===3);
  await admin.query('ALTER TABLE lesson.document FORCE ROW LEVEL SECURITY');
  check('FORCE applies the policy to an ordinary table owner',await count(admin)===2);
  await admin.query('RESET ROLE');check('superuser still bypasses FORCE RLS',await count(admin)===3);
  await admin.query('CREATE POLICY broad_read ON lesson.document FOR SELECT USING(true)');
  check('a second permissive policy widens access through OR',await count(app)===3);
  await admin.query(`CREATE POLICY tenant_guard ON lesson.document AS RESTRICTIVE FOR SELECT USING(${predicate})`);
  check('restrictive policy constrains the union of permissive policies',await count(app)===2);
  await admin.query('DROP POLICY broad_read ON lesson.document; DROP POLICY tenant_guard ON lesson.document');
  await app.query("SET app.tenant_id='2'");
  check('a mutable tenant setting is not authenticated identity',await count(app)===1);
  await app.query('RESET app.tenant_id; BEGIN');
  await app.query("SELECT set_config('app.tenant_id',$1,true)",['1']);assert.equal(await count(app),2);
  await app.query('COMMIT');check('transaction-local tenant context expires before reuse',await count(app)===0);
  await app.query('BEGIN');await app.query("SELECT set_config('app.tenant_id',$1,true)",['1']);
  const hostile="' OR true; DROP TABLE lesson.document; --";
  check('bound SQL-looking text remains a value',(await app.query('SELECT id FROM lesson.document WHERE title=$1',[hostile])).rowCount===0);
  await app.query('COMMIT');check('parameterized query leaves the table intact',await count(admin)===3);
  await admin.query('CREATE EXTENSION pgcrypto');
  const encrypted=await admin.query("SELECT pgp_sym_encrypt($1,$2) AS value",['fixture text','fixture key']);
  const decrypted=await admin.query('SELECT pgp_sym_decrypt($1,$2) AS value',[encrypted.rows[0].value,'fixture key']);
  check('server-side pgcrypto sees plaintext and key and can decrypt',decrypted.rows[0].value==='fixture text');

  const holderPid=(await holder.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
  const waiterPid=(await waiter.query('SELECT pg_backend_pid() AS pid')).rows[0].pid;
  await holder.query('BEGIN');await holder.query('UPDATE lock_fixture SET value=1 WHERE id=1');
  await waiter.query("SET statement_timeout='10s'");
  const pending=waiter.query('UPDATE lock_fixture SET value=2 WHERE id=1').then(()=>({ok:true}),error=>({error}));
  await until(async()=> (await admin.query('SELECT $1::integer = ANY(pg_blocking_pids($2)) AS blocked',[holderPid,waiterPid])).rows[0].blocked);
  const snapshot=await admin.query("SELECT pid,usename,application_name,state,wait_event_type,wait_event,clock_timestamp()-query_start AS statement_age,clock_timestamp()-xact_start AS transaction_age FROM pg_stat_activity WHERE backend_type='client backend' AND pid <> pg_backend_pid() ORDER BY xact_start NULLS LAST");
  assert.ok(snapshot.rows.some(r=>r.pid===waiterPid && r.state==='active'));
  const graph=await admin.query("SELECT blocked.pid AS blocked_pid,blocked.application_name AS blocked_application,blocking.pid AS blocking_pid,blocking.state AS blocking_state FROM pg_stat_activity AS blocked JOIN pg_stat_activity AS blocking ON blocking.pid=ANY(pg_blocking_pids(blocked.pid)) WHERE blocked.wait_event_type='Lock'");
  assert.ok(graph.rows.some(r=>r.blocked_pid===waiterPid && r.blocking_pid===holderPid));
  const activity=await admin.query('SELECT pid,state,wait_event_type,wait_event,clock_timestamp()-xact_start AS transaction_age FROM pg_stat_activity WHERE pid=$1',[waiterPid]);
  check('an active query can be waiting on a lock',activity.rows[0].state==='active' && activity.rows[0].wait_event_type==='Lock');
  const holders=await admin.query('SELECT state FROM pg_stat_activity WHERE pid=$1',[holderPid]);
  check('an idle-in-transaction session can be the blocker',holders.rows[0].state==='idle in transaction');
  assert.equal((await admin.query('SELECT pg_cancel_backend($1) AS cancelled',[waiterPid])).rows[0].cancelled,true);
  const outcome=await pending;
  check('targeted cancellation reports SQLSTATE 57014',outcome.error?.code==='57014');
  check('cancellation leaves the connection usable',(await waiter.query('SELECT 1 AS n')).rows[0].n===1);
  await holder.query('ROLLBACK');
  check('rolling back the blocker releases its uncommitted change',(await admin.query('SELECT value FROM lock_fixture WHERE id=1')).rows[0].value===0);
  console.log(JSON.stringify({PostgreSQL:version,node:process.version,pg:require(process.argv[2]+'/package.json').version,checks:passed.length,passed},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{
  // Roll back our blocker first so cleanup cannot leave a waiting session behind.
  try { await holder.query('ROLLBACK'); } catch {}
  await Promise.allSettled([admin.end(),app.end(),denied.end(),holder.end(),waiter.end()]);
});
