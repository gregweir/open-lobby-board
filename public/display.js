"use strict";
const $ = (id) => document.getElementById(id);
let state = null;

async function get(path){
  const r = await fetch(path, {cache:"no-store"});
  if(!r.ok) throw new Error(path+" "+r.status);
  return r.json();
}

function makeQr(text, size){
  // qrcode-generator global from vendor/qrcode.js
  const qr = qrcode(0, "M"); // type 0 = auto, medium ECC
  qr.addData(text); qr.make();
  const cells = qr.getModuleCount();
  const cell = Math.max(4, Math.floor(size / cells));
  const c = document.createElement("canvas");
  c.width = c.height = cells*cell;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#fff"; ctx.fillRect(0,0,c.width,c.height);
  ctx.fillStyle = "#000";
  for(let r=0;r<cells;r++) for(let cc=0;cc<cells;cc++)
    if(qr.isDark(r,cc)) ctx.fillRect(cc*cell, r*cell, cell, cell);
  return c;
}

function renderContent(c){
  document.title = c.boardName || "Open Lobby Board";
  state = c;
  // Background
  if (c.backgroundImage) {
    document.body.style.setProperty('--bg-image', `url(/images/${c.backgroundImage})`);
  } else {
    document.body.style.removeProperty('--bg-image');
  }
  // Theme + size (fall back to legacy backgroundColor, then coastal defaults)
  const themeName = (c.theme && c.theme.name && THEMES[c.theme.name]) ? c.theme.name : "coastal";
  const bundle = THEMES[themeName];
  const colors = (c.theme && c.theme.colors) ? c.theme.colors : {};
  const setVar = (k, v) => { if (v) document.body.style.setProperty(k, v); };
  setVar("--card-bg", colors.cardBg || bundle.cardBg);
  setVar("--ink", colors.ink || bundle.ink);
  setVar("--slate", colors.slate || bundle.slate);
  setVar("--sea", colors.sea || bundle.sea);
  setVar("--brass", colors.brass || bundle.brass);
  setVar("--muted", colors.muted || bundle.muted);
  setVar("--oat", bundle.oat);
  setVar("--cream", bundle.cream);
  setVar("--bg-color", colors.bg || c.backgroundColor || bundle.bg);
  const SCALE = {S:0.85, M:1.0, L:1.15, XL:1.35, XXL:1.6};
  document.body.style.setProperty("--font-scale", SCALE[c.size] || 1.0);
  $("weather").className = "weather weather--" + ((c.weather && c.weather.align) || "left");
  $("welcome-headline").textContent = c.welcome.headline || "";
  $("welcome-subheadline").textContent = c.welcome.subheadline || "";
  setHero(c.heroImage);
  // emergency
  const em = $("emergency");
  if(c.emergency && c.emergency.on && c.emergency.text){
    em.textContent = c.emergency.text; em.classList.remove("hidden");
  } else em.classList.add("hidden");
  // sections visibility
  const s = c.sections || {};
  toggle(".dining", s.dining); toggle(".weather", s.weather);
  toggle(".calendar", s.calendar); toggle(".highlights", s.highlights);
  toggle(".guest-info", s.guestInfo); toggle(".qr-panel", s.qr);
  // dining
  $("dining").querySelector("h2")?.remove();
  $("dining").innerHTML = `<h2>${esc(c.dining.title)}</h2>
    <div class="feature-name">${esc(c.dining.featureName)}</div>
    <div class="feature-desc">${esc(c.dining.featureDesc)}</div>
    ${c.dining.featureDescLong ? `<div class="feature-desc-long">${esc(c.dining.featureDescLong)}</div>` : ""}
    <div class="feature-price">${esc(c.dining.featurePrice)}</div>
    <div class="hours">${esc(c.dining.hours)}</div>`;
  // guest info notices
  const gi = $("guest-info");
  gi.innerHTML = `<h2>Guest Information</h2><ul>` +
    (c.notices||[]).filter(n=>n.show && n.text).map(n=>`<li>${esc(n.text)}</li>`).join("") + `</ul>`;
  // highlights
  renderHighlights(c.highlights||[]);
  // QR
  renderQr(c);
  // rotation interval
  scheduleRotation(c.rotationSeconds || 15);
}

function toggle(sel, on){ const el=document.querySelector(sel); if(el) el.classList.toggle("hidden", !on); }

