const assert = require("node:assert/strict");
const fs = require("node:fs");
const h = fs.readFileSync("web/index.html", "utf8");
const js = fs.readFileSync("web/app.js", "utf8");
for (const name of ["country","niche","sort","q"]) {
  const match = h.match(new RegExp('<[^>]*name="' + name + '"[^>]*>'));
  assert.ok(match && match[0].includes("aria-label="), name);
}
assert.match(js, /clearFilters[\s\S]*?reset\(\);\s*offset = 0;\s*search\(\);/);
assert.match(h, /role="alert"/);
assert.match(h, /<dialog [^>]*aria-label=/);
console.log("Markup: OK");
