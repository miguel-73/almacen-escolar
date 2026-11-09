import { useState } from 'react'
import { createElement } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Boxes, Handshake, HeartHandshake, Landmark, PackagePlus, Paperclip, Printer, ShoppingCart, User } from 'lucide-react'
import { api } from '../api/cliente'
import type { Entrada, Pagina, TipoEntrada } from '../api/tipos'
import { Alerta, Boton, BotonEnlace, Encabezado, EstadoCarga, Paginacion, Tarjeta, Vacio } from '../componentes/ui'
import { descargarRotulos } from '../rotulos'
import { Si } from '../permisos'
import { formatear, useCarga } from '../utilidades'

const TIPOS: Record<TipoEntrada, { icono: LucideIcon; clase: string }> = {
  dotacion_sed: { icono: Landmark, clase: 'tipo-dotacion' },
  compra: { icono: ShoppingCart, clase: 'tipo-compra' },
  donacion: { icono: HeartHandshake, clase: 'tipo-donacion' },
  comodato: { icono: Handshake, clase: 'tipo-comodato' },
}

const formatoMes = new Intl.DateTimeFormat('es-CO', { month: 'long', year: 'numeric' })

/** Agrupa las entradas por mes, en el orden en que llegan (de la más reciente a la más vieja). */
function porMes(entradas: Entrada[]): { mes: string; entradas: Entrada[] }[] {
  const grupos: { mes: string; entradas: Entrada[] }[] = []
  for (const entrada of entradas) {
    const mes = formatoMes.format(new Date(`${entrada.fecha.slice(0, 10)}T12:00`))
    const ultimo = grupos.at(-1)
    if (ultimo?.mes === mes) ultimo.entradas.push(entrada)
    else grupos.push({ mes, entradas: [entrada] })
  }
  return grupos
}

/** Compras, donaciones, comodatos y dotaciones, como una línea de tiempo por mes. */
export default function Entradas() {
  const [pagina, setPagina] = useState(1)
  const [errorRotulos, setErrorRotulos] = useState<string | null>(null)
  const { datos, cargando, error } = useCarga(
    () => api.get<Pagina<Entrada>>('/api/inventario/entradas/', { page: pagina }),
    [pagina],
  )

  async function rotulos(entrada: number) {
    setErrorRotulos(null)
    try {
      await descargarRotulos({ entrada })
    } catch (e) {
      setErrorRotulos((e as Error).message)
    }
  }

  return (
    <>
      <Encabezado titulo="Entradas" icono={PackagePlus} subtitulo="Compras, donaciones, comodatos y dotaciones de la Secretaría.">
        <Si puede="inventario.editar">
          <BotonEnlace a="/entradas/nueva" variante="primario" icono={PackagePlus}>
            Registrar entrada
          </BotonEnlace>
        </Si>
      </Encabezado>
      {errorRotulos && <Alerta tipo="error">{errorRotulos}</Alerta>}
      <EstadoCarga cargando={cargando && !datos} error={error} />
      {datos && (
        <Tarjeta sinRelleno titulo={formatear.cantidad(datos.count, 'entrada', 'entradas')} icono={PackagePlus}>
          {datos.results.length ? (
            <div className="entradas-linea" key={pagina}>
              {porMes(datos.results).map((grupo) => (
                <section key={grupo.mes} className="entradas-mes">
                  <h3>{grupo.mes}</h3>
                  <ol>
                    {grupo.entradas.map((e, i) => {
                      const tipo = TIPOS[e.tipo]
                      return (
                        <li key={e.id} className={tipo.clase} style={{ animationDelay: `${i * 50}ms` }}>
                          <span className="entrada-icono">{createElement(tipo.icono, { size: 18, 'aria-hidden': true })}</span>
                          <div className="entrada-tarjeta">
                            <div className="entrada-cabeza">
                              <span className="entrada-tipo">{e.tipo_nombre}</span>
                              <span className="tenue">{formatear.fecha(e.fecha)}</span>
                            </div>
                            <strong>{e.origen}</strong>
                            {e.documento_referencia && <span className="tenue">{e.documento_referencia}</span>}
                            <div className="entrada-pie">
                              <span>
                                <Boxes size={14} aria-hidden /> {formatear.cantidad(e.total_bienes, 'bien', 'bienes')}
                              </span>
                              <span>
                                <User size={14} aria-hidden /> {e.registrada_por_nombre}
                              </span>
                              {e.soporte && (
                                <a href={e.soporte} target="_blank" rel="noreferrer">
                                  <Paperclip size={14} aria-hidden /> Soporte
                                </a>
                              )}
                              <Si puede="inventario.editar">
                                <Boton tamano="pequeno" icono={Printer} onClick={() => rotulos(e.id)}>
                                  Rótulos
                                </Boton>
                              </Si>
                            </div>
                          </div>
                        </li>
                      )
                    })}
                  </ol>
                </section>
              ))}
            </div>
          ) : (
            <Vacio icono={PackagePlus}>Todavía no hay entradas.</Vacio>
          )}
          <Paginacion
            pagina={pagina}
            total={datos.count}
            hayAnterior={Boolean(datos.previous)}
            haySiguiente={Boolean(datos.next)}
            alCambiar={setPagina}
          />
        </Tarjeta>
      )}
    </>
  )
}
