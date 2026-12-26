// Node.js built-in HTTP/2 prior-knowledge fixture. Loopback only, no TLS.
// It demonstrates stream independence at the HTTP layer, not TCP loss recovery.
const http2 = require('node:http2');
const assert = require('node:assert/strict');
const { once } = require('node:events');

async function main() {
  const server = http2.createServer();
  const sessions = new Set();
  server.on('session', session => {
    sessions.add(session);
    session.on('error', () => {}); // Client errors are surfaced by request promises.
    session.on('close', () => sessions.delete(session));
  });
  let slowStream;
  let signalSlow;
  const slowStarted = new Promise(resolve => { signalSlow = resolve; });
  const observed = [];
  server.on('stream', (stream, headers) => {
    stream.on('error', () => {});
    observed.push({id: stream.id, path: headers[':path']});
    if (headers[':path'] === '/slow') {
      slowStream = stream;
      signalSlow();
      return; // Hold this stream open until the fast response has completed.
    }
    stream.respond({':status': headers[':path'] === '/fast' ? 200 : 404,
                    'content-type': 'text/plain'});
    stream.end(headers[':path'] === '/fast' ? 'fast response' : 'not found');
  });
  let client;
  const watchdog = setTimeout(() => { throw new Error('fixture timed out'); }, 5000);
  try {
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    client = http2.connect(`http://127.0.0.1:${server.address().port}`);
    client.on('error', () => {});
    await once(client, 'connect');
    const request = path => new Promise((resolve, reject) => {
      const stream = client.request({':method':'GET', ':path':path});
      let body = '', status;
      stream.setEncoding('utf8');
      stream.on('response', headers => { status = headers[':status']; });
      stream.on('data', chunk => { body += chunk; });
      stream.on('error', reject);
      stream.on('end', () => resolve({body, status, id:stream.id}));
      stream.end();
    });
    const slow = request('/slow');
    // Attach rejection handling immediately while waiting for the other stream.
    slow.catch(() => {});
    await slowStarted;
    const fast = await request('/fast');
    assert.equal(fast.status, 200);
    assert.equal(fast.body, 'fast response');
    assert.equal(slowStream.headersSent, false);
    assert.equal(sessions.size, 1);
    slowStream.respond({':status':200, 'content-type':'text/plain'});
    slowStream.end('slow response');
    const completedSlow = await slow;
    assert.equal(completedSlow.body, 'slow response');
    assert.notEqual(completedSlow.id, fast.id);
    assert.equal((await request('/missing')).status, 404);
    assert.equal(observed.length, 3);
    console.log('PASS: fast response completed while slow stream remained open; one HTTP/2 session; 404 handled');
  } finally {
    clearTimeout(watchdog);
    if (client) client.destroy();
    for (const session of sessions) session.destroy();
    await new Promise(resolve => server.close(resolve));
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
