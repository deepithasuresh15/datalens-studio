/* Private workbook analysis. No external URL calls; raw bytes are POSTed only to the local server. */
let workbook=null, sheetInfo=null, uploadResult=null, uploadSeq=0;
const uploadColors=["#b8d9fa","#77c7d6","#779ed4","#9bafdf","#75a6c5","#bfcee9","#5d8ab8","#94bfde","#7399ae"];
const uploadNumber=v=>v==null?"—":new Intl.NumberFormat("en-IN",{maximumFractionDigits:2}).format(v);
function uploadBusy(b){$("loadWorkbook").disabled=b;$("analyseWorkbook").disabled=b}
function uploadError(e){say("uploadError",String(e.message||e))}
function populateChoice(id,items,defaultLabel){const select=$(id);select.replaceChildren();const empty=el("option","",defaultLabel);empty.value="";select.append(empty);items.forEach(p=>{const op=el("option","",p.name);op.value=String(p.id);select.append(op)})}
function optionId(id){const v=$(id).value;return v===""?null:Number(v)}
function workbookArgs(){return {token:workbook.token,sheet:$("uploadSheet").value}}
function renderSheet(info){
 sheetInfo=info;uploadResult=null;$("uploadResults").hidden=true;
 const q=info.quality;
 say("uploadMeta",info.filename+" · "+info.sheet+" · Header row "+(info.header_row??"none"));
 clear("uploadQuality");[["Rows",q.rows],["Columns",q.columns],["Missing cells",q.missing],["Duplicate rows",q.duplicates],["Formula cells",q.formulas],["Uncached formulas",q.uncached_formulas]].forEach(([name,n])=>{const b=el("div","quality-box");b.append(el("small","",name),el("strong","",nf.format(n)));$("uploadQuality").append(b)});
 const num=info.profiles.filter(p=>p.type==="number"),cat=info.profiles.filter(p=>p.type==="category"),dates=info.profiles.filter(p=>p.type==="date");
 populateChoice("uploadMetric",num,"Auto numeric metric");populateChoice("uploadSubtract",num,"None");populateChoice("uploadGroup",cat,"Auto category");populateChoice("uploadDate",dates,"Auto date");populateChoice("uploadFilterColumn",cat,"No filter");populateChoice("uploadFilterValue",[],"All values");$("uploadStart").value="";$("uploadEnd").value="";
 clear("schemaRows");info.profiles.forEach(p=>{const row=el("tr");[p.name,p.type,p.distinct,p.missing,p.invalid].forEach(v=>row.append(el("td","",v)));$("schemaRows").append(row)});
 clear("uploadPreviewHead");const tr=el("tr");tr.append(el("th","","Row #"));info.headers.forEach(h=>tr.append(el("th","",h)));$("uploadPreviewHead").append(tr);
 clear("uploadPreviewRows");info.preview.forEach(r=>{const tr=el("tr");tr.append(el("td","",r.row));r.values.forEach(v=>tr.append(el("td","",v??"—")));$("uploadPreviewRows").append(tr)})
}
async function readWorksheet(){
 if(!workbook)return;
 const seq=++uploadSeq;uploadBusy(true);say("uploadError","");
 try{const d=await api("/upload/inspect",workbookArgs());if(seq!==uploadSeq)return;renderSheet(d);$("uploadDetails").hidden=false;say("uploadStatus","Workbook loaded in local memory. Choose a purpose, columns and chart preferences.")}
 catch(e){if(seq===uploadSeq)uploadError(e)}finally{if(seq===uploadSeq)uploadBusy(false)}
}
$("loadWorkbook").onclick=async()=>{
 const file=$("workbookFile").files[0];if(!file){say("uploadError","Select an Excel .xlsx or CSV file.");return}
 if(file.size>8*1024*1024){say("uploadError","File exceeds the local 8 MB limit.");return}
 uploadBusy(true);say("uploadError","");say("uploadStatus","Reading workbook in local memory…");
 try{const response=await fetch("/upload",{method:"POST",headers:{"Content-Type":"application/octet-stream","X-Filename":encodeURIComponent(file.name)},body:file});const d=await response.json();if(!response.ok)throw Error(d.error);if(workbook)await api("/upload/clear",{token:workbook.token}).catch(()=>{});workbook=d;const sheets=$("uploadSheet");sheets.replaceChildren();d.sheets.forEach(s=>{const option=el("option","",s.name+" · "+s.rows+" rows × "+s.columns+" cols");option.value=s.name;sheets.append(option)});await readWorksheet()}catch(e){uploadError(e);say("uploadStatus","File could not be read. Try a smaller supported workbook.")}finally{uploadBusy(false)}
};
$("uploadSheet").onchange=readWorksheet;
$("uploadFilterColumn").onchange=()=>{const select=$("uploadFilterValue"),vals=sheetInfo?.category_values?.[$("uploadFilterColumn").value]||[];select.replaceChildren();const empty=el("option","","All values");empty.value="";select.append(empty);vals.forEach(v=>{const opt=el("option","",v);opt.value=v;select.append(opt)})};

