import { useEffect, useImperativeHandle, useRef, useState } from 'react'
import type { FormEvent, PointerEvent, Ref } from 'react'
import { BadgeCheck, Eraser, LockKeyhole, PenLine, ShieldCheck } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import { formatear, useCarga } from '../utilidades'
import { Alerta, Boton, CampoTexto, Casilla, Chip, Dialogo, EstadoCarga } from './ui'

export type TipoFirmable = 'baja' | 'asignacion'

type EstadoFirmas = {
  documento: string
  numero: string
  mi_firma: string | null
  papeles: {
    papel: string
    nombre: string
    puedo_firmar: boolean
    firma: { firmante: string; fecha: string; codigo: string; imagen: string } | null
  }[]
}

export type ControlPad = { limpiar: () => void; imagen: () => string | null; vacio: () => boolean }

/** Lienzo para firmar con el dedo, el lápiz o el mouse. El trazo se suaviza y engrosa con la velocidad. */
export function PadFirma({ ref, alCambiar }: { ref?: Ref<ControlPad>; alCambiar?: (vacio: boolean) => void }) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const puntos = useRef<{ x: number; y: number; t: number }[]>([])
  const tinta = useRef(0)
  const avisar = useRef(alCambiar)
  useEffect(() => {
    avisar.current = alCambiar
  })

  useEffect(() => {
    const c = lienzo.current!
    const escala = window.devicePixelRatio || 1
    const caja = c.getBoundingClientRect()
    c.width = caja.width * escala
    c.height = caja.height * escala
    const ctx = c.getContext('2d')!
    ctx.scale(escala, escala)
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.strokeStyle = '#0b1d3a'
  }, [])

  useImperativeHandle(ref, () => ({
    limpiar() {
      const c = lienzo.current!
      c.getContext('2d')!.clearRect(0, 0, c.width, c.height)
      tinta.current = 0
      avisar.current?.(true)
    },
    imagen() {
      return tinta.current > 12 ? lienzo.current!.toDataURL('image/png') : null
    },
    vacio: () => tinta.current <= 12,
  }))

  function posicion(e: PointerEvent<HTMLCanvasElement>) {
    const caja = e.currentTarget.getBoundingClientRect()
    return { x: e.clientX - caja.left, y: e.clientY - caja.top, t: e.timeStamp }
  }

  function bajar(e: PointerEvent<HTMLCanvasElement>) {
    puntos.current = [posicion(e)]
    try {
      e.currentTarget.setPointerCapture(e.pointerId)
    } catch {
      /* Algunos punteros (lápices, emulados) no se pueden capturar: se dibuja igual. */
    }
  }

  function mover(e: PointerEvent<HTMLCanvasElement>) {
    if (!puntos.current.length) return
    const ctx = e.currentTarget.getContext('2d')!
    const nuevo = posicion(e)
    const [a, b] = [puntos.current.at(-2) ?? puntos.current[0], puntos.current.at(-1)!]
    const velocidad = Math.hypot(nuevo.x - b.x, nuevo.y - b.y) / Math.max(1, nuevo.t - b.t)
    ctx.lineWidth = Math.max(1.4, Math.min(3.6, 3.8 - velocidad * 1.6)) * (e.pressure > 0 && e.pointerType === 'pen' ? 0.6 + e.pressure : 1)
    // Curva por los puntos medios: el trazo sale suave aunque el puntero salte.
    ctx.beginPath()
    ctx.moveTo((a.x + b.x) / 2, (a.y + b.y) / 2)
    ctx.quadraticCurveTo(b.x, b.y, (b.x + nuevo.x) / 2, (b.y + nuevo.y) / 2)
    ctx.stroke()
    puntos.current.push(nuevo)
    tinta.current += 1
    if (tinta.current === 13) avisar.current?.(false)
  }

  return (
    <canvas
      ref={lienzo}
      className="pad-firma"
      onPointerDown={bajar}
      onPointerMove={mover}
      onPointerUp={() => (puntos.current = [])}
      onPointerCancel={() => (puntos.current = [])}
      aria-label="Espacio para firmar"
    />
  )
}

