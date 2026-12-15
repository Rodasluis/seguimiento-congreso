// Colores del tablero: interfaz en escala de grises y un solo acento (verde esmeralda) para los
// datos. Las paletas se comprobaron con el verificador de la guía de visualización, en claro
// (superficie #ffffff) y en oscuro (superficie #111113). Los mismos valores están en estilo.css.

export const CAMARAS = {
  D: "Diputados",
  S: "Senado",
  C: "Congreso (sesión conjunta)",
  T: "Congreso total"
};

export function tinta(oscuro) {
  return oscuro
    ? {superficie: "#111113", plano: "#09090b", texto: "#fafafa", secundario: "#a1a1aa", rejilla: "#232326", eje: "#3f3f46",
       acento: "#10b981", tenue: "#2e2e33", neutro: "#52525b"}
    : {superficie: "#ffffff", plano: "#fafafa", texto: "#0a0a0a", secundario: "#71717a", rejilla: "#ececee", eje: "#d4d4d8",
       acento: "#059669", tenue: "#e4e4e7", neutro: "#a1a1aa"};
}

// Serie única: el acento de cada modo.
export const serie = (oscuro) => tinta(oscuro).acento;
// Marcas no seleccionadas o de fondo.
export const serieTenue = (oscuro) => tinta(oscuro).tenue;
// Parte "resto" de una barra segmentada (lo que no es el foco del gráfico).
export const neutro = (oscuro) => tinta(oscuro).neutro;

// Catálogo de bancadas en su orden fijo (pipeline/catalogos/bancadas.csv).
export function bancadas(catalogo, oscuro) {
  const orden = [...catalogo].sort((a, b) => a.orden - b.orden);
  return {
    orden,
    ids: orden.map((b) => b.id),
    nombre: Object.fromEntries(orden.map((b) => [b.id, b.nombre])),
    abreviatura: Object.fromEntries(orden.map((b) => [b.id, b.abreviatura])),
    color: Object.fromEntries(orden.map((b) => [b.id, oscuro ? b.color_oscuro : b.color_claro]))
  };
}

// Pasos ordinales de un solo tono (verde), del más claro al más oscuro en modo claro y al revés
// en modo oscuro: el extremo cercano a la superficie aún contrasta 2:1.
const ORDINAL_CLARO = ["#63c7a4", "#3bb08c", "#1b9874", "#0b7f5f", "#06664b", "#064e3b"];
const ORDINAL_OSCURO = ["#0a5741", "#0a6e52", "#0c8764", "#17a077", "#3bb991", "#6dd0ae", "#a3e4cb"];
export function ordinal(n, oscuro) {
  const pasos = oscuro ? ORDINAL_OSCURO : ORDINAL_CLARO;
  if (n <= 1) return [serie(oscuro)];
  return Array.from({length: n}, (_, i) => pasos[Math.round((i * (pasos.length - 1)) / (n - 1))]);
}
// Extremos del tono secuencial para mapas de calor.
export const secuencial = (oscuro) => (oscuro ? ["#0f2a22", "#6dd0ae"] : ["#ecfdf5", "#065f46"]);

// Paleta categórica (orden fijo, nunca rotado), para identidades: tipos, situaciones, categorías.
export function categorica(oscuro) {
  return oscuro
    ? ["#10b981", "#8b7cf6", "#cf8f17", "#f0568c", "#22a6c7", "#84a318", "#b77cf9", "#d97a2b"]
    : ["#059669", "#6d5ae6", "#c47f00", "#d6336c", "#0891b2", "#7a9a01", "#a855f7", "#b45309"];
}
export const COLOR_CAMARA = (oscuro) => {
  const c = categorica(oscuro);
  return {D: c[0], S: c[1], C: c[2]};
};

// Tinta (casi negra o blanca) con más contraste sobre un color de fondo, para el texto impreso
// dentro de una barra. Acepta "#rrggbb" o "rgb(r, g, b)".
export function textoSobre(color) {
  const s = String(color).trim();
  const canales = s.startsWith("#")
    ? [0, 2, 4].map((i) => parseInt(s.slice(1 + i, 3 + i), 16))
    : (s.match(/[\d.]+/g) ?? [0, 0, 0]).slice(0, 3).map(Number);
  const [r, g, b] = canales.map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return L > 0.18 ? "#0a0a0a" : "#ffffff";
}
