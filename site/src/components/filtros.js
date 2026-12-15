// Fila de filtros aplicados: una ficha por cada filtro distinto de su valor inicial, que al
// pulsarla lo restablece, y "Limpiar filtros" cuando hay más de uno.
// activos: [{etiqueta, quitar}] (los elementos falsos se ignoran).
import {html} from "npm:htl";

const iconoQuitar = () => html`<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M4.5 4.5l7 7M11.5 4.5l-7 7"/></svg>`;

export function filtrosActivos(activos) {
  const lista = activos.filter(Boolean);
  if (!lista.length) return html`<div class="activos" hidden></div>`;
  const fichas = lista.map((a) => {
    const b = html`<button type="button" class="ficha" title="Quitar este filtro"><span>${a.etiqueta}</span>${iconoQuitar()}</button>`;
    b.onclick = () => a.quitar();
    return b;
  });
  const limpiar = html`<button type="button" class="limpiar">Limpiar filtros</button>`;
  limpiar.onclick = () => lista.forEach((a) => a.quitar());
  return html`<div class="activos" role="group" aria-label="Filtros aplicados">${fichas}${lista.length > 1 ? limpiar : ""}</div>`;
}
