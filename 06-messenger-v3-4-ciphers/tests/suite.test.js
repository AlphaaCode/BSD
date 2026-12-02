// Tests of the Caesar and Vigenère modules (same files and same tests as TP03-TP05): node --test tests/suite.test.js
// caesar.js and vigenere.js are copies of TP01 / TP02: these tests check that the copies still give the
// textbook results, and that suite.js picks the right cipher and explains bad keys.
const test = require('node:test');
const assert = require('node:assert/strict');
const Caesar = require('../caesar.js');
const Vigenere = require('../vigenere.js');
const Suite = require('../suite.js');

const enc = (cipher, text, key) => Suite.run(cipher, text, key, false);
const dec = (cipher, text, key) => Suite.run(cipher, text, key, true);

// A long French text: letter statistics only mean something on a few hundred letters.
const FRENCH = "Le chiffre de Vigenere a longtemps ete considere comme indechiffrable. Il utilise une cle " +
  "de plusieurs lettres et chaque lettre de la cle donne un decalage different. Ainsi la meme lettre du " +
  "message clair peut devenir plusieurs lettres differentes dans le message chiffre, ce qui brouille les " +
  "frequences. Pourtant Babbage puis Kasiski ont montre qu'en trouvant la longueur de la cle on peut " +
  "decouper le texte en colonnes et casser chaque colonne comme un simple chiffre de Cesar.";

// ---------- known vectors ----------
test('Caesar: HELLO + 3 = KHOOR (textbook)', () => {
  assert.equal(enc('caesar', 'HELLO', '3').output, 'KHOOR');
  assert.equal(dec('caesar', 'KHOOR', '3').output, 'HELLO');
});

test('Vigenère: ATTAQUE A L\'AUBE + CLE = CEXCBYG L P\'CFFG (TP02 subject)', () => {
  assert.equal(enc('vigenere', "ATTAQUE A L'AUBE", 'CLE').output, "CEXCBYG L P'CFFG");
  assert.equal(dec('vigenere', "CEXCBYG L P'CFFG", 'CLE').output, "ATTAQUE A L'AUBE");
});

test('Vigenère: HELLO + KEY = RIJVS (the vector of the original page)', () => {
  assert.equal(enc('vigenere', 'HELLO', 'KEY').output, 'RIJVS');
});

// ---------- Caesar rules (TP01) ----------
test('Caesar keeps lowercase, digits, punctuation and spaces', () => {
  assert.equal(enc('caesar', 'Hello, World! 123', '3').output, 'Khoor, Zruog! 123');
  assert.equal(enc('caesar', '  xyz  ', '3').output, '  abc  '); // wraps around, spaces not trimmed
});

test('Caesar leaves accents and Arabic unchanged and says why', () => {
  const r = enc('caesar', 'Café été ع', '3');
  assert.equal(r.output, 'Fdié éwé ع');
  assert.equal(r.textNotes.length, 1);
  assert.match(r.textNotes[0][1], /stay unchanged/);
});

test('Caesar accepts every whole-number key (refused by the original page)', () => {
  assert.equal(enc('caesar', 'HELLO', '29').output, 'KHOOR');
  assert.equal(enc('caesar', 'HELLO', '-23').output, 'KHOOR');
  assert.equal(enc('caesar', 'HELLO', '-3').output, 'EBIIL');
  assert.equal(enc('caesar', 'HELLO', '26').output, 'HELLO');
  assert.match(enc('caesar', 'HELLO', '29').keyNotes[0][1], /same as shift 3:/);
  assert.match(enc('caesar', 'HELLO', '-3').keyNotes[0][1], /same as shift 23:/); // negative keys wrap round
  assert.equal(enc('caesar', 'HELLO', '0').keyNotes[0][0], 'warn');  // "shift 0 hides nothing"
  assert.deepEqual(enc('caesar', 'HELLO', '3').keyNotes, []);
});

test('Caesar refuses keys that are not whole numbers instead of misreading them', () => {
  for (const bad of ['3.5', '1e1', 'abc', '3abc', '--3']) {
    const r = enc('caesar', 'HELLO', bad);
    assert.equal(r.output, '', bad);
    assert.match(r.keyError, /must be a whole number/, bad);
  }
  assert.match(enc('caesar', 'HELLO', '').keyError, /Please enter a key/);
  assert.match(enc('caesar', 'HELLO', '   ').keyError, /Please enter a key/);
});

// ---------- Vigenère rules (TP02) ----------
test('Vigenère: lowercase and accents are normalised, so they are encrypted too (no leak)', () => {
  // The original page left é/à untouched: "été" came out as "édé" and gave the plaintext away.
  assert.equal(enc('vigenere', "Attaque à l'aube", 'CLE').output, "CEXCBYG L P'CFFG");
  assert.equal(enc('vigenere', 'été', 'KEY').output, Vigenere.encrypt('ETE', 'KEY'));
  assert.doesNotMatch(enc('vigenere', 'été', 'KEY').output, /é/);
  assert.equal(enc('vigenere', 'été', 'KEY').textNotes[0][0], 'info');
  assert.deepEqual(enc('vigenere', 'HELLO', 'KEY').textNotes, []); // nothing to explain
});

