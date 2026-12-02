// Service worker: lets the installed app show notifications, and makes every launch check for the
// newest version of the app (phones otherwise keep showing a saved copy for a while).
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const r=e.request;
  if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
  const page=r.mode==='navigate',code=/\.(js|json|webmanifest)$/.test(new URL(r.url).pathname)&&!/\/places\//.test(r.url);
  if(!page&&!code)return;   // place chunks and images keep normal caching
  e.respondWith(fetch(page?r.url:r,{cache:'no-cache',credentials:'same-origin'}).catch(()=>caches.match(r).then(m=>m||fetch(r))));
});
self.addEventListener('notificationclick',e=>{
  e.notification.close();
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{
    for(const c of cs){if('focus' in c)return c.focus()}
    return self.clients.openWindow('./');
  }));
});
