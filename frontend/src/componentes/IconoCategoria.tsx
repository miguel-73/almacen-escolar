import { createElement } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Armchair, FlaskConical, Laptop, Music, Package, Trophy } from 'lucide-react'

const ICONOS: [RegExp, LucideIcon][] = [
  [/tecnolog/i, Laptop],
  [/deport/i, Trophy],
  [/laborator/i, FlaskConical],
  [/mobili/i, Armchair],
  [/m[uú]sica/i, Music],
]

/** Ícono de una categoría por su nombre; las que no se reconocen usan una caja. */
export function IconoCategoria({ nombre, tamano = 22 }: { nombre: string; tamano?: number }) {
  const icono = ICONOS.find(([patron]) => patron.test(nombre))?.[1] ?? Package
  return createElement(icono, { size: tamano, 'aria-hidden': true })
}
