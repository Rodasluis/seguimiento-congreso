// Ficha por congresista. Las listas guardan solo códigos: el detalle se toma
// de propuestas.json y mociones.json para no repetir datos.
import {leerGold, escribir} from "../../cargadores/leer.js";
const g = leerGold("congresistas.json");
const datos = g.datos.map(({propuestas_principal, mociones, ...resto}) => ({
  ...resto,
  propuestas_principal: (propuestas_principal ?? []).map((p) => p.propuesta_id ?? p),
  mociones: (mociones ?? []).map((m) => m.codigo ?? m)
}));
escribir({fecha_corte: g.fecha_corte, titulo: g.titulo, definicion: g.definicion, aviso: g.aviso, datos});
