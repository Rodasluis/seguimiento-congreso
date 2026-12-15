---
title: Diputados y senadores
---

```js
import {tablaDatos, tarjeta, pieFuente, cabecera, botonExportar, encabezadoTarjeta, info} from "./components/tarjeta.js";
import {segmentada, histograma} from "./components/graficos.js";
import {ordinal, categorica} from "./components/paleta.js";
import {entero} from "./components/formato.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const fichas = FileAttachment("data/congresistas.json").json();
const propuestas = FileAttachment("data/propuestas.json").json();
const mociones = FileAttachment("data/mociones.json").json();
const nominal = FileAttachment("data/votaciones.json").json();
const oscuro = Generators.dark();
```

```js
display(cabecera({
  titulo: "Diputados y senadores",
  texto: "Propuestas, mociones y votos de cada uno de los 130 diputados y 60 senadores.",
  corte: fichas.fecha_corte,
  enlaces: [
    {href: "./descargas/propuestas-legislativas-2026-2031.xlsx", texto: "Propuestas (Excel)", descarga: true},
    {href: "./descargas/mociones-2026-2031.xlsx", texto: "Mociones (Excel)", descarga: true}
  ]
}));
```

```js
html`<div class="aviso" role="note">${fichas.aviso.replace(/^No es un ranking:\s*/, "").replace(/^./, (l) => l.toUpperCase())}</div>`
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
```

<div class="filtros">

```js
const camara = view(Inputs.radio(new Map([["Ambas", "T"], ["Diputados", "D"], ["Senado", "S"]]), {label: "Cámara", value: "T"}));
```

```js
const bancada = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id])]), {label: "Bancada"}));
```

```js
const candidatos = lista.filter((d) => (camara === "T" || d.camara === camara) && (!bancada || d.bancada_id === bancada));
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
const MEDIDAS = c ? [
  ["Propuestas como autor principal", c.propuestas_como_autor_principal, "Rol «Autor principal» en el sistema de proposiciones."],
  ["Superaron la comisión", c.propuestas_principal_superaron_comision, "De las anteriores, las que están en las etapas 3, 4 o 5 al corte."],
  ["Propuestas como autor o coautor", c.propuestas_como_firmante, "Figura entre los autores, con cualquier rol."],
  ["Mociones firmadas", c.mociones_firmadas, "Firmas no retiradas en el portal de mociones."],
  ["Distintas de saludos", c.mociones_firmadas_no_saludo, "De las mociones firmadas, las de cualquier categoría distinta de Saludo."]
] : [];
c ? display(html`<section class="tarjeta ficha-persona">
  <div class="tarjeta-cab"><h2>${c.nombre}</h2>${info({
    definicion: html`<dl>${MEDIDAS.map(([e, , d]) => html`<dt>${e}</dt><dd>${d}</dd>`)}</dl>`,
    nota: "El número de propuestas o mociones depende también del cargo, de la presidencia de comisiones, de la agenda de la bancada y de otros factores que estos registros no recogen.",
    fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte})}</div>
  <p class="meta">${CARGO[c.camara]}${c.sexo === "F" ? "a" : ""} · ${c.bancada} · <a href=${enlaceFicha}>Enlace a esta ficha</a></p>
  <div class="cifras-claras">
    ${MEDIDAS.map(([e, v]) => html`<div><p class="cifra-etiqueta">${e}</p><p class="cifra-valor">${entero(v)}</p></div>`)}
  </div>
  <div class="pie">${pieFuente({fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte})}</div>
</section>`) : display(html`<p>No hay diputados ni senadores con esos filtros.</p>`)
```

