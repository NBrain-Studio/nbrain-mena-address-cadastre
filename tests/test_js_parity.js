const assert = require("assert");
const fs = require("fs");
const path = require("path");
const sdk = require("../js/nbrain-address-cadastre.js");
const v = JSON.parse(fs.readFileSync(path.join(__dirname, "golden_vectors.json"), "utf8"));
let n = 0;
for (const s of v.short_addr) {
  const r = sdk.parseSaudiShortAddress(s.in);
  assert.strictEqual(r.valid, s.out.valid);
  if (r.valid) assert.strictEqual(r.region_iso, s.out.region_iso);
  n++;
}
for (const c of v.fqs) {
  const m = sdk.fqsToM2(c.f, c.q, c.s);
  assert.strictEqual(m.m2, c.m2);
  const back = sdk.m2ToFqs(c.m2);
  assert.strictEqual(back.feddan, c.f);
  assert.strictEqual(back.qirat, c.q);
  n += 2;
}
console.log("JS_CADASTRE_PARITY_OK", n);
