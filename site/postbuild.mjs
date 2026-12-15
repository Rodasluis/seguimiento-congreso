// Ajustes al HTML generado: idioma español y textos de interfaz que Framework trae en inglés.
import {readdirSync, readFileSync, writeFileSync, statSync, mkdirSync, copyFileSync, existsSync} from "node:fs";
import {join} from "node:path";

const DIST = new URL("./dist/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const reemplazos = [
  [/<html>/, '<html lang="es">'],
  [/title="Toggle sidebar"/g, 'title="Mostrar u ocultar el menú"'],
  [/placeholder="Search"/g, 'placeholder="Buscar"'],
  [/aria-label="Toggle sidebar"/g, 'aria-label="Mostrar u ocultar el menú"']
];
let n = 0;
function recorrer(dir) {
  for (const nombre of readdirSync(dir)) {
    const ruta = join(dir, nombre);
    if (statSync(ruta).isDirectory()) {
      if (!nombre.startsWith("_")) recorrer(ruta);
    } else if (nombre.endsWith(".html")) {
      let s = readFileSync(ruta, "utf-8");
      for (const [a, b] of reemplazos) s = s.replace(a, b);
      writeFileSync(ruta, s);
      n++;
    }
  }
}
recorrer(DIST);
console.log(`postbuild: ${n} páginas ajustadas (lang="es").`);

// Bases en Excel: se publican con su nombre estable en descargas/, porque las enlazan la cabecera
// de cada página, la página de inicio y el pie (enlaces que Framework no detecta por sí solo).
const ORIGEN = new URL("./src/descargas/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
if (existsSync(ORIGEN)) {
  const libros = readdirSync(ORIGEN).filter((f) => f.endsWith(".xlsx"));
  mkdirSync(join(DIST, "descargas"), {recursive: true});
  for (const f of libros) copyFileSync(join(ORIGEN, f), join(DIST, "descargas", f));
  console.log(`postbuild: ${libros.length} bases en Excel publicadas en descargas/.`);
}

// Tipografía: se publica con nombre estable en fuentes/ (la declara el <head> de cada página).
const FUENTES = new URL("./fuentes/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
if (existsSync(FUENTES)) {
  const archivos = readdirSync(FUENTES).filter((f) => f.endsWith(".woff2") || f.endsWith(".txt"));
  mkdirSync(join(DIST, "fuentes"), {recursive: true});
  for (const f of archivos) copyFileSync(join(FUENTES, f), join(DIST, "fuentes", f));
  console.log(`postbuild: tipografía publicada en fuentes/ (${archivos.length} archivos).`);
}
