import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowLeftRight, Keyboard, MapPin, ScanLine, User, Wrench } from 'lucide-react'
import { useNavigate } from 'react-router'
import { api } from '../api/cliente'
import type { BienDetalle } from '../api/tipos'
import { codigoDe, Escaner } from '../componentes/Escaner'
import { IconoCategoria } from '../componentes/IconoCategoria'
import { Alerta, Boton, BotonEnlace, Casilla, Chip, Encabezado, EtiquetaEstado, Tarjeta, Vacio } from '../componentes/ui'
import { Si } from '../permisos'

type Lectura = { codigo: string; bien: BienDetalle | null; cuando: Date }

const CLAVE_DIRECTO = 'almacen.escanear-directo'

function leerDirecto(): boolean {
  try {
    return localStorage.getItem(CLAVE_DIRECTO) === '1'
  } catch {
    return false
  }
}

/** Escanear un rótulo: con la cámara del celular o con un lector USB, y ver el bien al instante. */
export default function Escanear() {
  const navegar = useNavigate()
  const campo = useRef<HTMLInputElement>(null)
  const [codigo, setCodigo] = useState('')
  const [lecturas, setLecturas] = useState<Lectura[]>([])
  const [directo, setDirecto] = useState(leerDirecto)
  const [camara, setCamara] = useState(true)
  const actual = lecturas[0]

  async function buscar(texto: string) {
    const valor = codigoDe(texto)
    if (!valor) return
    if (directo) {
      navegar(`/bienes/${encodeURIComponent(valor)}`)
      return
    }
    const bien = await api.get<BienDetalle>(`/api/inventario/bienes/${encodeURIComponent(valor)}/`).catch(() => null)
    setLecturas((l) => [{ codigo: valor, bien, cuando: new Date() }, ...l.filter((x) => x.codigo !== valor)].slice(0, 30))
  }

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    void buscar(codigo)
    setCodigo('')
    campo.current?.focus()
  }

  function cambiarDirecto(valor: boolean) {
    setDirecto(valor)
    try {
      localStorage.setItem(CLAVE_DIRECTO, valor ? '1' : '0')
    } catch {
      /* Vale para esta visita. */
    }
  }

  return (
    <>
      <Encabezado titulo="Escanear" icono={ScanLine} subtitulo="Apunte la cámara al rótulo o use un lector de códigos: el bien aparece al instante." />
      <div className="escanear">
        <Tarjeta className="escanear-lector">
          {camara ? (
            <Escaner alLeer={(c) => void buscar(c)} />
          ) : (
            <div className="escaner escaner-error">
              <Keyboard size={34} aria-hidden />
              <p>Cámara apagada. Use el lector USB o escriba el código.</p>
            </div>
          )}
          <form className="escanear-manual" onSubmit={enviar}>
            <input
              ref={campo}
              autoFocus
              placeholder="Lector USB o código: TEC-00012"
              value={codigo}
              onChange={(e) => setCodigo(e.target.value)}
              aria-label="Código del bien"
            />
            <Boton type="submit" variante="primario">
              Buscar
            </Boton>
          </form>
          <div className="escanear-opciones">
            <Casilla etiqueta="Usar la cámara" marcada={camara} alCambiar={setCamara} />
            <Casilla etiqueta="Abrir la ficha al leer" marcada={directo} alCambiar={cambiarDirecto} />
          </div>
        </Tarjeta>

        <div className="escanear-resultado">
          {!actual ? (
            <Tarjeta>
              <Vacio icono={ScanLine}>Todavía no ha leído ningún rótulo.</Vacio>
            </Tarjeta>
          ) : actual.bien ? (
            <Tarjeta className={`escanear-bien estado-${actual.bien.estado}`} key={`${actual.codigo}-${actual.cuando.getTime()}`}>
              <div className="escanear-bien-cabeza">
                {actual.bien.foto ? (
                  <img src={actual.bien.foto} alt="" className="escanear-foto" />
                ) : (
                  <span className="escanear-foto escanear-foto-vacia">
                    <IconoCategoria nombre={actual.bien.categoria_nombre} tamano={30} />
                  </span>
                )}
                <div>
                  <span className="codigo">{actual.bien.codigo}</span>
                  <h2>{actual.bien.nombre}</h2>
                  <div className="acciones">
                    <EtiquetaEstado estado={actual.bien.estado} nombre={actual.bien.estado_nombre} />
                    {!actual.bien.activo && <Chip tono="neutro">Dado de baja</Chip>}
                  </div>
                </div>
              </div>
              <dl className="escanear-datos">
                <div>
                  <dt>
                    <MapPin size={14} aria-hidden /> Ubicación
                  </dt>
                  <dd>{actual.bien.ubicacion_nombre}</dd>
                </div>
                <div>
                  <dt>
                    <User size={14} aria-hidden /> Responsable
                  </dt>
                  <dd>{actual.bien.responsable_nombre || 'Sin responsable'}</dd>
                </div>
              </dl>
              <div className="acciones">
                <BotonEnlace a={`/bienes/${actual.bien.codigo}`} variante="primario">
                  Ver la ficha
                </BotonEnlace>
                {actual.bien.activo && (
                  <>
                    <Si puede="prestamos.editar">
                      <BotonEnlace a={`/prestamos/nuevo?codigo=${actual.bien.codigo}`} icono={ArrowLeftRight}>
                        Prestar
                      </BotonEnlace>
                    </Si>
                    <Si puede="mantenimientos.ver">
                      <BotonEnlace a={`/mantenimientos?q=${actual.bien.codigo}`} icono={Wrench}>
                        Mantenimientos
                      </BotonEnlace>
                    </Si>
                  </>
                )}
              </div>
            </Tarjeta>
          ) : (
            <Alerta tipo="error">El código {actual.codigo} no existe en el inventario.</Alerta>
          )}

          {lecturas.length > 1 && (
            <Tarjeta titulo={`Leídos (${lecturas.length})`} icono={ScanLine}>
              <ul className="escanear-historial">
                {lecturas.map((l) => (
                  <li key={l.codigo}>
                    <button type="button" onClick={() => setLecturas((todas) => [l, ...todas.filter((x) => x !== l)])}>
                      <span className="codigo">{l.codigo}</span>
                      <span className="tenue">{l.bien?.nombre ?? 'No existe'}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </Tarjeta>
          )}
        </div>
      </div>
    </>
  )
}
