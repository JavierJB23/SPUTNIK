# СПУТНИК — Academia de Lengua Rusa
## v0.1 · BLOCK 01 · FIX02
**Entrega para revisión. NO STABLE.** No es todavía una academia apta para estudiar contenido definitivo.

### 1. Qué contiene
Campus Qt con identidad oficial aprobada (PNG extraído fielmente), navegación, seis niveles pendientes sin módulos en instalación nueva; índice histórico conservado solo en perfiles migrados o fixture de regresión, tres pestañas por lección, historial real de consultas del índice (no progreso académico), almacenamiento SQLite persistente, área técnica aislada y comprobador de paquetes .sputnik y .most legado de solo lectura. El contenido original no se importa. No se crean notas ni sesiones académicas ficticias.

### 2. Compilación sin Python en tu PC (GitHub)
1. Extrae el ZIP en una carpeta normal. Dentro encontrarás `main.py`, `SPUTNIK.spec`, `requirements.txt`, `requirements-build.txt`, `pytest.ini`, `sputnik`, `tests`, `examples`, `docs`, `.github`, `.gitignore`, `README.md` y `validate_sputnik.py`.
2. En GitHub, crea un repositorio nuevo (por ejemplo `SPUTNIK`) preferiblemente privado. Puedes inicializarlo con un README o crear la primera rama `main` al subir los archivos.
3. Abre el repositorio y pulsa **Add file > Upload files**. Sube el contenido interior del ZIP, incluyendo carpetas, no el ZIP como un solo archivo. `main.py` debe quedar en la raíz, no dentro de una carpeta adicional. Haz commit en `main`. Si GitHub o el navegador omite carpetas ocultas, crea el workflow manualmente como indica el punto 4.
4. Comprueba que se ve `.github/workflows/build-windows.yml`. Si falta, pulsa **Add file > Create new file**, escribe `.github/workflows/build-windows.yml` como nombre, abre el archivo local con el Bloc de notas y copia el contenido completo. Haz commit. Comprueba también `sputnik/assets`, `sputnik/schemas` y `tests`.
5. En la pestaña **Actions** debe aparecer `SPUTNIK Windows — BLOCK 01 FIX02`. Si las Actions están desactivadas, actívalas desde la página correspondiente del repositorio. La subida a `main` inicia un workflow; si no, abre el workflow, pulsa **Run workflow**, selecciona `main` y vuelve a pulsar **Run workflow**.
6. Abre la ejecución. Deben completarse Dependencies, Automated tests, las dos pruebas de escala Qt, Build standalone EXE, Smoke test packaged EXE e Inspect packaged Windows icon. Si hay un fallo, abre el paso rojo y conserva el log; no cambies nombres de versión ni elimines pruebas para sortearlo.
7. Con el workflow en verde, baja a **Artifacts** y descarga `SPUTNIK-v0.1-BLOCK01-FIX02-Windows`. Extrae ese ZIP (no ejecutes directamente desde el ZIP), localiza `dist/SPUTNIK.exe` y haz doble clic. El artefacto también incluye los diez ejemplos, checklist, comparativas de marca e `icon-inspection.png` extraído del ejecutable por el runner. Si el navegador o Windows muestra una advertencia, verifica que es el EXE de tu propio repositorio y no desactives protecciones generales. El EXE no está firmado digitalmente.
8. Completa `docs/CHECKLIST_WINDOWS.md`, comunica resultados y adjunta capturas si hay problemas. No se requiere Python, terminal ni dependencias locales.

### 3. Datos y actualización
Ruta Windows: `%LOCALAPPDATA%\SPUTNIK\sputnik.sqlite3`. Antes de ejecutar FIX02, cierra MOST.exe y cualquier SPUTNIK.exe. Si solo existe MOST, el primer arranque copia la base y demás archivos al nuevo perfil, conserva la carpeta antigua intacta como respaldo y usa SPUTNIK desde entonces. No vuelvas a usar el EXE antiguo en paralelo. Si las dos carpetas existían independientemente, la aplicación se detiene sin sobrescribir; consulta `docs/TRANSICION.md`. No se fusionan perfiles. Reemplazar el EXE cerrado conserva los datos. No borres ninguna carpeta. Backup/restauración integrada en BLOCK 02; para copia manual cierra la aplicación y copia la carpeta completa.

Si ya usabas FIX01, conserva la carpeta de datos y sustituye únicamente SPUTNIK.exe con la aplicación cerrada. No hay migración adicional ni cambio de esquema.

### 4. Estado verificado
Consulta `docs/RESULTADOS_PRUEBAS.txt` para el resultado real local. PySide6 no está disponible en el entorno de creación; las pruebas Qt no se han ejecutado. No se ha compilado ni ejecutado un EXE Windows. Las pruebas gráficas están incluidas y son obligatorias en GitHub. El workflow se entrega sin ejecución remota verificada.

### 5. Documentación
- `docs/ARQUITECTURA.md`: arquitectura y alcance.
- `docs/CAMBIOS.md` y `docs/TRANSICION.md`: correcciones, limitaciones y compatibilidad.
- `sputnik/assets/`: identidad oficial (WebP original, PNG, SVG raster autocontenido, ICO) y previsualización real de recursos.
- `docs/IDENTIDAD.md`: fidelidad, limitaciones y comparación; `docs/PREVISUALIZACION_CAMPUS.png` es representación, no captura real.
- `docs/SPUTNIK_FORMAT_SPEC_DRAFT_2.md`: contrato técnico provisional para Planteamiento y Profesor Sputnik; **no usar para producción de lecciones**.
- `sputnik/schemas/`: esquemas JSON reales. `examples/`: paquetes válidos e inválidos.
- `docs/CHECKLIST_WINDOWS.md`: validación manual.
- `docs/RESULTADOS_PRUEBAS.txt`: pruebas locales.

Licencias/dependencias: Python (PSF), PySide6/Qt (LGPLv3/GPLv3/comercial según componentes y condiciones), SQLite (dominio público), jsonschema (MIT), PyInstaller (GPL con excepción de distribución del ejecutable), pytest (MIT), Pillow (HPND; dependencia de pruebas y herramientas de creación). Versiones directas fijadas en requirements; las transitivas no están congeladas. La entrega privada de pruebas no constituye auditoría de licencias de una distribución pública; revisar avisos y obligaciones antes de distribuir externamente. No se incluyen fuentes tipográficas: usa Segoe UI/Georgia y fallback del sistema; el logotipo es un recorte de la imagen aprobada, sin depender de fuentes.
