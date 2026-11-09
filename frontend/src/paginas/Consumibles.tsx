import { createElement, useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  ArrowDownToLine,
  ArrowUpFromLine,
  ClipboardCheck,
  ClipboardList,
  ClipboardX,
  Coffee,
  FlaskConical,
  History,
  MapPin,
  Package,
  PencilLine,
  Plus,
  Send,
  ShoppingBasket,
  SprayCan,
  TriangleAlert,
  Trophy,
} from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Consumible, FiltroReporte, GrupoConsumible, Pagina, ResumenConsumibles, SolicitudConsumibles, Ubicacion } from '../api/tipos'
import { GRUPOS_CONSUMIBLE } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import {
  DialogoDespacho,
  DialogoHistorial,
  DialogoMovimiento,
  DialogoNuevoConsumible,
  DialogoRechazo,
  DialogoSolicitud,
} from '../componentes/DialogosConsumibles'
import type { Pedido } from '../componentes/DialogosConsumibles'
import { PanelFiltros } from '../componentes/PanelFiltros'
import {
  Alerta,
  Avatar,
  Boton,
  Chip,
  Encabezado,
  EstadoCarga,
  Indicador,
  Indicadores,
  Paginacion,
  Pestanas,
  Tarjeta,
  Vacio,
} from '../componentes/ui'
import { Si } from '../permisos'
import { useSesion } from '../sesion'
import { formatear, opcionesDe, relativo, useCarga } from '../utilidades'

const ICONOS: Record<GrupoConsumible, LucideIcon> = {
  papeleria: PencilLine,
  aseo: SprayCan,
  laboratorio: FlaskConical,
  deportes: Trophy,
  cafeteria: Coffee,
  otro: Package,
}

const ESTADOS = [
  { valor: 'por_pedir', nombre: 'Por pedir (en el mínimo o menos)' },
  { valor: 'agotado', nombre: 'Agotado' },
  { valor: 'bajo', nombre: 'Bajo el mínimo' },
  { valor: 'en_minimo', nombre: 'En el mínimo' },
  { valor: 'suficiente', nombre: 'Suficiente' },
]

const TONO_ESTADO = { agotado: 'danado', bajo: 'regular', en_minimo: 'info', suficiente: 'bueno' } as const

type Vista = 'existencias' | 'solicitudes'
type EstadoSolicitud = '' | 'pendiente' | 'despachada' | 'rechazada'
type Abierto =
  | { tipo: 'nuevo' }
  | { tipo: 'movimiento'; consumible: Consumible; inicial: 'entrada' | 'salida' | 'ajuste' }
  | { tipo: 'historial'; consumible: Consumible }
  | { tipo: 'solicitud' }
  | { tipo: 'despacho'; solicitud: SolicitudConsumibles }
  | { tipo: 'rechazo'; solicitud: SolicitudConsumibles }
  | null

/** Medidor de existencia: la marca es el mínimo y la barra llega al doble del mínimo. */
function Medidor({ c }: { c: Consumible }) {
  const tope = Math.max(c.minimo * 2, c.existencia, 1)
  return (
    <span className={`consumo-medidor estado-${c.estado_stock}`} aria-hidden>
      <span className="consumo-medidor-relleno" style={{ transform: `scaleX(${c.existencia / tope})` }} />
      {c.minimo > 0 && <span className="consumo-medidor-minimo" style={{ left: `${(c.minimo / tope) * 100}%` }} />}
    </span>
  )
}

