---
title: Control político
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente, leyenda} from "./components/tarjeta.js";
import {lineaTiempo, barrasH, segmentada, votosApilados, coloresVoto, OPCIONES_VOTO} from "./components/graficos.js";
import {tinta, serie, categorica, TEXTO_SOBRE} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, fechaHoraCorta, aFecha} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const oscuro = Generators.dark();
```

```js
const I = base.indicadores;
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const colores = tinta(oscuro);
const b4 = I.B4, b5 = I.B5, b6 = I.B6;
const votaciones = base.votaciones_mocion ?? {};
const CAMARA = {D: "Diputados", S: "Senado"};
const tipoCorto = (t) => (/censura/i.test(t) ? "Censura" : /interpel/i.test(t) ? "Interpelación" : t);
const etiquetaCaso = (d) => `${tipoCorto(d.tipo)} · moción ${d.numero} (${d.camara === "D" ? "Diputados" : "Senado"})`;
const casos = [...b4.datos].sort((a, b) => d3.ascending(a.fecha_presentacion, b.fecha_presentacion));
const CAT = categorica(oscuro);
const gris = oscuro ? "#5a5a5a" : "#c9c9c9";
```

<div class="cabecera">
  <h1>Control político</h1>
  <p>Así vigila el Congreso al Gobierno: pide explicaciones a los ministros (interpelaciones), puede retirarles la confianza (censuras), los invita a informar ante el Pleno y crea comisiones para investigar un tema. Cada caso enlaza a su registro oficial.</p>
  <div class="chips"><span class="chip">Datos al ${fechaHoraCorta(b4.fecha_corte)}</span></div>
</div>

```js
const admitidas = casos.filter((c) => /^Admitida/.test(c.resultado)).length;
const invit = d3.sum(b6.resumen, (d) => d.invitaciones), concurrio = d3.sum(b6.resumen, (d) => d.concurrio);
const comisiones = d3.sum(b5.resumen, (d) => d.mociones), aprobadasCom = d3.sum(b5.resumen, (d) => d.aprobadas);
display(html`<div class="cifras">
  ${cifra({etiqueta: "Interpelaciones y censuras", valor: entero(casos.length), detalle: `${entero(casos.filter((c) => /interpel/i.test(c.tipo)).length)} interpelaciones y ${entero(casos.filter((c) => /censura/i.test(c.tipo)).length)} censuras`,
    definicion: b4.definicion, fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte, ancla: "B4"})}
  ${cifra({etiqueta: "Admitidas a debate", valor: entero(admitidas), detalle: `De ${entero(casos.length)} presentadas`,
    definicion: "Mociones de interpelación o censura cuyo resultado, según su recorrido en el portal de mociones, es «Admitida».", fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte, ancla: "B4"})}
  ${cifra({etiqueta: "Invitaciones a ministros", valor: entero(invit), detalle: `El ministro asistió en ${entero(concurrio)}`,
    definicion: b6.definicion, fuente: b6.fuente, url: b6.url, corte: b6.fecha_corte, ancla: "B6"})}
  ${cifra({etiqueta: "Pedidos de comisión", valor: entero(comisiones), detalle: `Investigadoras y especiales; ${entero(aprobadasCom)} aprobadas`,
    definicion: b5.definicion, fuente: b5.fuente, url: b5.url, corte: b5.fecha_corte, ancla: "B5"})}
</div>`);
```

## Interpelaciones y censuras

```js
const GRUPO_RESULTADO = (r) => /^Admitida/.test(r) ? "Admitidas" : /^En trámite/.test(r) ? "En trámite" : /^No admitida/.test(r) ? "No admitidas" : /retiro/i.test(r) ? "Archivadas por retiro de firmas" : r;
const ORDEN_R = ["Admitidas", "En trámite", "No admitidas", "Archivadas por retiro de firmas"];
const conteoR = d3.rollup(casos, (v) => v.length, (d) => GRUPO_RESULTADO(d.resultado));
const partesR = [...ORDEN_R, ...[...conteoR.keys()].filter((k) => !ORDEN_R.includes(k))]
  .map((nombre, i) => ({nombre, valor: conteoR.get(nombre) ?? 0, color: i < 3 ? CAT[i] : gris, texto: i < 3 ? TEXTO_SOBRE[CAT[i]] : (oscuro ? "#efefef" : "#191919")}));