test('Vigenère: the key only advances on letters', () => {
  // A B C with key BC: A+1=B, (space skipped, key stays on C) B+2=D, C+1=D
  assert.equal(enc('vigenere', 'A BC', 'BC').output, 'B DD');
  assert.equal(enc('vigenere', '2024 !', 'KEY').output, '2024 !');
});

test('Vigenère: the keyword "clé" is CLE, not "cl" (the original stripped the é)', () => {
  assert.equal(enc('vigenere', 'HELLO', 'clé').output, enc('vigenere', 'HELLO', 'CLE').output);
  assert.equal(Suite.keywordLetters('C L E 2!'), 'CLE');
  assert.match(enc('vigenere', 'HELLO', 'clé').keyNotes[0][1], /CLE = shifts 2, 11, 4/);
});

test('Vigenère: empty keyword or keyword without letters gives a clear English message', () => {
  assert.equal(enc('vigenere', 'HELLO', '').keyError, Suite.NO_KEYWORD_MSG);
  assert.equal(enc('vigenere', 'HELLO', '  ').keyError, Suite.NO_KEYWORD_MSG);
  assert.equal(enc('vigenere', 'HELLO', '123 !').keyError, Suite.KEYWORD_NO_LETTER_MSG);
  assert.equal(enc('vigenere', 'HELLO', '123 !').output, '');
});

test('Vigenère: no arbitrary length limit on the keyword (the original refused 51 letters)', () => {
  const key = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.repeat(3);
  const r = enc('vigenere', FRENCH, key);
  assert.equal(r.keyError, null);
  assert.equal(dec('vigenere', r.output, key).output, Vigenere.normalize(FRENCH));
});

test('Vigenère: a one-letter keyword is flagged as a plain Caesar cipher', () => {
  const r = enc('vigenere', 'HELLO', 'D');
  assert.equal(r.output, 'KHOOR');
  assert.equal(r.keyNotes[1][0], 'warn');
});

// ---------- round trips ----------
test('round trip: decrypt(encrypt(x)) gives x back for both ciphers', () => {
  const texts = ['HELLO', 'Hello, World!', 'zzz aaa', "Attaque à l'aube !", 'line 1\nline 2', ''];
  for (const t of texts) {
    for (const k of ['1', '3', '13', '25', '-7', '100']) {
      assert.equal(dec('caesar', enc('caesar', t, k).output, k).output, t, `caesar ${k} ${t}`);
    }
    for (const k of ['A', 'CLE', 'SECRET', 'clé', 'Z']) {
      assert.equal(dec('vigenere', enc('vigenere', t, k).output, k).output, Vigenere.normalize(t), `vig ${k} ${t}`);
    }
  }
});

test('empty message: empty result, no error', () => {
  assert.deepEqual(enc('caesar', '', '3'), { output: '', keyError: null, keyNotes: [], textNotes: [] });
  assert.equal(enc('vigenere', '', 'CLE').output, '');
});

test('unknown cipher is a programming error', () => {
  assert.throws(() => enc('rot47', 'x', '1'), /Unknown cipher/);
});

// ---------- the point of the TP: frequencies ----------
test('frequencies: counts letters A-Z only, case and accents ignored', () => {
  const f = Suite.frequencies('Aé a! b');
  assert.equal(f.total, 4); // A, E (from é), A, B
  assert.equal(f.counts[0], 2);
  assert.equal(f.counts[1], 1);
  assert.equal(f.counts[4], 1);
  assert.equal(Suite.frequencies('').total, 0);
  assert.equal(Suite.frequencies('').ic, 0);
});

test('Caesar keeps the shape of the language: same sorted counts, same IC', () => {
  const plain = Suite.frequencies(FRENCH);
  const cipher = Suite.frequencies(enc('caesar', FRENCH, '7').output);
  assert.deepEqual([...cipher.counts].sort((a, b) => a - b), [...plain.counts].sort((a, b) => a - b));
  assert.equal(cipher.ic, plain.ic);
  assert.ok(plain.ic > 0.065, 'French text should look like French: IC ' + plain.ic);
});

test('Vigenère flattens the frequencies: the IC drops towards random', () => {
  const plain = Suite.frequencies(FRENCH);
  const cipher = Suite.frequencies(enc('vigenere', FRENCH, 'SECRET').output);
  assert.ok(cipher.ic < plain.ic - 0.02, `IC ${cipher.ic} should be well below ${plain.ic}`);
  assert.ok(Math.max(...cipher.counts) < Math.max(...plain.counts));
});
