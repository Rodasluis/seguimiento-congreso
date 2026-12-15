// Piezas comunes de las páginas: tarjeta de indicador, cifra principal, línea de fuente, cabecera
// y botón de información. La tarjeta muestra el título, una frase con el hallazgo, el gráfico y,
// al pie, la fuente con su fecha de corte, el enlace al registro oficial y el botón "Exportar
// datos" (CSV). La definición exacta, sus notas y la fuente completa se abren con el botón de
// información (ⓘ) de cada tarjeta y de cada cifra.
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";
import {descargarCSV} from "./exportar.js";
import {fechaHora, fechaHoraCorta, fechaCorta} from "./formato.js";
import {ETIQUETAS, FORMATOS} from "./etiquetas.js";

const iconoInfo = () => html`<svg viewBox="0 0 16 16" width="16" height="16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="6.4" stroke="currentColor" stroke-width="1.3"/><path d="M8 7.3v3.9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="4.9" r="0.95" fill="currentColor"/></svg>`;
const iconoDescarga = () => html`<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v8M4.8 7.6 8 10.8l3.2-3.2M3 13.2h10"/></svg>`;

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

// Nombre breve de la fuente para la línea al pie; el nombre completo va en el panel de información.
export function fuenteCorta(fuente) {
  const f = String(fuente ?? "");
  const partes = [];
  if (/SPLEY|proposiciones/i.test(f)) partes.push("SPLEY");
  if (/^Actas/i.test(f)) partes.push("Actas del Pleno");
  else if (/mociones/i.test(f)) partes.push("Portal de mociones");
  if (/ADLP|Archivo Digital/i.test(f)) partes.push("ADLP");
  if (/Estad[ií]stica/i.test(f)) partes.push("Área de Estadística del Congreso");
  if (/Constituci[oó]n/i.test(f)) partes.push("Constitución y Reglamento de la Cámara de Diputados");
  return partes.length ? partes.join(", ") : f;
}

// Línea de fuente: fuente, fecha de corte y enlace al registro oficial.
export function pieFuente({fuente, corte, url, extra}) {
  return html`<p>Fuente: <span title=${fuente}>${fuenteCorta(fuente)}</span>${corte ? html` · Corte: <span title=${fechaHora(corte)}>${fechaHoraCorta(corte)}</span>` : ""}${
    url ? html` · <a href=${url} target="_blank" rel="noopener">Registro oficial</a>` : ""}${extra ?? ""}</p>`;
}

// Panel flotante único para la información de tarjetas y cifras: se coloca junto al botón que lo
// abre y se cierra con Escape, al pulsar fuera o al desplazar la página.
let panel = null;
let abiertoPor = null;
function cerrarPanel() {
  if (!panel || !abiertoPor) return;
  panel.hidden = true;
  abiertoPor.setAttribute("aria-expanded", "false");
  abiertoPor = null;
}
function prepararPanel() {
  if (panel) return panel;
  panel = document.createElement("div");
  panel.id = "info-panel";
  panel.className = "info-panel";
  panel.setAttribute("role", "note");
  panel.hidden = true;
  document.body.append(panel);
  document.addEventListener("click", (e) => {
    if (abiertoPor && !panel.contains(e.target) && !abiertoPor.contains(e.target)) cerrarPanel();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !abiertoPor) return;
    const boton = abiertoPor;
    cerrarPanel();
    boton.focus();
  });
  addEventListener("scroll", (e) => { if (e.target !== panel && !panel.contains(e.target)) cerrarPanel(); }, {passive: true, capture: true});
  addEventListener("resize", cerrarPanel);
  return panel;
}
function colocarPanel(boton) {
  const r = boton.getBoundingClientRect();
  const anchoVista = document.documentElement.clientWidth;
  const ancho = Math.min(440, anchoVista - 24);
  panel.style.width = `${ancho}px`;
  panel.style.left = `${Math.max(12, Math.min(r.right - ancho, anchoVista - ancho - 12))}px`;
  panel.style.maxHeight = "";
  const barra = document.querySelector("#observablehq-header")?.getBoundingClientRect();
  const techo = Math.max(0, barra?.bottom ?? 0) + 8;
  const alto = panel.offsetHeight, abajo = innerHeight - r.bottom - 20, arriba = r.top - 8 - techo;
  if (alto <= abajo || abajo >= arriba) {
    panel.style.top = `${r.bottom + 8}px`;
    panel.style.maxHeight = `${Math.max(140, abajo)}px`;
  } else {
    panel.style.top = `${Math.max(techo, r.top - 8 - Math.min(alto, arriba))}px`;
    panel.style.maxHeight = `${arriba}px`;
  }
}

