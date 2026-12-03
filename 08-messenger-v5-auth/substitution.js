// TP06 - monoalphabetic substitution. The key is a whole cipher alphabet: A becomes its 1st letter,
// B its 2nd letter, and so on. With the example key PHQGIUMEAYLNOFDXJKRCVSTZWB: A -> P, B -> H, ... so
// HELLO -> EINND. Same text rules as Vigenère (TP02): capitals, accents removed (é -> E), and anything
// that is not a letter (space, digit, punctuation) is copied as it is.
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';
  const inNode = typeof module === 'object' && module.exports;
  const Vigenere = inNode ? require('./vigenere.js') : root.Vigenere; // reuse normalize() and lettersOnly()
  const ALPHABET = Vigenere.ALPHABET;
  const EXAMPLE_KEY = 'PHQGIUMEAYLNOFDXJKRCVSTZWB';

  // Check the key and return the cipher alphabet (26 capitals). Spaces and punctuation in the key are
  // ignored ("PHQGI UMEAY ..." is easier to copy) and so are accents (é = E).
  // The key must use each letter exactly once: otherwise two letters would encrypt to the same one
  // and the receiver could not know which one it was.
  function parseKey(key) {
    const letters = Vigenere.lettersOnly(key);
    if (!letters) {
      throw new Error('Please enter a cipher alphabet: the 26 letters A-Z in a mixed order, for example ' +
                      EXAMPLE_KEY + '.');
    }
    const missing = [...ALPHABET].filter((c) => !letters.includes(c));
    const twice = [...ALPHABET].filter((c) => letters.indexOf(c) !== letters.lastIndexOf(c));
    if (letters.length !== 26 || missing.length) {
      let msg = 'The alphabet must use each letter A-Z exactly once (it has ' + letters.length + ' letters).';
      // A short list helps to fix a typo; for a key far too short, the count is enough.
      if (missing.length) msg += ' Missing: ' + (missing.length <= 6 ? missing.join(', ') : missing.length + ' letters') + '.';
      if (twice.length) msg += ' Used twice: ' + twice.join(', ') + '.';
      throw new Error(msg);
    }
    return letters;
  }

  // Replace each letter found in `from` by the letter at the same place in `to`.
  function substitute(text, from, to) {
    let out = '';
    for (const c of Vigenere.normalize(text)) {
      const i = from.indexOf(c);
      out += i === -1 ? c : to[i];
    }
    return out;
  }

  // Encrypting reads the table from top to bottom, decrypting from bottom to top.
  const encrypt = (text, key) => substitute(text, ALPHABET, parseKey(key));
  const decrypt = (text, key) => substitute(text, parseKey(key), ALPHABET);

  const api = { ALPHABET, EXAMPLE_KEY, parseKey, encrypt, decrypt };
  if (inNode) module.exports = api;
  else root.Substitution = api;
})(this);
