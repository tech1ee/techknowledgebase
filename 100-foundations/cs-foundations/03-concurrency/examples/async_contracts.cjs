'use strict';
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {mkdtemp, writeFile, readFile, rm} = require('node:fs/promises');
const {readFile: callbackReadFile} = require('node:fs');
const {tmpdir} = require('node:os');
const {join} = require('node:path');
const {setTimeout: sleep} = require('node:timers/promises');
const labels = [];
function check(condition, label) { assert.ok(condition, label); labels.push(label); }
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => {resolve = yes; reject = no;});
  return {promise, resolve, reject};
}
(async () => {
  const capability = Promise.withResolvers();
  capability.resolve(5);
  check(await capability.promise === 5, 'withResolvers exposes controlled settlement without starting work');
  const thrown = Error('owned synchronous throw');
  await assert.rejects(Promise.try(() => { throw thrown; }), error => error === thrown);
  check(true, 'Promise.try converts synchronous throw to rejection');
  const callbacks = [];
  function immediateCallback(cb) { callbacks.push('call'); cb(7); callbacks.push('return'); }
  immediateCallback(value => callbacks.push(value));
  check(JSON.stringify(callbacks) === '["call",7,"return"]', 'a callback can run synchronously within its caller');
  const events = [];
  const promise = new Promise(resolve => { events.push('executor'); resolve(4); events.push('after-resolve'); });
  const reaction = promise.then(value => { events.push('reaction'); return value + 1; });
  events.push('caller');
  check(events.join(',') === 'executor,after-resolve,caller', 'Promise executor runs synchronously while reaction is deferred');
  check(await reaction === 5, 'returned reaction value propagates to derived Promise');
  check(events.at(-1) === 'reaction', 'settled Promise reaction runs after synchronous prefix');

  const adoption = deferred();
  let complete = false;
  const adopted = new Promise((resolve, reject) => { resolve(adoption.promise); reject(Error('ignored')); });
  const observed = adopted.then(value => { complete = true; return value; });
  await Promise.resolve();
  check(!complete, 'resolving to another pending Promise does not immediately fulfill');
  adoption.resolve(9);
  check(await observed === 9, 'resolved Promise adopts eventual outcome and ignores later reject');

  const order = [];
  async function f() { order.push('before-await'); await 1; order.push('after-await'); return 3; }
  const result = f(); order.push('caller');
  check(order.join(',') === 'before-await,caller', 'async function starts now and await defers continuation');
  check(await result === 3 && order.join(',') === 'before-await,caller,after-await', 'async return value and resumed order are observed');

  const forgotten = deferred();
  let effectDone = false;
  let ownedEffect;
  const detachedChain = Promise.resolve().then(() => {
    ownedEffect = forgotten.promise.then(() => { effectDone = true; });
    // Deliberately omit return: the chain does not adopt this owned effect.
  });
  check(await detachedChain === undefined && !effectDone, 'missing return lets chain finish before nested work');
  forgotten.resolve(); await ownedEffect;
  check(effectDone, 'explicitly retained nested work can still be joined');
  const linkedGate = deferred();
  let chainDone = false;
  const linked = Promise.resolve().then(() => linkedGate.promise).then(() => {chainDone = true;});
  await Promise.resolve(); await Promise.resolve();
  check(!chainDone, 'returning nested Promise keeps chain dependent on its completion');
  linkedGate.resolve(); await linked;

  const siblingGate = deferred();
  let siblingDone = false;
  const sibling = siblingGate.promise.then(() => {siblingDone = true; return 8;});
  const failure = new Error('owned failure');
  await assert.rejects(Promise.all([Promise.reject(failure), sibling]), error => error === failure);
  check(!siblingDone, 'Promise.all rejects before gated sibling completes');
  siblingGate.resolve();
  check(await sibling === 8 && siblingDone, 'Promise.all rejection does not cancel sibling');

  const workGate = deferred();
  let committed = false;
  const work = workGate.promise.then(() => { committed = true; return 'done'; });
  await assert.rejects(Promise.race([work, Promise.reject(Error('owned deadline'))]), /owned deadline/);
  check(!committed, 'race can reject while underlying work remains pending');
  workGate.resolve();
  check(await work === 'done' && committed, 'losing Promise continues without explicit cancellation');

  const abort = new AbortController();
  abort.abort('owned stop');
  await assert.rejects(sleep(10_000, undefined, {signal: abort.signal}), {name:'AbortError'});
  check(abort.signal.aborted, 'signal-aware timer refuses pre-aborted operation');
  const plain = deferred();
  abort.abort(); plain.resolve(42);
  check(await plain.promise === 42, 'AbortSignal does not change an unrelated plain Promise');
  const settled = await Promise.allSettled([Promise.resolve(2), Promise.reject('expected')]);
  check(settled[0].status === 'fulfilled' && settled[1].status === 'rejected', 'allSettled reports both outcomes in input order');

  const scheduling = `const x=['sync']; process.nextTick(()=>x.push('nextTick')); Promise.resolve().then(()=>x.push('promise')); queueMicrotask(()=>x.push('microtask')); setImmediate(()=>console.log(JSON.stringify(x)));`;
  const cjs = JSON.parse(execFileSync(process.execPath,['--input-type=commonjs','--eval',scheduling],{encoding:'utf8',timeout:5000}));
  const esm = JSON.parse(execFileSync(process.execPath,['--input-type=module','--eval',scheduling],{encoding:'utf8',timeout:5000}));
  check(cjs.join(',') === 'sync,nextTick,promise,microtask', 'CommonJS top-level nextTick precedes Promise microtasks in this fixture');
  check(esm.join(',') === 'sync,promise,microtask,nextTick', 'ES module evaluation changes the observed nextTick ordering');

  const folder = await mkdtemp(join(tmpdir(),'tech-async-node-'));
  try {
    const file = join(folder,'owned.txt'); await writeFile(file,'owned input');
    const callbacks = await new Promise((resolve,reject) => callbackReadFile(file, error => {
      if (error) {reject(error); return;}
      const x = [];
      setTimeout(() => {x.push('timer'); if(x.length===2)resolve(x);},0);
      setImmediate(() => {x.push('immediate'); if(x.length===2)resolve(x);});
    }));
    check(callbacks.join(',') === 'immediate,timer', 'inside owned I/O callback immediate precedes newly scheduled zero timer');
    check(await readFile(file,'utf8') === 'owned input', 'owned asynchronous filesystem operation completed');
  } finally { await rm(folder,{recursive:true,force:true}); }
  console.log(JSON.stringify({node:process.version,checks:labels.length,assertions:labels,cjs,esm,scope:'Controlled Promise/callback/job/cancellation contracts and own file callbacks. No network, timing benchmark, browser or worker-thread parallelism claim. All started work retained/joined, child processes exit, owned timer aborted and temporary directory removed.'},null,2));
})().catch(error => { console.error(error); process.exitCode = 1; });
