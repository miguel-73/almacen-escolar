# Manual de Almacén Escolar

Sistema para llevar el inventario del colegio: qué bienes hay, dónde están, quién los tiene,
qué se prestó, qué se dañó y qué se dio de baja. Cada bien lleva un rótulo con código QR.

Dirección: **https://almacen-escolar.netlify.app**

---

## Cómo está organizada la pantalla

- **Menú de la izquierda.** Tres grupos:
  - **Inventario:** Tablero, Bienes, Escanear, Entradas, Rótulos.
  - **Movimientos:** Préstamos, Asignaciones, Consumibles, Mantenimientos, Bajas.
  - **Administración:** Configuración, Usuarios y roles, Actividad, Reportes.
- **Botón de arriba a la derecha del menú** (cuadro con flecha): pliega el menú para dejar solo íconos.
- **Buscar (Ctrl K):** busca un bien por código o nombre, o salta a cualquier pantalla.
- **Abajo, su foto y su nombre:** al tocarlos se abre **Mi perfil** (foto, apariencia y firma).
  Al lado están el botón de tema (claro u oscuro) y el de cerrar sesión.
- En el celular, el menú se abre con el botón ☰ de arriba a la izquierda, y el botón de
  escanear queda arriba a la derecha.

Cada persona ve solo lo que su rol le permite. El administrador ve todo.

---

## Ejemplo completo, paso a paso

Vamos a seguir la vida de tres portátiles nuevos: llegan al colegio, se rotulan, se prestan, uno
queda a cargo de una profesora, otro va a mantenimiento y al final uno se da de baja.

### Paso 1. Entrar

1. Abra la dirección del sistema.
2. Escriba su **usuario** y su **clave** y pulse **Entrar**.
3. Llega al **Tablero**.

### Paso 2. Configurar el colegio (solo la primera vez)

Menú **Configuración**.

1. **Datos del colegio:** escriba el nombre, suba el escudo y elija el color del colegio.
   - El nombre y el escudo salen en los rótulos, las actas y los reportes.
   - El color es el que ven quienes no han elegido uno propio en Mi perfil.
   - Pulse **Guardar**.
2. **Sedes:** cree las sedes (por ejemplo "Sede principal").
3. **Ubicaciones:** cree los lugares dentro de cada sede: "Sala de sistemas 1", "Bodega",
   "Biblioteca", "Aula 10A"…
4. **Categorías:** cree los tipos de bien con su prefijo de código, por ejemplo
   "Tecnología → TEC" o "Mobiliario → MOB". El prefijo forma el código de cada bien: TEC-00001.
5. **Marcas:** opcional, por ejemplo "Lenovo".

Si una categoría o ubicación ya no se usa, desmarque **Activa** y deja de aparecer en las listas.

### Paso 3. Crear las personas

Menú **Usuarios y roles** → pestaña **Usuarios** → botón **Nuevo usuario**.

1. Llene **Usuario** (con el que entra), **Nombres**, **Apellidos** y **Correo**.
2. Elija el **Rol**:
   - **Rectoría:** consulta todo, configura y crea usuarios.
   - **Almacenista:** maneja todo el inventario día a día.
   - **Docente:** consulta, pide consumibles y ve lo que tiene prestado o a cargo.
   - **Control interno:** consulta todo y revisa la actividad.
3. **Clave inicial:**
   - Con clave, la persona puede entrar al sistema.
   - **Vacía:** la persona no entra, pero se le puede prestar y asignar bienes. Sirve para
     docentes que no usan el sistema.
4. Pulse **Crear usuario**.

Para cambiar una clave: busque a la persona → **Editar** → **Cambiar clave**.

