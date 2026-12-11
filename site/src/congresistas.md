---
title: Diputados y senadores
---

```js
import {tablaDatos, tarjeta, pieFuente} from "./components/tarjeta.js";
import {segmentada, histograma} from "./components/graficos.js";
import {tinta, ordinal, categorica, textoSobre} from "./components/paleta.js";
import {entero, fecha, fechaHora, fechaHoraCorta} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const fichas = FileAttachment("data/congresistas.json").json();
const propuestas = FileAttachment("data/propuestas.json").json();
const mociones = FileAttachment("data/mociones.json").json();
const nominal = FileAttachment("data/votaciones.json").json();
const oscuro = Generators.dark();
```

<div class="cabecera">
  <h1>Diputados y senadores</h1>
  <p>La ficha de cada diputado y cada senador: las propuestas que presentó como autor principal, las mociones que firmó y, para los diputados, cómo votó en las actas disponibles.</p>
  <div class="chips"><span class="chip">Datos al ${fechaHoraCorta(fichas.fecha_corte)}</span><span class="chip">130 diputados y 60 senadores</span></div>
</div>

```js
html`<div class="aviso" role="note"><strong>No es un ranking.</strong> ${fichas.aviso.replace(/^No es un ranking:\s*/, "").replace(/^./, (l) => l.toUpperCase())} Presentar muchas o pocas propuestas o mociones depende también del cargo, la comisión que se preside, la agenda de la bancada y otros factores que estos registros no muestran.</div>`
```

```js
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const ORDEN_BANCADAS = [...base.bancadas].sort((a, b) => a.orden - b.orden);
const ETAPAS_P = new Map(base.indicadores.A2.datos.filter((d) => d.grupo === "T").map((d) => [d.etapa, d.etapa_nombre]));
const porIdP = new Map(propuestas.datos.map((d) => [d.propuesta_id, d]));
const porIdM = new Map(mociones.datos.map((d) => [d.codigo, d]));
const CAMARA = {D: "Diputados", S: "Senado"};
const CARGO = {D: "Diputado", S: "Senador"};
const lista = fichas.datos.map((d) => ({...d, camara_nombre: CAMARA[d.camara]}))
  .sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
const inicial = new URLSearchParams(location.search).get("id");
const colores = tinta(oscuro);
```

<div class="filtros">

```js
const camara = view(Inputs.select(new Map([["Ambas cámaras", null], ["Diputados", "D"], ["Senado", "S"]]), {label: "Cámara"}));
```

```js
const bancada = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id])]), {label: "Bancada"}));
```

```js
const candidatos = lista.filter((d) => (!camara || d.camara === camara) && (!bancada || d.bancada_id === bancada));
const elegido = view(Inputs.select(candidatos, {
  label: "Persona",
  format: (d) => `${d.nombre} (${CARGO[d.camara].toLowerCase()}, ${d.bancada})`,
  value: candidatos.find((d) => String(d.congresista_id) === inicial) ?? candidatos[0]
}));
```

</div>

```js
const c = elegido;
const susPropuestas = c ? c.propuestas_principal.map((id) => porIdP.get(id)).filter(Boolean)
  .map((d) => ({...d, etapa_nombre: ETAPAS_P.get(d.etapa)}))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion)) : [];
const susMociones = c ? c.mociones.map((id) => porIdM.get(id)).filter(Boolean)
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion)) : [];
const enlaceFicha = c ? `${location.origin}${location.pathname}?id=${c.congresista_id}` : "";
```

```js
c ? display(html`<section class="tarjeta ficha">
  <h2>${c.nombre}</h2>
  <p class="meta">${CARGO[c.camara]}${c.sexo === "F" ? "a" : ""} · Bancada: ${c.bancada} · <a href=${enlaceFicha}>Enlace a esta ficha</a></p>
  <div class="cifras-claras">
    ${[
      ["Propuestas como autor principal", c.propuestas_como_autor_principal, "SPLEY lo registra con el rol «Autor principal»."],
      ["De ellas, pasaron la comisión", c.propuestas_principal_superaron_comision, "Hoy están en las etapas 3, 4 o 5."],
      ["Propuestas como autor o coautor", c.propuestas_como_firmante, "Figura entre los autores, con cualquier rol."],
      ["Mociones firmadas", c.mociones_firmadas, "Firmas no retiradas (SMOCIONES)."],
      ["De ellas, no son saludos", c.mociones_firmadas_no_saludo, "Cualquier categoría distinta de Saludo."]
    ].map(([e, v, d]) => html`<div><p class="cifra-etiqueta">${e}</p><p class="cifra-valor">${entero(v)}</p><p class="definicion">${d}</p></div>`)}
  </div>
  <div class="pie">${pieFuente({fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte, ancla: "fichas"})}</div>
</section>`) : display(html`<p>No hay diputados ni senadores con esos filtros.</p>`)
```

