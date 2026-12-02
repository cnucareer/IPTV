/* IPTV 플레이어용 서비스 워커 (Chrome 키오스크 전용, IE11 플레이어에는 영향 없음)
 * 네트워크 우선: 평소엔 항상 최신 파일을 받고, 인터넷이 끊기면 마지막으로 받은 파일을 보여 준다.
 * 같은 사이트(github.io/CNUCAREER_iptv1) 파일만 저장한다. */
var CACHE = 'iptv-v1';

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  var key = url.origin + url.pathname;          // ?t=… 같은 쿼리는 무시하고 한 칸만 저장
  e.respondWith(
    fetch(req).then(function (res) {
      if (res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(key, copy); });
      }
      return res;
    }).catch(function () {
      return caches.match(key).then(function (hit) { return hit || Response.error(); });
    })
  );
});
