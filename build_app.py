"""Turn the Claude artifact page (taxi/index.html) into the Android app page (apk/assets/index.html).

Swaps Claude storage for Firebase, Claude downloads for the Android share bridge,
CDN libraries for bundled ones, and adds a login screen.
Usage: python3 build_app.py [config.json]
"""
import json, re, sys

import os
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'web-artifact-index.html'), encoding='utf-8').read()
cfg = 'null'
if len(sys.argv) > 1:
    cfg = json.dumps(json.load(open(sys.argv[1])))

s = src

def R(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:80])
    s = s.replace(a, b)

# Android webview: no Claude search meta needed, keep everything else in <head>.
s = re.sub(r'<meta name="claude:search"[^>]*>\n', '', s)

# ---- login + account UI
login_css = """
.login{position:fixed;inset:0;z-index:40;background:#0a0a0a;color:#fff;display:flex;align-items:center;justify-content:center;padding:24px}
.login form{width:100%;max-width:380px;display:grid;gap:14px}
.login .lg-logo{width:96px;height:96px;margin:0 auto}
.login h1{color:var(--em);text-align:center;font-size:32px}
.login p{text-align:center;color:#bbb;margin:0;font-size:14px}
.login label{color:#ccc}
.login input{background:#161616;color:#fff;border-color:#333}
body[data-role=driver] [data-rmdrv],body[data-role=driver] [data-rmveh],body[data-role=driver] [data-edveh],body[data-role=driver] #fDrv,body[data-role=driver] #fVehAdd,body[data-role=driver] details.more,body[data-role=driver] #wDue,body[data-role=driver] #wOdo,body[data-role=driver] .tgt,body[data-role=driver] .own,body[data-role=driver] #drvSec,body[data-role=driver] #vehSec,body[data-role=driver] #pumpSec,body[data-role=driver] #placeSec,body[data-role=driver] #oilSec,body[data-role=driver] #kp .f,body[data-role=driver] #kp .h{display:none!important}
body[data-role=driver] #kp .r{grid-column:1/-1}
body:not([data-role=owner]) #loginSec,body:not([data-role=owner]) #permSec{display:none!important}
.pm{display:grid;gap:6px}.pm>span{font-size:14px;font-weight:600}
.seg{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:6px}.seg button{min-height:40px;padding:4px;font-size:14px;background:var(--card);border:1.5px solid var(--ln)}
.seg button[aria-pressed=true]{background:var(--em);border-color:var(--em);color:#0a0a0a}
body.noexp [data-new=fuel]{display:none!important}body.noexp .quick{grid-template-columns:1fr}
body.nomoney #tSum>div:nth-child(2){display:none}body.nomoney #tSum>div:first-child{grid-column:1/-1}body.nomoney #tSum .hand>b{display:none}
body.nocar .shift .sw{display:none}body.nocar #shift{pointer-events:none}
#sheet.ro .amt,#sheet.ro #sRide,#sheet.ro #sExp,#sheet.ro #sExtra,#sheet.ro .two,#sheet.ro label{pointer-events:none;opacity:.55}
body[data-role=driver] #drivers>:not(.acct){display:none!important}
.splash{position:fixed;inset:0;z-index:60;background:#0a0a0a;display:flex;align-items:center;justify-content:center;transition:opacity .35s}
.splash.out{opacity:0;pointer-events:none}
.sp-in{display:grid;justify-items:center;gap:10px;animation:spUp .6s ease-out both}
.sp-logo svg{width:132px;height:132px;border-radius:30px;outline:3px solid #c6f432;outline-offset:4px}
.splash h1{color:#c6f432;font-size:34px;margin-top:10px}
.splash p{color:#a3a69c;margin:0;font-size:14px;letter-spacing:.5px}
.splash .sp-t1{color:#fff;font-size:16px;font-weight:600;margin-top:-2px}
.sp-bar{width:120px;height:4px;border-radius:2px;background:#222;overflow:hidden;margin-top:14px}
.sp-bar i{display:block;width:40%;height:100%;background:#c6f432;border-radius:2px;animation:spBar 1s ease-in-out infinite}
@keyframes spUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@keyframes spBar{0%{transform:translateX(-100%)}100%{transform:translateX(260%)}}
.spin{display:inline-block;width:16px;height:16px;border:2.5px solid rgba(10,10,10,.25);border-top-color:#0a0a0a;border-radius:50%;margin-right:8px;vertical-align:-3px;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
#lGo.busy{opacity:1;cursor:wait}
.login .err{color:#ff6db4;text-align:center;font-size:14px;min-height:20px}
"""
R('<style>\n.top{', '<style>' + login_css + '.top{')
logo_svg = re.search(r'<div class="brand">(<svg.*?</svg>)', s, re.S).group(1)
login_html = f'''<div class="splash" id="splash"><div class="sp-in"><div class="sp-logo">{logo_svg}</div><h1>Me on Wheels</h1><p class="sp-t1">Track your day</p><div class="sp-bar"><i></i></div></div></div>
<div class="login" id="login" hidden><form id="fLogin" autocomplete="on">
  <div class="lg-logo">{logo_svg}</div>
  <h1>Me on Wheels</h1>
  <p>Sign in with the email and password your owner gave you.</p>
  <label>Email<input type="email" id="lEmail" autocomplete="username" required></label>
  <label>Password<input type="password" id="lPw" autocomplete="current-password" required></label>
  <button class="go" type="submit" id="lGo">Sign in</button>
  <div class="err" id="lErr"></div>
</form><div id="roleBox" hidden style="width:100%;max-width:380px;display:grid;gap:14px;text-align:center">
  <div class="lg-logo">{logo_svg}</div>
  <h1 style="color:var(--em);font-size:28px" id="rbTitle"></h1>
  <p id="rbText"></p>
  <button class="go" id="rbClaim" hidden>Yes, I'm the owner</button>
  <button id="rbAgain">Check again</button>
  <button id="rbOut" style="background:none;color:#bbb">Sign out</button>
</div></div>
'''
R('<header class="top">', login_html + '<header class="top">')

