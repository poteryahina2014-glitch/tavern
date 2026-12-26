// Нужен, чтобы приложение устанавливалось на телефон и открывалось без интернета (список — из последней загрузки страницы).
// Свои файлы — сначала из сети, мимо кэша браузера (GitHub Pages кэширует на 10 минут), без сети — из кэша.
// Запросы к Supabase не трогаем.
const CACHE = 'tavern-v13';
const SHELL = ['./', 'index.html', 'style.css', 'motion.css', 'vid.css', 'themes.js', 'vid.js',
  'fonts/alegreya-sans-400-cyr.woff2', 'fonts/alegreya-sans-400-lat.woff2', 'fonts/alegreya-sans-500-cyr.woff2', 'fonts/alegreya-sans-500-lat.woff2', 'fonts/alegreya-sans-700-cyr.woff2', 'fonts/alegreya-sans-700-lat.woff2', 'fonts/literata-cyr.woff2', 'fonts/literata-lat.woff2', 'fonts/philosopher-cyr.woff2', 'fonts/philosopher-lat.woff2',
  'errlog.js', 'motion.js', 'app.js', 'config.js', 'version.js', 'manifest.json', 'icons/icon-192.png', 'data/core.json', 'data/irr.json', 'lessons/index.json',
  'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.76.1/dist/umd/supabase.js', 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js'];

// Без файла из SHELL программа не откроется: не скачался — обновление не ставится, остаётся прежняя версия (браузер попробует снова).
// Уроки (все из lessons/index.json, новый урок попадёт сам) и картинки слов обновление не срывают: не скачался — берём прежнюю копию.
const fresh = u => new Request(u, { cache: 'reload' }); // мимо кэша браузера, иначе рядом с новыми файлами окажутся старые
async function save() {
  const c = await caches.open(CACHE);
  await c.addAll(SHELL.map(fresh));
  const list = await (await c.match('lessons/index.json')).json();
  await Promise.all(['data/pics.json', ...list.map(x => `lessons/${x.id}.json`)].map(u => c.add(fresh(u)).catch(async () => {
    const old = await caches.match(u);
    if (old) await c.put(u, old);
  }).catch(() => {})));
}
self.addEventListener('install', e => {
  e.waitUntil(save().then(() => self.skipWaiting()));
});

// Удаляем только свои старые кэши: на этом же адресе живут Задачи, Корзинка и другие — их кэш нужен им без интернета.
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('tavern-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  if (url.origin === location.origin) {
    e.respondWith(fetch(e.request, { cache: 'no-cache' })
      .then(r => { if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
        return r.status < 500 ? r : caches.match(e.request, { ignoreSearch: true }).then(c => c || r); }) // сбой на сайте — тоже из кэша
      .catch(() => caches.match(e.request, { ignoreSearch: true })));
  } else if (url.hostname === 'cdn.jsdelivr.net' || url.hostname === 'cdnjs.cloudflare.com') {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => {
      const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return res;
    })));
  }
});
