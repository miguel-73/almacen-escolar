import { useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowDownToLine, ArrowUpFromLine, ClipboardCheck, ClipboardX, History, Minus, Plus, Scale, Send, ShoppingBasket } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import type { Consumible, MovimientoConsumible, SolicitudConsumibles, Solicitante, Ubicacion } from '../api/tipos'
import { GRUPOS_CONSUMIBLE } from '../api/tipos'
import { formatear, opcionesDe, relativo, useCarga } from '../utilidades'
import { Alerta, Boton, CampoArea, CampoSelector, CampoTexto, Campos, Dialogo, EstadoCarga, Vacio } from './ui'

const mensajeDe = (e: unknown) =>
  e instanceof ErrorApi ? Object.values(e.campos).flat().join(' ') : (e as Error).message

/* ------------------------------------------------------------ nuevo consumible */

export function DialogoNuevoConsumible({ alCerrar, alGuardar }: { alCerrar: () => void; alGuardar: () => void }) {
  const ubicaciones = useCarga(() => api.get<Ubicacion[]>('/api/inventario/ubicaciones/'), [])
  const [datos, setDatos] = useState({ nombre: '', grupo: 'papeleria', unidad: '', ubicacion: '', minimo: '5', existencia_inicial: '0' })
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [guardando, setGuardando] = useState(false)
  const campo = (nombre: keyof typeof datos) => ({
    value: datos[nombre],
    error: errores[nombre]?.join(' '),
    onChange: (e: { target: { value: string } }) => setDatos({ ...datos, [nombre]: e.target.value }),
  })

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setErrores({})
    try {
      await api.post('/api/consumibles/', {
        ...datos,
        ubicacion: Number(datos.ubicacion),
        minimo: Number(datos.minimo),
        existencia_inicial: Number(datos.existencia_inicial),
      })
      alGuardar()
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Dialogo
      titulo="Nuevo consumible"
      icono={ShoppingBasket}
      subtitulo="Lo que se gasta y se cuenta por cantidad: papel, marcadores, jabón…"
      alCerrar={alCerrar}
      alEnviar={guardar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" cargando={guardando && 'Guardando…'}>
            Crear
          </Boton>
        </>
      }
    >
      <Campos>
        <CampoTexto etiqueta="Nombre" required maxLength={150} placeholder="Resma de papel carta" {...campo('nombre')} />
        <CampoSelector etiqueta="Grupo" opciones={GRUPOS_CONSUMIBLE} {...campo('grupo')} />
        <CampoTexto etiqueta="Se cuenta por" required maxLength={40} placeholder="Resma, Caja x 12, Galón" {...campo('unidad')} />
        <CampoSelector
          etiqueta="Dónde se guarda"
          vacia="Seleccione"
          required
          opciones={opcionesDe(ubicaciones.datos ?? [], (u) => `${u.sede_nombre} / ${u.nombre}`)}
          {...campo('ubicacion')}
        />
        <CampoTexto etiqueta="Mínimo" type="number" min={0} required ayuda="Por debajo de esto, hay que pedir." {...campo('minimo')} />
        <CampoTexto etiqueta="Hay ahora" type="number" min={0} ayuda="Queda como primera entrada del historial." {...campo('existencia_inicial')} />
      </Campos>
      {errores.detail && <Alerta tipo="error">{errores.detail.join(' ')}</Alerta>}
    </Dialogo>
  )
}

/* ------------------------------------------------------------ entrada, salida o ajuste */

type TipoMovimiento = MovimientoConsumible['tipo']

const TIPOS: Record<TipoMovimiento, { titulo: string; icono: typeof Plus; ayuda: string; boton: string }> = {
  entrada: { titulo: 'Entrada', icono: ArrowDownToLine, ayuda: 'Llegó una compra o una donación.', boton: 'Sumar' },
  salida: { titulo: 'Salida', icono: ArrowUpFromLine, ayuda: 'Se entregó a alguien sin solicitud previa.', boton: 'Descontar' },
  ajuste: { titulo: 'Ajuste por conteo', icono: Scale, ayuda: 'Se contó y hay una cantidad distinta.', boton: 'Ajustar' },
}

