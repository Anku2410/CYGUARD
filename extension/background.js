const API="http://127.0.0.1:8000/analyze";
// In-page result card (shadow DOM so the host page's CSS cannot restyle it). Uses textContent only:
// the API payload can contain page-derived text, so it is never inserted as HTML.
function renderCard(level,score,lines,msg){
  const old=document.getElementById("CYGUARD-card"); if(old) old.remove();
  const palette={SAFE:["#12805C","#E1F3EC"],SUSPICIOUS:["#A8690A","#FBF0D9"],CRITICAL:["#C2263F","#FBE6EA"]};
  const [fg,bg]=palette[level]||["#2A44D4","#E6EAFB"];
  const host=document.createElement("div"); host.id="CYGUARD-card";
  host.style.cssText="all:initial;position:fixed;top:16px;right:16px;z-index:2147483647";
  const root=host.attachShadow({mode:"closed"});
  const style=document.createElement("style");
  style.textContent=`.c{font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;color:#10202E;background:#fff;border:1px solid #D3DCE5;border-left:6px solid ${fg};border-radius:12px;padding:14px 16px;width:320px;box-shadow:0 8px 30px rgba(16,32,46,.18)}
  .h{display:flex;justify-content:space-between;align-items:baseline;gap:12px}.l{font-size:22px;font-weight:800;color:${fg};letter-spacing:-.02em}.s{font-size:26px;font-weight:800}
  .s small{font-size:12px;font-weight:400;color:#5A6B7B}ul{margin:10px 0 0;padding:0;list-style:none}li{background:${bg};border-radius:8px;padding:6px 9px;margin-top:6px;font-size:13px}
  .m{margin:0}button{all:unset;cursor:pointer;float:right;margin-top:10px;font-size:12px;color:#2A44D4;font-weight:600}button:focus-visible{outline:2px solid #2A44D4}`;
  const card=document.createElement("div"); card.className="c"; card.setAttribute("role","status");
  if(msg){ const p=document.createElement("p"); p.className="m"; p.textContent=msg; card.append(p); }
  else{
    const h=document.createElement("div"); h.className="h";
    const l=document.createElement("div"); l.className="l"; l.textContent=String(level||"Unknown");
    const sc=document.createElement("div"); sc.className="s"; sc.textContent=String(Math.round(Number(score)||0));
    const sm=document.createElement("small"); sm.textContent=" / 100"; sc.append(sm); h.append(l,sc); card.append(h);
    const ul=document.createElement("ul"); for(const e of (lines||[]).slice(0,5)){ const li=document.createElement("li"); li.textContent=String(e); ul.append(li); } card.append(ul);
  }
  const close=document.createElement("button"); close.textContent="Dismiss"; close.onclick=()=>host.remove(); card.append(close);
  root.append(style,card); document.documentElement.append(host);
  setTimeout(()=>host.isConnected&&host.remove(),20000);
}
async function show(tab,msg,data){
  try{ await chrome.scripting.executeScript({target:{tabId:tab.id},func:renderCard,args:[data?data.threat_level:null,data?data.risk_score:null,data?data.explanations:null,data?null:msg]}); }
  catch(e){ // pages such as chrome:// cannot be scripted: fall back to the toolbar badge
    chrome.action.setBadgeText({text:"!",tabId:tab.id}); chrome.action.setTitle({title:msg,tabId:tab.id}); }
}
chrome.action.onClicked.addListener(async (tab)=>{
  const url=tab&&tab.url||"";
  if(!(url.startsWith("http://")||url.startsWith("https://"))){ return show(tab,"CYGUARD: only http/https pages can be analysed."); }
  try{
    const response=await fetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({url:url,source_type:"BROWSER"})});
    if(!response.ok){ let d=""; try{ d=(await response.json()).detail||""; }catch(_){} return show(tab,`CYGUARD: analysis failed (HTTP ${response.status}). ${typeof d==="string"?d:""}`); }
    const data=await response.json();
    await show(tab,`CYGUARD: ${data.threat_level} (${data.risk_score}%)`,data);
  }catch(e){ await show(tab,"CYGUARD API unavailable. Start it with: uvicorn api.main:app"); }
});
