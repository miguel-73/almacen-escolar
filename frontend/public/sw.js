// Service worker de Almacén Escolar: abre rápido y sigue mostrando la app sin señal.
// La API nunca se guarda en caché: los datos siempre vienen frescos del servidor.
const VERSION = 'almacen-v1'
const ESENCIALES = ['/', '/manifest.webmanifest', '/favicon.svg', '/iconos/icono-192.png']

self.addEventListener('install', (evento) => {
  evento.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(ESENCIALES)))
  self.skipWaiting()
})

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches.keys().then((claves) => Promise.all(claves.filter((c) => c !== VERSION).map((c) => caches.delete(c)))),
  )
  self.clients.claim()
})

self.addEventListener('fetch', (evento) => {
  const { request } = evento
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== self.location.origin) return

  // Pantallas: primero la red; sin señal, la última versión guardada de la app.
  if (request.mode === 'navigate') {
    evento.respondWith(
      fetch(request)
        .then((respuesta) => {
          const copia = respuesta.clone()
          caches.open(VERSION).then((cache) => cache.put('/', copia))
          return respuesta
        })
        .catch(() => caches.match('/')),
    )
    return
  }

  // Archivos de la app (llevan huella en el nombre): de la caché, y si no está, de la red.
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/iconos/')) {
    evento.respondWith(
      caches.match(request).then(
        (guardada) =>
          guardada ||
          fetch(request).then((respuesta) => {
            const copia = respuesta.clone()
            caches.open(VERSION).then((cache) => cache.put(request, copia))
            return respuesta
          }),
      ),
    )
  }
})
