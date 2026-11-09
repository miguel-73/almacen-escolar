import { api } from './api/cliente'
import type { Apariencia, Usuario } from './api/tipos'
import { useSesion } from './sesion'

const POR_DEFECTO: Apariencia = { color: '', tema: 'auto', menu_plegado: false }

/** La apariencia de quien está conectado: se ve al instante y se guarda en su usuario. */
export function useApariencia() {
  const { usuario, actualizar } = useSesion()
  const apariencia = usuario?.apariencia ?? POR_DEFECTO

  async function cambiar(cambio: Partial<Apariencia>) {
    if (!usuario) return
    actualizar({ ...usuario, apariencia: { ...apariencia, ...cambio } })
    try {
      actualizar(await api.patch<Usuario>('/api/auth/yo/apariencia/', cambio))
    } catch {
      actualizar(usuario)
    }
  }

  return { apariencia, cambiar }
}
