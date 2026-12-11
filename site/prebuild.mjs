// Genera una página del sitio por cada texto extraído (content/*), para leerlo y para que
// Pagefind lo indexe. Las páginas van a src/textos/ (no se versionan: se regeneran siempre).
import {readFileSync, writeFileSync, mkdirSync, rmSync, existsSync, readdirSync, copyFileSync, statSync} from "node:fs";
import {join, dirname} from "node:path";
import {fileURLToPath} from "node:url";

const SITIO = dirname(fileURLToPath(import.meta.url));
const RAIZ = join(SITIO, "..");
const DESTINO = join(SITIO, "src", "textos");
const indice = join(RAIZ, "data", "gold", "textos.json");

rmSync(DESTINO, {recursive: true, force: true});

// Bases en Excel (comando "pipeline excel"): se copian a src/descargas/ para que Framework las publique.
const EXPORTES = join(RAIZ, "data", "exportes");
const DESCARGAS = join(SITIO, "src", "descargas");
rmSync(DESCARGAS, {recursive: true, force: true});
mkdirSync(DESCARGAS, {recursive: true});
const libros = existsSync(EXPORTES) ? readdirSync(EXPORTES).filter((n) => n.endsWith(".xlsx")).sort() : [];
for (const n of libros) copyFileSync(join(EXPORTES, n), join(DESCARGAS, n));
writeFileSync(join(DESCARGAS, "indice.json"), JSON.stringify(libros.map((n) => ({archivo: n, bytes: statSync(join(EXPORTES, n)).size}))));
console.log(`prebuild: ${libros.length} bases en Excel copiadas a src/descargas/.`);

