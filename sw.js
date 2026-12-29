// Keeps the app shell available on a weak signal. Account data is never cached.
const CACHE = 'vamo-v1';
const SHELL = ['/', '/app.js', '/style.css', '/manifest.json'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))); });
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || !SHELL.includes(url.pathname)) return;
  e.respondWith(fetch(e.request).catch(() => caches.match(url.pathname)));
});
self.addEventListener('push', e => e.waitUntil(self.registration.showNotification('Vamô', {body: 'Tem uma novidade. You have an update.', icon: '/icon-192.png'})));
self.addEventListener('notificationclick', e => { e.notification.close(); e.waitUntil(clients.openWindow('/')); });
