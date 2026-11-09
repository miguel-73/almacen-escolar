import { useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  Archive,
  ArrowDownLeft,
  ArrowLeftRight,
  ArrowUpRight,
  BellRing,
  Boxes,
  ChartColumn,
  ChevronRight,
  CircleAlert,
  CircleCheckBig,
  History,
  Info,
  MoveRight,
  PackagePlus,
  QrCode,
  RefreshCw,
  Search,
  TriangleAlert,
  Wallet,
  Zap,
} from 'lucide-react'
import { Link } from 'react-router'
import { api } from '../api/cliente'
import type { Capacidad, Tablero as DatosTablero } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { TarjetaGrafica } from '../componentes/Graficas'
import { BotonEnlace, Codigo, EstadoCarga, Indicador, Indicadores, Tarjeta } from '../componentes/ui'
import { Si } from '../permisos'
import { useSesion } from '../sesion'
import { relativo, useCarga } from '../utilidades'

function saludo(ahora: Date): string {
  const hora = ahora.getHours()
  return hora < 12 ? 'Buenos días' : hora < 19 ? 'Buenas tardes' : 'Buenas noches'
}

const formatoDia = new Intl.DateTimeFormat('es-CO', { weekday: 'long', day: 'numeric', month: 'long' })
const ICONOS_ALERTA: Record<DatosTablero['alertas'][number]['tono'], LucideIcon> = {
  peligro: CircleAlert,
  aviso: TriangleAlert,
  info: Info,
}

const ICONOS_MOVIMIENTO: Record<string, LucideIcon> = {
  ingreso: PackagePlus,
  traslado: MoveRight,
  cambio_estado: RefreshCw,
  prestamo: ArrowUpRight,
  devolucion: ArrowDownLeft,
  baja: Archive,
}

const ACCESOS: { a: string; nombre: string; detalle: string; icono: LucideIcon; puede?: Capacidad }[] = [
  { a: '/entradas/nueva', nombre: 'Registrar entrada', detalle: 'Compra, donación o dotación', icono: PackagePlus, puede: 'inventario.editar' },
  { a: '/prestamos/nuevo', nombre: 'Nuevo préstamo', detalle: 'Escanee el QR y listo', icono: ArrowLeftRight, puede: 'prestamos.editar' },
  { a: '/rotulos', nombre: 'Imprimir rótulos', detalle: 'Hoja adhesiva de 30', icono: QrCode, puede: 'inventario.editar' },
  { a: '/reportes', nombre: 'Reportes', detalle: 'Excel, PDF y presentación', icono: ChartColumn, puede: 'reportes.ver' },
  { a: '/bienes', nombre: 'Buscar un bien', detalle: 'Por código, nombre o serial', icono: Search },
]

