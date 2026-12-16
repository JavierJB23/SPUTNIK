# SPUTNIK_FORMAT_SPEC v1.0 — candidato 1.0-rc.1

Estado: contrato operativo candidato de BLOCK 02 BUILD01. Permite validación estructural e importación real; pendiente de auditoría de Planteamiento, Windows y pilotos de BLOCK 03/04. No autoriza producción masiva. Profesor permanece en STAND BY. La academia no certifica el contenido lingüístico ni la calidad de la revisión declarada.

## 1. Contenedor e integridad

Extensión `.sputnik` (no basta renombrar un `.most`). ZIP regular, sin cifrado ni extracción. Dos entradas obligatorias `manifest.json` y `content.json`, ambas UTF-8 sin BOM (JSON estándar, sin claves duplicadas, constantes NaN/Infinity, Unicode inválido, números no finitos ni profundidad >40). Recursos opcionales exclusivamente `resources/<sha256>.<png|jpg|wav>`, declarados por una entidad `resource`. Los hashes son SHA-256 minúsculos de los bytes. Se permiten ZIP_STORED y ZIP_DEFLATED; no se ejecuta nada ni se accede a red.

`manifest.json` debe incluir `content_sha256` calculado sobre los bytes exactos de `content.json`. La identidad del paquete se comprueba por SHA-256 de JSON canónico del manifiesto (normalizando su hash de contenido a la serialización canónica) y contenido. Canonicalización: UTF-8, sin escapes ASCII innecesarios, claves ordenadas, separadores `,` y `:`, sin espacios de formato; no se modifica texto ni se normalizan diacríticos. El hash de recurso vincula sus bytes. No hay firma criptográfica de autor: el hash es integridad, no autenticidad.

Límites: 64 MiB máximo de ZIP y total descomprimido, 16 MiB por entrada, 128 entradas por ZIP, ratio ≤200:1; máximo 20.000 entidades por paquete; 32 paquetes y 128 MiB de ZIP por lote. Dividir por entidad, sin dividir una entidad única; usar dependencias y deltas. Para alta compresión legítima, usar ZIP_STORED. Imágenes PNG/JPEG ≤16 millones de píxeles, WAV PCM mono/estéreo hasta 192 kHz, validados estructuralmente. No SVG, HTML activo, PDF, DOCX ni ejecutables dentro del contenedor. DOCX es vía asistida separada. No URLs descargables automáticamente. No hay límite pedagógico de preguntas; dividir entregas grandes.

## 2. Manifiesto (todos los campos obligatorios)

| Campo | Tipo/valores |
|---|---|
| schema_version | `1.0-rc.1` |
| package_id | ID permanente ASCII, 1–128 caracteres; regex `^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$` |
| revision | entero positivo hasta límite SQLite signed 64-bit |
| title, author, provenance | texto no vacío; indicar fuente y versión |
| scope | `course` (real), `demo` (aislado, IDs demo- obligatorios) |
| operation | `incorporate`, `extend`, `update`, `archive`, `mixed` |
| dependencies | lista de `{ "id": "paquete-base", "min_revision": 1 }`; mismo scope, instalada o en mismo lote |
| capabilities | conjunto exacto de capacidades de entidades del paquete, enumeración abajo |
| content_sha256 | 64 hex minúsculos |

`content.json` es un objeto con una única propiedad `entities`, lista de entidades (al menos una). Esquemas JSON Draft 2020-12: `rc1-manifest.schema.json`, `rc1-content.schema.json` (incluye definición de entidad), `rc1-entity.schema.json`. El validador semántico es obligatorio además del esquema.

## 3. Entidad

Todos los campos del sobre son obligatorios. Ejemplo de sección en borrador (no usar estos IDs si no existe el padre):

