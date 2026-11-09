import type { Grafica } from './api/tipos'
import { formatear } from './utilidades'

/** Pesos abreviados para ejes y centros: "$ 23,5 M", "$ 650 mil". */
export function corto(valor: number, formato: Grafica['formato']): string {
  if (formato !== 'pesos') return formatear.numero(Math.round(valor))
  if (Math.abs(valor) >= 1_000_000)
    return `$ ${(valor / 1_000_000).toLocaleString('es-CO', { maximumFractionDigits: 1 })} M`
  if (Math.abs(valor) >= 1_000) return `$ ${Math.round(valor / 1_000).toLocaleString('es-CO')} mil`
  return formatear.pesos(Math.round(valor))
}
