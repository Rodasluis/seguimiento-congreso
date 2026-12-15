// Configuración del sitio (Observable Framework).
import {existsSync} from "node:fs";

// Menú superior. Solo se listan las páginas que existen.
const MENU = [
  {name: "Inicio", path: "/index", href: "./"},
  {name: "Propuestas", path: "/propuestas"},
  {name: "Mociones", path: "/mociones"},
  {name: "Control político", path: "/control-politico"},
  {name: "Votaciones", path: "/votaciones"},
  {name: "Diputados y senadores", path: "/congresistas"},
  {name: "Comparación 2021-2026", path: "/comparacion"}
].filter((p) => existsSync(new URL(`./src${p.path}.md`, import.meta.url)));

const LOGO = `<svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><rect x="1.5" y="9" width="3" height="5.5" rx="1" fill="currentColor"/><rect x="6.5" y="5.5" width="3" height="9" rx="1" fill="currentColor"/><rect x="11.5" y="1.5" width="3" height="13" rx="1" fill="currentColor"/></svg>`;

// Tipografía Geist (SIL Open Font License 1.1; licencia en site/fuentes/). postbuild.mjs copia el
// archivo a dist/fuentes/ con nombre estable; aquí se declara con la ruta relativa de cada página.
// En la vista previa (npm run dev) no se sirve y el sitio usa la tipografía del sistema.
function cabeza({path}) {
  const raiz = "../".repeat(Math.max(0, path.split("/").length - 2)) || "./";
  return `<meta name="description" content="Tablero independiente sobre la actividad del Congreso bicameral del Perú 2026-2031: propuestas legislativas, mociones y control político, con fuente y fecha de corte en cada cifra.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='3.5' fill='%230a0a0a'/%3E%3Crect x='3' y='8.5' width='2.4' height='4.5' rx='.8' fill='%23fafafa'/%3E%3Crect x='6.8' y='5.8' width='2.4' height='7.2' rx='.8' fill='%23fafafa'/%3E%3Crect x='10.6' y='3' width='2.4' height='10' rx='.8' fill='%2310b981'/%3E%3C/svg%3E">
<style>@font-face{font-family:"Geist";font-style:normal;font-weight:100 900;font-display:swap;src:url("${raiz}fuentes/geist-latin.woff2") format("woff2")}</style>
<script type="module">const m=document.querySelector(".menu"),a=m?.querySelector("[aria-current]");if(a)m.scrollLeft=a.offsetLeft-(m.clientWidth-a.offsetWidth)/2;</script>`;
}

// Los enlaces relativos del encabezado se reescriben según la profundidad de cada página.
function encabezado({path}) {
  const actual = path === "/" ? "/index" : path;
  const enlaces = MENU.map((p) => {
    // Los textos completos cuelgan de Mociones (mociones) y de Propuestas (leyes publicadas).
    const activo = actual === p.path || (p.path === "/mociones" && actual.startsWith("/textos/mociones/"))
      || (p.path === "/propuestas" && actual.startsWith("/textos/leyes/"));
    return `<a href="${p.href ?? `.${p.path}`}"${activo ? ` aria-current="page"` : ""}>${p.name}</a>`;
  }).join("");
  return `<div class="barra">
  <a class="marca" href="./" aria-label="Congreso 2026-2031, inicio">${LOGO}<span>Congreso 2026-2031</span></a>
  <nav class="menu" aria-label="Secciones">${enlaces}</nav>
</div>`;
}

export default {
  title: "Tablero del Congreso 2026-2031",
  root: "src",
  output: "dist",
  pages: MENU.filter((p) => p.path !== "/index").map(({name, path}) => ({name, path})),
  // Sin barra lateral: el menú va arriba y el contenido usa todo el ancho.
  sidebar: false,
  // Claro u oscuro según la preferencia del sistema del lector.
  theme: ["air", "near-midnight"],
  style: "estilo.css",
  globalStylesheets: [],
  toc: {show: false, label: "En esta página"},
  pager: false,
  search: false,
  head: cabeza,
  header: encabezado,
  footer: `<div class="pie-sitio">
  <p>Proyecto independiente, no afiliado al Congreso de la República. Datos públicos del Congreso; código MIT, datos CC BY 4.0.</p>
  <div class="enlaces"><a href="./#metodologia">Cómo se elaboró</a><a href="./descargas/propuestas-legislativas-2026-2031.xlsx">Propuestas (Excel)</a><a href="./descargas/mociones-2026-2031.xlsx">Mociones (Excel)</a><a href="https://github.com/Rodasluis/seguimiento-congreso" target="_blank" rel="noopener">Código y datos</a></div>
</div>`
};
