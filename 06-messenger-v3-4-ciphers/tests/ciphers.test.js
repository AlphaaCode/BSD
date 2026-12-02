// Tests of the two TP06 ciphers (substitution, columnar transposition) and of their place in suite.js.
// node --test tests/ciphers.test.js   (Node 18+)
const test = require('node:test');
const assert = require('node:assert/strict');
const Substitution = require('../substitution.js');
const Transposition = require('../transposition.js');
const Suite = require('../suite.js');

const KEY = 'PHQGIUMEAYLNOFDXJKRCVSTZWB'; // A->P, B->H, C->Q, ... (the example key of the pages)

// ---------- substitution ----------
test('substitution: known vectors (worked by hand from the key table)', () => {
  assert.equal(Substitution.encrypt('HELLO', KEY), 'EINND');
  assert.equal(Substitution.encrypt('ABCDEFGHIJKLMNOPQRSTUVWXYZ', KEY), KEY);
  assert.equal(Substitution.decrypt('EINND', KEY), 'HELLO');
});

test("substitution: same text rules as Vigenère (capitals, no accents, the rest copied)", () => {
  assert.equal(Substitution.encrypt("Attaque à l'aube", KEY), "PCCPJVI P N'PVHI");
  assert.equal(Substitution.encrypt('été 2026 !', KEY), 'ICI 2026 !');
  assert.equal(Substitution.encrypt('', KEY), '');
});

test('substitution: round trip', () => {
  for (const t of ['HELLO WORLD', "RENDEZ-VOUS A 14H, SALLE B12 !", 'مرحبا 🙂', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']) {
    assert.equal(Substitution.decrypt(Substitution.encrypt(t, KEY), KEY), t);
  }
});

test('substitution: the key may be lowercase, with spaces or accents', () => {
  assert.equal(Substitution.parseKey('phqgi umeay lnofd xjkrc vstzw b'), KEY);
  assert.equal(Substitution.encrypt('HELLO', 'phqgi-umeay-lnofd-xjkrc-vstzw-b'), 'EINND');
});

test('substitution: bad keys are refused with a clear reason', () => {
  assert.throws(() => Substitution.parseKey(''), /Please enter a cipher alphabet/);
  assert.throws(() => Substitution.parseKey('123 !'), /Please enter a cipher alphabet/);
  assert.throws(() => Substitution.parseKey('ABC'), /it has 3 letters\)\. Missing: 23 letters\./);
  // 26 letters but A twice and Z missing: two letters would encrypt to A, decryption would be ambiguous
  assert.throws(() => Substitution.parseKey('ABCDEFGHIJKLMNOPQRSTUVWXYA'), /Missing: Z\. Used twice: A\./);
  assert.throws(() => Substitution.parseKey(KEY + 'A'), /it has 27 letters\)\. Used twice: A\./);
  assert.throws(() => Substitution.encrypt('HELLO', 'ABC'), /exactly once/);
});

// ---------- transposition ----------
test('transposition: the classic ZEBRAS example (irregular columns, no padding)', () => {
  assert.deepEqual(Transposition.columnOrder('ZEBRAS'), [4, 2, 1, 3, 5, 0]);
  assert.equal(Transposition.encrypt('WEAREDISCOVEREDFLEEATONCE', 'ZEBRAS'), 'EVLNACDTESEAROFODEECWIREE');
  assert.equal(Transposition.decrypt('EVLNACDTESEAROFODEECWIREE', 'ZEBRAS'), 'WEAREDISCOVEREDFLEEATONCE');
});

test('transposition: a short example worked by hand', () => {
  // CLE -> order C(0), E(2), L(1). HELLOWORLD in rows: HEL / LOW / ORL / D
  // column 0 = HLOD, column 2 = LWL, column 1 = EOR
  assert.equal(Transposition.encrypt('HELLOWORLD', 'CLE'), 'HLODLWLEOR');
});

