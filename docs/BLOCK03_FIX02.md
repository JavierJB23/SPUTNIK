# SPUTNIK v0.1 — BLOCK 03 — FIX02

Estado: candidato, pendiente de Windows y aprobación de Javier y Planteamiento. No es STABLE.

## Origen verificado

Rama main, commit de la ejecución 8: cd3f666b98420bfae5e7f827778ffafcad5faa46.
Los 145 archivos del ZIP FIX01 adjunto coincidieron con los hashes de blobs del árbol remoto. El repositorio contenía, además, docs/COMPATIBILIDAD_FIX01.txt y docs/PREVISUALIZACION_CAMPUS.png; se descargaron y verificaron por hash de blob. La base real son 147 archivos. Se preservan ambos documentos sin cambios y no se incluyen en el incremental.

## Diagnóstico

Run Windows 8 (50614296980), Automated tests: 296 passed, 2 failed. Casos test_reader_layout_responsive[True-True-510-335] y [True-False-510-335]. Ancho mínimo y real: 513 px frente al límite de 510; área de 293/497 px respectivamente. No es un fallo de PyInstaller, ni una regresión académica. La prueba anterior de BUILD01 dejó de fallar; las nuevas pruebas bajo presión descubrieron un mínimo residual de la misma familia. Los grupos interiores eran QHBoxLayout: incluso si AdaptiveRow separaba los grupos, cada grupo sumaba las métricas mínimas de sus controles, espacios y márgenes. Con 16 px de márgenes exteriores, un mínimo interno de 497 obliga a un lector de 513.

La captura no identifica por sí sola cuál de los grupos impuso exactamente ese mínimo en Windows. La reproducción sintética Linux demuestra el mecanismo: 4 controles de 120, 120, 121 y 121 px + 3 separaciones de 5 + márgenes de 16 = 513 px. El área del lector da 293 px con índice y 497 px sin él, como en la captura. No se afirma que esas sean las métricas nativas Windows. El contador de búsqueda y el grupo de navegación también podían ejercer presión.

## Solución

ControlFlow es un layout horizontal adaptable dentro de cada grupo. Calcula el ancho de cada control con su mínimo y sizeHint efectivos, permite que el grupo tenga como mínimo horizontal su elemento más ancho, distribuye los controles en filas cuando no caben y prefiere dos pares equilibrados si cuatro controles necesitan dos filas. El mismo cálculo reserva la altura (heightForWidth) y asigna las geometrías; no usa un ancho máximo artificial, textos elididos, fuentes reducidas, botones ocultos ni relajaciones de pruebas. Los controles que ya se expandían (posición y entrada de búsqueda) reciben el espacio sobrante. AdaptiveRow mantiene la organización semántica y las barras recuperan la disposición de escritorio al ampliar el visor. No se alteran navegación, índices, datos, lógica de búsqueda, exportación, currículo, contrato, migraciones o recursos visuales.

## Validación

Se mantienen todos los criterios existentes, incluyendo ancho <= 510, área >= 220, geometrías completas, visibilidad, interacción y ausencia de scroll horizontal del visor. Las tres aserciones relativas al nombre del producto/artefactos se actualizan exclusivamente por cambio de versión.

Se añaden seis casos test_reader_layout_inner_group_pressure: herramientas, resultados y ambos, con índice abierto y cerrado, contador de 153000 coincidencias, ancho 510/1080, alternancia de tamaños, mínimos de controles, ausencia de intersecciones, persistencia de estado y navegación por coincidencias. FIX01 falla los seis casos; los del grupo de herramientas reproducen 513 px exactos. La nueva prueba entra en la selección de escalados del workflow por el prefijo reader_layout. Los resultados ejecutados de la entrega se consignan en el informe externo de validación.

## Windows

El workflow continúa con workflow_dispatch, PySide6 y Qt obligatorios, pruebas principales, escalados 125/150 %, PyInstaller, smoke test, icono, SHA-256 y separación estricta del EXE y material de validación. Solo cambia el identificador de versión. Seguir README y docs/CHECKLIST_WINDOWS_BLOCK03.md. En caso de fallo nuevo, enviar el log exacto; no se debe declarar STABLE hasta superar la ejecución real y el examen manual del visor, índice, marcadores, apuntes, Word y conservación del perfil. Sin BLOCK 04.