// Votaciones del Pleno con acta nominal de estos casos, con los votos que exige la norma.
const filasVoto = casos.flatMap((c) => (votaciones[c.codigo] ?? []).map((v) => ({
  clave: v.votacion_id, categoria: `Moción ${c.numero} · ${fecha(v.fecha).slice(0, 5)} · ${v.tipo_asunto.replace(" de una moción", "").replace("Admisión a debate", "Admisión")}`,
  a_favor: v.a_favor, abstencion: v.abstencion, en_contra: v.en_contra, requeridos: v.umbral?.requeridos ?? null,
  detalle: v.umbral ? `${v.umbral.alcanza ? "Alcanzó" : "No alcanzó"} los votos requeridos (${v.umbral.norma})` : null,
  fecha: v.fecha, hora: v.hora, tipo_asunto: v.tipo_asunto, codigo: c.codigo, url_pdf: v.url_pdf,
  votos_requeridos: v.umbral?.requeridos ?? null, alcanza: v.umbral?.alcanza ?? null, resultado_portal: v.umbral?.resultado_portal ?? null
})));
const CV = coloresVoto(oscuro);
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B4", nombre: "resultado_interpelaciones", titulo: "¿Cómo van los pedidos?",
    subtitulo: html`<strong>${entero(admitidas)} de ${entero(casos.length)}</strong> fueron admitidas a debate.`,
    explicacion: "La primera barra reparte todas las interpelaciones y censuras según cómo están hoy; la segunda, según el tipo de pedido. Pasa el cursor sobre cada parte para ver la cifra.",
    grafico: html`<p class="definicion"><strong>Según cómo están hoy</strong></p>${segmentada(partesR, {unidad: "mociones", ariaLabel: "Interpelaciones y censuras por resultado"})}
      <p class="definicion" style="margin-top:0.6rem"><strong>Según el tipo de pedido</strong></p>${segmentada([
        {nombre: "Interpelaciones", valor: casos.filter((c) => /interpel/i.test(c.tipo)).length, color: CAT[0], texto: TEXTO_SOBRE[CAT[0]]},
        {nombre: "Censuras", valor: casos.filter((c) => /censura/i.test(c.tipo)).length, color: CAT[1], texto: TEXTO_SOBRE[CAT[1]]}], {unidad: "mociones", ariaLabel: "Interpelaciones y censuras por tipo"})}`,
    definicion: b4.definicion, nota: b4.notas.join(" "),
    filas: casos.map((c) => ({codigo: c.codigo, tipo: c.tipo, resultado: c.resultado})),
    fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte, colores
  })}
  ${tarjeta({
    id: "B4", nombre: "votos_interpelaciones", titulo: "Votos a favor frente a los votos que exige la norma",
    subtitulo: filasVoto.length ? html`${entero(filasVoto.filter((d) => d.alcanza).length)} de ${entero(filasVoto.length)} votaciones con acta alcanzaron los votos requeridos.` : "Aún no hay votaciones con acta nominal para estos casos.",
    explicacion: "Cada barra es una votación del Pleno: azul a favor, gris abstenciones y rojo en contra. La raya oscura marca cuántos votos a favor exige la norma; si el azul la pasa, se alcanzó.",
    items: [...OPCIONES_VOTO.map((o) => ({etiqueta: o.etiqueta, color: CV[o.clave]})), {etiqueta: "Votos requeridos", color: colores.texto}],
    grafico: filasVoto.length ? resize((width) => votosApilados(filasVoto, {oscuro, ancho: width, xMax: 130, ariaLabel: "Votos de las interpelaciones y censuras"})) : null,
    definicion: "Votaciones del Pleno con acta nominal adjunta en el portal de mociones. Los votos requeridos salen del catálogo de umbrales (Constitución y Reglamento de la Cámara de Diputados), calculados con los diputados hábiles de cada acta cuando la regla lo indica.",
    filas: filasVoto, columnas: ["codigo", "fecha", "hora", "tipo_asunto", "a_favor", "en_contra", "abstencion", "votos_requeridos", "alcanza", "resultado_portal", "url_pdf"],
    fuente: I.C1?.fuente ?? b4.fuente, url: b4.url, corte: b4.fecha_corte, colores, ancla: "umbrales"
  })}
</div>`);
```

