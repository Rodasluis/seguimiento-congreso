// Una fila por moción (2026-2031), para tablas, mapa de calor y filtros.
import {leerGold, escribir} from "../../cargadores/leer.js";
const g = leerGold("mociones.json");
escribir({fecha_corte: g.fecha_corte, fuente: g.fuente, datos: g.datos});
