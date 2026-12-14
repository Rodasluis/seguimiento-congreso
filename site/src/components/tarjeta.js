// Piezas comunes de las páginas: tarjeta de indicador, cifra principal, línea de fuente y cabecera.
// La tarjeta muestra el título, una frase con el hallazgo, la definición exacta y sus notas en un
// recuadro, el gráfico y, al pie, la fuente con fecha de corte, el enlace al registro oficial y el
// botón "Exportar datos" (CSV con los datos del gráfico).
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";
import {descargarCSV} from "./exportar.js";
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

// Línea de fuente compacta: fuente, fecha de corte y enlace al registro oficial.
export function pieFuente({fuente, corte, url, extra}) {
  return html`<p>Fuente: ${fuente}${corte ? html` · Corte: <span title=${fechaHora(corte)}>${fechaHoraCorta(corte)}</span>` : ""}
    ${url ? html` · <a href=${url} target="_blank" rel="noopener">Registro oficial</a>` : ""}${extra ?? ""}</p>`;
}

// Recuadro con la definición exacta del indicador y sus notas.
export function recuadro(definicion, nota) {
  if (!definicion && !nota) return "";
  return html`<div class="recuadro">${definicion ? html`<p>${definicion}</p>` : ""}${nota ? html`<div class="recuadro-nota">${nota}</div>` : ""}</div>`;
}

// Botón "Exportar datos": descarga en CSV las filas del gráfico o de la tabla.
export function botonExportar(filas, archivo, columnas, etiquetas = ETIQUETAS) {
  if (!filas?.length) return "";
  const b = html`<button type="button" class="exportar" title="Descargar estos datos en CSV">Exportar datos</button>`;
  b.onclick = () => descargarCSV(filas, archivo, columnas, etiquetas);
  return b;
}

export function tarjeta({
  id, titulo, subtitulo, definicion, nota, grafico, items = [], filas, columnas,
  nombre = id ?? "datos", fuente, url, corte, clase
}) {
  return html`<section class=${`tarjeta${clase ? ` ${clase}` : ""}`} id=${id ? `tarjeta-${id}` : null}>
    <h3>${titulo}</h3>
    ${subtitulo ? html`<p class="mensaje">${subtitulo}</p>` : ""}
    ${recuadro(definicion, nota)}
    ${items.length > 1 ? leyenda(items) : ""}
    ${grafico ? html`<div class="grafico">${grafico}</div>` : ""}
    <div class="pie">
      ${pieFuente({fuente, corte, url})}
      <div class="acciones">${botonExportar(filas, `${nombre}_${fechaCorta(corte)}`, columnas)}</div>
    </div>
  </section>`;
}

// Cifra principal (tarjeta azul marino): valor, detalle, comparación, gráfico mínimo
// opcional y, al desplegar, la definición exacta con su fuente, corte y registro oficial.
export function cifra({etiqueta, valor, detalle, comparacion, chispa, definicion, fuente, url, corte}) {
  return html`<section class="cifra" aria-label=${etiqueta}>
    <p class="cifra-etiqueta">${etiqueta}</p>
    <p class="cifra-valor">${valor}</p>
    ${detalle ? html`<p class="cifra-detalle">${detalle}</p>` : ""}
    ${chispa ? html`<div class="chispa">${chispa}</div>` : ""}
    ${comparacion ? html`<p class="cifra-comparacion">${comparacion}</p>` : ""}
    <details><summary>Definición y fuente</summary>
      <p>${definicion}</p>
      <p>Fuente: ${fuente}. Corte: ${fechaHora(corte)}.${url ? html` <a href=${url} target="_blank" rel="noopener">Registro oficial</a>` : ""}</p>
    </details>
  </section>`;
}

// Cabecera de cada página: título, una frase, la fecha de corte y, si hay, enlaces de descarga.
export function cabecera({titulo, texto, corte, enlaces = []}) {
  return html`<header class="cabecera"><h1>${titulo}</h1>${texto ? html`<p>${texto}</p>` : ""}
    <div class="chips">${corte ? html`<span class="chip">Corte: ${fechaHoraCorta(corte)}</span>` : ""}${enlaces.filter(Boolean).map((e) =>
      html`<a class="chip chip-enlace" href=${e.href} download=${e.descarga ? "" : null}>${e.texto}</a>`)}</div></header>`;
}
