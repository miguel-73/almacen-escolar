import { api } from './api/cliente'

export type SolicitudRotulos = {
  codigos?: string[]
  entrada?: number
  ubicacion?: number
  inicio?: number
  papel?: Papel
}

export type Papel = 'carta30' | 'e50x25' | 'e60x40' | 'e100x50'

export const PAPELES: { valor: Papel; nombre: string; detalle: string; ancho: number; alto: number }[] = [
  { valor: 'e50x25', nombre: '50 × 25 mm', detalle: 'Rollo de impresora de etiquetas', ancho: 50, alto: 25 },
  { valor: 'e60x40', nombre: '60 × 40 mm', detalle: 'Rollo de impresora de etiquetas', ancho: 60, alto: 40 },
  { valor: 'e100x50', nombre: '100 × 50 mm', detalle: 'Rollo de impresora de etiquetas', ancho: 100, alto: 50 },
  { valor: 'carta30', nombre: 'Hoja carta de 30', detalle: '67 × 25 mm, impresora normal', ancho: 66.7, alto: 25.4 },
]

const CLAVE_PAPEL = 'almacen.papel-rotulos'

/** El papel que se usa en este equipo (la impresora está conectada a él). Por defecto, el rollo de 50 x 25. */
export function papelGuardado(): Papel {
  try {
    const p = localStorage.getItem(CLAVE_PAPEL)
    return PAPELES.some((x) => x.valor === p) ? (p as Papel) : 'e50x25'
  } catch {
    return 'e50x25'
  }
}

export function guardarPapel(papel: Papel): void {
  try {
    localStorage.setItem(CLAVE_PAPEL, papel)
  } catch {
    /* Sin almacenamiento: vale para esta visita. */
  }
}

/** Pide el PDF y lo abre en otra pestaña para imprimir; si el navegador bloquea, lo descarga.
 * Sin papel indicado usa el elegido en Rótulos, también desde Entradas y la ficha del bien. */
export async function descargarRotulos(solicitud: SolicitudRotulos): Promise<void> {
  const pestana = window.open('', '_blank')
  try {
    const pdf = await api.archivo('/api/inventario/rotulos/', { papel: papelGuardado(), ...solicitud })
    const url = URL.createObjectURL(pdf)
    if (pestana) {
      pestana.location.href = url
    } else {
      const enlace = document.createElement('a')
      enlace.href = url
      enlace.download = 'rotulos.pdf'
      enlace.click()
    }
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  } catch (e) {
    pestana?.close()
    throw e
  }
}
