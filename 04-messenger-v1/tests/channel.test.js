// Tests for TP04: node --test tests/channel.test.js   (Node 18+, nothing to install)
// The sender and receiver pages only draw the interface; everything they do goes through
// suite.js (the ciphers of TP01/TP02) and channel.js (what is stored), tested here.
const test = require('node:test');
const assert = require('node:assert/strict');
const Suite = require('../suite.js');
const Channel = require('../channel.js');

// A stand-in for the browser's localStorage (same three methods).
function fakeStorage(limit = Infinity) {
  const data = new Map();
  return {
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => {
      if (String(v).length > limit) throw new Error('QuotaExceededError'); // what a full browser does
      data.set(k, String(v));
    },
    removeItem: (k) => data.delete(k),
    raw: (k) => data.get(k),
  };
}

// What the two pages do, without the interface.
function senderSends(storage, cipher, key, text) {
  const r = Suite.run(cipher, text, key, false);
  assert.equal(r.keyError, null);
  Channel.append(storage, Channel.makeMessage(cipher, r.output));
  return r.output;
}
function receiverReads(storage, keys) {
  return Channel.read(storage).messages.map((m) => Suite.run(m.cipher, m.ciphertext, keys[m.cipher], true).output);
}

test('sender -> channel -> receiver with the same key gives the message back', () => {
  const s = fakeStorage();
  assert.equal(senderSends(s, 'caesar', '3', 'HELLO'), 'KHOOR');
  assert.equal(senderSends(s, 'vigenere', 'CLE', "ATTAQUE A L'AUBE"), "CEXCBYG L P'CFFG");
  assert.deepEqual(receiverReads(s, { caesar: '3', vigenere: 'CLE' }), ['HELLO', "ATTAQUE A L'AUBE"]);
});

test('the channel holds only ciphertext: no plaintext, no key (the original stored both)', () => {
  const s = fakeStorage();
  senderSends(s, 'vigenere', 'SECRETKEY', 'meet me at noon');
  senderSends(s, 'caesar', '17', 'the password is tulipe');
  const stored = s.raw(Channel.STORAGE_KEY);
  for (const leak of ['meet', 'noon', 'MEET', 'NOON', 'SECRETKEY', 'tulipe', 'password', '"17"', 'key', 'original']) {
    assert.ok(!stored.includes(leak), `"${leak}" must not be in the channel: ${stored}`);
  }
  assert.deepEqual(Object.keys(JSON.parse(stored)[0]).sort(), ['cipher', 'ciphertext', 'time']);
});

test('the receiver with the wrong key gets gibberish', () => {
  const s = fakeStorage();
  senderSends(s, 'caesar', '3', 'HELLO');
  senderSends(s, 'vigenere', 'CLE', 'ATTAQUE');
  const [c, v] = receiverReads(s, { caesar: '4', vigenere: 'CLF' });
  assert.notEqual(c, 'HELLO');
  assert.notEqual(v, 'ATTAQUE');
});

test('messages keep their order and their cipher', () => {
  const s = fakeStorage();
  for (let i = 0; i < 5; i++) senderSends(s, i % 2 ? 'vigenere' : 'caesar', i % 2 ? 'KEY' : '5', 'message ' + i);
  const msgs = Channel.read(s).messages;
  assert.equal(msgs.length, 5);
  assert.deepEqual(msgs.map((m) => m.cipher), ['caesar', 'vigenere', 'caesar', 'vigenere', 'caesar']);
  assert.deepEqual(receiverReads(s, { caesar: '5', vigenere: 'KEY' }),
    ['message 0', 'MESSAGE 1', 'message 2', 'MESSAGE 3', 'message 4']); // Vigenère = TP02 rules: capitals
});

test('a message with HTML stays text (the pages use textContent, and the channel does not change it)', () => {
  const s = fakeStorage();
  const evil = '<img src=x onerror="alert(1)">';
  senderSends(s, 'caesar', '1', evil);
  assert.deepEqual(receiverReads(s, { caesar: '1' }), [evil]);
});

