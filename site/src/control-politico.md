---
title: Control político
---

# Control político

<p class="entrada">Interpelaciones y censuras a ministros, invitaciones para que informen ante el Pleno y comisiones investigadoras o especiales. Cada caso enlaza a su registro en el portal de mociones.</p>

```js
import {tarjeta, tablaDatos} from "./components/tarjeta.js";
import {lineaTiempo, barrasH} from "./components/graficos.js";
import {tinta, serie} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, aFecha} from "./components/formato.js";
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
```

## Interpelaciones y censuras

```js
const casos = [...b4.datos].sort((a, b) => d3.ascending(a.fecha_presentacion, b.fecha_presentacion));
const eventos = casos.flatMap((c) => c.recorrido.map((e, i) => ({
  caso: etiquetaCaso(c), fecha: aFecha(e.fecha), estado: e.estado_portal || "(sin estado)", detalle: e.detalle,
  resultado: i === c.recorrido.length - 1 ? c.resultado : null
})));
const porCamara = d3.rollups(casos, (v) => v.length, (d) => d.camara).map(([c, n]) => `${CAMARA[c]}: ${n}`).join("; ");
display(tarjeta({
  id: "B4", titulo: "Recorrido de cada interpelación y censura",
  subtitulo: `${casos.length} mociones (${porCamara || "ninguna"}). Cada punto es un movimiento registrado en el portal; al final de cada línea, su resultado.`,
  definicion: b4.definicion,
  grafico: casos.length ? resize((width) => lineaTiempo(eventos, {oscuro, ancho: width, casos: casos.map(etiquetaCaso),
    dominioX: [aFecha("2026-07-27"), aFecha(b4.fecha_corte)], ariaLabel: "Línea de tiempo de interpelaciones y censuras"})) : html`<p>No hay mociones de interpelación o censura en el periodo.</p>`,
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
    <strong>${etiquetaCaso(c)}</strong> — ${c.resultado}<br>
    <span class="corte">Presentada el ${fecha(c.fecha_presentacion)} · ${c.n_firmantes} firmantes${c.n_retiros_firma ? ` y ${c.n_retiros_firma} retiros de firma` : ""}${c.firmas_minimas ? ` · mínimo para presentarla: ${c.firmas_minimas} firmas` : ""} · bancada asignada: ${NOMBRES[c.bancada_id] ?? "sin bancada"} · <a href=${c.url_portal} target="_blank" rel="noopener">Ver en el portal</a></span>
    <details><summary>Sumilla y movimientos (${c.recorrido.length})</summary>
      <p>${c.sumilla}</p>
      <p>${votos}</p>
      <ol>${c.recorrido.map((e) => html`<li><strong>${fecha(e.fecha)}</strong> · ${e.estado_portal || "(sin estado)"}${e.detalle && e.detalle !== c.sumilla ? html`<br><span class="corte">${e.detalle}</span>` : ""}</li>`)}</ol>
    </details>
  </div>`;
});
display(html`<section class="tarjeta"><h3>Detalle de cada caso</h3>${fichas}
  <div class="pie"><p>Fuente: ${b4.fuente}. Corte: ${fechaHora(b4.fecha_corte)}. <a href=${b4.url} target="_blank" rel="noopener">Registro oficial</a> · <a href="./metodologia#B4">¿Cómo se calcula?</a></p></div></section>`);
```

## Invitaciones a ministros

```js
const resumen6 = b6.resumen.map((d) => ({categoria: CAMARA[d.camara], clave: d.camara, valor: d.invitaciones,
  etiqueta: `${d.invitaciones} invitaciones; concurrió en ${d.concurrio}`}));
display(tarjeta({
  id: "B6", titulo: "Mociones de invitación a ministros",
  subtitulo: b6.resumen.map((d) => `${CAMARA[d.camara]}: ${d.invitaciones} invitaciones, ${d.concurrio} con concurrencia registrada`).join(". ") + ".",
  definicion: b6.definicion,
  grafico: resize((width) => barrasH(resumen6, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Invitaciones a ministros por cámara"})),
  nota: b6.notas.join(" "),
  filas: [...b6.datos].sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
  columnas: ["codigo", "camara", "fecha_presentacion", "sumilla", "bancada", "etapa", "concurrio", "fecha_concurrencia", "url_portal"],
  tablaAbierta: true, fuente: b6.fuente, url: b6.url, corte: b6.fecha_corte, colores
}));
```

## Comisiones investigadoras y especiales

```js
const resumen5 = b5.resumen.map((d) => ({categoria: `${d.categoria} (${CAMARA[d.camara]})`, clave: `${d.camara}-${d.categoria}`,
  valor: d.mediana_dias_en_agenda ?? 0,
  etiqueta: d.en_agenda ? `${d.mediana_dias_en_agenda} días (${d.en_agenda} en agenda)` : "ninguna en agenda"}));
display(tarjeta({
  id: "B5", titulo: "Días en la agenda del Pleno (mediana)",
  subtitulo: b5.resumen.map((d) => `${d.categoria}, ${CAMARA[d.camara]}: ${d.mociones} mociones, ${d.en_agenda} en agenda, ${d.aprobadas} aprobadas`).join(". ") + ".",
  definicion: b5.definicion,
  grafico: resize((width) => barrasH(resumen5, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días en agenda de comisiones"})),
  filas: [...b5.datos].sort((a, b) => d3.descending(a.dias_en_agenda ?? -1, b.dias_en_agenda ?? -1)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
  columnas: ["codigo", "camara", "categoria", "fecha_presentacion", "sumilla", "bancada", "etapa", "estado", "dias_en_agenda", "url_portal"],
  fuente: b5.fuente, url: b5.url, corte: b5.fecha_corte, colores
}));
```
