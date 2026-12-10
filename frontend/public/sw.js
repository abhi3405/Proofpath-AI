// Minimal service worker: makes the site installable. It does not cache anything, so users never see a stale version.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()))
self.addEventListener('fetch', () => {})