```js
if (c) {
  const etapas = [...ETAPAS_P].map(([k, nombre]) => ({nombre: nombre.replace(/^\d\. /, ""), valor: susPropuestas.filter((d) => d.etapa === k).length}));
  const tonos = ordinal(etapas.length, oscuro);
  const partesEtapa = etapas.map((d, i) => ({...d, color: tonos[i]}));
  const CAT = categorica(oscuro);
  const cats = d3.rollups(susMociones, (v) => v.length, (d) => d.categoria).sort((a, b) => d3.descending(a[1], b[1]));
  const partesMoc = cats.map(([nombre, valor], i) => ({nombre, valor, color: CAT[i % 8]}));
  const companeros = fichas.datos.filter((d) => d.camara === c.camara);
  const quienes = c.camara === "D" ? "diputados" : "senadores";
  display(html`<div class="rejilla rejilla-2">
    ${tarjeta({
      id: "ficha-reparto", nombre: `reparto_${c.congresista_id}`,
      titulo: "Etapa de sus propuestas y tipo de sus mociones",
      subtitulo: html`<strong>${entero(susPropuestas.length)}</strong> propuestas como autor principal y <strong>${entero(susMociones.length)}</strong> mociones firmadas.`,
      grafico: html`<p class="definicion"><strong>Propuestas por etapa</strong></p>
        ${susPropuestas.length ? segmentada(partesEtapa, {unidad: "propuestas", ariaLabel: "Sus propuestas por etapa"}) : html`<p class="definicion">Sin propuestas como autor principal.</p>`}
        <p class="definicion" style="margin-top:0.6rem"><strong>Mociones por tipo</strong></p>
        ${susMociones.length ? segmentada(partesMoc, {unidad: "mociones", ariaLabel: "Sus mociones por tipo"}) : html`<p class="definicion">Sin mociones firmadas.</p>`}`,
      definicion: "Etapa al corte de cada propuesta en la que el sistema de proposiciones lo registra como autor principal, y categoría de cada moción que firmó sin retirar su firma.",
      filas: [...partesEtapa.map((d) => ({grupo: "Propuestas por etapa", categoria: d.nombre, cantidad: d.valor})), ...partesMoc.map((d) => ({grupo: "Mociones por tipo", categoria: d.nombre, cantidad: d.valor}))],
      fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte
    })}
    ${tarjeta({
      id: "ficha-distribucion", nombre: `distribucion_${c.camara}`,
      titulo: `Propuestas como autor principal entre los ${companeros.length} ${quienes}`,
      subtitulo: html`La columna resaltada es la de <strong>${c.nombre.split(",")[0]}</strong>: ${entero(c.propuestas_como_autor_principal)} propuestas.`,
      grafico: resize((width) => histograma(companeros.map((d) => d.propuestas_como_autor_principal), {oscuro, ancho: width, alto: 210, marca: c.propuestas_como_autor_principal,
        etiquetaX: "Propuestas como autor principal", unidad: quienes, ariaLabel: `Distribución de propuestas como autor principal entre los ${quienes}`})),
      definicion: `Distribución del número de propuestas en las que el sistema de proposiciones registra a cada uno de los ${companeros.length} ${quienes} con el rol «Autor principal».`,
      nota: "Muestra cómo se reparte la autoría en la cámara; la cantidad de propuestas no mide su calidad ni su importancia.",
      filas: d3.rollups(companeros, (v) => v.length, (d) => d.propuestas_como_autor_principal).sort((a, b) => a[0] - b[0]).map(([propuestas_como_autor_principal, n]) => ({propuestas_como_autor_principal, [quienes]: n})),
      fuente: base.indicadores.A1.fuente, url: base.indicadores.A1.url, corte: fichas.fecha_corte
    })}
  </div>`);

  const colsP = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "etapa_nombre", "estado_spley", "url_expediente"];
  const bP = botonExportar(susPropuestas, `propuestas_${c.congresista_id}_${propuestas.fecha_corte.slice(0, 10)}`, colsP);
  const colsM = ["codigo", "fecha_presentacion", "categoria", "sumilla", "etapa", "estado_portal", "url_portal"];
  const bM = botonExportar(susMociones, `mociones_${c.congresista_id}_${mociones.fecha_corte.slice(0, 10)}`, colsM);
  const corto = (t) => html`<span title=${t}>${t && t.length > 80 ? t.slice(0, 80) + "…" : t}</span>`;
  display(html`<div class="rejilla rejilla-2">
    <section class="tarjeta">
      <h3>Propuestas como autor principal (${susPropuestas.length})</h3>
      ${susPropuestas.length ? tablaDatos(susPropuestas, {columnas: colsP, filasVisibles: 10, formatos: {titulo: corto}}) : html`<p class="definicion">El sistema de proposiciones no lo registra como autor principal de ninguna propuesta hasta el corte.</p>`}
      <div class="pie">${pieFuente({fuente: base.indicadores.A1.fuente, corte: propuestas.fecha_corte, url: base.indicadores.A1.url})}<div class="acciones">${bP}</div></div>
    </section>
    <section class="tarjeta">
      <h3>Mociones firmadas (${susMociones.length})</h3>
      ${susMociones.length ? tablaDatos(susMociones, {columnas: colsM, filasVisibles: 10, formatos: {sumilla: corto}}) : html`<p class="definicion">No registra mociones firmadas hasta el corte.</p>`}
      <div class="pie">${pieFuente({fuente: base.indicadores.B1.fuente, corte: mociones.fecha_corte, url: base.indicadores.B1.url})}<div class="acciones">${bM}</div></div>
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
    const bV = botonExportar(susVotos, `votos_${c.congresista_id}_${C1.fecha_corte.slice(0, 10)}`, colsV);
    display(html`<section class="tarjeta">
      ${encabezadoTarjeta(`Voto en el Pleno (${susVotos.length} votaciones con acta)`, {
        definicion: "Comprende solo las actas que el portal de mociones adjunta a una moción; no es el total de votaciones del Pleno. Las licencias no cuentan como ausencias.",
        fuente: C1.fuente, corte: C1.fecha_corte, url: C1.url})}
      <p class="mensaje">Presente en <strong>${asis.presente} de ${asis.pasadas_de_lista}</strong> pasadas de lista (ausente en ${asis.ausente}, con licencia en ${asis.licencia}).
        Votó en <strong>${asis.votos_emitidos} de ${asis.votaciones - asis.preside}</strong> votaciones${asis.preside ? ` (presidió ${asis.preside})` : ""}.</p>
      ${tablaDatos(susVotos, {columnas: colsV, filasVisibles: 11})}
      <div class="pie">${pieFuente({fuente: C1.fuente, corte: C1.fecha_corte, url: C1.url, extra: html` · <a href="./votaciones">Todas las votaciones</a>`})}<div class="acciones">${bV}</div></div>
    </section>`);
  } else if (C1 && c.camara === "S") {
    display(html`<section class="tarjeta"><h3>Votaciones del Pleno</h3><p class="definicion">Hasta el corte, el portal de mociones no adjunta actas de votación del Senado.</p></section>`);
  }
}
```

## Todos los diputados y senadores

```js
const colsT = ["nombre", "camara_nombre", "bancada", "propuestas_como_autor_principal", "propuestas_principal_superaron_comision", "propuestas_como_firmante", "mociones_firmadas", "mociones_firmadas_no_saludo"];
const bT = botonExportar(candidatos, `diputados_senadores_${fichas.fecha_corte.slice(0, 10)}`, colsT, {...ETIQUETAS, camara_nombre: "Cámara"});
display(html`<section class="tarjeta">
  ${encabezadoTarjeta(`${entero(candidatos.length)} en orden alfabético`, {
    definicion: "Autor principal es el rol que registra el sistema de proposiciones; autor o coautor incluye cualquier rol; mociones firmadas excluye las firmas retiradas.",
    nota: "Según los filtros de cámara y bancada. Ordenar por una cantidad no produce una clasificación: las cifras cuentan registros y no miden calidad ni importancia.",
    fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte})}
  ${tablaDatos(candidatos, {columnas: colsT, filasVisibles: 15, formatos: {camara_nombre: (x) => x,
    nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}})}
  <div class="pie">${pieFuente({fuente: `${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}`, corte: fichas.fecha_corte})}<div class="acciones">${bT}</div></div>
</section>`);
```
