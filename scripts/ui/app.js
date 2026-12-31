"use strict";
const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
history.replaceState(null, "", "/");
const roles = {grossWizard:["orders","remittances"], invoice:["pdf"], readiness:["source"], wizard:["orders","lines","payouts"], import:["orders","lines","payouts","config"], gross:["orders","remittances"], mapped:["orders","remittances","config"],
               net:["orders","lines","payouts"]};
const labels = {pdf:"Text PDF · up to 2 MiB", source:"One CSV or TSV file", orders:"Orders", remittances:"Gross remittances", config:"Mapping JSON",
                lines:"Collections and deductions", payouts:"Reported payouts"};
const urls = [];
let revision = 0;
let demoActive = false;
function add(parent, tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = ["td","pre","option"].includes(tag) ? text : tr(text);
  if (cls) el.className = cls;
  parent.append(el);
  return el;
}
function clearResult() {
  revision++;
  urls.splice(0).forEach(url => URL.revokeObjectURL(url));
  $("result").replaceChildren();
}
function message(title, text, warn=false) {
  clearResult();
  add($("result"),"span",title,"badge"+(warn?" warn":""));
  if (warn && language!=="en") add($("result"),"p",guidance(text));
  add($("result"),"p",text);
  if (warn && (innerWidth <= 850 || $("mode").value==="wizard")) $("result").scrollIntoView();
}
function reset() {
  message("Ready for files","Your balances, exceptions and downloads will appear here. Try the example to see a synthetic settlement.");
}
async function post(path, data) {
  const response = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json",
    "X-Session":token}, body:JSON.stringify(data)});
  if (response.status === 403) throw Error("Reopen the full address printed in the terminal.");
  if (response.status === 413) throw Error("Request exceeds the local size limit.");
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  return result;
}
async function attachment(file) {
  if (!file || file.size > 2097152) throw Error("Select files up to 2 MiB each.");
  let type = file.name.split(".").pop().toLowerCase();
  if (type === "tsv" || type === "txt") type = "csv";
  const bytes = new Uint8Array(await file.arrayBuffer());
  let str = "";
  for (let i=0; i<bytes.length; i+=8192) str += String.fromCharCode(...bytes.subarray(i,i+8192));
  return {type, data:btoa(str)};
}
function resetDeclarations() {
  $("confirmed").checked=$("deductions").checked=false;
  $("coverage").value="";
  reset();
}
function configure() {
  demoActive=false;
  $("currency").value="";
  $("period").value="";
  const mode = $("mode").value, visual=mode==="wizard", net = visual || mode === "net" || mode === "import";
  const grossEditor=mode==="grossWizard";
  wizard.init(visual||grossEditor,grossEditor);
  $("confirmed").parentElement.hidden=grossEditor;
  $("confirmed").required=!grossEditor;
  const check=mode==="readiness", pdf=mode==="invoice";
  $("paper").disabled=$("paper").hidden=!pdf;
  $("layout").value=$("mark").value=$("footerHint").textContent="";
  $("declarations").disabled=$("declarations").hidden=check;
  $("format").disabled=$("format").hidden=!check;
  $("encoding").value=$("delimiter").value="";
  $("run").textContent=pdf?"Check arithmetic →":check?"Check evidence →":(visual||grossEditor||mode==="import")?"Preview import →":"Run review →";
  $("files").replaceChildren();
  document.querySelectorAll(".net").forEach(el => {
    el.hidden = !net;
    el.querySelector("input,select").required = net;
  });
  if (pdf) {
    $("period").parentElement.hidden=false;
    $("period").required=true;
  }
  $("confirmed").checked = $("deductions").checked = false;
  $("coverage").value = "";
  $("basis").textContent = pdf ? "I checked the layout, full delivered COD and delivery fees only." : net ? "Collections are gross COD and payouts are net for this month." :
    "Remittances are gross COD before fees, in the same currency and export window.";
  $("hint").textContent = grossEditor ? "Choose orders and gross payments. Map both tabs, enter the currency and preview." : pdf ? "Select the exact positioned table or a pipe layout. No scans. Arithmetic only, no payment verification." : check ? "Check the structure and see which records to request. No balances will be calculated." : visual ? "Select three CSVs, map the columns, then confirm the details." : mode === "import" ? "Three CSV or XLSX files and JSON. Select visible sheets and a separate payout statement." : mode === "mapped" ? "CSV or XLSX and JSON. Review the mapped records before using copies." :
    "Canonical CSV or plain XLSX · 2 MiB per file. Use text for IDs.";
  for (const id of ["hint","basis","run"]) $(id).textContent=tr($(id).textContent);
  for (const role of roles[mode]) {
    const label = add($("files"),"label",labels[role]);
    const input = add(label,"input");
    input.type="file"; input.id=role; input.required=true;
    input.accept=pdf?".pdf":role==="config"?".json":(check||visual)?".csv,.tsv,.txt":".csv,.tsv,.txt,.xlsx";
    const holder = add($("files"),"div");
    input.onchange = async () => {
      if (demoActive) {
        for (const other of roles[mode]) if (other !== role) $(other).value="";
        $("currency").value=$("period").value="";
        demoActive=false;
      }
      resetDeclarations();
      holder.replaceChildren();
      if (check || pdf) return;
      if (visual || grossEditor) wizard.reset(role);
      if (visual) return;
      const f = input.files[0];
      if (!f || !/\.xlsx$/i.test(f.name)) return;
      try {
        const result = await post("/sheets",await attachment(f));
        if (input.files[0] !== f || !input.isConnected) return;
        const select = add(add(holder,"label",tr(labels[role])+" · "+tr("Worksheet")),"select");
        select.onchange=()=>grossEditor?wizard.reset(role):resetDeclarations();
        select.id=role+"Sheet"; select.required=true;
        select.add(new Option(tr("Choose sheet…"),""));
        for (const name of result.sheets) select.add(new Option(name,name));
      } catch (e) {
        if (input.files[0] === f && input.isConnected) message("Fatal · cannot read workbook",e.message,true);
      }
    };
  }
  reset();
}
function details(label, data, open=false) {
  const el = add($("result"),"details");
  el.open=open;
  add(el,"summary",label);
  add(el,"pre",JSON.stringify(data,null,2));
}
function render({report, reports}, currency, example) {
  clearResult();
  const raw = JSON.parse(reports[report]);
  if (report === "gross-preview.json") {
    showGrossPreview(raw,reports);
    return;
  }
  if (report === "import.json") {
    const root=$("result"), ready=raw.status==="ready_for_review";
    add(root,"span",ready?"Preview · confirmation required":"Provisional · import blocked",ready?"badge":"badge warn");
    add(root,"h2",tr("Net import")+" · "+currency+" · "+raw.assumptions.period);
    if (!ready) {
      add(root,"p","No settlement or CSV copies produced. Correct the source or mapping and preview again.");
      for (const issue of raw.issues.slice(0,10)) add(root,"p",issue);
    }
    for (const [role,meta] of Object.entries(raw.sources)) {
      details(tr(labels[role])+" · "+tr("Mapped")+" "+meta.mapped_rows+" / "+meta.records.length,meta.records.slice(0,10));
    }
    if (raw.review?.monetary_discrepancy) add(root,"span","Balance difference · review required","badge warn");
    if (ready) {
      add(root,"p","Inspect the first 10 rows above and the full import.json below. Confirm IDs, amounts, event meanings and ignored columns against your mapping.");
      const confirm=add(root,"button","Confirm import and compare payouts");
      confirm.onclick=()=>submit(false,raw.confirmation);
      if ($("mode").value==="wizard") wizard.offerSave(root);
    }
    downloads(reports);
    return;
  }
  const r = raw.preview_audit || raw;
  const net = !!r.batches, totals = net ? r.compared_totals : r.totals;
  const root = $("result"), warn = !r.review.inputs_complete;
  if (r.review.monetary_discrepancy) add(root,"span","Balance difference · review required","badge warn");
  add(root,"span",warn?"Input gaps · review exceptions":"Inputs complete within contract","badge"+(warn?" warn":""));
  add(root,"h2",(example?tr("Synthetic example")+" · ":"")+tr(net?"Settlement":raw.preview_audit && $("mode").value!=="grossWizard"?"Mapping preview":"Gross audit")+" · "+currency);
  if (r.review.monetary_discrepancy) add(root,"p","Check outstanding and excess amounts separately against payment records.");
  if (warn) add(root,"p","Only eligible records are compared. Resolve exceptions before relying on balances.");
  if (net) add(root,"p",r.assumptions.period+" · "+tr(r.assumptions.coverage==="complete"?"Full coverage declared":"Incomplete coverage"));
  if (totals) {
    const cards = add(root,"div",undefined,"cards");
    const fields = net ? [["Expected net","expected_net"],["Reported paid","paid"],["Outstanding","outstanding"],
      ["Collected","collection"],["Eligible fees","eligible_fee"],["Courier refunds","courier_paid_refund"]] :
      [["Delivered","delivered"],["Remitted","remitted"],["Outstanding","outstanding"]];
    for (const [label,key] of fields) add(add(cards,"div",label,"card"),"strong",totals[key]);
    add(root,"p",tr("Overpayment")+" · "+totals.overpayment);
  } else add(root,"p","No comparable batches. Balances are unavailable.");
  const faces = net ? r.valid_order_faces : totals;
  add(root,"p",tr("Delivered face")+" · "+(net?faces.delivered_face:faces.delivered)+" / "+tr("Refused face (not a loss)")+" · "+faces.refused_face);
  if (net && totals) {
    const table = add(add(root,"div",undefined,"scroll"),"table");
    const head = add(table,"tr");
    for (const s of ["Batch","Expected","Paid","Outstanding","Overpaid"]) add(head,"th",s);
    for (const [id,b] of Object.entries(r.batches)) {
      const row = add(table,"tr");
      for (const v of [id,b.expected_net,b.paid,b.outstanding,b.overpayment]) add(row,"td",v);
    }
  }
  if (raw.preview_audit) {
    const ignored=Object.values(raw.sources).reduce((n,v)=>n+v.ignored_extra_columns,0);
    if (ignored) add(root,"p",tr("Extra columns ignored. Check the mapping.")+" ("+ignored+")");
  }
  if ($("mode").value==="grossWizard") wizard.offerSave(root);
  if (r.issues.some(i=>i.code==="overpayment")) add(root,"p","Check excess payments against the original references.");
  if (r.issues.length) details(tr("Review items")+" · "+r.issues.length+" (≤50)",r.issues.slice(0,50),warn);
  const pointers = {};
  for (const [key,meta] of Object.entries(r.inputs)) {
    const records = raw.sources?.[key]?.records || meta.accepted_sources || meta.valid_sources;
    pointers[key] = {input_rows:meta.input_rows, references:Object.entries(records).slice(0,20)};
  }
  details("Row references · first 20 per file",pointers);
  downloads(reports);
}
function showGrossPreview(raw,reports) {
  const root=$("result"), ready=raw.status==="ready_for_review";
  add(root,"span",ready?"Preview · confirmation required":"Provisional · import blocked",ready?"badge":"badge warn");
  add(root,"h2",tr("Mapping preview")+" · "+raw.currency);
  add(root,"p","First 10 accepted rows per file. Check IDs and amounts against the originals.");
  for (const [role,source] of Object.entries(raw.sources)) {
    const orders=role==="orders";
    add(root,"h3",labels[role]);
    add(root,"p",tr("Mapped rows")+" "+source.rows.length+
      " · "+tr(orders?"Distinct orders":"Distinct payments")+" "+source.distinct_ids+" · "+tr("Rejected")+" "+source.rejected+
      " · "+tr("Ignored columns")+" "+source.ignored);
    if (source.rows.length>source.distinct_ids) add(root,"p","Repeated rows count once per ID. Check the references.");
    if (source.ignored) add(root,"p","Ignored columns are excluded. Check for missing financial evidence.");
    const table=add(add(root,"div",undefined,"scroll"),"table");
    const head=add(table,"tr");
    for (const name of ["Line",orders?"Order ID":"Payment ID",orders?"Status":"Order ID","Amount"]) add(head,"th",name);
    for (const row of source.rows.slice(0,10)) {
      const line=add(table,"tr");
      for (const value of [row.source_end_line,row.id,orders?tr(row.status[0].toUpperCase()+row.status.slice(1)):row.order_id,row.amount]) add(line,"td",value);
    }
  }
  if (raw.issues.length) details("Review items",raw.issues.slice(0,50),true);
  if (ready) {
    const label=add(root,"label",undefined,"check");
    const check=add(label,"input");
    check.type="checkbox";check.id="grossBasis";
    add(label,"span",tr("I confirm gross payments before fees, the same period and the displayed currency.")+" "+raw.currency);
    const button=add(root,"button","Confirm and audit gross payments");
    button.id="auditGross";button.disabled=true;
    check.onchange=()=>{button.disabled=!check.checked;};
    button.onclick=()=>{if(check.checked) submit(false,raw.confirmation);};
    wizard.offerSave(root);
  } else add(root,"p","No audit released. Check both files, IDs, amounts and status meanings.");
  downloads(reports);
  root.scrollIntoView({block:"start"});
}
function downloads(reports) {
  const root=$("result");
  details("Source files & SHA-256",JSON.parse(reports["sources.json"]));
  add(root,"p","Download the full reports and source references.");
  for (const [name,body] of Object.entries(reports)) {
    const a = add(root,"a","↓ "+name);
    a.href = URL.createObjectURL(new Blob([body],{type:"application/octet-stream"}));
    urls.push(a.href);
    a.download=name;
  }
  if (innerWidth<=850 || ["wizard","grossWizard"].includes($("mode").value)) root.scrollIntoView();
}
function showReadiness(report) {
  clearResult();
  const root=$("result");
  add(root,"span","More evidence needed · no settlement","badge warn");
  add(root,"h2",report.profile.replace("Exact canonical header",tr("Exact canonical header")));
  add(root,"p",report.input_rows+" × "+report.columns+" · "+tr("Provider compatibility unverified"));
  const list=add(root,"ol");
  for (const item of report.findings) add(list,"li",finding(item));
  if (report.flags.length) details("Flagged source lines · first 20",report.flags.slice(0,20),true);
  details("Source SHA-256",report.sha256);
  const link=add(root,"a","↓ Download checklist");
  link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
  link.download="readiness.json";
  urls.push(link.href);
  if (innerWidth<=850) root.scrollIntoView();
}
async function submit(example,confirm) {
  message("Checking records","Reading files locally…");
  const current=revision;
  const mode=$("mode").value;
  const data={mode,confirm,currency:$("currency").value,period:$("period").value,coverage:$("coverage").value,
    confirmed:$("confirmed").checked,deductions:$("deductions").checked,files:{}};
  try {
    for (const role of roles[mode]) {
      data.files[role]=await attachment($(role).files[0]);
      data.files[role].sheet=$(role+"Sheet")?.value;
    }
    if (current !== revision) return;
    if (mode==="invoice") {
      const report=await post("/invoice",{...data.files.pdf,layout:$("layout").value,
        decimal:$("mark").value,currency:data.currency,period:data.period,confirmed:data.confirmed});
      if (current===revision) showInvoice(report);
      return;
    }
    if (mode==="readiness") {
      const report=await post("/readiness",{...data.files.source,encoding:$("encoding").value,
        delimiter:$("delimiter").value});
      if (current===revision) showReadiness(report);
      return;
    }
    if (mode==="wizard" || mode==="grossWizard") {
      if (mode==="wizard") data.mode="import";
      else data.confirmed=!!confirm;
      data.files.config=await attachment(wizard.build());
      if (current!==revision) return;
    }
    const result=await post("/run",data);
    if (current===revision) render(result,data.currency,example);
  } catch(e) {
    if (current===revision) message("Fatal · no report",e.message,true);
  }
}
function showInvoice(report) {
  clearResult();
  const root=$("result");
  add(root,"span","Payment unverified · no settlement","badge warn");
  add(root,"h2",({matched:"Document arithmetic matched",discrepancy:"Unexplained discrepancy",
    incomplete:"Incomplete invoice check"})[report.status]);
  if (report.reason) {
    const page = report.page ? " Page "+report.page : "";
    const line = page && report.line ? ", line "+report.line : "";
    if (language!=="en") add(root,"p","Check page layout, labels, currency and decimal mark.");
    add(root,"p",report.reason+page+line);
  }
  if (report.minor_units) {
    add(root,"p",report.rows+" "+tr("Deliveries")+" · "+report.currency+" · "+report.period);
    const money=n=>String(n<0?"-":"")+String(Math.abs(n)).padStart(3,"0").replace(/(..)$/,".$1");
    for (const [key,v] of Object.entries(report.minor_units)) {
      add(root,"strong",tr(({gross:"Collected",fees:"Delivery fees",expected_net:"Expected net"})[key])+" · "+money(v.computed));
      add(root,"p",tr("Printed")+" "+money(v.printed)+" · "+tr("Difference")+" "+money(v.printed_minus_computed));
    }
    details("Source pages and lines",report.pages);
  }
  add(root,"h3","Evidence still needed");
  const list=add(root,"ol");
  for (const item of report.evidence_needed) add(list,"li",item);
  details("Source SHA-256",report.sha256);
  const link=add(root,"a","↓ Download arithmetic check");
  link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
  link.download="invoice.json";
  urls.push(link.href);
  if (innerWidth<=850) root.scrollIntoView();
}
$("layout").onchange=()=>{
  $("footerHint").textContent=({table:"792 × 612 pt · Shipment, Customer / Client, Zone, Status, COD, Fee · Delivery invoice / Facture de livraison · Delivered · Gross COD / Delivery fees / Expected net",en:"Delivered · Gross / Fees / Expected net",
    fr:"Livre · Brut / Frais / Net attendu"})[$("layout").value] || "";
};
$("mode").onchange=configure;
$("form").oninput=e=>{
  if (["currency","period","coverage","layout","mark"].includes(e.target.id)) {
    $("confirmed").checked=$("deductions").checked=false;
  }
  reset();
};
$("form").onsubmit=e=>{e.preventDefault();submit(demoActive);};
$("demo").onclick=()=>{
  $("mode").value="net"; configure();
  $("currency").value="USD"; $("period").value="2026-01"; $("coverage").value="complete";
  $("confirmed").checked=$("deductions").checked=true;
  const demo = {
    orders:"order_id,status,amount,currency\n0001,delivered,300,USD\n0002,refused,150,USD",
    lines:"event_id,batch_id,order_id,period,kind,amount,currency\nL1,B01,0001,2026-01,collection,300,USD\nL2,B01,0001,2026-01,eligible_fee,30,USD\nL3,B01,0001,2026-01,courier_paid_refund,40,USD",
    payouts:"payout_id,batch_id,period,amount,currency\nP1,B01,2026-01,200,USD"
  };
  for (const [key,content] of Object.entries(demo)) {
    const dt=new DataTransfer();
    dt.items.add(new File([content],"example-"+key+".csv"));
    $(key).files=dt.files;
  }
  demoActive=true;
  submit(true);
};
$("language").onchange=()=>{
  translatePage($("language").value);
  configure();
};
translatePage("en");
configure();
if (!token) message("Session required","Open the full address printed in the terminal.",true);

// Keep the mapping step before the declaration controls on narrow screens.
const narrow = matchMedia("(max-width:850px)");
function positionEditor() {
  if (narrow.matches) $("files").after($("wizard"));
  else $("result").before($("wizard"));
}
narrow.addEventListener("change",positionEditor);
positionEditor();

$("stop").onclick=async()=>{
  if (!window.confirm(tr("Stop the local server and clear this page?"))) return;
  try {
    await post("/stop",{stop:true});
    clearResult();
    document.body.replaceChildren();
    add(document.body,"p",tr("Server stopped. Close this tab."));
  } catch (error) {
    message("Fatal · no report",error.message,true);
  }
};
