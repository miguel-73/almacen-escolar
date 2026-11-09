import { useRef, useState } from 'react'
import { Camera, Trash2, UserRound } from 'lucide-react'
import { api } from '../api/cliente'
import type { Usuario } from '../api/tipos'
import { comprimirImagen } from '../imagenes'
import { useSesion } from '../sesion'
import { AparienciaPersonal } from './AparienciaPersonal'
import { MiFirma } from './MiFirma'
import { Alerta, Avatar, Boton, Dialogo } from './ui'

/** Datos de quien está conectado: su foto (se ve en el menú y en el registro de actividad). */
export function DialogoPerfil({ alCerrar }: { alCerrar: () => void }) {
  const { usuario, actualizar } = useSesion()
  const campo = useRef<HTMLInputElement>(null)
  const [error, setError] = useState<string | null>(null)
  const [subiendo, setSubiendo] = useState(false)
  if (!usuario) return null

  async function cambiar(archivo: File | undefined) {
    if (!archivo) return
    setError(null)
    setSubiendo(true)
    try {
      const formulario = new FormData()
      formulario.append('foto', await comprimirImagen(archivo, 480, 0.88), 'foto.jpg')
      actualizar(await api.subir<Usuario>('/api/auth/yo/foto/', formulario))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSubiendo(false)
    }
  }

  async function quitar() {
    setError(null)
    try {
      actualizar(await api.borrar<Usuario>('/api/auth/yo/foto/'))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <Dialogo titulo="Mi perfil" icono={UserRound} subtitulo={usuario.rol_nombre} alCerrar={alCerrar} acciones={<Boton onClick={alCerrar}>Cerrar</Boton>}>
      <div className="perfil">
        <Avatar nombre={usuario.nombre} foto={usuario.foto} tamano={96} />
        <div>
          <strong>{usuario.nombre}</strong>
          <span className="tenue">@{usuario.usuario}</span>
          <div className="acciones">
            <Boton variante="primario" icono={Camera} cargando={subiendo && 'Subiendo…'} onClick={() => campo.current?.click()}>
              {usuario.foto ? 'Cambiar foto' : 'Subir foto'}
            </Boton>
            {usuario.foto && (
              <Boton variante="enlace" icono={Trash2} onClick={quitar}>
                Quitar
              </Boton>
            )}
          </div>
        </div>
        <input ref={campo} type="file" accept="image/*" hidden onChange={(e) => cambiar(e.target.files?.[0])} />
      </div>
      {error && <Alerta tipo="error">{error}</Alerta>}
      <AparienciaPersonal />
      <MiFirma />
    </Dialogo>
  )
}
