import { useCallback, useState } from 'react'
import { CalendarClock, FileSpreadsheet, FileText, Hash, ListChecks, Presentation } from 'lucide-react'
import { useParams, useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { DatosReporte, Grafica } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { Graficas } from '../componentes/Graficas'
import { PanelFiltros } from '../componentes/PanelFiltros'
import { Presentacion } from '../componentes/Presentacion'
import { TablaReporte } from '../componentes/TablaReporte'
import {
  Alerta,
  Boton,
  Encabezado,
  EstadoCarga,
  Indicador,
  Indicadores,
  Tarjeta,
} from '../componentes/ui'
import { guardarArchivo } from '../descargas'
import { iconoReporte } from '../reportesIconos'
import { formatear, hoyISO, useCarga } from '../utilidades'

type Formato = 'xlsx' | 'pdf'

/** Un reporte del catálogo: filtros, cifras clave, gráficas, tabla, presentación y descarga. */
export default function Reporte() {
  const { clave = '' } = useParams()
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const reporte = useCarga(() => api.get<DatosReporte>(`/api/reportes/${clave}/`, filtros), [clave, parametros.toString()])
  const [descargando, setDescargando] = useState<Formato | null>(null)
  const [errorDescarga, setErrorDescarga] = useState<string | null>(null)
  const [presentando, setPresentando] = useState<number | null>(null)
  const cerrarPresentacion = useCallback(() => setPresentando(null), [])
  const datos = reporte.datos

  function cambiar(cambios: Record<string, string>) {
    const nuevos = new URLSearchParams(parametros)
    for (const [nombre, valor] of Object.entries(cambios)) {
      if (valor) nuevos.set(nombre, valor)
      else nuevos.delete(nombre)
    }
    setParametros(nuevos, { replace: true })
  }

  async function descargar(formato: Formato) {
    if (!datos) return
    setDescargando(formato)
    setErrorDescarga(null)
    try {
      const archivo = await api.descargar(`/api/reportes/${clave}/`, { ...filtros, formato })
      guardarArchivo(archivo, `${datos.titulo} ${hoyISO()}.${formato}`)
    } catch (e) {
      setErrorDescarga((e as Error).message)
    } finally {
      setDescargando(null)
    }
  }

  /** Opción del filtro que corresponde a una categoría de la gráfica, si la hay. */
  function opcionDe(grafica: Grafica, nombre: string) {
    const filtro = datos?.filtros.find((f) => f.clave === grafica.filtro)
    const opcion = filtro?.opciones.find((o) => o.nombre === nombre)
    return filtro && opcion ? { filtro: filtro.clave, valor: opcion.valor } : null
  }

  function filtrarDesdeGrafica(grafica: Grafica, nombre: string) {
    const elegida = opcionDe(grafica, nombre)
    if (!elegida) return
    // Un segundo clic en la misma categoría quita el filtro.
    cambiar({ [elegida.filtro]: filtros[elegida.filtro] === elegida.valor ? '' : elegida.valor })
  }

  const sumadas = datos ? datos.columnas.filter((c) => c.sumar).slice(0, 3) : []

  return (
    <>
      <Encabezado
        titulo={datos?.titulo ?? 'Reporte'}
        icono={iconoReporte(clave)}
        subtitulo={datos?.descripcion}
        volver={{ a: '/reportes', texto: 'Reportes' }}
      >
        <Boton icono={Presentation} onClick={() => setPresentando(0)} disabled={!datos?.graficas.length}>
          Presentar
        </Boton>
        <Boton icono={FileSpreadsheet} onClick={() => descargar('xlsx')} disabled={!datos} cargando={descargando === 'xlsx' && 'Generando…'}>
          Excel
        </Boton>
        <Boton variante="primario" icono={FileText} onClick={() => descargar('pdf')} disabled={!datos} cargando={descargando === 'pdf' && 'Generando…'}>
          PDF
        </Boton>
      </Encabezado>
      {errorDescarga && <Alerta tipo="error">{errorDescarga}</Alerta>}
      {datos?.nota && <Alerta tipo={datos.ejemplo ? 'aviso' : 'info'}>{datos.nota}</Alerta>}
      {datos && (
        <PanelFiltros filtros={datos.filtros} valores={filtros} alCambiar={cambiar} />
      )}
      <EstadoCarga cargando={reporte.cargando && !datos} error={reporte.error} />
      {datos && (
        <div className={`reporte-resultado ${reporte.cargando ? 'actualizando' : ''}`}>
          {reporte.cargando && <div className="barra-carga" aria-hidden />}
          <Indicadores>
            <Indicador valor={<CifraAnimada valor={datos.filas.length} />} nombre="Registros" icono={Hash} />
            {sumadas.map((c) => (
              <Indicador
                key={c.clave}
                valor={<CifraAnimada valor={datos.totales[c.clave] ?? 0} pesos={c.tipo === 'pesos'} />}
                nombre={c.tipo === 'pesos' ? `${c.titulo} total` : c.titulo}
                icono={ListChecks}
                tono={c.clave === 'vencidos' && datos.totales[c.clave] ? 'peligro' : 'info'}
              />
            ))}
          </Indicadores>
          <Graficas
            graficas={datos.graficas}
            alElegir={filtrarDesdeGrafica}
            elegible={(g, n) => opcionDe(g, n) !== null}
            alAmpliar={(i) => setPresentando(i + 1)}
          />
          <Tarjeta
            sinRelleno
            titulo={formatear.cantidad(datos.filas.length, 'registro', 'registros')}
            icono={iconoReporte(clave)}
            acciones={
              <span className="reporte-generado tenue">
                <CalendarClock size={14} aria-hidden /> {formatear.fechaHora(datos.generado)}
              </span>
            }
          >
            <TablaReporte reporte={datos} />
          </Tarjeta>
        </div>
      )}
      {datos && presentando !== null && <Presentacion reporte={datos} inicio={presentando} alCerrar={cerrarPresentacion} />}
    </>
  )
}
