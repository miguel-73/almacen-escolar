import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ImageUp, PenLine, Save, Signature, Trash2, X } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import { useCarga } from '../utilidades'
import type { ControlPad } from './Firmas'
import { PadFirma } from './Firmas'
import { Alerta, Boton, CampoTexto, EstadoCarga } from './ui'

type Modo = 'ver' | 'dibujar' | 'subir'

/** La firma guardada de quien está conectado: dibujarla o subir una foto del papel firmado. */
export function MiFirma() {
  const carga = useCarga(() => api.get<{ firma: string | null }>('/api/firmas/mi-firma/'), [])
  const [firma, setFirma] = useState<string | null | undefined>(undefined)
  const [modo, setModo] = useState<Modo>('ver')
  const [archivo, setArchivo] = useState<File | null>(null)
  const [vista, setVista] = useState<string | null>(null)
  const [clave, setClave] = useState('')
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [guardando, setGuardando] = useState(false)
  const [aviso, setAviso] = useState<string | null>(null)
  const pad = useRef<ControlPad>(null)
  const selector = useRef<HTMLInputElement>(null)
  const actual = firma === undefined ? carga.datos?.firma : firma

  useEffect(() => {
    if (!archivo) return
    const url = URL.createObjectURL(archivo)
    setVista(url)
    return () => URL.revokeObjectURL(url)
  }, [archivo])

  function cambiarModo(nuevo: Modo) {
    setModo(nuevo)
    setErrores({})
    setAviso(null)
    setClave('')
    setArchivo(null)
    setVista(null)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setErrores({})
    let cuerpo: FormData | { clave: string; imagen: string }
    if (modo === 'dibujar') {
      const imagen = pad.current?.imagen()
      if (!imagen) return setErrores({ imagen: ['Dibuje su firma en el recuadro.'] })
      cuerpo = { clave, imagen }
    } else {
      if (!archivo) return setErrores({ imagen: ['Elija la foto o el escaneo de su firma.'] })
      cuerpo = new FormData()
      cuerpo.append('clave', clave)
      cuerpo.append('archivo', archivo)
    }
    setGuardando(true)
    try {
      const respuesta =
        cuerpo instanceof FormData
          ? await api.subir<{ firma: string }>('/api/firmas/mi-firma/', cuerpo)
          : await api.post<{ firma: string }>('/api/firmas/mi-firma/', cuerpo)
      setFirma(respuesta.firma)
      cambiarModo('ver')
      setAviso('Firma guardada. Al firmar un acta puede usarla con un toque y su clave.')
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  async function quitar() {
    if (!window.confirm('¿Quitar su firma guardada?')) return
    await api.eliminar('/api/firmas/mi-firma/')
    setFirma(null)
    setAviso('Se quitó su firma guardada.')
  }

  const mensajes = [...(errores.detail ?? []), ...(errores.imagen ?? []), ...(errores.archivo ?? [])]

  return (
    <section className="mi-firma">
      <h3>
        <Signature size={17} aria-hidden /> Mi firma
      </h3>
      <EstadoCarga cargando={carga.cargando && firma === undefined} error={carga.error} />
      {modo === 'ver' ? (
        <>
          <div className={`mi-firma-hoja ${actual ? '' : 'vacia'}`}>
            {actual ? <img src={actual} alt="Su firma guardada" /> : <span className="tenue">Todavía no tiene una firma guardada.</span>}
          </div>
          <div className="acciones">
            <Boton variante={actual ? 'secundario' : 'primario'} icono={PenLine} onClick={() => cambiarModo('dibujar')}>
              Dibujarla
            </Boton>
            <Boton icono={ImageUp} onClick={() => cambiarModo('subir')}>
              Subir imagen
            </Boton>
            {actual && (
              <Boton variante="enlace" icono={Trash2} onClick={quitar}>
                Quitar
              </Boton>
            )}
          </div>
        </>
      ) : (
        <form className="mi-firma-editor" onSubmit={guardar}>
          {modo === 'dibujar' ? (
            <div className="firmar-lienzo">
              <PadFirma ref={pad} />
              <span className="firmar-guia" aria-hidden>
                Firme aquí
              </span>
            </div>
          ) : (
            <button type="button" className={`mi-firma-subir ${vista ? 'con-imagen' : ''}`} onClick={() => selector.current?.click()}>
              {vista ? (
                <img src={vista} alt="Imagen elegida" />
              ) : (
                <>
                  <ImageUp size={26} aria-hidden />
                  <strong>Elegir foto o escaneo</strong>
                  <span className="tenue">Firme en una hoja blanca con tinta oscura y tómele una foto. El fondo se quita solo.</span>
                </>
              )}
            </button>
          )}
          <input ref={selector} type="file" accept="image/*" hidden onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} />
          <CampoTexto
            etiqueta="Su clave"
            type="password"
            autoComplete="current-password"
            required
            ayuda="Cambiar la firma pide la clave, igual que firmar."
            error={errores.clave?.join(' ')}
            value={clave}
            onChange={(e) => setClave(e.target.value)}
          />
          {mensajes.length > 0 && <Alerta tipo="error">{mensajes.join(' ')}</Alerta>}
          <div className="acciones">
            <Boton type="submit" variante="primario" icono={Save} cargando={guardando && 'Guardando…'}>
              Guardar firma
            </Boton>
            {modo === 'dibujar' && (
              <Boton variante="enlace" onClick={() => pad.current?.limpiar()}>
                Borrar trazo
              </Boton>
            )}
            <Boton variante="enlace" icono={X} onClick={() => cambiarModo('ver')}>
              Cancelar
            </Boton>
          </div>
        </form>
      )}
      {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
    </section>
  )
}
