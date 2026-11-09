import { ChartColumn, ChevronRight, FileSpreadsheet, FileText } from 'lucide-react'
import { Link } from 'react-router'
import { api } from '../api/cliente'
import type { DefinicionReporte } from '../api/tipos'
import { Chip, Encabezado, EstadoCarga } from '../componentes/ui'
import { iconoReporte } from '../reportesIconos'
import { useCarga } from '../utilidades'

/** Catálogo de reportes: cada tarjeta abre el reporte con sus filtros y descargas. */
export default function Reportes() {
  const catalogo = useCarga(() => api.get<DefinicionReporte[]>('/api/reportes/'), [])

  return (
    <>
      <Encabezado
        titulo="Reportes"
        icono={ChartColumn}
        subtitulo="Información lista para revisar en pantalla, imprimir o enviar en Excel y PDF."
      />
      <EstadoCarga cargando={catalogo.cargando} error={catalogo.error} />
      {catalogo.datos && (
        <section className="reportes-catalogo">
          {catalogo.datos.map((r) => {
            const Icono = iconoReporte(r.clave)
            return (
              <Link key={r.clave} to={`/reportes/${r.clave}`} className="tarjeta reporte-tarjeta">
                <span className="reporte-icono">
                  <Icono size={22} aria-hidden />
                </span>
                <span className="reporte-titulo">{r.titulo}</span>
                <span className="reporte-descripcion">{r.descripcion}</span>
                <span className="reporte-pie">
                  <span className="reporte-formatos">
                    <FileSpreadsheet size={14} aria-hidden /> Excel
                    <FileText size={14} aria-hidden /> PDF
                  </span>
                  {r.ejemplo && <Chip tono="regular">Ejemplo</Chip>}
                </span>
                <ChevronRight className="reporte-flecha" size={18} aria-hidden />
              </Link>
            )
          })}
        </section>
      )}
    </>
  )
}
