import type { Prestamo } from '../api/tipos'
import { Chip } from './ui'

export function EstadoPrestamo({ prestamo }: { prestamo: Prestamo }) {
  if (prestamo.vencido) return <Chip tono="danado">Vencido</Chip>
  if (prestamo.pendientes) return <Chip tono="regular">Pendiente ({prestamo.pendientes})</Chip>
  return <Chip tono="bueno">Devuelto</Chip>
}