export function DialogoMovimiento({
  consumible,
  tipoInicial,
  alCerrar,
  alGuardar,
}: {
  consumible: Consumible
  tipoInicial: TipoMovimiento
  alCerrar: () => void
  alGuardar: () => void
}) {
  const [tipo, setTipo] = useState<TipoMovimiento>(tipoInicial)
  const [cantidad, setCantidad] = useState(tipoInicial === 'ajuste' ? String(consumible.existencia) : '1')
  const [detalle, setDetalle] = useState('')
  const [receptor, setReceptor] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)
  const personas = useCarga(
    () => (tipo === 'salida' ? api.get<Solicitante[]>('/api/prestamos/solicitantes/') : Promise.resolve([])),
    [tipo],
  )
  const numero = Number(cantidad) || 0
  const resultado = tipo === 'entrada' ? consumible.existencia + numero : tipo === 'salida' ? consumible.existencia - numero : numero
  const Icono = TIPOS[tipo].icono

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      await api.post(`/api/consumibles/${consumible.id}/movimiento/`, {
        tipo,
        cantidad: numero,
        detalle,
        receptor: receptor ? Number(receptor) : null,
      })
      alGuardar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Dialogo
      titulo={consumible.nombre}
      icono={Icono}
      subtitulo={`${consumible.unidad} · ${consumible.ubicacion_nombre}`}
      alCerrar={alCerrar}
      alEnviar={guardar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" icono={Icono} cargando={guardando && 'Guardando…'} disabled={resultado < 0}>
            {TIPOS[tipo].boton}
          </Boton>
        </>
      }
    >
      <div className="consumo-tipos" role="radiogroup" aria-label="Tipo de movimiento">
        {(Object.keys(TIPOS) as TipoMovimiento[]).map((t) => {
          const IconoTipo = TIPOS[t].icono
          return (
            <button
              key={t}
              type="button"
              role="radio"
              aria-checked={tipo === t}
              className={`consumo-tipo tipo-${t} ${tipo === t ? 'activo' : ''}`}
              onClick={() => {
                setTipo(t)
                setCantidad(t === 'ajuste' ? String(consumible.existencia) : '1')
              }}
            >
              <IconoTipo size={18} aria-hidden />
              {TIPOS[t].titulo}
            </button>
          )
        })}
      </div>
      <p className="tenue consumo-ayuda">{TIPOS[tipo].ayuda}</p>
      <div className="consumo-cantidad">
        <button type="button" onClick={() => setCantidad(String(Math.max(0, numero - 1)))} aria-label="Menos">
          <Minus size={18} aria-hidden />
        </button>
        <input
          type="number"
          min={0}
          inputMode="numeric"
          value={cantidad}
          onChange={(e) => setCantidad(e.target.value)}
          aria-label={tipo === 'ajuste' ? 'Cantidad contada' : 'Cantidad'}
        />
        <button type="button" onClick={() => setCantidad(String(numero + 1))} aria-label="Más">
          <Plus size={18} aria-hidden />
        </button>
      </div>
      <p className={`consumo-resultado ${resultado < 0 ? 'negativo' : ''}`}>
        Hay <strong>{consumible.existencia}</strong> → quedarán <strong>{resultado}</strong> {consumible.unidad.toLowerCase()}
      </p>
      {tipo === 'salida' && (
        <CampoSelector
          etiqueta="Quién lo recibe"
          vacia="Sin registrar"
          opciones={(personas.datos ?? []).map((p) => ({ valor: p.id, nombre: p.nombre }))}
          value={receptor}
          onChange={(e) => setReceptor(e.target.value)}
        />
      )}
      <CampoTexto
        etiqueta={tipo === 'ajuste' ? 'Motivo del ajuste' : 'Detalle'}
        required={tipo === 'ajuste'}
        maxLength={255}
        placeholder={tipo === 'entrada' ? 'Factura FE-1234' : tipo === 'ajuste' ? 'Conteo de fin de mes' : 'Opcional'}
        value={detalle}
        onChange={(e) => setDetalle(e.target.value)}
      />
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/* ------------------------------------------------------------ historial */