api("/capabilities").then(c=>{$("uploadUseAI").disabled=!c.llm_configured;say("uploadAIStatus",c.llm_configured?"Configured model available for optional schema-only planning. Leave unchecked to keep all information local.":"No configured model. Offline analysis is ready.")}).catch(()=>{});

$("clearWorkbook").onclick=async()=>{if(workbook)await api("/upload/clear",{token:workbook.token}).catch(()=>{});workbook=null;sheetInfo=null;uploadResult=null;uploadSeq++;$("uploadDetails").hidden=true;$("uploadResults").hidden=true;$("uploadUseAI").checked=false;$("workbookFile").value="";say("uploadError","");say("uploadStatus","Workbook cleared from local memory.")};
document.querySelectorAll(".upload-chart").forEach(c=>c.onchange=()=>{const chips=[...document.querySelectorAll(".upload-chart")];if(c.value==="auto"&&c.checked)chips.filter(x=>x!==c).forEach(x=>x.checked=false);else if(c.checked)chips.find(x=>x.value==="auto").checked=false});
function uploadPanel(title,sub){const card=el("article","panel span-6"),head=el("div","panel-head"),group=el("div");group.append(el("p","panel-kicker","CUSTOM CHART"),el("h3","",title),el("p","subtext",sub));head.append(group);card.append(head);$("uploadCharts").append(card);return card}
function customBars(target,rows,unit){const max=Math.max(1,...rows.map(x=>Math.abs(x.value??0)));for(const r of rows){const row=el("div","upload-bar-row");const label=el("span","",r.label);label.title=r.label;row.append(label,rankBar(r.value||0,max,r.value<0?"#f5a6a9":uploadColors[0]),el("b","",uploadNumber(r.value)));target.append(row)}if(!rows.length)target.append(el("p","muted","No eligible values."));if(rows.some(r=>r.value<0))target.append(el("p","chart-note","Pastel red values are negative; bars show absolute magnitude. "+unit))}
function customDonut(target,rows){
 const total=rows.reduce((sum,x)=>sum+x.value,0),len=2*Math.PI*72;const wrap=el("div","donut-wrap"),svg=svgEl("svg",{viewBox:"0 0 180 180",role:"img","aria-label":"Uploaded workbook donut"});svg.append(svgEl("circle",{cx:90,cy:90,r:72,stroke:"#26384c","stroke-width":23,fill:"none"}));const legend=el("div","donut-legend");let off=0;
 rows.forEach((r,i)=>{const share=total?r.value/total:0,color=uploadColors[i%uploadColors.length];if(share>0){let arc=svgEl("circle",{cx:90,cy:90,r:72,fill:"none",stroke:color,"stroke-width":23,transform:"rotate(-90 90 90)","stroke-dasharray":Math.max(0,share*len-1.5)+" "+len,"stroke-dashoffset":-off});arc.append(svgEl("title",{},r.label+": "+uploadNumber(r.value)));svg.append(arc)}off+=share*len;const row=el("div","legend-row"),sw=el("span","swatch");sw.style.setProperty("--c",color);row.append(sw,el("span","",r.label),el("strong","",(share*100).toFixed(1)+"%"));legend.append(row)});
 const center=el("div","donut-center",compact(total));center.append(el("small","","TOTAL"));wrap.append(svg,center);target.append(wrap,legend)
}
function customLine(target,rows){
 const wrap=el("div","chart-body"),svg=svgEl("svg",{viewBox:"0 0 640 240",role:"img","aria-label":"Uploaded data monthly trend"}),L=70,R=620,T=16,B=195;
 const low=Math.min(0,...rows.map(r=>r.value)),high=Math.max(1,...rows.map(r=>r.value));const x=i=>L+(R-L)*i/Math.max(1,rows.length-1),y=v=>B-(v-low)/(high-low)*(B-T);
 for(let i=0;i<5;i++){const val=low+i*(high-low)/4;svg.append(svgEl("line",{x1:L,x2:R,y1:y(val),y2:y(val),stroke:"#2b4055","stroke-dasharray":"4 4"}),svgEl("text",{x:L-8,y:y(val)+4,"text-anchor":"end"},compact(val)))}
 svg.append(svgEl("polyline",{points:rows.map((r,i)=>x(i)+","+y(r.value)).join(" "),stroke:uploadColors[0],fill:"none","stroke-width":3,"stroke-linejoin":"round"}));
 rows.forEach((r,i)=>{const c=svgEl("circle",{cx:x(i),cy:y(r.value),r:3.5,fill:uploadColors[0],stroke:"#111925"});c.append(svgEl("title",{},r.label+": "+uploadNumber(r.value)));svg.append(c);if(rows.length<=8||i%Math.ceil(rows.length/7)===0||i===rows.length-1)svg.append(svgEl("text",{x:x(i),y:218,"text-anchor":"middle"},r.label))});wrap.append(svg);target.append(wrap)
}
function renderAnalysis(a){
 uploadResult=a;$("uploadResults").hidden=false;say("uploadTitle",a.metric_name+" analytics");say("uploadSource",a.source+" · "+a.aggregation+" · "+a.planner+" · "+(a.purpose||"General overview"));
 const advice="Recommended charts: "+a.recommendations.join(", ")+". "+(a.unavailable.length?"Not applicable to selected data: "+a.unavailable.join(", ")+". ":"")+"Group chart shows up to 12 groups; donut includes all groups using Other.";
 say("uploadRecommendation",advice);clear("customKpis");clear("uploadCharts");clear("uploadInsights");
 if(a.charts.includes("kpi"))a.kpis.forEach((k,i)=>{const card=el("article","kpi");card.style.setProperty("--tone",uploadColors[i%uploadColors.length]);card.append(el("div","kpi-label",k.label),el("strong","kpi-value",uploadNumber(k.value)),el("span","kpi-change","Uploaded worksheet"));$("customKpis").append(card)});
 if(a.charts.includes("bar"))customBars(uploadPanel("Ranked category comparison",a.aggregation+" by grouped values · top 12"),a.grouped,a.metric_name);
 if(a.charts.includes("donut"))customDonut(uploadPanel("Contribution by group","Share of "+a.metric_name+" · nonnegative data only"),a.donut);
 if(a.charts.includes("line"))customLine(uploadPanel("Time trend",a.aggregation+" by observed year-month"),a.trend);
 if(a.charts.includes("histogram"))customBars(uploadPanel("Distribution of values","Eight numeric intervals · counts"),a.histogram,"Frequency");
 a.insights.forEach(i=>{const c=el("article","insight-card");c.append(el("h3","",i.title),el("p","",i.text),el("small","",i.source));$("uploadInsights").append(c)});say("uploadCaveat",a.caveats)
}
$("analyseWorkbook").onclick=async()=>{if(!workbook)return;const seq=++uploadSeq;uploadBusy(true);say("uploadError","");try{
 const selectedCharts=[...document.querySelectorAll(".upload-chart:checked")].map(c=>c.value);
 const a=await api("/upload/analyse",{...workbookArgs(),purpose:$("uploadPurpose").value,metric:optionId("uploadMetric"),subtract:optionId("uploadSubtract"),group:optionId("uploadGroup"),date:optionId("uploadDate"),aggregation:$("uploadAggregation").value,charts:selectedCharts,filter_column:optionId("uploadFilterColumn"),filter_value:$("uploadFilterValue").value,start_date:$("uploadStart").value,end_date:$("uploadEnd").value,use_ai:$("uploadUseAI").checked,consent_schema:$("uploadUseAI").checked});
 if(seq===uploadSeq){renderAnalysis(a);$("uploadUseAI").checked=false;say("uploadStatus","Custom dashboard generated. Planner: "+a.planner+". Numeric results were calculated locally.")}
 }catch(e){if(seq===uploadSeq)uploadError(e)}finally{if(seq===uploadSeq){$("uploadUseAI").checked=false;uploadBusy(false)}}};
$("exportUpload").onclick=()=>{if(!uploadResult)return;const a=uploadResult,rows=[["Source",a.source,"",a.purpose],...a.kpis.map(x=>["KPI",x.label,x.value,a.metric_name]),...a.grouped.map(x=>["Group",x.label,x.value,a.aggregation]),...a.trend.map(x=>["Trend",x.label,x.value,a.aggregation]),...a.histogram.map(x=>["Distribution",x.label,x.value,"Frequency"]),...a.insights.map(x=>["Insight",x.title,x.text,x.source])];
 // Prefix potential spreadsheet formulas in uploaded strings; numbers remain numeric.
 const safe=v=>typeof v==="string"&&/^[=+@-]/.test(v)?"'"+v:v;
 csv("datalens-workbook-analysis.csv",rows.map(row=>row.map(safe)),["Section","Label","Value","Evidence"])};
