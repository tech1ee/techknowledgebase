// Native scheduling and stream contracts; not an HTTP or throughput benchmark.
import assert from 'node:assert/strict';
import { Writable } from 'node:stream';
import { pipeline, finished } from 'node:stream/promises';
import { once } from 'node:events';
import { gzipSync, gunzipSync } from 'node:zlib';
import { pathToFileURL } from 'node:url';

export async function mapLimited(items, limit, work) {
  if (!Array.isArray(items) || !Number.isInteger(limit) || limit < 1 || typeof work !== 'function') {
    throw new TypeError('array, positive integer limit, and worker function required');
  }
  const output = new Array(items.length);
  let next = 0, failed = false, firstError;
  async function worker() {
    while (!failed && next < items.length) {
      const index = next++;
      try { output[index] = await work(items[index], index); }
      catch (error) { if (!failed) { failed = true; firstError = error; } }
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  if (failed) throw firstError;
  return output;
}

export async function runChecks() {
const passed = [];
function check(name, fn) { return Promise.resolve().then(fn).then(() => passed.push(name)); }
function deferred() { let resolve, reject; const promise = new Promise((a,b) => {resolve=a;reject=b;}); return {promise,resolve,reject}; }

await check('Promise.all rejection does not cancel a still-running sibling', async () => {
  const gate = deferred(); let effect = 0;
  const sibling = gate.promise.then(() => { effect++; });
  await assert.rejects(Promise.all([Promise.reject(new Error('refusal')), sibling]), /refusal/);
  assert.equal(effect, 0); gate.resolve(); await sibling; assert.equal(effect, 1);
});

await check('a rejected race deadline does not cancel the original operation', async () => {
  const gate = deferred(); let completed = false;
  const operation = gate.promise.then(() => { completed = true; });
  await assert.rejects(Promise.race([operation, Promise.reject(new Error('deadline'))]), /deadline/);
  assert.equal(completed, false); gate.resolve(); await operation; assert.equal(completed, true);
});

await check('allSettled waits for every supplied promise', async () => {
  const gate = deferred(); let settled = false;
  const combined = Promise.allSettled([Promise.reject(new Error('missing')),gate.promise]).then(x=>{settled=true;return x;});
  await Promise.resolve(); assert.equal(settled,false);
  gate.resolve('value'); const result = await combined;
  assert.deepEqual(result.map(x=>x.status), ['rejected','fulfilled']);
});

await check('bounded workers cap activity and preserve input ordering', async () => {
  let active = 0, peak = 0;
  const result = await mapLimited([3,2,1,0], 2, async n => {
    active++; peak = Math.max(peak,active);
    await new Promise(resolve=>setImmediate(resolve)); active--; return n * 2;
  });
  assert.equal(peak,2); assert.equal(active,0); assert.deepEqual(result,[6,4,2,0]);
});

await check('failed worker stops new work but waits for in-flight work to settle', async () => {
  const gate = deferred(), failing = deferred(); const started = []; let siblingDone = false;
  const combined = mapLimited([0,1,2,3],2,async n => {
    started.push(n); if(n===0) return failing.promise;
    await gate.promise; siblingDone=true; return n;
  });
  let rejected = false; combined.catch(()=>{rejected=true;});
  failing.reject(new Error('work failure')); await new Promise(resolve=>setImmediate(resolve));
  assert.equal(rejected,false); assert.deepEqual(started,[0,1]);
  gate.resolve(); await assert.rejects(combined,/work failure/); assert.equal(siblingDone,true);
});

await check('falsey thrown values are retained as failures', async () => {
  await assert.rejects(mapLimited([1],1,()=>{throw null;}), error=>error===null);
});

await check('empty input and invalid bounds', async () => {
  assert.deepEqual(await mapLimited([],2,()=>{throw new Error('unused');}),[]);
  for(const limit of [0,-1,1.5,NaN]) await assert.rejects(mapLimited([1],limit,x=>x),TypeError);
});

await check('write false requires drain and preserves ordered bytes', async () => {
  const chunks=[]; let drains=0;
  const sink=new Writable({highWaterMark:1,write(chunk,encoding,done){chunks.push(Buffer.from(chunk));setImmediate(done);}});
  sink.on('drain',()=>{drains++;});
  for(const text of ['one\n','two\n','three\n']) {
    if(!sink.write(text)) await once(sink,'drain');
  }
  sink.end(); await finished(sink);
  assert.equal(drains,3); assert.equal(Buffer.concat(chunks).toString(),'one\ntwo\nthree\n');
});

await check('pipeline closes the source after a destination error', async () => {
  let closed=false;
  async function* source(){try{for(let n=0;n<10;n++)yield Buffer.from(String(n));}finally{closed=true;}}
  const sink=new Writable({write(chunk,encoding,done){done(new Error('sink failed'));}});
  await assert.rejects(pipeline(source(),sink),/sink failed/);
  assert.equal(closed,true); assert.equal(sink.destroyed,true);
});

await check('AbortSignal removes an owned EventTarget listener', async () => {
  const events=new EventTarget(),controller=new AbortController();let calls=0;
  events.addEventListener('tick',()=>{calls++;},{signal:controller.signal});
  events.dispatchEvent(new Event('tick'));controller.abort();events.dispatchEvent(new Event('tick'));
  assert.equal(calls,1);
});

await check('gzip fixture round-trip compares encoded bytes only', async () => {
  const raw=Buffer.from(JSON.stringify(Array.from({length:100},()=>({status:'ready',label:'repeat'}))));
  const encoded=gzipSync(raw); assert.deepEqual(gunzipSync(encoded),raw); assert(encoded.length<raw.length);
});

return {checks:passed.length,passed,node:process.version,scope:'Native in-process promises, bounded workers, Node Writable/pipeline, EventTarget and gzip. Deterministic ordering, not latency or throughput. No HTTP transport, CSV writer, database cursor, proxy, browser heap or production cancellation guarantee.'};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(await runChecks(), null, 2));
}