```js
const eventos = casos.flatMap((c) => c.recorrido.map((e, i) => ({
  caso: etiquetaCaso(c), fecha: aFecha(e.fecha), estado: e.estado_portal || "(sin estado)", detalle: e.detalle,
  resultado: i === c.recorrido.length - 1 ? c.resultado : null
})));
const porCamara = d3.rollups(casos, (v) => v.length, (d) => d.camara).map(([c, n]) => `${CAMARA[c]}: ${n}`).join("; ");
display(tarjeta({
  id: "B4", titulo: "El recorrido de cada interpelación y censura",
  subtitulo: `${casos.length} mociones (${porCamara || "ninguna"}).`,
  explicacion: "Cada fila es un caso y su texto dice cómo está hoy. Cada punto es un movimiento registrado en el portal (presentación, admisión, votación…) y la línea une el primero con el último. Pasa el cursor sobre un punto para ver qué pasó ese día.",
  definicion: b4.definicion,
  grafico: casos.length ? resize((width) => lineaTiempo(eventos, {oscuro, ancho: width, casos: casos.map(etiquetaCaso),
    dominioX: [aFecha("2026-07-27"), aFecha(b4.fecha_corte)], ariaLabel: "Línea de tiempo de interpelaciones y censuras"})) : html`<p class="definicion">No hay mociones de interpelación o censura en el periodo.</p>`,
  nota: [...b4.notas, ...(casos.some((c) => c.camara === "S") ? [] : ["El Senado no registra mociones de interpelación ni de censura hasta el corte."])].join(" "),
  filas: casos.map((c) => ({codigo: c.codigo, camara: CAMARA[c.camara], tipo: c.tipo, fecha_presentacion: c.fecha_presentacion, bancada: NOMBRES[c.bancada_id] ?? "",
    n_firmantes: c.n_firmantes, n_retiros_firma: c.n_retiros_firma, firmas_minimas: c.firmas_minimas, resultado: c.resultado, votos_favor: c.votos_favor, votos_contra: c.votos_contra, abstenciones: c.abstenciones, url_portal: c.url_portal})),
  fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte, colores
}));
```

```js
const fichas = casos.map((c) => {
  const vs = votaciones[c.codigo] ?? [];
  const textoPortal = c.votos_favor != null
    ? `Votación registrada en el texto del portal: ${c.votos_favor} a favor, ${c.votos_contra} en contra, ${c.abstenciones} abstenciones.`
    : vs.length ? "" : "El portal no registra el conteo de votos en el texto de sus movimientos.";
  const otras = (u) => (u.lecturas ?? []).filter((x) => !x.adoptada).map((x) => `${x.requeridos} sobre ${x.lectura.split(" (")[0].toLowerCase()}`).join("; ");
  const umbralTexto = (u) => u ? html` <span class="umbral">Votos requeridos: ${u.requeridos} (${u.regla.split(".")[0].toLowerCase()}; ${u.base === "habiles" ? `${u.base_n} hábiles según el acta` : `número legal: ${u.base_n}`}; ${u.norma}). ${u.alcanza ? "Alcanzó" : "No alcanzó"} esa cifra.${u.resultado_portal ? ` El portal la registra como ${u.resultado_portal.toLowerCase()}.` : ""}${u.interpretacion ? ` La norma no precisa la base; con otras lecturas: ${otras(u)}.` : ""}</span>` : "";
  const votos = html`${textoPortal}${vs.length ? html`<br>Según las actas nominales del Pleno: ${vs.map((v, i) => html`${i ? "; " : ""}${fecha(v.fecha)} ${v.hora}, ${v.tipo_asunto.toLowerCase()}: ${v.a_favor} a favor, ${v.en_contra} en contra, ${v.abstencion} abstenciones (<a href=${v.url_pdf} target="_blank" rel="noopener">acta</a>).${umbralTexto(v.umbral)}`)} <a href="./votaciones">Ver el detalle por bancada</a>.` : ""}`;
  return html`<div class="caso">
    <strong>${etiquetaCaso(c)}</strong> <span class="insignia">${c.resultado}</span><br>
    <span class="corte">Presentada el ${fecha(c.fecha_presentacion)} · ${c.n_firmantes} firmantes${c.n_retiros_firma ? ` y ${c.n_retiros_firma} ${c.n_retiros_firma === 1 ? "retiro" : "retiros"} de firma` : ""}${c.firmas_minimas ? ` · mínimo para presentarla: ${c.firmas_minimas} firmas` : ""} · bancada asignada: ${NOMBRES[c.bancada_id] ?? "sin bancada"} · <a href=${c.url_portal} target="_blank" rel="noopener">Ver en el portal</a></span>
    <details><summary>Qué pide y todos sus movimientos (${c.recorrido.length})</summary>
      <p>${c.sumilla}</p>
      <p>${votos}</p>
      <ol>${c.recorrido.map((e) => html`<li><strong>${fecha(e.fecha)}</strong> · ${e.estado_portal || "(sin estado)"}${e.detalle && e.detalle !== c.sumilla ? html`<br><span class="corte">${e.detalle}</span>` : ""}</li>`)}</ol>
    </details>
  </div>`;
});
display(html`<section class="tarjeta"><h3>Detalle de cada caso</h3>
  <p class="mensaje">Abre un caso para leer qué pide la moción, sus votaciones y cada movimiento registrado.</p>
  ${fichas}
  <div class="pie">${pieFuente({fuente: b4.fuente, corte: b4.fecha_corte, url: b4.url, ancla: "B4"})}</div></section>`);
```

