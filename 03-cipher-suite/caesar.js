// Caesar cipher logic for the web page: the twin of caesar.py (same functions, same messages).
// It is a plain script on purpose: <script src="caesar.js"> works when you double-click the HTML file
// (no server, no modules), and Node can require() it for the tests.
// Both versions are tested against tests/vectors.json so they can never disagree.
(function (root) {
  'use strict';

  const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'; // A = 0 ... Z = 25
  const EMPTY_KEY_MSG = 'Please enter a key (a whole number, for example 3).';
  const BAD_KEY_MSG = 'The key must be a whole number, for example 3 or -5 (no decimals, no letters).';

  // JavaScript's % can return a negative number (-3 % 26 === -3); this version never does.
  const mod26 = (n) => ((n % 26) + 26) % 26;

  // The alphabet moved `shift` places to the left: shift 3 -> 'DEFGHIJKLMNOPQRSTUVWXYZABC'.
  function shiftedAlphabet(shift) {
    const s = mod26(shift);
    return ALPHABET.slice(s) + ALPHABET.slice(0, s);
  }

  // Replace every ASCII letter by the one `shift` places later; keep everything else as is.
  // Only /[A-Za-z]/ is matched, so digits, spaces, accents, Arabic and emoji are never touched.
  function shiftText(text, shift) {
    const shifted = shiftedAlphabet(shift);
    return text.replace(/[A-Za-z]/g, (ch) => {
      const letter = shifted[ch.toUpperCase().charCodeAt(0) - 65];
      return ch < 'a' ? letter : letter.toLowerCase(); // 'a' is after 'Z' in ASCII: keep the case
    });
  }

  const encrypt = (text, key) => shiftText(text, key);
  const decrypt = (text, key) => shiftText(text, -key); // going back = shifting by the opposite key

  // Turn what the user typed into a shift between 0 and 25, or throw an Error with a friendly message.
  // Any whole number is valid (-3, 29, a 40-digit number...) because key k and key k + 26 are the same.
  // Anything else ('3.5', '1e1', 'abc') is refused instead of being silently misread by parseInt().
  function parseKey(text) {
    const s = String(text).trim();
    if (!s) throw new Error(EMPTY_KEY_MSG);
    if (!/^[+-]?[0-9]+$/.test(s)) throw new Error(BAD_KEY_MSG);
    // Reduce digit by digit: a huge key never overflows (Number loses precision above 2^53).
    let r = 0;
    for (const digit of s.replace(/^[+-]/, '')) r = (r * 10 + Number(digit)) % 26;
    return s[0] === '-' ? mod26(-r) : r;
  }

  // Hint to show under the key field: { level: 'warn' | 'info', message } or null.
  // `text` is what the user typed, `shift` is parseKey(text).
  function keyNotice(text, shift) {
    if (shift === 0) {
      return { level: 'warn', message: 'Shift 0 leaves the text unchanged, so nothing is hidden. ' +
                                       'Pick a key that is not a multiple of 26.' };
    }
    const typed = text.trim().replace(/^\+/, '');
    const digits = typed.replace(/^-/, '').replace(/^0+/, '');
    if ((typed.startsWith('-') ? '-' : '') + digits !== String(shift)) {
      return { level: 'info', message: `Key ${typed} is the same as shift ${shift}: ` +
                                       'the alphabet has 26 letters, so keys repeat every 26.' };
    }
    return null;
  }

  // Explain why accented / non-Latin letters come out unchanged (null when there are none).
  function keptNote(text) {
    for (const c of text) {
      if (c.charCodeAt(0) > 127 && /\p{L}/u.test(c)) {
        return 'Accented and non-Latin letters (é, ñ, ع...) are not in the 26-letter alphabet, so they stay unchanged.';
      }
    }
    return null;
  }

  // The formula applied to the first letter of the text, e.g. 'H = 7 → (7 + 3) mod 26 = 10 → K'.
  function firstLetterExample(text, shift, decrypting) {
    const m = /[A-Za-z]/.exec(text);
    if (!m) return null;
    const s = mod26(shift);
    const p = m[0].toUpperCase().charCodeAt(0) - 65; // position in the alphabet: A = 0 ... Z = 25
    const c = mod26(decrypting ? p - s : p + s);     // the "mod 26" is what makes Z + 1 wrap around to A
    return `${m[0].toUpperCase()} = ${p} → (${p} ${decrypting ? '-' : '+'} ${s}) mod 26 = ${c} → ${ALPHABET[c]}`;
  }

  const api = { ALPHABET, shiftedAlphabet, shiftText, encrypt, decrypt, parseKey, keyNotice, keptNote, firstLetterExample };
  if (typeof module === 'object' && module.exports) module.exports = api; // Node (tests)
  else root.Caesar = api;                                                  // browser: window.Caesar
})(this);
