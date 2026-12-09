/* Grupo Nexo: permite instalar o site como aplicativo.
   Guarda só arquivos visuais (estilo e imagens). Páginas com dados pessoais nunca ficam guardadas no aparelho. */
const VERSAO = 'nexo-v1';
const BASICOS = ['/static/css/app.css?v=3', '/static/img/logo-nexo.png', '/static/img/icone-192.png', '/offline'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSAO).then(c => c.addAll(BASICOS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSAO).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith('/static/')) {
    e.respondWith(caches.match(req).then(r => r || fetch(req).then(resp => {
      const copia = resp.clone(); caches.open(VERSAO).then(c => c.put(req, copia)); return resp;
    })));
    return;
  }
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).catch(() => caches.match('/offline')));
  }
});
