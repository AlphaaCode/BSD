// TP03 glue between the page and the two ciphers. It holds NO cipher code of its own:
//   caesar.js   = exact copy of TP01 (only A-Z/a-z are shifted, case kept, any whole-number key)
//   vigenere.js = exact copy of TP02 (text uppercased, accents removed, key advances only on letters)
// so each cipher behaves here exactly as in its own TP. This file only picks the cipher, turns bad keys
// into friendly English messages and measures letter frequencies (the point of comparing the two).
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';
  const inNode = typeof module === 'object' && module.exports;
  const Caesar = inNode ? require('./caesar.js') : root.Caesar;
  const Vigenere = inNode ? require('./vigenere.js') : root.Vigenere;

  const NO_KEYWORD_MSG = 'Please enter a keyword with at least one letter, for example CLE.';
  const KEYWORD_NO_LETTER_MSG = 'The keyword needs at least one letter (A-Z). Digits, spaces and symbols are ignored.';

  // Vigenère key -> the letters really used ("clé 2!" -> "CLE"), with the same rules as vigenere.js.
  function keywordLetters(key) {
    return Vigenere.lettersOnly(key);
  }

  // One call for the page: returns { output, keyError, keyNotes, textNotes }.
  //   keyError  : message to show under the key when it cannot be used (output is then '')
  //   keyNotes / textNotes : lists of [level, message] explaining what the cipher did
  function run(cipher, text, key, decrypting) {
    const res = { output: '', keyError: null, keyNotes: [], textNotes: [] };

    if (cipher === 'caesar') {
      const kept = Caesar.keptNote(text);
      if (kept) res.textNotes.push(['info', kept]);
      let shift;
      try {
        shift = Caesar.parseKey(key);
      } catch (err) {
        res.keyError = err.message; // TP01 messages are already in English
        return res;
      }
      const n = Caesar.keyNotice(key, shift);
      if (n) res.keyNotes.push([n.level, n.message]);
      res.output = decrypting ? Caesar.decrypt(text, shift) : Caesar.encrypt(text, shift);
      return res;
    }

    if (cipher === 'vigenere') {
      if (Vigenere.normalize(text) !== text) {
        res.textNotes.push(['info', 'Vigenère (TP02 rules): the text is put in capitals and accents are removed ' +
          '(é → E) so that every letter is encrypted; digits, spaces and punctuation are copied as they are.']);
      }
      if (!key.trim()) { res.keyError = NO_KEYWORD_MSG; return res; }
      const letters = keywordLetters(key);
      if (!letters) { res.keyError = KEYWORD_NO_LETTER_MSG; return res; }
      // Show the key as the shifts it stands for (A = 0 ... Z = 25): this IS the Vigenère key.
      const shifts = Array.from(letters, (c) => Vigenere.ALPHABET.indexOf(c)).join(', ');
      res.keyNotes.push(['info', `Key used: ${letters} = shifts ${shifts}, repeated over the letters of the text.`]);
      if (letters.length === 1) {
        res.keyNotes.push(['warn', 'A one-letter keyword is just a Caesar cipher (a single shift for the whole text).']);
      }
      res.output = decrypting ? Vigenere.decrypt(text, key) : Vigenere.encrypt(text, key);
      return res;
    }

    throw new Error('Unknown cipher: ' + cipher);
  }

  // Letter counts A..Z of a text (case and accents ignored) and its index of coincidence (IC):
  // the probability that two letters picked at random are the same. French ≈ 0.078, random ≈ 0.038.
  // Caesar only renames the letters: the bars move but keep their shape, and the IC does not change.
  // Vigenère mixes several shifts: the bars flatten and the IC drops towards 0.038.
  function frequencies(text) {
    const letters = Vigenere.lettersOnly(text);
    const counts = new Array(26).fill(0);
    for (const c of letters) counts[Vigenere.ALPHABET.indexOf(c)]++;
    return { counts, total: letters.length, ic: Vigenere.indexOfCoincidence(letters) };
  }

  const api = { run, frequencies, keywordLetters, NO_KEYWORD_MSG, KEYWORD_NO_LETTER_MSG };
  if (inNode) module.exports = api;
  else root.Suite = api;
})(this);
