/** Local protocol fixture. Fake auth/effects; never expose as a production service. */
import http from 'node:http';
import fs from 'node:fs';
import { WebSocketServer } from 'ws';
import { Server } from 'socket.io';

const sse = new Map();
const effects = new Map();
const metrics = { pong: 0, websocketRejections: [], effectCount: 0 };
let base;
const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://fixture.invalid');
  if (url.pathname === '/') {
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end('<!doctype html><meta charset="utf-8"><title>Owned real-time lesson</title><script src="/browser_checks.js"></script>');
  } else if (url.pathname === '/browser_checks.js') {
    res.writeHead(200, { 'Content-Type': 'text/javascript' });
    res.end(fs.readFileSync(new URL('./browser_checks.js', import.meta.url)));
  } else if (url.pathname === '/events') {
    const key = url.searchParams.get('key');
    const state = sse.get(key) ?? { attempts: [], comments: 0 };
    state.attempts.push(req.headers['last-event-id'] ?? '');
    sse.set(key, state);
    if (state.attempts.length >= 3) {
      res.writeHead(204); res.end(); return;
    }
    res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store' });
    if (state.attempts.length === 1) {
      const bytes = Buffer.from(': keepalive\nevent: lesson\ndata: café\ndata: second line\nid: 1\nretry: 30\n\n');
      const split = bytes.indexOf(Buffer.from('é')) + 1;
      res.write(bytes.subarray(0, split));
      setTimeout(() => res.end(bytes.subarray(split)), 5);
    } else {
      res.end('id: 2\ndata: resumed\n\n');
    }
  } else if (url.pathname === '/sse-state') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(sse.get(url.searchParams.get('key'))));
  } else if (url.pathname === '/state') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ...metrics, effects: [...effects.values()] }));
  } else {
    res.writeHead(404); res.end();
  }
});
const io = new Server(server, { path: '/socket.io', serveClient: false, transports: ['websocket'] });
io.use((socket, next) => next(socket.handshake.auth.token === 'public-fixture-token' ? undefined : new Error('unauthorized')));
io.on('connection', socket => {
  socket.on('join-lesson', async (room, ack) => {
    if (!['a', 'b'].includes(room)) { ack({ error: 'unknown room' }); return; }
    if (socket.data.room) await socket.leave(socket.data.room);
    await socket.join(room); socket.data.room = room; ack({ room });
  });
  socket.on('publish-lesson', (text, ack) => {
    if (!socket.data.room) { ack({ error: 'join first' }); return; }
    io.to(socket.data.room).emit('lesson-news', text); ack({ accepted: true });
  });
  socket.on('effect', (intent, ack) => {
    if (!intent || typeof intent.id !== 'string' || !Number.isInteger(intent.value)) { ack({ error: 'invalid intent' }); return; }
    const previous = effects.get(intent.id);
    if (previous) {
      ack(previous.value === intent.value ? previous : { error: 'conflicting intent' }); return;
    }
    const receipt = { id: intent.id, value: intent.value, count: ++metrics.effectCount };
    effects.set(intent.id, receipt);
    setTimeout(() => ack(receipt), 100);
  });
});
const wss = new WebSocketServer({ noServer: true, maxPayload: 64,
  handleProtocols: protocols => protocols.has('lesson.v1') ? 'lesson.v1' : false });
server.on('upgrade', (req, socket, head) => {
  if (new URL(req.url, 'http://fixture.invalid').pathname !== '/ws') return; // Engine.IO owns its own path.
  const reason = req.headers.origin !== base ? 403 : !String(req.headers['sec-websocket-protocol']).split(',').map(x => x.trim()).includes('lesson.v1') ? 400 : 0;
  if (reason) {
    metrics.websocketRejections.push(reason);
    socket.end(`HTTP/1.1 ${reason} Rejected\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`); return;
  }
  wss.handleUpgrade(req, socket, head, ws => wss.emit('connection', ws, req));
});
wss.on('connection', ws => {
  ws.on('error', () => {});
  ws.on('pong', () => { metrics.pong++; });
  ws.on('message', (data, binary) => ws.send(binary ? data : 'ack:' + data.toString(), { binary }));
  ws.ping('lesson');
});
server.listen(0, '127.0.0.1', () => {
  base = 'http://127.0.0.1:' + server.address().port;
  console.log(JSON.stringify({ base, pid: process.pid }));
});
function stop() {
  io.disconnectSockets(true); io.close();
  for (const ws of wss.clients) ws.terminate();
  wss.close(); server.close();
  setTimeout(() => process.exit(0), 1000).unref();
}
process.once('SIGTERM', stop); process.once('SIGINT', stop);
