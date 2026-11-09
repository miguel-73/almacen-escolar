import { Check, Monitor, Moon, Palette, PanelLeftClose, School, Sun } from 'lucide-react'
import type { Apariencia } from '../api/tipos'
import { useApariencia } from '../apariencia'
import { COLORES } from '../colorMarca'
import { useMarca } from '../marca'
import { Casilla } from './ui'

const TEMAS: { valor: Apariencia['tema']; nombre: string; icono: typeof Sun }[] = [
  { valor: 'auto', nombre: 'Automático', icono: Monitor },
  { valor: 'claro', nombre: 'Claro', icono: Sun },
  { valor: 'oscuro', nombre: 'Oscuro', icono: Moon },
]

/** Cómo ve el sistema esta persona: solo cambia su pantalla, en cualquier equipo donde entre. */
export function AparienciaPersonal() {
  const { apariencia, cambiar } = useApariencia()
  const { institucion } = useMarca()
  const propio = apariencia.color

  return (
    <section className="apariencia">
      <h3>
        <Palette size={17} aria-hidden /> Apariencia
      </h3>
      <p className="tenue">Solo cambia lo que usted ve; los demás siguen viendo lo suyo.</p>

      <span className="apariencia-etiqueta">Color</span>
      <div className="colegio-colores apariencia-colores" role="radiogroup" aria-label="Color">
        <button
          type="button"
          role="radio"
          aria-checked={!propio}
          className={`apariencia-colegio ${!propio ? 'activo' : ''}`}
          onClick={() => cambiar({ color: '' })}
          title="Usar el color del colegio"
        >
          <span style={{ background: institucion?.color ?? COLORES[0].color }}>{!propio && <Check size={14} aria-hidden />}</span>
          <School size={14} aria-hidden /> Del colegio
        </button>
        {COLORES.map((c) => (
          <button
            key={c.color}
            type="button"
            role="radio"
            aria-checked={propio === c.color}
            aria-label={c.nombre}
            title={c.nombre}
            className="colegio-color"
            style={{ background: c.color }}
            onClick={() => cambiar({ color: c.color })}
          >
            {propio === c.color && <Check size={16} aria-hidden />}
          </button>
        ))}
        <label className="colegio-color-libre" title="Otro color">
          <input type="color" value={propio || institucion?.color || COLORES[0].color} onChange={(e) => cambiar({ color: e.target.value })} />
        </label>
      </div>

      <span className="apariencia-etiqueta">Tema</span>
      <div className="apariencia-temas" role="radiogroup" aria-label="Tema">
        {TEMAS.map(({ valor, nombre, icono: Icono }) => (
          <button
            key={valor}
            type="button"
            role="radio"
            aria-checked={apariencia.tema === valor}
            className={apariencia.tema === valor ? 'activo' : undefined}
            onClick={() => cambiar({ tema: valor })}
          >
            <Icono size={16} aria-hidden /> {nombre}
          </button>
        ))}
      </div>

      <div className="apariencia-menu">
        <PanelLeftClose size={16} aria-hidden />
        <Casilla etiqueta="Menú plegado (solo íconos)" marcada={apariencia.menu_plegado} alCambiar={(m) => cambiar({ menu_plegado: m })} />
      </div>
    </section>
  )
}
