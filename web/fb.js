import { initializeApp, deleteApp } from 'firebase/app';
import { getAuth, signInWithEmailAndPassword, createUserWithEmailAndPassword, signOut, onAuthStateChanged } from 'firebase/auth';
import {
  initializeFirestore, persistentLocalCache, persistentSingleTabManager,
  doc, collection, query, where, onSnapshot, setDoc, updateDoc, deleteDoc, getDoc, deleteField
} from 'firebase/firestore';

// Data layout
//   meta/owner          {uid, email}             written by the owner; owner email is fixed in firestore.rules
//   meta/drivers        {list:[names]}           owner edits
//   meta/vehicles       {list:[...]}             everyone signed in (odometer updates)
//   users/{email}       {role:'driver', name}    owner gives a driver a login
//   days/{date}__{uid}  {date, uid, e:{id:entry}} one doc per person per day
//   days/{date}         older shared docs (owner only)

let cfg = null, auth = null, db = null, me = null;
const docOf = {};           // entry id -> doc id it lives in
const lc = s => String(s || '').trim().toLowerCase();
const fail = e => window.dispatchEvent(new CustomEvent('fberror', { detail: e }));
const LSget = (k, d) => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } };
const LSset = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };

function merge(snapDocs, keep) {
  const o = {};
  snapDocs.forEach(d => {
    const v = d.data();
    if (!v || !v.date || (keep && !keep(v.date))) return;
    const e = v.e || {};
    for (const id in e) docOf[id] = d.id;
    const t = o[v.date] || (o[v.date] = { date: v.date, e: {} });
    Object.assign(t.e, e);
  });
  return o;
}

async function resolveRole(u) {
  const email = lc(u.email);
  try {
    // Only the owner email written in the Firebase rules is allowed to write meta/owner.
    const own = await getDoc(doc(db, 'meta', 'owner'));
    if (own.exists() && lc(own.data().email) === email) return { role: 'owner' };
    const tryOwner = setDoc(doc(db, 'meta', 'owner'), { uid: u.uid, email });
    const ok = await Promise.race([tryOwner.then(() => true, () => false), new Promise(r => setTimeout(() => r(null), 10000))]);
    if (ok) return { role: 'owner' };
    const us = await getDoc(doc(db, 'users', email));
    if (us.exists() && us.data().role === 'owner') return { role: 'owner' };
    if (us.exists() && us.data().role === 'driver') return { role: 'driver', name: us.data().name || '' };
    if (ok === null) throw new Error('timeout');
    return { role: 'none' };
  } catch (e) {
    // offline on first start: use the last known role for this account
    const c = LSget('mow-role', null);
    if (c && c.uid === u.uid) return { role: c.role, name: c.name };
    return { role: 'offline' };
  }
}

