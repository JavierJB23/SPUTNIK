# Compatibilidad MOST → SPUTNIK · FIX02

## Datos
Se mantiene SQLite schema 1, todas las tablas, IDs, revisiones y valores. Se cambia exclusivamente la ruta por defecto a `%LOCALAPPDATA%\SPUTNIK\sputnik.sqlite3` (Linux: `$XDG_DATA_HOME/SPUTNIK` o `~/.local/share/SPUTNIK`). No hay renumeración ni traslado de notas Word. El índice anterior, si se conserva, es histórico/provisional. Sus consultas no son progreso académico.

| Situación al arrancar | Resultado |
|---|---|
| No existe ninguna carpeta | Crear SPUTNIK, DB y seis niveles vacíos pendientes. |
| Solo MOST con most.sqlite3 válida | Copia única mediante SQLite backup a staging en el mismo directorio padre; copia recursos, backups y archivos adicionales; comprobación integridad, FK, versión y tablas; publica la carpeta por renombrado. MOST permanece intacta. |
| Solo SPUTNIK con DB | Abre la existente, conserva datos y configuración. |
| Ambas tras copia previa (marcador y DB presentes) | Usa SPUTNIK. MOST queda como respaldo histórico; no sincroniza ni incorpora cambios posteriores en MOST. |
| Ambas sin marcador reconocido | Error explícito sin combinar ni sobrescribir. |
| MOST sin DB o DB dañada/incompatible | Error, sin inicializar perfil nuevo sobre datos. |
| SPUTNIK sin DB con archivos no reconocidos | Error; se admiten solo carpetas resources/backups vacías de arranque inicial. |
| Fallo durante copia | Borra staging propio cuando es posible; no publica copia parcial. Un corte abrupto puede dejar staging oculto, no se usa como perfil. |

SQLite backup incluye transacciones WAL comprometidas. No se copian ficheros auxiliares WAL/SHM/journal como si fueran DB independientes. Archivos y nombres Unicode/espacios probados. Symlinks del perfil antiguo rechazados. El marcador es un registro de origen, no una sincronización ni una firma. La operación requiere cerrar ambas aplicaciones y no modificar los archivos durante la copia; no hay bloqueo compartido con BUILD01 ni soporte multiinstancia aprobado. En caso de fallo por permisos, falta de espacio o copia interrumpida, conservar originales y comunicar error. No hay fusión automática ni comparación semántica entre dos perfiles independientes. No se modifican los cuatro Word.

## Procedimiento seguro ante dos perfiles independientes
1. Cerrar ambos EXE. Abrir Explorador y escribir `%LOCALAPPDATA%` en la barra.
2. Copiar las carpetas completas MOST y SPUTNIK a otra ubicación, con nombres distintos y fecha. No borrar ni reemplazar ningún SQLite ni archivo.
3. Si no sabes qué perfil es el correcto, detenerte y enviar captura de rutas y fechas a Diseño Sputnik. No elegir solo por tamaño o fecha.
4. Si confirmas que quieres conservar SPUTNIK, renombra la carpeta MOST a MOST-ARCHIVO (nombre no existente) y arranca SPUTNIK. Si confirmas que quieres migrar MOST, renombra SPUTNIK a SPUTNIK-ARCHIVO (nombre no existente), mantén MOST y arranca el nuevo EXE. Conserva ambos respaldos; no hagas una fusión manual de archivos. Si ambos tienen trabajo valioso, no seguir hasta definir reconciliación.
5. Tras migrar, comprobar consultas, revisión, configuración y recursos. No volver a trabajar con el EXE anterior. Para restauración, cierra todo, conserva copia del perfil actual y recupera una copia completa seleccionada, no mezcles bases.

## Formato y nombres
- Identidad vigente: СПУТНИК / SPUTNIK; repositorio SPUTNIK, SPUTNIK.exe, paquete de código FIX02.
- `.sputnik` versión 1.0-draft.2; `.most` 1.0-draft.1 es legado de validación limitada. Ver SPUTNIK_FORMAT_SPEC_DRAFT_2.md para combinaciones admitidas. No cambiar extensión solamente. Los archivos originales permanecen sin alterar; no se importan ni convierten automáticamente.
- Se conserva el modelo de base del BUILD01. Cambio de nombre del módulo Python `most` a `sputnik`; no es una API pública de plugins. No mezclar carpetas fuente de las dos entregas.

## Actualización de FIX01 a FIX02
Sin cambio de ruta ni esquema; `storage.py` y `paths.py` son byte a byte iguales. La única modificación de semilla es el texto inicial de procedencia A1, sin resembrar perfiles ya existentes. La UI presenta un texto actualizado para la antigua frase sin modificar la revisión persistida. Cerrar el EXE, respaldar la carpeta SPUTNIK y sustituir solo el ejecutable. No se toca el contrato DRAFT 2 ni los paquetes de ejemplo. Prueba real de reapertura de perfil generado con FIX01: base idéntica byte a byte, configuración y última consulta conservadas.