# account card in Drivers tab
R('''  <div id="drvList" style="display:grid;gap:8px"></div>''',
  '''  <div id="drvList" style="display:grid;gap:8px"></div>
  <div class="card acct" style="display:grid;gap:10px;margin-top:10px"><h2 style="font-size:18px">Account</h2><p class="sub" style="margin:0" id="who">Not signed in</p><button id="logout">Sign out</button></div>
  <div class="card" id="loginSec" style="display:grid;gap:10px"><h2 style="font-size:18px">App logins</h2>
    <p class="sub" style="margin:0">Make a login for anyone who uses the app. Drivers only see and add their own rides and expenses. Owners see and manage everything.</p>
    <form id="fLog" style="display:grid;gap:8px" autocomplete="off">
      <div class="src" id="lgRole"><button type="button" data-r="driver" aria-pressed="true">Driver</button><button type="button" data-r="owner" aria-pressed="false">Owner</button></div>
      <label id="wLgDrv"><span>Driver <span class="req">✱</span></span><select id="lgDrv"></select></label>
      <label id="wLgName" hidden>Name<input id="lgName" maxlength="40" placeholder="e.g. Ahmed (partner)"></label>
      <label>Email<input type="email" id="lgEmail" placeholder="driver@gmail.com" autocomplete="off"></label>
      <label>Password (6+ letters)<input id="lgPw" autocomplete="off" placeholder="Make one up and tell the driver"></label>
      <button class="go" type="submit" id="lgGo">Make login</button>
    </form>
    <div id="lgList" style="display:grid;gap:8px"></div></div>
  <div class="card" id="permSec" style="display:grid;gap:12px"><h2 style="font-size:18px">Driver permissions</h2>
    <label>Settings for<select id="pmWho"></select></label>
    <p class="sub" id="pmNote" style="margin:-4px 0 0"></p>
    <div class="pm"><span>Delete own entries</span><div class="seg" data-pk="del"><button type="button" data-pv="off">Off</button><button type="button" data-pv="day">Same day</button><button type="button" data-pv="hour">1 hour</button></div></div>
    <div class="pm"><span>Edit own entries</span><div class="seg" data-pk="edit"><button type="button" data-pv="1">On</button><button type="button" data-pv="0">Off</button></div></div>
    <div class="pm"><span>Add for past days</span><div class="seg" data-pk="past"><button type="button" data-pv="1">On</button><button type="button" data-pv="0">Off</button></div></div>
    <div class="pm"><span>Add expenses</span><div class="seg" data-pk="exp"><button type="button" data-pv="1">On</button><button type="button" data-pv="0">Off</button></div></div>
    <div class="pm"><span>See own expenses and saving</span><div class="seg" data-pk="money"><button type="button" data-pv="1">On</button><button type="button" data-pv="0">Off</button></div></div>
    <div class="pm"><span>Switch car</span><div class="seg" data-pk="car"><button type="button" data-pv="1">On</button><button type="button" data-pv="0">Off</button></div></div>
    <button type="button" id="pmReset" hidden>Use All drivers settings</button>
  </div>''')

