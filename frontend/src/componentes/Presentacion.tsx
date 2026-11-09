import { useCallback, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { CalendarClock, ChevronLeft, ChevronRight, Pause, Play, X } from 'lucide-react'
import type { DatosReporte } from '../api/tipos'
import { useContador } from '../animacion'
import { formatear } from '../utilidades'
import { corto } from '../formatoGraficas'
import { TarjetaGrafica } from './Graficas'
import { Logo } from './Marca'

const SEGUNDOS_POR_DIAPOSITIVA = 7

function Cifra({ valor, nombre, pesos }: { valor: number; nombre: string; pesos: boolean }) {
  const vivo = useContador(valor, 1500)
  return (
    <div className="presentacion-cifra">
      <strong>{pesos ? corto(vivo, 'pesos') : formatear.numero(Math.round(vivo))}</strong>
      <span>{nombre}</span>
    </div>
  )
}

function Portada({ reporte }: { reporte: DatosReporte }) {
  const sumadas = reporte.columnas.filter((c) => c.sumar).slice(0, 3)
  return (
    <div className="presentacion-portada">
      <span className="presentacion-institucion">
        <Logo tamano={30} /> {reporte.institucion}
      </span>
      <h1>{reporte.titulo}</h1>
      <p className="presentacion-descripcion">{reporte.descripcion}</p>
      {reporte.filtros_aplicados.length > 0 && (
        <div className="presentacion-filtros">
          {reporte.filtros_aplicados.map((f) => (
            <span key={f.titulo}>
              {f.titulo}: <strong>{f.valor}</strong>
            </span>
          ))}
        </div>
      )}
      <div className="presentacion-cifras">
        <Cifra valor={reporte.filas.length} nombre="Registros" pesos={false} />
        {sumadas.map((c) => (
          <Cifra key={c.clave} valor={reporte.totales[c.clave] ?? 0} nombre={c.titulo} pesos={c.tipo === 'pesos'} />
        ))}
      </div>
      <span className="presentacion-fecha">
        <CalendarClock size={16} aria-hidden /> Corte del {formatear.fechaHora(reporte.generado)}
      </span>
    </div>
  )
}

/**
 * Las gráficas del reporte a pantalla completa, una por diapositiva, para mostrarlas en una reunión.
 * Flechas o espacio para avanzar, Esc para salir, P para el avance automático.
 */
export function Presentacion({ reporte, inicio, alCerrar }: { reporte: DatosReporte; inicio: number; alCerrar: () => void }) {
  const total = reporte.graficas.length + 1
  const [indice, setIndice] = useState(inicio)
  const [direccion, setDireccion] = useState<'adelante' | 'atras'>('adelante')
  const [reproduciendo, setReproduciendo] = useState(false)

  const ir = useCallback(
    (destino: number) => {
      const siguiente = (destino + total) % total
      setDireccion(destino >= indice ? 'adelante' : 'atras')
      setIndice(siguiente)
    },
    [indice, total],
  )

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault()
        ir(indice + 1)
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault()
        ir(indice - 1)
      } else if (e.key === 'Escape') {
        alCerrar()
      } else if (e.key.toLowerCase() === 'p') {
        setReproduciendo((r) => !r)
      }
    }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [indice, ir, alCerrar])

  useEffect(() => {
    document.documentElement.requestFullscreen?.().catch(() => undefined)
    const salir = () => {
      if (!document.fullscreenElement) alCerrar()
    }
    document.addEventListener('fullscreenchange', salir)
    document.body.classList.add('sin-desplazamiento')
    return () => {
      document.removeEventListener('fullscreenchange', salir)
      document.body.classList.remove('sin-desplazamiento')
      if (document.fullscreenElement) document.exitFullscreen().catch(() => undefined)
    }
  }, [alCerrar])

  const grafica = indice > 0 ? reporte.graficas[indice - 1] : null
  const altoGrafica = Math.min(Math.round(window.innerHeight * 0.46), 520)

  return createPortal(
    <div className="presentacion" role="dialog" aria-modal="true" aria-label={`Presentación: ${reporte.titulo}`}>
      <div className="presentacion-fondo" aria-hidden />
      <header className="presentacion-cabeza">
        <span>{reporte.titulo}</span>
        <button type="button" className="presentacion-boton" onClick={alCerrar} title="Salir (Esc)">
          <X size={20} aria-hidden />
        </button>
      </header>

      <main key={indice} className={`presentacion-diapositiva entra-${direccion}`}>
        {grafica ? (
          <div className="presentacion-grafica">
            <span className="presentacion-numero">
              {indice} / {total - 1}
            </span>
            <h2>{grafica.titulo}</h2>
            <div className="presentacion-lienzo">
              <TarjetaGrafica grafica={grafica} alto={altoGrafica} desnuda />
            </div>
          </div>
        ) : (
          <Portada reporte={reporte} />
        )}
      </main>

      <footer className="presentacion-pie">
        <button type="button" className="presentacion-boton" onClick={() => ir(indice - 1)} title="Anterior (←)">
          <ChevronLeft size={22} aria-hidden />
        </button>
        <div className="presentacion-puntos">
          {Array.from({ length: total }, (_, i) => (
            <button
              key={i}
              type="button"
              className={i === indice ? 'activo' : undefined}
              aria-label={i === 0 ? 'Portada' : reporte.graficas[i - 1].titulo}
              onClick={() => ir(i)}
            />
          ))}
        </div>
        <button type="button" className="presentacion-boton" onClick={() => ir(indice + 1)} title="Siguiente (→)">
          <ChevronRight size={22} aria-hidden />
        </button>
        <button
          type="button"
          className={`presentacion-boton ${reproduciendo ? 'activo' : ''}`}
          onClick={() => setReproduciendo(!reproduciendo)}
          title="Avance automático (P)"
        >
          {reproduciendo ? <Pause size={18} aria-hidden /> : <Play size={18} aria-hidden />}
        </button>
      </footer>
      {reproduciendo && (
        <div
          key={`avance-${indice}`}
          className="presentacion-avance"
          style={{ animationDuration: `${SEGUNDOS_POR_DIAPOSITIVA}s` }}
          onAnimationEnd={() => ir(indice + 1)}
        />
      )}
    </div>,
    document.body,
  )
}
