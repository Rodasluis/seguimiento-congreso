// Índice de textos extraídos (Fase 2) y calidad de la extracción por método.
import {leerGold, escribir} from "../../cargadores/leer.js";
const textos = leerGold("textos.json", {opcional: true});
const calidad = leerGold("calidad_extraccion.json", {opcional: true});
const revision = leerGold("revision_textos.json", {opcional: true});
escribir({
  fecha_corte: textos?.fecha_corte ?? null,
  definicion: calidad?.definicion ?? null,
  fuente: calidad?.fuente ?? null,
  documentos: (textos?.datos ?? []).map(({ruta_md, ...d}) => d),
  calidad: calidad?.datos ?? [],
  revision
});
