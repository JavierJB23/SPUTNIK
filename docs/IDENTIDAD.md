# Identidad oficial de SPUTNIK — FIX02

La imagen aportada es WebP, aunque el encargo menciona PNG. Se conserva exactamente el archivo recibido, sin reconversión: `sputnik/assets/SPUTNIK_LOGOTIPO_OFICIAL_REFERENCIA.webp`, 1752 × 897, SHA-256 `8677e3ea3a21b02a6b12b6ecd78563bdf19208f96b02ecc154355e1f08f796ff`.

- `sputnik-logo.png`: recorte RGB 940 × 759, caja original (145,72,1085,831); sin reescalado ni recoloración, conserva marca, texto, líneas y planeta.
- `sputnik-icon-paper.png`: recorte exacto de la derecha, 434 × 434, caja (1187,246,1621,680); sin estirar.
- `sputnik-icon.png`: mismo cuadrado con alfa exterior. Se conserva el interior y se elimina el papel exterior, con estimación de cobertura y descontaminación azul en una estrecha banda de borde (hasta dos píxeles). No se repinta el cohete, órbita, estrella, ventana ni estelas. La textura y pequeñas variaciones del original se mantienen. No se aumenta artificialmente la resolución.
- `sputnik-logo-dark.png`: recorte original sobre marco tinta para fondos oscuros; no se invierten colores ni se modifica la composición.
- `sputnik-logo.svg`, `sputnik-icon.svg`: SVG autocontenidos con el PNG correspondiente incrustado en base64, sin redibujar. **No son vectores editables ni escalables sin pérdida.** Se ha priorizado el PNG exacto a un trazado que altere la referencia. Ambos SVG se han renderizado con CairoSVG en local; carga Qt pendiente.
- `sputnik.ico`: siete PNG RGBA internos (16,24,32,48,64,128,256). Generados con Lanczos, sin fondos blancos. Cada resolución se decodificó y comprobó. A 16 px se pierde inevitablemente detalle de estrella/estela, no se rediseña el símbolo. Validación en Explorador y barra de tareas pendiente.
- `identity-preview.png`: lámina de recursos obtenidos. `docs/COMPARACION_IDENTIDAD.png`: referencia y recortes comparados. `docs/PREVISUALIZACION_CAMPUS.png`: representación aproximada de Inicio y navegación, **no captura Qt ni Windows**.

La aplicación usa el PNG oficial editorial en Inicio y el PNG transparente de la derecha en la barra lateral, con raster preparado a 2×; no duplica la marca con una segunda palabra СПУТНИК en la barra. El ICO se asigna a QApplication, ventana y PyInstaller; se fija AppUserModelID en Windows. La paleta técnica se mantiene, sin imponer los códigos hexadecimales a la imagen. Se conserva tipografía de lectura. El script `tools/create_identity.py` reproduce los recortes, el alfa y el ICO a partir de la referencia local. No requiere que Javier lo ejecute.

La imagen oficial y el recorte editorial se verificaron píxel a píxel respecto de la decodificación del WebP, y el icono con papel también. Los SVG contienen exactamente el PNG. Las comprobaciones no sustituyen inspección visual real del EXE. La referencia recibida está limitada por la resolución del original (no se dispone de vector fuente); si se requiere impresión gigante o vector editable, será necesario un original vectorial aprobado.
