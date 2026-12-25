// Real Chromium integration test; launches a temporary isolated profile and local test server.
// No account, existing browser profile, credentials, or remote services are involved.
const {spawn}=require("node:child_process"),fs=require("node:fs"),os=require("node:os"),path=require("node:path"),assert=require("node:assert/strict");
const root=path.resolve(__dirname,".."),PORT=18082,origin="http://127.0.0.1:"+PORT;
const profile=fs.mkdtempSync(path.join(os.tmpdir(),"datalens-chrome-test-"));
let server,browser,ws,cdpId=0;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,name,clock=15000){const end=Date.now()+clock;while(Date.now()<end){try{const v=await fn();if(v)return v}catch{}await sleep(150)}throw Error("Timed out: "+name)}
function send(method,params={}){return new Promise((resolve,reject)=>{const id=++cdpId;const timer=setTimeout(()=>reject(Error(method+" timed out")),12000);const listener=ev=>{const msg=JSON.parse(String(ev.data));if(msg.id!==id)return;clearTimeout(timer);ws.removeEventListener("message",listener);msg.error?reject(Error(JSON.stringify(msg.error))):resolve(msg.result)};ws.addEventListener("message",listener);ws.send(JSON.stringify({id,method,params}))})}
async function evalJs(expression){const r=await send("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
async function run(){
 const pre=await fetch(origin+"/health",{signal:AbortSignal.timeout(750)}).catch(()=>null);if(pre)throw Error("Test port already occupied; no existing server will be stopped.");
 server=spawn("python",["-u","app.py"],{cwd:root,env:{...process.env,PORT:String(PORT)},windowsHide:true,stdio:"ignore"});
 await until(async()=>{const r=await fetch(origin+"/health",{signal:AbortSignal.timeout(1000)});return (await r.json()).version==="4.0"},"test server");
 const chrome=[process.env.ProgramFiles&&path.join(process.env.ProgramFiles,"Google","Chrome","Application","chrome.exe"),process.env["ProgramFiles(x86)"]&&path.join(process.env["ProgramFiles(x86)"],"Google","Chrome","Application","chrome.exe"),process.env.LOCALAPPDATA&&path.join(process.env.LOCALAPPDATA,"Google","Chrome","Application","chrome.exe")].find(p=>p&&fs.existsSync(p));if(!chrome)throw Error("Chrome not installed");
 browser=spawn(chrome,["--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check","--remote-debugging-port=0","--remote-debugging-address=127.0.0.1","--window-size=1440,1000","--user-data-dir="+profile,origin],{windowsHide:true,stdio:"ignore"});
 const port=await until(()=>{const p=path.join(profile,"DevToolsActivePort");return fs.existsSync(p)?fs.readFileSync(p,"utf8").split(/\r?\n/)[0]:null},"Chrome debug port",30000);
 const target=await until(async()=>{const tabs=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();return tabs.find(t=>t.type==="page"&&t.url.startsWith(origin))},"DataLens tab");
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener("open",resolve,{once:true});ws.addEventListener("error",reject,{once:true})});
 await send("Page.enable");await send("Runtime.enable");
 await until(()=>evalJs("document.querySelectorAll('#kpis .kpi').length===6 && document.querySelectorAll('#records tr').length===15"),"initial dashboard");
 assert.equal(await evalJs("document.querySelectorAll('#regionChart button').length"),4);
 assert.equal(await evalJs("document.querySelectorAll('#categoryLegend button').length"),4);
 assert.equal(await evalJs("document.querySelectorAll('#heatmap button').length"),16);
 assert.equal(await evalJs("document.querySelectorAll('#trendChart svg polyline').length"),2);
 assert.equal(await evalJs("document.querySelector('#dasherror').textContent"),"");
 assert.equal(await evalJs("getComputedStyle(document.body).backgroundColor"),"rgb(9, 13, 20)");
 assert.equal(await evalJs("getComputedStyle(document.querySelector('.panel')).backgroundColor"),"rgb(17, 25, 37)");
 assert.equal(await evalJs("getComputedStyle(document.querySelector('input[type=date]')).backgroundColor"),"rgb(11, 19, 30)");
 const first=await evalJs("document.querySelector('[data-metric=revenue] .kpi-value').textContent");
 const screen=await send("Page.captureScreenshot",{format:"png",captureBeyondViewport:true,fromSurface:true});
 fs.writeFileSync(path.join(root,"dashboard-preview.png"),Buffer.from(screen.data,"base64"));
 await evalJs("document.querySelector('[data-period=q4]').click()");
 await until(()=>evalJs("document.querySelector('#scopeTag').textContent.includes('2025-10-01')"),"Q4 update");
 assert.notEqual(await evalJs("document.querySelector('[data-metric=revenue] .kpi-value').textContent"),first);
 assert.match(await evalJs("document.querySelector('#comparison').textContent"),/2025-07-01/);
 await evalJs("document.querySelector('#categoryLegend button').click()");
 await until(()=>evalJs("document.querySelectorAll('#heatmap button').length===4"),"category crossfilter");
 await evalJs("document.querySelector('#resetFilters').click()");
 await until(()=>evalJs("document.querySelectorAll('#heatmap button').length===16"),"reset filters");
 await evalJs("document.querySelector('#q').value='Top 2 regions by revenue in Q4';document.querySelector('#run').click()");
 await until(()=>evalJs("!document.querySelector('#result').hidden&&document.querySelectorAll('#rows tr').length===2"),"copilot result");
 assert.match(await evalJs("document.querySelector('#sql').textContent"),/SELECT/);
 assert.match(await evalJs("document.querySelector('#citation').textContent"),/net revenue/i);
 await evalJs("document.querySelector('#q').value='revenue; DROP TABLE orders';document.querySelector('#run').click()");
 await until(()=>evalJs("document.querySelector('#error').textContent.includes('read-only')"),"safe rejection");
 // Exercise the actual browser file picker with the synthetic multi-sheet XLSX fixture.
 await send("DOM.enable");const doc=await send("DOM.getDocument"),input=await send("DOM.querySelector",{nodeId:doc.root.nodeId,selector:"#workbookFile"});
 await send("DOM.setFileInputFiles",{nodeId:input.nodeId,files:[path.join(root,"tests","fixtures","sample-workbook.xlsx")]});
 await evalJs("document.querySelector('#loadWorkbook').click()");
 await until(()=>evalJs("!document.querySelector('#uploadDetails').hidden && document.querySelectorAll('#schemaRows tr').length===5"),"load real XLSX");
 assert.equal(await evalJs("document.querySelectorAll('#uploadSheet option').length"),2);
 await evalJs("document.querySelector('#uploadPurpose').value='Analyse profit and losses by region and date';document.querySelector('#analyseWorkbook').click()");
 await until(()=>evalJs("!document.querySelector('#uploadResults').hidden && document.querySelector('#uploadTitle').textContent==='Profit analytics'"),"loss analytics");
 assert.match(await evalJs("document.querySelector('#uploadInsights').textContent"),/Negative-value observations/);
 assert.match(await evalJs("document.querySelector('#uploadInsights').textContent"),/-950/);
 assert.equal(await evalJs("document.querySelectorAll('#customKpis .kpi').length"),6);
 assert.ok(await evalJs("document.querySelectorAll('#uploadCharts .panel').length>=3"));
 const clip=await evalJs("(()=>{const r=document.querySelector('#upload').getBoundingClientRect();return {x:r.x+window.scrollX,y:r.y+window.scrollY,width:r.width,height:r.height,scale:1}})()");
 const custom=await send("Page.captureScreenshot",{format:"png",captureBeyondViewport:true,clip,fromSurface:true});fs.writeFileSync(path.join(root,"upload-preview.png"),Buffer.from(custom.data,"base64"));
 await evalJs("document.querySelector('#uploadFilterColumn').value='1';document.querySelector('#uploadFilterColumn').dispatchEvent(new Event('change'));document.querySelector('#uploadFilterValue').value='Bengaluru';document.querySelector('#uploadStart').value='2025-02-01';document.querySelector('#analyseWorkbook').click()");
 await until(()=>evalJs("document.querySelector('#uploadSource').textContent.includes('Bengaluru')"),"uploaded category/date filters");
 assert.equal(await evalJs("document.querySelector('#customKpis .kpi-value').textContent"),"2");
 await evalJs("document.querySelector('#uploadSheet').value='Inventory';document.querySelector('#uploadSheet').dispatchEvent(new Event('change'))");
 await until(()=>evalJs("document.querySelectorAll('#schemaRows tr').length===3"),"switch worksheet");
 await evalJs("document.querySelector('#uploadPurpose').value='stock';document.querySelector('#analyseWorkbook').click()");
 await until(()=>evalJs("document.querySelector('#uploadTitle').textContent==='Stock analytics' && !document.querySelector('#uploadResults').hidden"),"inventory file analysis");
 assert.match(await evalJs("document.querySelector('#uploadInsights').textContent"),/44/);
 await evalJs("document.querySelector('#clearWorkbook').click()");
 await until(()=>evalJs("document.querySelector('#uploadDetails').hidden"),"clear workbook");
 // Real mobile rendering: responsive layout must not widen the page.
 await send("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await until(()=>evalJs("window.innerWidth===390"),"mobile viewport");
 const mobileOverflow=await evalJs("document.documentElement.scrollWidth");
 assert.ok(mobileOverflow<=392,"Mobile viewport has horizontal overflow: "+mobileOverflow);
 await evalJs("document.querySelector('#q').value='';document.querySelector('#error').textContent='';window.scrollTo(0,0)");
 const phone=await send("Page.captureScreenshot",{format:"png",captureBeyondViewport:true,fromSurface:true});
 fs.writeFileSync(path.join(root,"mobile-preview.png"),Buffer.from(phone.data,"base64"));
 console.log("PASS: real isolated Chrome; charcoal desktop/mobile rendering, dashboard, filters, evidence copilot, XLSX upload, worksheet switch, dynamic loss/inventory charts, and clearing.");
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{if(ws)ws.close();if(browser)browser.kill();if(server)server.kill();console.log("Test profile retained in OS temp; no user browser profile touched.")});
