// Tests for relay.js (client side of TP08): node --test tests/relay.test.js   (Node 18+)
// The connection is tested with a fake WebSocket and a fake timer, so no server or network is needed.
// The real server is tested by tests/test_server.py (pytest).
const test = require('node:test');
const assert = require('node:assert/strict');
const Relay = require('../relay.js');
const Suite = require('../suite.js');

// ---------- frames sent ----------
test('a message frame holds only the recipient, the cipher name and the ciphertext', () => {
  const r = Suite.run('caesar', 'HELLO', '3', false);
  assert.equal(Relay.messageFrame('bob', 'caesar', r.output), '{"type":"message","target":"bob","cipher":"caesar","ciphertext":"KHOOR"}');
});

test('account frames', () => {
  assert.deepEqual(JSON.parse(Relay.registerFrame('alice', 'Secret123')), { type: 'register', username: 'alice', password: 'Secret123' });
  assert.deepEqual(JSON.parse(Relay.loginFrame('alice', 'Secret123')), { type: 'login', username: 'alice', password: 'Secret123' });
  assert.deepEqual(JSON.parse(Relay.resumeFrame('T0K3N')), { type: 'resume', token: 'T0K3N' }); // no password
  assert.deepEqual(JSON.parse(Relay.logoutFrame()), { type: 'logout' });
  assert.deepEqual(JSON.parse(Relay.historyFrame('global')), { type: 'history', target: 'global' });
  assert.deepEqual(JSON.parse(Relay.profileFrame('Alice M.', 'hi', '#ff8800')),
    { type: 'profile', profile: { display_name: 'Alice M.', bio: 'hi', color: '#ff8800' } });
});

// ---------- the same rules as accounts.py ----------
test('usernames: 3-20 letters (any alphabet), digits, _ - . and no spaces', () => {
  for (const good of ['alice', '  Bob  ', 'jean-luc.p_2', 'مريم', 'élodie', 'x'.repeat(20)]) {
    assert.equal(Relay.checkUsername(good), null, good);
  }
  for (const bad of ['', 'ab', 'x'.repeat(21)]) assert.match(Relay.checkUsername(bad), /3 to 20/, bad);
  for (const bad of ['a b', '<b>x</b>', 'tab\there', 'zero​width', "o'neil"]) assert.match(Relay.checkUsername(bad), /no spaces/, bad);
});

test('passwords: at least 8 characters, at most 256, typed twice the same', () => {
  assert.equal(Relay.checkPassword('a long sentence', 'a long sentence'), null);
  assert.match(Relay.checkPassword('short', 'short'), /at least 8/);
  assert.match(Relay.checkPassword('x'.repeat(257), 'x'.repeat(257)), /too long/);
  assert.match(Relay.checkPassword('Secret123', 'Secret124'), /different/);
});

test('size limit: 10 000 characters, same as the server', () => {
  assert.equal(Relay.sizeError('A'.repeat(10000)), null);
  assert.equal(Relay.sizeError('A'.repeat(10001)), Relay.TOO_LONG_MSG);
});

// ---------- frames received ----------
const message = { type: 'message', sender: 'alice', target: 'global', cipher: 'vigenere', ciphertext: 'X', time: '2026-12-03T10:00:00' };
const profile = { display_name: 'Alice', bio: '', color: '#22d3ee' };

test('parseFrame accepts the server frames', () => {
  const frames = [
    { type: 'registered', username: 'alice' },
    { type: 'welcome', username: 'alice', token: 'abc', profile },
    { type: 'users', users: [{ username: 'alice', ...profile }] },
    message,
    { type: 'profile', profile },
    { type: 'logged_out' },
    { type: 'error', about: 'login', message: 'Wrong username or password.' },
  ];
  for (const f of frames) assert.deepEqual(Relay.parseFrame(JSON.stringify(f)), f);
});

test('a history keeps the valid messages and skips the others', () => {
  const old = { sender: 'alice', target: 'global', encrypted: 'secret', method: 'none', timestamp: 't' }; // original format
  const got = Relay.parseFrame(JSON.stringify({ type: 'history', target: 'global', messages: [message, old, null, 42] }));
  assert.deepEqual(got.messages, [message]);
});

test('parseFrame ignores anything unexpected instead of crashing the page', () => {
  for (const raw of ['not json', '', 'null', '42', '[]', '{"type":"other"}', '{"type":"registered"}',
    '{"type":"welcome","username":"alice","token":"t"}',                               // no profile
    '{"type":"welcome","username":"alice","profile":{"display_name":"a","bio":"","color":"#000000"}}', // no token
    JSON.stringify({ ...message, cipher: 'none' }), JSON.stringify({ ...message, sender: 7 }),
    '{"type":"users","users":[{"username":"a"}]}', '{"type":"history","messages":[]}',
    '{"type":"error","message":"x"}', '{"type":"login_success","token":"t","username":"alice"}']) {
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

test('connects to ws://localhost:8766; send() works only once open', () => {
  const net = fakeNetwork();
  const { link, log } = start(net);
  assert.equal(net.sockets[0].url, 'ws://localhost:8766');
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
  net.sockets[0].serverSays('{"type":"logged_out"}');
  assert.deepEqual(log.frames, [{ type: 'logged_out' }]);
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
  assert.equal(Relay.statusText('open', null, 'alice'), 'Connected as @alice');
  assert.equal(Relay.statusText('open', null, null), 'Connected: please log in');
  assert.match(Relay.statusText('closed', { code: 1006, retryIn: 4000 }), /Retrying in 4 s/);
  assert.match(Relay.statusText('closed', { code: 1009, retryIn: 1000 }), /too big/);
});
