/* Cache simples: o app abre mesmo sem internet no corredor do prédio. */
const VERSAO = "leituras-v3";
const ESSENCIAIS = [
  "./",
  "index.html",
  "assets/app.css",
  "assets/app.js",
  "assets/seed.js",
  "assets/icon.svg",
  "manifest.webmanifest"
];

self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches.open(VERSAO).then((cache) => cache.addAll(ESSENCIAIS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches.keys()
      .then((chaves) => Promise.all(chaves.filter((c) => c !== VERSAO).map((c) => caches.delete(c))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (evento) => {
  const req = evento.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;

  evento.respondWith(
    caches.match(req).then((cacheado) => {
      const rede = fetch(req).then((resposta) => {
        if (resposta && resposta.ok) {
          const copia = resposta.clone();
          caches.open(VERSAO).then((cache) => cache.put(req, copia));
        }
        return resposta;
      }).catch(() => cacheado);

      return cacheado || rede;
    })
  );
});