export function DialogoHistorial({ consumible, alCerrar }: { consumible: Consumible; alCerrar: () => void }) {
  const movimientos = useCarga(
    () => api.get<MovimientoConsumible[]>(`/api/consumibles/${consumible.id}/movimientos/`),
    [consumible.id],
  )
  return (
    <Dialogo titulo={consumible.nombre} icono={History} subtitulo="Historial de entradas, salidas y ajustes" alCerrar={alCerrar}>
      <EstadoCarga cargando={movimientos.cargando} error={movimientos.error} />
      {movimientos.datos && (
        <ol className="consumo-historial">
          {movimientos.datos.map((m) => (
            <li key={m.id} className={`mov-${m.tipo}`}>
              <span className="consumo-historial-cambio">{m.cantidad > 0 ? `+${m.cantidad}` : m.cantidad}</span>
              <span className="consumo-historial-texto">
                <strong>
                  {m.tipo_nombre}
                  {m.receptor_nombre && ` a ${m.receptor_nombre}`}
                </strong>
                <span className="tenue">
                  {[m.detalle, m.usuario_nombre, relativo(m.fecha)].filter(Boolean).join(' · ')}
                </span>
              </span>
              <span className="consumo-historial-saldo" title="Quedó">
                {m.existencia}
              </span>
            </li>
          ))}
        </ol>
      )}
      {movimientos.datos?.length === 0 && <Vacio>Sin movimientos.</Vacio>}
    </Dialogo>
  )
}

/* ------------------------------------------------------------ enviar solicitud (docente) */

export type Pedido = { consumible: Consumible; cantidad: number }

