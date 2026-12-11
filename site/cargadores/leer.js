// Utilidades de los cargadores de datos: leen la capa gold del pipeline.
import {readFileSync, existsSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {dirname, join} from "node:path";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
export const GOLD = join(RAIZ, "data", "gold");
export const CATALOGOS = join(RAIZ, "pipeline", "catalogos");
export const CONTENIDO = join(RAIZ, "content");

export function leerGold(nombre, {opcional = false} = {}) {
  const ruta = join(GOLD, nombre);
  if (!existsSync(ruta)) {
    if (opcional) return null;
    throw new Error(`Falta ${ruta}: ejecuta "uv run python -m pipeline gold" antes de construir el sitio.`);
  }
  return JSON.parse(readFileSync(ruta, "utf-8"));
}

// CSV simple (sin comillas con comas dentro; los catálogos del proyecto no las usan).
export function leerCsv(ruta) {
  const [cabecera, ...filas] = readFileSync(ruta, "utf-8").replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  const campos = cabecera.split(",");
  return filas.map((linea) => {
    const valores = linea.split(",");
    return Object.fromEntries(campos.map((c, i) => [c, valores[i] ?? ""]));
  });
}

export function escribir(obj) {
  process.stdout.write(JSON.stringify(obj));
}