```json
{
  "id": "a1-official-l01-sec-01",
  "revision": 1,
  "kind": "section",
  "parent": "a1-official-l01",
  "order": 1,
  "title": "Título de sección",
  "title_ru": "",
  "editorial": "draft",
  "reviews": {"linguistic":{"status":"not_started"},"pedagogical":{"status":"not_started"},"editorial":{"status":"not_started"}},
  "references": [],
  "refs": [],
  "archived": false,
  "data": {},
  "reason": "Alta inicial"
}
```

`id`: mismo patrón que paquete, permanente, único por ámbito y no reutilizable con otro tipo. IDs `demo-` reservados a `demo`, no permitidos en `course`. Los IDs del índice histórico de SQLite quedan reservados; usar prefijos nuevos. `revision`: entero ≥1; `order`: entero ≥0, visual, independiente de identidad; empate por ID. `title` y `reason`: no vacíos; `title_ru` puede ser vacío si no existe traducción verificada. `parent`: ID o null, `refs`: IDs de entidades existentes activas del mismo ámbito (sin duplicados ni autorreferencias), pueden estar en otro paquete del lote. `references`: lista de citas de texto (incluir autor/institución, título, edición/URL, localizador, fecha, acceso y afirmación respaldada); se pueden relacionar además entidades `reference` estructuradas mediante refs. `archived`: booleano. `data`: objeto estructurado por tipo; campos adicionales se conservan íntegros como metadatos de almacenamiento no interpretados, no constituyen una capacidad nueva, no se ejecutan y no garantizan representación futura. `reason`: razón de alta/revisión/archivo, no se pierde historial.

### Jerarquía y capacidades

| kind | Padre permitido | capability |
|---|---|---|
| curriculum | null | curriculum |
| level | curriculum | curriculum |
| module | level | curriculum |
| lesson | module | curriculum |
| objective | lesson | curriculum |
| section | lesson | theory.structured |
| block | section | theory.structured |
| exercise, question | lesson | activity.storage |
| test | lesson | assessment.storage |
| exam | module o level | assessment.storage |
| annex | level | metadata |
| resource | lesson, section, block, exercise, question, annex | resource.image / resource.audio |
| reference | curriculum, level, module, lesson, section, block, exercise, question, annex, lexeme | metadata |
| lexeme | level | lexicon.storage |

No se admiten capacidades distintas ni declaraciones que no coincidan exactamente con las entidades. No se permite ningún padre de otro tipo, ausente o archivado. No se admiten ciclos de prerrequisitos. La vista del alumno utiliza raíces y niveles planificados o publicados autorizados, no borradores. `planned` identifica fichas, no contenido. El curso A1 oficial se importa desde `SPUTNIK_CURRICULO_A1_v1.1.sputnik` y usa `sputnik-a1-v11`, `a1-official`, `a1-official-m01`… `a1-official-l01`… `a1-official-l32`; objetivos `<lesson>-obj-1`/`-obj-2`, test `<lesson>-test`, exámenes `a1-official-em01`… `-em08`, `-ef`, anexos `a1-official-k01`… `-k08`. No inventar identificadores si el destino no está incorporado; consultar el paquete oficial. IDs de nuevas entidades arbitrarios, estables y únicos.

## 4. Payload `data`

Metadatos comunes opcionales: `description`, `prerequisite_text`, `source`, `text_ru`, `text_ru_stressed`, `transcription`, `translation` (texto), `classification` F/C/A, `objectives` (lista de textos), `theory_ids` y `resource_ids` (listas de IDs también presentes en `refs` y de tipo correcto). No sustituir Ё/ё, acento combinante U+0301, cirílico ni puntuación; se preservan sin normalización destructiva. `curriculum_fields` objeto de campos `{label,value}` de texto. Lección: `prerequisites` lista de IDs de lecciones previas/requeridas también en `refs`, sin ciclos. Se admiten títulos y descripciones, objetivo medible, cobertura, prerrequisito local, planificación de evaluación y vocabulario previsto; no se deduce estudio. Objetivos y referencias pueden tener entidades propias.

### Teoría

