import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import assert from "node:assert/strict";

const root = process.cwd();

// 1. Validate docs/supabase-config.js
new vm.Script(fs.readFileSync(path.join(root, "docs/supabase-config.js"), "utf8"));

// 2. Validate docs/latest-deals.json if present
const dealsPath = path.join(root, "docs/latest-deals.json");
assert.ok(fs.existsSync(dealsPath), "Expected docs/latest-deals.json");
const deals = JSON.parse(fs.readFileSync(dealsPath, "utf8"));
assert.ok(Array.isArray(deals.staples) && deals.staples.length >= 10, "Expected >=10 Toronto staples");

// 3. Validate docs/index.html inline script & basket calculation
const html = fs.readFileSync(path.join(root, "docs/index.html"), "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(scripts.length, 1, "Expected 1 inline <script> in docs/index.html");
const scriptCode = scripts[0][1];
new vm.Script(scriptCode);

const elements = {};
const ctx = vm.createContext({
  window: { localStorage: { getItem: () => "", setItem() {}, removeItem() {} } },
  document: {
    getElementById: (id) => {
      if (!elements[id]) elements[id] = { innerHTML: "", textContent: "", value: "" };
      return elements[id];
    },
  },
  fetch: async () => ({ ok: true, json: async () => deals }),
  Set,
  Array,
  Object,
  Number,
  String,
  Math,
  JSON,
  Date,
  console,
});

vm.runInContext(
  scriptCode + "\n;globalThis._exp = { computeBasketRanking, resolveAreaFromPostal, renderDeals, setDealData(d){ dealData = d; } };",
  ctx
);

const { computeBasketRanking, resolveAreaFromPostal, renderDeals, setDealData } = ctx._exp;
assert.equal(resolveAreaFromPostal("M5V 2T6").id, "downtown");
assert.equal(resolveAreaFromPostal("M2N5S2").id, "north_york");
assert.equal(resolveAreaFromPostal("M1P 4P5").id, "scarborough");
assert.equal(resolveAreaFromPostal("L5B 3C2").id, "mississauga");
assert.equal(resolveAreaFromPostal("L3R 0B8").id, "markham");

const ranking = Array.from(computeBasketRanking(deals.staples, new Set()));
assert.ok(ranking.length > 0, "Expected non-empty GTA store ranking");
setDealData(deals);
renderDeals();
assert.ok(elements.topDealsGrid.innerHTML.includes("deal-highlight"), "Expected rendered top deal cards");
assert.ok(elements.stapleGrid.innerHTML.includes("staple-card"), "Expected rendered staple cards");

console.log("ALL GROCERY SCOUT FRONTEND TESTS PASSED!");
