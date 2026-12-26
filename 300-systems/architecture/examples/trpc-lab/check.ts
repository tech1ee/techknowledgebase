import assert from 'node:assert/strict';
import { once } from 'node:events';
import { readFileSync } from 'node:fs';
import { createHTTPServer } from '@trpc/server/adapters/standalone';
import { TRPCClientError } from '@trpc/client';
import { appRouter } from './router.js';
import { makeClient } from './client.js';

let passed = 0;
async function check(name: string, fn: () => Promise<void> | void) {
  await fn(); passed++; console.log(`PASS ${name}`);
}
const server = createHTTPServer({
  router: appRouter,
  createContext({ req }) {
    // Fixed local fixtures only. A real adapter validates a session/token before
    // creating context; the caller must not supply an arbitrary tenant header.
    const tenant = req.headers.authorization === 'Bearer fixture-a' ? 'A'
      : req.headers.authorization === 'Bearer fixture-b' ? 'B' : null;
    return {tenant};
  },
});
server.listen(0, '127.0.0.1');
await once(server, 'listening');
const address = server.address();
assert.ok(address && typeof address !== 'string');
const url = `http://127.0.0.1:${address.port}`;
const a = makeClient(url, 'fixture-a'), b = makeClient(url, 'fixture-b');
const status = (code: string) => (error: unknown) => error instanceof TRPCClientError && error.data?.code === code;
try {
  await check('typed HTTP client receives the public output only', async () => {
    assert.deepEqual(await a.account.query({id: 1}), {id: 1, name: 'Ada'});
  });
  await check('authentication is enforced at runtime', async () => {
    await assert.rejects(makeClient(url, 'invalid').account.query({id: 1}), status('UNAUTHORIZED'));
  });
  await check('authenticated callers cannot read another tenant', async () => {
    await assert.rejects(a.account.query({id: 2}), status('NOT_FOUND'));
    assert.equal((await b.account.query({id: 2})).name, 'Ben');
  });
  await check('untyped HTTP requests still face input validation', async () => {
    const response = await fetch(url+'/account?input='+encodeURIComponent(JSON.stringify({id:'1'})),
      {headers:{authorization:'Bearer fixture-a'}});
    assert.equal(response.status,400);
    const body = await response.json();
    assert.equal(body.error.data.code,'BAD_REQUEST');
  });
  await check('unknown procedure remains an observable runtime failure', async () => {
    const response = await fetch(url+'/removedProcedure', {headers:{authorization:'Bearer fixture-a'}});
    assert.equal(response.status,404);
  });
  await check('invalid dynamic output is rejected by the output parser', async () => {
    await assert.rejects(a.brokenOutput.query(),status('INTERNAL_SERVER_ERROR'));
  });
  await check('compiled client contains no runtime router import', () => {
    const emitted = readFileSync(new URL('./client.js',import.meta.url),'utf8');
    assert.ok(!emitted.includes('./router.js'));
    assert.ok(emitted.includes('@trpc/client'));
  });
  console.log(`${passed} tRPC HTTP checks passed`);
} finally {
  await new Promise<void>((resolve,reject)=>server.close(error=>error?reject(error):resolve()));
}