`section` agrupa bloques ordenados. `block.data.type` obligatorio: `heading`, `paragraph`, `rule`, `exception`, `note`, `warning`, `summary` requieren `text` no vacío; `list` requiere `items` lista de textos; `table` requiere `headers` lista no vacía de textos y `rows` lista de filas de igual longitud con celdas texto; `example` exige `ru` y `es` no vacíos. Opcionales: `classification`, `text_ru_stressed`, `transcription`, `translation`, `emphasis`, `resource_ids`, `theory_ids`, notas y metadatos; todos se almacenan, pero solo los tipos básicos se previsualizan. El formato enriquecido, búsqueda, imágenes/audio en visor, anotaciones y exportación quedan para otros bloques. No introducir HTML como formato de presentación: se muestra como texto escapado. Un bloque referenciado a recurso no se considera disponible para consulta básica todavía.

### Actividades

`exercise` práctica y `question` pregunta de test. `data` exige `type`, `prompt` no vacío, `points` número finito ≥0, `objective_id` que exista en `refs` y sea un objetivo de la misma lección. Opcionales recomendados: `subtopic`, `difficulty`, `competence`, `classification`, `context`, `stimuli`, `explanation`, `theory_ids`, `resource_ids`, `normalization`, `rubric`, `solution`, `accepted`, `options`. Mantener estímulo/enunciado separado de soluciones, indicar tolerancias de NFC, mayúsculas, puntuación, acento, ё/е explícitamente por ítem; no evaluar aquí.

* `single_choice`: `options` lista ≥2 objetos con `id`,`text`, IDs y textos únicos, `correct_option_id` existente.
* `written`: `accepted` lista no vacía de cadenas no vacías; incluir explicación y política de normalización.
* `multiple_choice`, `matching`, `ordering`, `gap_fill`, `translation`, `declension`, `conjugation`, `dictation`, `reading`, `listening`, `open`, `dialogue`, `oral`: almacenamiento pendiente de motor; exigir `solution` o `rubric`. Sus payloads específicos se conservan sin interpretación; no son contratos de corrección ya validados. Usar solo en pilotos técnicos hasta especificar evaluación y pruebas de BLOCK 04/08/09. No usar tipos desconocidos. No publicar como ejecutables por estar almacenados.

`test`/`exam`: `data.questions` opcional lista de `{id,revision}` que debe existir en `refs`, tipo `question` y revisión exacta conservada; sin duplicados. Test de lección solo preguntas de esa lección. Los exámenes son almacenamiento/planificación, no ejecución, pesos o umbrales aún no calculados. En estado `planned`, lista vacía. Otros metadatos (tiempos, pesos, rúbricas, equivalencia) se preservan. No se muestran soluciones al alumno. El alumno no realiza actividades en BLOCK 02.

### Recursos y referencias

`resource.data`: `mime` (`image/png`, `image/jpeg`, `audio/wav`), `size` (bytes exactos), `sha256`, `source` no vacío, `license` no vacío. Ruta derivada del hash y MIME; no usar rutas arbitrarias. `resource_ids` en las entidades relacionadas debe constar también en `refs`. Los bytes se guardan en SQLite por hash, sin ejecutar ni extraer. WAV se valida y almacena, no se reproduce/evalúa. Recursos en `archived:true` no requieren enviar bytes (historial los mantiene). `reference.data` puede preservar datos de autor, institución, título, edición, URL, localizador, fecha, afirmación, acceso y observaciones; `lexeme.data` puede conservar campos del registro editorial (lema, grafía, acento, sentido, categoría, régimen, formas, aspecto, clasificación, exposición/exigencia, relaciones, fuentes, revisión). El TSV editorial no es por sí mismo un paquete ni inventario importado. No hay diccionario operativo; almacenar no significa validar lingüísticamente.

## 5. Estados editoriales y autorización

