// Tests for relay.js (the client side of TP05): node --test tests/relay.test.js   (Node 18+)
// The connection is tested with a fake WebSocket and a fake timer, so no server or network is needed.
// The real server is tested by tests/test_server.py (pytest).
const test = require('node:test');
const assert = require('node:assert/strict');
const Relay = require('../relay.js');
const Suite = require('../suite.js');

// ---------- frames ----------
test('a page sends only the cipher name and the ciphertext', () => {
  const r = Suite.run('caesar', 'HELLO', '3', false);
  const frame = Relay.messageFrame('caesar', r.output);
  assert.equal(frame, '{"type":"message","cipher":"caesar","ciphertext":"KHOOR"}');
  assert.ok(!frame.includes('HELLO') && !frame.includes('"3"'));
});

test('the Vigenère vector of the subject, as it travels', () => {
  const r = Suite.run('vigenere', "ATTAQUE A L'AUBE", 'CLE', false);
  assert.deepEqual(JSON.parse(Relay.messageFrame('vigenere', r.output)),
    { type: 'message', cipher: 'vigenere', ciphertext: "CEXCBYG L P'CFFG" });
});

test('parseFrame accepts the four server frames', () => {
  const m = { type: 'message', cipher: 'caesar', ciphertext: 'KHOOR', time: '2026-12-02T10:00:00' };
  assert.deepEqual(Relay.parseFrame(JSON.stringify(m)), m);
  assert.deepEqual(Relay.parseFrame('{"type":"sent","delivered":2}'), { type: 'sent', delivered: 2 });
  assert.deepEqual(Relay.parseFrame('{"type":"online","count":3}'), { type: 'online', count: 3 });
  assert.deepEqual(Relay.parseFrame('{"type":"error","message":"x"}'), { type: 'error', message: 'x' });
});

test('parseFrame ignores anything unexpected instead of crashing the page', () => {
  for (const raw of ['not json', '', 'null', '42', '[]', '{"type":"message"}',
    '{"type":"message","cipher":"rot13","ciphertext":"x","time":"t"}',
    '{"type":"message","cipher":"caesar","ciphertext":5,"time":"t"}',
    '{"type":"sent","delivered":"2"}', '{"type":"online"}', '{"type":"error","message":7}', '{"type":"other"}']) {
    assert.equal(Relay.parseFrame(raw), null, raw);
  }
});

test('size limit: 10 000 characters, same as the server', () => {
  assert.equal(Relay.sizeError('A'.repeat(10000)), null);
  assert.equal(Relay.sizeError('A'.repeat(10001)), Relay.TOO_LONG_MSG);
});

// ---------- connection with a fake network ----------
function fakeNetwork() {
  const sockets = [];
  const timers = [];
  class FakeWS {
    constructor(url) { this.url = url; this.readyState = 0; this.sent = []; sockets.push(this); }
    send(text) { this.sent.push(text); }
    close() { this.readyState = 3; }
    // helpers for the test
    serverAccepts() { this.readyState = 1; this.onopen(); }
    serverSays(text) { this.onmessage({ data: text }); }
    drop(code = 1006) { this.readyState = 3; this.onclose({ code }); }
  }
  return {
    sockets, timers, WebSocket: FakeWS,
    setTimeout: (fn, ms) => timers.push({ fn, ms }),
    runTimer() { timers.shift().fn(); },
  };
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

test('connects to ws://localhost:8762 and reports the state', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  assert.equal(net.sockets[0].url, 'ws://localhost:8762');
  net.sockets[0].serverAccepts();
  assert.deepEqual(log.status, ['connecting', 'open']);
});

test('send() refuses while not connected, works once open', () => {
  const net = fakeNetwork();
  const { link } = start(net);
  assert.equal(link.send('x'), false);
  net.sockets[0].serverAccepts();
  assert.equal(link.send('hello'), true);
  assert.deepEqual(net.sockets[0].sent, ['hello']);
});

test('only valid frames reach the page', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].serverAccepts();
  net.sockets[0].serverSays('garbage');
  net.sockets[0].serverSays('{"type":"online","count":2}');
  assert.deepEqual(log.frames, [{ type: 'online', count: 2 }]);
});

test('reconnects by itself after 1 s, 2 s, 4 s ... (max 10 s), and starts again at 1 s after success', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].drop();          // server not running
  net.runTimer();
  net.sockets[1].drop();
  net.runTimer();
  net.sockets[2].drop();
  assert.deepEqual(log.status, ['connecting', 'closed:1000', 'connecting', 'closed:2000', 'connecting', 'closed:4000']);
  net.runTimer();
  net.sockets[3].serverAccepts();  // server is back
  net.sockets[3].drop();           // and restarts once more
  assert.equal(log.status[log.status.length - 1], 'closed:1000');
  assert.deepEqual([0, 1, 2, 3, 4, 5, 10].map(Relay.retryDelay), [1000, 2000, 4000, 8000, 10000, 10000, 10000]);
});

test('close() stops for good: no reconnection', () => {
  const net = fakeNetwork();
  const { link, log } = start(net);
  net.sockets[0].serverAccepts();
  link.close();
  net.sockets[0].onclose({ code: 1000 });
  while (net.timers.length) net.runTimer();  // nothing a leftover timer does may reconnect or report
  assert.equal(net.sockets.length, 1);
  assert.deepEqual(log.status, ['connecting', 'open']);
});

test('another program on the port (connects, never speaks the protocol) is reported as "wrong"', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].serverAccepts();
  net.sockets[0].serverSays('{"type":"connection","message":"Connected to Secure Messenger Server"}');  // not our protocol
  assert.equal(net.timers[0].ms, Relay.SILENCE_MS);
  net.runTimer();
  assert.deepEqual(log.status, ['connecting', 'open', 'wrong']);
  assert.match(Relay.statusText('wrong', null, '?'), /port 8762/);
});

test('the real relay (its first frame arrives at once) is never reported as "wrong"', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].serverAccepts();
  net.sockets[0].serverSays('{"type":"online","count":1}');
  net.runTimer();
  assert.deepEqual(log.status, ['connecting', 'open']);
});

test('a dropped connection cancels the "wrong" report of the old socket', () => {
  const net = fakeNetwork();
  const { log } = start(net);
  net.sockets[0].serverAccepts();
  net.sockets[0].drop();
  net.runTimer();  // the silence timer of the dead socket: must stay quiet
  assert.deepEqual(log.status, ['connecting', 'open', 'closed:1000']);
});

test('status texts', () => {
  assert.equal(Relay.statusText('open', null, 2), 'Connected to the server · 2 online');
  assert.match(Relay.statusText('closed', { code: 1006, retryIn: 4000 }, 0), /Retrying in 4 s/);
  assert.match(Relay.statusText('closed', { code: 1009, retryIn: 1000 }, 0), /too big/);
});
