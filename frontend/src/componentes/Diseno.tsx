import { useEffect, useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  Archive,
  ArrowLeftRight,
  Boxes,
  ChartColumn,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Monitor,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Sun,
  Search,
  PackagePlus,
  QrCode,
  ScanLine,
  Settings,
  ShoppingBasket,
  UserCheck,
  Users,
  Wrench,
  X,
} from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router'
import type { Capacidad } from '../api/tipos'
import { useSesion } from '../sesion'
import { aplicarTema, fijarColores } from '../colorMarca'
import { useApariencia } from '../apariencia'
import { useMarca } from '../marca'
import type { Tema } from '../colorMarca'
import { DialogoPerfil } from './DialogoPerfil'
import { BotonInstalar } from './BotonInstalar'
import { Buscador } from './Buscador'
import { Marca } from './Marca'
import { Avatar } from './ui'
import { registrarVisita } from '../navegacion'

type Opcion = { ruta: string; nombre: string; icono: LucideIcon; pronto?: boolean; puede?: Capacidad }

const MENU: { grupo: string; opciones: Opcion[] }[] = [
  {
    grupo: 'Inventario',
    opciones: [
      { ruta: '/', nombre: 'Tablero', icono: LayoutDashboard },
      { ruta: '/bienes', nombre: 'Bienes', icono: Boxes, puede: 'inventario.ver' },
      { ruta: '/escanear', nombre: 'Escanear', icono: ScanLine, puede: 'inventario.ver' },
      { ruta: '/entradas', nombre: 'Entradas', icono: PackagePlus, puede: 'inventario.ver' },
      { ruta: '/rotulos', nombre: 'Rótulos', icono: QrCode, puede: 'inventario.editar' },
    ],
  },
  {
    grupo: 'Movimientos',
    opciones: [
      { ruta: '/prestamos', nombre: 'Préstamos', icono: ArrowLeftRight, puede: 'prestamos.ver' },
      { ruta: '/asignaciones', nombre: 'Asignaciones', icono: UserCheck, puede: 'asignaciones.ver' },
      { ruta: '/consumibles', nombre: 'Consumibles', icono: ShoppingBasket, puede: 'consumibles.ver' },
      { ruta: '/mantenimientos', nombre: 'Mantenimientos', icono: Wrench, puede: 'mantenimientos.ver' },
      { ruta: '/bajas', nombre: 'Bajas', icono: Archive, puede: 'bajas.ver' },
    ],
  },
  {
    grupo: 'Administración',
    opciones: [
      { ruta: '/configuracion', nombre: 'Configuración', icono: Settings, puede: 'configuracion.editar' },
      { ruta: '/usuarios', nombre: 'Usuarios y roles', icono: Users, puede: 'usuarios.editar' },
      { ruta: '/actividad', nombre: 'Actividad', icono: History, puede: 'actividad.ver' },
      { ruta: '/reportes', nombre: 'Reportes', icono: ChartColumn, puede: 'reportes.ver' },
    ],
  },
]

/** Marco de todas las pantallas internas: menú lateral, barra superior y contenido. */
const SIGUIENTE_TEMA: Record<Tema, { tema: Tema; icono: LucideIcon; texto: string }> = {
  auto: { tema: 'claro', icono: Monitor, texto: 'Tema automático (como el equipo)' },
  claro: { tema: 'oscuro', icono: Sun, texto: 'Tema claro' },
  oscuro: { tema: 'auto', icono: Moon, texto: 'Tema oscuro' },
}