# ---- driver report: only their own numbers, no owner sections
R('<div class="filters"><label>Vehicle', '<div class="filters own"><label>Vehicle')
R('<div class="card" style="display:grid;gap:10px"><h2 style="font-size:18px">Share this month</h2>', '<div class="card own" style="display:grid;gap:10px"><h2 style="font-size:18px">Share this month</h2>')
R('<div class="acts"><button class="go" id="xl"', '<div class="acts own"><button class="go" id="xl"')
R('<div class="card"><h2 style="font-size:18px;margin-bottom:8px">Where expenses went</h2>', '<div class="card own"><h2 style="font-size:18px;margin-bottom:8px">Where expenses went</h2>')
R('<div class="card"><h2 style="font-size:18px;margin-bottom:8px">Day by day</h2>', '<div class="card own"><h2 style="font-size:18px;margin-bottom:8px">Day by day</h2>')
R('<div class="card"><h2 style="font-size:18px;margin-bottom:4px">Monthly table</h2>', '<div class="card own"><h2 style="font-size:18px;margin-bottom:4px">Monthly table</h2>')

# ---- storage layer: Firebase via window.FB (bundled in lib/fb.js)
R("""  return run(async()=>{const ref=db.doc('days/'+date);try{await ref.update({e:obj})}catch(err){if(err&&err.code==='invalid_argument'){const c={};for(const k in obj)if(obj[k])c[k]=obj[k];await ref.set({date,e:c})}else throw err}});""",
  """  FB.patchDay(date,obj);""")
R("""  await run(()=>db.doc('meta/drivers').set({list}));""", """  FB.saveDrivers(list);""")
R("""  unsub=db.collection('days').where('date','>=',month+'-01').where('date','<=',month+'-31').onSnapshot(s=>{
    const o={};s.docs.forEach(d=>{const v=d.data();if(v&&v.date)o[v.date]=v});days=o;
    if(!s.metadata.fromCache){clearTimeout(loadTimer);setStatus('Saved online')}render();
  },e=>{clearTimeout(loadTimer);setStatus('Could not load')});""",
  """  unsub=FB.listenMonth(month+'-01',month+'-31',(o,m)=>{days=o;
    if(!m.fromCache){clearTimeout(loadTimer);setStatus(m.pending?'Syncing…':'Synced')}else if(m.pending)setStatus('Offline · will sync');render();
  },e=>{clearTimeout(loadTimer);setStatus('Could not load')});""")
R("""  unsubDay=db.doc('days/'+day).onSnapshot(s=>{dayDoc=s.exists?s.data():null;renderToday()},()=>{});""",
  """  unsubDay=FB.listenDay(day,d=>{dayDoc=d;renderToday()},()=>{});""")
R("""  await run(()=>db.doc('meta/vehicles').set({list}));""", """  FB.saveVehicles(list);""")
R("""await run(()=>db.doc('meta/targets').set({t}))}""", """FB.saveTargets(t)}""")
s = re.sub(r"function listenTargets\(\)\{db\.doc\('meta/targets'\)[^\n]*", lambda m: "let unsubTgt=null;function listenTargets(){if(unsubTgt)unsubTgt();unsubTgt=FB.listenTargets(t=>{targets=t;tgtReady=true;renderDrivers();renderToday();render()},()=>{})}", s, count=1)
assert 'unsubTgt=FB.listenTargets' in s
s = re.sub(r"function listenVehicles\(\)\{db\.doc\('meta/vehicles'\)[^\n]*", lambda m: "let unsubVeh=null;function listenVehicles(){if(unsubVeh)unsubVeh();unsubVeh=FB.listenVehicles(l=>{vehicles=l;vehReady=true;renderDrivers()},()=>{})}", s, count=1)
assert 'unsubVeh=FB.listenVehicles' in s
R("""function listenDrivers(){db.doc('meta/drivers').onSnapshot(s=>{const v=s.exists?s.data():null;drivers=(v&&Array.isArray(v.list))?v.list.slice():[];if(!s.metadata.fromCache)drvReady=true;renderDrivers()},()=>{})}""",
  """let unsubDrv=null;function listenDrivers(){if(unsubDrv)unsubDrv();unsubDrv=FB.listenDrivers(l=>{drivers=window.ME&&ME.role==='driver'?[ME.name]:l;drvReady=true;renderDrivers();renderLogins();renderPerms()},()=>{})}""")