function TarjetaConsumible({
  c,
  indice,
  opera,
  enPedido,
  alAbrir,
  alPedir,
}: {
  c: Consumible
  indice: number
  opera: boolean
  enPedido: number
  alAbrir: (abierto: Abierto) => void
  alPedir: () => void
}) {
  return (
    <article className={`consumo-tarjeta estado-${c.estado_stock}`} style={{ animationDelay: `${Math.min(indice, 12) * 35}ms` }}>
      <header>
        <span className="consumo-icono">{createElement(ICONOS[c.grupo] ?? Package, { size: 20, 'aria-hidden': true })}</span>
        <Chip tono={TONO_ESTADO[c.estado_stock]} punto>
          {c.estado_nombre}
        </Chip>
      </header>
      <strong className="consumo-nombre">{c.nombre}</strong>
      <span className="tenue consumo-lugar">
        <MapPin size={12} aria-hidden /> {c.ubicacion_nombre}
      </span>
      <div className="consumo-existencia">
        <span>
          <strong>{formatear.numero(c.existencia)}</strong> {c.unidad.toLowerCase()}
        </span>
        <span className="tenue">mínimo {c.minimo}</span>
      </div>
      <Medidor c={c} />
      <footer>
        {opera ? (
          <>
            <button type="button" className="consumo-accion entrada" onClick={() => alAbrir({ tipo: 'movimiento', consumible: c, inicial: 'entrada' })} title="Registrar una entrada">
              <ArrowDownToLine size={15} aria-hidden /> Entrada
            </button>
            <button
              type="button"
              className="consumo-accion salida"
              onClick={() => alAbrir({ tipo: 'movimiento', consumible: c, inicial: 'salida' })}
              disabled={c.existencia === 0}
              title="Registrar una salida"
            >
              <ArrowUpFromLine size={15} aria-hidden /> Salida
            </button>
            <button type="button" className="consumo-accion" onClick={() => alAbrir({ tipo: 'historial', consumible: c })} title="Ver el historial" aria-label="Ver el historial">
              <History size={15} aria-hidden />
            </button>
          </>
        ) : (
          <button type="button" className={`consumo-accion pedir ${enPedido ? 'en-pedido' : ''}`} onClick={alPedir} disabled={c.existencia === 0}>
            <Plus size={15} aria-hidden /> {enPedido ? `Pedir otro (${enPedido})` : c.existencia === 0 ? 'Agotado' : 'Pedir'}
          </button>
        )}
      </footer>
    </article>
  )
}

function TarjetaSolicitud({
  s,
  opera,
  puedeRechazar,
  alAbrir,
  indice,
}: {
  s: SolicitudConsumibles
  opera: boolean
  puedeRechazar: boolean
  alAbrir: (a: Abierto) => void
  indice: number
}) {
  const tono = s.estado === 'pendiente' ? 'regular' : s.estado === 'despachada' ? 'bueno' : 'danado'
  return (
    <article className={`solicitud-tarjeta solicitud-${s.estado}`} style={{ animationDelay: `${Math.min(indice, 12) * 40}ms` }}>
      <header>
        <Avatar nombre={s.solicitante_nombre} foto={s.solicitante_foto} tamano={38} />
        <span className="solicitud-persona">
          <strong>{s.solicitante_nombre}</strong>
          <span className="tenue">
            #{s.id} · {relativo(s.creada)}
          </span>
        </span>
        <Chip tono={tono} punto>
          {s.estado_nombre}
        </Chip>
      </header>
      {s.observaciones && <p className="solicitud-para">“{s.observaciones}”</p>}
      <ul>
        {s.items.map((i) => (
          <li key={i.id}>
            <span>{i.consumible_nombre}</span>
            <span className="solicitud-cantidades">
              {s.estado === 'despachada' ? (
                <>
                  <strong>{i.entregada}</strong>
                  {i.entregada !== i.cantidad && <span className="tenue"> de {i.cantidad}</span>}
                </>
              ) : (
                <strong>{i.cantidad}</strong>
              )}{' '}
              <span className="tenue">{i.unidad.toLowerCase()}</span>
              {opera && s.estado === 'pendiente' && i.disponible < i.cantidad && (
                <span className="consumo-falta" title={`Solo hay ${i.disponible}`}>
                  <TriangleAlert size={13} aria-hidden /> hay {i.disponible}
                </span>
              )}
            </span>
          </li>
        ))}
      </ul>
      {s.respuesta && (
        <p className={`solicitud-respuesta ${s.estado}`}>
          {s.estado === 'rechazada' ? 'Motivo: ' : 'Nota: '}
          {s.respuesta}
        </p>
      )}
      {s.atendida_en && (
        <span className="tenue solicitud-atendida">
          {s.estado === 'rechazada' ? 'Rechazó' : 'Despachó'} {s.atendida_por_nombre} {relativo(s.atendida_en)}
        </span>
      )}
      {opera && s.estado === 'pendiente' && (
        <footer>
          <Boton variante="primario" icono={ClipboardCheck} onClick={() => alAbrir({ tipo: 'despacho', solicitud: s })}>
            Despachar
          </Boton>
          {puedeRechazar && (
            <Boton icono={ClipboardX} onClick={() => alAbrir({ tipo: 'rechazo', solicitud: s })}>
              Rechazar
            </Boton>
          )}
        </footer>
      )}
    </article>
  )
}

