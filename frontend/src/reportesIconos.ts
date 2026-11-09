import type { LucideIcon } from 'lucide-react'
import { AlarmClock, ArchiveX, BadgeCheck, ChartPie, FileText, MapPin, PackagePlus, ShoppingBasket, UserCheck, Users } from 'lucide-react'

/** Icono de cada reporte del catálogo; los nuevos usan el genérico. */
const ICONOS: Record<string, LucideIcon> = {
  inventario_ubicacion: MapPin,
  bienes_responsable: UserCheck,
  prestamos_vencidos: AlarmClock,
  paz_y_salvo: BadgeCheck,
  valor_categoria: ChartPie,
  entradas_periodo: PackagePlus,
  existencias_minimas: ShoppingBasket,
  consumo_persona: Users,
  bajas_periodo: ArchiveX,
}

export const iconoReporte = (clave: string): LucideIcon => ICONOS[clave] ?? FileText