# ---- files: Android share sheet instead of Claude downloads
bridge = r"""
const AB=window.AndroidBridge;
function b64(buf){const u=new Uint8Array(buf);let s='';for(let i=0;i<u.length;i+=0x8000)s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(s)}
const dl={save:async({filename,data})=>{if(!AB)throw {code:'unavailable'};const mime=filename.endsWith('.pdf')?'application/pdf':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';AB.shareFile(filename,b64(data),mime);return{status:'saved'}}};
const clip=t=>{if(AB){AB.copy(t);return Promise.resolve()}return navigator.clipboard.writeText(t)};
"""
R("// ---------- Share", bridge + "// ---------- Share")
R("editing=x?{id:x.id,date}:null", "editing=x?{id:x.id,date,at:x.at}:null")
R("const x={id:editing?editing.id:uid(),type:", "const x={id:editing?editing.id:uid(),at:editing&&editing.at||Date.now(),type:")
logins_js = r"""
let logins=[],unsubLog=null,lgRole='driver';
const setLgRole=r=>{lgRole=r;$$('#lgRole button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.r===r));$('#wLgDrv').hidden=r!=='driver';$('#wLgName').hidden=r==='driver'};
$$('#lgRole button').forEach(b=>b.onclick=()=>setLgRole(b.dataset.r));
function listenLogins(){if(unsubLog)unsubLog();unsubLog=FB.listenLogins(l=>{logins=l;renderLogins()},()=>{})}
function renderLogins(){if(!$('#lgDrv'))return;const v=$('#lgDrv').value;$('#lgDrv').innerHTML='<option value="">Select driver…</option>'+drivers.map(n=>`<option value="${esc(n)}">${esc(n)}</option>`).join('');$('#lgDrv').value=drivers.includes(v)?v:(drivers.length===1?drivers[0]:'');
  $('#lgList').innerHTML=logins.length?logins.map(l=>`<div class="item" style="grid-template-columns:minmax(0,1fr) auto"><span class="tx"><b>${esc(l.name||'')} <span class="chip ${l.role==='owner'?'in':''}">${l.role==='owner'?'Owner':'Driver'}</span></b><small>${esc(l.email)}${l.role!=='owner'&&drivers.length&&!drivers.includes(l.name)?' · <span style="color:var(--pkt);font-weight:700">driver removed, tap Remove access</span>':''}</small></span><button data-rmlog="${esc(l.email)}" style="min-height:40px">Remove access</button></div>`).join(''):'<div class="empty">No driver logins yet</div>'}
$('#fLog').onsubmit=async e=>{e.preventDefault();const n=lgRole==='driver'?$('#lgDrv').value:$('#lgName').value.trim(),em=$('#lgEmail').value.trim(),pw=$('#lgPw').value;
  if(lgRole==='driver'&&!n)return toast('Select the driver');if(!/^\S+@\S+\.\S+$/.test(em))return toast('Enter a proper email');if(pw.length<6)return toast('Password needs 6 or more letters');
  const b=$('#lgGo');if(b.disabled)return;b.disabled=true;b.innerHTML='<span class="spin"></span>Making login…';
  try{await FB.addLogin(em,pw,n,lgRole);toast((lgRole==='owner'?'Owner':'Driver')+' login ready',em+' · '+pw);$('#lgEmail').value='';$('#lgPw').value='';$('#lgName').value=''}catch(err){const c=err&&err.code||'';toast(/weak-password/.test(c)?'Password too weak':/invalid-email/.test(c)?'Email not valid':/network/.test(c)?'No internet':'Could not make login ('+c+')')}
  b.disabled=false;b.textContent='Make login'};
$('#lgList').onclick=async e=>{const b=e.target.closest('[data-rmlog]');if(!b)return;if(b.dataset.armed!=='1'){b.dataset.armed='1';b.textContent='Sure?';return}try{await FB.removeLogin(b.dataset.rmlog);toast('Access removed')}catch(err){toast('Could not remove')}};
"""
perms_js = r"""
const PDEF={del:'off',edit:true,past:true,exp:true,money:true,car:true};
let perms={all:{},by:{}},pmWho='',unsubPerm=null;
const permOf=n=>({...PDEF,...(perms.all||{}),...((perms.by||{})[n]||{})});
const myPerm=()=>window.ME&&ME.role==='driver'?permOf(ME.name):null;
function applyPerms(){const p=myPerm(),b=document.body;b.classList.toggle('noexp',!!p&&!p.exp);b.classList.toggle('nomoney',!!p&&!p.money);b.classList.toggle('nocar',!!p&&!p.car);
  ['#bFuel','#bExp','#bLit','#bPump','#bCat'].forEach(i=>{const t=$(i)&&$(i).closest('.grp');if(t)t.hidden=!!p&&!p.exp})}
function listenPerms(){if(unsubPerm)unsubPerm();unsubPerm=FB.listenPerms(v=>{perms={all:v.all||{},by:v.by||{}};applyPerms();renderPerms();renderToday()},()=>{})}
function renderPerms(){if(!$('#pmWho'))return;const w=$('#pmWho');w.innerHTML='<option value="">All drivers</option>'+drivers.map(n=>`<option value="${esc(n)}">${esc(n)}</option>`).join('');if(pmWho&&!drivers.includes(pmWho))pmWho='';w.value=pmWho;
  const ov=pmWho&&(perms.by||{})[pmWho],p=pmWho?permOf(pmWho):{...PDEF,...(perms.all||{})};
  $$('#permSec .seg').forEach(g=>{const k=g.dataset.pk,v=p[k];g.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pv==='1'?v===true:b.dataset.pv==='0'?v===false:b.dataset.pv===v)))});
  $('#pmNote').textContent=pmWho?(ov?'Own settings for '+pmWho:'Same as All drivers. Change any switch to give '+pmWho+' own settings.'):'These apply to every driver unless a driver has own settings.';$('#pmReset').hidden=!ov}
$('#pmWho').onchange=e=>{pmWho=e.target.value;renderPerms()};
$('#permSec').addEventListener('click',e=>{const b=e.target.closest('.seg button');if(!b)return;const k=b.closest('.seg').dataset.pk,v=b.dataset.pv==='1'?true:b.dataset.pv==='0'?false:b.dataset.pv;
  const np={all:{...(perms.all||{})},by:{...(perms.by||{})}};if(pmWho)np.by[pmWho]={...permOf(pmWho),[k]:v};else np.all={...PDEF,...np.all,[k]:v};perms=np;renderPerms();FB.savePerms(np);toast('Saved for '+(pmWho||'all drivers'))});
$('#pmReset').onclick=()=>{const np={all:{...(perms.all||{})},by:{...(perms.by||{})}};delete np.by[pmWho];perms=np;renderPerms();FB.savePerms(np);toast(pmWho+' now uses All drivers settings')};
// enforce on the driver's phone (Firebase rules enforce delete, edit and past days too)
const _openSheet=openSheet;openSheet=function(type,x,date){_openSheet(type,x,date);const p=myPerm();$('#sheet').classList.remove('ro');$('#sGo').hidden=false;$('#sVeh').disabled=false;$('#sDate').removeAttribute('min');$('#sDate').removeAttribute('max');if(!p)return;
  const canDel=!!x&&(p.del==='day'?date===today():p.del==='hour'?(x.at?Date.now()-x.at<3600e3:date===today()):false);$('#sDel').hidden=!canDel;
  const ro=!!x&&!p.edit;$('#sheet').classList.toggle('ro',ro);$('#sGo').hidden=ro;if(ro)$('#sTitle').textContent=(canDel?'View or delete ':'View ')+(type==='ride'?'ride':'expense');
  if(!p.past)$('#sDate').min=$('#sDate').max=today();$('#sVeh').disabled=!p.car};
const _saveSheet=saveSheet;saveSheet=function(again){const p=myPerm();if(p){if(!p.past&&$('#sDate').value!==today())return toast('Only today can be added');if(!p.exp&&sType==='fuel'&&!editing)return toast('Expenses are added by the owner')}return _saveSheet(again)};
{const _bg=$('#bGo').onclick;$('#bGo').onclick=e=>{const p=myPerm();if(p&&!p.past&&$('#bDate').value!==today())return toast('Only today can be added');return _bg(e)}}
"""
R("// ---------- Tabs", logins_js + perms_js + "// ---------- Tabs")
# removing a driver also removes their app login
R("""b.textContent='Sure?';return}const l=drivers.slice();l.splice(+b.dataset.rmdrv,1);try{await saveDrivers(l)}catch(err){toast(errMsg(err))}};""",
  """b.textContent=logins.some(x=>x.role!=='owner'&&x.name===drivers[+b.dataset.rmdrv])?'Remove + login?':'Sure?';return}const l=drivers.slice(),gone=l.splice(+b.dataset.rmdrv,1)[0];try{await saveDrivers(l);const lg=logins.filter(x=>x.role!=='owner'&&x.name===gone);for(const x of lg)await FB.removeLogin(x.email);toast(gone+' removed'+(lg.length?' · app login blocked':''))}catch(err){toast(errMsg(err))}};""")
