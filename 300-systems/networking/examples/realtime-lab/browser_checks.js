/** Run only on the owned lesson page. No camera, microphone or external ICE server. */
window.runRealtimeLesson = async function () {
  const passed = [];
  const check = (name, value) => { if (!value) throw new Error(name); passed.push(name); };
  const wait = async (fn, timeout = 10000) => {
    const end = performance.now() + timeout;
    while (performance.now() < end) {
      if (fn()) return;
      await new Promise(resolve => setTimeout(resolve, 20));
    }
    throw new Error('condition timed out');
  };
  const opened = target => new Promise((resolve, reject) => {
    if (target.readyState === 'open' || target.readyState === WebSocket.OPEN) return resolve();
    target.addEventListener('open', resolve, { once: true });
    target.addEventListener('error', reject, { once: true });
  });
  const next = target => new Promise(resolve => target.addEventListener('message', e => resolve(e.data), { once: true }));
  const gather = async pc => {
    if (pc.iceGatheringState === 'complete') return;
    await new Promise(resolve => pc.addEventListener('icegatheringstatechange', () => {
      if (pc.iceGatheringState === 'complete') resolve();
    }));
  };
  const key = crypto.randomUUID();
  const eventSource = new EventSource('/events?key=' + key);
  const custom = [], normal = [];
  eventSource.addEventListener('lesson', event => custom.push({ data: event.data, id: event.lastEventId }));
  eventSource.onmessage = event => normal.push({ data: event.data, id: event.lastEventId });
  try {
    await wait(() => eventSource.readyState === EventSource.CLOSED);
    const state = await (await fetch('/sse-state?key=' + key)).json();
    check('EventSource decodes fragmented UTF8 and joins multiline data', custom[0]?.data === 'café\nsecond line');
    check('named SSE events dispatch to their named listener with ID', custom.length === 1 && custom[0].id === '1');
    check('unnamed SSE event dispatches to message handler', normal.length === 1 && normal[0].data === 'resumed');
    check('SSE ID is attached to delivered resumed event', normal[0].id === '2');
    check('automatic reconnect sends the last delivered event ID', JSON.stringify(state.attempts) === JSON.stringify(['', '1', '2']));
    check('HTTP204 stops automatic EventSource reconnection', eventSource.readyState === EventSource.CLOSED && state.attempts.length === 3);
  } finally { eventSource.close(); }

  const url = location.origin.replace('http:', 'ws:') + '/ws';
  const ws = new WebSocket(url, 'lesson.v1');
  ws.binaryType = 'arraybuffer';
  try {
    await opened(ws);
    check('browser WebSocket negotiates the required application subprotocol', ws.protocol === 'lesson.v1');
    let message = next(ws); ws.send('hello');
    check('browser text message reaches server and receives application acknowledgement', await message === 'ack:hello');
    message = next(ws); ws.send(new Uint8Array([1, 2, 255]));
    check('browser WebSocket preserves binary message bytes', JSON.stringify([...new Uint8Array(await message)]) === '[1,2,255]');
    const state = await (await fetch('/state')).json();
    check('browser answers protocol ping with pong without application ping API', state.pong >= 1);
    const closed = new Promise(resolve => ws.addEventListener('close', resolve, { once: true }));
    ws.close(1000, 'done');
    const close = await closed;
    check('orderly WebSocket close carries application code and reason', close.code === 1000 && close.reason === 'done');
  } finally { if (ws.readyState !== WebSocket.CLOSED) ws.close(); }
  const large = new WebSocket(url, 'lesson.v1');
  try {
    await opened(large);
    const closed = new Promise(resolve => large.addEventListener('close', resolve, { once: true }));
    large.send('x'.repeat(65));
    check('server maxPayload refuses oversized message with1009', (await closed).code === 1009);
  } finally { large.close(); }

  const left = new RTCPeerConnection({ iceServers: [] });
  const right = new RTCPeerConnection({ iceServers: [] });
  const canvas = document.createElement('canvas'); canvas.width = 64; canvas.height = 64;
  const context = canvas.getContext('2d');
  const stream = canvas.captureStream(10); const track = stream.getVideoTracks()[0];
  const video = document.createElement('video'); video.autoplay = true; video.muted = true; video.playsInline = true;
  document.body.append(video);
  const remote = new Map();
  right.ondatachannel = event => { event.channel.binaryType = 'arraybuffer'; remote.set(event.channel.label, event.channel); };
  right.ontrack = event => { video.srcObject = new MediaStream([event.track]); video.play().catch(() => {}); };
  const ordered = left.createDataChannel('ordered'); ordered.binaryType = 'arraybuffer';
  const state = left.createDataChannel('state', { ordered: false, maxRetransmits: 0 });
  left.addTrack(track, stream);
  let frame = 0;
  const drawing = setInterval(() => {
    context.fillStyle = frame++ % 2 ? 'red' : 'blue'; context.fillRect(0, 0, 64, 64);
  }, 50);
  let selectedPair;
  try {
    let invalidRefused = false;
    try { left.createDataChannel('invalid', { maxRetransmits: 1, maxPacketLifeTime: 1 }); } catch { invalidRefused = true; }
    check('data channel refuses simultaneous lifetime and retransmission limits', invalidRefused);
    await left.setLocalDescription(await left.createOffer()); await gather(left);
    await right.setRemoteDescription(left.localDescription);
    await right.setLocalDescription(await right.createAnswer()); await gather(right);
    await left.setRemoteDescription(right.localDescription);
    await wait(() => ordered.readyState === 'open' && remote.get('ordered')?.readyState === 'open');
    check('two browser peers establish a local negotiated data channel', left.connectionState === 'connected' && right.connectionState === 'connected');
    const incoming = remote.get('ordered');
    let message = next(incoming); ordered.send('state-1');
    check('ordered RTCDataChannel carries text between actual peers', await message === 'state-1');
    message = next(incoming); ordered.send(new Uint8Array([4, 5, 6]));
    check('RTCDataChannel carries binary bytes', JSON.stringify([...new Uint8Array(await message)]) === '[4,5,6]');
    check('unreliable state channel exposes selected ordering/retransmission configuration', state.ordered === false && state.maxRetransmits === 0);
    check('WebRTC SCTP association uses a connected DTLS transport', left.sctp.state === 'connected' && left.sctp.transport.state === 'connected');
    await wait(() => video.videoWidth === 64 && video.readyState >= 2);
    const reports = [...(await right.getStats()).values()];
    check('synthetic canvas video is received without physical capture permissions', reports.some(r => r.type === 'inbound-rtp' && r.kind === 'video' && r.framesDecoded > 0));
    const stats = await left.getStats();
    const pair = [...stats.values()].find(r => r.type === 'candidate-pair' && r.state === 'succeeded' && r.nominated);
    selectedPair = pair ? { local: stats.get(pair.localCandidateId)?.candidateType, remote: stats.get(pair.remoteCandidateId)?.candidateType } : undefined;
    check('selected ICE path is local host candidates with no STUN or TURN', selectedPair?.local === 'host' && selectedPair?.remote === 'host');
  } finally {
    clearInterval(drawing); track.stop();
    for (const receiver of right.getReceivers()) receiver.track?.stop();
    ordered.close(); state.close(); left.close(); right.close(); video.srcObject = null; video.remove();
  }
  check('owned WebRTC peers and synthetic capture track are closed', left.connectionState === 'closed' && right.connectionState === 'closed' && track.readyState === 'ended');
  return { checks: passed.length, passed, selectedPair, browser: navigator.userAgent,
    scope: 'Actual loopback browser EventSource/WebSocket and local WebRTC data/synthetic video. In-memory signaling,no ICE servers,physical capture,Internet/NAT/TURN/SFU,lost-packet/reliability or latency benchmark. No SSE durable replay/application commit guarantee.',
    cleanup: 'EventSources and WebSockets closed,peer connections closed,synthetic/remote tracks stopped,drawing timer cleared,video removed.' };
};
