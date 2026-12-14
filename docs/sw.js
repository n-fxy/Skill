// Clean-up only: removes the offline worker an earlier version of the site
// installed, together with its caches. The site itself no longer registers it.
// The Pawan web app under /app/ has its own worker; its caches (pawan-app-*) are kept.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => !k.startsWith('pawan-app-')).map((k) => caches.delete(k)));
    await self.registration.unregister();
    const wins = await self.clients.matchAll({ type: 'window' });
    wins.forEach((c) => c.navigate(c.url));
  })());
});
