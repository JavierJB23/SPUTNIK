# Secuencia de interoperabilidad local y Windows

Todos los ejemplos sintéticos están en scope demo, no son material validado. La prueba real A1 oficial contiene solo planificación. En Biblioteca académica > Importar > Seleccionar paquetes, seguir esta secuencia (usar un perfil de prueba o copia previa):

| Archivo en examples/block02 | Resultado esperado |
|---|---|
| SPUTNIK_CURRICULO_A1_v1.1.sputnik | incorpora 155 entidades: 1 currículo, 1 nivel, 8 módulos, 32 lecciones, 64 objetivos, 32 tests previstos, 9 exámenes previstos, 8 anexos; 32 planificadas, 0 disponibles, 0 completadas |
| 01-leccion-tecnica | alta de 10 entidades demo; no cambia A1 |
| 02-ampliacion-ejercicios | añade 1 ejercicio, conserva los anteriores |
| 03-ampliacion-teoria | añade 1 bloque |
| 04-actualizacion-pregunta | revisión 2 de demo-q; test referencia aún revisión 1 |
| 05-actualizacion-seccion | revisión 2 de demo-sec |
| 06-recurso-valido | PNG válido, bytes guardados |
| 07-revision-superior | paquete demo-extra-ex r2 y entidad demo-ex2 r2 |
| 08-revision-obsoleta | rechazo tras 04 |
| 09-duplicado | sin cambios tras 01 |
| 10-conflicto | rechazo tras 01 |
| 11-dependencia-ausente | rechazo |
| 12-hash-incorrecto | rechazo estructural |
| 13-ruta-insegura | rechazo estructural |
| 14-editorial-incoherente | rechazo estructural |
| 15-capacidad-incompatible | rechazo estructural |
| 16-padre-ausente | rechazo de grafo tras 01 |

Seleccionar 01–07 simultáneamente en orden cualquiera: dependencias resueltas determinísticamente. Repetir el currículo: sin cambios. Seleccionar paquete válido e inválido juntos: lote completo rechazado. Cancelar previsualización: solo puede añadirse registro de cancelación, no contenido. Validar `.most` y DRAFT2 en Configuración > Herramientas técnicas, no importar. Filtrar Biblioteca por Curso/Demostración. Revisiones conserva antiguas. Copia manual, añadir material, restaurar: vuelve a estado anterior (copia del estado previo a restauración conservada). No marcar como publicados los fixtures.

Pruebas locales reales: 152 casos no gráficos en entrega (ver LOG_PYTEST), además importación oficial y lote demo ejecutados manualmente con API de repositorio, migración real desde el código FIX02. No hay prueba real de interfaz o EXE en este entorno. Se incluyen 24 casos Qt en el código (18 regresiones + 6 nuevos), obligatorios en GitHub. Se deben validar visualmente a escalas 100%, 125%, 150% y tamaños de ventana. Prueba independiente de Profesor pendiente de autorización tras auditoría; no producción masiva hasta BLOCK 04.
