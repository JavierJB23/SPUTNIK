# SPUTNIK_FORMAT_SPEC · 1.0-draft.2
**Estado: BORRADOR TÉCNICO BLOCK 01 FIX01. No es contrato operativo definitivo.**

Para Planteamiento Sputnik y Profesor Sputnik. No generar lecciones masivamente antes de la validación del BLOCK 02 y posterior verificación end-to-end en 03/04. Este contrato inicial valida la forma de datos, no su verdad académica. La aplicación no importa archivos todavía.

## Contenedor
ZIP con extensión `.sputnik`, exactamente dos archivos regulares en raíz: `manifest.json` y `content.json`, JSON UTF-8 sin BOM, sin claves duplicadas, sin NaN, sin sustitutos Unicode inválidos. Sin extracción, ejecución, HTML activo, macros, scripts ni red. Los textos son datos planos; cualquier marcado activo debe quedar como texto literal, no ejecutarse. La raíz y los campos desconocidos se rechazan por esquema. Máximo 16 MiB por archivo y 32 MiB de ZIP, ratio 200, profundidad 40, compresión stored o deflate; sin rutas adicionales, enlaces ni cifrado. Son límites técnicos provisionales de protección, no límites de longitud pedagógica. Si un paquete legítimo excede el límite, acordar división o cambio explícito del contrato.

## Esquemas normativos de este borrador
`sputnik/schemas/manifest.schema.json` y `sputnik/schemas/content.schema.json` (JSON Schema Draft 2020-12). Los campos obligatorios se definen en los esquemas; `transcription` y metadatos de revisión no iniciada son opcionales; no se admiten campos extra. El manifiesto declara:
- `schema_version`: `1.0-draft.2` exacto; `package_id`, `revision`, `operation` (`lesson_snapshot`), `title`, `language` (`es-RU`), `created` fecha ISO, `author`, `provenance`, `target` con `level_id,module_id,lesson_id`.
- `content_file`: `content.json`; `content_sha256`: hash hex minúsculas de los bytes exactos. `required_capabilities`: enumeración exacta descrita abajo, coincide con elementos presentes; `dependencies` y `resources`: arrays vacíos por ahora; `editorial_status`: `technical_fixture`, `draft`, `pending_review`, `reviewed`, `published`.

`content.json` contiene `level`, `module`, `lesson`, `theory`, `practice`, `test_questions`, `tests`, `provenance`. Nivel/módulo/lección: `id,revision,title,title_ru,order,status`; módulo incluye `level_id`; lección incluye `module_id,prerequisites,objectives`. Objetivo: `id,description`. Estado: `available,partial,planned,pending`. Prerrequisitos vacíos en este piloto autónomo (futuro resolverá referencias externas).

Teoría: array de secciones `{id,revision,title,order,blocks}`. Cada bloque tiene `id,scope,type`; scope `core,extension,preview`. Tipos `heading,paragraph,note,warning,summary,reference` tienen `text`; `list` tiene `items`; `table` tiene `headers,rows` (filas de igual longitud); `example` tiene `ru,es` y opcional `transcription`. Énfasis rico, audio, imágenes, enlaces internos más ricos se diseñarán en BLOCK 02/03.

Práctica y banco de test separados: cada pregunta tiene `id,revision,objective_id,theory_ids,difficulty,skill,prompt,explanation,points,type`. Dificultad `basic,intermediate,advanced`; competencia `grammar,vocabulary,reading,writing,listening,speaking`. `single_choice`: `options` (objetos `id,text`), `correct_option_id`. `text`: `accepted` (variantes explícitas), `normalization` con seis booleanos `nfc,trim,casefold,collapse_spaces,ignore_stress,yo_equivalent`, `on_unmatched` (`incorrect,review_pending`). No existe aún evaluación automática; estos campos no ejecutan acciones. Tests: `id,revision,title,questions` (array de `{id,revision}` en orden, referidos a `test_questions`), `duration_seconds` entero positivo o null, `show_solutions` = `after_submit`. Exámenes de módulo/nivel, rúbricas, selección dinámica, relaciones, huecos múltiples y demás se ampliarán en sus bloques.

Procedencia de contenido (obligatoria): `source,notes,origin_kind,references,reviews`. `origin_kind` = `technical` o `academic`. `references` es un array de objetos `title,locator,supports` (localizador URL/edición, y qué respalda). `reviews` contiene exactamente `linguistic,pedagogical,editorial`; cada registro tiene `status` = `not_started,pending,approved,rejected`. Para aprobado/rechazado son obligatorios `reviewer`, `date` ISO y `evidence` no vacíos (informe, versión y alcance). Un resultado de validación técnica se calcula al validar; no se confía en un campo declarativo para certificarlo. Los metadatos no son firma, ni prueba independiente de verdad o publicación. En FIX01 no se publica ningún contenido.

## Matriz editorial obligatoria
| Estado del manifiesto | Origen | Lingüística | Pedagógica | Editorial |
|---|---|---|---|---|
| technical_fixture | technical | not_started | not_started | not_started |
| draft | academic | not_started | not_started | not_started |
| pending_review | academic | al menos una iniciada; no ambas approved | idem | not_started |
| reviewed | academic | approved | approved | not_started / pending / rejected |
| published | academic | approved | approved | approved |

