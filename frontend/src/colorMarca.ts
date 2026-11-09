const COLOR_BASE = '#0f8f6a'

/** Colores probados sobre fondo claro y oscuro; el selector libre queda para un color exacto. */
export const COLORES = [
  { color: '#0f8f6a', nombre: 'Verde' },
  { color: '#0e7490', nombre: 'Turquesa' },
  { color: '#2a62c9', nombre: 'Azul' },
  { color: '#4f46e5', nombre: 'Índigo' },
  { color: '#7c3aed', nombre: 'Morado' },
  { color: '#9f1239', nombre: 'Vino' },
  { color: '#c2410c', nombre: 'Naranja' },
  { color: '#a16207', nombre: 'Dorado' },
]

// El color que se ve: el propio de la persona si eligió uno; si no, el del colegio.
const colores = { colegio: '', usuario: '' }

export function fijarColores(cambio: Partial<typeof colores>): void {
  Object.assign(colores, cambio)
  restaurarColor()
}

/** Vuelve a pintar con el color que corresponde (por ejemplo, al salir de una vista previa). */
export function restaurarColor(): void {
  aplicarColor(colores.usuario || colores.colegio)
}

export type Tema = 'auto' | 'claro' | 'oscuro'
const CLAVE_TEMA = 'almacen.tema'
const oscuroDelEquipo = () => window.matchMedia('(prefers-color-scheme: dark)')

/** Luminancia relativa (0 negro, 1 blanco) de un color #rrggbb. */
function luminancia(color: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(color.slice(i, i + 2), 16) / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/** Pinta todo el sistema con el color del colegio: botones, menú, fondo, bordes y textos. */
export function aplicarColor(color: string): void {
  const raiz = document.documentElement
  // La barra del navegador del celular (y la de la app instalada) toma el color del colegio.
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', color || COLOR_BASE)
  if (!/^#[0-9a-f]{6}$/i.test(color) || color.toLowerCase() === COLOR_BASE) {
    delete raiz.dataset.marca
    delete raiz.dataset.marcaClara
    raiz.style.removeProperty('--marca')
    raiz.style.removeProperty('--marca-texto')
    return
  }
  const luz = luminancia(color)
  raiz.dataset.marca = ''
  // Un color claro (blanco, amarillo, rosado pálido) no sirve para botones: se usa de fondo.
  if (luz > 0.6) raiz.dataset.marcaClara = ''
  else delete raiz.dataset.marcaClara
  raiz.style.setProperty('--marca', color)
  raiz.style.setProperty('--marca-texto', luz > 0.45 ? '#0b0f10' : '#ffffff')
}

export function temaGuardado(): Tema {
  try {
    const t = localStorage.getItem(CLAVE_TEMA)
    return t === 'claro' || t === 'oscuro' ? t : 'auto'
  } catch {
    return 'auto'
  }
}

/** Claro u oscuro; "auto" sigue al equipo y cambia solo si el equipo cambia. */
export function aplicarTema(tema: Tema = temaGuardado()): void {
  try {
    if (tema === 'auto') localStorage.removeItem(CLAVE_TEMA)
    else localStorage.setItem(CLAVE_TEMA, tema)
  } catch {
    /* Sin almacenamiento (ventana privada): el tema dura hasta recargar. */
  }
  const efectivo = tema === 'auto' ? (oscuroDelEquipo().matches ? 'oscuro' : 'claro') : tema
  document.documentElement.dataset.tema = efectivo
}

oscuroDelEquipo().addEventListener('change', () => {
  if (temaGuardado() === 'auto') aplicarTema('auto')
})
