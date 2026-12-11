// Ajustes al HTML generado: idioma español y textos de interfaz que Framework trae en inglés.
import {readdirSync, readFileSync, writeFileSync, statSync} from "node:fs";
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
