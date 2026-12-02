// Run with: node --test tests/vigenere.test.js
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const V = require("../vigenere.js");

const CH = path.join(__dirname, "..", "challenges");

test("exemples du sujet", () => {
  assert.strictEqual(V.encrypt("ATTAQUE A L'AUBE", "CLE"), "CEXCBYG L P'CFFG");
  assert.strictEqual(V.encrypt("LA CLE, 14H", "TP"), "EP VAX, 14W");
  assert.strictEqual(V.normalize("Clé à l'école"), "CLE A L'ECOLE");
});

test("challenges", () => {
  assert.strictEqual(V.decrypt("TOZPLBYB", "MVUCFSX"), "HTFNGJBP");
  const t = fs.readFileSync(path.join(CH, "flag_casseur.txt"), "utf8");
  assert.strictEqual(V.breakKey(t, 10), "DYWZZUBEHU");
  const b = fs.readFileSync(path.join(CH, "bonus.txt"), "utf8");
  const best = V.bestLength(b);
  assert.deepStrictEqual([best.L, best.key], [8, "XAUTISRA"]);
});

test("même résultat que Python sur un autre texte", () => {
  const plain = V.decrypt(fs.readFileSync(path.join(CH, "flag_casseur.txt"), "utf8"), "DYWZZUBEHU");
  for (const k of ["CLE", "SECRET", "BIOINFO"]) {
    assert.strictEqual(V.breakKey(V.encrypt(plain, k), k.length), k);
    assert.strictEqual(V.bestLength(V.encrypt(plain, k)).key, k);
  }
});