/** Firmar un papel: dibujar (o usar la firma guardada) y confirmar con la clave propia. */
function Firmar({
  tipo,
  id,
  papel,
  miFirma,
  alFirmar,
  alCancelar,
}: {
  tipo: TipoFirmable
  id: number
  papel: EstadoFirmas['papeles'][number]
  miFirma: string | null
  alFirmar: (estado: EstadoFirmas) => void
  alCancelar: () => void
}) {
  const pad = useRef<ControlPad>(null)
  const [usarGuardada, setUsarGuardada] = useState(Boolean(miFirma))
  const [guardar, setGuardar] = useState(!miFirma)
  const [vacio, setVacio] = useState(true)
  const [clave, setClave] = useState('')
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [firmando, setFirmando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setErrores({})
    const imagen = usarGuardada ? '' : pad.current?.imagen()
    if (!usarGuardada && !imagen) {
      setErrores({ imagen: ['Dibuje su firma en el recuadro.'] })
      return
    }
    setFirmando(true)
    try {
      alFirmar(await api.post<EstadoFirmas>(`/api/firmas/${tipo}/${id}/`, { papel: papel.papel, clave, imagen, usar_guardada: usarGuardada, guardar }))
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setFirmando(false)
    }
  }

  const mensajes = [...(errores.detail ?? []), ...(errores.imagen ?? []), ...(errores.papel ?? [])]
  return (
    <form className="firmar" onSubmit={enviar}>
      <h3>
        <PenLine size={16} aria-hidden /> Firmar como {papel.nombre}
      </h3>
      {usarGuardada && miFirma ? (
        <div className="firmar-guardada">
          <img src={miFirma} alt="Su firma guardada" />
          <button type="button" className="enlace" onClick={() => setUsarGuardada(false)}>
            Dibujar otra
          </button>
        </div>
      ) : (
        <>
          <div className="firmar-lienzo">
            <PadFirma ref={pad} alCambiar={setVacio} />
            <span className="firmar-guia" aria-hidden>
              Firme aquí
            </span>
            <button type="button" className="firmar-borrar" onClick={() => pad.current?.limpiar()} disabled={vacio} title="Borrar">
              <Eraser size={16} />
            </button>
          </div>
          <div className="acciones">
            <Casilla etiqueta="Guardar esta firma para las próximas actas" marcada={guardar} alCambiar={setGuardar} />
            {miFirma && (
              <button type="button" className="enlace" onClick={() => setUsarGuardada(true)}>
                Usar mi firma guardada
              </button>
            )}
          </div>
        </>
      )}
      <CampoTexto
        etiqueta="Su clave"
        type="password"
        autoComplete="current-password"
        required
        ayuda="Confirma que es usted quien firma. La firma queda sellada con el contenido del acta."
        error={errores.clave?.join(' ')}
        value={clave}
        onChange={(e) => setClave(e.target.value)}
      />
      {mensajes.length > 0 && <Alerta tipo="error">{mensajes.join(' ')}</Alerta>}
      <div className="acciones">
        <Boton type="submit" variante="primario" icono={LockKeyhole} cargando={firmando && 'Firmando…'}>
          Firmar
        </Boton>
        <Boton onClick={alCancelar}>Cancelar</Boton>
      </div>
    </form>
  )
}

/** Las firmas de un acta: quién falta, quién ya firmó (con su código) y firmar si le corresponde. */
export function DialogoFirmas({ tipo, id, alCerrar, alCambiar }: { tipo: TipoFirmable; id: number; alCerrar: () => void; alCambiar?: () => void }) {
  const carga = useCarga(() => api.get<EstadoFirmas>(`/api/firmas/${tipo}/${id}/`), [tipo, id])
  const [estado, setEstado] = useState<EstadoFirmas | null>(null)
  const [firmando, setFirmando] = useState<string | null>(null)
  const datos = estado ?? carga.datos
  const hechas = datos?.papeles.filter((p) => p.firma).length ?? 0

  return (
    <Dialogo
      titulo="Firmas del acta"
      icono={ShieldCheck}
      subtitulo={datos ? `${datos.numero} · ${hechas} de ${datos.papeles.length} firmas` : undefined}
      alCerrar={alCerrar}
      acciones={<Boton onClick={alCerrar}>Cerrar</Boton>}
    >
      <EstadoCarga cargando={carga.cargando && !datos} error={carga.error} />
      {datos && (
        <>
          <div className="firmas-avance" aria-hidden>
            <span style={{ transform: `scaleX(${datos.papeles.length ? hechas / datos.papeles.length : 0})` }} />
          </div>
          <ul className="firmas-papeles">
            {datos.papeles.map((p) => (
              <li key={p.papel} className={p.firma ? 'firmado' : ''}>
                <div className="firmas-papel-cabeza">
                  <span>
                    <strong>{p.nombre}</strong>
                    {p.firma ? (
                      <small className="tenue">
                        {p.firma.firmante} · {formatear.fechaHora(p.firma.fecha)}
                      </small>
                    ) : (
                      <small className="tenue">Sin firmar</small>
                    )}
                  </span>
                  {p.firma ? (
                    <Chip tono="bueno" punto>
                      Firmado
                    </Chip>
                  ) : p.puedo_firmar && firmando !== p.papel ? (
                    <Boton variante="primario" tamano="pequeno" icono={PenLine} onClick={() => setFirmando(p.papel)}>
                      Firmar
                    </Boton>
                  ) : (
                    <Chip tono="neutro">Pendiente</Chip>
                  )}
                </div>
                {p.firma && (
                  <div className="firmas-trazo">
                    <img src={p.firma.imagen} alt={`Firma de ${p.firma.firmante}`} />
                    <span className="codigo">
                      <BadgeCheck size={13} aria-hidden /> {p.firma.codigo}
                    </span>
                  </div>
                )}
                {firmando === p.papel && (
                  <Firmar
                    tipo={tipo}
                    id={id}
                    papel={p}
                    miFirma={datos.mi_firma}
                    alCancelar={() => setFirmando(null)}
                    alFirmar={(nuevo) => {
                      setEstado(nuevo)
                      setFirmando(null)
                      alCambiar?.()
                    }}
                  />
                )}
              </li>
            ))}
          </ul>
          <p className="tenue firmas-nota">
            Cada firma queda con la fecha, la huella del contenido del acta y un código. Cualquiera puede comprobarla en {window.location.origin}/verificar.
          </p>
        </>
      )}
    </Dialogo>
  )
}
