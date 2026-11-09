import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowLeftRight, History, LogIn, QrCode } from 'lucide-react'
import { Navigate, useSearchParams } from 'react-router'
import { Marca } from '../componentes/Marca'
import { Alerta, Boton, CampoTexto, Tarjeta } from '../componentes/ui'
import { useSesion } from '../sesion'

function destinoSeguro(siguiente: string | null): string {
  return siguiente?.startsWith('/') && !siguiente.startsWith('//') ? siguiente : '/'
}

export default function Entrar() {
  // Antes de iniciar sesión no se muestra de qué colegio es el sistema.
  useEffect(() => {
    document.title = 'Almacén Escolar'
  }, [])
  const { usuario, entrar } = useSesion()
  const [parametros] = useSearchParams()
  const [nombre, setNombre] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={destinoSeguro(parametros.get('siguiente'))} replace />

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      await entrar(nombre.trim(), clave)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="escena">
      <div className="escena-luces" aria-hidden>
        <span />
        <span />
        <span />
        <span />
      </div>
      <div className="entrar">
        <div className="entrar-presentacion">
          <Marca />
          <h1>El inventario del colegio, en orden y a la mano.</h1>
          <p>Bienes con código y rótulo, préstamos con fecha de devolución y el historial de cada equipo.</p>
          <ul className="entrar-puntos">
            <li>
              <QrCode size={16} aria-hidden /> Rótulos con QR
            </li>
            <li>
              <ArrowLeftRight size={16} aria-hidden /> Préstamos y devoluciones
            </li>
            <li>
              <History size={16} aria-hidden /> Historial de cada bien
            </li>
          </ul>
        </div>
        <Tarjeta variante="vidrio" alEnviar={enviar} className="entrar-tarjeta">
          <div>
            <h2>Iniciar sesión</h2>
            <p className="tenue">Ingrese con su usuario del colegio.</p>
          </div>
          <CampoTexto
            etiqueta="Usuario"
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
            autoComplete="username"
            required
            autoFocus
          />
          <CampoTexto
            etiqueta="Clave"
            type="password"
            value={clave}
            onChange={(e) => setClave(e.target.value)}
            autoComplete="current-password"
            required
          />
          {error && <Alerta tipo="error">{error}</Alerta>}
          <Boton type="submit" variante="primario" icono={LogIn} cargando={enviando && 'Entrando…'}>
            Entrar
          </Boton>
        </Tarjeta>
      </div>
    </div>
  )
}
