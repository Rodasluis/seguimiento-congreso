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
// Conteos por semana (lunes a domingo) para los gráficos de la portada.
// Propuestas del Congreso total: sin las remitidas por la otra cámara (misma regla que el indicador A1).
function lunes(iso) {
  const d = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}
function porSemana(filas, claves) {
  const m = new Map();
  for (const f of filas) {
    if (!f.fecha_presentacion) continue;
    const s = lunes(f.fecha_presentacion);
    const o = m.get(s) ?? m.set(s, {semana: s, ...Object.fromEntries(claves.map((k) => [k, 0]))}).get(s);
    for (const k of claves) if (f[`_${k}`]) o[k] += 1;
  }
  // Semanas sin registros = 0, para que la serie quede continua.
  const semanas = [...m.keys()].sort();
  const salida = [];
  for (let d = new Date(`${semanas[0]}T00:00:00Z`); d.toISOString().slice(0, 10) <= semanas.at(-1); d.setUTCDate(d.getUTCDate() + 7)) {
    const s = d.toISOString().slice(0, 10);
    salida.push(m.get(s) ?? {semana: s, ...Object.fromEntries(claves.map((k) => [k, 0]))});
  }
  return salida;
}
const prop = leerGold("propuestas.json");
const moc = leerGold("mociones.json");
const semanas = {
  fecha_corte_propuestas: prop.fecha_corte,
  fecha_corte_mociones: moc.fecha_corte,
  propuestas: porSemana(prop.datos.map((d) => ({fecha_presentacion: d.fecha_presentacion,
    _T: !d.es_remitida, _D: d.camara === "D", _S: d.camara === "S" && !d.es_remitida, _S_rem: d.camara === "S" && d.es_remitida,
    _C: d.camara === "C"})), ["T", "D", "S", "S_rem", "C"]),
  mociones: porSemana(moc.datos.map((d) => ({fecha_presentacion: d.fecha_presentacion,
    _T: true, _D: d.camara === "D", _S: d.camara === "S", _T_saludo: d.es_saludo, _T_otras: !d.es_saludo,
    _D_saludo: d.camara === "D" && d.es_saludo, _D_otras: d.camara === "D" && !d.es_saludo,
    _S_saludo: d.camara === "S" && d.es_saludo, _S_otras: d.camara === "S" && !d.es_saludo})),
    ["T", "D", "S", "T_saludo", "T_otras", "D_saludo", "D_otras", "S_saludo", "S_otras"])
};

escribir({
  resumen: leerGold("resumen.json"),
  semanas,
  definiciones: leerGold("indicadores.json"),
  votaciones_mocion: leerGold("votaciones_mocion.json", {opcional: true})?.datos ?? null,
  revision_votos: leerGold("revision_votos.json", {opcional: true}),
  umbrales: leerGold("umbrales.json", {opcional: true}),
  indicadores,
  bancadas
});
