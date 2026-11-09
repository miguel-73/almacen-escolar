import { useCallback, useEffect, useState } from 'react'

const fecha = new Intl.DateTimeFormat('es-CO', { dateStyle: 'medium' })
const fechaHora = new Intl.DateTimeFormat('es-CO', { dateStyle: 'medium', timeStyle: 'short' })
const pesos = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  maximumFractionDigits: 0,
})

export const formatear = {
  /** Fecha sin hora (YYYY-MM-DD del back), sin correrla por la zona horaria. */
  fecha: (valor: string | null) => (valor ? fecha.format(new Date(`${valor.slice(0, 10)}T12:00`)) : '—'),
  fechaHora: (valor: string | null) => (valor ? fechaHora.format(new Date(valor)) : '—'),
  pesos: (valor: string | number) => pesos.format(Number(valor)),
  numero: (valor: number) => valor.toLocaleString('es-CO'),
  /** "1 bien", "3 bienes". */
  cantidad: (valor: number, singular: string, plural: string) =>
    `${valor.toLocaleString('es-CO')} ${valor === 1 ? singular : plural}`,
}

/** Fecha y hora local en el formato que pide <input type="datetime-local">. */
export function aDatetimeLocal(d: Date): string {
  const desfase = d.getTimezoneOffset() * 60_000
  return new Date(d.getTime() - desfase).toISOString().slice(0, 16)
}

/** Convierte una lista del API en opciones de selector, dejando solo los registros activos. */
export function opcionesDe<T extends { id: number; activo?: boolean }>(
  lista: T[],
  nombre: (item: T) => string,
): { valor: number; nombre: string }[] {
  return lista.filter((i) => i.activo !== false).map((i) => ({ valor: i.id, nombre: nombre(i) }))
}

export function hoyISO(): string {
  return aDatetimeLocal(new Date()).slice(0, 10)
}

type EstadoCarga<T> = { datos: T | null; cargando: boolean; error: string | null; recargar: () => void }

/** Carga datos al montar y cada vez que cambian las dependencias. */
export function useCarga<T>(cargar: () => Promise<T>, dependencias: unknown[]): EstadoCarga<T> {
  const [datos, setDatos] = useState<T | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [vuelta, setVuelta] = useState(0)

  useEffect(() => {
    let vigente = true
    setCargando(true)
    setError(null)
    cargar()
      .then((d) => vigente && setDatos(d))
      .catch((e: Error) => vigente && setError(e.message))
      .finally(() => vigente && setCargando(false))
    return () => {
      vigente = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...dependencias, vuelta])

  const recargar = useCallback(() => setVuelta((v) => v + 1), [])
  return { datos, cargando, error, recargar }
}

const relativoFormato = new Intl.RelativeTimeFormat('es', { numeric: 'auto' })

/** "hace 5 minutos", "ayer", "en 3 horas", "hace 2 días". */
export function relativo(fecha: string, ahora: Date = new Date()): string {
  const segundos = (new Date(fecha).getTime() - ahora.getTime()) / 1000
  const pasos: [Intl.RelativeTimeFormatUnit, number][] = [
    ['year', 31_536_000],
    ['month', 2_592_000],
    ['day', 86_400],
    ['hour', 3_600],
    ['minute', 60],
  ]
  for (const [unidad, tamano] of pasos) {
    if (Math.abs(segundos) >= tamano) return relativoFormato.format(Math.round(segundos / tamano), unidad)
  }
  return 'hace un momento'
}
