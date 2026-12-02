// Tests for caesar.js. Run with:  node --test tests/caesar.test.js   (or run_tests.bat / run_tests.sh)
// The cases come from tests/vectors.json, the same file the Python tests use,
// so caesar.js and caesar.py are checked against exactly the same expected values.
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Caesar = require('../caesar.js');

const V = JSON.parse(fs.readFileSync(path.join(__dirname, 'vectors.json'), 'utf8'));
const PANGRAM = 'The quick brown fox jumps over the lazy dog';

// ---------- known vectors (textbook values, written by hand) ----------
test('HELLO + 3 = KHOOR', () => {
  assert.equal(Caesar.encrypt('HELLO', 3), 'KHOOR');
  assert.equal(Caesar.decrypt('KHOOR', 3), 'HELLO');
});

test('Wikipedia pangram', () => {
  assert.equal(Caesar.encrypt('THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG', 3),
    'WKH TXLFN EURZQ IRA MXPSV RYHU WKH ODCB GRJ');
});

test('alphabet wraps around', () => {
  assert.equal(Caesar.encrypt('XYZ', 3), 'ABC');
  assert.equal(Caesar.decrypt('ABC', 3), 'XYZ');
});

// ---------- shared vectors ----------
for (const c of V.shift) {
  test(`encrypt/decrypt ${JSON.stringify(c.text.slice(0, 14))} + ${c.key}`, () => {
    assert.equal(Caesar.encrypt(c.text, c.key), c.result);
    assert.equal(Caesar.decrypt(c.result, c.key), c.text);
  });
}

for (const c of V.alphabet) {
  test(`shiftedAlphabet(${c.key})`, () => assert.equal(Caesar.shiftedAlphabet(c.key), c.alphabet));
}

// ---------- properties ----------
test('round trip for every key and tricky text', () => {
  const text = PANGRAM + ' ÉCOLE été straße مرحبا 🔒 123 !?\n\t';
  for (let key = -60; key <= 60; key++) assert.equal(Caesar.decrypt(Caesar.encrypt(text, key), key), text);
});

test('keys repeat every 26 (JavaScript % can be negative: -3 % 26 === -3)', () => {
  for (let key = -30; key < 30; key++) assert.equal(Caesar.encrypt(PANGRAM, key), Caesar.encrypt(PANGRAM, key + 26));
});

test('key 0 and 26 change nothing', () => {
  assert.equal(Caesar.encrypt(PANGRAM, 0), PANGRAM);
  assert.equal(Caesar.encrypt(PANGRAM, 26), PANGRAM);
});

test('decrypting with a shift above 26 works (the original gave garbage characters)', () => {
  assert.equal(Caesar.decrypt('a', 30), 'w');
  assert.equal(Caesar.decrypt(Caesar.encrypt('Hello', 30), 30), 'Hello');
});

test('ROT13 applied twice is identity', () => {
  assert.equal(Caesar.encrypt(Caesar.encrypt(PANGRAM, 13), 13), PANGRAM);
});

test('case is kept and non-letters are untouched', () => {
  assert.equal(Caesar.encrypt('Ab, 12! é\n', 1), 'Bc, 12! é\n');
});

test('weakness: only 25 keys, so brute force finds the plaintext', () => {
  const candidates = Array.from({ length: 26 }, (_, k) => Caesar.decrypt('KHOOR', k));
  assert.equal(new Set(candidates).size, 26);
  assert.equal(candidates[3], 'HELLO');
});

// ---------- parseKey ----------
for (const c of V.parse_key_ok) {
  test(`parseKey(${JSON.stringify(c.input.slice(0, 12))}) = ${c.shift}`, () => assert.equal(Caesar.parseKey(c.input), c.shift));
}
for (const c of V.parse_key_error) {
  test(`parseKey(${JSON.stringify(c.input)}) is refused`, () => {
    assert.throws(() => Caesar.parseKey(c.input), { message: c.message });
  });
}

test('parseKey handles a 10000-digit key', () => {
  let expected = 0;
  for (let i = 0; i < 10000; i++) expected = (expected * 10 + 7) % 26;
  assert.equal(Caesar.parseKey('7'.repeat(10000)), expected);
});

// ---------- hints shown in the UI ----------
for (const c of V.key_notice) {
  test(`keyNotice(${JSON.stringify(c.key)}, ${c.shift})`, () => assert.deepEqual(Caesar.keyNotice(c.key, c.shift), c.notice));
}
for (const c of V.kept_note) {
  test(`keptNote(${JSON.stringify(c.text)})`, () => assert.equal(Caesar.keptNote(c.text), c.note));
}
for (const c of V.first_letter_example) {
  test(`firstLetterExample(${JSON.stringify(c.text)}, ${c.key}, ${c.decrypting})`, () => {
    assert.equal(Caesar.firstLetterExample(c.text, c.key, c.decrypting), c.example);
  });
}
