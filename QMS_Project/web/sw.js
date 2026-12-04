/* Skyline ERP v1.3.0 service worker - keeps the app files available with no internet. Never touches /api/. */
const V='skyline-shell-v1.9.0',SHELL=['/','/index.html','/setup.html','/live.js','/live.css','/department_workspace.html','/customer.html','/v16.js','/ios_notify.js','/dept_dash.js','/chat.js','/legacy.html','/feedback.html','/config.json','/offline.js','/manifest.json','/icon-192.png','/icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>Promise.all(SHELL.map(u=>c.add(u).catch(()=>0)))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request,u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==self.location.origin||u.pathname.startsWith('/api/'))return;
  e.respondWith((async()=>{
    const c=await caches.open(V);
    try{
      // network first (so updates show immediately), but never wait long when the server is unreachable
      const res=await Promise.race([fetch(r),new Promise((_,rej)=>setTimeout(()=>rej(new Error('slow')),4000))]);
      if(res&&res.ok)c.put(r.mode==='navigate'&&(u.pathname==='/'||u.pathname==='/index.html')?new Request('/'):r,res.clone());
      return res;
    }catch(err){
      const hit=await c.match(r,{ignoreSearch:true})||(r.mode==='navigate'?await c.match('/'):null);
      return hit||new Response('Offline',{status:503});
    }
  })());
});