**Roles a la medida:** en la pestaña **Roles y permisos** puede crear un rol nuevo (por ejemplo
"Coordinación") y elegir, módulo por módulo, si puede **Consultar**, **Crear y editar** o
**Eliminar o anular**. Los atajos de arriba ("Solo consultar", "Consultar y editar, sin
eliminar"…) marcan todo de una vez. Pulse **Guardar permisos**.

### Paso 4. Registrar la llegada de los bienes (entrada)

Así entran los bienes al inventario. Menú **Entradas** → **Registrar entrada**.

1. **Datos de la entrada:**
   - **Tipo:** compra, donación, comodato o dotación de la Secretaría de Educación.
   - **Fecha**, **Origen** (proveedor o quién dona) y **Documento** (número de factura o acta).
   - **Soporte:** adjunte la factura o el acta en PDF o foto (opcional).
2. **Bienes que llegan.** Agregue una fila por cada tipo de bien:
   - **Nombre:** "Portátil".
   - **Categoría:** Tecnología. **Ubicación:** Sala de sistemas 1.
   - **Cantidad:** 3. **Valor unitario (COP):** 2.350.000.
   - **Marca**, **Modelo**, **Seriales** y **Especificaciones** (opcionales).
   - **Piezas por unidad:** para kits; por ejemplo, un kit de fútbol de 10 balones lleva 10.
3. Pulse **Registrar**.

Resultado: se crean 3 bienes, cada uno con su código propio (TEC-00001, TEC-00002, TEC-00003) y
su ingreso anotado en el historial.

### Paso 5. Imprimir y pegar los rótulos

Al terminar la entrada aparece **Imprimir rótulos QR**: se abre un PDF con un rótulo por bien,
en orden de código y con el nombre de cada uno. Pegue cada rótulo en el artículo que corresponde.

Para elegir el papel o reimprimir, use el menú **Rótulos**:

1. **Qué rotular:** toda una entrada, todo lo de una ubicación, o códigos sueltos.
2. **Cómo imprimir:** elija el papel.
   - **50×25, 60×40 o 100×50 mm:** impresora de etiquetas en rollo. Cada rótulo sale en su página,
     del tamaño exacto de la etiqueta. En la impresora elija ese mismo tamaño y escala 100 %.
   - **Hoja carta de 30:** impresora normal con hoja adhesiva. "Empezar en la casilla" sirve para
     aprovechar una hoja ya usada.
3. La vista previa muestra el rótulo a su tamaño real. Pulse **Generar PDF**.

El papel elegido se recuerda en ese computador y se usa en todos los botones de rótulo.

### Paso 6. Consultar un bien

Hay tres caminos para llegar a la **ficha del bien**:

- Menú **Bienes**: lista con filtros (categoría, ubicación, estado…) y vista en tarjetas o tabla.
- **Escanear el QR** del rótulo con la cámara de cualquier celular: abre la ficha directamente.
- Menú **Escanear**: con la cámara (o un lector USB de códigos) muestra el bien al instante.

La ficha muestra:

- Foto (toque la cámara para tomarla desde el celular), código, nombre, estado y categoría.
- Su **rótulo** a la derecha (al tocarlo se reimprime).
- Si está prestado, en mantenimiento o dado de baja, un aviso de color.
- Botones: **Prestar**, **Trasladar** (cambiar de ubicación), **Rótulo**, **Mantenimiento**,
  **Dejar a cargo**, **Dar de baja**, **Compartir** (copia el enlace).
- Datos: ubicación, responsable, valor, serial, cómo y cuándo ingresó.
- Pestañas **Historial** (todo lo que le ha pasado), **Préstamos** y **Mantenimientos**.

### Paso 7. Prestar un bien

Para préstamos cortos: un video beam para una clase, un portátil por una semana.
Menú **Préstamos** → **Nuevo préstamo** (o **Prestar** desde la ficha).

1. **Docente:** busque a la persona que se lo lleva.
2. **Devolver antes de:** fecha y hora límite.
3. **Qué se lleva:** escriba el código y pulse Enter, o pulse **Escanear** y pase los rótulos por
   la cámara uno tras otro. Se pueden prestar varios bienes a la vez.
4. **Para qué** (opcional) y **Registrar préstamo**.

En **Préstamos** se ve cada préstamo con una barra de tiempo. Si se pasa la fecha, queda en rojo
como **Vencido** y aparece en el Tablero.

**Devolución:** abra el préstamo → **Recibir**. Marque lo que devuelve y en qué estado llega. Si
llega peor o faltan piezas, el sistema pide anotar qué pasó.

### Paso 8. Dejar un bien a cargo de una persona (asignación)

Para bienes que una persona usa todo el año: el portátil de la profesora, el mobiliario de un aula.
Menú **Asignaciones** → **Nueva asignación** (o **Dejar a cargo** desde la ficha).

1. **Persona** que queda a cargo y **Fecha de entrega**.
2. Agregue los bienes por código o con **Escanear**. Indique el estado en que se entregan.
3. **Observaciones** (opcional) → registrar.

Queda un **acta de entrega** numerada (ASIG-2026-0001):

- **Acta:** abre el PDF para imprimir.
- **Firmas:** ver el Paso 9.
- **Recibir:** cuando la persona devuelve los bienes, se marca qué devuelve y cómo llega.
- **Paz y salvo** (botón de arriba): muestra si una persona debe algo (préstamos o bienes a cargo)
  y genera el certificado en PDF. Sirve para el cierre de año o el retiro de un docente.

### Paso 9. Firmar un acta electrónicamente

Las actas de **asignación** y de **baja** se firman en el sistema, sin imprimir.

1. Abra el acta (**Asignaciones** o **Bajas**) → botón **Firmas**.
2. Aparecen los papeles que deben firmar, por ejemplo "Entrega" y "Recibe". Solo puede firmar cada
   papel quien le corresponde: en una asignación, "Recibe" lo firma la persona que recibe.
3. Pulse **Firmar** en su papel:
   - Dibuje la firma con el dedo o el mouse, o pulse **Usar mi firma guardada**.
   - Escriba **su clave**: confirma que es usted.
   - Pulse **Firmar**.
4. La firma queda con fecha, un código (por ejemplo K7QF-2M9X-PA4C) y una huella del contenido del
   acta. En el PDF aparece el trazo y el código.

**Comprobar una firma:** cualquier persona, sin entrar al sistema, va a la página
**/verificar** de la dirección del sistema, escribe el código y ve quién firmó, cuándo y si el acta
sigue igual o la cambiaron después.

**Guardar su firma:** en **Mi perfil → Mi firma** puede **dibujarla** o **subir una foto** de su
firma en papel (el fondo se quita solo). Así, al firmar, basta con un toque y su clave.

### Paso 10. Mantenimiento de un equipo

Menú **Mantenimientos** → **Programar** (o **Mantenimiento** desde la ficha).

1. **Tipo:** **Preventivo** (revisión para que no falle) o **Correctivo** (arreglar algo dañado).
2. Código del bien, **Fecha**, qué hay que hacer y **Técnico o empresa**.
3. En preventivos, **Repetir** cada 3, 6 o 12 meses: al terminar, el siguiente queda programado solo.

Pestañas:

- **Por hacer** y **Atrasados** (fecha ya pasada, en rojo).
- **En el taller:** al pulsar **Recibir el equipo** el bien entra a mantenimiento y **no se puede
  prestar** hasta que salga.
- **Terminar:** escriba qué se hizo, el **costo** y cómo queda el equipo.
- **Terminados** y **Cancelados**.

Arriba se ve cuánto se ha gastado en el año.

### Paso 11. Consumibles (papelería, aseo, laboratorio)

Son los artículos que se gastan (resmas, marcadores, jabón). No llevan rótulo: se controla la
cantidad. Menú **Consumibles**.

- **El almacenista:**
  - Crea cada artículo con su **mínimo** (cuándo pedir más).
  - Registra lo que llega y lo que sale.
  - Ve en colores lo **Agotado**, **Bajo el mínimo** o **Suficiente**.
- **Un docente:** elige artículos y cantidades y envía una **solicitud** (el carrito abajo a la
  derecha).
- **El almacenista:** en **Solicitudes → Pendientes**, pulsa **Despachar** (descuenta del stock)
  o **Rechazar** (con un motivo).

### Paso 12. Dar de baja

Para bienes que salen del inventario definitivamente: daño sin arreglo, pérdida, hurto,
obsolescencia o entrega a otra entidad. Menú **Bajas** → **Registrar baja** (o **Dar de baja**
desde la ficha).

1. Agregue los bienes por código o con **Escanear**.
2. Elija el **motivo**, la **fecha**, **qué pasó** y **quién autoriza**.
3. Adjunte un **soporte** si hay (concepto técnico, denuncia).
4. Pulse **Dar de baja** y confirme.

Queda el acta (BAJA-2026-0001) para firmar: almacenista, rectoría y control interno. Los bienes
quedan fuera del inventario activo y no se pueden prestar ni trasladar, pero su historial se
conserva.

### Paso 13. Ver cómo va todo

- **Tablero:**
  - Cifras generales: bienes, valor total, préstamos y vencidos.
  - **Para hoy:** alertas (préstamos vencidos, bienes dañados, consumibles por pedir,
    mantenimientos atrasados).
  - Gráficas y la actividad reciente.
- **Reportes:** inventario por ubicación, por responsable, préstamos vencidos, paz y salvo, valor
  por categoría, entradas, bajas, mantenimientos y consumibles. En cada uno:
  - **Filtros** y botón **Buscar**.
  - Gráficas: se cambia la forma (barras, línea, dona…) y al hacer clic se filtra.
  - Tabla paginada de 10, 25 o 50 filas.
  - Descargas en **Excel** y **PDF**, y botón **Presentar** para mostrarlo en pantalla completa.
- **Actividad:** quién hizo qué y cuándo, con filtros por persona, acción y fechas. No se puede
  editar ni borrar.

### Paso 14. Su perfil

Toque su nombre abajo en el menú:

- **Foto:** **Subir foto** o **Quitar**.
- **Apariencia:** su **color** ("Del colegio" o uno propio), **tema** (automático, claro, oscuro)
  y **menú plegado**. Solo cambia lo que ve usted, en cualquier equipo.
- **Mi firma:** ver Paso 9.

---

## Guion corto para una presentación (10 minutos)

1. **Tablero:** las cifras y las alertas del día.
2. **Bienes:** abra un portátil y muestre la ficha, su rótulo, el historial y los préstamos.
3. **Escanear:** con el celular, escanee un rótulo impreso: se abre la ficha.
4. **Nuevo préstamo:** preste un video beam escaneando el rótulo; luego recíbalo.
5. **Asignaciones:** abra un acta, muestre el PDF y firme con el dedo. Luego verifique la firma
   en /verificar con el código.
6. **Mantenimientos:** la agenda, con los atrasados en rojo.
7. **Reportes:** un reporte con gráficas, cambie la forma, descárguelo en Excel y use Presentar.
8. **Usuarios y roles:** cree un rol de solo consulta para mostrar el control de permisos.

Consejo: abra el sistema 2 minutos antes. En el plan gratis, la primera entrada después de un
rato sin uso tarda de 30 a 60 segundos.
