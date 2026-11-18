/* Skyline ERP V8 - offline-first layer (works with the existing UI, no change to its logic)
 *  - Reads  : last good server data is cached in IndexedDB; used when the server cannot be reached.
 *  - Writes : save / delete made while offline are queued (with an idempotency id) and replayed in order when the server is back.
 *  - Login  : this device remembers a salted hash of the last successful login so the same user can open the app offline.
 *  - TV     : a TV user can be remembered on that TV (auto sign-in, keeps showing cached slides offline).
 *  - Shell  : /sw.js caches the app files so the page itself opens with no internet (HTTPS or localhost).
 */
(() => {
  'use strict';
  if (location.protocol === 'file:' || !window.indexedDB) return;
  const NF = window.fetch.bind(window);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const J = (o, code = 200) => new Response(JSON.stringify(o), { status: code, headers: { 'Content-Type': 'application/json', 'X-Skyline-Offline': '1' } });

  /* ---------- tiny IndexedDB key/value store ---------- */
  let _db;
  const idb = () => _db || (_db = new Promise((res, rej) => {
    const q = indexedDB.open('skyline_offline', 1);
    q.onupgradeneeded = () => q.result.createObjectStore('kv');
    q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error);
  }));
  const kv = {
    async get(k) { try { const d = await idb(); return await new Promise(r => { const q = d.transaction('kv').objectStore('kv').get(k); q.onsuccess = () => r(q.result); q.onerror = () => r(undefined); }); } catch (e) { return undefined; } },
    async set(k, v) { try { const d = await idb(); await new Promise(r => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').put(v, k); t.oncomplete = r; t.onerror = r; }); } catch (e) { } },
    async del(k) { try { const d = await idb(); await new Promise(r => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').delete(k); t.oncomplete = r; t.onerror = r; }); } catch (e) { } }
  };

  /* ---------- state ---------- */
  let Q = [], FAILED = [], MAP = {}, SEQ = 0, who = '', lastTok = '', offTok = false, needLogin = false, online = navigator.onLine, busy = false, lastLogin = null, offFails = 0, offLock = 0;
  const persist = () => Promise.all([kv.set('queue', Q), kv.set('failed', FAILED), kv.set('seq', SEQ)]);
  const ready = (async () => {
    Q = (await kv.get('queue')) || []; FAILED = (await kv.get('failed')) || []; SEQ = (await kv.get('seq')) || 0; who = (await kv.get('who')) || '';
  })();
  const CACHEABLE = new Set(['/api/all', '/api/tv', '/api/slides', '/api/me', '/api/users', '/api/pubdepts', '/api/need2fa']);
  const ck = p => 'c:' + (p === '/api/pubdepts' || p === '/api/need2fa' ? '' : who) + ':' + p;
  const clone = o => JSON.parse(JSON.stringify(o));
  const now = () => { const d = new Date(), z = n => String(n).padStart(2, '0'); return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()) + ' ' + z(d.getHours()) + ':' + z(d.getMinutes()); };

  /* ---------- password hash for offline unlock ---------- */
  function sha256(str) {
    const K = [], H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
    for (let n = 2, c = 0; c < 64; n++) { let p = true; for (let i = 2; i * i <= n; i++) if (n % i == 0) { p = false; break; } if (p) { K[c++] = (Math.pow(n, 1 / 3) % 1) * 4294967296 | 0; } }
    const b = Array.from(new TextEncoder().encode(str)), l = b.length * 8; b.push(0x80); while (b.length % 64 != 56) b.push(0);
    for (let i = 7; i >= 0; i--) b.push(i > 3 ? 0 : (l >>> (i * 8)) & 255);
    const R = (x, n) => (x >>> n) | (x << (32 - n));
    for (let o = 0; o < b.length; o += 64) {
      const w = []; for (let i = 0; i < 16; i++) w[i] = (b[o + 4 * i] << 24) | (b[o + 4 * i + 1] << 16) | (b[o + 4 * i + 2] << 8) | b[o + 4 * i + 3];
      for (let i = 16; i < 64; i++) { const s0 = R(w[i - 15], 7) ^ R(w[i - 15], 18) ^ (w[i - 15] >>> 3), s1 = R(w[i - 2], 17) ^ R(w[i - 2], 19) ^ (w[i - 2] >>> 10); w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0; }
      let [a, bb, c, d, e, f, g, h] = H;
      for (let i = 0; i < 64; i++) { const S1 = R(e, 6) ^ R(e, 11) ^ R(e, 25), ch = (e & f) ^ (~e & g), t1 = (h + S1 + ch + K[i] + w[i]) | 0, S0 = R(a, 2) ^ R(a, 13) ^ R(a, 22), mj = (a & bb) ^ (a & c) ^ (bb & c), t2 = (S0 + mj) | 0; h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = bb; bb = a; a = (t1 + t2) | 0; }
      H[0] = (H[0] + a) | 0; H[1] = (H[1] + bb) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0; H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
    }
    return H.map(x => (x >>> 0).toString(16).padStart(8, '0')).join('');
  }
  async function hashPw(pw, salt, v) {
    if (v === 'p') {
      if (!(window.crypto && crypto.subtle)) return null;
      const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveBits']);
      const bits = await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: new TextEncoder().encode(salt), iterations: 200000 }, k, 256);
      return Array.from(new Uint8Array(bits)).map(x => x.toString(16).padStart(2, '0')).join('');
    }
    let h = salt + '|' + pw; for (let i = 0; i < 4000; i++) h = sha256(h + salt); return h;
  }
  async function rememberLogin(uid, pw) {
    const salt = Array.from(crypto.getRandomValues(new Uint8Array(12))).map(x => x.toString(16).padStart(2, '0')).join('');
    const v = (window.crypto && crypto.subtle) ? 'p' : 's';
    await kv.set('cred:' + uid, { v, salt, h: await hashPw(pw, salt, v) });
  }
  async function checkLogin(uid, pw) {
    const c = await kv.get('cred:' + uid); if (!c) return false;
    const h = await hashPw(pw, c.salt, c.v); return !!h && h === c.h;
  }

  /* ---------- network helpers ---------- */
  async function net(url, init, ms = 15000) {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), ms);
    try { const r = await NF(url, Object.assign({}, init, { signal: ac.signal })); if (r.status >= 502 && r.status <= 504) throw new Error('gateway'); online = true; return r; }
    catch (e) { if (online) { online = false; ui(); } throw e; } finally { clearTimeout(t); }
  }
  async function probe() {
    try { const r = await NF('/api/ping?_=' + Date.now(), { cache: 'no-store', signal: AbortSignal.timeout ? AbortSignal.timeout(5000) : undefined }); if (r.ok) { const was = online; online = true; if (!was || Q.length) onBack(); ui(); return true; } } catch (e) { }
    online = false; ui(); return false;
  }

  /* ---------- overlay of queued changes on cached data ---------- */
  function overlay(all) {
    if (!all || !all.d || !Q.length) return all;
    const d = all.d;
    for (const op of Q) {
      if (op.op === 'save') {
        const id = op.body.id || op.tmp;
        let found = null, fm = null;
        for (const m in d) { const i = d[m].findIndex(r => r.id == id); if (i >= 0) { found = i; fm = m; break; } }
        if (found !== null) { const old = d[fm][found]; d[fm][found] = Object.assign({}, op.body.data, { id: old.id, _t: old._t, _dept: old._dept, _by: old._by, _pending: 1 }); }
        else if (op.tmp) { (d[op.body.m] = d[op.body.m] || []).unshift(Object.assign({}, op.body.data, { id: op.tmp, _t: op.at || now(), _by: who, _pending: 1 })); }
      } else if (op.op === 'del') { for (const m in d) d[m] = d[m].filter(r => r.id != op.body.id); }
    }
    return all;
  }
  async function cachedGet(p, extra) {
    const c = await kv.get(ck(p));
    if (c === undefined) return J({ e: 'Offline: this device has no saved data yet. Connect once to load it.' }, 503);
    let o = clone(c); if (p === '/api/all') o = overlay(o);
    return J(o, 200);
  }

  /* ---------- queueing ---------- */
  const newCid = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now() + '-' + Math.random().toString(16).slice(2));
  function enqueue(op, body, cid0) {
    const cid = cid0 || newCid();
    let tmp = 0;
    if (op === 'save') {
      if (body.id && body.id < 0) {                                  // editing a record that only exists offline: merge into its queued create
        const c = Q.find(x => x.tmp == body.id); if (c) { c.body.data = body.data; persist(); ui(); return { id: body.id, queued: 1 }; }
      }
      if (!body.id) { tmp = -(++SEQ); }
    } else if (op === 'del' && body.id < 0) {                         // deleting a record that never reached the server: just drop it
      Q = Q.filter(x => x.tmp != body.id && !(x.op === 'save' && x.body.id == body.id)); persist(); ui(); return { queued: 1 };
    }
    Q.push({ cid, op, body: clone(body), tmp, at: now() });
    persist(); ui();
    return op === 'save' ? { id: body.id || tmp, queued: 1 } : { queued: 1 };
  }
  const fixIds = () => { for (const op of Q) { if (op.body.id && MAP[op.body.id]) op.body.id = MAP[op.body.id]; } };
  async function flush() {
    if (busy || !Q.length) return; if (!lastTok || offTok) { needLogin = !!Q.length; ui(); return; }
    busy = true;
    try {
      while (Q.length) {
        fixIds(); const op = Q[0];
        if (op.body.id && op.body.id < 0) { FAILED.push(Object.assign({}, op, { err: 'The record it belongs to was never saved' })); Q.shift(); await persist(); continue; }
        const body = Object.assign({}, op.body, { _cid: op.cid });
        let r; try { r = await net('/api/' + op.op + '?tok=' + encodeURIComponent(lastTok), { method: 'POST', body: JSON.stringify(body) }); } catch (e) { break; }
        if (r.status === 401) { needLogin = true; break; }
        let j = {}; try { j = await r.json(); } catch (e) { }
        if (r.ok && !j.e) { if (op.op === 'save' && op.tmp && j.id) MAP[op.tmp] = j.id; Q.shift(); await persist(); }
        else { FAILED.push(Object.assign({}, op, { err: j.e || ('HTTP ' + r.status) })); Q.shift(); await persist(); }
      }
    } finally { busy = false; ui(); }
    if (!Q.length) refreshPage();
  }
  async function refreshPage() {
    try {
      if (typeof load !== 'function' || !lastTok || offTok) return;
      await load();
      const m = document.getElementById('modal'); const open = m && m.innerHTML.trim() !== '' && getComputedStyle(m).display !== 'none';
      if (!open && typeof go === 'function' && typeof cur !== 'undefined' && !document.getElementById('login')) go(cur);
    } catch (e) { }
  }
  function onBack() {
    if (offTok) { ui(); if (rememberedTV) setTimeout(() => location.reload(), 2500); return; }
    flush();
  }

  /* ---------- the fetch wrapper ---------- */
  window.fetch = async function (input, init) {
    let url; try { url = new URL(typeof input === 'string' ? input : input.url, location.href); } catch (e) { return NF(input, init); }
    if (url.origin !== location.origin || !url.pathname.startsWith('/api/')) return NF(input, init);
    await ready;
    const p = url.pathname, method = ((init && init.method) || (typeof input !== 'string' && input.method) || 'GET').toUpperCase();
    const tk = url.searchParams.get('tok') || '';
    if (tk && !tk.startsWith('offline-')) lastTok = tk;
    offTok = tk.startsWith('offline-');
    let body = {}; try { if (init && typeof init.body === 'string') body = JSON.parse(init.body || '{}'); } catch (e) { }

    /* sign-in */
    if (p === '/api/login' || p === '/api/ulogin') {
      const uid = p === '/api/login' ? 'owner' : String(body.i || '').trim().toLowerCase();
      try {
        const r = await net(url.href, init, 12000);
        if (r.ok) {
          const j = await r.clone().json().catch(() => ({}));
          who = uid; await kv.set('who', who); lastLogin = { i: String(body.i || '').trim().toLowerCase(), p: body.p || '', own: p === '/api/login' };
          await rememberLogin(uid, body.p || ''); lastTok = j.t || lastTok; offTok = false; needLogin = false;
          if (Q.length) setTimeout(flush, 600);
        }
        return r;
      } catch (e) {
        if (Date.now() < offLock) return J({ e: 'locked' }, 429);
        const n2 = await kv.get(ck('/api/need2fa'));
        if (p === '/api/login' && n2 && n2.on) { toast('Owner sign-in with an authentication code needs an internet connection.'); return J({ e: 'Offline: 2-step code needed' }, 503); }
        if (await checkLogin(uid, body.p || '')) { who = uid; offFails = 0; await kv.set('who', who); offTok = true; toast('Offline mode: working from saved data. Changes will sync when the server is reachable.'); setTimeout(probe, 1500); return J({ t: 'offline-' + Math.random().toString(16).slice(2) }); }
        if (++offFails >= 5) { offFails = 0; offLock = Date.now() + 60000; }
        const had = await kv.get('cred:' + uid);
        toast(had ? 'Wrong password (offline check).' : 'No connection to the server, and this device has not signed in as this user before.');
        return J({ e: had ? 'Incorrect' : 'Offline' }, had ? 401 : 503);
      }
    }

    /* offline session: never hit the network with a fake token */
    if (offTok) {
      if (method === 'GET' && CACHEABLE.has(p)) return cachedGet(p);
      if (p === '/api/save' && method === 'POST') { return J(enqueue('save', body)); }
      if (p === '/api/del' && method === 'POST') { return J(enqueue('del', body)); }
      if (p === '/api/logout') { await afterLogout(); return J({}); }
      return J({ e: 'This action needs a connection to the server.' }, 503);
    }

    /* cached reads */
    if (method === 'GET' && CACHEABLE.has(p)) {
      if (p === '/api/all' && Q.length && online && lastTok) await Promise.race([flush(), sleep(8000)]);
      try {
        const r = await net(url.href, init);
        if (r.ok) {
          let j = await r.clone().json().catch(() => null);
          if (j && !j.e) {
            if (p === '/api/me' && j.uid) { who = j.uid; await kv.set('who', who); if (j.role === 'tv' && lastLogin && !lastLogin.own) { await kv.set('tvcred', { i: lastLogin.i, p: lastLogin.p }); rememberedTV = true; } }
            await kv.set(ck(p), j);
            if (p === '/api/all' && Q.length) return J(overlay(clone(j)));
          }
        }
        return r;
      } catch (e) { return cachedGet(p); }
    }

    /* writes */
    if (method === 'POST' && (p === '/api/save' || p === '/api/del')) {
      if (Q.length || (body.id && body.id < 0)) { const o = enqueue(p === '/api/save' ? 'save' : 'del', body); setTimeout(flush, 50); return J(o); }
      const cid = newCid();
      try {
        return await net(url.href, Object.assign({}, init, { body: JSON.stringify(Object.assign({}, body, { _cid: cid })) }));
      } catch (e) {
        // the server may have saved it before the link dropped: queue it with the SAME id so the server ignores a duplicate
        return J(enqueue(p === '/api/save' ? 'save' : 'del', body, cid));
      }
    }
    if (p === '/api/up' && /[?&]r=-/.test(url.search)) return J({ e: 'Save the record online first, then attach files.' }, 503);
    if (p === '/api/logout') { try { await net(url.href, init, 5000); } catch (e) { } await afterLogout(); return J({}); }
    if (p === '/api/mypw' || p === '/api/pw') { try { const r = await net(url.href, init); if (r.ok) await kv.del('cred:' + who); return r; } catch (e) { return J({ e: 'This action needs a connection to the server.' }, 503); } }
    try { return await net(url.href, init); } catch (e) { return J({ e: 'This action needs a connection to the server.' }, 503); }
  };

  async function afterLogout() {
    const keep = Q.length;
    const d = await idb(); const keys = await new Promise(r => { const q = d.transaction('kv').objectStore('kv').getAllKeys(); q.onsuccess = () => r(q.result); q.onerror = () => r([]); });
    for (const k of keys) if (String(k).startsWith('c:') || k === 'who') await kv.del(k);
    who = ''; if (keep) toast(keep + ' unsynced change(s) are kept on this device. Sign in again when online to sync them.');
  }

  /* ---------- small status badge (bottom-left) ---------- */
  let rememberedTV = false, badge, panel;
  function toast(msg) {
    try { const t = document.createElement('div'); t.textContent = msg; t.style.cssText = 'position:fixed;left:50%;bottom:64px;transform:translateX(-50%);background:#131a33;color:#e8ecf8;border:1px solid #ffffff22;border-radius:12px;padding:10px 16px;z-index:99999;font:13px Segoe UI,Arial;max-width:90vw;box-shadow:0 8px 30px #000a'; document.body.appendChild(t); setTimeout(() => t.remove(), 6000); } catch (e) { }
  }
  function ui() {
    if (!document.body) return;
    if (!badge) {
      badge = document.createElement('div'); badge.id = 'skyOff';
      badge.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:99998;font:600 12px Segoe UI,Arial;padding:7px 12px;border-radius:999px;cursor:pointer;display:none;box-shadow:0 6px 20px #0008;user-select:none';
      badge.onclick = openPanel; document.body.appendChild(badge);
    }
    const n = Q.length, f = FAILED.length; let txt = '', bg = '', fg = '#fff';
    if (offTok && online) { txt = '🔑 Back online · click to sign in & sync' + (n ? ' (' + n + ')' : ''); bg = '#2563eb'; badge.onclick = () => location.reload(); }
    else if (needLogin && n) { txt = '🔑 Session expired · sign in to sync ' + n + ' change(s)'; bg = '#2563eb'; badge.onclick = () => location.reload(); }
    else if (f) { txt = '⚠ ' + f + ' change(s) need attention'; bg = '#dc2626'; badge.onclick = openPanel; }
    else if (!online || offTok) { txt = '● Offline' + (n ? ' · ' + n + ' waiting to sync' : ' · using saved data'); bg = '#d97706'; badge.onclick = openPanel; }
    else if (n) { txt = '↻ Syncing ' + n + '…'; bg = '#0d9488'; badge.onclick = openPanel; }
    badge.style.display = txt ? 'block' : 'none'; badge.textContent = txt; badge.style.background = bg; badge.style.color = fg;
    if (panel && panel.isConnected) openPanel(true);
  }
  function openPanel(refreshOnly) {
    if (!refreshOnly && panel && panel.isConnected) { panel.remove(); return; }
    if (!panel) { panel = document.createElement('div'); panel.style.cssText = 'position:fixed;left:12px;bottom:52px;z-index:99998;width:min(420px,92vw);max-height:60vh;overflow:auto;background:#131a33;color:#e8ecf8;border:1px solid #ffffff22;border-radius:14px;padding:14px;font:13px Segoe UI,Arial;box-shadow:0 12px 40px #000b'; }
    const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const line = (o, bad) => '<div style="padding:6px 0;border-top:1px solid #ffffff14"><b>' + (o.op === 'del' ? 'Delete' : (o.tmp ? 'New' : 'Edit')) + ' ' + esc(o.body.m || '') + '</b> <span style="color:#8d99c4">' + esc(o.at || '') + '</span>' + (bad ? '<br><span style="color:#ff8a8a">' + esc(o.err || '') + '</span>' : '') + '</div>';
    panel.innerHTML = '<div style="font-weight:700;margin-bottom:6px">Sync status — ' + (online && !offTok ? 'online' : 'offline') + '</div>' +
      (Q.length ? '<div style="color:#ffb347">Waiting to sync (' + Q.length + ')</div>' + Q.map(o => line(o)).join('') : '<div style="color:#8d99c4">Nothing waiting.</div>') +
      (FAILED.length ? '<div style="color:#ff8a8a;margin-top:10px">Could not be saved (' + FAILED.length + ')</div>' + FAILED.map(o => line(o, 1)).join('') + '<div style="margin-top:8px"><button id=skyRetry style="padding:6px 12px;border-radius:8px;border:0;background:#2563eb;color:#fff;cursor:pointer">Retry</button> <button id=skyDrop style="padding:6px 12px;border-radius:8px;border:0;background:#444;color:#fff;cursor:pointer">Discard</button></div>' : '') +
      '<div style="margin-top:10px;color:#8d99c4;font-size:12px">Changes are saved on this device and sent automatically when the server is reachable. If two people edit the same record, the later sync wins (see Audit Trail).</div>';
    document.body.appendChild(panel);
    const rt = panel.querySelector('#skyRetry'), dr = panel.querySelector('#skyDrop');
    if (rt) rt.onclick = async () => { Q.push(...FAILED.map(o => { const c = Object.assign({}, o); delete c.err; return c; })); FAILED = []; await persist(); ui(); flush(); };
    if (dr) dr.onclick = async () => { FAILED = []; await persist(); ui(); };
  }

  /* ---------- start-up ---------- */
  window.addEventListener('online', () => probe());
  window.addEventListener('offline', () => { online = false; ui(); });
  setInterval(() => { if (!online || Q.length || offTok || needLogin) probe(); }, 10000);
  setInterval(() => { if (Q.length && online && !offTok) flush(); }, 20000);

  async function boot() {
    await ready; ui();
    rememberedTV = !!(await kv.get('tvcred'));
    if (location.hash === '#forget') { await kv.del('tvcred'); rememberedTV = false; toast('This TV no longer signs in automatically.'); }
    // auto sign-in for a remembered TV screen
    if (rememberedTV) {
      const t = setInterval(async () => {
        const lg = document.getElementById('login'), u = document.getElementById('uid'), pw = document.getElementById('pw'), b = document.getElementById('lb');
        if (!lg || !u || !pw || !b) return; clearInterval(t);
        const c = await kv.get('tvcred'); if (!c) return;
        u.value = c.i; pw.value = c.p; b.click();
      }, 400); setTimeout(() => clearInterval(t), 20000);
    }
    if (Q.length) probe();
    try { if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/sw.js').catch(() => { }); } catch (e) { }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  window.__skyOffline = { probe, flush, state: () => ({ queue: Q.length, failed: FAILED.length, online, offTok, needLogin, who }) };
})();
