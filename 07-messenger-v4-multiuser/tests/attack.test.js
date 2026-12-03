// Tests of attack.js, the logic of the spy page (hacker_bot.html): node --test tests/attack.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const Attack = require('../attack.js');
const Caesar = require('../caesar.js');
const Suite = require('../suite.js');

// Short chat messages, French and English. The original page (English words only) found 4 of 10.
const MESSAGES = ['rendez-vous demain matin', 'le code est dans le livre', 'attaque a l aube', 'je suis en retard',
  'oui', 'ok merci', 'ok', 'Salut Amine, on se voit demain', 'hello how are you', 'meet me at noon',
  'la reunion est annulee', 'Prends le livre de crypto', 'on mange ensemble ce soir ?', 'tu viens ?', 'HELLO',
  'merci beaucoup', 'a demain', 'bonne nuit', 'RDV 14h salle B12', 'the quick brown fox jumps over the lazy dog'];

test('Caesar brute force: the right key comes first for 20 short messages and 4 keys each', () => {
  for (const m of MESSAGES) {
    for (const key of [1, 3, 13, 25]) {
      const best = Attack.crackCaesar(Caesar.encrypt(m, key))[0];
      assert.deepEqual([best.key, best.text], [key, m], m + ' / key ' + key);
    }
  }
});

test('all 26 keys are tried, each once, best score first', () => {
  const cands = Attack.crackCaesar('KHOOR');
  assert.equal(cands.length, 26);
  assert.deepEqual(cands.map((c) => c.key).sort((a, b) => a - b), [...Array(26).keys()]);
  for (let i = 1; i < cands.length; i++) assert.ok(cands[i - 1].score >= cands[i].score);
  assert.equal(cands[0].text, 'HELLO');
});

test('known words count, one-letter words do not', () => {
  assert.equal(Attack.wordLetters('ok merci'), 7);
  assert.equal(Attack.wordLetters('à demain'), 6);     // accents removed before looking up
  assert.equal(Attack.wordLetters('a y'), 0);
  assert.equal(Attack.wordLetters('xqz wkj'), 0);
});

test('frenchness: common letters score higher than rare ones; no letter = 0', () => {
  assert.ok(Attack.frenchness('ESARIN') > Attack.frenchness('WKYZXJ'));
  assert.equal(Attack.frenchness('123 !'), 0);
});

test('confidence is honest: likely with known words, guess without', () => {
  assert.equal(Attack.confidence('le code est dans le livre').level, 'likely');
  assert.deepEqual(Attack.confidence('Amine Karim'), { known: 0, total: 10, level: 'guess' });
  assert.equal(Attack.confidence('').level, 'guess');
});

test('analyse Caesar: candidates; without letters there is nothing to break', () => {
  const a = Attack.analyse({ cipher: 'caesar', ciphertext: 'KHOOR' });
  assert.equal(a.candidates[0].text, 'HELLO');
  assert.equal(a.letters, 5);
  const none = Attack.analyse({ cipher: 'caesar', ciphertext: '14:30 !' });
  assert.equal(none.candidates, null);
  assert.match(none.note, /No letter/);
});

test('analyse Vigenère: no plaintext, only the length', () => {
  const c = Suite.run('vigenere', "ATTAQUE A L'AUBE", 'CLE', false).output;
  const a = Attack.analyse({ cipher: 'vigenere', ciphertext: c });
  assert.deepEqual([a.candidates, a.anagram, a.topLetters, a.letters], [null, null, null, 13]);
  assert.match(a.note, /Kasiski/);
  assert.ok(!JSON.stringify(a).includes('ATTAQUE'));
});

test('analyse substitution: the most frequent letters (start of a frequency analysis)', () => {
  const c = Suite.run('substitution', 'LE CODE EST DANS LE LIVRE', 'PHQGIUMEAYLNOFDXJKRCVSTZWB', false).output;
  const a = Attack.analyse({ cipher: 'substitution', ciphertext: c });
  assert.deepEqual(a.topLetters[0], ['I', 5]);   // 5 E -> 5 I: the most frequent letter is an encrypted E
  assert.ok(!JSON.stringify(a).includes('LIVRE'));
});

test('analyse transposition: the spy sees which letters the message contains', () => {
  const c = Suite.run('transposition', 'RDV 14h salle B', 'ZEBRAS', false).output;
  const a = Attack.analyse({ cipher: 'transposition', ciphertext: c });
  assert.equal(a.anagram, 'ABDEHLLRSV');
  assert.equal(a.anagram, Array.from('RDVHSALLEB').sort().join(''));
});
