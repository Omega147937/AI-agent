/* Omega 移动端 Service Worker
   策略：
   - 应用外壳（HTML/CSS/JS/图标）：cache-first，秒开，断网也能进
   - 接口请求（/stats /doc /health /kb /ask）：直接走网络，不缓存 —— 报表数据绝不能拿旧缓存冒充
   版本号改了才会重新预缓存，避免用户拿到半新半旧的壳。
*/

const VERSION = 'omega-mobile-v1.4.0';
const SHELL = [
  './',
  './index.html',
  './manifest.webmanifest',
  './assets/css/app.css',
  './assets/js/app.js',
  './assets/js/api.js',
  './assets/js/mock.js',
  './assets/js/views/report.js',
  './assets/js/views/follow.js',
  './assets/js/views/materials.js',
  './assets/icon/icon.svg',
  './assets/icon/icon-192.png',
  './assets/icon/icon-512.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;                       // 上传是 POST，不拦

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;        // 接口在另一台机器，直接走网络

  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req)
        .then((res) => {
          if (res.ok && res.type === 'basic') {
            const copy = res.clone();
            caches.open(VERSION).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match('./index.html'));       // 离线导航兜底
    })
  );
});
