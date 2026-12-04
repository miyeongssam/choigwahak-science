/* 최과학 쪽수 찾기 서비스워커
   - 항상 새 파일을 먼저 받아 오고(3초 안에 응답이 없거나 인터넷이 없으면 저장본 사용)
   - 장부(data.js)를 새로 만들었거나 앱을 고쳤으면 VERSION 숫자를 하나 올린다 */
const VERSION = "v3";
const CACHE = "choisci-jjok-" + VERSION;
const SHELL = ["./", "./index.html", "./data.js", "./install-guide.js", "./install-guide.css", "./manifest.webmanifest",
  "./icon-192.png", "./icon-512.png", "./icon-maskable-512.png", "./apple-touch-icon.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("choisci-jjok-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const key = req.url.split("?")[0].split("#")[0];
    const net = fetch(req.url.split("#")[0], { cache: "no-cache", credentials: "same-origin" })
      .then(res => { if (res.ok) cache.put(key, res.clone()); return res; });
    const timeout = new Promise(r => setTimeout(r, 3000));
    try { const res = await Promise.race([net, timeout]); if (res) return res; } catch (err) {}
    const hit = await cache.match(key) || (req.mode === "navigate" ? await cache.match("./index.html") : null);
    return hit || net;
  })());
});
