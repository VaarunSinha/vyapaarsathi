// Vyapar Saathi service worker: caches the app shell only. /api calls always go to the server.
const CACHE = "vyapar-saathi-shell-v4";
const SHELL = [
  "/app/", "/app/manifest.json",
  "/app/icons/icon-192.png", "/app/icons/icon-512.png", "/app/icons/maskable-512.png", "/app/icons/apple-touch-icon.png",
  "/fonts/unbounded-700-normal-latin.woff2", "/fonts/schibsted-grotesk-700-normal-latin.woff2",
  "/fonts/schibsted-grotesk-800-normal-latin.woff2", "/fonts/ibm-plex-sans-400-normal-latin.woff2",
  "/fonts/ibm-plex-sans-500-normal-latin.woff2", "/fonts/ibm-plex-sans-600-normal-latin.woff2"
];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (u.pathname.startsWith("/api/")) return;            // never cache search
  if (e.request.mode === "navigate") {                    // page: network first, cached shell when offline
    e.respondWith(fetch(e.request).then(r => {
      const copy = r.clone(); caches.open(CACHE).then(c => c.put("/app/", copy)); return r;
    }).catch(() => caches.match("/app/")));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request)));   // fonts, icons
});
