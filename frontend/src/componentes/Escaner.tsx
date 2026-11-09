import { useEffect, useRef, useState } from 'react'
import type { DecodeHintType as TipoPista } from '@zxing/library'
import { CameraOff, Check, Flashlight, ScanLine, SwitchCamera, ZoomIn } from 'lucide-react'
import { Boton, Dialogo } from './ui'

/** El QR del rótulo trae la dirección de la ficha; el código de barras, el código solo. */
export function codigoDe(texto: string): string {
  return (texto.trim().split('/').filter(Boolean).at(-1) ?? '').toUpperCase()
}

/** Pitido corto y vibración: confirma la lectura sin mirar la pantalla. */
function avisar(): void {
  navigator.vibrate?.(60)
  try {
    const audio = new AudioContext()
    const tono = audio.createOscillator()
    const volumen = audio.createGain()
    tono.frequency.value = 1320
    volumen.gain.setValueAtTime(0.12, audio.currentTime)
    volumen.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.12)
    tono.connect(volumen).connect(audio.destination)
    tono.start()
    tono.stop(audio.currentTime + 0.12)
    tono.onended = () => void audio.close()
  } catch {
    /* Sin audio: basta la vibración. */
  }
}

type Capacidades = MediaTrackCapabilities & {
  zoom?: { min: number; max: number; step: number }
  torch?: boolean
  focusMode?: string[]
}

type DetectorNativo = new (opciones: { formats: string[] }) => { detect: (fuente: HTMLVideoElement) => Promise<{ rawValue: string }[]> }

type Props = {
  /** Recibe el código ya limpio (TEC-00012). */
  alLeer: (codigo: string) => void
  /** Pausa de lectura del mismo código, para no sumarlo dos veces seguidas. */
  espera?: number
}

/**
 * Lee los rótulos con la cámara (QR y código de barras). La librería se carga solo al abrir el escáner.
 * Usa el lector nativo del teléfono si existe y, si no, zxing en modo de búsqueda intensiva.
 * Un lector USB o Bluetooth no necesita esto: escribe el código como un teclado en el campo de código.
 */
