// Glue between the pages and the four ciphers (started in TP03, extended in TP06). It holds NO cipher code:
//   caesar.js        = exact copy of TP01 (only A-Z/a-z are shifted, case kept, any whole-number key)
//   vigenere.js      = exact copy of TP02 (text uppercased, accents removed, key advances only on letters)
//   substitution.js  = TP06, a 26-letter cipher alphabet (same text rules as Vigenère)
//   transposition.js = TP06, columnar transposition (characters keep their value, only their order changes)
// This file only picks the cipher, turns bad keys into friendly English messages and explains the key.
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';
  const inNode = typeof module === 'object' && module.exports;
  const Caesar = inNode ? require('./caesar.js') : root.Caesar;
  const Vigenere = inNode ? require('./vigenere.js') : root.Vigenere;
  const Substitution = inNode ? require('./substitution.js') : root.Substitution;
  const Transposition = inNode ? require('./transposition.js') : root.Transposition;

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

    if (cipher === 'substitution') {
      if (Vigenere.normalize(text) !== text) {
        res.textNotes.push(['info', 'Substitution (same rules as Vigenère): the text is put in capitals and accents ' +
          'are removed (é → E); digits, spaces and punctuation are copied as they are.']);
      }
      let alphabet;
      try {
        alphabet = Substitution.parseKey(key);
      } catch (err) {
        res.keyError = err.message;
        return res;
      }
      if (alphabet === Vigenere.ALPHABET) {
        res.keyNotes.push(['warn', 'This alphabet is A-Z in order: every letter stays itself, nothing is encrypted.']);
      } else {
        const pairs = [0, 1, 2].map((i) => Vigenere.ALPHABET[i] + ' → ' + alphabet[i]).join(', ');
        res.keyNotes.push(['info', `Key used: ${pairs}, ... each letter always becomes the same other letter.`]);
      }
      res.output = decrypting ? Substitution.decrypt(text, key) : Substitution.encrypt(text, key);
      return res;
    }

    if (cipher === 'transposition') {
      if (!key.trim()) { res.keyError = NO_KEYWORD_MSG; return res; }
      const letters = keywordLetters(key);
      if (!letters) { res.keyError = KEYWORD_NO_LETTER_MSG; return res; }
      // Show the reading order with columns numbered from 1, as on paper.
      const order = Transposition.columnOrder(key).map((col) => col + 1).join(', ');
      res.keyNotes.push(['info', `Key used: ${letters} = ${letters.length} column${letters.length > 1 ? 's' : ''}, read in the order ${order}.`]);
      if (letters.length === 1) {
        res.keyNotes.push(['warn', 'A one-letter keyword makes a single column: the text is not changed at all.']);
      }
      res.output = decrypting ? Transposition.decrypt(text, key) : Transposition.encrypt(text, key);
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
