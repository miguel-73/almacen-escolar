import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  Archive,
  ArchiveX,
  ArrowDownLeft,
  ArrowLeftRight,
  ArrowRightLeft,
  ArrowUpRight,
  CalendarDays,
  Check,
  CircleCheck,
  Clock,
  Hash,
  History,
  Link2,
  PackageCheck,
  MapPin,
  MoveRight,
  PackagePlus,
  Printer,
  RefreshCw,
  Repeat,
  Tag,
  User,
  UserCheck,
  Wallet,
  Wrench,
} from 'lucide-react'
import { Link, useLocation, useParams } from 'react-router'
import { anotarTitulo } from '../navegacion'
import { api, ErrorApi } from '../api/cliente'
import type { BienDetalle, HistorialPrestamoBien, Mantenimiento, Movimiento, Pagina, Ubicacion } from '../api/tipos'
import {
  Acciones,
  Alerta,
  Boton,
  BotonEnlace,
  CampoSelector,
  CampoTexto,
  Chip,
  EstadoCarga,
  EtiquetaEstado,
  Pestanas,
  Tarjeta,
  Vacio,
  Volver,
} from '../componentes/ui'
import { descargarRotulos } from '../rotulos'
import { Si } from '../permisos'
import { formatear, opcionesDe, relativo, useCarga } from '../utilidades'
import { useSesion } from '../sesion'
import { FotoBien } from '../componentes/FotoBien'
import { RotuloBien } from '../componentes/RotuloBien'
import { DialogoProgramar } from '../componentes/DialogosMantenimiento'

const ICONO_MOVIMIENTO: Record<string, LucideIcon> = {
  ingreso: PackagePlus,
  traslado: MoveRight,
  cambio_estado: RefreshCw,
  prestamo: ArrowUpRight,
  devolucion: ArrowDownLeft,
  baja: Archive,
  asignacion: UserCheck,
  fin_asignacion: PackageCheck,
  mantenimiento: Wrench,
}

type Vista = 'historial' | 'prestamos' | 'mantenimientos'

/** Un dato con ícono, en una baldosa. */
function Baldosa({ icono: Icono, nombre, valor }: { icono: LucideIcon; nombre: string; valor: string }) {
  return (
    <div className="ficha-baldosa">
      <Icono size={16} aria-hidden />
      <span>{nombre}</span>
      <strong title={valor}>{valor || '—'}</strong>
    </div>
  )
}

