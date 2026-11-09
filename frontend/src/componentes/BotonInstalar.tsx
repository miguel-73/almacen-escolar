import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'

/** El evento que da Chrome/Edge/Android cuando la app se puede instalar (no está en los tipos de TS). */
type PedidoInstalacion = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> }

/**
 * "Instalar app" en el menú: deja el sistema en la pantalla de inicio del celular o como app del computador.
 * Solo aparece cuando el navegador lo permite y la app todavía no está instalada.
 */
export function BotonInstalar() {
  const [pedido, setPedido] = useState<PedidoInstalacion | null>(null)

  useEffect(() => {
    const alPoder = (evento: Event) => {
      evento.preventDefault()
      setPedido(evento as PedidoInstalacion)
    }
    const alInstalar = () => setPedido(null)
    window.addEventListener('beforeinstallprompt', alPoder)
    window.addEventListener('appinstalled', alInstalar)
    return () => {
      window.removeEventListener('beforeinstallprompt', alPoder)
      window.removeEventListener('appinstalled', alInstalar)
    }
  }, [])

  if (!pedido) return null
  return (
    <button
      type="button"
      className="lateral-instalar"
      onClick={async () => {
        await pedido.prompt()
        await pedido.userChoice
        setPedido(null)
      }}
    >
      <Download size={16} aria-hidden />
      <span>
        <strong>Instalar app</strong>
        <small>Ábrala como una aplicación</small>
      </span>
    </button>
  )
}
