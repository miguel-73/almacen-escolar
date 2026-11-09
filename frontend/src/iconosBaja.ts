import type { LucideIcon } from 'lucide-react'
import { Hammer, Handshake, Hourglass, SearchX, ShieldAlert } from 'lucide-react'
import type { MotivoBaja } from './api/tipos'

export const ICONOS_MOTIVO: Record<MotivoBaja, LucideIcon> = {
  dano: Hammer,
  obsolescencia: Hourglass,
  perdida: SearchX,
  hurto: ShieldAlert,
  traspaso: Handshake,
}
