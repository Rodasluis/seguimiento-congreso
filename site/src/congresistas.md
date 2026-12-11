---
title: Por congresista
---

# Ficha por congresista

```js
import {tablaDatos} from "./components/tarjeta.js";
import {entero, fecha, fechaHora} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const fichas = FileAttachment("data/congresistas.json").json();
const propuestas = FileAttachment("data/propuestas.json").json();
const mociones = FileAttachment("data/mociones.json").json();
const nominal = FileAttachment("data/votaciones.json").json();
```

```js
html`<div class="aviso" role="note"><strong>No es un ranking.</strong> ${fichas.aviso} Presentar muchas o pocas propuestas o mociones depende también del cargo, la comisión que se preside, la agenda de la bancada y otros factores que estos registros no muestran.</div>`
```

```js
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const ORDEN_BANCADAS = [...base.bancadas].sort((a, b) => a.orden - b.orden);
const ETAPAS_P = new Map(base.indicadores.A2.datos.filter((d) => d.grupo === "T").map((d) => [d.etapa, d.etapa_nombre]));
const porIdP = new Map(propuestas.datos.map((d) => [d.propuesta_id, d]));
const porIdM = new Map(mociones.datos.map((d) => [d.codigo, d]));
const CAMARA = {D: "Diputados", S: "Senado"};
const lista = fichas.datos.map((d) => ({...d, camara_nombre: CAMARA[d.camara]}))
  .sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
const inicial = new URLSearchParams(location.search).get("id");
```

<div class="filtros">

```js
const camara = view(Inputs.select(new Map([["Ambas cámaras", null], ["Diputados", "D"], ["Senado", "S"]]), {label: "Cámara"}));
```

```js
const bancada = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id])]), {label: "Bancada"}));
```

</div>