Para `pending_review`, al menos una revisión académica en pending/approved/rejected; si ambas aprobadas, usar reviewed. Aprobación lingüística o pedagógica exige referencias no vacías. Fixture: únicamente los tres registros `{"status":"not_started"}`, sin referencias académicas, ningún nodo `available`. Se reservan IDs de nodos `demo-*` y `level-demo` para fixtures. La validación no descubre por sí misma que un autor ha falseado metadatos ni comprueba enlaces externos; la autorización real queda a cargo del profesor/dirección. Un rechazo editorial no invalida automáticamente una revisión lingüística aprobada: sigue `reviewed`, nunca `published`. Estado curricular de disponibilidad no equivale a estado editorial.

## Compatibilidad transitoria
`.most` acepta solo versión `1.0-draft.1`, usando los esquemas históricos incluidos en `sputnik/schemas/legacy`. Combinaciones admitidas: technical_fixture/technical_only y draft/pending (salvo IDs reservados, solo fixture). Cualquier reviewed legado se rechaza por carecer de trazabilidad separada; no se modifica el archivo. `.sputnik` requiere `1.0-draft.2`. Renombrar extensión sin transformar manifiesto y procedencia no funciona. Los IDs y revisiones se conservan al regenerar material real, aumentando revisión si cambia contenido; no se atribuyen aprobaciones antiguas automáticamente. No se convierte ni importa un paquete en este bloque.

## IDs, revisiones y reglas semánticas
IDs ASCII minúsculas, comienzan con letra, hasta 96 caracteres (letras, números, punto, guion y guion bajo). Únicos en el documento para niveles, módulos, lecciones, objetivos, secciones, bloques, preguntas y tests; IDs de opciones únicos dentro de cada pregunta. No reutilizar ID para significado diferente. Revisión entera ≥1; cambiar contenido implica aumentar revisión sin cambiar ID; no usar la posición visual como identidad. Si el orden cambia, conservar ID. No se permiten referencias huérfanas, opciones textuales duplicadas exactas, solución que no sea opción, tablas irregulares, secciones con orden duplicado, referencias de examen duplicadas o de revisión no existente. Las pruebas verifican estas reglas. Detectar variantes semánticas o problemas de lenguaje corresponde a auditoría docente.

**Política prevista, NO implementada en BLOCK 01:** mismo package_id/revisión/hash → no-op; mismo ID/revisión/hash distinto → conflicto; revisiones antiguas no sobrescriben nuevas. Previsualización, confirmación, persistencia de revisiones, fusión controlada, backup, rollback y log en BLOCK 02. No se permite añadir/actualizar/archivar parcialmente con este borrador; `lesson_snapshot` describe una instantánea para pruebas, no orden de sustitución. No borrar otras lecciones o progreso por una actualización futura.

## Matriz de capacidades
| Capacidad de datos | 01 FIX01 | Futuro |
|---|---|---|
| `theory.basic` | validación; visualización de fixture aislado | visor general 03 |
| `activity.single_choice` | validación | motor 04 |
| `activity.text` | validación | motor 04 |
| `exam.basic` | validación | test 04; exámenes avanzados 10 |
| recursos, dependencias, vocabulario, gramática, audio, diálogos, revisión externa | no soportados; rechazo | bloques respectivos |

## Cómo generar un piloto técnico
Tomar `examples/valid-demo.sputnik` como ejemplo, abrir como ZIP, copiar estructura. Para un fixture técnico, usar IDs exclusivos reservados demo-*, no reutilizar IDs de currículo real, conservar Unicode y campos requeridos, computar SHA-256 de los bytes exactos de content.json, crear manifest y comprimir ambos en raíz, renombrar a `.sputnik`. Para validar desde el EXE de BLOCK 01, Área técnica → Comprobar paquete .sputnik. Para desarrolladores: `python validate_sputnik.py examples/valid-demo.sputnik` (requiere dependencias; Javier no necesita instalar Python). Salida 0 válido, 1 rechazado, 2 uso incorrecto; error textual con ruta de esquema cuando disponible. `invalid-hash.sputnik`, `invalid-path.sputnik`, `invalid-reference.sputnik`, `invalid-editorial.sputnik`, `invalid-review.sputnik` son casos negativos. Ninguno se importa. No manipular los Word originales.

## Traspaso
Compartir este documento, los dos esquemas, los ejemplos y el validador fuente con Planteamiento y Profesor Sputnik. Profesor puede preparar inventario y borradores mientras se define el contrato de producción. No interpretar validez técnica como aprobación docente ni usarlo aún para generar un curso importable. Próximo hito autorizado solamente por Javier: estabilizar formato en BLOCK 02 tras cierre manual de BLOCK 01.

## Entrega de paquetes
En FIX01 se entregan solo fixtures técnicos reales y ejemplos inválidos. Las combinaciones académicas positivas se prueban con metadatos sintéticos en memoria, no como material docente. La revisión de fuentes reales y la autorización editorial se realizan en el circuito académico. No iniciar producción masiva, importación o BLOCK 02 hasta autorización expresa.
