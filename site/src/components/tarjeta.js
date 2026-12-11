// Tarjeta de indicador: título, definición exacta, gráfico, vista de tabla y
// línea de fuente con fecha de corte, enlace al registro y "¿Cómo se calcula?".
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";
import {descargarCSV, descargarPNG} from "./exportar.js";
import {fechaHora, fechaCorta} from "./formato.js";
import {ETIQUETAS, FORMATOS} from "./etiquetas.js";

export function leyenda(items) {
  return html`<div class="leyenda" role="list" aria-label="Leyenda">${items.map(
    (l) => html`<span role="listitem"><i style=${{background: l.color}} aria-hidden="true"></i>${l.etiqueta}</span>`
  )}</div>`;
}

export function tablaDatos(filas, {columnas, formatos = {}, filasVisibles = 12} = {}) {
  const cols = columnas ?? Object.keys(filas[0] ?? {});
  return Inputs.table(filas, {
    columns: cols,
    header: Object.fromEntries(cols.map((c) => [c, ETIQUETAS[c] ?? c])),
    format: {...Object.fromEntries(cols.filter((c) => FORMATOS[c]).map((c) => [c, FORMATOS[c]])), ...formatos},
    rows: filasVisibles,
    layout: "auto",
    select: false
  });
}

export function tarjeta({
  id, ancla = id, titulo, subtitulo, definicion, grafico, items = [], filas, columnas, formatos,
  nombre = id ?? "datos", fuente, url, corte, colores, nota, tablaAbierta = false, filasVisibles, contexto
}) {
  const archivo = `${nombre}_${fechaCorta(corte)}`;
  let botonPNG = null, botonCSV = null;
  if (grafico && colores) {
    botonPNG = html`<button type="button">Descargar imagen (PNG)</button>`;
    // El SVG se busca al hacer clic: los gráficos con resize() se dibujan después.
    const buscarSvg = () => (grafico.tagName?.toLowerCase() === "svg" ? grafico : grafico.querySelector?.("svg"));
    botonPNG.onclick = () => buscarSvg() &&
      descargarPNG(buscarSvg(), {titulo, subtitulo: contexto ?? subtitulo ?? "", fuente, corte: fechaHora(corte), leyenda: items, nombre: archivo, colores});
  }
  if (filas?.length) {
    botonCSV = html`<button type="button">Descargar datos (CSV)</button>`;
    botonCSV.onclick = () => descargarCSV(filas, archivo, columnas, ETIQUETAS);
  }
  const tabla = filas?.length
    ? html`<details open=${tablaAbierta}><summary>Ver como tabla (${filas.length.toLocaleString("en-US")} filas)</summary>${tablaDatos(filas, {columnas, formatos, filasVisibles})}</details>`
    : "";
  return html`<section class="tarjeta" id=${id ? `tarjeta-${id}` : null}>
    <h3>${titulo}</h3>
    ${subtitulo ? html`<p class="definicion"><strong>${subtitulo}</strong></p>` : ""}
    ${definicion ? html`<p class="definicion">${definicion}</p>` : ""}
    ${items.length > 1 ? leyenda(items) : ""}
    ${grafico ? html`<div class="grafico">${grafico}</div>` : ""}
    ${nota ? html`<div class="definicion">${nota}</div>` : ""}
    ${tabla}
    <div class="pie">
      <p>Fuente: ${fuente}. Corte: ${fechaHora(corte)}.
        ${url ? html`<a href=${url} target="_blank" rel="noopener">Registro oficial</a> ·` : ""}
        ${ancla ? html`<a href=${`./metodologia#${ancla}`}>¿Cómo se calcula?</a>` : ""}</p>
      <div class="acciones">${botonPNG}${botonCSV}</div>
    </div>
  </section>`;
}

// Cifra destacada de la portada, con definición, fuente, corte y enlaces.
export function cifra({etiqueta, valor, detalle, comparacion, definicion, fuente, url, corte, ancla}) {
  return html`<section class="tarjeta" aria-label=${etiqueta}>
    <p class="cifra-etiqueta">${etiqueta}</p>
    <p class="cifra-valor">${valor}</p>
    ${detalle ? html`<p class="cifra-detalle">${detalle}</p>` : ""}
    ${comparacion ? html`<p class="cifra-comparacion">${comparacion}</p>` : ""}
    <p class="definicion">${definicion}</p>
    <div class="pie"><p>Fuente: ${fuente}. Corte: ${fechaHora(corte)}.
      <a href=${url} target="_blank" rel="noopener">Registro oficial</a> · <a href=${`./metodologia#${ancla}`}>¿Cómo se calcula?</a></p></div>
  </section>`;
}
