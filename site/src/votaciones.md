---
title: Votaciones
---

```js
import {tarjeta, cifra, tablaDatos, pieFuente} from "./components/tarjeta.js";
import {barrasH, votosApilados, coloresVoto, OPCIONES_VOTO, columnas, fijar} from "./components/graficos.js";
import {tinta, bancadas as escalaBancadas} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, fechaHoraCorta} from "./components/formato.js";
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
const CV = coloresVoto(oscuro);
const itemsVoto = OPCIONES_VOTO.map((o) => ({etiqueta: o.etiqueta, color: CV[o.clave]}));
```

<div class="cabecera">
  <h1>Votaciones del Pleno</h1>
  <p>Cómo votó cada bancada y quién estuvo presente, según las actas de votación y asistencia que el portal de mociones adjunta a las mociones votadas. Hasta ahora solo hay actas de la Cámara de Diputados.</p>
  <div class="chips">${C1 ? html`<span class="chip">Datos al ${fechaHoraCorta(C1.fecha_corte)}</span>` : ""}<span class="chip">Cada acta enlaza a su PDF oficial</span></div>
</div>

```js
if (!hayDatos) display(html`<div class="aviso" role="note">Aún no hay actas de votación procesadas. Esta sección se llena con la Fase 3 del pipeline (<code>uv run python -m pipeline votaciones</code>).</div>`);
```

```js
if (hayDatos) display(html`<div class="aviso" role="note"><strong>Qué cubre.</strong> ${C1.notas[0]}</div>`);
```

