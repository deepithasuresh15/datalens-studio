// Lightweight live HTTP API smoke check (no browser needed).
// Run against a v3 server: node tests/ui_contract.cjs http://127.0.0.1:8000
const assert=require("node:assert/strict");
const origin=process.argv[2]||"http://127.0.0.1:8000";
async function post(path,data){const r=await fetch(origin+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});assert.equal(r.status,200);return r.json()}
(async()=>{
 const page=await (await fetch(origin+"/")).text();assert.match(page,/Performance dashboard/);assert.match(page,/Analytics Copilot/);
 const style=await fetch(origin+"/style.css");assert.equal(style.status,200);assert.match(await style.text(),/kpi-grid/);
 const script=await fetch(origin+"/dashboard.js");assert.equal(script.status,200);assert.match(await script.text(),/heatmap/);
 const d=await post("/bi",{});assert.equal(d.cards.length,6);assert.equal(d.matrix.length,16);assert.equal(d.quality.rows,960);
 const q=await post("/bi",{start:"2025-10-01",end:"2025-12-31",region:"Bengaluru"});assert.equal(q.region.length,1);assert.equal(q.monthly.length,3);assert.ok(q.previous_range);
 const rows=await post("/records",{status:"completed",size:15});assert.equal(rows.rows.length,15);assert.ok(rows.rows.every(r=>r.status==="completed"));
 const a=await post("/analyse",{question:"Top 2 regions by revenue in Q4",mode:"offline"});assert.equal(a.rows.length,2);assert.match(a.citation.source,/net-revenue/);
 const reject=await fetch(origin+"/analyse",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:"revenue; DROP TABLE orders"})});assert.equal(reject.status,400);
 console.log("PASS: v3 HTML, CSS, JS, BI API, cross-filter, explorer and safe analytics HTTP contract.");
})().catch(e=>{console.error(e);process.exitCode=1});

