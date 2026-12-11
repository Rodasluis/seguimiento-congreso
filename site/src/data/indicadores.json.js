// Indicadores A y B, resumen de la portada y catálogo de bancadas.
import {readdirSync} from "node:fs";
import {join} from "node:path";
import {leerGold, leerCsv, escribir, GOLD, CATALOGOS} from "../../cargadores/leer.js";

const indicadores = {};
for (const archivo of readdirSync(GOLD).sort()) {
  const m = archivo.match(/^([A-Z]\d+)_.*\.json$/);
  if (m) indicadores[m[1]] = leerGold(archivo);
}
const bancadas = leerCsv(join(CATALOGOS, "bancadas.csv")).map((b) => ({
  id: b.bancada_id, nombre: b.nombre_canonico, abreviatura: b.abreviatura,
  es_bancada: b.es_bancada === "true", orden: +b.orden,
  color_claro: b.color_claro, color_oscuro: b.color_oscuro
}));
escribir({
  resumen: leerGold("resumen.json"),
  definiciones: leerGold("indicadores.json"),
  votaciones_mocion: leerGold("votaciones_mocion.json", {opcional: true})?.datos ?? null,
  revision_votos: leerGold("revision_votos.json", {opcional: true}),
  umbrales: leerGold("umbrales.json", {opcional: true}),
  indicadores,
  bancadas
});
