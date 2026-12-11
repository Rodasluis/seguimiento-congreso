// Una fila por propuesta legislativa (2026-2031), para tablas y filtros.
import {leerGold, escribir} from "../../cargadores/leer.js";
const g = leerGold("propuestas.json");
escribir({fecha_corte: g.fecha_corte, fuente: g.fuente, datos: g.datos});
