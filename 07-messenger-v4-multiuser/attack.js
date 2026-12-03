// TP07 - what a spy connected to the relay can do with what it receives (used by hacker_bot.html).
// It receives exactly what the chat pages receive: sender name, time, cipher name and ciphertext.
//   Caesar        -> only 26 keys: try them all (brute force) and keep the text that looks like a language.
//   the 3 others  -> too many keys to try; the page says what the spy still learns from the ciphertext.
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';
  const inNode = typeof module === 'object' && module.exports;
  const Caesar = inNode ? require('./caesar.js') : root.Caesar;
  const Vigenere = inNode ? require('./vigenere.js') : root.Vigenere; // normalize(), lettersOnly()

  // How often each letter appears in French, in % (E 14.7 %, A 7.6 %, ... W 0.05 %).
  const FRENCH = {
    A: 7.636, B: 0.901, C: 3.260, D: 3.669, E: 14.715, F: 1.066, G: 0.866, H: 0.737, I: 7.529, J: 0.613,
    K: 0.074, L: 5.456, M: 2.968, N: 7.095, O: 5.796, P: 3.021, Q: 1.362, R: 6.693, S: 7.948, T: 7.244,
    U: 6.311, V: 1.838, W: 0.049, X: 0.427, Y: 0.128, Z: 0.326,
  };

  // Very common short words (French and English, accents removed). Letter frequencies alone are not
  // enough for a short chat message: "ok" or "oui" have too few letters to look French.
  // One-letter words are left out ("a", "y"): a wrong key produces them too easily.
  const WORDS = new Set(('le la les de des du un une et est en je tu il elle on nous vous ils au aux ce ca qui ' +
    'que pas pour sur dans avec mais ou oui non ok merci salut bonjour bonsoir demain soir cette mon ma mes ton ' +
    'ta tes son sa ses se ne plus tout tres bien rdv ici va vais suis es sont ai as avons ' +
    'the to of and is are you hello hi hey how me my at in it be we he she they this that for not with yes no ' +
    'thanks see').split(' '));

  // Number of letters of `text` that belong to a known word.
  function wordLetters(text) {
    return Vigenere.normalize(text).split(/[^A-Z]+/)
      .filter((w) => WORDS.has(w.toLowerCase()))
      .reduce((n, w) => n + w.length, 0);
  }

  // How French the letters look: the average of log(frequency) over the letters. Common letters (E, A, S)
  // give a value near -2.5, rare ones (W, K, Y) near -7. Logarithms: one W does not cancel ten E.
  function frenchness(text) {
    const letters = Vigenere.lettersOnly(text);
    if (!letters) return 0;
    let sum = 0;
    for (const c of letters) sum += Math.log(FRENCH[c] / 100);
    return sum / letters.length;
  }

  // Known words matter most (2 points per letter); frenchness decides between texts without known words.
  function score(text) {
    return 2 * wordLetters(text) + frenchness(text);
  }

  // Try the 26 Caesar keys. Returns [{ key, text, score }], best first (key = the shift used to encrypt).
  function crackCaesar(ciphertext) {
    const candidates = [];
    for (let key = 0; key < 26; key++) {
      const text = Caesar.decrypt(ciphertext, key);
      candidates.push({ key: key, text: text, score: score(text) });
    }
    return candidates.sort((a, b) => b.score - a.score || a.key - b.key);
  }

  // Honest confidence: "likely" when known words cover at least half of the letters, else only a "guess"
  // (very short message, names, abbreviations...). The original page always printed "SUCCESS".
  function confidence(text) {
    const total = Vigenere.lettersOnly(text).length;
    const known = wordLetters(text);
    return { known: known, total: total, level: total > 0 && known * 2 >= total ? 'likely' : 'guess' };
  }

  // What the spy can say about one intercepted message.
  // Returns { letters, note, candidates (Caesar only), anagram (transposition), topLetters (substitution) }.
  function analyse(frame) {
    const letters = Vigenere.lettersOnly(frame.ciphertext);
    const n = letters.length;
    const out = { letters: n, note: '', candidates: null, anagram: null, topLetters: null };
    if (frame.cipher === 'caesar') {
      if (!n) {
        out.note = 'No letter in this message: Caesar did not change it, it can be read as it is.';
        return out;
      }
      out.candidates = crackCaesar(frame.ciphertext);
      out.note = 'Caesar has only 26 keys: all of them were tried, the result that looks most like French or English comes first.';
    } else if (frame.cipher === 'vigenere') {
      out.note = `Vigenère: too many keys to try them all. Breaking it needs the length of the key (Kasiski, index of coincidence: TP02) and a long text; this message has ${n} letters. The spy keeps it and waits for more messages with the same key.`;
    } else if (frame.cipher === 'substitution') {
      const counts = {};
      for (const c of letters) counts[c] = (counts[c] || 0) + 1;
      out.topLetters = Object.entries(counts).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, 3);
      out.note = `Substitution: 26! ≈ 4 × 10²⁶ keys, impossible to try them all. Frequency analysis breaks it on a long text (the most frequent letter is probably E), but ${n} letters are too few to be sure.`;
    } else if (frame.cipher === 'transposition') {
      out.anagram = Array.from(letters).sort().join('');
      out.note = 'Transposition changes no letter, it only moves them: the spy knows exactly which letters the message contains. A short message is an easy anagram.';
    }
    return out;
  }

  const api = { FRENCH, WORDS, wordLetters, frenchness, score, crackCaesar, confidence, analyse };
  if (inNode) module.exports = api;
  else root.Attack = api;
})(this);
