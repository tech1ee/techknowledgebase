import assert from 'node:assert/strict';
import { once } from 'node:events';
import { io } from 'socket.io-client';
import WebSocket from 'ws';
const base = process.argv[2];
const passed = [];
const check = (name, value) => { assert.ok(value, name); passed.push(name); };
const connect = token => io(base, { autoConnect: false, reconnection: false, transports: ['websocket'], auth: { token } });
const clients = [];
try {
  const rejected = connect('wrong'); clients.push(rejected);
  const failure = once(rejected, 'connect_error'); rejected.connect();
  check('Socket.IO middleware refuses fixture identity mismatch', (await failure)[0].message === 'unauthorized');
  const a = connect('public-fixture-token'), b = connect('public-fixture-token'); clients.push(a, b);
  const connected = Promise.all([once(a, 'connect'), once(b, 'connect')]); a.connect(); b.connect(); await connected;
  check('Socket.IO establishes actual WebSocket-only Engine.IO sessions', a.io.engine.transport.name === 'websocket' && b.connected);
  check('room join acknowledgement reports actual membership', (await a.timeout(1000).emitWithAck('join-lesson', 'a')).room === 'a');
  await b.timeout(1000).emitWithAck('join-lesson', 'b');
  let bMessages = 0; b.on('lesson-news', () => bMessages++);
  const news = once(a, 'lesson-news'); await a.timeout(1000).emitWithAck('publish-lesson', 'hello');
  check('room broadcast reaches joined client', (await news)[0] === 'hello');
  await new Promise(resolve => setTimeout(resolve, 30));
  check('different room receives no event in controlled broadcast', bMessages === 0);
  check('unknown room membership is rejected', (await b.timeout(1000).emitWithAck('join-lesson', 'forbidden')).error === 'unknown room');
  let timedOut = false;
  try { await a.timeout(10).emitWithAck('effect', { id: 'operation-1', value: 7 }); } catch { timedOut = true; }
  const state = await (await fetch(base + '/state')).json();
  check('ack deadline can expire after the server has already applied its fake effect', timedOut && state.effectCount === 1);
  const repeated = await a.timeout(1000).emitWithAck('effect', { id: 'operation-1', value: 7 });
  check('stable intent ID reuses one in-memory receipt rather than applying twice', repeated.count === 1);
  check('same ID with changed intent is refused', (await a.timeout(1000).emitWithAck('effect', { id: 'operation-1', value: 8 })).error === 'conflicting intent');
  check('invalid intent receives application error', (await a.timeout(1000).emitWithAck('effect', { value: 7 })).error === 'invalid intent');
  const ws = new WebSocket(base.replace('http:', 'ws:') + '/ws', 'lesson.v1', { origin: 'http://foreign.invalid' });
  const status = await new Promise(resolve => {
    ws.on('unexpected-response', (_, response) => { response.resume(); ws.terminate(); resolve(response.statusCode); });
    ws.on('error', () => {});
  });
  check('separate raw WebSocket endpoint refuses untrusted Origin at handshake', status === 403);
  console.log(JSON.stringify({ checks: passed.length, passed,
    scope: 'Actual local Socket.IO4 WebSocket-only sessions and ws Origin refusal. Fake identity and in-memory effects,not production authentication,durability,recovery,adapter,transport fallback,network loss or real transaction guarantees.' }, null, 2));
} finally {
  for (const client of clients) client.disconnect();
}
