---
title: Descargas
---

```js
import {fechaHora, fechaHoraCorta} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const indice = FileAttachment("descargas/indice.json").json();
```

```js
const bytes = Object.fromEntries(indice.map((d) => [d.archivo, d.bytes]));
const peso = (archivo) => (bytes[archivo] == null ? "no disponible en esta versión del sitio"
  : bytes[archivo] >= 1048576 ? `${(bytes[archivo] / 1048576).toFixed(1)} MB` : `${Math.round(bytes[archivo] / 1024)} KB`);
const corteP = fechaHora(base.resumen.fecha_corte_propuestas);
const corteM = fechaHora(base.resumen.fecha_corte_mociones);
```

<div class="cabecera">
  <h1>Descargar los datos</h1>
  <p>Las mismas cifras del tablero en tres archivos de Excel, listos para filtrar, cruzar o revisar. Se vuelven a generar en cada actualización a partir de los registros oficiales del Congreso.</p>
  <div class="chips"><span class="chip">Datos al ${fechaHoraCorta(base.resumen.fecha_corte_propuestas)}</span><span class="chip">Licencia CC BY 4.0</span></div>
</div>

<div class="descargas">
<section class="tarjeta">
  <h3>Propuestas legislativas 2026-2031</h3>
  <p><a class="boton" href="./descargas/propuestas-legislativas-2026-2031.xlsx" download>Descargar propuestas-legislativas-2026-2031.xlsx</a> <span class="corte">(${peso("propuestas-legislativas-2026-2031.xlsx")})</span></p>
  <p><strong>Hojas:</strong> Resumen por cámara y Congreso total · Por bancada · Por congresista (diputados y senadores) · Propuestas (una fila por propuesta) · Autores (una fila por propuesta y autor) · Leyes publicadas · Congresistas (padrón de diputados y senadores) · Estados · Diccionario.</p>
  <div class="pie"><p>Fuente: Sistema de Proposiciones Legislativas (SPLEY) y Archivo Digital de la Legislación (ADLP), Congreso de la República. Corte: ${corteP}.</p></div>
</section>
<section class="tarjeta">
  <h3>Mociones 2026-2031</h3>
  <p><a class="boton" href="./descargas/mociones-2026-2031.xlsx" download>Descargar mociones-2026-2031.xlsx</a> <span class="corte">(${peso("mociones-2026-2031.xlsx")})</span></p>
  <p><strong>Hojas:</strong> Resumen por categoría, etapa y estado · Control político (con sus votos y los votos que exige la norma) · Por bancada · Por congresista (diputados y senadores) · Mociones · Firmantes · Seguimientos · Votaciones y Votos del Pleno · Categorías · Estados · Umbrales · Diccionario.</p>
  <div class="pie"><p>Fuente: portal de mociones (SMOCIONES) y actas del Pleno adjuntas a las mociones, Congreso de la República. Corte: ${corteM}.</p></div>
</section>
<section class="tarjeta">
  <h3>Comparación con el Congreso 2021-2026</h3>
  <p><a class="boton" href="./descargas/comparacion-2021-2026.xlsx" download>Descargar comparacion-2021-2026.xlsx</a> <span class="corte">(${peso("comparacion-2021-2026.xlsx")})</span></p>
  <p><strong>Hojas:</strong> Resumen al mismo día del periodo · Serie diaria · Validación contra los informes oficiales · Propuestas, mociones y leyes del primer año 2021-2026 · Diccionario.</p>
  <div class="pie"><p>Fuente: SPLEY, portal de mociones y ADLP (periodo 2021-2026), Congreso de la República. Corte: ${corteP}.</p></div>
</section>
</div>

## Cómo están organizadas

- **Léeme** es la primera hoja de cada libro: fecha y hora del corte, fuentes oficiales con enlace, advertencias, cómo citar y licencia.
- **Hojas de datos.** Cada una es una tabla de Excel con filtros. Las fechas son fechas reales, los sí y no se escriben "Sí" y "No", y cada fila enlaza a su registro oficial.
- **Formato largo.** Los autores de cada propuesta, los firmantes de cada moción y los votos de cada acta van en hojas aparte, con una fila por persona. Así se pueden filtrar y cruzar sin separar textos.
- **Resúmenes con fórmulas.** Resumen, Por bancada y Por congresista usan CONTAR.SI.CONJUNTO (COUNTIFS) sobre las hojas de datos. Cualquier cifra se puede auditar filtrando la hoja de datos con los mismos criterios. El archivo guarda también el valor de cada fórmula, así que se ve igual en visores que no recalculan.
- **Diccionario** define cada columna de cada hoja. Las reglas de cálculo están en la página [Metodología](./metodologia).
- **Sin rankings.** Las hojas de diputados y senadores y las de bancadas van en orden alfabético o en el orden del catálogo de bancadas, nunca por volumen.

<p class="corte">Para generarlas en tu computadora, con datos actualizados: <code>uv run python -m pipeline bases</code> (descarga lo nuevo, recalcula y escribe los libros en <code>data/exportes/</code>). Licencia de los datos derivados: CC BY 4.0, citando el tablero y la fuente oficial (Congreso de la República).</p>