test('accents and Arabic survive the trip (Caesar leaves them, Vigenère normalises)', () => {
  const s = fakeStorage();
  senderSends(s, 'caesar', '3', 'Café ع');
  senderSends(s, 'vigenere', 'clé', 'Été');
  assert.deepEqual(receiverReads(s, { caesar: '3', vigenere: 'CLE' }), ['Café ع', 'ETE']);
});

test('empty, broken or foreign channel content never crashes the receiver', () => {
  assert.deepEqual(Channel.parseChannel(null), { messages: [], skipped: 0, broken: false });
  assert.deepEqual(Channel.parseChannel(''), { messages: [], skipped: 0, broken: false });
  assert.deepEqual(Channel.parseChannel('{oops'), { messages: [], skipped: 0, broken: true });
  assert.deepEqual(Channel.parseChannel('{"a":1}'), { messages: [], skipped: 0, broken: true });
  const old = JSON.stringify([{ original: 'HELLO', encrypted: 'KHOOR', method: 'caesar', key: '3' }, null, 42,
    { time: 't', cipher: 'rot13', ciphertext: 'x' }, { time: 't', cipher: 'caesar', ciphertext: 'KHOOR' }]);
  const r = Channel.parseChannel(old);
  assert.equal(r.messages.length, 1);
  assert.equal(r.skipped, 4);
});

test('sending into a broken channel starts a new list instead of failing', () => {
  const s = fakeStorage();
  s.setItem(Channel.STORAGE_KEY, '{oops');
  senderSends(s, 'caesar', '3', 'HELLO');
  assert.equal(Channel.read(s).messages.length, 1);
});

test('a full channel gives a friendly error and the message is NOT counted as sent', () => {
  const s = fakeStorage(200);
  senderSends(s, 'caesar', '3', 'short');
  assert.throws(() => senderSends(s, 'caesar', '3', 'A'.repeat(500)), { message: Channel.FULL_MSG });
  assert.equal(Channel.read(s).messages.length, 1); // the first message is still there, nothing half-written
});

test('append refuses something that is not a message', () => {
  assert.throws(() => Channel.append(fakeStorage(), { encrypted: 'x', key: '3' }), /Not a valid message/);
});

test('clear empties the channel', () => {
  const s = fakeStorage();
  senderSends(s, 'caesar', '3', 'HELLO');
  Channel.clear(s);
  assert.equal(Channel.read(s).messages.length, 0);
});

test('getStorage returns null when the browser blocks localStorage', () => {
  const blocked = {};
  Object.defineProperty(blocked, 'localStorage', { get() { throw new Error('SecurityError'); } });
  assert.equal(Channel.getStorage(blocked), null);
  const ok = { localStorage: fakeStorage() };
  assert.equal(Channel.getStorage(ok), ok.localStorage);
});

test('makeMessage records the time as ISO text', () => {
  const m = Channel.makeMessage('caesar', 'KHOOR', new Date('2026-12-02T10:00:00Z'));
  assert.deepEqual(m, { time: '2026-12-02T10:00:00.000Z', cipher: 'caesar', ciphertext: 'KHOOR' });
  assert.ok(Channel.isMessage(m));
});

test('a message longer than MAX_LENGTH is refused before sending, and skipped if found in the channel', () => {
  assert.equal(Channel.sizeError('A'.repeat(Channel.MAX_LENGTH)), null);
  assert.equal(Channel.sizeError('A'.repeat(Channel.MAX_LENGTH + 1)), Channel.TOO_LONG_MSG);
  const big = { time: 't', cipher: 'caesar', ciphertext: 'A'.repeat(Channel.MAX_LENGTH + 1) };
  assert.equal(Channel.isMessage(big), false);
  assert.throws(() => Channel.append(fakeStorage(), big), /Not a valid message/);
  const r = Channel.parseChannel(JSON.stringify([big, Channel.makeMessage('caesar', 'KHOOR')]));
  assert.deepEqual([r.messages.length, r.skipped], [1, 1]);
});