`reviews` tiene exactamente tres objetos: `linguistic`, `pedagogical`, `editorial`. Cada uno `status`: `not_started`, `pending`, `approved`, `rejected`. Cuando no iniciado, solo status. Aprobado/rechazado exige `reviewer`, `date` ISO YYYY-MM-DD y `evidence` no vacíos. Aprobación lingüística/pedagógica exige referencias declaradas. Reglas:

| editorial | lingüística/pedagógica | autorización editorial declarada |
|---|---|---|
| technical_fixture | no iniciadas | no iniciada; scope demo exclusivamente |
| planned | no iniciadas | no iniciada; fichas y planificación, nunca material |
| draft | no iniciadas | no iniciada |
| pending_review | al menos una iniciada, no ambas aprobadas | no iniciada |
| reviewed | ambas aprobadas | no aprobada |
| published | ambas aprobadas | aprobada |

Separar declaraciones del autor de `approved_for_student` local por revisión. Importar no autoriza automáticamente la consulta; administrador debe marcar expresamente la opción de autorización o autorizar después la revisión publicada concreta. El nuevo contenido en borrador puede sustituir la revisión corriente solo tras confirmación y deja el material fuera del espacio del alumno, conservando el anterior en Revisiones. Para devolver material al alumno se requiere nueva revisión coherente y autorización. Un fixture no puede salir del ámbito demo. La aprobación curricular de Javier es planificación; no se inventan auditorías para las lecciones. Solo bloques teóricos básicos autorizados y sin recursos pendientes se pueden consultar parcialmente. No hay certificación lingüística ni verificación independiente de autoría.

## 6. Operaciones, revisiones y dependencias

* `incorporate` y `extend`: alta con revision=1; se admiten entidades idénticas ya presentes sin cambios. No sustituyen contenido previo. Pueden incorporar currículo, nivel, módulo, lección, sección, ejercicio, pregunta, test o recurso, parcial o completo. Ejemplo: 100 ejercicios en un lote de altas con parent=lección y objetivo existente; no reenviar teoría.
* `update`: revisión nueva exactamente anterior +1, tipo e ID invariantes, permite cambiar título, orden, metadatos, refs, contenido, padre de tipo compatible. `mixed`: altas y revisiones. Nunca borrar ausentes.
* `archive`: revisión +1 con archived=true, sin altas; bloquea si quedan hijos/referencias activos. No hay borrado destructivo. Actualización posterior explícita puede reactivar si grafo coherente.
* Paquete: primera revisión positiva; nuevas revisiones superiores (no necesariamente consecutivas). Misma ID/revisión/hash canónico: sin cambios; misma ID/revisión distinta: conflicto. Revisión anterior no instalada: rechazo; si ya estaba instalada, reimportación exacta no cambia nada y avisa revisión posterior. Entidad: misma revisión/hash no cambia; distinta con misma revisión conflicto; anterior o salto rechazados. El contenido aparentemente duplicado por tipo/padre/título o datos iguales avisa, no fusiona.
* Dependencias de paquete: añadir las que sean necesarias; resolver primero aquellas disponibles y orden determinista por ámbito/ID/revisión/nombre. Un lote es una única transacción; se valida al final su grafo completo. No se ejecutan altas de dependencias inexistentes. Para múltiples revisiones de la misma entidad repartidas entre paquetes distintos, declarar dependencias que fijen el orden. No hay rebase automático ni fusión silenciosa.
* La previsualización ejecuta el mismo plan bajo transacción revertida; la confirmación relee y compara hash/plan y ejecuta con copia previa. Si algo cambia, rechaza. Cancelación no modifica materiales, puede registrar cancelación en historial. Los errores se registran sin datos de respuestas del alumno. No prometer atomicidad sobre recursos externos ajenos al repositorio; todos los nuevos bytes administrados están dentro de la misma SQLite.

## 7. Matriz de capacidades de BUILD01

