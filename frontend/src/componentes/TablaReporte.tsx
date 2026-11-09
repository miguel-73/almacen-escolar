import { Fragment, useState } from 'react'
import type { ColumnaReporte, DatosReporte, ValorReporte } from '../api/tipos'
import { formatear } from '../utilidades'
import { Chip, Codigo, Paginacion, Selector, Vacio } from './ui'

type Tono = 'bueno' | 'regular' | 'danado' | 'info' | 'neutro'

const TONOS: Record<string, Tono> = {
  Bueno: 'bueno',
  Regular: 'regular',
  Dañado: 'danado',
  'Paz y salvo': 'bueno',
  Pendiente: 'regular',
  Agotado: 'danado',
  'Bajo el mínimo': 'regular',
  'En el mínimo': 'info',
}

const NUMERICAS = new Set(['numero', 'pesos'])

/** Un valor de reporte con el formato de su columna. */
export function ValorCelda({ columna, valor }: { columna: ColumnaReporte; valor: ValorReporte }) {
  if (valor === null || valor === '') return <span className="tenue">—</span>
  if (columna.clave === 'codigo') return <Codigo valor={String(valor)} a />
  switch (columna.tipo) {
    case 'pesos':
      return <>{formatear.pesos(valor)}</>
    case 'numero':
      return <>{formatear.numero(Number(valor))}</>
    case 'fecha':
      return <>{formatear.fecha(String(valor))}</>
    case 'fecha_hora':
      return <>{formatear.fechaHora(String(valor))}</>
    case 'estado':
      return (
        <Chip tono={TONOS[String(valor)] ?? 'neutro'} punto>
          {valor}
        </Chip>
      )
    default:
      return <>{valor}</>
  }
}

function sumar(columnas: ColumnaReporte[], filas: DatosReporte['filas']): Record<string, number> {
  return Object.fromEntries(
    columnas.filter((c) => c.sumar).map((c) => [c.clave, filas.reduce((t, f) => t + Number(f[c.clave] ?? 0), 0)]),
  )
}

const TAMANOS = [10, 25, 50]

/**
 * Misma tabla que el Excel y el PDF: grupos con subtotal y total al final.
 * Se ve de a 10 filas por página; las gráficas y los totales siguen usando todas las filas.
 */
export function TablaReporte({ reporte }: { reporte: DatosReporte }) {
  const { agrupar_por: grupo, filas, totales } = reporte
  const columnas = reporte.columnas.filter((c) => c.clave !== grupo)
  const [tamano, setTamano] = useState(TAMANOS[0])
  const [pagina, setPagina] = useState(1)
  // Cuando cambian los datos (otro filtro), se vuelve a la primera página.
  const [version, setVersion] = useState(reporte.generado)
  if (version !== reporte.generado) {
    setVersion(reporte.generado)
    setPagina(1)
  }
  if (!filas.length) return <Vacio>No hay datos con esos filtros.</Vacio>

  const paginas = Math.max(1, Math.ceil(filas.length / tamano))
  const actual = Math.min(pagina, paginas)
  const desde = (actual - 1) * tamano
  const visibles = filas.slice(desde, desde + tamano)

  // Cada grupo completo (para su conteo y subtotal), aunque se vea partido entre páginas.
  const porGrupo = new Map<string, DatosReporte['filas']>()
  if (grupo) for (const fila of filas) porGrupo.set(String(fila[grupo] ?? ''), [...(porGrupo.get(String(fila[grupo] ?? '')) ?? []), fila])

  const secciones: { titulo: string | null; filas: DatosReporte['filas']; sigue: boolean; termina: boolean }[] = []
  visibles.forEach((fila, i) => {
    const titulo = grupo ? String(fila[grupo] ?? '') : null
    const ultima = secciones.at(-1)
    if (ultima && ultima.titulo === titulo) ultima.filas.push(fila)
    else {
      const anterior = filas[desde + i - 1]
      secciones.push({ titulo, filas: [fila], sigue: Boolean(grupo && anterior && String(anterior[grupo] ?? '') === titulo), termina: false })
    }
  })
  for (const seccion of secciones) {
    const ultimaFila = filas.indexOf(seccion.filas[seccion.filas.length - 1])
    const siguiente = filas[ultimaFila + 1]
    seccion.termina = !grupo || !siguiente || String(siguiente[grupo] ?? '') !== seccion.titulo
  }
  const hayTotales = Object.keys(totales).length > 0

  const filaTotales = (etiqueta: string, sumas: Record<string, number>, clase: string) => (
    <tr className={clase}>
      {columnas.map((c, i) => (
        <td key={c.clave} className={NUMERICAS.has(c.tipo) ? 'derecha' : undefined}>
          {c.clave in sumas ? <ValorCelda columna={c} valor={sumas[c.clave]} /> : i === 0 ? etiqueta : null}
        </td>
      ))}
    </tr>
  )

  return (
    <div className="tabla-contenedor">
      <table className="tabla-reporte" style={{ minWidth: columnas.length * 130 }}>
        <thead>
          <tr>
            {columnas.map((c) => (
              <th key={c.clave} className={NUMERICAS.has(c.tipo) ? 'derecha' : undefined}>
                {c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {secciones.map((seccion, indice) => (
            <Fragment key={`${seccion.titulo}-${indice}`}>
              {seccion.titulo !== null && (
                <tr className="fila-grupo">
                  <td colSpan={columnas.length}>
                    {seccion.titulo}
                    <span className="fila-grupo-cuenta">{porGrupo.get(seccion.titulo)?.length}</span>
                    {seccion.sigue && <span className="fila-grupo-sigue">viene de la página anterior</span>}
                  </td>
                </tr>
              )}
              {seccion.filas.map((fila, i) => (
                <tr key={i}>
                  {columnas.map((c) => (
                    <td key={c.clave} className={NUMERICAS.has(c.tipo) ? 'derecha' : undefined}>
                      <ValorCelda columna={c} valor={fila[c.clave]} />
                    </td>
                  ))}
                </tr>
              ))}
              {seccion.titulo !== null &&
                seccion.termina &&
                hayTotales &&
                filaTotales('Subtotal', sumar(columnas, porGrupo.get(seccion.titulo) ?? []), 'fila-subtotal')}
            </Fragment>
          ))}
        </tbody>
        {hayTotales && <tfoot>{filaTotales(`Total · ${formatear.cantidad(filas.length, 'registro', 'registros')}`, totales, 'fila-total')}</tfoot>}
      </table>
      <div className="tabla-paginas">
        <span className="tenue">
          Mostrando {formatear.numero(desde + 1)}–{formatear.numero(desde + visibles.length)} de {formatear.numero(filas.length)}
        </span>
        <div className="tabla-tamano">
          Filas por página
          <Selector
            aria-label="Filas por página"
            value={tamano}
            opciones={TAMANOS.map((t) => ({ valor: t, nombre: String(t) }))}
            alCambiar={(v) => {
              setTamano(Number(v))
              setPagina(1)
            }}
          />
        </div>
        <Paginacion
          pagina={actual}
          total={filas.length}
          tamano={tamano}
          hayAnterior={actual > 1}
          haySiguiente={actual < paginas}
          alCambiar={setPagina}
        />
      </div>
    </div>
  )
}
