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

const LOGO = `<svg viewBox="0 0 16 16" width="22" height="22" aria-hidden="true"><rect x="1" y="9" width="3" height="6" rx="1" fill="currentColor" opacity="0.55"/><rect x="6.5" y="5" width="3" height="10" rx="1" fill="currentColor" opacity="0.8"/><rect x="12" y="1" width="3" height="14" rx="1" fill="currentColor"/></svg>`;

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
  <a class="marca" href="./">${LOGO}<span>Congreso 2026-2031<small>Tablero de seguimiento</small></span></a>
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
  head: `<meta name="description" content="Tablero independiente sobre la actividad del Congreso bicameral del Perú 2026-2031: propuestas legislativas, mociones y control político, con fuente y fecha de corte en cada cifra.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect x='1' y='9' width='3' height='6' rx='1' fill='%23257de0'/%3E%3Crect x='6.5' y='5' width='3' height='10' rx='1' fill='%23257de0'/%3E%3Crect x='12' y='1' width='3' height='14' rx='1' fill='%23257de0'/%3E%3C/svg%3E">`,
  header: encabezado,
  footer: `<div class="pie-sitio">
  <p><strong>Tablero del Congreso 2026-2031.</strong> Proyecto independiente: no está afiliado al Congreso de la República ni habla en su nombre.</p>
  <p>Datos públicos del Congreso (SPLEY, portal de mociones y Archivo Digital de la Legislación). Cada cifra indica su fecha de corte. Código bajo licencia MIT; datos derivados bajo CC BY 4.0.</p>
  <p><a href="./#metodologia">Cómo se elaboró</a> · <a href="./descargas/propuestas-legislativas-2026-2031.xlsx">Base de propuestas (Excel)</a> · <a href="./descargas/mociones-2026-2031.xlsx">Base de mociones (Excel)</a> · <a href="https://github.com/Rodasluis/seguimiento-congreso" target="_blank" rel="noopener">Código y datos</a></p>
</div>`
};