/** Papelería, aseo y laboratorio: cuánto hay, qué hay que pedir y las solicitudes de los docentes. */
export default function Consumibles() {
  const { usuario } = useSesion()
  const opera = usuario?.capacidades.includes('consumibles.editar') ?? false
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const vista: Vista = filtros.vista === 'solicitudes' ? 'solicitudes' : 'existencias'
  const crudo = filtros.estado_solicitud
  const estadoSolicitud = (crudo === 'todas' ? '' : (crudo ?? (opera ? 'pendiente' : ''))) as EstadoSolicitud
  const pagina = Number(filtros.page ?? 1)
  const [abierto, setAbierto] = useState<Abierto>(null)
  const [pedidos, setPedidos] = useState<Pedido[]>([])
  const [aviso, setAviso] = useState<string | null>(null)

  const resumen = useCarga(() => api.get<ResumenConsumibles>('/api/consumibles/resumen/'), [])
  const ubicaciones = useCarga(() => api.get<Ubicacion[]>('/api/inventario/ubicaciones/'), [])
  const filtrosConsumibles = Object.fromEntries(
    Object.entries(filtros).filter(([clave]) => clave !== 'vista' && clave !== 'estado_solicitud'),
  )
  const consumibles = useCarga(
    () =>
      vista === 'existencias'
        ? api.get<Pagina<Consumible>>('/api/consumibles/', filtrosConsumibles)
        : Promise.resolve(null),
    [vista, parametros.toString()],
  )
  const solicitudes = useCarga(
    () =>
      vista === 'solicitudes'
        ? api.get<Pagina<SolicitudConsumibles>>('/api/consumibles/solicitudes/', { estado: estadoSolicitud, page: pagina })
        : Promise.resolve(null),
    [vista, estadoSolicitud, pagina],
  )

  function cambiar(cambios: Record<string, string>) {
    const nuevos = new URLSearchParams(parametros)
    for (const [clave, valor] of Object.entries(cambios)) {
      if (valor) nuevos.set(clave, valor)
      else nuevos.delete(clave)
    }
    if (!('page' in cambios)) nuevos.delete('page')
    setParametros(nuevos, { replace: true })
  }

  function terminado(mensaje: string) {
    setAbierto(null)
    setAviso(mensaje)
    resumen.recargar()
    consumibles.recargar()
    solicitudes.recargar()
  }

  function pedir(c: Consumible) {
    setPedidos((actuales) =>
      actuales.some((p) => p.consumible.id === c.id)
        ? actuales.map((p) => (p.consumible.id === c.id ? { ...p, cantidad: p.cantidad + 1 } : p))
        : [...actuales, { consumible: c, cantidad: 1 }],
    )
  }

  const definiciones: FiltroReporte[] = [
    { clave: 'q', titulo: 'Buscar', tipo: 'texto', opciones: [] },
    { clave: 'grupo', titulo: 'Grupo', tipo: 'opcion', opciones: GRUPOS_CONSUMIBLE },
    { clave: 'estado', titulo: 'Existencia', tipo: 'opcion', opciones: ESTADOS },
    {
      clave: 'ubicacion',
      titulo: 'Dónde se guarda',
      tipo: 'opcion',
      opciones: opcionesDe(ubicaciones.datos ?? [], (u) => `${u.sede_nombre} / ${u.nombre}`).map((o) => ({ valor: String(o.valor), nombre: o.nombre })),
    },
  ]
  const totalPedido = pedidos.reduce((s, p) => s + p.cantidad, 0)

  return (
    <>
      <Encabezado
        titulo="Consumibles"
        icono={ShoppingBasket}
        subtitulo={opera ? 'Papelería, aseo y laboratorio: cuánto hay, qué pedir y qué despachar.' : 'Pida papelería, aseo o material de laboratorio al almacén.'}
      >
        <Si puede="consumibles.editar">
          <Boton variante="primario" icono={Plus} onClick={() => setAbierto({ tipo: 'nuevo' })}>
            Nuevo consumible
          </Boton>
        </Si>
      </Encabezado>
      {aviso && <Alerta tipo="exito">{aviso}</Alerta>}

      {resumen.datos && (
        <Indicadores>
          <Indicador icono={ShoppingBasket} valor={<CifraAnimada valor={resumen.datos.total} />} nombre="Artículos" a="/consumibles" />
          <Indicador
            icono={TriangleAlert}
            tono={resumen.datos.por_pedir ? 'aviso' : 'primario'}
            valor={<CifraAnimada valor={resumen.datos.por_pedir} />}
            nombre="Por pedir"
            detalle={`${resumen.datos.agotados} agotados`}
            a="/consumibles?estado=por_pedir"
          />
          <Indicador
            icono={ClipboardList}
            tono={resumen.datos.solicitudes_pendientes ? 'info' : 'primario'}
            valor={<CifraAnimada valor={resumen.datos.solicitudes_pendientes} />}
            nombre={opera ? 'Solicitudes por despachar' : 'Mis solicitudes pendientes'}
            a="/consumibles?vista=solicitudes"
          />
        </Indicadores>
      )}

      <Pestanas
        opciones={[
          { valor: 'existencias', nombre: 'Existencias' },
          { valor: 'solicitudes', nombre: opera ? 'Solicitudes' : 'Mis solicitudes', cuenta: resumen.datos?.solicitudes_pendientes || undefined },
        ]}
        valor={vista}
        alCambiar={(v) => setParametros(v === 'existencias' ? {} : { vista: v })}
      />

      {vista === 'existencias' ? (
        <>
          <PanelFiltros
            titulo="Filtrar consumibles"
            ejemploBuscar="Papel, marcadores, jabón…"
            filtros={definiciones}
            valores={filtrosConsumibles}
            alCambiar={cambiar}
          />
          <EstadoCarga cargando={consumibles.cargando && !consumibles.datos} error={consumibles.error} />
          {consumibles.datos && (
            <Tarjeta sinRelleno titulo={formatear.cantidad(consumibles.datos.count, 'artículo', 'artículos')} icono={ShoppingBasket}>
              {consumibles.datos.results.length ? (
                <div className="consumos-tarjetas" key={parametros.toString()}>
                  {consumibles.datos.results.map((c, i) => (
                    <TarjetaConsumible
                      key={c.id}
                      c={c}
                      indice={i}
                      opera={opera}
                      enPedido={pedidos.find((p) => p.consumible.id === c.id)?.cantidad ?? 0}
                      alAbrir={setAbierto}
                      alPedir={() => pedir(c)}
                    />
                  ))}
                </div>
              ) : (
                <Vacio icono={ShoppingBasket}>No hay consumibles con esos filtros.</Vacio>
              )}
              <Paginacion
                pagina={pagina}
                total={consumibles.datos.count}
                hayAnterior={Boolean(consumibles.datos.previous)}
                haySiguiente={Boolean(consumibles.datos.next)}
                alCambiar={(p) => cambiar({ page: String(p) })}
              />
            </Tarjeta>
          )}
        </>
      ) : (
        <>
          <Pestanas
            opciones={[
              { valor: 'pendiente' as EstadoSolicitud, nombre: 'Pendientes' },
              { valor: 'despachada' as EstadoSolicitud, nombre: 'Despachadas' },
              { valor: 'rechazada' as EstadoSolicitud, nombre: 'Rechazadas' },
              { valor: '' as EstadoSolicitud, nombre: 'Todas' },
            ]}
            valor={estadoSolicitud}
            alCambiar={(e) => setParametros({ vista: 'solicitudes', estado_solicitud: e || 'todas' })}
          />
          <EstadoCarga cargando={solicitudes.cargando && !solicitudes.datos} error={solicitudes.error} />
          {solicitudes.datos &&
            (solicitudes.datos.results.length ? (
              <div className="solicitudes-tarjetas" key={`${estadoSolicitud}-${pagina}`}>
                {solicitudes.datos.results.map((s, i) => (
                  <TarjetaSolicitud
                    key={s.id}
                    s={s}
                    opera={opera}
                    puedeRechazar={usuario?.capacidades.includes('consumibles.eliminar') ?? false}
                    alAbrir={setAbierto}
                    indice={i}
                  />
                ))}
              </div>
            ) : (
              <Tarjeta>
                <Vacio icono={ClipboardList}>
                  {opera ? 'No hay solicitudes en esta lista.' : 'Todavía no ha pedido nada. Elija en Existencias y envíe su solicitud.'}
                </Vacio>
              </Tarjeta>
            ))}
        </>
      )}

      {!opera && pedidos.length > 0 && (
        <button type="button" className="consumo-carrito" onClick={() => setAbierto({ tipo: 'solicitud' })}>
          <span className="consumo-carrito-cuenta">{totalPedido}</span>
          <span>
            <strong>Ver mi solicitud</strong>
            <small>{formatear.cantidad(pedidos.length, 'artículo', 'artículos')}</small>
          </span>
          <Send size={18} aria-hidden />
        </button>
      )}

      {abierto?.tipo === 'nuevo' && (
        <DialogoNuevoConsumible alCerrar={() => setAbierto(null)} alGuardar={() => terminado('Consumible creado.')} />
      )}
      {abierto?.tipo === 'movimiento' && (
        <DialogoMovimiento
          consumible={abierto.consumible}
          tipoInicial={abierto.inicial}
          alCerrar={() => setAbierto(null)}
          alGuardar={() => terminado(`Listo: ${abierto.consumible.nombre} quedó actualizado.`)}
        />
      )}
      {abierto?.tipo === 'historial' && <DialogoHistorial consumible={abierto.consumible} alCerrar={() => setAbierto(null)} />}
      {abierto?.tipo === 'solicitud' && (
        <DialogoSolicitud
          pedidos={pedidos}
          alCambiar={setPedidos}
          alCerrar={() => setAbierto(null)}
          alEnviar={() => {
            setPedidos([])
            terminado('Solicitud enviada. El almacén le avisará cuando esté lista.')
          }}
        />
      )}
      {abierto?.tipo === 'despacho' && (
        <DialogoDespacho
          solicitud={abierto.solicitud}
          alCerrar={() => setAbierto(null)}
          alGuardar={() => terminado(`Solicitud de ${abierto.solicitud.solicitante_nombre} despachada.`)}
        />
      )}
      {abierto?.tipo === 'rechazo' && (
        <DialogoRechazo
          solicitud={abierto.solicitud}
          alCerrar={() => setAbierto(null)}
          alGuardar={() => terminado(`Solicitud de ${abierto.solicitud.solicitante_nombre} rechazada.`)}
        />
      )}
    </>
  )
}