| Capacidad | Validar/almacenar | Administrar | Mostrar al alumno | Ejecutar/evaluar |
|---|---|---|---|---|
| currículo, objetivos, anexos/exámenes previstos | sí | sí | fichas/planes | no |
| theory.structured | sí | sí, previsualización básica | parcial si autorizada y soportada | no |
| activity.storage / assessment.storage | sí, tipos declarados | sí (incluye soluciones en modo admin) | estado, no soluciones | no (BLOCK 04/10) |
| resource.image | sí PNG/JPEG | metadatos e integridad | no visor de imágenes en esta revisión | no |
| resource.audio | sí WAV | metadatos e integridad | no | no (BLOCK 08) |
| metadata / lexicon.storage | sí | sí | planificación; no diccionario | no (BLOCK 05) |

Los campos futuros no interpretados se retienen en JSON, no se oculta la ausencia de soporte. Un tipo/capacidad desconocidos se rechazan. No hay rúbricas activas, corrección, intentos, puntuaciones, exportador, sincronización ni ejecución de contenidos.

## 8. Guía de producción (para desarrollador/Profesor cuando sea autorizado)

1. Leer currículo/protocolo y este contrato. Recuperar IDs y revisiones instaladas. Elegir ámbito y operación. Demo: prefijar todas las entidades `demo-` y `technical_fixture`, sin aprobaciones.
2. Redactar entidades con campos completos, ID estable, padre, orden, refs, objetivos y fuentes. Usar un delta, no regenerar lección entera cuando solo añade ejercicios. Añadir referencias a recursos y hash de bytes. Declarar revisiones y dependencias explícitas.
3. Escribir `content.json` UTF-8, calcular SHA-256; construir manifiesto con capacidades exactas. ZIP_STORED recomendado. Helper técnico reproducible: `from sputnik.exchange import write`; pasar ruta `.sputnik`, manifiesto sin `schema_version`, `capabilities`, `content_sha256` (se calculan), lista de entidades y dict `{sha256: bytes}`. Ejemplos y scripts en `tools/` del paquete independiente.
4. Validar `python validate_sputnik.py archivo.sputnik` en entorno técnico con `jsonschema` y `Pillow`. Salida 0 válido estructuralmente; 1 rechazo; 2 uso incorrecto. Errores humanos, ruta JSON cuando proviene del esquema; la resolución de padres, revisiones y dependencias requiere SQLite/Academy. La GUI ofrece validación sin importación, previsualización e historial de errores. No basta que el validador acepte.
5. Importar en perfil de prueba mediante Biblioteca > Importar. Primero currículo o paquete de dependencia; revisar resultados, cancelar si hay conflicto. Probar reimportación exacta, ampliación, revisión superior, antigua e inválidos. Conservar evidencia de cada prueba. No declarar publicación ni dominio por éxito técnico.

## 9. Compatibilidad con DRAFT 2 / MOST

Los validadores/esquemas DRAFT 1 y 2 siguen intactos. Se reconocen `.most` 1.0-draft.1 y `.sputnik` 1.0-draft.2 en herramienta técnica; no se importan automáticamente porque no tienen el mismo modelo de entidades, ámbito, operaciones, recursos y autorizaciones. No se modifica el archivo original. Conversión futura controlada: mapear IDs, separar instantánea en entidades, conservar datos completos y procedencia, revalidar revisiones y dependencias, sin convertir un fixture en académico ni inferir revisiones; si no es posible, conservar archivo de origen. BUILD01 no incluye asistente de conversión de esos borradores. Los ejemplos históricos conservados son solo para validación.

## 10. Criterios de consolidación

Pruebas reales locales descritas en `RESULTADOS_PRUEBAS.txt`, `INTEROPERABILIDAD.md`. Qt, Windows, controles visuales y validación de Javier pendientes. Contrato candidato, no definitivo. El paquete independiente contiene ejemplos y esquemas idénticos al proyecto y validador; la importación real se comprueba en el programa. Los pilotos de Profesor requieren autorización posterior de Planteamiento. No avanzar a BLOCK 03 ni generar las 32 lecciones.
