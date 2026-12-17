// Caches design files and an offline page. Private pages and data are never cached.
const CACHE = "lumio-v1";
const FILES = ["/offline", "/static/css/tokens.css", "/static/css/base.css", "/static/js/theme.js"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(FILES)));
  self.skipWaiting();
});

// Network first, so updates show at once; the cache is only the fallback.
self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match("/offline")));
  } else if (FILES.includes(new URL(request.url).pathname)) {
    event.respondWith(fetch(request).catch(() => caches.match(request)));
  }
});
