"use strict";
const $ = (id) => document.getElementById(id);
let token = null, draft = null, images = [];

const esc = s => (s||"").replace(/[&<>"]/g, m=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[m]));
async function api(path, opts={}){
  const headers={"Content-Type":"application/json",...(opts.headers||{})};
  if(token) headers["Authorization"]="Bearer "+token;
  const r=await fetch(path,{...opts,headers});
  const j=await r.json().catch(()=>({}));
  if(!r.ok) throw j;
  return j;
}

async function deleteImage(name){
  if(!name || !name.startsWith("uploads/")) return; // bundled defaults not deletable
  if(!confirm(`Delete this uploaded image? It will be removed from all pickers.${nameIsSelected(name) ? " It is currently in use — that selection will be cleared." : ""}`)) return;
  try{
    await api("/api/image?name=" + encodeURIComponent(name), {method:"DELETE"});
    clearSelectionOf(name);
    await Promise.all([renderHeroPicker(), renderBgPicker(), ...draft.highlights.map((_,i)=>renderHlPicker(i))]);
    showMsg("Image deleted. Remember to publish.", true);
  }catch(e){ showMsg("Could not delete image: " + (e.error||""), false); }
}
function nameIsSelected(name){
  if (draft.heroImage === name) return true;
  if (draft.backgroundImage === name) return true;
  return draft.highlights.some(h => h.image === name);
}
function clearSelectionOf(name){
  if (draft.heroImage === name) draft.heroImage = "";
  if (draft.backgroundImage === name) draft.backgroundImage = "";
  draft.highlights.forEach(h => { if (h.image === name) h.image = ""; });
}

function showMsg(text, ok=true){ const m=$("msg"); m.textContent=text; m.className="msg "+(ok?"ok":"bad"); m.classList.remove("hidden"); setTimeout(()=>m.classList.add("hidden"),5000); }
function bindInput(id, path){ const el=$(id); el.value = path.split(".").reduce((o,k)=>o[k], draft) ?? ""; el.addEventListener("change", ()=>{ setPath(draft, path, el.value); }); }
function setPath(o, path, val){ const ks=path.split("."); for(let i=0;i<ks.length-1;i++) o=o[ks[i]]; o[ks[ks.length-1]]=val; }
function bindCheck(id, path){ const el=$(id); el.checked = !!path.split(".").reduce((o,k)=>o[k], draft); el.addEventListener("change", ()=>setPath(draft, path, el.checked)); }

function loadEditor(content){
  draft = JSON.parse(JSON.stringify(content));
  bindInput("welcome-headline","welcome.headline");
  bindInput("welcome-subheadline","welcome.subheadline");
  bindInput("dining-title","dining.title");
  bindInput("dining-featureName","dining.featureName");
  bindInput("dining-featureDesc","dining.featureDesc");
  bindInput("dining-featureDescLong","dining.featureDescLong");
  bindInput("dining-featurePrice","dining.featurePrice");
  bindInput("dining-hours","dining.hours");
  bindInput("menuQr-url","menuQr.url");
  bindInput("menuQr-label","menuQr.label");
  bindInput("menuQr-subtitle","menuQr.subtitle");
  bindCheck("menuQr-show","menuQr.show");
  bindInput("wifi-ssid","wifi.ssid");
  bindInput("wifi-password","wifi.password");
  const sec=$("wifi-security"); sec.value=draft.wifi.security; sec.addEventListener("change",()=>{draft.wifi.security=sec.value; renderWifiPreview();});
  bindCheck("wifi-show","wifi.show");
  $("wifi-ssid").addEventListener("input", renderWifiPreview);
  $("wifi-password").addEventListener("input", renderWifiPreview);
  renderWifiPreview();
  // notices
  $("notices").innerHTML = draft.notices.map((n,i)=>`
    <div class="notice"><label>Notice ${i+1}<input id="notice-${i}" type="text" value="${esc(n.text)}"></label>
    <label class="check"><input id="notice-${i}-show" type="checkbox" ${n.show?"checked":""}> Show this on the lobby screen</label></div>`).join("");
  draft.notices.forEach((n,i)=>{ $("notice-"+i).addEventListener("input",e=>draft.notices[i].text=e.target.value); $("notice-"+i+"-show").addEventListener("change",e=>draft.notices[i].show=e.target.checked); });
  // highlights
  $("highlights").innerHTML = draft.highlights.map((h,i)=>`
    <div class="highlight">
      <label>Title<input id="hl-${i}-title" type="text" value="${esc(h.title)}"></label>
      <label>Short text<input id="hl-${i}-text" type="text" value="${esc(h.text)}"></label>
      <div id="hl-${i}-picker" class="img-picker"></div>
      <label class="upload">Upload image<input id="hl-${i}-upload" type="file" accept="image/*"></label>
      <label class="check"><input id="hl-${i}-show" type="checkbox" ${h.show?"checked":""}> Show on the lobby screen</label>
    </div>`).join("");
  draft.highlights.forEach((h,i)=>{ $("hl-"+i+"-title").addEventListener("input",e=>draft.highlights[i].title=e.target.value); $("hl-"+i+"-text").addEventListener("input",e=>draft.highlights[i].text=e.target.value); $("hl-"+i+"-show").addEventListener("change",e=>draft.highlights[i].show=e.target.checked); });
  draft.highlights.forEach((h,i)=>{
    renderHlPicker(i);
    $("hl-"+i+"-upload").addEventListener("change", (e)=>uploadHlImage(e, i));
  });
  // emergency
  bindCheck("emergency-on","emergency.on");
  bindInput("emergency-text","emergency.text");
  // section toggles
  const labels={welcome:"Welcome",weather:"Weather",calendar:"Calendar",dining:"Restaurant feature",highlights:"Local highlights",guestInfo:"Guest information",qr:"QR codes"};
  $("section-toggles").innerHTML = Object.keys(draft.sections).map(k=>
    `<label class="check"><input id="sec-${k}" type="checkbox" ${draft.sections[k]?"checked":""}> Show ${labels[k]} on the lobby screen</label>`).join("");
  Object.keys(draft.sections).forEach(k=>$("sec-"+k).addEventListener("change",e=>draft.sections[k]=e.target.checked));
  // rotation
  const rs=$("rotationSeconds"); rs.value=draft.rotationSeconds; $("rotationVal").textContent=draft.rotationSeconds+"s";
  rs.addEventListener("input",()=>{draft.rotationSeconds=parseInt(rs.value,10);$("rotationVal").textContent=rs.value+"s";});
  // hero picker
  renderHeroPicker();
  $("hero-upload").addEventListener("change", uploadHero);
  // background
  renderBgPicker();
  $("bg-upload").addEventListener("change", uploadBg);
  // Appearance: migrate legacy background colour into theme.colors.bg, bind theme/colours/size
  if (!draft.theme || !draft.theme.colors) draft.theme = {name:"coastal", colors:{}};
  if (!draft.theme.colors.bg) draft.theme.colors.bg = draft.backgroundColor || THEMES.coastal.bg;
  if (!draft.theme.name || !THEMES[draft.theme.name]) draft.theme.name = "coastal";
  if (!draft.size) draft.size = "M";
  // fill any missing slots from the current theme bundle
  EDITABLE_SLOTS.forEach(k => { if (!draft.theme.colors[k]) draft.theme.colors[k] = THEMES[draft.theme.name][k]; });
  $("theme-name").value = draft.theme.name;
  $("size-select").value = draft.size;
  renderThemeColors();
  $("theme-name").addEventListener("change", () => {
    draft.theme.name = $("theme-name").value;
    EDITABLE_SLOTS.forEach(k => draft.theme.colors[k] = THEMES[draft.theme.name][k]);
    draft.backgroundColor = draft.theme.colors.bg;
    renderThemeColors();
  });
  $("size-select").addEventListener("change", () => { draft.size = $("size-select").value; });
  $("theme-reset").addEventListener("click", () => {
    EDITABLE_SLOTS.forEach(k => draft.theme.colors[k] = THEMES[draft.theme.name][k]);
    draft.backgroundColor = draft.theme.colors.bg;
    renderThemeColors();
  });
  // Calendar highlight + pinned; Weather alignment
  if (!draft.calendar) draft.calendar = {highlightToday: true, pinned: []};
  if (!draft.calendar.pinned) draft.calendar.pinned = [];
  if (typeof draft.calendar.highlightToday !== "boolean") draft.calendar.highlightToday = true;
  if (!draft.weather) draft.weather = {align: "left"};
  $("cal-highlight").checked = draft.calendar.highlightToday;
  $("cal-highlight").addEventListener("change", e => draft.calendar.highlightToday = e.target.checked);
  $("weather-align").value = draft.weather.align || "left";
  $("weather-align").addEventListener("change", e => draft.weather.align = e.target.value);
  renderCalPinned();
}

function renderThemeColors(){
  const box = $("theme-colors");
  box.innerHTML = EDITABLE_SLOTS.map(k =>
    `<label>${SLOT_LABELS[k]}<input id="tc-${k}" type="color" value="${draft.theme.colors[k] || "#000000"}"></label>`).join("");
  EDITABLE_SLOTS.forEach(k => {
    $("tc-"+k).addEventListener("input", e => {
      draft.theme.colors[k] = e.target.value;
      if (k === "bg") draft.backgroundColor = e.target.value; // keep legacy field in sync
    });
  });
}

function renderCalPinned(){
  const box = $("cal-pinned");
  const items = draft.calendar.pinned;
  // keep empty slots available for new entries, capped at 8 total (schema max)
  while (items.length < 8 && items.filter(p => !p.text).length < 2) items.push({text:"", when:"", show:true, pinTop:true});
  box.innerHTML = items.map((p,i) => `
    <div class="notice">
      <label>Item ${i+1} text<input id="pin-${i}-text" type="text" value="${esc(p.text)}"></label>
      <label>When (free text, e.g. "Sat Aug 2, 8 PM")<input id="pin-${i}-when" type="text" value="${esc(p.when)}"></label>
      <label class="check"><input id="pin-${i}-show" type="checkbox" ${p.show?"checked":""}> Show on the board</label>
      <label class="check"><input id="pin-${i}-top" type="checkbox" ${p.pinTop?"checked":""}> Pin to the top</label>
    </div>`).join("");
  items.forEach((p,i) => {
    $("pin-"+i+"-text").addEventListener("input", e => items[i].text = e.target.value);
    $("pin-"+i+"-when").addEventListener("input", e => items[i].when = e.target.value);
    $("pin-"+i+"-show").addEventListener("change", e => items[i].show = e.target.checked);
    $("pin-"+i+"-top").addEventListener("change", e => items[i].pinTop = e.target.checked);
  });
}

function makeQr(text, size){ const qr=qrcode(0,"M"); qr.addData(text); qr.make(); const cells=qr.getModuleCount(); const cell=Math.max(4,Math.floor(size/cells)); const c=document.createElement("canvas"); c.width=c.height=cells*cell; const ctx=c.getContext("2d"); ctx.fillStyle="#fff"; ctx.fillRect(0,0,c.width,c.height); ctx.fillStyle="#000"; for(let r=0;r<cells;r++)for(let cc=0;cc<cells;cc++)if(qr.isDark(r,cc))ctx.fillRect(cc*cell,r*cell,cell,cell); return c; }
function renderWifiPreview(){ const w=draft.wifi; const box=$("wifi-preview"); box.innerHTML=""; if(w.ssid) box.appendChild(makeQr(wifiString(w),160)); }
function wifiString(w){ const sec=(w.security||"WPA").toUpperCase(); const t= sec==="NONE"?"nopass":"WPA"; const esc2=s=>s.replace(/([;,\":\\])/g,"\\$1"); if(t==="nopass") return `WIFI:T:nopass;S:${esc2(w.ssid||"")};;`; return `WIFI:T:WPA;S:${esc2(w.ssid||"")};P:${esc2(w.password||"")};;`; }

async function renderHeroPicker(){
  const box = $("hero-picker");
  const current = draft.heroImage || "";
  let html = `<span class="help">${current ? "Currently: " + esc(current) : "No hero image selected"}</span>`;
  try{
    const images = await api("/api/images");
    const all = [...images.bundled, ...images.uploads];
    all.forEach(name => {
      const selected = name === current ? "selected" : "";
      const del = name.startsWith("uploads/") ? `<span class="del" data-del="${esc(name)}" title="Delete">✕</span>` : "";
      html += `<div class="img-cell"><img src="/images/${esc(name)}" class="${selected}" data-name="${esc(name)}" alt="">${del}</div>`;
    });
  }catch(e){ html += `<span class="help">Could not load images</span>`; }
  html += `<div class="img-none${current ? "" : " selected"}" data-name="" style="width:88px;height:88px;display:flex;align-items:center;justify-content:center;border:2px dashed var(--oat);border-radius:8px;cursor:pointer;font-size:12px;color:var(--muted)">None</div>`;
  box.innerHTML = html;
  box.querySelectorAll("img").forEach(img => img.addEventListener("click", ()=>{
    draft.heroImage = img.dataset.name;
    renderHeroPicker();
  }));
  const noneBtn = box.querySelector(".img-none");
  if(noneBtn) noneBtn.addEventListener("click", ()=>{ draft.heroImage = ""; renderHeroPicker(); });
  box.querySelectorAll(".del").forEach(d => d.addEventListener("click", e => { e.stopPropagation(); deleteImage(d.dataset.del); }));
}

async function renderBgPicker(){
  const box = $("bg-picker");
  const current = draft.backgroundImage || "";
  let html = `<span class="help">${current ? "Currently: " + esc(current) : "No background image selected"}</span>`;
  try{
    const images = await api("/api/images");
    const all = [...images.bundled, ...images.uploads];
    all.forEach(name => {
      const selected = name === current ? "selected" : "";
      const del = name.startsWith("uploads/") ? `<span class="del" data-del="${esc(name)}" title="Delete">✕</span>` : "";
      html += `<div class="img-cell"><img src="/images/${esc(name)}" class="${selected}" data-name="${esc(name)}" alt="">${del}</div>`;
    });
  }catch(e){ html += `<span class="help">Could not load images</span>`; }
  html += `<div class="img-none${current ? "" : " selected"}" data-name="" style="width:88px;height:88px;display:flex;align-items:center;justify-content:center;border:2px dashed var(--oat);border-radius:8px;cursor:pointer;font-size:12px;color:var(--muted)">None</div>`;
  box.innerHTML = html;
  box.querySelectorAll("img").forEach(img => img.addEventListener("click", () => {
    draft.backgroundImage = img.dataset.name;
    renderBgPicker();
  }));
  const noneBtn = box.querySelector(".img-none");
  if(noneBtn) noneBtn.addEventListener("click", ()=>{ draft.backgroundImage = ""; renderBgPicker(); });
  box.querySelectorAll(".del").forEach(d => d.addEventListener("click", e => { e.stopPropagation(); deleteImage(d.dataset.del); }));
}

async function uploadHero(e){
  const file=e.target.files[0]; if(!file) return;
  const fd=new FormData(); fd.append("file", file);
  const r=await fetch("/api/image",{method:"POST",headers:{Authorization:"Bearer "+token},body:fd});
  const j=await r.json(); if(!r.ok){ showMsg("Upload failed: "+(j.error||""), false); return; }
  draft.heroImage=j.path.replace("uploads/","uploads/");
  await renderHeroPicker(); showMsg("Image uploaded. Remember to publish.");
}

async function uploadBg(e){
  const file = e.target.files[0]; if(!file) return;
  const fd = new FormData(); fd.append("file", file);
  const r = await fetch("/api/image", {method:"POST", headers:{Authorization:"Bearer "+token}, body:fd});
  const j = await r.json(); if(!r.ok){ showMsg("Upload failed: "+(j.error||""), false); return; }
  draft.backgroundImage = j.path;
  renderBgPicker(); showMsg("Background image uploaded. Remember to publish.");
}

async function renderHlPicker(idx){
  const box = $("hl-"+idx+"-picker");
  const current = draft.highlights[idx].image || "";
  let html = `<span class="help">${current ? "Currently: " + esc(current) : "No image"}</span>`;
  try{
    const images = await api("/api/images");
    const all = [...images.bundled, ...images.uploads];
    all.forEach(name => {
      const selected = name === current ? "selected" : "";
      const del = name.startsWith("uploads/") ? `<span class="del" data-del="${esc(name)}" title="Delete">✕</span>` : "";
      html += `<div class="img-cell"><img src="/images/${esc(name)}" class="${selected}" data-name="${esc(name)}" alt="">${del}</div>`;
    });
  }catch(e){ html += `<span class="help">Could not load images</span>`; }
  html += `<div class="img-none${current ? "" : " selected"}" data-name="" style="width:60px;height:60px;display:flex;align-items:center;justify-content:center;border:2px dashed var(--oat);border-radius:8px;cursor:pointer;font-size:11px;color:var(--muted)">None</div>`;
  box.innerHTML = html;
  box.querySelectorAll("img").forEach(img => img.addEventListener("click", ()=>{
    draft.highlights[idx].image = img.dataset.name;
    renderHlPicker(idx);
  }));
  const noneBtn = box.querySelector(".img-none");
  if(noneBtn) noneBtn.addEventListener("click", ()=>{ draft.highlights[idx].image = ""; renderHlPicker(idx); });
  box.querySelectorAll(".del").forEach(d => d.addEventListener("click", e => { e.stopPropagation(); deleteImage(d.dataset.del); }));
}

async function uploadHlImage(e, idx){
  const file = e.target.files[0]; if(!file) return;
  const fd = new FormData(); fd.append("file", file);
  const r = await fetch("/api/image", {method:"POST", headers:{Authorization:"Bearer "+token}, body:fd});
  const j = await r.json(); if(!r.ok){ showMsg("Upload failed: "+(j.error||""), false); return; }
  draft.highlights[idx].image = j.path;
  renderHlPicker(idx); showMsg("Image uploaded. Remember to publish.", true);
}

// login
$("login-btn").addEventListener("click", async()=>{
  try{ const j=await api("/api/login",{method:"POST",body:JSON.stringify({password:$("pw").value})}); token=j.token; }
  catch(e){ $("login-err").textContent="Wrong password. Please try again."; $("login-err").classList.remove("hidden"); return; }
  $("login").classList.add("hidden"); $("editor").classList.remove("hidden");
  const content=await api("/api/content"); loadEditor(content); loadSettings();
});

async function loadSettings(){
  try{
    const cfg = await api("/api/config");
    $("settings-boardName").value = cfg.board_name || "Open Lobby Board";
    $("settings-icsUrl").value = cfg.ics_url || "";
    $("settings-calTz").value = cfg.cal_tz || "America/Halifax";
    $("settings-lat").value = (cfg.weather_lat !== undefined && cfg.weather_lat !== null && !isNaN(cfg.weather_lat)) ? cfg.weather_lat : 46.10;
    $("settings-lon").value = (cfg.weather_lon !== undefined && cfg.weather_lon !== null && !isNaN(cfg.weather_lon)) ? cfg.weather_lon : -60.75;
  }catch(e){ showMsg("Could not load settings", false); }
}

$("btn-save-settings").addEventListener("click", async()=>{
  try{
    await api("/api/config", {
      method: "POST",
      body: JSON.stringify({
        token,
        board_name: $("settings-boardName").value,
        ics_url: $("settings-icsUrl").value,
        cal_tz: $("settings-calTz").value,
        weather_lat: parseFloat($("settings-lat").value),
        weather_lon: parseFloat($("settings-lon").value)
      })
    });
    showMsg("Settings saved. Live feeds will update shortly.", true);
  }catch(e){ showMsg("Could not save settings: " + (e.error || ""), false); }
});
$("pw").addEventListener("keydown", e=>{ if(e.key==="Enter") $("login-btn").click(); });

// actions
$("btn-draft").addEventListener("click", async()=>{ try{ await api("/api/draft",{method:"POST",body:JSON.stringify({token,content:draft})}); showMsg("Draft saved. Not yet on the lobby screen.", true);}catch(e){ showMsg("Could not save draft: "+(e.error||""), false);} });
$("btn-preview").addEventListener("click", ()=>{ localStorage.setItem("previewDraft", JSON.stringify(draft)); window.open("/","_blank"); });
$("btn-publish").addEventListener("click", async()=>{
  if(!confirm("This will replace what's on the lobby screen. Continue?")) return;
  try{ await api("/api/draft",{method:"POST",body:JSON.stringify({token,content:draft})}); await api("/api/publish",{method:"POST",body:JSON.stringify({token})}); showMsg("Published! The lobby screen will update shortly.", true);}catch(e){ showMsg("Publish failed: "+((e.problems||e.error||"").toString()), false);} });
$("btn-restore").addEventListener("click", async()=>{ if(!confirm("Restore the previous version? This replaces what's on the lobby screen.")) return; try{ await api("/api/restore",{method:"POST",body:JSON.stringify({token})}); showMsg("Restored the last published version.", true); loadEditor(await api("/api/content"));}catch(e){ showMsg("Restore failed.", false);} });
$("btn-cancel").addEventListener("click", async()=>{ if(confirm("Discard your changes and reload the current content?")) loadEditor(await api("/api/content")); });
