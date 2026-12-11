// Tarjeta de indicador: título, mensaje principal, explicación sencilla del gráfico,
// gráfico, definición exacta y notas (desplegables), vista de tabla y línea de fuente
// con fecha de corte, enlace al registro oficial y "¿Cómo se calcula?".
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";
import {descargarCSV, descargarPNG} from "./exportar.js";
import {fechaHora, fechaHoraCorta, fechaCorta} from "./formato.js";
import {ETIQUETAS, FORMATOS} from "./etiquetas.js";

export function leyenda(items) {
  return html`<div class="leyenda" role="list" aria-label="Leyenda">${items.map(
    (l) => html`<span role="listitem"><i class=${l.punteada ? "punteada" : null} style=${l.punteada ? {color: l.color} : {background: l.color}} aria-hidden="true"></i>${l.etiqueta}</span>`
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

// Línea de fuente compacta (se usa también en tarjetas armadas a mano).
export function pieFuente({fuente, corte, url, ancla, extra}) {
  return html`<p>Fuente: ${fuente}${corte ? html` · Corte: <span title=${fechaHora(corte)}>${fechaHoraCorta(corte)}</span>` : ""}
    ${url ? html` · <a href=${url} target="_blank" rel="noopener">Registro oficial</a>` : ""}
    ${ancla ? html` · <a href=${`./metodologia#${ancla}`}>¿Cómo se calcula?</a>` : ""}${extra ?? ""}</p>`;
}

export function comoLeer(texto) {
  return texto ? html`<div class="como-leer"><b>Cómo leer este gráfico.</b> ${texto}</div>` : "";
}

export function tarjeta({
  id, ancla = id, titulo, subtitulo, explicacion, definicion, grafico, items = [], filas, columnas, formatos,
  nombre = id ?? "datos", fuente, url, corte, colores, nota, tablaAbierta = false, filasVisibles, contexto, clase
}) {
  const archivo = `${nombre}_${fechaCorta(corte)}`;
  let botonPNG = null, botonCSV = null;
  if (grafico && colores) {
    botonPNG = html`<button type="button" title="Descargar el gráfico como imagen">Imagen PNG</button>`;
    // El SVG se busca al hacer clic: los gráficos con resize() se dibujan después.
    const buscarSvg = () => (grafico.tagName?.toLowerCase() === "svg" ? grafico : grafico.querySelector?.("svg"));
    botonPNG.onclick = () => buscarSvg() &&
      descargarPNG(buscarSvg(), {titulo, subtitulo: contexto ?? subtitulo ?? "", fuente, corte: fechaHora(corte), leyenda: items, nombre: archivo, colores});
  }
  if (filas?.length) {
    botonCSV = html`<button type="button" title="Descargar los datos del gráfico">Datos CSV</button>`;
    botonCSV.onclick = () => descargarCSV(filas, archivo, columnas, ETIQUETAS);
  }
  const tabla = filas?.length
    ? html`<details class="mas" open=${tablaAbierta}><summary>Ver los datos en una tabla (${filas.length.toLocaleString("en-US")} filas)</summary>${tablaDatos(filas, {columnas, formatos, filasVisibles})}</details>`
    : "";
  const detalle = definicion || nota
    ? html`<details class="mas"><summary>Definición exacta y notas</summary>
        ${definicion ? html`<p>${definicion}</p>` : ""}${nota ? html`<div>${nota}</div>` : ""}</details>`
    : "";
  return html`<section class=${`tarjeta${clase ? ` ${clase}` : ""}`} id=${id ? `tarjeta-${id}` : null}>
    <h3>${titulo}</h3>
    ${subtitulo ? html`<p class="mensaje">${subtitulo}</p>` : ""}
    ${comoLeer(explicacion)}
    ${items.length > 1 ? leyenda(items) : ""}
    ${grafico ? html`<div class="grafico">${grafico}</div>` : ""}
    <div class="extras">${detalle}${tabla}</div>
    <div class="pie">
      ${pieFuente({fuente, corte, url, ancla})}
      <div class="acciones">${botonPNG}${botonCSV}</div>
    </div>
  </section>`;
}

// Cifra principal (tarjeta azul marino): valor, detalle, comparación, gráfico mínimo
// opcional y, al desplegar, la definición exacta con su fuente, corte y enlaces.
export function cifra({etiqueta, valor, detalle, comparacion, chispa, definicion, fuente, url, corte, ancla}) {
  return html`<section class="cifra" aria-label=${etiqueta}>
    <p class="cifra-etiqueta">${etiqueta}</p>
    <p class="cifra-valor">${valor}</p>
    ${detalle ? html`<p class="cifra-detalle">${detalle}</p>` : ""}
    ${chispa ? html`<div class="chispa">${chispa}</div>` : ""}
    ${comparacion ? html`<p class="cifra-comparacion">${comparacion}</p>` : ""}
    <details><summary>¿Qué mide esta cifra?</summary>
      <p>${definicion}</p>
      <p>Fuente: ${fuente}. Corte: ${fechaHora(corte)}.
        ${url ? html`<a href=${url} target="_blank" rel="noopener">Registro oficial</a> · ` : ""}<a href=${`./metodologia#${ancla}`}>¿Cómo se calcula?</a></p>
    </details>
  </section>`;
}

// Cabecera azul de cada página: título, una frase y fichas (corte, alcance).
export function cabecera({titulo, texto, chips = []}) {
  return html`<header class="cabecera"><h1>${titulo}</h1>${texto ? html`<p>${texto}</p>` : ""}
    ${chips.length ? html`<div class="chips">${chips.filter(Boolean).map((c) => html`<span class="chip">${c}</span>`)}</div>` : ""}</header>`;
}
