---
title: Votaciones
---

# Votaciones del Pleno

<p class="entrada">Cómo votó cada bancada y quién estuvo presente, según las actas nominales de asistencia y votación que el portal de mociones adjunta a las mociones votadas en el Pleno. Cada acta enlaza a su PDF oficial.</p>

```js
import {tarjeta, cifra, tablaDatos} from "./components/tarjeta.js";
import {barrasH, votosApilados, coloresVoto, OPCIONES_VOTO, fijar} from "./components/graficos.js";
import {tinta, bancadas as escalaBancadas} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const nominal = FileAttachment("data/votaciones.json").json();
const oscuro = Generators.dark();
```

```js
const I = base.indicadores;
const C1 = I.C1, C2 = I.C2, C3 = I.C3;
const hayDatos = Boolean(C1 && C1.datos.length);
const colores = tinta(oscuro);
const B = escalaBancadas(base.bancadas, oscuro);
const fechaCortaTxt = (iso) => fecha(iso).slice(0, 5);
const etiquetaVot = (d) => `${fechaCortaTxt(d.fecha)} ${d.hora} · ${d.tipo_asunto.replace(" de una moción", "")} · M. ${d.mociones.map((m) => +m.slice(0, 5)).join(", ")}`;
const itemsVoto = OPCIONES_VOTO.map((o) => ({etiqueta: o.etiqueta, color: coloresVoto(oscuro)[o.clave]}));
```

```js
if (!hayDatos) display(html`<div class="aviso" role="note">Aún no hay actas de votación procesadas. Esta sección se llena con la Fase 3 del pipeline (<code>uv run python -m pipeline votaciones</code>).</div>`);
```

```js
if (hayDatos) display(html`<div class="aviso" role="note"><strong>Alcance.</strong> ${C1.notas[0]}</div>`);
```

