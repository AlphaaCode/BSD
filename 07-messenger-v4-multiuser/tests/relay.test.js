// Tests for relay.js (client side of the TP07 group chat): node --test tests/relay.test.js   (Node 18+)
// The connection is tested with a fake WebSocket and a fake timer, so no server or network is needed.
// The real server is tested by tests/test_server.py (pytest).
const test = require('node:test');
const assert = require('node:assert/strict');
const Relay = require('../relay.js');
const Suite = require('../suite.js');

// ---------- frames sent ----------
test('a message frame holds only the cipher name and the ciphertext', () => {
  const r = Suite.run('caesar', 'HELLO', '3', false);
  assert.equal(Relay.messageFrame('caesar', r.output), '{"type":"message","cipher":"caesar","ciphertext":"KHOOR"}');
});

test('name and typing frames', () => {
  assert.deepEqual(JSON.parse(Relay.nameFrame('Alice')), { type: 'name', name: 'Alice' });
  assert.deepEqual(JSON.parse(Relay.typingFrame()), { type: 'typing' }); // no draft text, ever
});

test('size limit: 10 000 characters, same as the server', () => {
  assert.equal(Relay.sizeError('A'.repeat(10000)), null);
  assert.equal(Relay.sizeError('A'.repeat(10001)), Relay.TOO_LONG_MSG);
});

// ---------- frames received ----------
test('parseFrame accepts the five server frames', () => {
  const frames = [
    { type: 'message', sender: 'Alice', cipher: 'transposition', ciphertext: 'X', time: '2026-12-03T10:00:00' },
    { type: 'welcome', name: 'User1' },
    { type: 'system', text: 'Bob joined the chat', users: ['Alice', 'Bob'] },
    { type: 'typing', sender: 'Bob' },
    { type: 'error', about: 'name', message: 'Please choose a name.' },
  ];
  for (const f of frames) assert.deepEqual(Relay.parseFrame(JSON.stringify(f)), f);
});

test('parseFrame ignores anything unexpected instead of crashing the page', () => {
  for (const raw of ['not json', '', 'null', '42', '[]', '{"type":"other"}',
    '{"type":"message","cipher":"caesar","ciphertext":"x","time":"t"}',                 // no sender
    '{"type":"message","sender":"A","cipher":"rot13","ciphertext":"x","time":"t"}',
    '{"type":"message","sender":7,"cipher":"caesar","ciphertext":"x","time":"t"}',
    '{"type":"welcome"}', '{"type":"system","text":"x","users":"Alice"}', '{"type":"system","text":"x","users":[1]}',
    '{"type":"typing"}', '{"type":"error","message":"x"}', '{"type":"connection","client_id":"User1"}']) {
    assert.equal(Relay.parseFrame(raw), null, raw);
  }
});

// ---------- connection with a fake network ----------
function fakeNetwork() {
  const sockets = [];
  const timers = [];
  class FakeWS {
    constructor(url) { this.url = url; this.readyState = 0; this.sent = []; sockets.push(this); }
    send(text) { this.sent.push(text); }
    close() { this.readyState = 3; }
    serverAccepts() { this.readyState = 1; this.onopen(); }
    serverSays(text) { this.onmessage({ data: text }); }
    drop(code = 1006) { this.readyState = 3; this.onclose({ code }); }
  }
  return { sockets, timers, WebSocket: FakeWS, setTimeout: (fn, ms) => timers.push({ fn, ms }), runTimer() { timers.shift().fn(); } };
}

function start(net) {
  const log = { status: [], frames: [] };
  const link = Relay.connect({
    WebSocket: net.WebSocket, setTimeout: net.setTimeout,
    onStatus: (s, info) => log.status.push(info ? s + ':' + info.retryIn : s),
    onFrame: (f) => log.frames.push(f),
  });
  return { link, log };
}

test('connects to ws://localhost:8764; send() works only once open', () => {
  const net = fakeNetwork();
  const { link, log } = start(net);
  assert.equal(net.sockets[0].url, 'ws://localhost:8764');
  assert.equal(link.send('x'), false);
  net.sockets[0].serverAccepts();
  assert.equal(link.send('hello'), true);
  assert.deepEqual([log.status, net.sockets[0].sent], [['connecting', 'open'], ['hello']]);
});

test('only valid frames reach the page', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].serverAccepts();
  net.sockets[0].serverSays('garbage');
  net.sockets[0].serverSays('{"type":"welcome","name":"User1"}');
  assert.deepEqual(log.frames, [{ type: 'welcome', name: 'User1' }]);
});

test('reconnects by itself after 1 s, 2 s, 4 s ... and starts again at 1 s after success', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].drop(); net.runTimer();
  net.sockets[1].drop(); net.runTimer();
  net.sockets[2].drop();
  assert.deepEqual(log.status, ['connecting', 'closed:1000', 'connecting', 'closed:2000', 'connecting', 'closed:4000']);
  net.runTimer();
  net.sockets[3].serverAccepts();
  net.sockets[3].drop();
  assert.equal(log.status[log.status.length - 1], 'closed:1000');
  assert.deepEqual([0, 1, 2, 3, 4, 10].map(Relay.retryDelay), [1000, 2000, 4000, 8000, 10000, 10000]);
});

test('close() stops for good: no reconnection', () => {
  const net = fakeNetwork();
  const { link } = start(net);
  net.sockets[0].serverAccepts();
  link.close();
  net.sockets[0].onclose({ code: 1000 });
  assert.equal(net.timers.length, 0);
});

test('status texts', () => {
  assert.equal(Relay.statusText('open', null, 'Alice', 3), 'Connected as Alice · 3 online');
  assert.match(Relay.statusText('closed', { code: 1006, retryIn: 4000 }), /Retrying in 4 s/);
  assert.match(Relay.statusText('closed', { code: 1009, retryIn: 1000 }), /too big/);
});
