import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Camera, LoaderCircle, Trash2, X } from 'lucide-react'
import { api } from '../api/cliente'
import type { BienDetalle } from '../api/tipos'
import { comprimirImagen } from '../imagenes'
import { IconoCategoria } from './IconoCategoria'

type Props = { bien: BienDetalle; puedeCambiar: boolean; alCambiar: () => void   /** Quitar la foto es eliminar: va con su propio permiso. */
  puedeQuitar?: boolean
}

/**
 * Foto del bien en la ficha. Sin foto muestra el ícono de su categoría.
 * Tocarla la amplía; quien opera el inventario la toma con la cámara del celular o la quita.
 */
export function FotoBien({ bien, puedeCambiar, puedeQuitar = false, alCambiar }: Props) {
  const selector = useRef<HTMLInputElement>(null)
  const [ampliada, setAmpliada] = useState(false)
  const [subiendo, setSubiendo] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const ruta = `/api/inventario/bienes/${encodeURIComponent(bien.codigo)}/foto/`

  useEffect(() => {
    if (!ampliada) return
    const tecla = (e: KeyboardEvent) => e.key === 'Escape' && setAmpliada(false)
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [ampliada])

  async function subir(archivo: File | undefined) {
    if (!archivo) return
    setSubiendo(true)
    setError(null)
    try {
      const formulario = new FormData()
      formulario.append('foto', await comprimirImagen(archivo), `${bien.codigo}.jpg`)
      await api.subir(ruta, formulario)
      alCambiar()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSubiendo(false)
      if (selector.current) selector.current.value = ''
    }
  }

  async function quitar() {
    if (!window.confirm('¿Quitar la foto de este bien?')) return
    setSubiendo(true)
    try {
      await api.borrar(ruta)
      alCambiar()
    } finally {
      setSubiendo(false)
    }
  }

  return (
    <div className="ficha-foto-marco">
      {bien.foto ? (
        <button type="button" className="ficha-foto" onClick={() => setAmpliada(true)} aria-label="Ampliar la foto">
          <img src={bien.foto} alt={bien.nombre} />
        </button>
      ) : (
        <span className="ficha-icono">
          <IconoCategoria nombre={bien.categoria_nombre} tamano={34} />
        </span>
      )}
      {puedeCambiar && (
        <span className="ficha-foto-botones">
          <button type="button" title={bien.foto ? 'Cambiar la foto' : 'Tomar una foto'} onClick={() => selector.current?.click()} disabled={subiendo}>
            {subiendo ? <LoaderCircle size={15} className="girando" aria-hidden /> : <Camera size={15} aria-hidden />}
          </button>
          {bien.foto && puedeQuitar && (
            <button type="button" title="Quitar la foto" onClick={quitar} disabled={subiendo}>
              <Trash2 size={15} aria-hidden />
            </button>
          )}
        </span>
      )}
      <input
        ref={selector}
        type="file"
        accept="image/*"
        capture="environment"
        hidden
        onChange={(e) => subir(e.target.files?.[0])}
      />
      {error && <span className="ficha-foto-error">{error}</span>}
      {ampliada &&
        bien.foto &&
        createPortal(
          <div className="foto-ampliada" role="dialog" aria-label={bien.nombre} onClick={() => setAmpliada(false)}>
            <img src={bien.foto} alt={bien.nombre} />
            <button type="button" aria-label="Cerrar" onClick={() => setAmpliada(false)}>
              <X size={22} aria-hidden />
            </button>
          </div>,
          document.body,
        )}
    </div>
  )
}