R("let db=null,dl=null,live=false,", "let db=null,live=false,")
R("$('#copy').onclick=async()=>{try{await navigator.clipboard.writeText(", "$('#copy').onclick=async()=>{try{await clip(")
R("async function copyText(t){try{await navigator.clipboard.writeText(t);", "async function copyText(t){try{await clip(t);")
s = s.replace("toast('Excel saved')", "toast('Choose where to send the Excel file')")
R("toast('PDF saved. Share it from your files.');", "toast('Choose WhatsApp, email or Files');")
R('PDF saves to your phone. Then share it from Files or Downloads to WhatsApp or email.', 'PDF opens the share menu: pick WhatsApp, Gmail, Drive or Files.')

# ---- bundled libraries instead of CDN
s = s.replace("https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js", "lib/xlsx.full.min.js")
s = s.replace("https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js", "lib/jspdf.umd.min.js")
s = s.replace("https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js", "lib/jspdf.plugin.autotable.min.js")
# PDF logo: favicon data URL draws onto canvas fine in WebView; keep.

# ---- start-up: sign-in gate
R("""(async()=>{const C=window.claude;
  try{db=C&&C.use?await C.use('db'):null}catch(e){db=null}
  if(db){live=true;listenDrivers();listenVehicles();listenTargets()}else{drivers=local.drivers||[];vehicles=local.vehicles||[];targets=local.targets||{};renderDrivers();setStatus('This phone only')}
  ready=true;listenMonth();listenDay();
  try{dl=C&&C.use?await C.use('downloads'):null}catch(e){dl=null}
  $('#xl').hidden=!dl;$('#mPdf').hidden=!dl;$('#pdfNote').hidden=!dl;if(!dl)$('.acts').style.gridTemplateColumns='1fr';
})();""",
  """(()=>{const C=window.FB_CONFIG;
  $('#xl').hidden=!AB;$('#mPdf').hidden=!AB;$('#pdfNote').hidden=!AB;if(!AB)$('.acts').style.gridTemplateColumns='1fr';
  window.addEventListener('fberror',e=>{const c=e.detail&&e.detail.code||'';toast(c.includes('permission')?'Not allowed for your account':'Could not sync: '+c)});
  if(!C||!window.FB){setTimeout(()=>{const sp=$('#splash');if(sp)sp.remove()},1200);drivers=local.drivers||[];vehicles=local.vehicles||[];renderDrivers();setStatus('This phone only');ready=true;listenMonth();listenDay();return}
  FB.init(C);live=true;
  const errTxt=c=>/invalid-credential|wrong-password|user-not-found|invalid-email/.test(c)?'Wrong email or password':/network/.test(c)?'No internet. Connect and try again.':/too-many/.test(c)?'Too many tries. Wait a minute.':'Could not sign in ('+c+')';
  const lgReset=()=>{const b=$('#lGo');b.disabled=false;b.classList.remove('busy');b.textContent='Sign in';['#lEmail','#lPw'].forEach(i=>$(i).disabled=false)};
  $('#fLogin').onsubmit=async e=>{e.preventDefault();const b=$('#lGo');if(b.disabled)return;$('#lErr').textContent='';b.disabled=true;b.classList.add('busy');b.innerHTML='<span class="spin"></span>Signing in…';['#lEmail','#lPw'].forEach(i=>$(i).disabled=true);
    try{await FB.login($('#lEmail').value.trim(),$('#lPw').value);b.innerHTML='<span class="spin"></span>Opening your account…'}catch(err){$('#lErr').textContent=errTxt(err&&err.code||'');lgReset()}};
  $('#logout').onclick=async()=>{const b=$('#logout');if(b.dataset.armed!=='1'){b.dataset.armed='1';b.textContent='Tap again to sign out';return}b.dataset.armed='';b.textContent='Sign out';await FB.logout()};
  $('#rbOut').onclick=()=>FB.logout();
  let started=false;
  const stop=()=>{ready=false;if(!started)return;[unsub,unsubDay,unsubDrv,unsubVeh,unsubLog,unsubTgt,unsubPerm].forEach(f=>{if(f)f()});unsub=unsubDay=unsubDrv=unsubVeh=unsubLog=unsubTgt=unsubPerm=null;days={};dayDoc=null;render();renderToday();started=false};
  const RB={unclaimed:['Set up owner','No owner is set up yet. Are you the owner of this taxi business? The owner sees every driver, car and report.'],none:['No access yet','This account is not linked to a driver. Ask the owner to give you a login in the Team tab, then tap Check again.'],offline:['No internet','Connect to the internet once to finish signing in.']};
  const t0=Date.now();const hideSplash=()=>{const sp=$('#splash');if(!sp||sp.classList.contains('out'))return;setTimeout(()=>{sp.classList.add('out');setTimeout(()=>sp.remove(),400)},Math.max(0,1200-(Date.now()-t0)))};setTimeout(hideSplash,8000);
  function apply(u){window.ME=u;hideSplash();const ok=!!u&&(u.role==='owner'||u.role==='driver');
    document.body.dataset.role=ok?u.role:'';$('[data-tab=drivers]').lastChild.textContent=ok&&u.role==='driver'?'Account':'Team';$('#login').hidden=ok;$('#fLogin').hidden=!!u;$('#roleBox').hidden=!u||ok;
    if(u&&!ok){$('#rbTitle').textContent=RB[u.role][0];$('#rbText').textContent=RB[u.role][1];$('#rbClaim').hidden=u.role!=='unclaimed'}
    $('#who').textContent=u?'Signed in as '+u.email+(ok?' · '+(u.role==='owner'?'Owner':'Driver: '+u.name):''):'Not signed in';
    stop();
    if(ok){LS.set('taxi-email',u.email);if(u.role==='driver'){drivers=[u.name];shift.driver=u.name;LS.set('taxi-shift',shift);LS.set('taxi-drv',u.name)}setStatus('Connecting…');ready=true;listenDrivers();listenVehicles();listenTargets();listenPerms();listenMonth();listenDay();if(u.role==='owner')listenLogins();started=true}
    else if(!u){lgReset();$('#lEmail').value=LS.get('taxi-email','')}
    else lgReset()}
  $('#rbClaim').onclick=async()=>{const b=$('#rbClaim');if(b.disabled)return;b.disabled=true;b.textContent='Setting up…';let err=null;try{await FB.claimOwner()}catch(e){err=e}
    let u=null;try{u=await FB.recheck()}catch(e){}b.disabled=false;b.textContent="Yes, I'm the owner";
    if(u&&u.role==='owner'){toast('You are the owner');apply(u);return}
    if(err)toast(u&&u.role!=='unclaimed'?'Another account is already the owner':'Could not set owner: '+(err.code||err.message||err));if(u)apply(u)};
  $('#rbAgain').onclick=async()=>apply(await FB.recheck());
  FB.onUser(apply);
})();""")

# Android back button: close the form, then go back to Today, then leave the app
R("(()=>{const C=window.FB_CONFIG;", "window.onAndroidBack=()=>{if(!$('#ov').hidden){closeSheet();return '1'}if($('#today').hidden&&$('#login').hidden){showTab('today');return '1'}return ''};\n(()=>{const C=window.FB_CONFIG;")

# config + firebase bundle before the main script
R('<script>\n{\nconst $=', '<script>window.FB_CONFIG=' + cfg + ';</script>\n<script src="lib/fb.js"></script>\n<script>\n{\nconst $=')

open(os.path.join(HERE, 'assets', 'index.html'), 'w', encoding='utf-8').write(s)
print('ok', len(s))
