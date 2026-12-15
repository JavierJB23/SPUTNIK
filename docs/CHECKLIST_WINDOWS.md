# SPUTNIK v0.1 — BLOCK 01 — FIX02 · aceptación Windows
Marcar OK / FALLO / NO PROBADO. No manipular la DB real para pruebas. Antes de probar actualización, cerrar EXE y copiar ambas carpetas de datos si existen.

1. GitHub Actions reconoce workflow SPUTNIK Windows — BLOCK 01 FIX02.
2. Tests no gráficos y Qt obligatorios pasan; conservar log.
3. PyInstaller crea SPUTNIK.exe y smoke test en verde.
4. Artefacto SPUTNIK-v0.1-BLOCK01-FIX02-Windows descargable; EXE abre sin Python.
5. Identidad СПУТНИК, icono cohete, nombre Windows, paleta y título correctos.
6. Logo editorial oficial igual a la referencia, no variante FIX01; verificar icono y transparencia en tamaños pequeños.
7. Inicio de instalación nueva: 0 lecciones, 0 consultas, 0 completadas, 0 sesiones.
8. Mi curso muestra niveles A1–C2 pendientes, sin módulos nuevos inventados.
9. Seleccionar nivel vacío muestra mensaje útil, sin crash ni consulta ficticia.
10. Exactamente TEORÍA / EJERCICIOS / TEST, en orden; sin soluciones o notas ficticias.
11. Navegación Inicio, Mi curso, Área técnica y Configuración; redimensionado 900x600 y escala Windows habitual/125/150%.
12. Área técnica muestra Ё/ё, Москва́ y tabla legible; no altera progreso.
13. Validar valid-demo.sputnik: válido estructuralmente, fixture, no importado.
14. Validar invalid-editorial.sputnik: rechazado. Otros negativos del ZIP fuente también rechazados.
15. Validar valid-demo.most de BUILD01: válido legado técnico, no importado.
16. Cancelar selección de archivo deja estado y datos intactos.
17. Configuración abre `%LOCALAPPDATA%\SPUTNIK` y muestra versión FIX02.
18. Reinicio y cambio de ubicación del EXE conservan datos; funciona sin red.
19. Si existe un perfil MOST de BUILD01, cerrar todo y respaldar; comprobar copia a SPUTNIK, origen intacto, consultas históricas conservadas y aviso de legado. Si no existe, marcar NO PROBADO.
20. Si hay perfil migrado, reiniciar y comprobar que no se repite copia ni sobrescribe cambios nuevos. No volver a ejecutar MOST para trabajar.
21. Caso coexistencia independiente: solo en entorno de prueba o respaldo controlado, verificar mensaje de conflicto y ausencia de cambios; no crear conflicto en datos reales solo para este test. Si no se prueba manualmente, indicar NO PROBADO (hay pruebas automatizadas).
22. Sin falsas funciones académicas activas ni importador de BLOCK 02. Si hay perfil histórico, 17 entradas son índice provisional, no currículo definitivo.

23. Comparar Inicio y barra lateral con la referencia y la representación: no duplicar marca, no cortar subtítulo, conservar órbita y estela.
24. Verificar icono del EXE en Explorador, ventana y barra de tareas; comparar con icon-inspection.png del artefacto.
25. Confirmar texto «Pendiente de incorporar el currículo académico de Sputnik» en instalación nueva y ausencia de 32 lecciones codificadas.
26. Si existe perfil FIX01, respaldar y actualizar solo EXE: comprobar configuración, últimas consultas y revisiones. Si no existe, marcar NO PROBADO.
27. Comprobar Inicio y las otras tres secciones a 780×520 y escalas 100%, 125%, 150%; si hay desbordamientos o recortes, adjuntar captura.

Resultado: __/27 OK, __ fallos, __ no probados. Adjuntar capturas y log de CI si procede. Solo Javier declara STABLE.
