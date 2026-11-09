/** Guarda un archivo que llegó del API con el nombre dado. */
export function guardarArchivo(archivo: Blob, nombre: string): void {
  const url = URL.createObjectURL(archivo)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  enlace.click()
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}

/** Abre un PDF del API en otra pestaña (para imprimir); si el navegador lo bloquea, lo descarga. */
export async function abrirPdf(archivo: Promise<Blob>, nombre: string): Promise<void> {
  const pestana = window.open('', '_blank')
  try {
    const pdf = await archivo
    const url = URL.createObjectURL(pdf)
    if (pestana) pestana.location.href = url
    else guardarArchivo(pdf, nombre)
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  } catch (e) {
    pestana?.close()
    throw e
  }
}
