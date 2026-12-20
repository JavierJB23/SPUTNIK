# SPUTNIK v0.1 — BLOCK 03 — BUILD01
## Arquitectura, cambios y alcance

Origen: BLOCK 02 FIX02 STABLE. El código de importación, biblioteca, edición, historial, revisión, archivo y respaldo se conserva. El currículo A1 v1.1 permanece idéntico: 8 módulos, 32 lecciones, 155 entidades planificadas. La planificación no se contabiliza como estudio ni genera contenido académico.

### Arquitectura

- `study.py` consulta las revisiones vigentes y construye una proyección por ámbito y autorización, con jerarquía, referencias, recursos y selección de lecciones. Las revisiones almacenadas son la fuente de verdad.
- `theory.py` traduce los tipos RC1 a campos semánticos compartidos por Qt y Word. La búsqueda exacta distingue mayúsculas y diacríticos; la flexible ignora mayúsculas y acento agudo, conserva la distinción е/ё y mantiene los caracteres originales. Recorre texto consultable, incluidas las celdas, y materializa los fragmentos bajo demanda.
- `reader.py` presenta el índice y el contenido por apartados. Las tablas Qt conservan cada celda con desplazamiento local. Las etiquetas muestran texto plano o fragmentos explícitamente escapados para resaltar coincidencias. Las imágenes se decodifican desde bytes validados, sin ejecutar ni descargar recursos. WAV muestra disponibilidad y queda sin reproducción.
- `study_dialogs.py` reúne gestión de anotaciones y exportación, confirmación de descarte y sobrescritura, alcance y resumen de materiales. `word.py` genera DOCX editable desde la misma representación semántica. Las tablas muy anchas se dividen en bandas de columnas sucesivas, preservando todas las celdas.
- `app.py` integra navegación, tarjetas adaptativas y visor de ámbito demo. Conserva TEORÍA / EJERCICIOS / TEST. Ejercicios y tests informan disponibilidad, sin sesiones ni evaluación. Los botones globales no repiten operaciones de escritura.

### Migración y seguridad

Esquema 3 añade `study_records` y el índice único `one_marker`. Se vincula la anotación a ámbito, ID de lección, ID de destino, revisión y fechas. La tabla distingue marcadores (nota NULL) y apuntes (texto). Las preferencias y posiciones usan la tabla settings existente. Las revisiones anteriores permanecen accesibles para identificar marcadores históricos. La copia previa automática se llama before-schema3; la migración es transaccional. Copias y restauración soportan esquema 3 y migran copias previas al restaurarlas en BUILD01. Para regresar al EXE antiguo, recuperar una copia previa de esquema 2 conservando los nuevos datos en otro lugar.

El ámbito demo se mantiene separado del alumno y de las estadísticas. El visor y Word filtran contenido no aprobado o no autorizado y ascendencia no accesible. Las soluciones solo se incluyen en las categorías expresas correspondientes. No se modifica la teoría cuando se añaden notas o preferencias. No hay envío automático de datos fuera del equipo.

### Capacidades RC1

| Material | Almacenamiento RC1 | Visor del alumno | Word | Ejecución/evaluación |
|---|---|---|---|---|
| Ficha, objetivos, secciones y referencias | Sí | Si consultables | Sí, con material disponible | No |
| heading, paragraph, rule, exception, note, warning, summary, list, table, example | Sí | Sí, autorizados | Sí | No |
| PNG, JPEG referenciados | Sí | Sí | Sí | No |
| WAV | Sí | Existencia y estado | Aviso, sin audio embebido | No |
| written y single_choice | Sí | Disponibilidad | Enunciados/soluciones separados, actividades sin estímulos ni recursos adjuntos | No |
| Otros tipos de actividad RC1 | Sí, según contrato | Disponibilidad | Pendiente o aviso de falta de compatibilidad | No |
| Test | Sí | Disponibilidad, sin respuestas | Preguntas referenciadas compatibles, vigentes y autorizadas | No |
| F/C/A, fuentes y campos bilingües | Sí | Según datos declarados | Sí | No |
| Apuntes y marcadores locales | SQLite | Sí | Apuntes opcionales | No |

El contrato RC1 y sus esquemas permanecen byte a byte idénticos. No se reinterpretan campos desconocidos como instrucciones. No se inventan traducciones o fuentes. La búsqueda respeta los campos ocultos. Referencias externas se muestran como texto y no se descargan. A se muestra como anticipo no evaluable. Las exportaciones no infieren contenido faltante.

### Paquetes para pruebas y piloto

`examples/block03/01-visor.sputnik` contiene una lección sintética larga, secciones, tablas anchas y largas, ejemplos Unicode, imágenes, referencias, enlaces y actividades. `02-revision.sputnik` cambia una sección de esa demostración. Importar primero 01, abrir Biblioteca académica > Abrir visor de demostración, ensayar lectura, marcadores, notas y Word, y después 02. La demostración no es una lección de ruso oficial. El piloto académico independiente del Profesor aún no se ha recibido/probado aquí. Para su preparación usar contrato RC1, esquemas, IDs del paquete oficial, validador y esta matriz. No sustituir el currículo ni autorizar producción masiva.

### Validaciones y límites

Pruebas Linux con Qt offscreen y exportación DOCX disponibles. La compilación Windows, comprobación del icono Windows y antivirus en runner real, verificación manual de Javier y auditoría independiente permanecen pendientes. Las capturas son de Qt en Linux con datos técnicos, la apariencia en Windows puede variar. Los documentos de ejemplo son resultados reales del exportador, no una colección editorial definitiva. No se desarrolla ninguna funcionalidad del BLOCK 04. El estado es BUILD01, pendiente de compilación y validación.
