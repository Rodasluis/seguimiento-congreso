// Indicadores, resumen, umbrales de la norma, catálogo de bancadas y datos de la página de inicio.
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
// Datos para la página de inicio: propuestas propias del Senado (sin las remitidas por Diputados), por tipo.
const prop = leerGold("propuestas.json");
const propiasSenado = prop.datos.filter((d) => d.camara === "S" && !d.es_remitida);
const inicio = {
  senado_propias: {
    total: propiasSenado.length,
    por_tipo: Object.entries(propiasSenado.reduce((m, d) => ((m[d.tipo] = (m[d.tipo] ?? 0) + 1), m), {}))
      .map(([tipo, n]) => ({tipo, n})).sort((a, b) => b.n - a.n)
  }
};

escribir({
  resumen: leerGold("resumen.json"),
  inicio,
  definiciones: leerGold("indicadores.json"),
  votaciones_mocion: leerGold("votaciones_mocion.json", {opcional: true})?.datos ?? null,
  revision_votos: leerGold("revision_votos.json", {opcional: true}),
  umbrales: leerGold("umbrales.json", {opcional: true}),
  indicadores,
  bancadas
});
