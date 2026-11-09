import { BrowserRouter, Navigate, Route, Routes, useParams } from 'react-router'
import { Diseno } from './componentes/Diseno'
import Bienes from './paginas/Bienes'
import Configuracion from './paginas/Configuracion'
import Asignaciones from './paginas/Asignaciones'
import Bajas from './paginas/Bajas'
import NuevaAsignacion from './paginas/NuevaAsignacion'
import Mantenimientos from './paginas/Mantenimientos'
import Escanear from './paginas/Escanear'
import Consumibles from './paginas/Consumibles'
import NuevaBaja from './paginas/NuevaBaja'
import Entradas from './paginas/Entradas'
import Entrar from './paginas/Entrar'
import FichaBien from './paginas/FichaBien'
import NuevaEntrada from './paginas/NuevaEntrada'
import NuevoPrestamo from './paginas/NuevoPrestamo'
import PrestamoDetalle from './paginas/PrestamoDetalle'
import Prestamos from './paginas/Prestamos'
import Reporte from './paginas/Reporte'
import Reportes from './paginas/Reportes'
import Rotulos from './paginas/Rotulos'
import Tablero from './paginas/Tablero'
import Actividad from './paginas/Actividad'
import Usuarios from './paginas/Usuarios'
import Verificar from './paginas/Verificar'
import { ConPermiso } from './permisos'
import { ProveedorMarca } from './marca'
import { ProveedorSesion, RutaPrivada } from './sesion'

/** Dirección corta que lleva el QR del rótulo (/B/TEC-00012): abre la ficha del bien. */
function AtajoBien() {
  const { codigo = '' } = useParams()
  return <Navigate to={`/bienes/${encodeURIComponent(codigo.toUpperCase())}`} replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <ProveedorMarca>
      <ProveedorSesion>
        <Routes>
          <Route path="/entrar" element={<Entrar />} />
          <Route path="/verificar" element={<Verificar />} />
          <Route path="/verificar/:codigo" element={<Verificar />} />
          <Route
            element={
              <RutaPrivada>
                <Diseno />
              </RutaPrivada>
            }
          >
            <Route index element={<Tablero />} />
            <Route path="bienes" element={<ConPermiso puede="inventario.ver"><Bienes /></ConPermiso>} />
            {/* Esta es la dirección que lleva el QR del rótulo. */}
            <Route path="bienes/:codigo" element={<FichaBien />} />
            <Route path="b/:codigo" element={<AtajoBien />} />
            <Route path="entradas" element={<ConPermiso puede="inventario.ver"><Entradas /></ConPermiso>} />
            <Route path="entradas/nueva" element={<ConPermiso puede="inventario.editar"><NuevaEntrada /></ConPermiso>} />
            <Route path="rotulos" element={<ConPermiso puede="inventario.editar"><Rotulos /></ConPermiso>} />
            <Route path="prestamos" element={<ConPermiso puede="prestamos.ver"><Prestamos /></ConPermiso>} />
            <Route path="consumibles" element={<ConPermiso puede="consumibles.ver"><Consumibles /></ConPermiso>} />
            <Route path="bajas" element={<ConPermiso puede="bajas.ver"><Bajas /></ConPermiso>} />
            <Route path="asignaciones" element={<ConPermiso puede="asignaciones.ver"><Asignaciones /></ConPermiso>} />
            <Route path="mantenimientos" element={<ConPermiso puede="mantenimientos.ver"><Mantenimientos /></ConPermiso>} />
            <Route path="escanear" element={<ConPermiso puede="inventario.ver"><Escanear /></ConPermiso>} />
            <Route path="asignaciones/nueva" element={<ConPermiso puede="asignaciones.editar"><NuevaAsignacion /></ConPermiso>} />
            <Route path="bajas/nueva" element={<ConPermiso puede="bajas.editar"><NuevaBaja /></ConPermiso>} />
            <Route path="prestamos/nuevo" element={<ConPermiso puede="prestamos.editar"><NuevoPrestamo /></ConPermiso>} />
            <Route path="prestamos/:id" element={<PrestamoDetalle />} />
            <Route path="configuracion" element={<ConPermiso puede="configuracion.editar"><Configuracion /></ConPermiso>} />
            <Route path="usuarios" element={<ConPermiso puede="usuarios.editar"><Usuarios /></ConPermiso>} />
            <Route path="actividad" element={<ConPermiso puede="actividad.ver"><Actividad /></ConPermiso>} />
            <Route path="reportes" element={<ConPermiso puede="reportes.ver"><Reportes /></ConPermiso>} />
            <Route path="reportes/:clave" element={<ConPermiso puede="reportes.ver"><Reporte /></ConPermiso>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </ProveedorSesion>
      </ProveedorMarca>
    </BrowserRouter>
  )
}