```js
const candidatos = lista.filter((d) => (!camara || d.camara === camara) && (!bancada || d.bancada_id === bancada));
const elegido = view(Inputs.select(candidatos, {
  label: "Congresista",
  format: (d) => `${d.nombre} (${d.camara_nombre}, ${d.bancada})`,
  value: candidatos.find((d) => String(d.congresista_id) === inicial) ?? candidatos[0]
}));
```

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
c ? html`<section class="tarjeta ficha">
  <h2>${c.nombre}</h2>
  <p class="meta">${c.camara_nombre} · Bancada: ${c.bancada} · <a href=${enlaceFicha}>Enlace a esta ficha</a></p>
  <div class="cifras">
    ${[
      ["Propuestas como autor principal", c.propuestas_como_autor_principal, "Propuestas en las que SPLEY registra a este congresista con el rol «Autor principal»."],
      ["De ellas, superaron la comisión", c.propuestas_principal_superaron_comision, "Propuestas como autor principal que hoy están en las etapas 3, 4 o 5."],
      ["Propuestas como autor o coautor", c.propuestas_como_firmante, "Propuestas en las que figura entre los autores, con cualquier rol."],
      ["Mociones firmadas", c.mociones_firmadas, "Mociones que firmó sin retirar su firma (SMOCIONES)."],
      ["De ellas, no son de saludo", c.mociones_firmadas_no_saludo, "Mociones firmadas de cualquier categoría distinta de Saludo."]
    ].map(([e, v, d]) => html`<div><p class="cifra-etiqueta">${e}</p><p class="cifra-valor">${entero(v)}</p><p class="definicion">${d}</p></div>`)}
  </div>
  <div class="pie"><p>Fuentes: ${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}. Corte: ${fechaHora(fichas.fecha_corte)}. <a href="./metodologia#fichas">¿Cómo se calcula?</a></p></div>
</section>` : html`<p>No hay congresistas con esos filtros.</p>`
```

```js
if (c) {
  const colsP = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "etapa_nombre", "estado_spley", "url_expediente"];
  const bP = html`<button type="button" class="boton">Descargar (CSV)</button>`;
  bP.onclick = () => descargarCSV(susPropuestas, `propuestas_${c.congresista_id}_${propuestas.fecha_corte.slice(0, 10)}`, colsP, ETIQUETAS);
  display(html`<section class="tarjeta">
    <h3>Propuestas como autor principal (${susPropuestas.length})</h3>
    ${susPropuestas.length ? tablaDatos(susPropuestas, {columnas: colsP, filasVisibles: 10}) : html`<p class="definicion">SPLEY no lo registra como autor principal de ninguna propuesta hasta el corte.</p>`}
    <div class="pie"><p>Fuente: ${base.indicadores.A1.fuente}. Corte: ${fechaHora(propuestas.fecha_corte)}. <a href=${base.indicadores.A1.url} target="_blank" rel="noopener">Registro oficial</a></p><div class="acciones">${susPropuestas.length ? bP : ""}</div></div>
  </section>`);
  const colsM = ["codigo", "fecha_presentacion", "categoria", "sumilla", "etapa", "estado_portal", "url_portal"];
  const bM = html`<button type="button" class="boton">Descargar (CSV)</button>`;
  bM.onclick = () => descargarCSV(susMociones, `mociones_${c.congresista_id}_${mociones.fecha_corte.slice(0, 10)}`, colsM, ETIQUETAS);
  display(html`<section class="tarjeta">
    <h3>Mociones firmadas (${susMociones.length})</h3>
    ${susMociones.length ? tablaDatos(susMociones, {columnas: colsM, filasVisibles: 10, formatos: {sumilla: (t) => html`<span title=${t}>${t && t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}}) : html`<p class="definicion">No firmó mociones hasta el corte.</p>`}
    <div class="pie"><p>Fuente: ${base.indicadores.B1.fuente}. Corte: ${fechaHora(mociones.fecha_corte)}. <a href=${base.indicadores.B1.url} target="_blank" rel="noopener">Registro oficial</a></p><div class="acciones">${susMociones.length ? bM : ""}</div></div>
  </section>`);
  const C1 = base.indicadores.C1, C2 = base.indicadores.C2;
  const asis = C2?.datos.find((d) => d.congresista_id === c.congresista_id);
  if (C1 && asis) {
    const vot = new Map(C1.datos.map((v) => [v.votacion_id, v]));
    const susVotos = nominal.votos.filter((d) => d.congresista_id === c.congresista_id && vot.has(d.votacion_id))
      .map((d) => ({...vot.get(d.votacion_id), significado: d.significado, bancada_acta: d.bancada_acta}))
      .sort((a, b) => d3.ascending(`${a.fecha} ${a.hora}`, `${b.fecha} ${b.hora}`));
    const colsV = ["fecha", "hora", "tipo_asunto", "mociones", "significado", "bancada_acta", "url_pdf"];
    const bV = html`<button type="button" class="boton">Descargar (CSV)</button>`;
    bV.onclick = () => descargarCSV(susVotos, `votos_${c.congresista_id}_${C1.fecha_corte.slice(0, 10)}`, colsV, ETIQUETAS);
    display(html`<section class="tarjeta">
      <h3>Votaciones del Pleno con acta nominal (${susVotos.length})</h3>
      <p class="definicion">Asistencia en ${asis.pasadas_de_lista} pasadas de lista con acta: presente en ${asis.presente}, ausente en ${asis.ausente}, con licencia en ${asis.licencia}.
        Votó (a favor, en contra o abstención) en ${asis.votos_emitidos} de ${asis.votaciones - asis.preside} votaciones${asis.preside ? ` (presidió ${asis.preside})` : ""}.
        Solo cubre las actas que el portal de mociones adjunta a una moción; no es el total de votaciones del Pleno.</p>
      ${tablaDatos(susVotos, {columnas: colsV, filasVisibles: 11})}
      <div class="pie"><p>Fuente: ${C1.fuente}. Corte: ${fechaHora(C1.fecha_corte)}. <a href="./votaciones">Ver todas las votaciones</a> · <a href="./metodologia#C2">¿Cómo se calcula?</a></p><div class="acciones">${bV}</div></div>
    </section>`);
  } else if (C1 && c.camara === "S") {
    display(html`<section class="tarjeta"><h3>Votaciones del Pleno</h3><p class="definicion">Hasta el corte, el portal de mociones no adjunta actas nominales de votación del Senado.</p></section>`);
  }
}
```

## Todos los congresistas

<p class="definicion">Tabla en orden alfabético. Puedes ordenarla por cualquier columna, pero el orden por cantidad <strong>no es un ranking</strong>: cuenta registros, no mide calidad ni importancia. Definiciones: <em>autor principal</em> es el rol que registra SPLEY; <em>autor o coautor</em> incluye cualquier rol en la lista de autores; <em>mociones firmadas</em> excluye las firmas retiradas.</p>

```js
const colsT = ["nombre", "camara_nombre", "bancada", "propuestas_como_autor_principal", "propuestas_principal_superaron_comision", "propuestas_como_firmante", "mociones_firmadas", "mociones_firmadas_no_saludo"];
const bT = html`<button type="button" class="boton">Descargar tabla (CSV)</button>`;
bT.onclick = () => descargarCSV(candidatos, `congresistas_${fichas.fecha_corte.slice(0, 10)}`, colsT, {...ETIQUETAS, camara_nombre: "Cámara"});
display(html`<section class="tarjeta">
  ${tablaDatos(candidatos, {columnas: colsT, filasVisibles: 15, formatos: {camara_nombre: (x) => x}})}
  <div class="pie"><p>Fuentes: ${base.indicadores.A1.fuente}; ${base.indicadores.B1.fuente}. Corte: ${fechaHora(fichas.fecha_corte)}. <a href="./metodologia#fichas">¿Cómo se calcula?</a></p><div class="acciones">${bT}</div></div>
</section>`);
```