export function Escaner({ alLeer, espera = 2500 }: Props) {
  const video = useRef<HTMLVideoElement>(null)
  const pista = useRef<MediaStreamTrack | null>(null)
  const leer = useRef(alLeer)
  const ultimo = useRef<{ codigo: string; cuando: number }>({ codigo: '', cuando: 0 })
  const [error, setError] = useState<string | null>(null)
  const [camaras, setCamaras] = useState<MediaDeviceInfo[]>([])
  const [camara, setCamara] = useState<string | null>(null)
  const [leido, setLeido] = useState<string | null>(null)
  const [zoom, setZoom] = useState<{ min: number; max: number; step: number; valor: number } | null>(null)
  const [linterna, setLinterna] = useState<boolean | null>(null)
  useEffect(() => {
    leer.current = alLeer
  })

  const sinCamara = !window.isSecureContext || !navigator.mediaDevices?.getUserMedia

  useEffect(() => {
    if (sinCamara) return
    let vivo = true
    let detener = () => {}
    let pausa: ReturnType<typeof setTimeout>

    function encontrado(texto: string) {
      const codigo = codigoDe(texto)
      const ahora = Date.now()
      if (!codigo || (codigo === ultimo.current.codigo && ahora - ultimo.current.cuando < espera)) return
      ultimo.current = { codigo, cuando: ahora }
      avisar()
      setLeido(codigo)
      clearTimeout(pausa)
      pausa = setTimeout(() => setLeido(null), 1200)
      leer.current(codigo)
    }

    async function iniciar() {
      // Alta resolución: un QR pequeño o lejano ocupa más puntos de la imagen y se lee mejor.
      const flujo = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          ...(camara ? { deviceId: { exact: camara } } : { facingMode: { ideal: 'environment' } }),
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
      })
      const apagar = () => flujo.getTracks().forEach((t) => t.stop())
      if (!vivo) return apagar()
      const track = flujo.getVideoTracks()[0]
      pista.current = track

      // Enfoque continuo y un poco de zoom de entrada, si la cámara lo permite (Android sí; iPhone no).
      const capacidades = (track.getCapabilities?.() ?? {}) as Capacidades
      const avanzadas: Record<string, unknown>[] = []
      if (capacidades.focusMode?.includes('continuous')) avanzadas.push({ focusMode: 'continuous' })
      if (capacidades.zoom) {
        const { min, max, step } = capacidades.zoom
        const valor = Math.min(max, Math.max(min, 1.6))
        avanzadas.push({ zoom: valor })
        setZoom({ min, max, step: step || 0.1, valor })
      }
      if (avanzadas.length) await track.applyConstraints({ advanced: avanzadas } as MediaTrackConstraints).catch(() => undefined)
      if (capacidades.torch) setLinterna(false)

      const v = video.current!
      if ('BarcodeDetector' in window) {
        // Lector nativo del teléfono (Chrome en Android): lee de más lejos y más rápido.
        const detector = new (window as unknown as { BarcodeDetector: DetectorNativo }).BarcodeDetector({ formats: ['qr_code', 'code_128'] })
        v.srcObject = flujo
        await v.play()
        let ocupado = false
        const intervalo = setInterval(async () => {
          if (ocupado || v.readyState < 2) return
          ocupado = true
          try {
            const [primero] = await detector.detect(v)
            if (primero) encontrado(primero.rawValue)
          } catch {
            /* Un cuadro que no se pudo leer: se intenta con el siguiente. */
          }
          ocupado = false
        }, 120)
        detener = () => {
          clearInterval(intervalo)
          apagar()
        }
      } else {
        const [{ BrowserMultiFormatReader }, { BarcodeFormat, DecodeHintType }] = await Promise.all([import('@zxing/browser'), import('@zxing/library')])
        const pistas = new Map<TipoPista, unknown>([
          [DecodeHintType.TRY_HARDER, true],
          [DecodeHintType.POSSIBLE_FORMATS, [BarcodeFormat.QR_CODE, BarcodeFormat.CODE_128]],
        ])
        const lector = new BrowserMultiFormatReader(pistas, { delayBetweenScanAttempts: 120 })
        const controles = await lector.decodeFromStream(flujo, v, (resultado) => resultado && encontrado(resultado.getText()))
        detener = () => {
          controles.stop()
          apagar()
        }
      }
      if (!vivo) return detener()
      const dispositivos = await navigator.mediaDevices.enumerateDevices()
      if (vivo) setCamaras(dispositivos.filter((d) => d.kind === 'videoinput'))
    }

    iniciar().catch((e: Error) => {
      if (!vivo) return
      setError(
        e.name === 'NotAllowedError'
          ? 'El navegador no dio permiso para usar la cámara. Actívelo en el candado de la barra de direcciones.'
          : e.name === 'NotFoundError' || e.name === 'OverconstrainedError'
            ? 'Este equipo no tiene cámara. Use un lector USB o escriba el código.'
            : `No se pudo abrir la cámara: ${e.message}`,
      )
    })
    return () => {
      vivo = false
      clearTimeout(pausa)
      pista.current = null
      detener()
    }
  }, [camara, espera, sinCamara])

  function acercar(valor: number) {
    setZoom((z) => (z ? { ...z, valor } : z))
    void pista.current?.applyConstraints({ advanced: [{ zoom: valor }] } as unknown as MediaTrackConstraints).catch(() => undefined)
  }

  function alumbrar() {
    const encendida = !linterna
    setLinterna(encendida)
    void pista.current?.applyConstraints({ advanced: [{ torch: encendida }] } as unknown as MediaTrackConstraints).catch(() => undefined)
  }

  function cambiarCamara() {
    const i = camaras.findIndex((c) => c.deviceId === camara)
    setCamara(camaras[(i + 1) % camaras.length].deviceId)
  }

  if (error || sinCamara)
    return (
      <div className="escaner escaner-error">
        <CameraOff size={34} aria-hidden />
        <p>{error ?? 'La cámara solo se puede usar con una conexión segura (https) o en este mismo equipo.'}</p>
      </div>
    )

  return (
    <div className={`escaner ${leido ? 'leido' : ''}`}>
      <video ref={video} muted playsInline />
      <div className="escaner-marco" aria-hidden>
        <span />
        <span />
        <span />
        <span />
        <i className="escaner-rayo" />
      </div>
      <div className="escaner-estado" role="status">
        {leido ? (
          <>
            <Check size={16} aria-hidden /> {leido}
          </>
        ) : (
          <>
            <ScanLine size={16} aria-hidden /> Apunte al QR del rótulo
          </>
        )}
      </div>
      {(zoom || linterna !== null) && (
        <div className="escaner-controles">
          {zoom && (
            <label>
              <ZoomIn size={16} aria-hidden />
              <input
                type="range"
                min={zoom.min}
                max={zoom.max}
                step={zoom.step}
                value={zoom.valor}
                onChange={(e) => acercar(Number(e.target.value))}
                aria-label="Acercar"
              />
            </label>
          )}
          {linterna !== null && (
            <button type="button" className={linterna ? 'activa' : undefined} onClick={alumbrar} aria-label="Linterna" title="Linterna">
              <Flashlight size={17} />
            </button>
          )}
        </div>
      )}
      {camaras.length > 1 && (
        <button type="button" className="escaner-camara" onClick={cambiarCamara} aria-label="Cambiar de cámara" title="Cambiar de cámara">
          <SwitchCamera size={18} />
        </button>
      )}
    </div>
  )
}

/** Botón que abre el escáner sobre un formulario: cada rótulo leído se agrega a la lista. */
export function BotonEscanear({ alLeer, texto = 'Escanear' }: { alLeer: (codigo: string) => void; texto?: string }) {
  const [abierto, setAbierto] = useState(false)
  const [leidos, setLeidos] = useState<string[]>([])
  return (
    <>
      <Boton icono={ScanLine} onClick={() => setAbierto(true)}>
        {texto}
      </Boton>
      {abierto && (
        <Dialogo
          titulo="Escanear rótulos"
          icono={ScanLine}
          subtitulo="Pase uno tras otro; cada uno se agrega solo."
          alCerrar={() => {
            setAbierto(false)
            setLeidos([])
          }}
          acciones={
            <Boton
              variante="primario"
              icono={Check}
              onClick={() => {
                setAbierto(false)
                setLeidos([])
              }}
            >
              Listo {leidos.length ? `(${leidos.length})` : ''}
            </Boton>
          }
        >
          <Escaner
            alLeer={(codigo) => {
              setLeidos((l) => (l.includes(codigo) ? l : [codigo, ...l]))
              alLeer(codigo)
            }}
          />
          {leidos.length > 0 && (
            <div className="escaner-leidos">
              {leidos.map((c) => (
                <span key={c}>{c}</span>
              ))}
            </div>
          )}
        </Dialogo>
      )}
    </>
  )
}
