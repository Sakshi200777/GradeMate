/**
 * GradeMate Progressive Web App Service Worker
 * Security & Data Integrity Policy:
 * - Caches ONLY public static shell assets (/static/*) and the /offline page.
 * - NEVER caches authenticated HTML pages, student records, API responses, or auth routes.
 * - Handles network failures gracefully with a clean offline notice page.
 */

const CACHE_NAME = 'grademate-shell-v1';
const OFFLINE_URL = '/offline';

const SHELL_ASSETS = [
  OFFLINE_URL,
  '/static/css/tokens.css',
  '/static/css/base.css',
  '/static/css/layout.css',
  '/static/css/components.css',
  '/static/css/pages.css',
  '/static/css/responsive.css',
  '/static/css/animations.css',
  '/static/css/academic_bg.css',
  '/static/js/main.js',
  '/static/js/animations.js',
  '/static/js/academic_bg.js',
  '/static/images/icon-192.png',
  '/static/images/icon-512.png',
  '/static/images/grademate-logo.jpg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS)).catch(() => null)
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Navigation requests: strictly network-only (no caching of private pages); fallback to /offline on disconnect
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request).catch(async () => {
        const cache = await caches.open(CACHE_NAME);
        const offlineResp = await cache.match(OFFLINE_URL);
        return offlineResp || new Response('Offline — please reconnect to use GradeMate.', {
          status: 503,
          headers: { 'Content-Type': 'text/plain; charset=utf-8' },
        });
      })
    );
    return;
  }

  // Only cache same-origin public static assets (exclude uploaded private avatars if desired, or keep core assets)
  if (url.pathname.startsWith('/static/') && !url.pathname.startsWith('/static/uploads/')) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cached = await cache.match(request);
        const networkPromise = fetch(request)
          .then((response) => {
            if (response && response.status === 200 && response.type === 'basic') {
              cache.put(request, response.clone());
            }
            return response;
          })
          .catch(() => null);

        return cached || (await networkPromise) || new Response('', { status: 504 });
      })
    );
  }
});
