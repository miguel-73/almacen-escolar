import { useEffect, useRef, useState } from 'react'
import type { RefObject } from 'react'

export const sinMovimiento = (): boolean =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

const suavizar = (t: number) => 1 - Math.pow(1 - t, 3)

/** Ancho real del contenedor, para dibujar el SVG a su tamaño en píxeles (el texto no se deforma). */
export function useAncho<T extends HTMLElement>(): [RefObject<T | null>, number] {
  const ref = useRef<T>(null)
  const [ancho, setAncho] = useState(0)
  useEffect(() => {
    const nodo = ref.current
    if (!nodo) return
    const observador = new ResizeObserver(([entrada]) => setAncho(Math.round(entrada.contentRect.width)))
    observador.observe(nodo)
    return () => observador.disconnect()
  }, [])
  return [ref, ancho]
}

export type Valores = Record<string, number[]>

/**
 * Lleva cada valor desde donde estaba hasta el nuevo, para que las gráficas se muevan en vez de saltar.
 * Lo que aparece por primera vez sale de `inicial` (por defecto, de cero).
 */
export function useInterpolado(
  destino: Valores,
  { duracion = 850, inicial }: { duracion?: number; inicial?: (nombre: string, valores: number[]) => number[] } = {},
): Valores {
  const desdeCero = (n: string, v: number[]) => (inicial ? inicial(n, v) : v.map(() => 0))
  const [actual, setActual] = useState<Valores>(() =>
    Object.fromEntries(Object.entries(destino).map(([n, v]) => [n, desdeCero(n, v)])),
  )
  const ultimo = useRef(actual)
  useEffect(() => {
    ultimo.current = actual
  })
  const clave = JSON.stringify(destino)

  useEffect(() => {
    if (sinMovimiento()) {
      setActual(destino)
      return
    }
    const desde = ultimo.current
    const inicio = performance.now()
    let marco = 0
    const paso = (ahora: number) => {
      const t = Math.min(1, (ahora - inicio) / duracion)
      const e = suavizar(t)
      const siguiente: Valores = {}
      for (const [nombre, valores] of Object.entries(destino)) {
        const previo = desde[nombre] ?? desdeCero(nombre, valores)
        siguiente[nombre] = valores.map((v, i) => (previo[i] ?? 0) + (v - (previo[i] ?? 0)) * e)
      }
      setActual(siguiente)
      if (t < 1) marco = requestAnimationFrame(paso)
    }
    marco = requestAnimationFrame(paso)
    return () => cancelAnimationFrame(marco)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave, duracion])

  return actual
}

/** Un número que cuenta hasta su valor. */
export function useContador(valor: number, duracion = 1100): number {
  return useInterpolado({ v: [valor] }, { duracion }).v?.[0] ?? valor
}