/** Pantalla de inicio: qué hay, qué pide atención hoy y qué se movió. */
export default function Tablero() {
  const { usuario } = useSesion()
  const [ahora] = useState(() => new Date())
  const { datos, cargando, error } = useCarga(() => api.get<DatosTablero>('/api/reportes/tablero/'), [])
  const cifras = datos?.cifras
  const [medidor, valorMes, prestamosMes, categorias] = datos?.graficas ?? []
  const accesos = ACCESOS.filter((a) => !a.puede || usuario?.capacidades.includes(a.puede))

  return (
    <>
      <section className="bienvenida tablero-hero">
        <div>
          <p className="bienvenida-fecha">{formatoDia.format(ahora)}</p>
          <h1>
            {saludo(ahora)}, {usuario?.nombre.split(' ')[0]}
          </h1>
          <p className="bienvenida-resumen">
            {!cifras
              ? 'Preparando el resumen del día…'
              : cifras.vencidos
                ? `Hay ${cifras.vencidos} ${cifras.vencidos === 1 ? 'préstamo vencido' : 'préstamos vencidos'} por recibir.`
                : 'Todo el inventario está al día.'}
          </p>
        </div>
        {cifras && (
          <div className="tablero-salud" aria-label={`${cifras.buen_estado}% del inventario en buen estado`}>
            <svg viewBox="0 0 120 120" aria-hidden>
              <circle cx="60" cy="60" r="50" className="tablero-salud-pista" />
              <circle
                cx="60"
                cy="60"
                r="50"
                className="tablero-salud-valor"
                strokeDasharray={`${(cifras.buen_estado / 100) * 314.16} 314.16`}
              />
            </svg>
            <span>
              <strong>
                <CifraAnimada valor={cifras.buen_estado} />%
              </strong>
              en buen estado
            </span>
          </div>
        )}
        <div className="acciones">
          <Si puede="inventario.editar">
            <BotonEnlace a="/entradas/nueva" variante="claro" icono={PackagePlus}>
              Registrar entrada
            </BotonEnlace>
          </Si>
          <Si puede="prestamos.editar">
            <BotonEnlace a="/prestamos/nuevo" variante="claro" icono={ArrowLeftRight}>
              Nuevo préstamo
            </BotonEnlace>
          </Si>
        </div>
      </section>

      <EstadoCarga cargando={cargando} error={error} />
      {datos && cifras && (
        <>
          <Indicadores>
            <Indicador icono={Boxes} valor={<CifraAnimada valor={cifras.bienes} />} nombre="Bienes en inventario" a="/bienes" />
            <Indicador icono={Wallet} tono="info" valor={<CifraAnimada valor={cifras.valor} pesos />} nombre="Valor registrado" detalle="Según las entradas" />
            <Indicador
              icono={ArrowLeftRight}
              tono="aviso"
              valor={<CifraAnimada valor={cifras.prestados} />}
              nombre="Bienes prestados"
              detalle={`${cifras.prestamos_abiertos} préstamos abiertos`}
              a="/prestamos?estado=abiertos"
            />
            <Indicador
              icono={CircleAlert}
              tono={cifras.vencidos ? 'peligro' : 'primario'}
              valor={<CifraAnimada valor={cifras.vencidos} />}
              nombre="Préstamos vencidos"
              detalle={cifras.vencidos ? 'Requieren seguimiento' : 'Ninguno pendiente'}
              a="/prestamos?estado=vencidos"
            />
          </Indicadores>

          <div className="tablero-fila">
            <Tarjeta titulo="Para hoy" icono={BellRing} className="tablero-alertas">
              {datos.alertas.length ? (
                <ul>
                  {datos.alertas.map((alerta, i) => {
                    const Icono = ICONOS_ALERTA[alerta.tono]
                    return (
                      <li key={i} style={{ animationDelay: `${i * 60}ms` }}>
                        <Link to={alerta.enlace} className={`tablero-alerta alerta-${alerta.tono}`}>
                          <span className="tablero-alerta-icono">
                            <Icono size={18} aria-hidden />
                          </span>
                          <span className="tablero-alerta-texto">
                            <strong>{alerta.titulo}</strong>
                            <span>{alerta.detalle}</span>
                          </span>
                          <ChevronRight size={18} aria-hidden className="tablero-alerta-flecha" />
                        </Link>
                      </li>
                    )
                  })}
                </ul>
              ) : (
                <div className="tablero-al-dia">
                  <CircleCheckBig size={38} aria-hidden />
                  <strong>Nada pendiente</strong>
                  <span>No hay préstamos vencidos ni bienes por revisar.</span>
                </div>
              )}
            </Tarjeta>
            {medidor && <TarjetaGrafica grafica={medidor} />}
          </div>

          <section className="graficas graficas-3">
            {valorMes && <TarjetaGrafica grafica={valorMes} />}
            {prestamosMes && <TarjetaGrafica grafica={prestamosMes} vistaInicial="area" />}
            {categorias && <TarjetaGrafica grafica={categorias} />}
          </section>

          <div className="tablero-fila">
            <Tarjeta titulo="Actividad reciente" icono={History} className="tablero-actividad">
              <ol>
                {datos.actividad.map((m, i) => {
                  const Icono = ICONOS_MOVIMIENTO[m.tipo] ?? History
                  return (
                    <li key={i} style={{ animationDelay: `${i * 50}ms` }}>
                      <span className={`tablero-actividad-icono movimiento-${m.tipo}`}>
                        <Icono size={15} aria-hidden />
                      </span>
                      <span className="tablero-actividad-texto">
                        <strong>{m.texto}</strong>
                        <span className="tenue">
                          {m.persona} · {relativo(m.fecha, ahora)}
                        </span>
                      </span>
                      <Codigo valor={m.codigo} a />
                    </li>
                  )
                })}
              </ol>
            </Tarjeta>
            <Tarjeta titulo="Accesos rápidos" icono={Zap} className="tablero-accesos">
              <div>
                {accesos.map((a) => (
                  <Link key={a.a} to={a.a} className="tablero-acceso">
                    <span className="tablero-acceso-icono">
                      <a.icono size={20} aria-hidden />
                    </span>
                    <strong>{a.nombre}</strong>
                    <span>{a.detalle}</span>
                  </Link>
                ))}
              </div>
            </Tarjeta>
          </div>
        </>
      )}
    </>
  )
}