```js
const r = C1?.resumen;
const rev = base.revision_votos;
if (hayDatos) display(html`<div class="cifras">
  ${cifra({etiqueta: "Votaciones con acta", valor: entero(r.votaciones), detalle: `Sesiones del ${r.fechas.map((f) => fecha(f).slice(0, 5)).join(", ")}`,
    definicion: C1.definicion, fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"})}
  ${cifra({etiqueta: "Pasadas de lista con acta", valor: entero(r.pasadas_de_lista), detalle: `${entero(r.actas_pdf)} PDF distintos (un mismo PDF puede servir a varias mociones)`,
    definicion: C2.definicion, fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, ancla: "C2"})}
  ${cifra({etiqueta: "Actas que cuadran", valor: `${entero(r.votaciones + r.pasadas_de_lista)} de ${entero(r.votaciones + r.pasadas_de_lista + C1.actas_excluidas.length)}`,
    detalle: "El conteo fila por fila es igual a los totales impresos en el acta", definicion: C1.notas[1], fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"})}
  ${rev ? cifra({etiqueta: "Revisión a mano", valor: `${rev.resumen.coinciden} de ${rev.resumen.revisados}`, detalle: "Votos leídos que coinciden con la imagen del acta",
    definicion: rev.definicion, fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, ancla: "C1"}) : ""}
</div>`);
```

## Cada votación

```js
const votaciones = hayDatos ? C1.datos.map((d) => ({...d, clave: d.votacion_id, categoria: etiquetaVot(d), requeridos: d.umbral?.requeridos ?? null})) : [];
const votacionInput = Inputs.select(new Map(votaciones.map((d) => [d.categoria, d.votacion_id])), {label: "Votación elegida", value: votaciones.at(-1)?.votacion_id});
const votacionSel = Generators.input(votacionInput);
```

```js
if (hayDatos) display(tarjeta({
  id: "C1", titulo: "¿Cómo se votó cada moción?",
  subtitulo: html`<strong>${entero(votaciones.filter((d) => d.umbral?.alcanza).length)} de ${entero(votaciones.filter((d) => d.umbral).length)}</strong> votaciones con regla conocida alcanzaron los votos a favor que exige la norma.`,
  explicacion: "Cada barra es una votación: azul a favor, gris abstenciones y rojo en contra; el ancho total es de 130 diputados. La raya oscura marca los votos a favor que exige la norma. Haz clic en una barra para ver abajo cómo votó cada bancada.",
  definicion: C1.definicion,
  items: [...itemsVoto, {etiqueta: "Votos requeridos", color: colores.texto}],
  grafico: resize((width) => votosApilados(votaciones.map((d) => ({...d,
    detalle: `No votaron: ${d.ausentes} ausentes, ${d.licencias} con licencia, ${d.sin_respuesta} sin respuesta y quien preside`})),
    {oscuro, ancho: width, xMax: 130, seleccion: votacionSel, alElegir: (v) => fijar(votacionInput, v), ariaLabel: "Votos a favor, abstenciones y votos en contra en cada votación"})),
  nota: `Las cifras a la derecha de cada barra son: a favor · abstención · en contra. ${C1.notas.slice(2).join(" ")}`,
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
const nombres = Object.fromEntries((C2?.datos ?? []).map((d) => [d.congresista_id, d.nombre]));
const lista = nominal.votos.filter((d) => d.votacion_id === votacionSel)
  .map((d) => ({nombre: nombres[d.congresista_id] ?? "", bancada_acta: d.bancada_acta, significado: d.significado, congresista_id: d.congresista_id}))
  .sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
const buscaInput = Inputs.search(lista, {placeholder: "Buscar diputado…"});
const busqueda = Generators.input(buscaInput);
```

```js
const botonLista = Object.assign(html`<button type="button">Descargar lista (CSV)</button>`, {onclick: () => descargarCSV(lista, `lista_nominal_${vSel.votacion_id}`, ["nombre", "bancada_acta", "significado"], {...ETIQUETAS, nombre: "Diputado"})});
if (vSel) display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "C1-bancada", ancla: "C1", titulo: "¿Cómo votó cada bancada?",
    subtitulo: html`${vSel.asunto ? vSel.asunto.slice(0, 160) + (vSel.asunto.length > 160 ? "…" : "") : etiquetaVot(vSel)}`,
    explicacion: "Una barra por bancada con sus votos a favor, abstenciones y en contra en la votación elegida. Pasa el cursor para ver ausencias y el índice de Rice (1 = toda la bancada votó igual).",
    definicion: `A favor ${vSel.a_favor}, en contra ${vSel.en_contra}, abstenciones ${vSel.abstencion}. Bancada según el acta.`,
    items: itemsVoto,
    grafico: resize((width) => votosApilados(porBancada, {oscuro, ancho: width, ariaLabel: "Votos por bancada en la votación elegida"})),
    nota: html`<a href=${vSel.url_pdf} target="_blank" rel="noopener">Ver el acta oficial (PDF)</a> · Mociones: ${vSel.mociones.join(", ")}`,
    filas: porBancada, columnas: ["bancada", "a_favor", "en_contra", "abstencion", "sin_respuesta", "preside", "ausentes", "licencias", "rice"],
    nombre: `C1_${vSel.votacion_id}_bancadas`, fuente: C1.fuente, url: vSel.url_pdf, corte: C1.fecha_corte, colores,
    contexto: `${etiquetaVot(vSel)}. ${vSel.asunto ?? ""}`.slice(0, 220)
  })}
  <section class="tarjeta"><h3>¿Cómo votó cada diputado?</h3>
    <p class="mensaje">Voto de cada diputado según el acta, en orden alfabético. Haz clic en un nombre para abrir su ficha.</p>
    <div class="filtros">${buscaInput}</div>
    ${Inputs.table(busqueda, {columns: ["nombre", "bancada_acta", "significado"], header: {nombre: "Diputado", bancada_acta: "Bancada en el acta", significado: "Voto"},
      format: {nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}, rows: 11, layout: "auto", select: false})}
    <div class="pie">${pieFuente({fuente: C1.fuente, corte: C1.fecha_corte, url: vSel.url_pdf, ancla: "C1"})}<div class="acciones">${botonLista}</div></div>
  </section>
</div>`);
```

## Asistencia y participación

```js
if (hayDatos) display(html`<div class="aviso" role="note"><strong>No es un ranking.</strong> ${C2.notas[2].replace(/^No es un ranking:\s*/, "").replace(/^./, (l) => l.toUpperCase())}</div>`);
```

```js
const banc2 = hayDatos ? [...C2.por_bancada].sort((a, b) => B.ids.indexOf(a.bancada_id) - B.ids.indexOf(b.bancada_id)) : [];
const barrasTasa = (campo) => banc2.map((d) => ({categoria: d.bancada, clave: d.bancada_id, valor: d[campo], color: B.color[d.bancada_id],
  etiqueta: pct(d[campo]), detalle: `${d.congresistas} diputados; ${d.ausencias} ausencias y ${d.licencias} licencias en pasadas de lista`}));
if (hayDatos) display(html`<div class="rejilla rejilla-2">
  ${tarjeta({id: "C2", titulo: "Asistencia a las pasadas de lista", subtitulo: html`En <strong>${r.pasadas_de_lista}</strong> pasadas de lista con acta, por bancada actual.`,
    explicacion: "Para cada bancada, qué porcentaje de las veces sus diputados figuran como presentes al pasar lista. Las licencias no cuentan como ausencias.",
    definicion: C2.definicion,
    grafico: resize((width) => barrasH(barrasTasa("tasa_asistencia"), {oscuro, ancho: width, xMax: 1, formato: pct, ariaLabel: "Asistencia por bancada"})),
    filas: banc2, columnas: ["bancada", "congresistas", "tasa_asistencia", "tasa_participacion", "ausencias", "licencias"],
    nombre: "C2_bancadas", fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, colores, nota: C2.notas[1]})}
  ${tarjeta({id: "C2-participacion", ancla: "C2", titulo: "Participación en las votaciones", subtitulo: html`En <strong>${r.votaciones}</strong> votaciones con acta, por bancada actual.`,
    explicacion: "Para cada bancada, qué porcentaje de las veces sus diputados votaron (a favor, en contra o abstención) cuando hubo una votación.",
    definicion: "Votos a favor, en contra o abstenciones / votaciones disponibles (sin contar las que presidía).",
    grafico: resize((width) => barrasH(barrasTasa("tasa_participacion"), {oscuro, ancho: width, xMax: 1, formato: pct, ariaLabel: "Participación en votaciones por bancada"})),
    fuente: C2.fuente, url: C2.url, corte: C2.fecha_corte, colores})}
</div>`);
```

<div class="filtros">

```js
const ordenB = new Map([["Todas", null], ...B.orden.filter((b) => banc2.some((x) => x.bancada_id === b.id)).map((b) => [b.nombre, b.id])]);
const bancadaC2 = view(Inputs.select(ordenB, {label: "Bancada"}));
```

```js
const personas = hayDatos ? C2.datos.filter((d) => bancadaC2 == null || d.bancada_id === bancadaC2) : [];
const buscaPersona = view(Inputs.search(personas, {placeholder: "Buscar diputado…", label: "Buscar"}));
```

</div>

```js
if (hayDatos) display(html`<section class="tarjeta"><h3>Asistencia y participación de cada diputado</h3>
  <p class="mensaje">En orden alfabético. Haz clic en un nombre para abrir su ficha.</p>
  <details class="mas"><summary>Definición exacta</summary><p>${C2.definicion} Las licencias no cuentan como ausencias.</p></details>
  ${tablaDatos(buscaPersona, {columnas: ["nombre", "bancada", "pasadas_de_lista", "presente", "ausente", "licencia", "tasa_asistencia", "votaciones", "votos_emitidos", "a_favor", "en_contra", "abstencion", "preside", "tasa_participacion"],
    formatos: {nombre: (n, i, datos) => html`<a href=${`./congresistas?id=${datos[i].congresista_id}`}>${n}</a>`}, filasVisibles: 12})}
  <div class="pie">${pieFuente({fuente: C2.fuente, corte: C2.fecha_corte, url: C2.url, ancla: "C2"})}
  <div class="acciones">${Object.assign(html`<button type="button">Datos CSV</button>`, {onclick: () => descargarCSV(personas, "C2_asistencia_diputados",
    ["nombre", "bancada", "pasadas_de_lista", "presente", "ausente", "licencia", "tasa_asistencia", "votaciones", "votos_emitidos", "a_favor", "en_contra", "abstencion", "sin_respuesta", "ausente_votacion", "licencia_votacion", "preside", "tasa_participacion"], {...ETIQUETAS, nombre: "Diputado"})})}</div></div>
</section>`);
```

## ¿Votan unidas las bancadas?

```js
const coh = hayDatos ? [...C3.resumen].sort((a, b) => B.ids.indexOf(a.bancada_id) - B.ids.indexOf(b.bancada_id)) : [];
const pasadas = hayDatos ? C1.pasadas_de_lista.map((d) => ({...d, categoria: `${fecha(d.fecha).slice(0, 5)}\n${d.hora}`, valor: d.presentes,
  detalle: `${d.ausentes} ausentes, ${d.licencias} con licencia; quórum: ${d.quorum ?? d.quorum_calculado}`})) : [];
if (hayDatos) display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "C3", titulo: "Cohesión de cada bancada (índice de Rice)",
    subtitulo: html`Promedio sobre <strong>${r.votaciones}</strong> votaciones.`,
    explicacion: "El índice va de 0 a 1. Vale 1 cuando todos los integrantes de la bancada que votaron a favor o en contra lo hicieron igual, y 0 cuando se dividieron por la mitad.",
    definicion: C3.definicion,
    grafico: resize((width) => barrasH(coh.map((d) => ({categoria: d.bancada, clave: d.bancada_id, valor: d.rice_promedio, color: B.color[d.bancada_id],
      etiqueta: `${d.rice_promedio.toFixed(2)} · ${d.votaciones} votaciones`, detalle: `Sin división en ${d.votaciones_unanimes} de ${d.votaciones}; mínimo ${d.rice_minimo.toFixed(2)}`})),
      {oscuro, ancho: width, xMax: 1, ariaLabel: "Índice de Rice promedio por bancada"})),
    nota: C3.notas.slice(1).join(" "),
    filas: C3.datos, columnas: ["fecha", "hora", "votacion_id", "bancada", "a_favor", "en_contra", "abstencion", "rice"],
    nombre: "C3_cohesion", fuente: C3.fuente, url: C3.url, corte: C3.fecha_corte, colores
  })}
  ${tarjeta({
    id: "C2-pasadas", ancla: "C2", titulo: "¿Cuántos diputados estaban presentes al pasar lista?",
    subtitulo: html`Entre <strong>${d3.min(pasadas, (d) => d.presentes)}</strong> y <strong>${d3.max(pasadas, (d) => d.presentes)}</strong> presentes en las pasadas de lista con acta.`,
    explicacion: "Cada columna es una pasada de lista (fecha y hora). Su altura es el número de diputados presentes, incluido quien preside la sesión. Pasa el cursor para ver ausencias y el quórum.",
    definicion: "Presentes incluye a quien preside la sesión. Quórum: número que figura en el acta (o la mitad más uno de los hábiles cuando el acta no lo imprime).",
    grafico: resize((width) => columnas(pasadas, {oscuro, ancho: width, alto: 240, ariaLabel: "Diputados presentes en cada pasada de lista"})),
    filas: C1.pasadas_de_lista.map((d) => ({...d})), columnas: ["fecha", "hora", "mociones", "presentes", "ausentes", "licencias", "suspendidos", "habiles", "quorum", "quorum_calculado", "url_pdf"],
    nombre: "C2_pasadas_de_lista", fuente: C1.fuente, url: C1.url, corte: C1.fecha_corte, colores
  })}
</div>`);
```

## Cómo se comprobaron las actas

```js
if (hayDatos) display(html`<section class="tarjeta" id="validacion"><h3>Validación de las actas</h3>
  <p class="mensaje">Cada acta se lee fila por fila y se compara con los dos cuadros que el propio acta imprime: el de totales y el de conteo por bancada. Solo entran a las cifras las actas que cuadran.</p>
  <p class="definicion">Los escaneos se leen con reconocimiento óptico de caracteres (OCR) y los PDF digitales desde su capa de texto. ${C1.actas_excluidas.length ? `Actas excluidas: ${C1.actas_excluidas.map((d) => `${d.votacion_id} (${d.diferencias})`).join("; ")}.` : "Ninguna acta quedó excluida en este corte."}</p>
  ${rev ? html`<details class="mas"><summary>Revisión a mano (${fecha(rev.fecha)}): ${rev.resumen.coinciden} de ${rev.resumen.revisados} coinciden</summary><p>${rev.definicion}</p>
    ${tablaDatos(rev.datos, {columnas: ["acta", "congresista", "lectura", "metodo", "resultado", "observacion"], filasVisibles: 10})}</details>` : ""}
  <div class="pie">${pieFuente({fuente: C1.fuente, corte: C1.fecha_corte, ancla: "C1"})}</div>
</section>`);
```