/** Ficha que abre el QR del rótulo. Pensada primero para la pantalla del celular. */
export default function FichaBien() {
  const { usuario } = useSesion()
  const { codigo = '' } = useParams()
  const [ahora] = useState(() => new Date())
  const [vista, setVista] = useState<Vista>('historial')
  const [errorRotulo, setErrorRotulo] = useState<string | null>(null)
  const [copiado, setCopiado] = useState(false)
  const [trasladando, setTrasladando] = useState(false)
  const [destino, setDestino] = useState('')
  const [motivo, setMotivo] = useState('')
  const [errorTraslado, setErrorTraslado] = useState<string | null>(null)
  const [moviendo, setMoviendo] = useState(false)
  const [programando, setProgramando] = useState(false)
  const ubicaciones = useCarga(
    () => (trasladando ? api.get<Ubicacion[]>('/api/inventario/ubicaciones/') : Promise.resolve([])),
    [trasladando],
  )
  const { datos, cargando, error, recargar } = useCarga(
    () =>
      Promise.all([
        api.get<BienDetalle>(`/api/inventario/bienes/${encodeURIComponent(codigo)}/`),
        api.get<Movimiento[]>(`/api/inventario/bienes/${encodeURIComponent(codigo)}/movimientos/`),
        api.get<HistorialPrestamoBien[]>(`/api/prestamos/bien/${encodeURIComponent(codigo)}/`),
        api.get<Pagina<Mantenimiento>>('/api/mantenimientos/', { bien: codigo }),
      ]),
    [codigo],
  )
  const [bien, movimientos, prestamos, taller] = datos ?? []
  const { key } = useLocation()
  useEffect(() => {
    if (bien) anotarTitulo(key, bien.nombre)
  }, [key, bien])
  const abierto = prestamos?.find((p) => !p.devuelto_en)
  const enTaller = taller?.results.find((m) => m.estado === 'en_curso')
  const mantenimientos = taller ? [...taller.results].reverse() : []
  const dias = bien ? Math.max(0, Math.floor((ahora.getTime() - new Date(bien.entrada_fecha).getTime()) / 86_400_000)) : 0

  async function trasladar(evento: FormEvent) {
    evento.preventDefault()
    setMoviendo(true)
    setErrorTraslado(null)
    try {
      await api.post('/api/inventario/traslados/', { codigos: [codigo], destino: Number(destino), motivo: motivo.trim() })
      setTrasladando(false)
      setDestino('')
      setMotivo('')
      recargar()
    } catch (e) {
      setErrorTraslado(e instanceof ErrorApi ? Object.values(e.campos).flat().join(' ') : (e as Error).message)
    } finally {
      setMoviendo(false)
    }
  }

  async function reimprimir() {
    setErrorRotulo(null)
    try {
      await descargarRotulos({ codigos: [codigo] })
    } catch (e) {
      setErrorRotulo((e as Error).message)
    }
  }

  async function compartir() {
    const enlace = window.location.href
    if (navigator.share) {
      await navigator.share({ title: bien?.nombre ?? codigo, url: enlace }).catch(() => undefined)
      return
    }
    await navigator.clipboard?.writeText(enlace)
    setCopiado(true)
    setTimeout(() => setCopiado(false), 2000)
  }

  return (
    <>
      <EstadoCarga cargando={cargando} error={error && `No se pudo abrir el bien ${codigo}: ${error}`} />
      {bien && movimientos && prestamos && (
        <>
          <section className={`ficha-hero estado-${bien.estado}`}>
            <Volver a="/bienes" texto="Bienes" className="ficha-volver" />
            <div className="ficha-hero-cuerpo">
              <FotoBien
                bien={bien}
                puedeCambiar={usuario?.capacidades.includes('inventario.editar') ?? false}
                puedeQuitar={usuario?.capacidades.includes('inventario.eliminar') ?? false}
                alCambiar={recargar}
              />
              <div className="ficha-titulo">
                <span className="ficha-codigo">{codigo}</span>
                <h1>{bien.nombre}</h1>
                <p>{[bien.marca_nombre, bien.modelo].filter(Boolean).join(' ') || bien.categoria_nombre}</p>
                <div className="ficha-chips">
                  <EtiquetaEstado estado={bien.estado} nombre={bien.estado_nombre} />
                  <Chip>{bien.categoria_nombre}</Chip>
                  {bien.piezas > 1 && <Chip tono="info">Kit de {bien.piezas} piezas</Chip>}
                  {!bien.activo && <Chip tono="danado">Dado de baja</Chip>}
                </div>
              </div>
              <RotuloBien codigo={codigo} puedeImprimir={usuario?.capacidades.includes('inventario.editar') ?? false} />
            </div>
          </section>

          {abierto ? (
            <div className={`ficha-estado ${abierto.vencido ? 'vencido' : 'prestado'}`}>
              <span className="ficha-pulso" aria-hidden />
              <div>
                <strong>
                  {abierto.vencido ? 'Préstamo vencido' : 'Prestado'} a {abierto.solicitante_nombre}
                </strong>
                <span>
                  {abierto.vencido ? 'Debía volver' : 'Vuelve'} {relativo(abierto.fecha_limite, ahora)} ·{' '}
                  {formatear.fechaHora(abierto.fecha_limite)}
                </span>
              </div>
              <BotonEnlace a={`/prestamos/${abierto.prestamo}`} variante="claro" tamano="pequeno">
                Ver préstamo
              </BotonEnlace>
            </div>
          ) : enTaller ? (
            <div className="ficha-estado en-taller">
              <span className="ficha-pulso" aria-hidden />
              <div>
                <strong>En mantenimiento · {enTaller.tipo_nombre.toLowerCase()}</strong>
                <span>
                  {enTaller.descripcion}
                  {enTaller.iniciado_en && ` · entró ${relativo(enTaller.iniciado_en, ahora)}`}
                </span>
              </div>
              <BotonEnlace a="/mantenimientos?estado=en_curso" variante="claro" tamano="pequeno">
                Ver taller
              </BotonEnlace>
            </div>
          ) : bien.baja ? (
            <div className="ficha-estado de-baja">
              <span className="ficha-pulso" aria-hidden />
              <div>
                <strong>Dado de baja · {bien.baja.motivo}</strong>
                <span>
                  {bien.baja.numero} del {formatear.fecha(bien.baja.fecha)}
                </span>
              </div>
              <BotonEnlace a="/bajas" variante="claro" tamano="pequeno">
                Ver bajas
              </BotonEnlace>
            </div>
          ) : (
            bien.activo && (
              <div className="ficha-estado disponible">
                <span className="ficha-pulso" aria-hidden />
                <div>
                  <strong>Disponible</strong>
                  <span>En {bien.ubicacion_nombre}</span>
                </div>
                <CircleCheck size={22} aria-hidden />
              </div>
            )
          )}

          <div className="ficha-acciones">
            <Si puede="prestamos.editar">
              {bien.activo && !abierto && !enTaller && bien.estado !== 'danado' && (
                <BotonEnlace a={`/prestamos/nuevo?codigo=${encodeURIComponent(codigo)}`} variante="primario" icono={ArrowLeftRight}>
                  Prestar
                </BotonEnlace>
              )}
            </Si>
            <Si puede="inventario.editar">
              {bien.activo && (
                <Boton icono={ArrowRightLeft} onClick={() => setTrasladando(!trasladando)}>
                  Trasladar
                </Boton>
              )}
              <Boton icono={Printer} onClick={reimprimir}>
                Rótulo
              </Boton>
            </Si>
            <Si puede="mantenimientos.editar">
              {bien.activo && !enTaller && (
                <Boton icono={Wrench} onClick={() => setProgramando(true)}>
                  Mantenimiento
                </Boton>
              )}
            </Si>
            <Si puede="asignaciones.editar">
              {bien.activo && !abierto && !bien.responsable_nombre && (
                <BotonEnlace a={`/asignaciones/nueva?codigo=${encodeURIComponent(codigo)}`} icono={UserCheck}>
                  Dejar a cargo
                </BotonEnlace>
              )}
            </Si>
            <Si puede="bajas.editar">
              {bien.activo && !abierto && (
                <BotonEnlace a={`/bajas/nueva?codigo=${encodeURIComponent(codigo)}`} variante="peligro" icono={ArchiveX}>
                  Dar de baja
                </BotonEnlace>
              )}
            </Si>
            <Boton icono={copiado ? Check : Link2} onClick={compartir}>
              {copiado ? 'Copiado' : 'Compartir'}
            </Boton>
          </div>
          {errorRotulo && <Alerta tipo="error">{errorRotulo}</Alerta>}

          {trasladando && (
            <Tarjeta titulo="Trasladar a otra ubicación" icono={ArrowRightLeft} alEnviar={trasladar} className="ficha-traslado">
              <div className="campos">
                <CampoSelector
                  etiqueta="Nueva ubicación"
                  vacia="Seleccione"
                  opciones={opcionesDe(
                    (ubicaciones.datos ?? []).filter((u) => u.id !== bien.ubicacion),
                    (u) => `${u.sede_nombre} / ${u.nombre}`,
                  )}
                  value={destino}
                  onChange={(e) => setDestino(e.target.value)}
                  required
                />
                <CampoTexto
                  etiqueta="Motivo"
                  ayuda="Opcional. Queda en el historial."
                  placeholder="Cambio de aula, mantenimiento…"
                  maxLength={200}
                  value={motivo}
                  onChange={(e) => setMotivo(e.target.value)}
                />
              </div>
              {errorTraslado && <Alerta tipo="error">{errorTraslado}</Alerta>}
              <Acciones>
                <Boton type="submit" variante="primario" icono={ArrowRightLeft} cargando={moviendo && 'Trasladando…'}>
                  Trasladar
                </Boton>
                <Boton onClick={() => setTrasladando(false)}>Cancelar</Boton>
              </Acciones>
            </Tarjeta>
          )}

          <div className="ficha-cifras">
            <div>
              <strong>{dias}</strong>
              <span>{dias === 1 ? 'día' : 'días'} en el colegio</span>
            </div>
            <div>
              <strong>{prestamos.length}</strong>
              <span>{prestamos.length === 1 ? 'préstamo' : 'préstamos'}</span>
            </div>
            <div>
              <strong>{movimientos.length}</strong>
              <span>movimientos</span>
            </div>
          </div>

          <Tarjeta titulo="Datos del bien" icono={Tag}>
            <div className="ficha-baldosas">
              <Baldosa icono={MapPin} nombre="Ubicación" valor={bien.ubicacion_nombre} />
              <Baldosa icono={User} nombre="Responsable" valor={bien.responsable_nombre} />
              <Baldosa icono={Wallet} nombre="Valor" valor={formatear.pesos(bien.valor)} />
              <Baldosa icono={Hash} nombre="Serial" valor={bien.serial} />
              <Baldosa icono={PackagePlus} nombre="Ingresó por" valor={`${bien.entrada_tipo} · ${bien.entrada_origen}`} />
              <Baldosa icono={CalendarDays} nombre="Fecha de ingreso" valor={formatear.fecha(bien.entrada_fecha)} />
            </div>
            {bien.especificaciones && <p className="especificaciones">{bien.especificaciones}</p>}
          </Tarjeta>

          <Tarjeta>
            <Pestanas
              opciones={[
                { valor: 'historial', nombre: 'Historial', cuenta: movimientos.length },
                { valor: 'prestamos', nombre: 'Préstamos', cuenta: prestamos.length },
                { valor: 'mantenimientos', nombre: 'Mantenimientos', cuenta: taller?.count },
              ]}
              valor={vista}
              alCambiar={setVista}
            />
            {vista === 'historial' ? (
              <ol className="ficha-linea" key="historial">
                {movimientos.map((m, i) => {
                  const IconoMovimiento = ICONO_MOVIMIENTO[m.tipo] ?? History
                  return (
                    <li key={m.id} style={{ animationDelay: `${i * 45}ms` }}>
                      <span className={`ficha-linea-icono movimiento-${m.tipo}`}>
                        <IconoMovimiento size={15} aria-hidden />
                      </span>
                      <div>
                        <strong>{m.tipo_nombre}</strong>
                        <span className="tenue"> · {relativo(m.fecha, ahora)}</span>
                        {m.detalle && <p>{m.detalle}</p>}
                        <p className="tenue">
                          Estado {m.estado_nombre.toLowerCase()} · {m.usuario_nombre} · {formatear.fechaHora(m.fecha)}
                        </p>
                      </div>
                    </li>
                  )
                })}
              </ol>
            ) : vista === 'mantenimientos' ? (
              mantenimientos.length ? (
                <ol className="ficha-linea" key="mantenimientos">
                  {mantenimientos.map((m, i) => (
                    <li key={m.id} style={{ animationDelay: `${i * 45}ms` }}>
                      <span className={`ficha-linea-icono mant-linea-${m.atrasado ? 'atrasado' : m.estado}`}>
                        <Wrench size={15} aria-hidden />
                      </span>
                      <div>
                        <strong>
                          {m.tipo_nombre} · {m.atrasado ? 'Atrasado' : m.estado_nombre}
                        </strong>
                        <span className="tenue"> · {formatear.fecha(m.fecha_programada)}</span>
                        <p>{m.descripcion}</p>
                        {m.resultado && <p className="tenue">{m.resultado}</p>}
                        <p className="tenue">
                          {[m.tecnico, Number(m.costo) > 0 && formatear.pesos(m.costo), m.estado_final_nombre && `quedó ${m.estado_final_nombre.toLowerCase()}`]
                            .filter(Boolean)
                            .join(' · ')}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
              ) : (
                <Vacio icono={Wrench}>Sin mantenimientos registrados.</Vacio>
              )
            ) : prestamos.length ? (
              <ul className="ficha-prestamos" key="prestamos">
                {prestamos.map((p, i) => (
                  <li key={p.prestamo} style={{ animationDelay: `${i * 45}ms` }}>
                    <Link to={`/prestamos/${p.prestamo}`}>
                      <span className="ficha-prestamos-icono">
                        <Repeat size={15} aria-hidden />
                      </span>
                      <span className="ficha-prestamos-texto">
                        <strong>{p.solicitante_nombre}</strong>
                        <span className="tenue">
                          {formatear.fecha(p.fecha_prestamo)} → {p.devuelto_en ? formatear.fecha(p.devuelto_en) : 'sin devolver'}
                        </span>
                        {p.novedad && <span className="ficha-novedad">{p.novedad}</span>}
                      </span>
                      {p.devuelto_en ? (
                        <Chip tono="bueno" punto>
                          Devuelto
                        </Chip>
                      ) : (
                        <Chip tono={p.vencido ? 'danado' : 'regular'} punto>
                          {p.vencido ? 'Vencido' : 'Prestado'}
                        </Chip>
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <Vacio icono={Clock}>Este bien no se ha prestado todavía.</Vacio>
            )}
          </Tarjeta>
        </>
      )}
      {programando && (
        <DialogoProgramar
          codigo={codigo}
          alCerrar={() => setProgramando(false)}
          alGuardar={() => {
            setProgramando(false)
            setVista('mantenimientos')
            recargar()
          }}
        />
      )}
    </>
  )
}
