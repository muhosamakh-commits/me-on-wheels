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
.login .err{color:#ff6db4;text-align:center;font-size:14px;min-height:20px}
"""
R('<style>\n.top{', '<style>' + login_css + '.top{')
logo_svg = re.search(r'<div class="brand">(<svg.*?</svg>)', s, re.S).group(1)
login_html = f'''<div class="login" id="login" hidden><form id="fLogin" autocomplete="on">
  <div class="lg-logo">{logo_svg}</div>
  <h1>Me on Wheels</h1>
  <p>Sign in with the email and password your owner gave you.</p>
  <label>Email<input type="email" id="lEmail" autocomplete="username" required></label>
  <label>Password<input type="password" id="lPw" autocomplete="current-password" required></label>
  <button class="go" type="submit" id="lGo">Sign in</button>
  <div class="err" id="lErr"></div>
</form></div>
'''
R('<header class="top">', login_html + '<header class="top">')

# account card in Drivers tab
R('''  <div id="drvList" style="display:grid;gap:8px"></div>''',
  '''  <div id="drvList" style="display:grid;gap:8px"></div>
  <div class="card" style="display:grid;gap:10px;margin-top:10px"><h2 style="font-size:18px">Account</h2><p class="sub" style="margin:0" id="who">Not signed in</p><button id="logout">Sign out</button></div>''')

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
R("""function listenDrivers(){db.doc('meta/drivers').onSnapshot(s=>{const v=s.exists?s.data():null;drivers=(v&&Array.isArray(v.list))?v.list.slice():[];if(!s.metadata.fromCache)drvReady=true;renderDrivers()},()=>{})}""",
  """let unsubDrv=null;function listenDrivers(){if(unsubDrv)unsubDrv();unsubDrv=FB.listenDrivers(l=>{drivers=l;drvReady=true;renderDrivers()},()=>{})}""")

# ---- files: Android share sheet instead of Claude downloads
bridge = r"""
const AB=window.AndroidBridge;
function b64(buf){const u=new Uint8Array(buf);let s='';for(let i=0;i<u.length;i+=0x8000)s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(s)}
const dl={save:async({filename,data})=>{if(!AB)throw {code:'unavailable'};const mime=filename.endsWith('.pdf')?'application/pdf':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';AB.shareFile(filename,b64(data),mime);return{status:'saved'}}};
const clip=t=>{if(AB){AB.copy(t);return Promise.resolve()}return navigator.clipboard.writeText(t)};
"""
R("// ---------- Share", bridge + "// ---------- Share")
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
  if(db){live=true;listenDrivers()}else{drivers=local.drivers||[];renderDrivers();setStatus('This phone only')}
  ready=true;listenMonth();listenDay();
  try{dl=C&&C.use?await C.use('downloads'):null}catch(e){dl=null}
  $('#xl').hidden=!dl;$('#mPdf').hidden=!dl;$('#pdfNote').hidden=!dl;if(!dl)$('.acts').style.gridTemplateColumns='1fr';
})();""",
  """(()=>{const C=window.FB_CONFIG;
  $('#xl').hidden=!AB;$('#mPdf').hidden=!AB;$('#pdfNote').hidden=!AB;if(!AB)$('.acts').style.gridTemplateColumns='1fr';
  window.addEventListener('fberror',e=>{const c=e.detail&&e.detail.code||'';toast(c.includes('permission')?'No permission. Sign in again.':'Could not sync: '+c)});
  if(!C||!window.FB){drivers=local.drivers||[];renderDrivers();setStatus('This phone only');ready=true;listenMonth();listenDay();return}
  FB.init(C);live=true;
  const errTxt=c=>/invalid-credential|wrong-password|user-not-found|invalid-email/.test(c)?'Wrong email or password':/network/.test(c)?'No internet. Connect and try again.':/too-many/.test(c)?'Too many tries. Wait a minute.':'Could not sign in ('+c+')';
  $('#fLogin').onsubmit=async e=>{e.preventDefault();$('#lErr').textContent='';$('#lGo').disabled=true;$('#lGo').textContent='Signing in…';
    try{await FB.login($('#lEmail').value.trim(),$('#lPw').value)}catch(err){$('#lErr').textContent=errTxt(err&&err.code||'')}
    $('#lGo').disabled=false;$('#lGo').textContent='Sign in'};
  $('#logout').onclick=async()=>{const b=$('#logout');if(b.dataset.armed!=='1'){b.dataset.armed='1';b.textContent='Tap again to sign out';return}b.dataset.armed='';b.textContent='Sign out';await FB.logout()};
  let started=false;
  FB.onUser(u=>{$('#login').hidden=!!u;$('#who').textContent=u?'Signed in as '+u.email:'Not signed in';
    if(u){LS.set('taxi-email',u.email);setStatus('Connecting…');ready=true;listenDrivers();listenMonth();listenDay();started=true}
    else{ready=false;$('#lEmail').value=LS.get('taxi-email','');if(started){if(unsub)unsub();if(unsubDay)unsubDay();if(unsubDrv)unsubDrv();days={};dayDoc=null;render();renderToday()}}});
})();""")

# Android back button: close the form, then go back to Today, then leave the app
R("(()=>{const C=window.FB_CONFIG;", "window.onAndroidBack=()=>{if(!$('#ov').hidden){closeSheet();return '1'}if($('#today').hidden&&$('#login').hidden){showTab('today');return '1'}return ''};\n(()=>{const C=window.FB_CONFIG;")

# config + firebase bundle before the main script
R('<script>\n{\nconst $=', '<script>window.FB_CONFIG=' + cfg + ';</script>\n<script src="lib/fb.js"></script>\n<script>\n{\nconst $=')

open(os.path.join(HERE, 'assets', 'index.html'), 'w', encoding='utf-8').write(s)
print('ok', len(s))
