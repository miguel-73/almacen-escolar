/**
 * Reduce una foto del celular (3-6 MB) a JPEG de 1600 px de lado mayor antes de subirla.
 * Con `tipo: 'image/png'` conserva la transparencia (para el escudo del colegio).
 * Si el navegador no puede leerla, se sube tal cual y el back decide.
 */
export async function comprimirImagen(
  archivo: File,
  ladoMaximo = 1600,
  calidad = 0.85,
  tipo: 'image/jpeg' | 'image/png' = 'image/jpeg',
): Promise<Blob> {
  if (!archivo.type.startsWith('image/') || archivo.type === 'image/svg+xml') return archivo
  try {
    const imagen = await createImageBitmap(archivo)
    const escala = Math.min(1, ladoMaximo / Math.max(imagen.width, imagen.height))
    const lienzo = document.createElement('canvas')
    lienzo.width = Math.round(imagen.width * escala)
    lienzo.height = Math.round(imagen.height * escala)
    const contexto = lienzo.getContext('2d')!
    if (tipo === 'image/jpeg') {
      // JPEG no tiene transparencia: sin fondo blanco, lo transparente sale negro.
      contexto.fillStyle = '#ffffff'
      contexto.fillRect(0, 0, lienzo.width, lienzo.height)
    }
    contexto.drawImage(imagen, 0, 0, lienzo.width, lienzo.height)
    const comprimida = await new Promise<Blob | null>((listo) => lienzo.toBlob(listo, tipo, calidad))
    return comprimida && comprimida.size < archivo.size ? comprimida : archivo
  } catch {
    return archivo
  }
}