## Invitaciones a ministros y comisiones

```js
const partesInv = (c) => {
  const d = b6.resumen.find((x) => x.camara === c) ?? {invitaciones: 0, concurrio: 0};
  return [{nombre: "El ministro asistió", valor: d.concurrio, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"},
    {nombre: "Sin asistencia registrada", valor: d.invitaciones - d.concurrio, color: gris, texto: oscuro ? "#efefef" : "#191919"}];
};
const resumen5 = b5.resumen.map((d) => ({categoria: `${d.categoria} (${CAMARA[d.camara]})`, clave: `${d.camara}-${d.categoria}`,
  valor: d.mediana_dias_en_agenda ?? 0,
  etiqueta: d.en_agenda ? `${d.mediana_dias_en_agenda} días (${d.en_agenda} en agenda)` : "ninguna en agenda"}));
const partesCom = [
  {nombre: "Aprobadas", valor: aprobadasCom, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"},
  {nombre: "En la agenda del Pleno", valor: d3.sum(b5.resumen, (d) => d.en_agenda), color: CAT[1], texto: TEXTO_SOBRE[CAT[1]]},
  {nombre: "Otras etapas", valor: Math.max(0, comisiones - aprobadasCom - d3.sum(b5.resumen, (d) => d.en_agenda)), color: gris, texto: oscuro ? "#efefef" : "#191919"}
];
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B6", titulo: "¿Los ministros invitados asistieron?",
    subtitulo: html`Asistieron en <strong>${entero(concurrio)} de ${entero(invit)}</strong> invitaciones.`,
    explicacion: "Una barra por cámara. La parte azul son las invitaciones en las que el portal registra que el ministro asistió; la gris, las demás.",
    grafico: html`<p class="definicion"><strong>Cámara de Diputados</strong></p>${segmentada(partesInv("D"), {unidad: "invitaciones", ariaLabel: "Invitaciones de Diputados"})}
      <p class="definicion" style="margin-top:0.6rem"><strong>Senado</strong></p>${segmentada(partesInv("S"), {unidad: "invitaciones", ariaLabel: "Invitaciones del Senado"})}`,
    definicion: b6.definicion, nota: b6.notas.join(" "),
    filas: [...b6.datos].sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
    columnas: ["codigo", "camara", "fecha_presentacion", "sumilla", "bancada", "etapa", "concurrio", "fecha_concurrencia", "url_portal"],
    formatos: {sumilla: (t) => html`<span title=${t}>${t && t.length > 90 ? t.slice(0, 90) + "…" : t}</span>`},
    fuente: b6.fuente, url: b6.url, corte: b6.fecha_corte, colores
  })}
  ${tarjeta({
    id: "B5", titulo: "Comisiones investigadoras y especiales",
    subtitulo: html`<strong>${entero(aprobadasCom)} de ${entero(comisiones)}</strong> pedidos de comisión fueron aprobados.`,
    explicacion: "La barra de colores reparte los pedidos según su situación. Las barras de abajo muestran cuántos días llevan en la agenda del Pleno los que esperan ser votados (mediana).",
    grafico: html`${segmentada(partesCom, {unidad: "mociones", ariaLabel: "Pedidos de comisión por situación"})}
      ${resize((width) => barrasH(resumen5, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días en agenda de comisiones"}))}`,
    definicion: b5.definicion,
    nota: b5.resumen.map((d) => `${d.categoria}, ${CAMARA[d.camara]}: ${d.mociones} mociones, ${d.en_agenda} en agenda, ${d.aprobadas} aprobadas.`).join(" "),
    filas: [...b5.datos].sort((a, b) => d3.descending(a.dias_en_agenda ?? -1, b.dias_en_agenda ?? -1)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
    columnas: ["codigo", "camara", "categoria", "fecha_presentacion", "sumilla", "bancada", "etapa", "estado", "dias_en_agenda", "url_portal"],
    formatos: {sumilla: (t) => html`<span title=${t}>${t && t.length > 90 ? t.slice(0, 90) + "…" : t}</span>`},
    fuente: b5.fuente, url: b5.url, corte: b5.fecha_corte, colores
  })}
</div>`);
```
