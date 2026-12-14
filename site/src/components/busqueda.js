// Búsqueda en el texto completo de las mociones y de las leyes publicadas, con el índice Pagefind
// que se genera al construir el sitio (no existe en la vista previa local: entonces solo se busca
// en los títulos y sumillas). Se usa desde los filtros de las páginas Propuestas y Mociones.
import {html} from "npm:htl";

let indice = null;
function cargarIndice() {
  indice ??= import(new URL("./pagefind/pagefind.js", document.baseURI).href)
    .then(async (pf) => {
      await pf.options({excerptLength: 26});
      await pf.init();
      return pf;
    })
    .catch(() => null);
  return indice;
}

// Sin tildes ni mayúsculas, para comparar textos.
export const normalizar = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

const idDeUrl = (url) => decodeURIComponent(url.match(/textos\/(?:mociones|leyes)\/([^/?#]+?)(?:\.html)?(?:[?#]|$)/)?.[1] ?? "");

// Devuelve {disponible, total, resultados: [{id, url, titulo, extracto, ocr}]}.
// `tipo` es el filtro del índice: "Moción" o "Ley".
export async function buscarEnTextos(consulta, tipo, {maximo = 300} = {}) {
  const q = consulta?.trim();
  if (!q) return {disponible: true, total: 0, resultados: []};
  const pf = await cargarIndice();
  if (!pf) return {disponible: false, total: 0, resultados: []};
  const r = await pf.debouncedSearch(q, {filters: {tipo}}, 250);
  if (!r) return {disponible: true, total: 0, resultados: []};
  const datos = (await Promise.all(r.results.slice(0, maximo).map((x) => x.data()))).filter((d) => coincideDeVerdad(d.excerpt, q));
  return {
    disponible: true,
    total: datos.length,
    resultados: datos.map((d) => ({
      id: idDeUrl(d.url), url: d.url, titulo: d.meta.title, extracto: d.excerpt,
      ocr: d.meta.metodo === "ocr" || d.meta.metodo === "mixto"
    }))
  };
}

// Pagefind tolera errores de escritura y, en textos con OCR, empareja palabras sin relación
// ("zzzxq" con "yymymwy"). Se conserva un resultado solo si alguna palabra resaltada empieza
// como alguna palabra buscada (admite plurales y variantes: "ministro" → "ministros").
function coincideDeVerdad(extractoHtml, consulta) {
  const palabras = normalizar(consulta).split(/[^\p{L}\p{N}]+/u).filter((w) => w.length >= 2);
  if (!palabras.length) return true;
  const marcas = [...String(extractoHtml).matchAll(/<mark>(.*?)<\/mark>/g)].map((m) => normalizar(m[1]).replace(/[^\p{L}\p{N}]/gu, ""));
  return palabras.some((w) => {
    const raiz = w.slice(0, Math.min(w.length, Math.max(4, w.length - 2)));
    return marcas.some((m) => m.startsWith(raiz) || (m.length >= 4 && w.startsWith(m)));
  });
}

// Extracto con las coincidencias resaltadas (Pagefind escapa el texto y solo agrega <mark>).
export function extracto(htmlTexto) {
  const span = document.createElement("span");
  span.className = "extracto";
  span.innerHTML = htmlTexto;
  return span;
}

// Lista compacta de coincidencias en el texto completo.
export function listaCoincidencias(busqueda, {consulta, max = 8, nombre = "textos"}) {
  if (!busqueda?.resultados.length) return "";
  return html`<div class="coincidencias">
    <p class="coincidencias-titulo">«${consulta}» aparece en el texto completo de ${busqueda.total} ${nombre}${busqueda.total > max ? `; se muestran ${max}` : ""}:</p>
    <ul>${busqueda.resultados.slice(0, max).map((r) => html`<li><a href=${r.url}>${r.titulo}</a>${r.ocr ? html` <span class="marca-ocr" title="Texto obtenido por reconocimiento óptico de caracteres: puede contener errores">OCR</span>` : ""}<br>${extracto(r.extracto)}</li>`)}</ul>
  </div>`;
}
