self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.mode !== 'navigate' || u.pathname !== '/') return;
  e.respondWith(fetch(e.request).catch(() => new Response(
    '<meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="font-family:sans-serif;text-align:center;padding:60px 20px;background:#f6f2ec">ويو محتاج إنترنت 📶<br><br>جرّب تاني بعد شوية</body>',
    { headers: { 'Content-Type': 'text/html; charset=utf-8' } })));
});