function esc(s){ return (s||"").replace(/[&<>"]/g, m=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[m])); }

let heroIdx = 0, heroTimer = null;
function setHero(name){
  if(!name){ $("hero-img").src=""; return; }
  $("hero-img").src = "/images/" + name;
  $("hero-img").classList.add("show");
}

function renderHighlights(list){
  const shown = list.filter(h=>h.show && h.title);
  const el = $("highlights");
  if(!shown.length){ el.innerHTML = `<p class="cal-empty">Explore the local area</p>`; return; }
  el.innerHTML = shown.slice(0,3).map(h=>`
    <div class="highlight">
      ${h.image?`<img src="/images/${esc(h.image)}" alt="${esc(h.title)}">`:""}
      <div class="hl-body"><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></div>
    </div>`).join("");
}

function renderQr(c){
  const panel = $("qr-panel");
  let html = "";
  if(c.menuQr.show){
    html += `<div class="qr-item"><div class="qr-label">${esc(c.menuQr.label)}</div>
      <div class="qr-sub">${esc(c.menuQr.subtitle)}</div><div id="qr-menu"></div>
      <div class="qr-backup">${esc(c.menuQr.url)}</div></div>`;
  }
  if(c.wifi.show && c.wifi.ssid){
    html += `<div class="qr-item"><div class="qr-label">Scan for Guest Wi-Fi</div>
      <div class="qr-sub">Connect without typing the password</div><div id="qr-wifi"></div>
      <div class="qr-backup">Network: ${esc(c.wifi.ssid)}</div></div>`;
  }
  panel.innerHTML = html || `<p class="cal-empty"></p>`;
  if(c.menuQr.show){ const n = $("qr-menu"); n && n.appendChild(makeQr(c.menuQr.url, 220)); }
  if(c.wifi.show && c.wifi.ssid){ const n = $("qr-wifi"); n && n.appendChild(makeQr(c.wifi.qrString, 220)); }
}

function renderWeather(w){
  const el = $("weather");
  if(!w || w.temp == null){
    el.innerHTML = `<div class="cal-empty">Weather unavailable</div>`; return;
  }
  el.innerHTML = `
    <div class="w-main">
      <div class="w-icon">${iconGlyph(w.icon)}</div>
      <div class="w-temp">${Math.round(w.temp)}°</div>
      <div class="w-meta">
        <div class="w-cond">${esc(w.condition)}</div>
        <div class="w-hl">H ${Math.round(w.high)}° / L ${Math.round(w.low)}°</div>
      </div>
    </div>
    <div class="w-summary">${esc(w.summary||"")}</div>
    <div class="w-forecast">${(w.forecast||[]).map(d=>
      `<div class="day">${dayShort(d.date)}<br>${Math.round(d.high)}° / ${Math.round(d.low)}°</div>`).join("")}</div>`;
}

function todayStr(){
  const d = new Date();
  return d.getFullYear() + "-" +
    String(d.getMonth()+1).padStart(2,"0") + "-" +
    String(d.getDate()).padStart(2,"0");
}

function renderCalendar(cal){
  const el = $("calendar");
  const c = state || {};
  const highlight = !(c.calendar && c.calendar.highlightToday === false);
  const pinned = ((c.calendar && c.calendar.pinned) || [])
    .filter(p => p.show && p.text)
    .sort((a,b) => (b.pinTop ? 1 : 0) - (a.pinTop ? 1 : 0));
  const feed = (cal && cal.ok && cal.events) ? cal.events.slice(0,6) : [];
  if(!pinned.length && !feed.length){
    el.innerHTML = `<h2>What's On</h2><p class="cal-empty">No scheduled events today</p>`;
    return;
  }
  const today = todayStr();
  let html = `<h2>What's On</h2><ul class="cal-list">`;
  pinned.forEach(p => {
    html += `<li class="pinned"><span class="when">${esc(p.when||"")}</span>${esc(p.text)}<span class="pin-mark"> ★</span></li>`;
  });
  feed.forEach(e => {
    const cls = (highlight && e.start === today) ? " is-today" : "";
    html += `<li class="${cls.trim()}"><span class="when">${esc(e.when)}</span>${esc(e.summary)}</li>`;
  });
  html += `</ul>`;
  el.innerHTML = html;
}

const ICONS = {sun:"☀", "sun-cloud":"⛅", "cloud-sun":"⛅", cloud:"☁", fog:"🌫",
  drizzle:"🌦", rain:"🌧", showers:"🌧", snow:"❄", storm:"⛈"};
function iconGlyph(n){ return ICONS[n] || "☁"; }

function dayShort(iso){ const d=new Date(iso+"T00:00:00"); return ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][d.getDay()]; }

let rotTimer = null;
function scheduleRotation(sec){
  if(rotTimer) clearInterval(rotTimer);
  rotTimer = setInterval(()=>{
    const shown = (state.highlights||[]).filter(h=>h.show && h.title);
    if(shown.length>3){ /* rotate window of 3 — simple shift */
      const a = shown.slice(); state.highlights = a.concat(a.splice(0,3));
      renderHighlights(state.highlights);
    }
  }, (sec||15)*1000);
}

function clock(){
  const now = new Date();
  $("date").textContent = now.toLocaleDateString("en-CA",
    {weekday:"long", month:"long", day:"numeric", year:"numeric"});
  let h = now.getHours(); const ampm = h>=12?"PM":"AM"; h = h%12 || 12;
  const m = String(now.getMinutes()).padStart(2,"0");
  $("time").textContent = `${h}:${m} ${ampm}`;
}

async function refreshAll(){
  try{ const c = await get("/api/content"); renderContent(c); }catch(e){}
  try{ renderWeather(await get("/api/weather")); }catch(e){}
  try{ renderCalendar(await get("/api/calendar")); }catch(e){}
}

// --- Preview mode (staff "Preview" button opens this tab with a draft) ---
// staff.js writes localStorage["previewDraft"] = JSON.stringify(draft) before
// opening this tab. The draft has the same shape as /api/content, so we can
// render it directly and skip the live poll for this tab.
function loadPreview(){
  try{
    const raw = localStorage.getItem("previewDraft");
    if(!raw) return false;
    const draft = JSON.parse(raw);
    renderContent(draft);
    showPreviewBanner();
    return true;
  }catch(e){ return false; }
}

function showPreviewBanner(){
  let banner = document.createElement("div");
  banner.id = "preview-banner";
  banner.style.cssText = [
    "position:fixed","top:12px","left:50%","transform:translateX(-50%)",
    "z-index:9999","background:#1e1e1e","color:#fff",
    "padding:6px 10px 6px 12px","border-radius:18px","font:600 13px/1 system-ui,sans-serif",
    "box-shadow:0 2px 12px rgba(0,0,0,.4)","display:flex","align-items:center","gap:10px"
  ].join(";");
  banner.textContent = "Preview — not yet published";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = "✕ exit preview";
  btn.style.cssText = [
    "border:0","background:rgba(255,255,255,.15)","color:#fff",
    "padding:3px 8px","border-radius:12px","font:600 11px/1 system-ui,sans-serif",
    "cursor:pointer"
  ].join(";");
  btn.addEventListener("click", ()=>{
    try{ localStorage.removeItem("previewDraft"); }catch(e){}
    location.reload();
  });
  banner.appendChild(btn);
  document.body.appendChild(banner);
}

// staff status overlay: Ctrl+Shift+S
document.addEventListener("keydown", (e)=>{
  if(e.ctrlKey && e.shiftKey && e.key.toLowerCase()==="s"){
    e.preventDefault(); $("status").classList.toggle("hidden");
    loadStatus();
  }
});
async function loadStatus(){
  const el = $("status");
  try{
    const st = await get("/api/health");
    el.innerHTML = `
      <div style="font-weight:700;font-size:16px;margin-bottom:4px">${esc(st.boardName)}</div>
      <div>Published v${st.publishedVersion} · ${st.publishedAt||""}</div>
      <div style="margin-top:6px">Weather: ${st.weather.ok?(st.weather.stale?"⚠️ stale":"✅"):"❌"} · Calendar: ${st.calendar.ok?(st.calendar.stale?"⚠️ stale":"✅"):"❌"}</div>
      <div>Uptime: ${esc(st.uptime)}</div>
    `;
  }catch(err){ el.textContent = "status: log in on /staff to see feed details"; }
}

setInterval(clock, 1000); clock();
// Boot: if a preview draft is staged in localStorage, render it and skip the
// live content poll for this tab. Weather/calendar are independent feeds and
// stay live alongside the draft; the clock keeps running. When no preview
// draft is present, behavior is exactly as before.
(async () => {
  if(loadPreview()){
    // Draft content already rendered; keep weather/calendar live.
    try{ renderWeather(await get("/api/weather")); }catch(e){}
    try{ renderCalendar(await get("/api/calendar")); }catch(e){}
    setInterval(async()=>{ try{renderWeather(await get("/api/weather"))}catch(e){} }, 300000);
    setInterval(async()=>{ try{renderCalendar(await get("/api/calendar"))}catch(e){} }, 300000);
  } else {
    refreshAll();
    setInterval(refreshAll, 30000);     // content every 30s
    setInterval(async()=>{ try{renderWeather(await get("/api/weather"))}catch(e){} }, 300000);
    setInterval(async()=>{ try{renderCalendar(await get("/api/calendar"))}catch(e){} }, 300000);
  }
})();
