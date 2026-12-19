// Offline support for the Kabacan River twin: the page and its data are saved on first visit,
// the libraries and fonts from the CDNs as they are used. Map tiles are not saved.
const VERSION = "twin-v1";
const SHELL = ["./", "index.html", "data.js", "manifest.webmanifest", "icon-192.png", "icon-512.png",
  "catchment.geojson", "river.geojson", "rivers_flow.json", "streams_strahler.json", "landuse3d.json",
  "hillshade.png", "dem_rg.png", "base_s2_2023.jpg", "s2_20261201.jpg", "s2_20261208.jpg", "s2_20261211.jpg",
  "usm_logo.png", "kabacan_flag.png"];
const CDN = ["cdnjs.cloudflare.com", "cdn.jsdelivr.net"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET") return;
  const own = url.origin === location.origin, cdn = CDN.includes(url.hostname);
  if (!own && !cdn) return;                      // tiles and other sites: straight to the network
  if (req.mode === "navigate" || (own && /\.(html|js)$/.test(url.pathname))) {
    // the page and data.js: newest when online, saved copy when offline
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(VERSION).then(x => x.put(req, c)); return r; })
      .catch(() => caches.match(req).then(r => r || caches.match("index.html"))));
    return;
  }
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
    if (r.ok || r.type === "opaque") { const c = r.clone(); caches.open(VERSION).then(x => x.put(req, c)); }
    return r;
  })));
});