```js
const r = C1?.resumen;
const rev = base.revision_votos;
if (hayDatos) display(html`<div class="cifras">
  ${cifra({etiqueta: "Votaciones con acta nominal", valor: entero(r.votaciones), detalle: `Cámara de Diputados; sesiones del ${r.fechas.map(fecha).join(", ")}`,
    definicion: C1.definicion, fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"})}
  ${cifra({etiqueta: "Pasadas de lista con acta", valor: entero(r.pasadas_de_lista), detalle: `${entero(r.actas_pdf)} PDF distintos (un mismo PDF se adjunta a varias mociones acumuladas)`,
    definicion: C2.definicion, fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, ancla: "C2"})}
  ${cifra({etiqueta: "Actas que cuadran con sus cuadros impresos", valor: `${entero(r.votaciones + r.pasadas_de_lista)} de ${entero(r.votaciones + r.pasadas_de_lista + C1.actas_excluidas.length)}`,
    detalle: "Conteo fila por fila igual al cuadro de totales o al cuadro por bancada del acta", definicion: C1.notas[1], fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"})}
  ${rev ? cifra({etiqueta: "Muestra revisada a mano", valor: `${rev.resumen.coinciden} de ${rev.resumen.revisados}`, detalle: "registros iguales a la imagen del acta",
    definicion: rev.definicion, fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"}) : ""}
</div>`);
```

## Cada votación

```js
const votaciones = hayDatos ? C1.datos.map((d) => ({...d, clave: d.votacion_id, categoria: etiquetaVot(d)})) : [];
const votacionInput = Inputs.select(new Map(votaciones.map((d) => [d.categoria, d.votacion_id])), {label: "Votación", value: votaciones.at(-1)?.votacion_id});
const votacionSel = Generators.input(votacionInput);
```

```js
if (hayDatos) display(tarjeta({
  id: "C1", titulo: "Votos por opción en cada votación",
  subtitulo: `${votaciones.length} votaciones de la Cámara de Diputados. Haz clic en una barra para ver el detalle por bancada y la lista nominal.`,
  definicion: C1.definicion,
  items: itemsVoto,
  grafico: resize((width) => votosApilados(votaciones.map((d) => ({...d,
    detalle: `No votaron: ${d.ausentes} ausentes, ${d.licencias} con licencia, ${d.sin_respuesta} sin respuesta y quien preside`})),
    {oscuro, ancho: width, xMax: 130, seleccion: votacionSel, alElegir: (v) => fijar(votacionInput, v), ariaLabel: "Votos a favor, abstenciones y votos en contra en cada votación"})),
  nota: `Las cifras a la derecha son: a favor · abstención · en contra. ${C1.notas.slice(2).join(" ")}`,
  filas: votaciones.map((d) => ({...d, votos_requeridos: d.umbral?.requeridos ?? null, alcanza: d.umbral?.alcanza ?? null,
    resultado_portal: d.umbral?.resultado_portal ?? null, coincide_portal: d.umbral?.coherente ?? null})),
  columnas: ["fecha", "hora", "tipo_asunto", "asunto", "mociones", "a_favor", "en_contra", "abstencion", "sin_respuesta", "preside", "ausentes", "licencias", "habiles", "votos_requeridos", "alcanza", "resultado_portal", "coincide_portal", "control", "url_pdf"],
  nombre: "C1_votaciones", fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, colores,
  contexto: "Votaciones del Pleno de la Cámara de Diputados con acta nominal adjunta en el portal de mociones"
}));
```

<div class="filtros">

```js
if (hayDatos) display(votacionInput);
```

</div>

```js
const vSel = votaciones.find((d) => d.votacion_id === votacionSel);
const porBancada = hayDatos ? C1.por_bancada.filter((d) => d.votacion_id === votacionSel)
  .sort((a, b) => B.ids.indexOf(a.bancada_id) - B.ids.indexOf(b.bancada_id))
  .map((d) => ({...d, clave: d.bancada_id, categoria: d.bancada,
    detalle: `Índice de Rice: ${d.rice == null ? "no aplica" : d.rice.toFixed(2)}; ${d.ausentes} ausentes, ${d.licencias} con licencia`})) : [];
if (vSel) display(tarjeta({
  id: "C1-bancada", ancla: "C1", titulo: `Por bancada: ${etiquetaVot(vSel)}`,
  subtitulo: vSel.asunto,
  definicion: `A favor ${vSel.a_favor}, en contra ${vSel.en_contra}, abstenciones ${vSel.abstencion}. Bancada según el acta.`,
  items: itemsVoto,
  grafico: resize((width) => votosApilados(porBancada, {oscuro, ancho: width, ariaLabel: "Votos por bancada en la votación elegida"})),
  nota: html`<a href=${vSel.url_pdf} target="_blank" rel="noopener">Ver el acta oficial (PDF)</a> · Mociones: ${vSel.mociones.join(", ")}`,
  filas: porBancada, columnas: ["bancada", "a_favor", "en_contra", "abstencion", "sin_respuesta", "preside", "ausentes", "licencias", "rice"],
  nombre: `C1_${vSel.votacion_id}_bancadas`, fuente: C1.fuente, url: vSel.url_pdf, corte: C1.fecha_corte, colores,
  contexto: `${etiquetaVot(vSel)}. ${vSel.asunto ?? ""}`.slice(0, 220)
}));
```

```js
const nombres = Object.fromEntries((C2?.datos ?? []).map((d) => [d.congresista_id, d.nombre]));
const lista = nominal.votos.filter((d) => d.votacion_id === votacionSel)
  .map((d) => ({nombre: nombres[d.congresista_id] ?? "", bancada_acta: d.bancada_acta, significado: d.significado, congresista_id: d.congresista_id}))
  .sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
const busqueda = view(Inputs.search(lista, {placeholder: "Buscar congresista…", label: "Lista nominal"}));
```

```js
if (vSel) display(html`<section class="tarjeta"><h3>Lista nominal de la votación elegida</h3>
  <p class="definicion">Voto de cada diputado según el acta, en orden alfabético. Haz clic en un nombre para abrir su ficha.</p>
  ${Inputs.table(busqueda, {columns: ["nombre", "bancada_acta", "significado"], header: {nombre: "Congresista", bancada_acta: "Bancada en el acta", significado: "Voto"},
    format: {nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}, rows: 14, layout: "auto", select: false})}
  <div class="pie"><p>Fuente: ${C1.fuente}. Corte: ${fechaHora(C1.fecha_corte)}. <a href=${vSel.url_pdf} target="_blank" rel="noopener">Acta oficial (PDF)</a> · <a href="./metodologia#C1">¿Cómo se calcula?</a></p>
  <div class="acciones">${Object.assign(html`<button type="button">Descargar lista (CSV)</button>`, {onclick: () => descargarCSV(lista, `lista_nominal_${vSel.votacion_id}`, ["nombre", "bancada_acta", "significado"], {...ETIQUETAS, nombre: "Congresista"})})}</div></div>
</section>`);
```

## Asistencia y participación

```js
if (hayDatos) display(html`<div class="aviso" role="note"><strong>No es un ranking.</strong> ${C2.notas[2]}</div>`);
```

```js
const banc2 = hayDatos ? [...C2.por_bancada].sort((a, b) => B.ids.indexOf(a.bancada_id) - B.ids.indexOf(b.bancada_id)) : [];
const barrasTasa = (campo) => banc2.map((d) => ({categoria: d.bancada, clave: d.bancada_id, valor: d[campo], color: B.color[d.bancada_id],
  etiqueta: pct(d[campo]), detalle: `${d.congresistas} integrantes; ${d.ausencias} ausencias y ${d.licencias} licencias en pasadas de lista`}));
if (hayDatos) display(html`<div class="fila-dos">
  ${tarjeta({id: "C2", titulo: "Asistencia en las pasadas de lista", subtitulo: `${r.pasadas_de_lista} pasadas de lista con acta, por bancada actual.`,
    definicion: C2.definicion,
    grafico: resize((width) => barrasH(barrasTasa("tasa_asistencia"), {oscuro, ancho: width, xMax: 1, formato: pct, ariaLabel: "Asistencia por bancada"})),
    filas: banc2, columnas: ["bancada", "congresistas", "tasa_asistencia", "tasa_participacion", "ausencias", "licencias"],
    nombre: "C2_bancadas", fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, colores, nota: C2.notas[1]})}
  ${tarjeta({id: "C2-participacion", ancla: "C2", titulo: "Participación en las votaciones", subtitulo: `${r.votaciones} votaciones con acta, por bancada actual.`,
    definicion: "Votos a favor, en contra o abstenciones / votaciones disponibles (sin contar las que presidía).",
    grafico: resize((width) => barrasH(barrasTasa("tasa_participacion"), {oscuro, ancho: width, xMax: 1, formato: pct, ariaLabel: "Participación en votaciones por bancada"})),
    fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, colores})}
</div>`);
```

```js
const ordenB = new Map([["Todas", null], ...B.orden.filter((b) => banc2.some((x) => x.bancada_id === b.id)).map((b) => [b.nombre, b.id])]);
const bancadaC2 = view(Inputs.select(ordenB, {label: "Bancada"}));
```

```js
const personas = hayDatos ? C2.datos.filter((d) => bancadaC2 == null || d.bancada_id === bancadaC2) : [];
const buscaPersona = view(Inputs.search(personas, {placeholder: "Buscar congresista…", label: "Buscar"}));
```

```js
if (hayDatos) display(html`<section class="tarjeta"><h3>Asistencia y participación por congresista</h3>
  <p class="definicion">${C2.definicion} Orden alfabético. Las licencias no cuentan como ausencias.</p>
  ${tablaDatos(buscaPersona, {columnas: ["nombre", "bancada", "pasadas_de_lista", "presente", "ausente", "licencia", "tasa_asistencia", "votaciones", "votos_emitidos", "a_favor", "en_contra", "abstencion", "preside", "tasa_participacion"],
    formatos: {nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}, filasVisibles: 14})}
  <div class="pie"><p>Fuente: ${C2.fuente}. Corte: ${fechaHora(C2.fecha_corte)}. <a href=${C2.url} target="_blank" rel="noopener">Registro oficial</a> · <a href="./metodologia#C2">¿Cómo se calcula?</a></p>
  <div class="acciones">${Object.assign(html`<button type="button">Descargar datos (CSV)</button>`, {onclick: () => descargarCSV(personas, "C2_asistencia_congresistas",
    ["nombre", "bancada", "pasadas_de_lista", "presente", "ausente", "licencia", "tasa_asistencia", "votaciones", "votos_emitidos", "a_favor", "en_contra", "abstencion", "sin_respuesta", "ausente_votacion", "licencia_votacion", "preside", "tasa_participacion"], ETIQUETAS)})}</div></div>
</section>`);
```

```js
if (hayDatos) display(tarjeta({
  id: "C2-pasadas", ancla: "C2", titulo: "Pasadas de lista con acta",
  subtitulo: "Cada pasada de lista registrada en un acta de asistencia adjunta a una moción.",
  definicion: "Presentes incluye a quien preside la sesión. Asistencia para quórum: número que figura en el acta.",
  filas: C1.pasadas_de_lista.map((d) => ({...d})), columnas: ["fecha", "hora", "mociones", "presentes", "ausentes", "licencias", "suspendidos", "habiles", "quorum", "quorum_calculado", "url_pdf"],
  tablaAbierta: true, nombre: "C2_pasadas_de_lista", fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte
}));
```

## Cohesión de bancada

```js
const coh = hayDatos ? [...C3.resumen].sort((a, b) => B.ids.indexOf(a.bancada_id) - B.ids.indexOf(b.bancada_id)) : [];
if (hayDatos) display(tarjeta({
  id: "C3", titulo: "Índice de Rice promedio por bancada",
  subtitulo: `Sobre ${r.votaciones} votaciones. 1 = todos los integrantes que votaron a favor o en contra lo hicieron igual.`,
  definicion: C3.definicion,
  grafico: resize((width) => barrasH(coh.map((d) => ({categoria: d.bancada, clave: d.bancada_id, valor: d.rice_promedio, color: B.color[d.bancada_id],
    etiqueta: `${d.rice_promedio.toFixed(2)} · ${d.votaciones} votaciones`, detalle: `Sin división en ${d.votaciones_unanimes} de ${d.votaciones}; mínimo ${d.rice_minimo.toFixed(2)}`})),
    {oscuro, ancho: width, xMax: 1, ariaLabel: "Índice de Rice promedio por bancada"})),
  nota: C3.notas.slice(1).join(" "),
  filas: C3.datos.map((d) => ({...d, votacion: etiquetaVot(votaciones.find((v) => v.votacion_id === d.votacion_id) ?? d)})),
  columnas: ["fecha", "hora", "votacion_id", "bancada", "a_favor", "en_contra", "abstencion", "rice"],
  nombre: "C3_cohesion", fuente: C3.fuente, url: C3.url, corte: C3.fecha_corte, colores
}));
```

## Cómo se validaron las actas

```js
if (hayDatos) display(html`<section class="tarjeta" id="validacion"><h3>Validación</h3>
  <p class="definicion">Cada acta se lee fila por fila (OCR en los escaneos, capa de texto en los PDF digitales) y se compara con los dos cuadros que el propio acta imprime: el de totales y el de conteo por bancada. Solo entran a los indicadores las actas cuyo conteo coincide. ${C1.actas_excluidas.length ? `Actas excluidas: ${C1.actas_excluidas.map((d) => `${d.votacion_id} (${d.diferencias})`).join("; ")}.` : "Ninguna acta quedó excluida en este corte."}</p>
  ${rev ? html`<p class="definicion"><strong>Revisión manual (${fecha(rev.fecha)}).</strong> ${rev.definicion} Resultado: ${rev.resumen.coinciden} de ${rev.resumen.revisados} coinciden.</p>
    ${tablaDatos(rev.datos, {columnas: ["acta", "congresista", "lectura", "metodo", "resultado", "observacion"], filasVisibles: 10})}` : ""}
  <div class="pie"><p>Fuente: ${C1.fuente}. Corte: ${fechaHora(C1.fecha_corte)}. <a href="./metodologia#C1">¿Cómo se calcula?</a></p></div>
</section>`);
```
