// TP06 - columnar transposition: no character is changed, only their ORDER.
// The text is written in rows under the keyword, then the columns are read one after the other, in the
// alphabetical order of the keyword's letters (equal letters: from left to right).
//
//   keyword  Z E B R A S        reading order: A (column 5), B (3), E (2), R (4), S (6), Z (1)
//   text     W E A R E D
//            I S C O V E        WEAREDISCOVEREDFLEEATONCE + ZEBRAS -> EVLNACDTESEAROFODEECWIREE
//            R E D F L E
//            E A T O N C
//            E
//
// Every character moves (spaces, digits, accents and capitals too) and nothing is added or removed, so
// decrypting gives back exactly the text that was typed (the original version lost spaces and "_").
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';
  const inNode = typeof module === 'object' && module.exports;
  const Vigenere = inNode ? require('./vigenere.js') : root.Vigenere; // reuse lettersOnly(): "Zèbras" -> ZEBRAS

  // "ZEBRAS" -> [4, 2, 1, 3, 5, 0]: the column numbers (from 0) in the order they are read.
  function columnOrder(key) {
    const letters = Vigenere.lettersOnly(key);
    if (!letters) throw new Error('The keyword needs at least one letter (A-Z).');
    const columns = Array.from(letters, (c, i) => i);
    // Sort by letter; for the same letter keep the column on the left first.
    return columns.sort((a, b) => letters.charCodeAt(a) - letters.charCodeAt(b) || a - b);
  }

  // Column `col` holds the characters at positions col, col + n, col + 2n, ... of the text.
  // Array.from() splits into real characters, so an emoji (two UTF-16 units) is never cut in half.
  function encrypt(text, key) {
    const order = columnOrder(key);
    const chars = Array.from(text);
    let out = '';
    for (const col of order) {
      for (let i = col; i < chars.length; i += order.length) out += chars[i];
    }
    return out;
  }

  // Same walk as encrypt(), but this time we PUT the next ciphertext character at each position.
  function decrypt(text, key) {
    const order = columnOrder(key);
    const chars = Array.from(text);
    const result = new Array(chars.length);
    let next = 0;
    for (const col of order) {
      for (let i = col; i < chars.length; i += order.length) result[i] = chars[next++];
    }
    return result.join('');
  }

  const api = { columnOrder, encrypt, decrypt };
  if (inNode) module.exports = api;
  else root.Transposition = api;
})(this);
