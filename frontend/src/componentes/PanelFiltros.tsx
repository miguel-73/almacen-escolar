import { useState } from 'react'
import type { FormEvent } from 'react'
import { CalendarRange, ChevronDown, Eraser, Search, SlidersHorizontal, X } from 'lucide-react'
import type { FiltroReporte } from '../api/tipos'
import { aDatetimeLocal, formatear, hoyISO } from '../utilidades'
import { Boton, CampoSelector, CampoTexto, Casilla, Chip, Tarjeta } from './ui'

/** Cuántos filtros se ven sin abrir "Más filtros" (sin contar el buscador). */
const PRINCIPALES = 3

function Campo({
  filtro,
  valor,
  alCambiar,
  ejemplo,
}: {
  filtro: FiltroReporte
  valor: string
  alCambiar: (v: string) => void
  ejemplo?: string
}) {
  if (filtro.tipo === 'texto' || filtro.tipo === 'numero') {
    const buscar = filtro.tipo === 'texto'
    return (
      <CampoTexto
        etiqueta={filtro.titulo}
        type={buscar ? 'search' : 'text'}
        inputMode={buscar ? undefined : 'numeric'}
        placeholder={buscar ? (ejemplo ?? 'Escriba código, nombre, serial, persona, lugar…') : 'Escriba un número'}
        value={valor}
        onChange={(e) => alCambiar(e.target.value)}
      />
    )
  }
  if (filtro.tipo === 'casilla')
    return (
      <div className="campo campo-casilla">
        <Casilla etiqueta={filtro.titulo} marcada={valor === 'true'} alCambiar={(m) => alCambiar(m ? 'true' : '')} />
      </div>
    )
  if (filtro.tipo === 'fecha')
    return <CampoTexto etiqueta={filtro.titulo} type="date" value={valor} onChange={(e) => alCambiar(e.target.value)} />
  return (
    <CampoSelector
      etiqueta={filtro.titulo}
      vacia="Todos"
      opciones={filtro.opciones}
      value={valor}
      onChange={(e) => alCambiar(e.target.value)}
    />
  )
}

/** Atajos de período para los reportes con fechas. */
function periodos(): { nombre: string; desde: string; hasta: string }[] {
  const hace = (meses: number) => {
    const d = new Date()
    d.setMonth(d.getMonth() - meses)
    return aDatetimeLocal(d).slice(0, 10)
  }
  const fin = hoyISO()
  return [
    { nombre: 'Este mes', desde: `${fin.slice(0, 8)}01`, hasta: fin },
    { nombre: 'Últimos 3 meses', desde: hace(3), hasta: fin },
    { nombre: 'Últimos 6 meses', desde: hace(6), hasta: fin },
    { nombre: 'Este año', desde: `${fin.slice(0, 4)}-01-01`, hasta: fin },
  ]
}

function textoFiltro(filtro: FiltroReporte, valor: string): string {
  if (filtro.tipo === 'casilla') return filtro.titulo
  if (filtro.tipo === 'texto') return `${filtro.titulo}: “${valor}”`
  if (filtro.tipo === 'fecha') return `${filtro.titulo}: ${formatear.fecha(valor)}`
  if (filtro.tipo === 'numero') return `${filtro.titulo}: ${valor}`
  return `${filtro.titulo}: ${filtro.opciones.find((o) => o.valor === valor)?.nombre ?? valor}`
}

type Props = {
  filtros: FiltroReporte[]
  valores: Record<string, string>
  alCambiar: (cambios: Record<string, string>) => void
  titulo?: string
  /** Texto de ejemplo dentro del buscador. */
  ejemploBuscar?: string
}

/**
 * Buscador, filtros principales, "Más filtros", períodos rápidos y chips de lo que está aplicado.
 * Lo que se escribe o elige es un borrador: se aplica con "Buscar" (o Enter).
 */