export function Diseno() {
  const { usuario, salir } = useSesion()
  const { recargar: recargarColegio } = useMarca()
  // Con sesión, el colegio entrega su nombre y su escudo (sin sesión solo el color).
  useEffect(recargarColegio, [recargarColegio])
  const [abierto, setAbierto] = useState(false)
  const { apariencia, cambiar: cambiarApariencia } = useApariencia()
  const { menu_plegado: plegado, tema, color } = apariencia
  const [perfil, setPerfil] = useState(false)
  const IconoTema = SIGUIENTE_TEMA[tema].icono

  // La apariencia es de cada persona: su color (o el del colegio) y su tema, en cualquier equipo.
  useEffect(() => {
    fijarColores({ usuario: color })
    aplicarTema(tema)
  }, [color, tema])
  useEffect(() => () => fijarColores({ usuario: '' }), [])

  const plegar = () => void cambiarApariencia({ menu_plegado: !plegado })
  const cambiarTema = () => void cambiarApariencia({ tema: SIGUIENTE_TEMA[tema].tema })
  const ubicacion = useLocation()
  // Antes de pintar la pantalla nueva, para que su botón de volver sepa de dónde se vino.
  registrarVisita(ubicacion.key)
  const [rutaAnterior, setRutaAnterior] = useState(ubicacion.pathname)
  if (rutaAnterior !== ubicacion.pathname) {
    setRutaAnterior(ubicacion.pathname)
    setAbierto(false)
  }
  const nombre = usuario?.nombre ?? ''
  const [buscando, setBuscando] = useState(false)
  const menu = MENU.map(({ grupo, opciones }) => ({
    grupo,
    opciones: opciones.filter((o) => !o.puede || usuario?.capacidades.includes(o.puede)),
  })).filter(({ opciones }) => opciones.length)

  useEffect(() => {
    const atajo = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setBuscando((b) => !b)
      }
    }
    window.addEventListener('keydown', atajo)
    return () => window.removeEventListener('keydown', atajo)
  }, [])

  return (
    <div className={`app ${plegado ? 'plegado' : ''}`}>
      <div className="fondo-app" aria-hidden />
      <aside className={`lateral ${abierto ? 'abierto' : ''}`}>
        <div className="lateral-marca">
          <Marca claro />
          <button
            type="button"
            className="lateral-plegar solo-escritorio"
            aria-label={plegado ? 'Mostrar el menú' : 'Plegar el menú'}
            title={plegado ? 'Mostrar el menú' : 'Plegar el menú'}
            onClick={plegar}
          >
            {plegado ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
          <button type="button" className="lateral-cerrar" aria-label="Cerrar menú" onClick={() => setAbierto(false)}>
            <X size={20} />
          </button>
        </div>
        <button type="button" className="lateral-buscar" title="Buscar (Ctrl K)" onClick={() => setBuscando(true)}>
          <Search size={16} aria-hidden />
          <span>Buscar…</span>
          <kbd>Ctrl K</kbd>
        </button>
        <nav className="menu">
          {menu.map(({ grupo, opciones }) => (
            <div key={grupo} className="menu-seccion">
              <p className="menu-grupo">{grupo}</p>
              {opciones.map(({ ruta, nombre: texto, icono: Icono, pronto }) => (
                <NavLink
                  key={ruta}
                  to={ruta}
                  end={ruta === '/'}
                  className={`menu-opcion ${pronto ? 'menu-pronto' : ''}`}
                  title={plegado ? texto : undefined}
                >
                  <Icono size={18} aria-hidden />
                  <span>{texto}</span>
                  {pronto && <span className="etiqueta-pronto">Pronto</span>}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <BotonInstalar />
        <div className="lateral-usuario">
          <button type="button" className="avatar-boton" onClick={() => setPerfil(true)} title="Mi perfil" aria-label="Mi perfil">
            <Avatar nombre={nombre} foto={usuario?.foto} />
          </button>
          <div className="lateral-usuario-texto">
            <strong>{nombre}</strong>
            <span>{usuario?.rol_nombre}</span>
          </div>
          <div className="lateral-acciones">
            <button type="button" className="lateral-salir" onClick={cambiarTema} aria-label={SIGUIENTE_TEMA[tema].texto} title={SIGUIENTE_TEMA[tema].texto}>
              <IconoTema size={17} />
            </button>
            <button type="button" className="lateral-salir" onClick={salir} aria-label="Cerrar sesión" title="Cerrar sesión">
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>
      {abierto && <div className="velo-menu" onClick={() => setAbierto(false)} aria-hidden />}
      <div className="principal">
        <header className="barra-movil">
          <button type="button" className="boton-menu" aria-label="Abrir menú" onClick={() => setAbierto(true)}>
            <Menu size={22} />
          </button>
          <Marca />
          <NavLink to="/escanear" className="boton-menu barra-movil-escanear" aria-label="Escanear un rótulo">
            <ScanLine size={20} />
          </NavLink>
          <button type="button" className="boton-menu barra-movil-buscar" aria-label="Buscar" onClick={() => setBuscando(true)}>
            <Search size={20} />
          </button>
        </header>
        <main className="contenido">
          <Outlet />
        </main>
        {perfil && <DialogoPerfil alCerrar={() => setPerfil(false)} />}
        {buscando && (
          <Buscador
            paginas={menu.flatMap(({ opciones }) => opciones.filter((o) => !o.pronto))}
            alCerrar={() => setBuscando(false)}
          />
        )}
      </div>
    </div>
  )
}
