// 빌드할 때 vite.config.ts가 VERSION과 FILES를 채워 dist/sw.js로 만든다.
const VERSION = '__VERSION__';
const FILES = __FILES__;
const APP = `onelink-app-${VERSION}`;
const FONTS = 'onelink-fonts';
const DATA = 'onelink-data'; // src/offline.ts가 채우고 지운다. 여기서는 읽기만 한다.
const PATIENCE = 3000;

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(APP).then((cache) => cache.addAll(['/', ...FILES].map((path) => new Request(path, { cache: 'no-cache' })))).then(() => self.skipWaiting()));
});

// 이전 버전의 창이 열려 있어도 바로 바꾼다. 기다리면 서버가 늦을 때 예전 화면이 열린다. 열려 있던 창은 src/install.ts가 새로 연다.
self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith('onelink-app-') && name !== APP) await caches.delete(name);
    await self.clients.claim();
  })());
});

// caches.open()은 이미 지운 캐시를 빈 채로 다시 만들므로 쓰지 않는다.
const kept = (cacheName, path) => caches.match(path, { cacheName, ignoreVary: true });

/** 서버의 화면을 먼저 쓰고, 연결되지 않거나 오래 걸리면 저장해 둔 화면을 연다. */
async function page(request) {
  const live = fetch(request);
  live.catch(() => {});
  const late = new Promise((done) => setTimeout(done, PATIENCE));
  try {
    const response = await Promise.race([live, late]);
    if (response && response.status < 502) return response;
  } catch {}
  return (await kept(APP, '/')) ?? live;
}

async function font(request) {
  const cache = await caches.open(FONTS);
  const saved = await cache.match(request, { ignoreVary: true });
  if (saved) return saved;
  const response = await fetch(request);
  if (response.ok) await cache.put(request, response.clone());
  return response;
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== location.origin) return;
  const path = url.pathname;
  if (request.mode === 'navigate') {
    if (!path.startsWith('/api/') && path !== '/healthz') event.respondWith(page(request));
  } else if (path.endsWith('.webmanifest')) {
    event.respondWith(fetch(request).catch(() => kept(APP, path))); // 사이트 이름이 들어 있어 서버의 것을 먼저 쓴다
  } else if (FILES.includes(path)) {
    event.respondWith(kept(APP, path).then((saved) => saved ?? fetch(request)));
  } else if (path.startsWith('/assets/') && path.endsWith('.woff2')) {
    event.respondWith(font(request));
  } else if (path.startsWith('/api/v1/favicons/')) {
    event.respondWith(kept(DATA, path).then((saved) => saved ?? fetch(request)));
  }
});
