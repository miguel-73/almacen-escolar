import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Check, ImagePlus, Palette, School, Trash2 } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import type { Institucion } from '../api/tipos'
import { aplicarColor, COLORES, restaurarColor } from '../colorMarca'
import { comprimirImagen } from '../imagenes'
import { useMarca } from '../marca'
import { Acciones, Alerta, Boton, CampoTexto, Tarjeta } from './ui'

/** Nombre, escudo y color del colegio. El color es el de quien no eligió uno propio en Mi perfil. */
export function FormularioColegio() {
  const { institucion, recargar } = useMarca()
  const selector = useRef<HTMLInputElement>(null)
  const [nombre, setNombre] = useState(institucion?.nombre ?? '')
  const [color, setColor] = useState(institucion?.color ?? COLORES[0].color)
  const [logo, setLogo] = useState<{ archivo: Blob; vista: string } | null>(null)
  const [quitarLogo, setQuitarLogo] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [aviso, setAviso] = useState<string | null>(null)
  const [base, setBase] = useState(institucion)
  if (institucion && institucion !== base) {
    // Llegaron (o se recargaron) los datos guardados: el formulario parte de ellos.
    setBase(institucion)
    setNombre(institucion.nombre)
    setColor(institucion.color)
  }

  // Al salir de la pantalla, cada quien vuelve a ver su color (el propio o el del colegio guardado).
  useEffect(() => () => restaurarColor(), [])

  function elegirColor(nuevo: string) {
    setColor(nuevo)
    aplicarColor(nuevo)
  }

  async function elegirLogo(archivo: File | undefined) {
    if (!archivo) return
    const comprimido = await comprimirImagen(archivo, 600, 0.9, 'image/png')
    setLogo({ archivo: comprimido, vista: URL.createObjectURL(comprimido) })
    setQuitarLogo(false)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setErrores({})
    setAviso(null)
    try {
      const formulario = new FormData()
      formulario.append('nombre', nombre)
      formulario.append('color', color)
      if (logo) formulario.append('logo', logo.archivo, 'logo.png')
      if (quitarLogo) formulario.append('quitar_logo', 'true')
      await api.subirCambios<Institucion>('/api/institucion/', formulario)
      setLogo(null)
      setQuitarLogo(false)
      recargar()
      setAviso('Listo. El sistema, los rótulos y los reportes ya usan estos datos.')
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  const vistaLogo = quitarLogo ? null : (logo?.vista ?? institucion?.logo ?? null)
  const cambios =
    nombre.trim() !== (institucion?.nombre ?? '') || color !== institucion?.color || Boolean(logo) || quitarLogo

  return (
    <Tarjeta titulo="Datos del colegio" icono={School} alEnviar={guardar} className="colegio">
      <div className="colegio-cuerpo">
        <div className="colegio-logo">
          <button type="button" className="colegio-logo-vista" onClick={() => selector.current?.click()} title="Subir el escudo">
            {vistaLogo ? <img src={vistaLogo} alt="Escudo del colegio" /> : <ImagePlus size={30} aria-hidden />}
          </button>
          <div className="colegio-logo-botones">
            <Boton tamano="pequeno" icono={ImagePlus} onClick={() => selector.current?.click()}>
              {vistaLogo ? 'Cambiar' : 'Subir escudo'}
            </Boton>
            {vistaLogo && (
              <Boton
                tamano="pequeno"
                variante="peligro"
                icono={Trash2}
                onClick={() => {
                  setLogo(null)
                  setQuitarLogo(true)
                }}
              >
                Quitar
              </Boton>
            )}
          </div>
          <input ref={selector} type="file" accept="image/*" hidden onChange={(e) => elegirLogo(e.target.files?.[0])} />
          {errores.logo && <span className="campo-error">{errores.logo.join(' ')}</span>}
        </div>
        <div className="colegio-datos">
          <CampoTexto
            etiqueta="Nombre del colegio"
            ayuda="Sale en los rótulos, las actas y los reportes."
            maxLength={150}
            required
            value={nombre}
            error={errores.nombre?.join(' ')}
            onChange={(e) => setNombre(e.target.value)}
          />
          <div className="campo">
            <span className="campo-etiqueta">
              <Palette size={14} aria-hidden /> Color del colegio
            </span>
            <span className="campo-ayuda">Lo ven quienes no eligieron uno propio en Mi perfil, y la pantalla de entrada.</span>
            <div className="colegio-colores" role="radiogroup" aria-label="Color del sistema">
              {COLORES.map((c) => (
                <button
                  key={c.color}
                  type="button"
                  role="radio"
                  aria-checked={color.toLowerCase() === c.color}
                  title={c.nombre}
                  style={{ background: c.color }}
                  onClick={() => elegirColor(c.color)}
                >
                  {color.toLowerCase() === c.color && <Check size={16} aria-hidden />}
                </button>
              ))}
              <label className="colegio-color-libre" title="Otro color (el del escudo)">
                <input type="color" value={color} onChange={(e) => elegirColor(e.target.value)} />
                <span>Otro</span>
              </label>
            </div>
            {errores.color && <span className="campo-error">{errores.color.join(' ')}</span>}
          </div>
          <div className="colegio-muestra" aria-hidden>
            <span className="colegio-muestra-boton">Botón principal</span>
            <span className="chip chip-info">Etiqueta</span>
            <span className="colegio-muestra-barra">
              <span />
            </span>
          </div>
        </div>
      </div>
      {errores.detail && <Alerta tipo="error">{errores.detail.join(' ')}</Alerta>}
      {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
      <Acciones>
        <Boton type="submit" variante="primario" cargando={guardando && 'Guardando…'} disabled={!cambios}>
          Guardar
        </Boton>
        {cambios && (
          <Boton
            onClick={() => {
              setNombre(institucion?.nombre ?? '')
              elegirColor(institucion?.color ?? COLORES[0].color)
              setLogo(null)
              setQuitarLogo(false)
            }}
          >
            Descartar
          </Boton>
        )}
      </Acciones>
    </Tarjeta>
  )
}
