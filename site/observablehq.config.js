// Configuración del sitio (Observable Framework).
import {existsSync} from "node:fs";
// Los datos salen de ../data/gold mediante los cargadores de src/data.
export default {
  title: "Tablero del Congreso 2026-2031",
  root: "src",
  output: "dist",
  // Solo se listan las páginas que existen (las de fases posteriores se agregan al crearse).
  pages: [
    {name: "Propuestas legislativas", path: "/propuestas"},
    {name: "Mociones", path: "/mociones"},
    {name: "Control político", path: "/control-politico"},
    {name: "Por congresista", path: "/congresistas"},
    {name: "Votaciones", path: "/votaciones"},
    {name: "Comparación con 2021-2026", path: "/comparacion"},
    {name: "Buscar en textos", path: "/buscar"},
    {name: "Descargas", path: "/descargas"},
    {name: "Metodología", path: "/metodologia"}
  ].filter((p) => existsSync(new URL(`./src${p.path}.md`, import.meta.url))),
  // Claro u oscuro según la preferencia del sistema del lector.
  theme: ["air", "near-midnight", "wide"],
  style: "estilo.css",
  // Sin índice lateral para dar más ancho a los gráficos (la metodología lo activa).
  toc: {show: false, label: "En esta página"},
  pager: false,
  search: false,
  head: `<meta name="description" content="Tablero independiente sobre la actividad del Congreso bicameral del Perú 2026-2031: propuestas legislativas, mociones y control político, con fuente y fecha de corte en cada cifra.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect x='1' y='9' width='3' height='6' rx='1' fill='%23257de0'/%3E%3Crect x='6.5' y='5' width='3' height='10' rx='1' fill='%23257de0'/%3E%3Crect x='12' y='1' width='3' height='14' rx='1' fill='%23257de0'/%3E%3C/svg%3E">`,
  header: `<div class="encabezado"><a href="./">Tablero del Congreso 2026-2031</a><span>Observatorio de la Función Congresal</span></div>`,
  footer: `Proyecto independiente del Observatorio de la Función Congresal (OFC). No está afiliado al Congreso de la República ni habla en su nombre.
Datos: SPLEY, SMOCIONES y Archivo Digital de la Legislación del Congreso de la República, consultados de forma automatizada; cada cifra indica su fecha de corte.
Código bajo licencia MIT; datos derivados bajo CC BY 4.0. <a href="./metodologia">Metodología y limitaciones</a>.`
};
