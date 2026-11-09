import { useContador } from '../animacion'
import { formatear } from '../utilidades'

/** Cifra que cuenta hasta su valor cada vez que cambia. */
export function CifraAnimada({ valor, pesos }: { valor: number; pesos?: boolean }) {
  const vivo = useContador(valor)
  return <>{pesos ? formatear.pesos(Math.round(vivo)) : formatear.numero(Math.round(vivo))}</>
}