```js
if (c) {
  const etapas = [...ETAPAS_P].map(([k, nombre]) => ({nombre: nombre.replace(/^\d\. /, ""), valor: susPropuestas.filter((d) => d.etapa === k).length}));
  const tonos = ordinal(etapas.length, oscuro);
  const partesEtapa = etapas.map((d, i) => ({...d, color: tonos[i], texto: textoSobre(tonos[i])}));
  const CAT = categorica(oscuro);
  const cats = d3.rollups(susMociones, (v) => v.length, (d) => d.categoria).sort((a, b) => d3.descending(a[1], b[1]));
  const partesMoc = cats.map(([nombre, valor], i) => ({nombre, valor, color: CAT[i % 8], texto: textoSobre(CAT[i % 8])}));
  const companeros = fichas.datos.filter((d) => d.camara === c.camara);
  const quienes = c.camara === "D" ? "diputados" : "senadores";
  display(html`<div class="rejilla rejilla-2">
    ${tarjeta({
      id: "ficha-reparto", ancla: "fichas", nombre: `reparto_${c.congresista_id}`,
      titulo: "¿En qué etapa están sus propuestas y qué mociones firmó?",
      subtitulo: html`<strong>${entero(susPropuestas.length)}</strong> propuestas como autor principal y <strong>${entero(susMociones.length)}</strong> mociones firmadas.`,
      explicacion: "La primera barra reparte sus propuestas según la etapa en que están hoy (de la presentación a la publicación). La segunda reparte sus mociones según el tipo. Pasa el cursor para ver cada cifra.",
      grafico: html`<p class="definicion"><strong>Propuestas por etapa</strong></p>
        ${susPropuestas.length ? segmentada(partesEtapa, {unidad: "propuestas", ariaLabel: "Sus propuestas por etapa"}) : html`<p class="definicion">Sin propuestas como autor principal.</p>`}
        <p class="definicion" style="margin-top:0.6rem"><strong>Mociones por tipo</strong></p>
        ${susMociones.length ? segmentada(partesMoc, {unidad: "mociones", ariaLabel: "Sus mociones por tipo"}) : html`<p class="definicion">Sin mociones firmadas.</p>`}`,
      definicion: "Etapa actual de cada propuesta en la que SPLEY lo registra como autor principal. Categoría de cada moción que firmó sin retirar su firma.",
      fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte, colores
    })}
    ${tarjeta({
      id: "ficha-distribucion", ancla: "fichas", nombre: `distribucion_${c.camara}`,
      titulo: `Propuestas como autor principal entre los ${companeros.length} ${quienes}`,
      subtitulo: html`La columna azul es la de <strong>${c.nombre.split(",")[0]}</strong>: ${entero(c.propuestas_como_autor_principal)} propuestas.`,
      explicacion: `Cada columna cuenta cuántos ${quienes} tienen esa cantidad de propuestas como autor principal. Sirve para ver cómo se reparte el total, no para ordenar a nadie: la cantidad no mide la calidad ni la importancia.`,
      grafico: resize((width) => histograma(companeros.map((d) => d.propuestas_como_autor_principal), {oscuro, ancho: width, alto: 210, marca: c.propuestas_como_autor_principal,
        etiquetaX: "Propuestas como autor principal", unidad: quienes, ariaLabel: `Distribución de propuestas como autor principal entre los ${quienes}`})),
      definicion: `Número de propuestas en las que SPLEY registra a cada uno de los ${companeros.length} ${quienes} con el rol «Autor principal».`,
      filas: d3.rollups(companeros, (v) => v.length, (d) => d.propuestas_como_autor_principal).sort((a, b) => a[0] - b[0]).map(([propuestas_como_autor_principal, n]) => ({propuestas_como_autor_principal, [quienes]: n})),
      fuente: base.indicadores.A1.fuente, url: base.indicadores.A1.url, corte: fichas.fecha_corte, colores
    })}
  </div>`);

  const colsP = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "etapa_nombre", "estado_spley", "url_expediente"];
  const bP = html`<button type="button">Datos CSV</button>`;
  bP.onclick = () => descargarCSV(susPropuestas, `propuestas_${c.congresista_id}_${propuestas.fecha_corte.slice(0, 10)}`, colsP, ETIQUETAS);
  const colsM = ["codigo", "fecha_presentacion", "categoria", "sumilla", "etapa", "estado_portal", "url_portal"];
  const bM = html`<button type="button">Datos CSV</button>`;
  bM.onclick = () => descargarCSV(susMociones, `mociones_${c.congresista_id}_${mociones.fecha_corte.slice(0, 10)}`, colsM, ETIQUETAS);
  const corto = (t) => html`<span title=${t}>${t && t.length > 80 ? t.slice(0, 80) + "…" : t}</span>`;
  display(html`<div class="rejilla rejilla-2">
    <section class="tarjeta">
      <h3>Sus propuestas como autor principal (${susPropuestas.length})</h3>
      ${susPropuestas.length ? tablaDatos(susPropuestas, {columnas: colsP, filasVisibles: 10, formatos: {titulo: corto}}) : html`<p class="definicion">SPLEY no lo registra como autor principal de ninguna propuesta hasta el corte.</p>`}
      <div class="pie">${pieFuente({fuente: base.indicadores.A1.fuente, corte: propuestas.fecha_corte, url: base.indicadores.A1.url})}<div class="acciones">${susPropuestas.length ? bP : ""}</div></div>
    </section>
    <section class="tarjeta">
      <h3>Mociones que firmó (${susMociones.length})</h3>
      ${susMociones.length ? tablaDatos(susMociones, {columnas: colsM, filasVisibles: 10, formatos: {sumilla: corto}}) : html`<p class="definicion">No firmó mociones hasta el corte.</p>`}
      <div class="pie">${pieFuente({fuente: base.indicadores.B1.fuente, corte: mociones.fecha_corte, url: base.indicadores.B1.url})}<div class="acciones">${susMociones.length ? bM : ""}</div></div>
    </section>
  </div>`);

  const C1 = base.indicadores.C1, C2 = base.indicadores.C2;
  const asis = C2?.datos.find((d) => d.congresista_id === c.congresista_id);
  if (C1 && asis) {
    const vot = new Map(C1.datos.map((v) => [v.votacion_id, v]));
    const susVotos = nominal.votos.filter((d) => d.congresista_id === c.congresista_id && vot.has(d.votacion_id))
      .map((d) => ({...vot.get(d.votacion_id), significado: d.significado, bancada_acta: d.bancada_acta}))
      .sort((a, b) => d3.ascending(`${a.fecha} ${a.hora}`, `${b.fecha} ${b.hora}`));
    const colsV = ["fecha", "hora", "tipo_asunto", "mociones", "significado", "bancada_acta", "url_pdf"];
    const bV = html`<button type="button">Datos CSV</button>`;
    bV.onclick = () => descargarCSV(susVotos, `votos_${c.congresista_id}_${C1.fecha_corte.slice(0, 10)}`, colsV, ETIQUETAS);
    display(html`<section class="tarjeta">
      <h3>Sus votos en el Pleno (${susVotos.length} votaciones con acta)</h3>
      <p class="mensaje">Presente en <strong>${asis.presente} de ${asis.pasadas_de_lista}</strong> pasadas de lista (ausente en ${asis.ausente}, con licencia en ${asis.licencia}).
        Votó en <strong>${asis.votos_emitidos} de ${asis.votaciones - asis.preside}</strong> votaciones${asis.preside ? ` (presidió ${asis.preside})` : ""}.</p>
      <p class="definicion">Solo cubre las actas que el portal de mociones adjunta a una moción; no es el total de votaciones del Pleno.</p>
      ${tablaDatos(susVotos, {columnas: colsV, filasVisibles: 11})}
      <div class="pie">${pieFuente({fuente: C1.fuente, corte: C1.fecha_corte, ancla: "C2", extra: html` · <a href="./votaciones">Ver todas las votaciones</a>`})}<div class="acciones">${bV}</div></div>
    </section>`);
  } else if (C1 && c.camara === "S") {
    display(html`<section class="tarjeta"><h3>Votaciones del Pleno</h3><p class="definicion">Hasta el corte, el portal de mociones no adjunta actas de votación del Senado.</p></section>`);
  }
}
```

## Todos los diputados y senadores

<p class="bajada">En orden alfabético. Puedes ordenar por cualquier columna, pero ordenar por cantidad <strong>no es un ranking</strong>: cuenta registros, no mide calidad ni importancia. <em>Autor principal</em> es el rol que registra SPLEY; <em>autor o coautor</em> incluye cualquier rol; <em>mociones firmadas</em> excluye las firmas retiradas.</p>

```js
const colsT = ["nombre", "camara_nombre", "bancada", "propuestas_como_autor_principal", "propuestas_principal_superaron_comision", "propuestas_como_firmante", "mociones_firmadas", "mociones_firmadas_no_saludo"];
const bT = html`<button type="button">Datos CSV</button>`;
bT.onclick = () => descargarCSV(candidatos, `diputados_senadores_${fichas.fecha_corte.slice(0, 10)}`, colsT, {...ETIQUETAS, camara_nombre: "Cámara"});
display(html`<section class="tarjeta">
  ${tablaDatos(candidatos, {columnas: colsT, filasVisibles: 15, formatos: {camara_nombre: (x) => x,
    nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}})}
  <div class="pie">${pieFuente({fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte, ancla: "fichas"})}<div class="acciones">${bT}</div></div>
</section>`);
```
