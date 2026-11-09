import { createElement, useState } from 'react'
import { Archive, ArchiveX, FileText, Paperclip, PenLine, Plus, Stamp, Wallet } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Baja, FiltroReporte, Pagina, ResumenBajas } from '../api/tipos'
import { MOTIVOS_BAJA } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { PanelFiltros } from '../componentes/PanelFiltros'
import { DialogoFirmas } from '../componentes/Firmas'
import { Alerta, Boton, BotonEnlace, Encabezado, EstadoCarga, Indicador, Indicadores, Paginacion, Tarjeta, Vacio } from '../componentes/ui'
import { abrirPdf } from '../descargas'
import { ICONOS_MOTIVO } from '../iconosBaja'
import { Si } from '../permisos'
import { formatear, useCarga } from '../utilidades'

function TarjetaBaja({ baja, indice, alAbrirActa, alFirmar }: { baja: Baja; indice: number; alAbrirActa: () => void; alFirmar: () => void }) {
  return (
    <article className={`baja-tarjeta motivo-${baja.motivo}`} style={{ animationDelay: `${Math.min(indice, 12) * 45}ms` }}>
      <header>
        <span className="baja-icono">{createElement(ICONOS_MOTIVO[baja.motivo] ?? ArchiveX, { size: 20, 'aria-hidden': true })}</span>
        <span className="baja-titulo">
          <span className="baja-numero">{baja.numero}</span>
          <strong>{baja.motivo_nombre}</strong>
        </span>
        <span className="tenue">{formatear.fecha(baja.fecha)}</span>
      </header>
      <p className="baja-descripcion">{baja.descripcion}</p>
      <div className="baja-bienes">
        {baja.items.slice(0, 6).map((i) => (
          <span key={i.codigo} title={`${i.nombre} · ${i.estado_nombre}`}>
            {i.codigo}
          </span>
        ))}
        {baja.items.length > 6 && <span className="mas">+{baja.items.length - 6}</span>}
      </div>
      <dl className="baja-datos">
        <div>
          <dt>Bienes</dt>
          <dd>{baja.total_bienes}</dd>
        </div>
        <div>
          <dt>Valor retirado</dt>
          <dd>{formatear.pesos(baja.valor)}</dd>
        </div>
        <div className="ancho">
          <dt>
            <Stamp size={12} aria-hidden /> Autoriza
          </dt>
          <dd>{baja.autorizada_por}</dd>
        </div>
      </dl>
      <footer>
        <Boton icono={PenLine} onClick={alFirmar}>
          Firmas
        </Boton>
        <Boton icono={FileText} onClick={alAbrirActa}>
          Acta PDF
        </Boton>
        {baja.soporte && (
          <a className="boton boton-secundario" href={baja.soporte} target="_blank" rel="noreferrer">
            <Paperclip size={16} aria-hidden /> Soporte
          </a>
        )}
        <span className="tenue baja-registro">Registró {baja.registrada_por_nombre}</span>
      </footer>
    </article>
  )
}

/** Actas de baja: qué salió del inventario, por qué, quién lo autorizó y por cuánto valor. */
export default function Bajas() {
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const pagina = Number(filtros.page ?? 1)
  const [error, setError] = useState<string | null>(null)
  const [firmando, setFirmando] = useState<number | null>(null)
  const resumen = useCarga(() => api.get<ResumenBajas>('/api/bajas/resumen/'), [])
  const bajas = useCarga(() => api.get<Pagina<Baja>>('/api/bajas/', filtros), [parametros.toString()])

  const definiciones: FiltroReporte[] = [
    { clave: 'motivo', titulo: 'Motivo', tipo: 'opcion', opciones: MOTIVOS_BAJA.map((m) => ({ valor: m.valor, nombre: m.nombre })) },
    { clave: 'desde', titulo: 'Desde', tipo: 'fecha', opciones: [] },
    { clave: 'hasta', titulo: 'Hasta', tipo: 'fecha', opciones: [] },
  ]

  function cambiar(cambios: Record<string, string>) {
    const nuevos = new URLSearchParams(parametros)
    for (const [clave, valor] of Object.entries(cambios)) {
      if (valor) nuevos.set(clave, valor)
      else nuevos.delete(clave)
    }
    if (!('page' in cambios)) nuevos.delete('page')
    setParametros(nuevos, { replace: true })
  }

  async function acta(baja: Baja) {
    setError(null)
    try {
      await abrirPdf(api.descargar(`/api/bajas/${baja.id}/acta/`), `${baja.numero}.pdf`)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <>
      <Encabezado titulo="Bajas" icono={Archive} subtitulo="Bienes retirados del inventario, con su acta firmada.">
        <Si puede="bajas.editar">
          <BotonEnlace a="/bajas/nueva" variante="primario" icono={Plus}>
            Registrar baja
          </BotonEnlace>
        </Si>
      </Encabezado>
      {error && <Alerta tipo="error">{error}</Alerta>}
      {resumen.datos && (
        <Indicadores>
          <Indicador icono={FileText} valor={<CifraAnimada valor={resumen.datos.actas} />} nombre="Actas este año" />
          <Indicador icono={ArchiveX} tono="aviso" valor={<CifraAnimada valor={resumen.datos.bienes} />} nombre="Bienes retirados" />
          <Indicador icono={Wallet} tono="info" valor={<CifraAnimada valor={Number(resumen.datos.valor)} pesos />} nombre="Valor retirado" />
        </Indicadores>
      )}
      <PanelFiltros titulo="Filtrar bajas" filtros={definiciones} valores={filtros} alCambiar={cambiar} />
      <EstadoCarga cargando={bajas.cargando && !bajas.datos} error={bajas.error} />
      {bajas.datos &&
        (bajas.datos.results.length ? (
          <>
            <div className="bajas-tarjetas" key={parametros.toString()}>
              {bajas.datos.results.map((b, i) => (
                <TarjetaBaja key={b.id} baja={b} indice={i} alAbrirActa={() => acta(b)} alFirmar={() => setFirmando(b.id)} />
              ))}
            </div>
            <Paginacion
              pagina={pagina}
              total={bajas.datos.count}
              hayAnterior={Boolean(bajas.datos.previous)}
              haySiguiente={Boolean(bajas.datos.next)}
              alCambiar={(p) => cambiar({ page: String(p) })}
            />
          </>
        ) : (
          <Tarjeta>
            <Vacio icono={Archive}>No hay bajas con esos filtros.</Vacio>
          </Tarjeta>
        ))}
      {firmando !== null && <DialogoFirmas tipo="baja" id={firmando} alCerrar={() => setFirmando(null)} />}
    </>
  )
}
