import { initializeApp } from 'firebase/app';
import { getAuth, signInWithEmailAndPassword, signOut, onAuthStateChanged } from 'firebase/auth';
import { initializeFirestore, persistentLocalCache, persistentSingleTabManager, doc, collection, query, where, onSnapshot, setDoc, updateDoc, deleteField } from 'firebase/firestore';

let auth = null, db = null;

window.FB = {
  init(config) {
    const app = initializeApp(config);
    auth = getAuth(app);
    try {
      db = initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentSingleTabManager() }) });
    } catch (e) {
      db = initializeFirestore(app, {});
    }
  },
  onUser(cb) { return onAuthStateChanged(auth, u => cb(u ? { email: u.email, uid: u.uid } : null)); },
  login(email, pw) { return signInWithEmailAndPassword(auth, email, pw); },
  logout() { return signOut(auth); },
  listenMonth(a, b, next, err) {
    const q = query(collection(db, 'days'), where('date', '>=', a), where('date', '<=', b));
    return onSnapshot(q, { includeMetadataChanges: true }, s => {
      const o = {};
      s.docs.forEach(d => { const v = d.data(); if (v && v.date) o[v.date] = v; });
      next(o, { fromCache: s.metadata.fromCache, pending: s.metadata.hasPendingWrites });
    }, err);
  },
  listenDay(date, next, err) {
    return onSnapshot(doc(db, 'days', date), d => next(d.exists() ? d.data() : null), err);
  },
  async patchDay(date, obj) {
    const ref = doc(db, 'days', date);
    const adds = {}, dels = {};
    let hasDel = false;
    for (const k in obj) { if (obj[k] === null) { dels['e.' + k] = deleteField(); hasDel = true; } else adds[k] = obj[k]; }
    const w = [];
    if (Object.keys(adds).length) w.push(setDoc(ref, { date, e: adds }, { merge: true }));
    if (hasDel) w.push(updateDoc(ref, dels).catch(() => {}));
    // Writes are queued locally when offline; don't block the UI waiting for the server.
    Promise.all(w).catch(e => window.dispatchEvent(new CustomEvent('fberror', { detail: e })));
  },
  listenDrivers(next, err) {
    return onSnapshot(doc(db, 'meta', 'drivers'), d => { const v = d.exists() ? d.data() : null; next(v && Array.isArray(v.list) ? v.list.slice() : []); }, err);
  },
  saveDrivers(list) {
    setDoc(doc(db, 'meta', 'drivers'), { list }).catch(e => window.dispatchEvent(new CustomEvent('fberror', { detail: e })));
  }
};
