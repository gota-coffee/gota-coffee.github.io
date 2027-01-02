/* Gota PWA — offline app shell. Run python3 scripts/update_pwa.py after editing. */
const VERSION = 'cd32362ca1b1269a'; // generated
const PRECACHE = ["index.html", "manifest.webmanifest", "favicon.svg", "favicon-32.png", "apple-touch-icon.png", "og-image.png", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsD8ah8QA.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsE8ah8QA.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsH8ag.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsI8ah8QA.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsJ8ah8QA.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsK8ah8QA.woff2", "assets/fonts/NGSwv5HMAFg6IuGlBNMjxLsL8ah8QA.woff2", "assets/fonts/fonts.css", "assets/fonts/t5t6IRMbNJ6TQG7Il_EKPqP9zTnvqouBWho.woff2", "assets/fonts/t5t6IRMbNJ6TQG7Il_EKPqP9zTnvqouPWhojrg.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPx3cwhsk.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPx7cwhsk.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPxDcwg.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPxPcwhsk.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPxTcwhsk.woff2", "assets/fonts/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPx_cwhsk.woff2", "assets/icons/icon-192.png", "assets/icons/icon-512.png", "assets/icons/maskable-512.png"]; // generated

const ROOT = new URL(self.registration.scope);
const PREFIX = 'gota-pwa:' + ROOT.pathname + ':';
const CACHE = PREFIX + VERSION;
const index = new URL('index.html', ROOT).href;
const assets = new Set(PRECACHE.map(path => new URL(path, ROOT).href));

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    try {
      await cache.addAll([...assets].map(url => new Request(url, { cache: 'reload' })));
    } catch (error) {
      await caches.delete(CACHE);
      throw error;
    }
    // No skipWaiting: keep the current version stable during brewing.
  })());
});

// La app lo pide cuando la persona toca «Actualizar».
self.addEventListener('message', event => {
  if (event.data === 'activar') self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(PREFIX) && key !== CACHE) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== ROOT.origin) return;
  const isAppNavigation = request.mode === 'navigate' &&
    (url.pathname === ROOT.pathname || url.pathname === new URL(index).pathname);
  const key = isAppNavigation ? index : url.href;
  if (!assets.has(key)) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const cached = await cache.match(key);
    if (cached) return cached;
    return fetch(request);
  })());
});
