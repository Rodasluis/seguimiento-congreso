// Votos nominales por acta (Fase 3), en filas planas: una por congresista y votación.
// Si la Fase 3 no generó datos, devuelve listas vacías y la página lo indica.
import {leerGold, escribir} from "../../cargadores/leer.js";
const g = leerGold("votos_congresista.json", {opcional: true});
const filas = [];
for (const [id, votos] of Object.entries(g?.datos ?? {})) {
  for (const v of votos) filas.push({congresista_id: +id, votacion_id: v.votacion_id, codigo: v.codigo, significado: v.significado, bancada_acta: v.bancada_acta});
}
escribir({fecha_corte: g?.fecha_corte ?? null, votos: filas});
