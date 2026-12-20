# BLOCK 03 FIX03 — presentación académica

Base: FIX02, main `fcc8ecb254ef594e0ab790e67cac6eea6189f58c`. No es STABLE.

- La presentación de RC1 ahora separa contenido de estudio y bibliografía. No se altera ni el contrato, ni el original importado, ni las revisiones registradas. Identidad de fuentes estructuradas: ID y revisión visible. Se agrupan citas literales equivalentes y contextos; las citas no asociables permanecen consultables. Enlaces externos HTTP(S) explícitos.
- El índice concluye con Bibliografía. No es una entidad curricular ni destino persistente de estudio. Las referencias y metadatos técnicos no se buscan por defecto. Se conservan diferencias de grafía, acento, traducción y fonética.
- El visor y Word comparten la proyección semántica. Los objetivos vinculados idénticos no se repiten; la información distinta sí se conserva. Jerarquía de títulos, reglas, notas y ejemplos; tablas editables y recursos con créditos/licencias diferenciados de la bibliografía.
- La bibliografía no se selecciona por defecto en Word; si se elige, el integrado termina con ella y el modo separado genera un documento propio. El resto de categorías y los datos personales mantienen su funcionamiento.
- Se actualizan las expectativas de tres pruebas afectadas por el cambio explícito de comportamiento (último nodo del índice, bibliografía optativa, exclusión de URLs bibliográficas en búsqueda). No se relajan las exigencias de adaptación ni las pruebas de integridad, importación o persistencia.

## Auditoría del piloto real

El paquete de Profesor se conserva externo al repositorio público, sin incorporar su contenido a fixtures ni modificar sus bytes. El comando reproducible, con el original, es:

```
python -m tools.validate_pilot005 --package RUTA_AL_PILOTO.sputnik --output RUTA_SALIDA
```

La auditoría local verifica importación real, búsqueda, fuentes, duplicaciones, tablas, imagen, posición/progreso, currículo, Word integrado con y sin bibliografía, Word separado y capturas. Las regresiones sintéticas de presentación y adaptación sí se ejecutan en CI.

## Validación Windows (pendiente para FIX03)

1. Compilar por workflow_dispatch; verificar integridad curricular, pruebas, escalados, smoke test, icono, SHA-256 y ambos artefactos.
2. Cerrar el EXE anterior, realizar copia del perfil y sustituirlo. Comprobar lección ya importada y continuidad de datos; no es necesario reimportar.
3. Abrir la lección piloto: objetivos una vez, teoría sin bibliografía intercalada; revisar ejemplos acentuados, tablas, imagen, títulos del índice, marcadores y apuntes. Buscar Привет, нос, сон y ёлка. Abrir Bibliografía al final, comprobar enlaces y volver al estudio.
4. Exportar integrado sin y con bibliografía (selección expresa), y separado; editar una tabla en Word y revisar los caracteres cirílicos.
5. Validar ventana pequeña y escalados 125 % / 150 %. Revisar navegación Inicio/Volver y recuperación de posición.
6. Remitir resultados a Planteamiento. Javier y Planteamiento deciden STABLE; no iniciar BLOCK 04.