export function PanelFiltros({ filtros, valores, alCambiar, titulo = 'Filtrar el reporte', ejemploBuscar }: Props) {
  const [borrador, setBorrador] = useState<Record<string, string>>(valores)
  const huella = JSON.stringify(valores)
  const [aplicados, setAplicados] = useState(huella)
  if (aplicados !== huella) {
    // Cambiaron desde afuera (chip, período, clic en una gráfica): el borrador los sigue.
    setAplicados(huella)
    setBorrador(valores)
  }
  const pendiente = filtros.some((f) => (borrador[f.clave] ?? '').trim() !== (valores[f.clave] ?? ''))

  function buscar(evento?: FormEvent) {
    evento?.preventDefault()
    alCambiar(Object.fromEntries(filtros.map((f) => [f.clave, (borrador[f.clave] ?? '').trim()])))
  }

  function limpiar() {
    setBorrador({})
    alCambiar(Object.fromEntries(filtros.map((f) => [f.clave, ''])))
  }

  const buscador = filtros.find((f) => f.tipo === 'texto')
  const resto = filtros.filter((f) => f !== buscador)
  const principales = resto.slice(0, PRINCIPALES)
  const extra = resto.slice(PRINCIPALES)
  const activos = filtros.filter((f) => valores[f.clave])
  const [abierto, setAbierto] = useState(() => extra.some((f) => valores[f.clave]))
  const conFechas = filtros.some((f) => f.clave === 'desde') && filtros.some((f) => f.clave === 'hasta')
  if (!filtros.length) return null

  const campo = (f: FiltroReporte) => (
    <Campo
      key={f.clave}
      filtro={f}
      valor={borrador[f.clave] ?? ''}
      ejemplo={ejemploBuscar}
      alCambiar={(v) => setBorrador({ ...borrador, [f.clave]: v })}
    />
  )

  return (
    <Tarjeta
      className="reporte-filtros"
      alEnviar={buscar}
      titulo={titulo}
      icono={SlidersHorizontal}
      acciones={
        <span className="reporte-filtros-acciones">
          {activos.length > 0 && <Chip tono="info">{activos.length} aplicados</Chip>}
          {extra.length > 0 && (
            <button type="button" className={`reporte-mas ${abierto ? 'abierto' : ''}`} aria-expanded={abierto} onClick={() => setAbierto(!abierto)}>
              {abierto ? 'Menos filtros' : `Más filtros (${extra.length})`}
              <ChevronDown size={16} aria-hidden />
            </button>
          )}
        </span>
      }
    >
      <div className="filtros">
        {buscador && <div className="filtro-buscar">{campo(buscador)}</div>}
        {principales.map(campo)}
      </div>
      {abierto && extra.length > 0 && <div className="filtros filtros-extra">{extra.map(campo)}</div>}
      <div className="reporte-buscar">
        {pendiente && <span className="reporte-pendiente">Hay cambios sin aplicar</span>}
        <Boton icono={Eraser} onClick={limpiar} disabled={!activos.length && !pendiente}>
          Limpiar
        </Boton>
        <Boton type="submit" variante="primario" icono={Search}>
          Buscar
        </Boton>
      </div>
      {conFechas && (
        <div className="reporte-periodos" role="group" aria-label="Períodos rápidos">
          <CalendarRange size={15} aria-hidden />
          {periodos().map((p) => {
            const activo = valores.desde === p.desde && valores.hasta === p.hasta
            return (
              <button
                key={p.nombre}
                type="button"
                className={`chip-filtro ${activo ? 'activo' : ''}`}
                aria-pressed={activo}
                onClick={() => alCambiar(activo ? { desde: '', hasta: '' } : { desde: p.desde, hasta: p.hasta })}
              >
                {p.nombre}
              </button>
            )
          })}
        </div>
      )}
      {activos.length > 0 && (
        <div className="reporte-activos">
          {activos.map((f) => (
            <span key={f.clave} className="chip-activo">
              {textoFiltro(f, valores[f.clave])}
              <button type="button" aria-label={`Quitar ${f.titulo}`} onClick={() => alCambiar({ [f.clave]: '' })}>
                <X size={13} aria-hidden />
              </button>
            </span>
          ))}
        </div>
      )}
    </Tarjeta>
  )
}
