/* Grupo Nexo: permite instalar o site como aplicativo.
   Guarda só arquivos visuais (estilo e imagens). Páginas com dados pessoais nunca ficam guardadas no aparelho. */
const VERSAO = 'nexo-v2';  /* troque a versão quando mudar fotos ou logo: apaga o que estava guardado */
const BASICOS = ['/static/img/icone-192.png?v=2026', '/offline'];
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
    e.respondWith(caches.open(VERSAO).then(c => c.match(req).then(guardado => {
      const rede = fetch(req).then(resp => { if (resp.ok) c.put(req, resp.clone()); return resp; }).catch(() => guardado);
      return guardado || rede;
    })));
    return;
  }
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).catch(() => caches.match('/offline')));
  }
});
