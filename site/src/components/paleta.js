// Colores del tablero: interfaz en grises azulados, azul cobalto para los datos y coral como
// segundo color. Las paletas se comprobaron con el verificador de la guía de visualización, en
// claro (superficie #ffffff) y en oscuro (superficie #12141a). Los mismos valores están en estilo.css.

export const CAMARAS = {
  D: "Diputados",
  S: "Senado",
  C: "Congreso (sesión conjunta)",
  T: "Congreso total"
};

export function tinta(oscuro) {
  return oscuro
    ? {superficie: "#12141a", plano: "#0a0c11", texto: "#fafafa", secundario: "#a1a1aa", rejilla: "#20232c", eje: "#3f3f46",
       acento: "#3b82f6", tenue: "#2a2e38", neutro: "#52525b"}
    : {superficie: "#ffffff", plano: "#f7f9fc", texto: "#0a0a0a", secundario: "#71717a", rejilla: "#e9edf3", eje: "#cfd6e1",
       acento: "#2563eb", tenue: "#e2e7ef", neutro: "#a1a1aa"};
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

// Pasos ordinales de un solo tono (azul), del más claro al más oscuro en modo claro y al revés
// en modo oscuro: el extremo cercano a la superficie aún contrasta 2:1.
const ORDINAL_CLARO = ["#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8", "#1e40af", "#172554"];
const ORDINAL_OSCURO = ["#1e40af", "#1d4ed8", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe"];
export function ordinal(n, oscuro) {
  const pasos = oscuro ? ORDINAL_OSCURO : ORDINAL_CLARO;
  if (n <= 1) return [serie(oscuro)];
  return Array.from({length: n}, (_, i) => pasos[Math.round((i * (pasos.length - 1)) / (n - 1))]);
}
// Extremos del tono secuencial para mapas de calor.
export const secuencial = (oscuro) => (oscuro ? ["#0f1f3d", "#93c5fd"] : ["#eff6ff", "#1e40af"]);

// Paleta categórica (orden fijo, nunca rotado), para identidades: tipos, situaciones, categorías.
export function categorica(oscuro) {
  return oscuro
    ? ["#3b82f6", "#f26a45", "#11a697", "#a855f7", "#cf8f17", "#f0568c", "#84a318", "#22a6c7"]
    : ["#2563eb", "#f2603b", "#0d9488", "#9333ea", "#c47f00", "#d6336c", "#5d9c0a", "#0891b2"];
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
