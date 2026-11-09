import { guardarArchivo } from './descargas'

/** Lo que hay que copiar del CSS para que la imagen se vea igual fuera de la página. */
const PROPIEDADES = [
  'fill',
  'fill-opacity',
  'stroke',
  'stroke-width',
  'stroke-opacity',
  'stroke-linecap',
  'stroke-dasharray',
  'opacity',
  'font-size',
  'font-weight',
  'text-anchor',
  'dominant-baseline',
  'letter-spacing',
  'stop-color',
  'stop-opacity',
]

const variable = (nombre: string) => getComputedStyle(document.documentElement).getPropertyValue(nombre).trim()

/** Convierte el SVG de una gráfica en PNG (a doble resolución) con su título, y lo descarga. */
export async function descargarPng(svg: SVGSVGElement, titulo: string, nombreArchivo: string): Promise<void> {
  const ancho = svg.viewBox.baseVal.width || svg.clientWidth
  const alto = svg.viewBox.baseVal.height || svg.clientHeight
  const margen = 24
  const cabecera = 56
  const copia = svg.cloneNode(true) as SVGSVGElement
  const originales = svg.querySelectorAll('*')
  copia.querySelectorAll('*').forEach((nodo, i) => {
    const estilo = getComputedStyle(originales[i])
    const declaraciones = PROPIEDADES.map((p) => `${p}:${estilo.getPropertyValue(p)}`).join(';')
    nodo.setAttribute('style', `${declaraciones};font-family:system-ui,-apple-system,'Segoe UI',sans-serif;animation:none`)
  })
  copia.setAttribute('x', String(margen))
  copia.setAttribute('y', String(cabecera))
  copia.setAttribute('width', String(ancho))
  copia.setAttribute('height', String(alto))

  const espacio = 'http://www.w3.org/2000/svg'
  const marco = document.createElementNS(espacio, 'svg')
  const total = { w: ancho + margen * 2, h: alto + cabecera + margen }
  marco.setAttribute('xmlns', espacio)
  marco.setAttribute('width', String(total.w))
  marco.setAttribute('height', String(total.h))
  marco.innerHTML = `
    <rect width="100%" height="100%" rx="18" fill="${variable('--superficie-solida') || '#ffffff'}"/>
    <rect width="100%" height="5" fill="${variable('--primario') || '#0f8f6a'}"/>
    <text x="${margen}" y="38" fill="${variable('--texto') || '#0f1f1a'}"
      style="font:700 18px system-ui,-apple-system,'Segoe UI',sans-serif"></text>`
  marco.querySelector('text')!.textContent = titulo
  marco.appendChild(copia)

  const datos = new XMLSerializer().serializeToString(marco)
  const imagen = new Image()
  imagen.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(datos)}`
  await imagen.decode()
  const lienzo = document.createElement('canvas')
  const escala = 2
  lienzo.width = total.w * escala
  lienzo.height = total.h * escala
  const contexto = lienzo.getContext('2d')!
  contexto.scale(escala, escala)
  contexto.drawImage(imagen, 0, 0)
  const png = await new Promise<Blob | null>((listo) => lienzo.toBlob(listo, 'image/png'))
  if (png) guardarArchivo(png, nombreArchivo)
}