window.FB = {
  init(config) {
    cfg = config;
    const app = initializeApp(config);
    auth = getAuth(app);
    try {
      db = initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentSingleTabManager() }) });
    } catch (e) {
      db = initializeFirestore(app, {});
    }
  },
  onUser(cb) {
    return onAuthStateChanged(auth, async u => {
      if (!u) { me = null; cb(null); return; }
      const r = await resolveRole(u);
      me = { email: u.email, uid: u.uid, role: r.role, name: r.name || '' };
      if (r.role === 'owner' || r.role === 'driver') LSset('mow-role', { uid: u.uid, role: r.role, name: me.name });
      cb(me);
    });
  },
  async recheck() { const u = auth.currentUser; if (!u) return null; const r = await resolveRole(u); me = { email: u.email, uid: u.uid, role: r.role, name: r.name || '' }; return me; },
  async claimOwner() {
    const u = auth.currentUser;
    await setDoc(doc(db, 'meta', 'owner'), { uid: u.uid, email: lc(u.email) });
  },
  login(email, pw) { return signInWithEmailAndPassword(auth, email, pw); },
  logout() { return signOut(auth); },

  // ---- days
  listenMonth(a, b, next, err) {
    const owner = me && me.role === 'owner';
    const q = owner
      ? query(collection(db, 'days'), where('date', '>=', a), where('date', '<=', b))
      : query(collection(db, 'days'), where('uid', '==', me.uid));
    return onSnapshot(q, { includeMetadataChanges: true }, s => {
      next(merge(s.docs, owner ? null : d => d >= a && d <= b), { fromCache: s.metadata.fromCache, pending: s.metadata.hasPendingWrites });
    }, err);
  },
  listenDay(date, next, err) {
    const q = me && me.role === 'owner'
      ? query(collection(db, 'days'), where('date', '==', date))
      : query(collection(db, 'days'), where('uid', '==', me.uid), where('date', '==', date));
    return onSnapshot(q, s => { const o = merge(s.docs); next(o[date] || null); }, err);
  },
  patchDay(date, obj) {
    const mine = date + '__' + me.uid;
    const sets = {}, dels = {};
    for (const k in obj) {
      const target = docOf[k] && docOf[k].startsWith(date) ? docOf[k] : mine;
      if (obj[k] === null) { if (docOf[k]) (dels[docOf[k]] = dels[docOf[k]] || {})['e.' + k] = deleteField(); }
      else { (sets[target] = sets[target] || {})[k] = obj[k]; docOf[k] = target; }
    }
    const w = [];
    for (const id in sets) {
      const data = { date, e: sets[id] };
      if (id === mine) data.uid = me.uid;
      w.push(setDoc(doc(db, 'days', id), data, { merge: true }));
    }
    for (const id in dels) w.push(updateDoc(doc(db, 'days', id), dels[id]));
    // Writes are queued on the phone when offline; don't make the screen wait for the server.
    Promise.all(w).catch(fail);
  },

  // ---- team
  listenDrivers(next, err) {
    return onSnapshot(doc(db, 'meta', 'drivers'), d => { const v = d.exists() ? d.data() : null; next(v && Array.isArray(v.list) ? v.list.slice() : []); }, err);
  },
  saveDrivers(list) { setDoc(doc(db, 'meta', 'drivers'), { list }).catch(fail); },
  listenVehicles(next, err) {
    return onSnapshot(doc(db, 'meta', 'vehicles'), d => { const v = d.exists() ? d.data() : null; next(v && Array.isArray(v.list) ? v.list.filter(x => x && x.reg) : []); }, err);
  },
  listenPerms(next, err) {
    return onSnapshot(doc(db, 'meta', 'perms'), d => next(d.exists() ? d.data() : {}), err);
  },
  savePerms(v) { setDoc(doc(db, 'meta', 'perms'), v).catch(fail); },
  listenTargets(next, err) {
    return onSnapshot(doc(db, 'meta', 'targets'), d => { const v = d.exists() ? d.data() : null; next((v && v.t) || {}); }, err);
  },
  saveTargets(t) { setDoc(doc(db, 'meta', 'targets'), { t }).catch(fail); },
  saveVehicles(list) { setDoc(doc(db, 'meta', 'vehicles'), { list }).catch(fail); },

  // ---- driver logins (owner only)
  listenLogins(next, err) {
    return onSnapshot(collection(db, 'users'), s => next(s.docs.map(d => ({ email: d.id, ...d.data() }))), err);
  },
  async addLogin(email, pw, name, role) {
    email = lc(email);
    // A second Firebase app makes the account without signing the owner out.
    const tmp = initializeApp(cfg, 'mk' + Date.now());
    try {
      const a2 = getAuth(tmp);
      try { await createUserWithEmailAndPassword(a2, email, pw); }
      catch (e) { if (!(e && e.code === 'auth/email-already-in-use')) throw e; }
      await signOut(a2).catch(() => {});
    } finally { deleteApp(tmp).catch(() => {}); }
    await setDoc(doc(db, 'users', email), { role: role === 'owner' ? 'owner' : 'driver', name: name || email });
  },
  removeLogin(email) { return deleteDoc(doc(db, 'users', lc(email))); }
};
