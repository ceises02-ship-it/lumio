// Design files come from the phone first and refresh in the background.
// Private pages and data are never cached.
const CACHE = "lumio-v2";

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.add("/offline")));
  self.skipWaiting();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match("/offline")));
  } else if (url.pathname.startsWith("/static/") || url.hostname.startsWith("fonts.g")) {
    event.respondWith(caches.open(CACHE).then(async (cache) => {
      const saved = await cache.match(request);
      const fresh = fetch(request).then((response) => {
        if (response.ok || response.type === "opaque") cache.put(request, response.clone());
        return response;
      });
      if (!saved) return fresh;
      event.waitUntil(fresh.catch(() => {}));
      return saved;
    }));
  }
});