export function DialogoSolicitud({
  pedidos,
  alCambiar,
  alCerrar,
  alEnviar,
}: {
  pedidos: Pedido[]
  alCambiar: (pedidos: Pedido[]) => void
  alCerrar: () => void
  alEnviar: () => void
}) {
  const [observaciones, setObservaciones] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      await api.post('/api/consumibles/solicitudes/', {
        items: pedidos.map((p) => ({ consumible: p.consumible.id, cantidad: p.cantidad })),
        observaciones,
      })
      alEnviar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setEnviando(false)
    }
  }

  const cambiar = (id: number, cantidad: number) =>
    alCambiar(cantidad <= 0 ? pedidos.filter((p) => p.consumible.id !== id) : pedidos.map((p) => (p.consumible.id === id ? { ...p, cantidad } : p)))

  return (
    <Dialogo
      titulo="Mi solicitud"
      icono={Send}
      subtitulo="El almacén la revisa y le avisa cuando esté lista para recoger."
      alCerrar={alCerrar}
      alEnviar={enviar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Seguir eligiendo</Boton>
          <Boton type="submit" variante="primario" icono={Send} cargando={enviando && 'Enviando…'} disabled={!pedidos.length}>
            Enviar solicitud
          </Boton>
        </>
      }
    >
      <ul className="consumo-pedido">
        {pedidos.map((p) => (
          <li key={p.consumible.id}>
            <span>
              <strong>{p.consumible.nombre}</strong>
              <span className="tenue">{p.consumible.unidad}</span>
            </span>
            <span className="consumo-cantidad pequena">
              <button type="button" onClick={() => cambiar(p.consumible.id, p.cantidad - 1)} aria-label="Menos">
                <Minus size={14} aria-hidden />
              </button>
              <input
                type="number"
                min={1}
                value={p.cantidad}
                onChange={(e) => cambiar(p.consumible.id, Number(e.target.value) || 0)}
                aria-label={`Cantidad de ${p.consumible.nombre}`}
              />
              <button type="button" onClick={() => cambiar(p.consumible.id, p.cantidad + 1)} aria-label="Más">
                <Plus size={14} aria-hidden />
              </button>
            </span>
          </li>
        ))}
      </ul>
      {!pedidos.length && <Vacio>No hay nada en la solicitud.</Vacio>}
      <CampoArea etiqueta="Para qué" placeholder="Evaluaciones de 8.º, taller de manualidades…" rows={2} maxLength={255} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/* ------------------------------------------------------------ despachar o rechazar (almacén) */

export function DialogoDespacho({
  solicitud,
  alCerrar,
  alGuardar,
}: {
  solicitud: SolicitudConsumibles
  alCerrar: () => void
  alGuardar: () => void
}) {
  const [entregas, setEntregas] = useState<Record<number, number>>(() =>
    Object.fromEntries(solicitud.items.map((i) => [i.id, Math.min(i.cantidad, i.disponible)])),
  )
  const [nota, setNota] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)
  const parcial = solicitud.items.some((i) => (entregas[i.id] ?? 0) < i.cantidad)

  async function despachar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      await api.post(`/api/consumibles/solicitudes/${solicitud.id}/despachar/`, {
        entregas: solicitud.items.map((i) => ({ item: i.id, cantidad: entregas[i.id] ?? 0 })),
        nota,
      })
      alGuardar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Dialogo
      titulo={`Despachar a ${solicitud.solicitante_nombre}`}
      icono={ClipboardCheck}
      subtitulo={solicitud.observaciones || `Solicitud #${solicitud.id} · ${relativo(solicitud.creada)}`}
      alCerrar={alCerrar}
      alEnviar={despachar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" icono={ClipboardCheck} cargando={guardando && 'Despachando…'}>
            {parcial ? 'Despachar lo que hay' : 'Despachar todo'}
          </Boton>
        </>
      }
    >
      <ul className="consumo-pedido">
        {solicitud.items.map((i) => (
          <li key={i.id}>
            <span>
              <strong>{i.consumible_nombre}</strong>
              <span className={i.disponible < i.cantidad ? 'consumo-falta' : 'tenue'}>
                Pidió {i.cantidad} · hay {i.disponible} {i.unidad.toLowerCase()}
              </span>
            </span>
            <span className="consumo-cantidad pequena">
              <input
                type="number"
                min={0}
                max={Math.min(i.cantidad, i.disponible)}
                value={entregas[i.id] ?? 0}
                onChange={(e) => setEntregas({ ...entregas, [i.id]: Math.max(0, Number(e.target.value) || 0) })}
                aria-label={`Entregar de ${i.consumible_nombre}`}
              />
            </span>
          </li>
        ))}
      </ul>
      {parcial && <Alerta tipo="aviso">Se entrega menos de lo pedido: el historial lo registra tal cual.</Alerta>}
      <CampoTexto etiqueta="Nota para quien pidió" maxLength={255} placeholder="Opcional" value={nota} onChange={(e) => setNota(e.target.value)} />
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

export function DialogoRechazo({
  solicitud,
  alCerrar,
  alGuardar,
}: {
  solicitud: SolicitudConsumibles
  alCerrar: () => void
  alGuardar: () => void
}) {
  const [motivo, setMotivo] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)

  async function rechazar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      await api.post(`/api/consumibles/solicitudes/${solicitud.id}/rechazar/`, { motivo })
      alGuardar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Dialogo
      titulo={`Rechazar la solicitud de ${solicitud.solicitante_nombre}`}
      icono={ClipboardX}
      alCerrar={alCerrar}
      alEnviar={rechazar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="peligro" icono={ClipboardX} cargando={guardando && 'Rechazando…'}>
            Rechazar
          </Boton>
        </>
      }
    >
      <CampoArea etiqueta="Motivo" required rows={3} maxLength={255} placeholder="Se lo explicamos a quien pidió." value={motivo} onChange={(e) => setMotivo(e.target.value)} />
      {error && <Alerta tipo="error">{error}</Alerta>}
      <p className="tenue">Pidió: {solicitud.items.map((i) => `${i.cantidad} ${i.consumible_nombre}`).join(', ')}.</p>
      <p className="tenue">{formatear.fechaHora(solicitud.creada)}</p>
    </Dialogo>
  )
}
