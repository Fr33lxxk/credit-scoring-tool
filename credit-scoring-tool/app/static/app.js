"use strict";
const $ = id => document.getElementById(id);
const factors = [["payment", "Payment history", 35], ["utilisation", "Credit utilisation", 30], ["credit_length", "Credit history length", 15], ["inquiries", "Recent enquiries", 10], ["affordability", "Affordability", 10]];
const example = {missedPayments12m:0, utilisationPct:20, creditAgeYears:5, hardInquiries12m:1, annualIncome:30000, totalDebt:2000};
let mode = "login", token = null, session = 0, busy = false;
const dateFormat = new Intl.DateTimeFormat("en-GB", {dateStyle:"medium", timeStyle:"short"});
function message(id, text = "", error = false) { const el = $(id); el.textContent = text; el.classList.toggle("error", error); }
function setBusy(value) { busy = value; for (const id of ["auth-submit", "login-tab", "register-tab", "calculate", "load-example", "refresh-history"]) $(id).disabled = value; }
function setMode(next) {
  mode = next;
  const register = next === "register";
  $("login-tab").setAttribute("aria-pressed", String(!register)); $("register-tab").setAttribute("aria-pressed", String(register));
  $("auth-title").textContent = register ? "Create your account" : "Welcome back";
  $("auth-description").textContent = register ? "Start exploring the scoring model." : "Sign in to view your assessments.";
  $("auth-submit").textContent = register ? "Create account →" : "Sign in →";
  $("password").minLength = register ? 8 : 1;
  $("password").autocomplete = register ? "new-password" : "current-password";
  $("password-help").hidden = !register; $("password").value = ""; message("auth-message");
}
function showAuth(reason = "", error = false) {
  session++; token = null; setBusy(false); $("dashboard-view").hidden = true; $("auth-view").hidden = false;
  $("auth-form").reset(); $("score-form").reset(); $("account-email").textContent = ""; $("avatar").textContent = "D";
  setMode("login"); renderHistory([]); message("dashboard-message"); message("score-message"); message("history-status");
  message("auth-message", reason, error); $("email").focus();
}
async function api(path, body, authenticated = false) {
  const generation = session;
  const headers = {Accept:"application/json"};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (authenticated) headers.Authorization = `Bearer ${token}`;
  let response;
  try { response = await fetch(path, {method:body === undefined ? "GET" : "POST", headers, body:body === undefined ? undefined : JSON.stringify(body), cache:"no-store"}); }
  catch { throw new Error("Could not reach the server. Check that FastAPI is running."); }
  if (generation !== session) throw new Error("Session changed.");
  if (authenticated && response.status === 401) { showAuth("Your session has expired. Please sign in again.", true); throw new Error("Session expired."); }
  const data = await response.json().catch(() => null);
  if (generation !== session) throw new Error("Session changed.");
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : response.status === 422 ? "Check the form values and try again." : "The server could not complete this request.");
  }
  return data;
}
function bandClass(band) { return ["Poor","Fair","Good","Excellent"].includes(band) ? band.toLowerCase() : ""; }
function drawScore(result, date) {
  $("comparison-rule").textContent = result ? `${result.score} · ${result.band}` : "—";
  const probability = result?.ml?.simulated_risk_probability;
  $("comparison-ml").textContent = Number.isFinite(probability) ? `${(probability * 100).toFixed(1)}%` : "—";
  $("score-number").textContent = result ? result.score : "—";
  $("score-band").textContent = result ? result.band : "Not assessed";
  $("score-band").className = `pill ${bandClass(result?.band)}`;
  $("gauge-fill").setAttribute("stroke-dasharray", `${result ? result.score/10 : 0} 100`);
  $("gauge-fill").setAttribute("visibility", result && result.score > 0 ? "visible" : "hidden");
  $("gauge").setAttribute("aria-label", result ? `Credit score ${result.score} out of 1000, ${result.band}` : "No credit score yet");
  $("score-date").textContent = date ? `Last assessed ${dateFormat.format(new Date(date))}` : result ? "Assessment saved" : "Complete an assessment to see your score.";
  $("factors").replaceChildren(...factors.map(([key,label,weight]) => {
    const row = document.createElement("div"), line = document.createElement("div"), name = document.createElement("span"), value = document.createElement("span"), bar = document.createElement("progress");
    const max = weight*10;
    line.className = "factor-line"; name.className = "factor-label"; value.className = "factor-value";
    name.textContent = `${label} (${weight}%)`; value.textContent = `${result ? result.points[key] : "—"} / ${max}`;
    bar.className = "factor-bar"; bar.max = max; bar.value = result ? result.points[key] : 0; bar.setAttribute("aria-label", `${label} weighted points`);
    line.append(name,value); row.append(line,bar); return row;
  }));
  $("recommendations").replaceChildren(...(result?.recommendations || ["Complete an assessment to see insights from the scoring model."]).map(text => {const li = document.createElement("li"); li.textContent = text; return li;}));
}
function svgElement(name, attrs, text) { const el = document.createElementNS("http://www.w3.org/2000/svg", name); for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,String(v)); if (text !== undefined) el.textContent = text; return el; }
function drawTrend(rows) {
  const target = $("trend"); target.replaceChildren();
  if (rows.length < 2) {const p = document.createElement("p"); p.className="empty"; p.textContent="Save at least two assessments to see a trend."; target.append(p); return;}
  const chronological = [...rows].reverse(), svg = svgElement("svg", {viewBox:"0 0 360 142", role:"img", "aria-label":`Score trend from ${chronological[0].final_score} to ${chronological.at(-1).final_score}, ${rows.length} reports`});
  for (const tick of [0,250,500,750,1000]) { const y=120-tick*.105; svg.append(svgElement("line",{x1:38,x2:350,y1:y,y2:y,class:"trend-grid"}), svgElement("text",{x:31,y:y+3,"text-anchor":"end",class:"trend-text"},tick)); }
  const points=chronological.map((r,i)=>[42+i*304/(chronological.length-1),120-r.final_score*.105]);
  svg.append(svgElement("polyline",{points:points.map(p=>p.join(",")).join(" "),class:"trend-line"}));
  points.forEach(([x,y],i)=>{const dot=svgElement("circle",{cx:x,cy:y,r:3.5,class:"trend-dot"});dot.append(svgElement("title",{},`${dateFormat.format(new Date(chronological[i].created_at))}: ${chronological[i].final_score}`));svg.append(dot);});
  svg.append(svgElement("text",{x:42,y:138,class:"trend-text"},"Oldest"),svgElement("text",{x:346,y:138,"text-anchor":"end",class:"trend-text"},"Latest"));
  const caption=document.createElement("p"); caption.className="trend-caption"; caption.textContent=`${chronological[0].final_score} → ${chronological.at(-1).final_score} · ${rows.length} assessments`; target.append(svg,caption);
}
function renderHistory(rows) {
  drawScore(rows[0]?.results,rows[0]?.created_at); drawTrend(rows); $("history-empty").hidden=rows.length>0;
  $("history-rows").replaceChildren(...rows.map((r,i)=>{
    const tr=document.createElement("tr"), change=rows[i+1] ? r.final_score-rows[i+1].final_score : null;
    for (const [j,text] of [dateFormat.format(new Date(r.created_at)),r.final_score,r.results.band,change===null?"—":change>0?`+${change}`:String(change)].entries()) {
      const td=document.createElement("td"); if(j===2){const span=document.createElement("span");span.className=`pill ${bandClass(text)}`;span.textContent=text;td.append(span);}else{td.textContent=text;if(j===3&&change!==null)td.className=change>0?"positive":change<0?"negative":"";} tr.append(td);
    } return tr;
  }));
}
async function refreshHistory() { const rows=await api("/history?limit=20",undefined,true); renderHistory(rows); message("history-status"); message("dashboard-message"); }
$("login-tab").addEventListener("click",()=>setMode("login"));
$("register-tab").addEventListener("click",()=>setMode("register"));
$("logout").addEventListener("click",()=>showAuth("Signed out."));
$("auth-form").addEventListener("submit",async event=>{
  event.preventDefault(); if(busy)return; const generation=session, credentials={email:$("email").value.trim(),password:$("password").value};
  setBusy(true); message("auth-message",mode==="register"?"Creating your account…":"Signing in…");
  try {
    if(mode==="register"){await api("/auth/register",credentials); setMode("login"); message("auth-message","Account created. Sign in with your password."); $("password").focus(); return;}
    const result=await api("/auth/login",credentials); token=result.access_token; $("auth-form").reset(); $("account-email").textContent=credentials.email; $("avatar").textContent=credentials.email[0].toUpperCase();
    $("auth-view").hidden=true; $("dashboard-view").hidden=false; renderHistory([]); $("overview-title").focus(); window.scrollTo(0,0);
    try{await refreshHistory();}catch(e){if(session===generation){message("dashboard-message",e.message,true);message("history-status",e.message,true);}}
  } catch(e){if(session===generation)message("auth-message",e.message,true);}
  finally{if(session===generation)setBusy(false);}
});
$("load-example").addEventListener("click",()=>{for(const [key,value] of Object.entries(example))$(key).value=value;message("score-message","Example data loaded.");});
$("score-form").addEventListener("submit",async event=>{
  event.preventDefault();if(busy||!token)return; const generation=session, payload=Object.fromEntries(Object.keys(example).map(key=>[key,$(key).valueAsNumber]));
  setBusy(true);message("score-message","Calculating…");
  try{const result=await api("/score/calculate",payload,true);drawScore(result);message("score-message",`Saved: ${result.score} / 1,000 (${result.band}).`);try{await refreshHistory();}catch(e){if(session===generation)message("history-status",`Score saved, but history could not refresh. ${e.message}`,true);}}
  catch(e){if(session===generation)message("score-message",e.message,true);}
  finally{if(session===generation)setBusy(false);}
});
$("refresh-history").addEventListener("click",async()=>{if(busy||!token)return;const generation=session;setBusy(true);message("history-status","Refreshing…");try{await refreshHistory();message("history-status","History is up to date.");}catch(e){if(session===generation)message("history-status",e.message,true);}finally{if(session===generation)setBusy(false);}});
renderHistory([]);
