# СПУТНИК — Academia de Lengua Rusa
## v0.1 — BLOCK 02 — FIX02

Base directa: BLOCK 02 FIX01 (run 5 correcto). FIX02 reorganiza la interfaz, el editor y la biblioteca; no STABLE. Local y offline, no necesita Python en el ordenador del alumno. El nuevo currículo se importa mediante paquete oficial, no está codificado en la aplicación. Profesor permanece en STAND BY. No hay motor de ejercicios ni visor completo, no iniciar BLOCK 03.

## Compilar en GitHub (manual, sin terminal en tu PC)

1. Guarda el ZIP completo de BLOCK 02 FIX01 y una copia de `%LOCALAPPDATA%/SPUTNIK` con la aplicación cerrada. Descomprime `SPUTNIK_v0.1_BLOCK02_FIX02_SUBIR_A_GITHUB.zip` si tu repositorio contiene BLOCK 02 FIX01; guarda `SPUTNIK_v0.1_BLOCK02_FIX02_COMPLETO.zip` como respaldo.
2. En tu repositorio privado `SPUTNIK` sube únicamente los archivos nuevos/modificados del ZIP incremental conservando carpetas, incluido `.github/workflows/build-windows.yml` y `.gitattributes` en raíz. Elimina las dos antiguas rutas `docs/COMPATIBILIDAD_FIX01.txt` y `docs/PREVISUALIZACION_CAMPUS.png` si aún existen (conserva `docs/historico/`). `main.py`, `SPUTNIK.spec` y `requirements*.txt` en raíz. Asegúrate de no dejar workflows antiguos de compilación automática; si has subido archivos mediante web, crea la ruta oculta manualmente si falta. No subas tu perfil SQLite real al repositorio. Usa commit en la rama predeterminada.
3. Actions > **SPUTNIK Windows — BLOCK 02 FIX02** > Run workflow > elegir rama > Run workflow. No se ejecuta por push ni pull_request. El workflow deberá aparecer en la rama por defecto. Si hay un fallo, abre el log y comparte el error; no descargues ejecutables de otras fuentes.
4. El runner Windows instala dependencias fijadas, ejecuta pytest con Qt obligatorio (incluidas escalas 125/150), PyInstaller onefile sin UPX, smoke test con perfil temporal, inspección de icono, SHA-256 e intento de análisis Defender si está disponible. Si no está disponible, se registra. No se desactivan protecciones. No se garantiza que Chrome/antivirus no advierta; si detecta amenaza no ejecutar, revisar CI/artefacto y origen.
5. Artefacto `SPUTNIK-v0.1-BLOCK02-FIX02-Windows`: ZIP con **SPUTNIK.exe exclusivamente** en la raíz (una ruta de archivo). Artefacto `SPUTNIK-v0.1-BLOCK02-FIX02-Validacion`: informes, hash, icono, JUnit y ejemplos, documentación/esquemas. Descarga ambos; el segundo no es necesario para ejecutar el EXE. Descomprime, verifica SHA-256 (por ejemplo con propiedades de herramienta de hash de confianza de Windows; alternativa PowerShell `Get-FileHash` solo opcional, no necesaria para usar la app) y no ignores avisos de seguridad. Firma digital futura, no incluida. No se ha generado EXE aquí.
6. Cierra BLOCK 02 FIX01, crea una copia manual y arranca el nuevo EXE. Ruta y esquema 2 sin cambios. Si ya importaste A1, NO lo vuelvas a importar: el nuevo campus usa el mismo contenido. Conserva el EXE anterior y la copia del perfil. No vuelvas a BLOCK 01 sobre la base de esquema 2.

## Uso

- Inicio: panel de consulta y métricas reales; no estudio simulado. Mi curso: niveles, módulos, fichas, TEORÍA / EJERCICIOS / TEST solo por lección. Biblioteca académica: contenido real, importación, historial, revisiones, archivo histórico, editor básico, autorización. Configuración: datos, copias/restauración, validador histórico, muestra Unicode, versión.
- Importar A1: Biblioteca académica > Importar > Seleccionar paquetes `.sputnik`; elige `examples/block02/SPUTNIK_CURRICULO_A1_v1.1.sputnik` (también entregado por separado). Revisa previsualización, confirma. Debe haber 8 módulos/32 lecciones y 0 disponibles/0 completadas. Reimportar no duplica. No hay contenido académico redactado ni registros léxicos validados.
- Pruebas demo: secuencia de `docs/INTEROPERABILIDAD.md` y `docs/CHECKLIST_WINDOWS.md`. No mezclar pruebas con el curso real. Archivos DRAFT1/2 se validan en Configuración, no se importan.
- Configuración > Copias de seguridad: crear, consultar/verificar y restaurar copias. Copia anterior a actualización/importación/restauración conservada. Leer docs/COPIAS_Y_RESTAURACION.md.

## Documentación y contrato

`docs/SPUTNIK_FORMAT_SPEC_v1.0_RC1.md`: candidato operativo 1.0-rc.1, esquemas, capacidades, generación, política editorial y seguridad. No definitivo. `docs/MODELO_DATOS.md`, `docs/MIGRACIONES.md`, `docs/CAMBIOS.md`, `docs/LIMITACIONES.md`, `docs/RESULTADOS_PRUEBAS.txt`, `docs/LOG_PYTEST.txt`, `docs/INTEROPERABILIDAD.md` y `docs/CHECKLIST_WINDOWS.md`. Fuentes maestras en `sources/` para reproducibilidad; los Word históricos no se modifican ni se incluyen en la distribución. Branding oficial de BLOCK 01 FIX02 intacto. Las imágenes BUILD01 son evidencia de diseño anterior, no capturas del nuevo FIX. Consultar docs/FIX02_INTERFAZ.md.

Para auditoría técnica (no usuario final): Python 3.12, `pip install -r requirements-build.txt`, `python -m pytest -v`, `SPUTNIK_REQUIRE_QT=1` obliga Qt. `python validate_sputnik.py archivo.sputnik` validación estructural sin importar. Generadores `tools/create_curriculum.py`, `tools/create_examples.py` (no ejecutarlos para estudiar). Runtime usa PySide6 6.8.3, jsonschema 4.23.0, Pillow 11.3.0; PyInstaller 6.12.0, pytest 8.3.5 para CI. No internet durante uso.

## FIX01 — integridad curricular

`docs/FIX01_INTEGRIDAD_CURRICULAR.md` explica la causa y la política estricta de bytes. El currículo y el paquete oficial no cambian. Las fuentes se protegen en `.gitattributes`; el workflow comprueba el SHA-256 tras checkout y ejecuta las pruebas completas. Los informes anteriores se conservan como evidencia histórica; consultar el informe FIX02 para las pruebas nuevas.

## FIX02 — experiencia de usuario

Mi curso abre por tarjetas y conserva el índice rápido opcional. Biblioteca usa jerarquía, filtros rotulados y menú contextual; activa Inventario avanzado para ver IDs y fechas. Edición sencilla y Opciones avanzadas mantienen las reglas RC1. Historial legible con opción de ver elementos afectados y exportar TXT/JSON. Las tres pestañas de lección siguen intactas. Ver `docs/FIX02_INTERFAZ.md` y `docs/CHECKLIST_WINDOWS_FIX02.md`.
