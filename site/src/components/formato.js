// Formatos de números y fechas (convención peruana: coma de miles y punto decimal).
import * as d3 from "npm:d3";

const _entero = d3.format(",d");
const _decimal = d3.format(",.1f");
const _pct = d3.format(".1%");

export const entero = (v) => (v == null || Number.isNaN(v) ? "—" : _entero(v));
export const decimal = (v) => (v == null || Number.isNaN(v) ? "—" : _decimal(v));
export const pct = (v) => (v == null || Number.isNaN(v) ? "—" : _pct(v));
export const dias = (v) => (v == null || Number.isNaN(v) ? "—" : `${_decimal(v).replace(/\.0$/, "")} días`);

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"];
const MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];

// "2026-12-11T11:06:00-05:00" -> "11 de diciembre de 2026, 11:06 (hora de Lima)"
export function fechaHora(iso) {
  if (!iso) return "—";
  const m = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/);
  if (!m) return String(iso);
  const base = `${+m[3]} de ${MESES[+m[2] - 1]} de ${m[1]}`;
  return m[4] ? `${base}, ${m[4]}:${m[5]} (hora de Lima)` : base;
}
// "2026-12-11T11:06:00-05:00" -> "11/12/2026, 11:06"
export function fechaHoraCorta(iso) {
  if (!iso) return "—";
  const m = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/);
  if (!m) return String(iso);
  return `${m[3]}/${m[2]}/${m[1]}${m[4] ? `, ${m[4]}:${m[5]}` : ""}`;
}
export function fecha(iso) {
  if (!iso) return "—";
  if (iso instanceof Date) iso = new Date(+iso - 5 * 3600e3).toISOString(); // hora de Lima
  const m = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(iso);
}
export function fechaCorta(iso) {
  const m = String(iso ?? "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[1]}-${m[2]}-${m[3]}` : "sin-fecha";
}
// "2026-08" -> "ago 2026"
export function mes(ym) {
  const m = String(ym ?? "").match(/^(\d{4})-(\d{2})/);
  return m ? `${MESES_CORTOS[+m[2] - 1]} ${m[1]}` : String(ym);
}
export const mesLargo = (ym) => {
  const m = String(ym ?? "").match(/^(\d{4})-(\d{2})/);
  return m ? `${MESES[+m[2] - 1]} de ${m[1]}` : String(ym);
};
// Fecha ISO -> Date a mediodía de Lima (evita saltos de día por zona horaria).
export const aFecha = (iso) => (iso ? new Date(`${String(iso).slice(0, 10)}T12:00:00-05:00`) : null);
// Fecha del corte (Date) -> número de días entre dos fechas ISO.
export const diasEntre = (a, b) => Math.round((aFecha(b) - aFecha(a)) / 864e5);