// Botón de información: abre un panel con la definición exacta, las notas y la fuente completa
// (nombre oficial, fecha y hora de corte y enlace al registro).
export function info({definicion, nota, fuente, corte, url, rotulo = "Definición"} = {}) {
  if (!definicion && !nota && !fuente) return "";
  const boton = html`<button type="button" class="info" aria-label="Definición y fuente" title="Definición y fuente" aria-expanded="false" aria-controls="info-panel">${iconoInfo()}</button>`;
  boton.onclick = () => {
    prepararPanel();
    if (abiertoPor === boton) return cerrarPanel();
    cerrarPanel();
    panel.replaceChildren(html`<div>
      ${definicion ? html`<p class="info-rotulo">${rotulo}</p><p>${definicion}</p>` : ""}
      ${nota ? html`<div class="info-nota">${nota}</div>` : ""}
      ${fuente ? html`<p class="info-fuente">Fuente: ${fuente}${/[.!?]$/.test(String(fuente)) ? "" : "."}${corte ? ` Corte: ${fechaHora(corte)}.` : ""}${
        url ? html` <a href=${url} target="_blank" rel="noopener">Registro oficial</a>` : ""}</p>` : ""}
    </div>`);
    panel.hidden = false;
    panel.scrollTop = 0;
    abiertoPor = boton;
    boton.setAttribute("aria-expanded", "true");
    colocarPanel(boton);
  };
  return boton;
}

// Título de una tarjeta con su botón de información a la derecha.
export function encabezadoTarjeta(titulo, datosInfo, {nivel = 3} = {}) {
  const h = nivel === 2 ? html`<h2>${titulo}</h2>` : html`<h3>${titulo}</h3>`;
  return html`<div class="tarjeta-cab">${h}${datosInfo ? info(datosInfo) : ""}</div>`;
}

// Botón "Exportar datos": descarga en CSV las filas del gráfico o de la tabla.
export function botonExportar(filas, archivo, columnas, etiquetas = ETIQUETAS) {
  if (!filas?.length) return "";
  const b = html`<button type="button" class="exportar" title="Descargar estos datos en CSV">${iconoDescarga()}Exportar datos</button>`;
  b.onclick = () => descargarCSV(filas, archivo, columnas, etiquetas);
  return b;
}

export function tarjeta({
  id, titulo, subtitulo, definicion, nota, grafico, items = [], filas, columnas,
  nombre = id ?? "datos", fuente, url, corte, clase
}) {
  return html`<section class=${`tarjeta${clase ? ` ${clase}` : ""}`} id=${id ? `tarjeta-${id}` : null}>
    ${encabezadoTarjeta(titulo, {definicion, nota, fuente, corte, url})}
    ${subtitulo ? html`<p class="mensaje">${subtitulo}</p>` : ""}
    ${items.length > 1 ? leyenda(items) : ""}
    ${grafico ? html`<div class="grafico">${grafico}</div>` : ""}
    <div class="pie">
      ${pieFuente({fuente, corte, url})}
      <div class="acciones">${botonExportar(filas, `${nombre}_${fechaCorta(corte)}`, columnas)}</div>
    </div>
  </section>`;
}

// Cifra principal: etiqueta, valor, detalle y, si hay, comparación. La definición exacta y la
// fuente con su corte se abren con el botón de información.
export function cifra({etiqueta, valor, detalle, comparacion, definicion, nota, fuente, url, corte}) {
  return html`<section class="cifra" aria-label=${etiqueta}>
    <div class="cifra-cab"><p class="cifra-etiqueta">${etiqueta}</p>${info({definicion, nota, fuente, corte, url})}</div>
    <p class="cifra-valor">${valor}</p>
    ${detalle ? html`<p class="cifra-detalle">${detalle}</p>` : ""}
    ${comparacion ? html`<p class="cifra-comparacion">${comparacion}</p>` : ""}
  </section>`;
}

// Cabecera de cada página: título, una frase, la fecha de corte y, si hay, las bases en Excel.
export function cabecera({titulo, texto, corte, enlaces = []}) {
  return html`<header class="cabecera">
    <div class="cabecera-texto"><h1>${titulo}</h1>${texto ? html`<p>${texto}</p>` : ""}</div>
    <div class="cabecera-meta">${corte ? html`<span class="corte" title=${fechaHora(corte)}>Corte: ${fechaHoraCorta(corte)}</span>` : ""}${
      enlaces.filter(Boolean).map((e) => html`<a class="boton" href=${e.href} download=${e.descarga ? "" : null}>${iconoDescarga()}${e.texto}</a>`)}</div>
  </header>`;
}
