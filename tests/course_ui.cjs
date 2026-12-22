// Запуск из корня проекта через node tests/course_ui.cjs
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const code = fs.readFileSync("web/app.js","utf8");
const html = fs.readFileSync("web/index.html","utf8");
const nodes = {};
const pending = [];
const context = {
  $: k => nodes[k] ||= {replaceChildren(){}, append(){}},
  el: () => ({}), adRow: x => x, PAGE:20, offset:0, total:0,
  URLSearchParams, FormData: class { *[Symbol.iterator](){} },
  showError: err => {if(err) throw err;},
  api: () => new Promise((resolve,reject) => pending.push({resolve,reject}))
};
vm.runInNewContext(code.slice(code.indexOf("let searchRequest"),code.indexOf("async function openCard")),context);
(async () => {
  const first = context.search(), last = context.search();
  pending[1].resolve({total:4,items:[1,2,3,4]});
  await last;
  pending[0].resolve({total:38,items:[1]});
  await first;
  assert.equal(context.total,4);
  const old = context.search(), newer = context.search();
  pending[3].resolve({total:0,items:[]});
  await newer;
  pending[2].reject(new Error("старый запрос"));
  await old;
  assert.equal(context.total,0);
  assert.match(html,/id="clearFilters"/);
  assert.match(code,/замечено менее 72 ч назад/);
  console.log("UI: OK. Two response-order scenarios and two static checks.");
})().catch(err=>{console.error(err);process.exitCode=1;});
