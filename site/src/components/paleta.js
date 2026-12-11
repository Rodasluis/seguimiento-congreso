// Colores del tablero. La paleta de bancadas está validada con el verificador de
// la guía de visualización (claro y oscuro); sus valores viven en
// pipeline/catalogos/bancadas.csv y llegan aquí por data/indicadores.json.

export const CAMARAS = {
  D: "Diputados",
  S: "Senado",
  C: "Congreso (sesión conjunta)",
  T: "Congreso total"
};

export function tinta(oscuro) {
  return oscuro
    ? {superficie: "#191919", plano: "#0b0b0b", texto: "#efefef", secundario: "#9c9c9c", rejilla: "#303030", eje: "#474747", acento: "#6aabf1"}
    : {superficie: "#ffffff", plano: "#f9f9f9", texto: "#191919", secundario: "#666666", rejilla: "#e7e7e7", eje: "#c2c2c2", acento: "#1b64be"};
}

// Tono secuencial único (azul), del más claro al más oscuro.
export const AZUL = {100: "#cce3fd", 150: "#b6d5f8", 200: "#9dc8f7", 250: "#84b9f3", 300: "#6aabf1", 350: "#519ced",
  400: "#338ced", 450: "#257de0", 500: "#2370cd", 550: "#1b64be", 600: "#1757ac", 650: "#0f4a96", 700: "#0e3d7e"};

// Serie única: un azul que contrasta con la superficie de cada modo.
export const serie = (oscuro) => (oscuro ? AZUL[400] : AZUL[500]);
// Serie de fondo (lo que no está seleccionado o lo que se compara).
export const serieTenue = (oscuro) => (oscuro ? "#4a4a4a" : "#c9c9c9");

// Escala de color de bancadas: dominio = ids, rango = colores del modo.
export function bancadas(catalogo, oscuro) {
  const orden = [...catalogo].sort((a, b) => a.orden - b.orden);
  return {
    orden,
    ids: orden.map((b) => b.id),
    nombre: Object.fromEntries(orden.map((b) => [b.id, b.nombre])),
    abreviatura: Object.fromEntries(orden.map((b) => [b.id, b.abreviatura])),
    color: Object.fromEntries(orden.map((b) => [b.id, oscuro ? b.color_oscuro : b.color_claro])),
    escala: {domain: orden.map((b) => b.nombre), range: orden.map((b) => (oscuro ? b.color_oscuro : b.color_claro))}
  };
}

// Pasos ordinales del azul para etapas (el paso más cercano a la superficie aún contrasta 2:1).
export function ordinal(n, oscuro) {
  const pasos = oscuro ? [600, 550, 500, 450, 400, 350, 300, 250] : [250, 300, 350, 400, 450, 500, 550, 600, 650, 700];
  if (n <= 1) return [AZUL[oscuro ? 400 : 500]];
  return Array.from({length: n}, (_, i) => AZUL[pasos[Math.round((i * (pasos.length - 1)) / (n - 1))]]);
}

// Paleta categórica de la guía (orden fijo, nunca rotado). Se usa para identidades
// fijas: cámaras (Diputados, Senado, sesión conjunta) y tipos de proponente.
export function categorica(oscuro) {
  return oscuro
    ? ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
    : ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
}
// Texto legible sobre cada color categórico (blanco o casi negro).
export const TEXTO_SOBRE = {"#257de0": "#ffffff", "#338ced": "#0b0b0b", "#f47230": "#191919", "#e76624": "#0b0b0b",
  "#00b894": "#191919", "#00a888": "#0b0b0b", "#f2a600": "#191919", "#d28e05": "#0b0b0b"};
export const COLOR_CAMARA = (oscuro) => {
  const c = categorica(oscuro);
  return {D: c[0], S: c[1], C: c[2]};
};

// Blanco o casi negro según la luminancia del fondo (para texto impreso sobre una barra).
export function textoSobre(hex) {
  const c = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(c.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return L > 0.3 ? "#191919" : "#ffffff";
}
