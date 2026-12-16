# BLOCK 02 FIX01 — corrección localizada

Base: ZIP íntegro BLOCK 02 BUILD01. Run 3, commit `428bd298db35ede3361e3170978820c5ceb42ee1`. El log Windows (job 153340117866) muestra 175 passed, 1 failed, 1 warning; falla `test_official_package_matches_source` en `tools/create_curriculum.py:30`, `AssertionError: L01`. Instalación y 24 casos Qt correctos según log y auditoría; las escalas específicas, empaquetado y smoke test no se ejecutaron. Advertencia ZIP duplicado deliberada; el log también advierte sobre Node 20, fuera del fallo.

## Causa reproducida

El extractor original decodificaba bytes sin normalizar retornos de carro. Los patrones que capturaban títulos hasta LF podían incorporar CR; otros campos multilínea también quedaban expuestos. El hash bruto cambiaba aunque el texto académico fuera semánticamente igual. En Linux se reprodujo el fallo exacto convirtiendo solamente LF en CRLF: LF produce 155 entidades; CRLF produce `AssertionError('L01')`. Los tres blobs remotos del commit (fuente, extractor y workflow) coinciden con `git hash-object` de los originales. No se ha inspeccionado el archivo de trabajo del runner anterior; la conversión durante checkout es la explicación respaldada, no una observación directa de ese archivo.

## Política y solución

- `.gitattributes` protege `sources/**` (sin conversión de texto, filtro, ident ni working-tree-encoding) y paquetes/recursos gráficos de conversión de líneas. No cambiar ni renormalizar los documentos aprobados.
- `verify_source()` lee bytes y exige SHA-256 `a3d366c52a15e6ce322c92bf374f41d2acfca69903142408b7576d746e486464`, coincidente con fuente oficial y paquete BUILD01. El hash no se calcula sobre texto normalizado. CRLF equivalente se diagnostica explícitamente y rechaza; cualquier otra alteración se rechaza igualmente. Nunca se reescribe el documento ni se regenera el paquete automáticamente.
- `normalize_text()` se limita a decodificar UTF-8 y normalizar finales de línea para interpretar texto, sin modificar acentos ni caracteres Unicode. La extracción usa bytes verificados y mantiene todas las comparaciones de datos originales. La identidad documental es deliberadamente más estricta que la equivalencia textual.
- CI añade un control de bytes real tras checkout, antes de pytest. Conserva todos los controles, disparador exclusivamente manual y los dos artefactos independientes. Actualiza únicamente la identidad de versión en UI, pruebas y documentación operativa.
- Si falla el control de integridad, verificar que `.gitattributes` está en raíz y que el blob de la fuente sigue siendo el original. Recuperar la fuente del ZIP completo original sin abrir/guardar con un editor que cambie finales de línea. No ajustar el hash para aceptar una modificación. No volver a ejecutar el generador para ocultar el error.

## Regresión

Se conserva `test_official_package_matches_source` íntegramente. Solo se actualizan las tres expectativas de versión en pruebas anteriores. Nuevos casos: LF, CRLF textual y rechazo documental, tres cambios reales (ES/RU/acento), coincidencia exacta de 155 entidades/32 fichas y referencias SHA-256, checkout Git real con autocrlf true/false/input y control no protegido. Git es necesario solo para auditoría/CI, no para el alumno. Los 24 casos Qt siguen siendo obligatorios en Windows. No se ha ejecutado un runner Windows nuevo en esta entrega.

Sin cambios en RC1, currículo, paquete, importador, SQLite, biblioteca, editor, logo, copias ni restauración. Los informes BUILD01 anteriores se conservan como históricos; consultar el informe de entrega FIX01 para resultados nuevos. Profesor permanece en STAND BY. No STABLE; no BLOCK 03.
