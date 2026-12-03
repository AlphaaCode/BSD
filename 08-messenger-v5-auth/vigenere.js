/* TP2 - Vigenère (Part A) + breaker (Part B), written by hand, no library.
   Same algorithm as vigenere.py. Loaded by vigenere_web.html and by the Node tests. */
(function (root) {
  const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

  // Uppercase + remove accents: NFD splits "É" into "E" + accent, then we drop the accents.
  function normalize(text) {
    return String(text)
      .replace(/œ/g, "oe").replace(/Œ/g, "OE").replace(/æ/g, "ae").replace(/Æ/g, "AE")
      .normalize("NFD").replace(/[̀-ͯ]/g, "")
      .toUpperCase();
  }

  function keyShifts(key) {
    const shifts = [...normalize(key)].filter(c => ALPHABET.includes(c)).map(c => ALPHABET.indexOf(c));
    if (shifts.length === 0) throw new Error("La clé doit contenir au moins une lettre.");
    return shifts;
  }

  // direction +1 = encrypt, -1 = decrypt. The key index advances ONLY on letters.
  function vigenere(text, key, direction) {
    const shifts = keyShifts(key);
    let k = 0, out = "";
    for (const c of normalize(text)) {
      const p = ALPHABET.indexOf(c);
      if (p === -1) { out += c; continue; }            // space, digit, punctuation: unchanged
      const s = shifts[k % shifts.length];
      out += ALPHABET[(p + direction * s + 26) % 26];
      k++;
    }
    return out;
  }

  const encrypt = (t, k) => vigenere(t, k, +1);
  const decrypt = (t, k) => vigenere(t, k, -1);

  // ---------- Part B ----------
  const lettersOnly = t => [...normalize(t)].filter(c => ALPHABET.includes(c)).join("");

  function columns(text, L) {
    const s = lettersOnly(text), cols = Array.from({ length: L }, () => "");
    for (let i = 0; i < s.length; i++) cols[i % L] += s[i];
    return cols;
  }

  function counts(s) {
    const c = {};
    for (const ch of s) c[ch] = (c[ch] || 0) + 1;
    return c;
  }

  function mostFrequent(s) {
    const c = counts(s);
    let best = "E", n = -1;
    for (const ch of ALPHABET) if ((c[ch] || 0) > n) { best = ch; n = c[ch] || 0; }
    return best;
  }

  // In each column the most frequent letter is an encrypted E: shift = letter - E (mod 26).
  function breakKey(text, L) {
    if (!(L >= 1)) throw new Error("L doit être >= 1");
    return columns(text, L).map(col => {
      const shift = (ALPHABET.indexOf(mostFrequent(col)) - ALPHABET.indexOf("E") + 26) % 26;
      return ALPHABET[shift];
    }).join("");
  }

  function indexOfCoincidence(s) {
    const n = s.length;
    if (n < 2) return 0;
    const c = counts(s);
    let sum = 0;
    for (const ch in c) sum += c[ch] * (c[ch] - 1);
    return sum / (n * (n - 1));
  }

  // Bonus: try L = min..max; French columns have IC ≈ 0.078, random ≈ 0.038.
  function guessLength(text, min = 2, max = 10) {
    const res = [];
    for (let L = min; L <= max; L++) {
      const cols = columns(text, L);
      const ic = cols.reduce((a, c) => a + indexOfCoincidence(c), 0) / L;
      res.push({ L, key: breakKey(text, L), ic });
    }
    return res;
  }

  // The right length = the SMALLEST L whose columns look French. Multiples of the true length
  // also look French, so keep the smallest L whose IC is >= 85 % of the best IC.
  function bestLength(text, min = 2, max = 10) {
    const res = guessLength(text, min, max);
    const top = Math.max(...res.map(r => r.ic));
    return res.find(r => r.ic >= 0.85 * top);
  }

  const api = { ALPHABET, normalize, encrypt, decrypt, lettersOnly, columns, breakKey,
                indexOfCoincidence, guessLength, bestLength };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Vigenere = api;
})(typeof window !== "undefined" ? window : globalThis);
