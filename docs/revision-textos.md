# Revisión manual de textos extraídos (Fase 2)

Fecha: 11/12/2026.

Revisión manual de 20 documentos elegidos al azar con semilla fija: 9 extraídos con OCR (incluido el de menor proporción en el léxico), 1 mixto, 7 mociones con capa de texto y 3 leyes. Para cada uno se comparó a la vista la mitad superior de la página 2 del PDF con el texto extraído de esa página.

**Resultado:** cuerpo correcto en 20 de 20; 6 con ruido en membrete o firmas; 3 con errores menores de caracteres.

El cuerpo del texto es fiel al PDF en los 20 documentos. Los errores se concentran en el OCR: membretes con escudos y logos, firmas manuscritas y algunos símbolos (° leído como % o *). Por eso los textos con OCR llevan un aviso y ante cualquier duda prevalece el PDF oficial.

| Documento | Tipo | Método | Página | Resultado | Observación |
|---|---|---|---|---|---|
| 00808-2026-2031-CD | Moción | OCR | 2 | Coincide, con errores menores | Cuerpo correcto; el OCR leyó «271°-A» como «271%-A». |
| 00755-2026-2031-CD | Moción | OCR | 2 | Coincide, con ruido en el membrete | Cuerpo correcto; el membrete con escudo y logos produce texto sin sentido al inicio de la página. |
| 00155-2026-2031-CD | Moción | OCR | 2 | Coincide, con ruido en el membrete | Cuerpo correcto, cifras y montos incluidos; caracteres sueltos del logo al inicio. |
| 00065-2026-2031-S | Moción | OCR | 2 | Coincide, con ruido en el membrete | Cuerpo correcto; caracteres sueltos del escudo al inicio. |
| 00031-2026-2031-S | Moción | OCR | 2 | Coincide, con ruido en el membrete | Cuerpo y porcentajes correctos; el nombre del senador en el membrete se lee incompleto. |
| 01070-2026-2031-CD | Moción | OCR | 2 | Coincide, con errores menores | Cuerpo y montos correctos; «N.°» leído como «N.*» y caracteres sueltos del membrete. |
| 00410-2026-2031-CD | Moción | OCR | 2 | Coincide, con ruido en el membrete | Cuerpo correcto; texto sin sentido del escudo al inicio. |
| 00057-2026-2031-CD | Moción | OCR | 2 | Coincide, con errores menores | Cuerpo correcto; en el lema del membrete se pierden espacios («Esperanzay elFortalecimiento»). |
| 00154-2026-2031-S | Moción | OCR | 2 | Coincide en el texto; firmas ilegibles | Parte resolutiva correcta; el bloque de firmas manuscritas produce texto sin sentido y los nombres de los firmantes se leen solo en parte. |
| 00445-2026-2031-CD | Moción | Texto y OCR | 2 | Coincide | Página con capa de texto dentro de un documento mixto; texto idéntico. |
| 00291-2026-2031-S | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto idéntico. |
| 00234-2026-2031-S | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto idéntico, negritas conservadas. |
| 00444-2026-2031-CD | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto y porcentajes idénticos. |
| 00671-2026-2031-CD | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto idéntico. |
| 00937-2026-2031-CD | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto idéntico. |
| 01393-2026-2031-CD | Moción | Texto del PDF | 2 | Coincide | Capa de texto; texto idéntico. |
| 00362-2026-2031-CD | Moción | Texto del PDF | 2 | Coincide | Capa de texto; montos y códigos idénticos. |
| ley-32744 | Ley | Texto del PDF | 2 | Coincide | El Peruano a dos columnas: el orden de lectura (columna izquierda y luego derecha) es correcto. |
| ley-32743 | Ley | Texto del PDF | 2 | Coincide | El Peruano a dos columnas: orden de lectura correcto, numerales conservados. |
| ley-32746 | Ley | Texto del PDF | 2 | Coincide | El Peruano a dos columnas: orden de lectura correcto, firmas impresas incluidas. |

Las hojas de comparación (imagen del PDF junto al texto) se generaron en una carpeta temporal y no se versionan: se pueden regenerar con la misma semilla (2026) a partir de `data/gold/textos.json`.