test('transposition: only the order changes, every character is kept (spaces, "_", case, accents)', () => {
  const text = "Rendez-vous à 14h_30,\nsalle B 🙂";
  const c = Transposition.encrypt(text, 'ZEBRAS');
  assert.notEqual(c, text);
  assert.deepEqual(Array.from(c).sort(), Array.from(text).sort()); // same characters, other order
  assert.equal(Transposition.decrypt(c, 'ZEBRAS'), text);
});

test('transposition: round trip for many lengths and keys (full and partial last row)', () => {
  for (const key of ['ZEBRAS', 'CLE', 'HELLO', 'clé', 'AB', 'A', 'TRANSPOSITIONKEYWORD']) {
    for (let n = 0; n <= 25; n++) {
      const t = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.slice(0, n);
      assert.equal(Transposition.decrypt(Transposition.encrypt(t, key), key), t, key + ' / ' + n);
    }
  }
});

test('transposition: repeated letters in the keyword are read from left to right', () => {
  // HELLO: E(1), H(0), L(2), L(3), O(4)
  assert.deepEqual(Transposition.columnOrder('HELLO'), [1, 0, 2, 3, 4]);
});

test('transposition: the keyword ignores case, accents, digits and spaces', () => {
  assert.deepEqual(Transposition.columnOrder('Zèbras 2'), Transposition.columnOrder('ZEBRAS'));
  assert.throws(() => Transposition.columnOrder('123'), /at least one letter/);
});

test('transposition: an emoji is moved as one character, never cut in half', () => {
  const c = Transposition.encrypt('🙂ab', 'BA');
  assert.equal(c, 'a🙂b');
  assert.equal(Transposition.decrypt(c, 'BA'), '🙂ab');
});

// ---------- suite.run for the new ciphers ----------
test('suite: substitution explains the key, refuses a bad alphabet', () => {
  const ok = Suite.run('substitution', 'HELLO', KEY, false);
  assert.equal(ok.output, 'EINND');
  assert.match(ok.keyNotes[0][1], /A → P, B → H, C → Q/);
  const bad = Suite.run('substitution', 'HELLO', 'ABC', false);
  assert.equal(bad.output, '');
  assert.match(bad.keyError, /exactly once/);
  const same = Suite.run('substitution', 'HELLO', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', false);
  assert.equal(same.keyNotes[0][0], 'warn'); // A-Z in order = no encryption at all
  assert.match(Suite.run('substitution', 'été', KEY, false).textNotes[0][1], /accents are removed/);
  assert.equal(Suite.run('substitution', 'EINND', KEY, true).output, 'HELLO');
});

test('suite: transposition explains the column order, warns about a one-letter keyword', () => {
  const ok = Suite.run('transposition', 'WEAREDISCOVEREDFLEEATONCE', 'ZEBRAS', false);
  assert.equal(ok.output, 'EVLNACDTESEAROFODEECWIREE');
  assert.equal(ok.keyNotes[0][1], 'Key used: ZEBRAS = 6 columns, read in the order 5, 3, 2, 4, 6, 1.');
  const one = Suite.run('transposition', 'HELLO', 'A', false);
  assert.equal(one.output, 'HELLO');
  assert.equal(one.keyNotes[1][0], 'warn');
  assert.equal(Suite.run('transposition', 'x', '', false).keyError, Suite.NO_KEYWORD_MSG);
  assert.equal(Suite.run('transposition', 'x', '42', false).keyError, Suite.KEYWORD_NO_LETTER_MSG);
  assert.equal(Suite.run('transposition', 'EVLNACDTESEAROFODEECWIREE', 'ZEBRAS', true).output, 'WEAREDISCOVEREDFLEEATONCE');
});

test('suite: wrong key on the receiver gives gibberish, not the message', () => {
  const c = Suite.run('transposition', 'ATTAQUE A L AUBE', 'ZEBRAS', false).output;
  assert.notEqual(Suite.run('transposition', c, 'CLE', true).output, 'ATTAQUE A L AUBE');
  const s = Suite.run('substitution', 'ATTAQUE', KEY, false).output;
  assert.notEqual(Suite.run('substitution', s, 'QWERTYUIOPASDFGHJKLZXCVBNM', true).output, 'ATTAQUE');
});