if (!existsSync(indice)) {
  console.log("prebuild: no hay data/gold/textos.json; no se generan páginas de textos.");
  process.exit(0);
}
const {datos} = JSON.parse(readFileSync(indice, "utf-8"));
const METODO = {texto: "Texto del PDF", ocr: "OCR", mixto: "Texto y OCR", "sin texto": "Sin texto"};
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const fecha = (iso) => (iso ? iso.split("-").reverse().join("/") : "—");
// Documentos que comparten el mismo PDF (p. ej. las leyes de presupuesto, publicadas en una
// sola separata de El Peruano): el texto se publica e indexa una vez y los demás enlazan a él.
const shaDe = (d) => {
  const archivo = join(RAIZ, d.ruta_md);
  if (!existsSync(archivo)) return null;
  return readFileSync(archivo, "utf-8").match(/^sha256_pdf: (\w+)/m)?.[1] ?? null;
};
const grupos = new Map();
for (const d of datos) {
  const sha = shaDe(d);
  if (sha) grupos.set(sha, [...(grupos.get(sha) ?? []), d]);
}
const ruta = (d) => (d.tipo === "ley" ? `leyes/${d.id}` : `mociones/${d.codigo}`);
let n = 0, enlazadas = 0;
for (const d of datos) {
  const archivo = join(RAIZ, d.ruta_md);
  if (!existsSync(archivo)) continue;
  const hermanos = grupos.get(shaDe(d)) ?? [d];
  const principal = hermanos[0];
  const esLey = d.tipo === "ley";
  if (principal !== d) {
    const t = esLey ? `Ley ${d.numero_ley}` : `Moción ${d.codigo}`;
    const tp = principal.tipo === "ley" ? `Ley ${principal.numero_ley}` : `Moción ${principal.codigo}`;
    mkdirSync(join(DESTINO, esLey ? "leyes" : "mociones"), {recursive: true});
    writeFileSync(join(DESTINO, `${ruta(d)}.md`), `---
title: "${t}"
toc: false
---

# ${esc(t)}

<p><strong>${esLey ? "Título" : "Sumilla"}:</strong> ${esc(d.titulo)}</p>

<p>${esLey ? `El PDF oficial de esta ley es el mismo que el de la ${esc(tp)} (una sola publicación de El Peruano con varias normas).` : `El portal de mociones adjunta a esta moción el mismo PDF que a la ${esc(tp)}.`} Su texto se muestra una vez: <a href="../${ruta(principal)}">ver el texto en la página de la ${esc(tp)}</a>.</p>

<p class="corte"><a href="${esc(d.url_registro)}" target="_blank" rel="noopener">${esLey ? "Ver en el Archivo Digital de la Legislación" : "Ver en el portal de mociones"}</a> · <a href="${esc(d.url_pdf)}" target="_blank" rel="noopener">PDF oficial</a></p>
`);
    enlazadas++;
    continue;
  }
  const texto = readFileSync(archivo, "utf-8");
  // El OCR deja URL rotas como "https -//dominio": el enlazado automático las convertiría en
  // enlaces relativos al sitio. Un espacio de ancho cero entre las barras lo evita sin cambiar el texto visible.
  const cuerpo = texto.replace(/^---\n[\s\S]*?\n---\n/, "").replace(/(^|[^:])\/\//gm, "$1/\u200b/");
  const otros = hermanos.slice(1).map((h) => (h.tipo === "ley" ? h.numero_ley : h.codigo));
  const titulo = esLey
    ? `Ley ${d.numero_ley}${otros.length ? ` (misma publicación que la${otros.length > 1 ? "s" : ""} ley${otros.length > 1 ? "es" : ""} ${otros.join(" y ")})` : ""}`
    : `Moción ${d.codigo}${otros.length ? ` (el portal adjunta el mismo PDF a la${otros.length > 1 ? "s" : ""} moci${otros.length > 1 ? "ones" : "ón"} ${otros.join(" y ")})` : ""}`;
  const carpeta = esLey ? "leyes" : "mociones";
  const nombre = esLey ? d.id : d.codigo;
  const ocr = d.metodo === "ocr" || d.metodo === "mixto";
  const meta = esLey
    ? `Publicada en El Peruano el ${fecha(d.fecha_publicacion)}${d.propuestas?.length ? ` · Propuesta${d.propuestas.length > 1 ? "s" : ""}: ${d.propuestas.join(", ")}` : ""}`
    : `${d.camara_nombre} · ${d.categoria} · Presentada el ${fecha(d.fecha_presentacion)} · Etapa al corte: ${d.etapa}`;
  const pagina = `---
title: "${titulo.replace(/"/g, "'")}"
toc: false
---

<div class="documento" data-pagefind-body>

<h1 data-pagefind-meta="title">${esc(titulo)}</h1>

<p class="corte">${esc(meta)}</p>

<p><strong>${esLey ? "Título" : "Sumilla"}:</strong> <span data-pagefind-meta="sumilla">${esc(d.titulo)}</span></p>

<p class="corte"><span class="${ocr ? "marca-ocr" : "etiqueta-metodo"}">${esc(METODO[d.metodo] ?? d.metodo)}</span> · ${d.paginas} página${d.paginas === 1 ? "" : "s"}${d.paginas_ocr ? ` (${d.paginas_ocr} con OCR)` : ""} · <a href="${esc(d.url_registro)}" target="_blank" rel="noopener">${esLey ? "Ver en el Archivo Digital de la Legislación" : "Ver en el portal de mociones"}</a> · <a href="${esc(d.url_pdf)}" target="_blank" rel="noopener">PDF oficial</a> · <a href="../../buscar#calidad">Cómo se extrajo</a></p>

<span hidden data-pagefind-filter="tipo">${esLey ? "Ley" : "Moción"}</span>
<span hidden data-pagefind-filter="metodo">${esc(METODO[d.metodo] ?? d.metodo)}</span>
${esLey ? "" : `<span hidden data-pagefind-filter="camara">${esc(d.camara_nombre)}</span>\n<span hidden data-pagefind-filter="categoria">${esc(d.categoria)}</span>`}
<span hidden data-pagefind-meta="fecha">${esc(d.fecha_presentacion ?? d.fecha_publicacion ?? "")}</span>
<span hidden data-pagefind-meta="metodo">${esc(d.metodo)}</span>

<p class="corte">Fuente: ${esLey ? "Archivo Digital de la Legislación del Perú (ADLP), Congreso de la República; texto publicado en El Peruano" : "Portal de mociones (SMOCIONES), Congreso de la República"}. Texto extraído del PDF oficial por el tablero; ante cualquier duda, prevalece el PDF.</p>

<hr>

${cuerpo}

</div>
`;
  mkdirSync(join(DESTINO, carpeta), {recursive: true});
  writeFileSync(join(DESTINO, carpeta, `${nombre}.md`), pagina);
  n++;
}
console.log(`prebuild: ${n} páginas de textos generadas en src/textos/ (${enlazadas} enlazan a un PDF ya publicado).`);
