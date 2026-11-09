import { useLocation, useNavigate } from 'react-router'

/**
 * Recuerda de qué pantalla se llegó a cada una, para que "Volver" regrese a ella
 * y no a una ruta fija. Se llena desde el marco (Diseno) y cada Encabezado anota su título.
 */
const titulos = new Map<string, string>()
const anteriores = new Map<string, string>()
let actual: string | null = null

export function registrarVisita(clave: string): void {
  if (clave === actual) return
  if (actual && !anteriores.has(clave)) anteriores.set(clave, actual)
  actual = clave
}

export function anotarTitulo(clave: string, titulo: string): void {
  titulos.set(clave, titulo)
}

/** Título de la pantalla desde la que se llegó, si se llegó navegando dentro del sistema. */
export function tituloAnterior(clave: string): string | null {
  const anterior = anteriores.get(clave)
  return anterior ? (titulos.get(anterior) ?? 'Volver') : null
}

/** Destino y texto del botón de volver: la pantalla anterior si la hay, si no la ruta fija. */
export function useVolver(ruta: string, texto: string): { texto: string; atras: boolean; ir: () => void } {
  const { key } = useLocation()
  const navegar = useNavigate()
  const anterior = tituloAnterior(key)
  return anterior !== null
    ? { texto: anterior, atras: true, ir: () => navegar(-1) }
    : { texto, atras: false, ir: () => navegar(ruta) }
}
