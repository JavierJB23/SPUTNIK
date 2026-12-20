# СПУТНИК — Academia de Lengua Rusa
## v0.1 — BLOCK 03 — FIX02

Base directa: BLOCK 03 FIX01, rama main de Javier (commit cd3f666b98420bfae5e7f827778ffafcad5faa46). FIX02 corrige el mínimo horizontal residual de los grupos de controles del visor, sin modificar los requisitos de aceptación. Visor académico RC1, herramientas personales de lectura y exportación Word editable. Pendiente de compilación y validación Windows de este FIX02. Funciona localmente y sin conexión. No requiere instalar Python en el ordenador del alumno.

## Actualización por GitHub (manual, sin terminal)

1. Cierra Sputnik y conserva el EXE anterior y una copia de la carpeta de datos `%LOCALAPPDATA%/SPUTNIK`.
2. Guarda el ZIP COMPLETO como respaldo. Si tu repositorio contiene BLOCK 03 FIX01, descomprime el ZIP SUBIR_A_GITHUB y sube su contenido en la raíz del repositorio respetando las carpetas. Sustituye los archivos coincidentes por los nuevos. No subas el ZIP en sí ni el perfil SQLite. No hay retiradas nuevas. En la web de GitHub, comprueba especialmente `.github/workflows/build-windows.yml` y la presencia de `.gitattributes` ya existente e intacta. Si tu origen no coincide con FIX01, no apliques el incremental a ciegas: recupera primero ese checkpoint o instala el ZIP completo.
3. En Actions, abre **SPUTNIK Windows — BLOCK 03 FIX02**, pulsa Run workflow, selecciona la rama que contiene la actualización y confirma Run workflow. No se ejecuta por push ni pull_request.
4. El runner instala dependencias, verifica el hash curricular, ejecuta las pruebas con Qt obligatorio y escalados 125/150 %, compila PyInstaller onefile sin UPX, realiza smoke test (incluida exportación DOCX), inspecciona el icono, calcula SHA-256 y registra la comprobación antivirus o su indisponibilidad. No se garantiza ausencia de alertas ni firma digital. Si hay detección de amenaza, no ejecutes hasta revisar.
5. Descarga `SPUTNIK-v0.1-BLOCK03-FIX02-Windows` (solo SPUTNIK.exe en la raíz del artefacto) y `SPUTNIK-v0.1-BLOCK03-FIX02-Validacion` (informes, hash, icono, pruebas, documentación y muestras). Extrae el EXE y ábrelo con Sputnik anterior cerrado. Comparte el resultado de Actions para revisión.
6. La ruta de datos se conserva. SQLite mantiene el esquema 3 de BUILD01; si el perfil sigue en esquema 2 (BUILD01 no llegó a compilar en Windows), migra de 2 a 3 y crea una copia automática previa. No vuelvas a importar el A1 si ya está instalado. Para regresar a BLOCK 02 FIX02, cierra BLOCK 03 FIX02 y recupera una copia anterior de esquema 2 (conserva también la base de esquema 3 en lugar seguro).

## Corrección FIX02

Las barras del visor conservan su distribución compacta y sus grupos internos también pueden envolver controles completos cuando las métricas de Qt lo requieren. El índice y las tablas mantienen desplazamiento local. Se conservan las pruebas anteriores, incluida la exigencia de 510 × 335. Véase `docs/BLOCK03_FIX02.md` para diagnóstico, regresiones y validación pendiente.

## Uso

- Inicio y Volver globales. En Mi curso se conservan las tarjetas, los accesos por ruta y el índice rápido. Elección dinámica de distribución según anchura.
- La ficha de lección conserva TEORÍA / EJERCICIOS / TEST. El visor usa secciones y bloques autorizados según RC1. La consulta no completa el estudio ni crea calificaciones.
- Usa el índice, botones de apartado, búsqueda, modo de lectura, ajustes de letra y visibilidad de traducciones/transcripciones. Los marcadores y apuntes se guardan por revisión e ID. El botón de continuación de Inicio recupera la última posición válida.
- Word permite elegir sección, lección, selección o un alcance superior disponible. Soluciones y apuntes requieren selección expresa. El documento se genera en DOCX editable, sin necesitar Microsoft Word.
- Para ensayar el visor sin incorporar teoría al A1, importa `examples/block03/01-visor.sputnik` en Biblioteca académica, abre **Abrir visor de demostración**, selecciona la lección técnica. Para probar revisiones importa después `02-revision.sputnik`. Ambos son datos sintéticos, de ámbito demo.
- Si no hay A1 instalado, el paquete oficial anterior sigue en `examples/block02/`. Importación, revisión, edición, archivo y copias mantienen los flujos anteriores.
- Configuración > Copias de seguridad permite crear, verificar y restaurar copias. Consulta `docs/BLOCK03_BUILD01.md` para arquitectura, compatibilidad y limitaciones, y `docs/CHECKLIST_WINDOWS_BLOCK03.md` para validar.

## Contrato y desarrollo

RC1 y todos los esquemas JSON existentes permanecen intactos. `docs/SPUTNIK_FORMAT_SPEC_v1.0_RC1.md` contiene la especificación. Fuentes maestras y currículo oficiales se mantienen en `sources/`. Los Word antiguos son referencias históricas, no contenido autorizado. Los informes de BLOCK01 y BLOCK02 quedan como evidencia histórica, no describen el estado actual.

Para auditoría técnica (no usuario final): Python 3.12, `pip install -r requirements-build.txt`, `python -m pytest -v`, `SPUTNIK_REQUIRE_QT=1` obliga Qt. `python validate_sputnik.py archivo.sputnik` validación estructural. Runtime: PySide6 6.8.3, jsonschema 4.23.0, Pillow 11.3.0, python-docx 1.2.0. CI: PyInstaller 6.12.0, pytest 8.3.5. No iniciar BLOCK 04. No producción académica masiva ni evaluación interactiva. El piloto de Profesor debe verificarse por separado.
