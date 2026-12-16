# BLOCK 02 FIX02 — informe de cambios y límites

Base: ZIP íntegro BLOCK 02 FIX01. Run 5 anterior comprobado: 186 pruebas, dos escalados, EXE, smoke, icono, dos artefactos correctos. No equivale a validación FIX02.

## Cambios
- `sputnik/app.py`: Inicio compacto; selectores con estilos del control y popup; menús secundarios; navegación dinámica mediante tarjetas y ruta, índice rápido opcional; detalle de biblioteca jerárquica y fichas de materiales; inventario con ID/fecha/ruta; filtros con valores técnicos en userData; editor con pestañas sencillas/avanzadas, objetivos visuales, prerrequisitos seleccionables, edición de bloques textuales y actividades escritas básicas; historial resumido con detalle opcional, TXT y JSON; ficha de revisión con información técnica separada, archivo actual e histórico; diálogos propios con botones españoles.
- `sputnik/presentation.py`: traducciones, agrupación, búsqueda, contexto y transformación de presentación sin cambios al modelo de datos. No modifica la base. El editor sencillo solo sobreescribe campos que se modifican; si se edita JSON avanzado se solicita confirmación y los datos avanzados tienen precedencia sobre los campos simples de datos.
- SVG locales: flechas y símbolos de entidad; no se modifica el logotipo oficial.
- `.github/workflows/build-windows.yml`: versión FIX02 y pruebas de accesibilidad adicionales en los dos escalados. Conserva verificación posterior al checkout, Qt obligatorio, disparador manual, EXE único, smoke, icono, SHA-256, informe antivirus y artefacto de validación independiente.
- Adaptaciones justificadas en tests: expectativas de versión, nueva miniatura de logo, inventario plano como opción y árbol jerárquico por defecto. Se conservan las comprobaciones de contenido y navegación.

## Compatibilidad
No hay migración nueva; esquema 2 y `%LOCALAPPDATA%/SPUTNIK/sputnik.sqlite3` sin cambios. `academic.py`, `storage.py`, `exchange.py`, `package.py`, `paths.py`, `word_import.py`, esquemas, fuentes, paquetes, `.gitattributes` y generador curricular no modificados. Se comprobó la reapertura local de un perfil generado por el código exacto FIX01 con A1, visita nueva, consulta histórica, configuración y registro; archivo SQLite y volcado SQL idénticos. No se requiere reimportación.

## Límites / puertas pendientes
- PySide6 6.8.3 no disponible en entorno local; instalación intentada sin éxito. No hay captura real, ni EXE FIX02, ni pruebas gráficas ejecutadas aquí. Las pruebas Qt obligatorias en GitHub y la validación visual de Javier siguen siendo puertas de aceptación. Las previsualizaciones externas son representaciones conceptuales, no screenshots.
- El árbol usa tooltips y desplazamiento cuando los títulos o columnas no caben. En ventanas pequeñas puede ser necesario scroll horizontal además de vertical; el diseño maximizado sin scroll se debe verificar en Windows real. Los selectores nativos de archivo pueden depender del idioma del sistema; mensajes de validación técnica externos pueden conservar identificadores o mensajes del esquema, no se traducen arbitrariamente. QInputDialog estilizado y localizado sigue siendo usado para entradas breves.
- La edición sencilla cubre datos curriculares, bloques textuales y metadatos/actividades escritas básicas. Tablas complejas, rúbricas, relaciones de preguntas a tests, otras modalidades y recursos requieren el editor avanzado o paquetes RC1. No es editor WYSIWYG. Cambiar una revisión a borrador tiene la misma política de disponibilidad de FIX01; confirmar en la previsualización, no publica automáticamente.
- El detalle de materiales en Biblioteca es un resumen y selección jerárquica, no un motor de estudio. Los exámenes y anexos son consultas de planificación. Los objetivos y referencias no se reescriben. No se presentan datos de estudio ficticios.
- Contrato RC1 operativo intacto; no se desarrolla BLOCK 03 ni ningún motor posterior. Profesor permanece en STAND BY. No declarar STABLE antes de auditoría, compilación y aceptación manual.

## Capturas reales en el próximo run
El workflow configura `SPUTNIK_CAPTURE_DIR=qt-previews` en las pruebas Qt principales. Los tests guardan capturas de widgets de prueba (no el perfil de Javier) y el artefacto Validacion las incluye. No se han ejecutado aún. Las imágenes conceptuales se entregan aparte; no son los PNG reales de GitHub.
