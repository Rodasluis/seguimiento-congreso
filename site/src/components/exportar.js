// Descargas: CSV con encabezados en español y PNG con título, fuente y fecha de corte.

function bajar(blob, nombre) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nombre;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const escapar = (v) => {
  if (v == null) return "";
  const s = Array.isArray(v) ? v.join("; ") : v instanceof Date ? v.toISOString().slice(0, 10) : String(v);
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};

// columnas: lista de campos, o de {campo, titulo}. Sin columnas, usa todos los campos.
export function descargarCSV(filas, nombre, columnas, etiquetas = {}) {
  const cols = (columnas ?? Object.keys(filas[0] ?? {})).map((c) =>
    typeof c === "string" ? {campo: c, titulo: etiquetas[c] ?? c} : c
  );
  const lineas = [cols.map((c) => escapar(c.titulo)).join(",")];
  for (const f of filas) lineas.push(cols.map((c) => escapar(f[c.campo])).join(","));
  // BOM para que Excel reconozca UTF-8 (tildes y eñes).
  bajar(new Blob(["﻿" + lineas.join("\r\n")], {type: "text/csv;charset=utf-8"}), `${nombre}.csv`);
}

function partirTexto(ctx, texto, ancho) {
  const palabras = String(texto).split(/\s+/);
  const lineas = [];
  let actual = "";
  for (const p of palabras) {
    const prueba = actual ? `${actual} ${p}` : p;
    if (ctx.measureText(prueba).width > ancho && actual) {
      lineas.push(actual);
      actual = p;
    } else actual = prueba;
  }
  if (actual) lineas.push(actual);
  return lineas;
}

// Dibuja el gráfico (SVG de Plot) en un lienzo con título, subtítulo, leyenda y
// la línea de fuente con fecha de corte, y lo descarga como PNG.
export async function descargarPNG(svg, {titulo, subtitulo = "", fuente, corte, leyenda = [], nombre = "grafico", colores}) {
  const {width: w, height: h} = svg.getBoundingClientRect();
  const clon = svg.cloneNode(true);
  clon.querySelectorAll('[aria-label="tip"]').forEach((n) => n.remove());
  clon.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  clon.setAttribute("width", w);
  clon.setAttribute("height", h);
  clon.style.color = colores.texto;
  clon.style.background = colores.superficie;
  clon.style.fontFamily = 'system-ui, -apple-system, "Segoe UI", sans-serif';
  const img = new Image();
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(clon));
  await img.decode();

  const escala = 2;
  const margen = 28;
  const ancho = Math.max(Math.ceil(w) + 2 * margen, 720);
  const lienzo = document.createElement("canvas");
  const ctx = lienzo.getContext("2d");
  const fuenteTexto = (peso, px) => `${peso} ${px}px system-ui, -apple-system, "Segoe UI", sans-serif`;

  // Medidas previas para calcular la altura total.
  ctx.font = fuenteTexto(700, 20);
  const lineasTitulo = partirTexto(ctx, titulo, ancho - 2 * margen);
  ctx.font = fuenteTexto(400, 14);
  const lineasSub = subtitulo ? partirTexto(ctx, subtitulo, ancho - 2 * margen) : [];
  ctx.font = fuenteTexto(400, 12);
  const pie = `Fuente: ${fuente}. Corte: ${corte}. Tablero del Congreso 2026-2031 (rodasluis.github.io/seguimiento-congreso).`;
  const lineasPie = partirTexto(ctx, pie, ancho - 2 * margen);
  // Leyenda en filas.
  const filasLeyenda = [];
  let fila = [], x = 0;
  for (const item of leyenda) {
    const a = 18 + ctx.measureText(item.etiqueta).width + 18;
    if (x + a > ancho - 2 * margen && fila.length) {
      filasLeyenda.push(fila);
      fila = [];
      x = 0;
    }
    fila.push({...item, x});
    x += a;
  }
  if (fila.length) filasLeyenda.push(fila);

  const alto = margen + lineasTitulo.length * 26 + lineasSub.length * 20 + 8 + filasLeyenda.length * 20 + 8 + Math.ceil(h) + 16 + lineasPie.length * 17 + margen;
  lienzo.width = ancho * escala;
  lienzo.height = alto * escala;
  ctx.scale(escala, escala);
  ctx.fillStyle = colores.superficie;
  ctx.fillRect(0, 0, ancho, alto);

  let y = margen;
  ctx.textBaseline = "top";
  ctx.fillStyle = colores.texto;
  ctx.font = fuenteTexto(700, 20);
  for (const l of lineasTitulo) (ctx.fillText(l, margen, y), (y += 26));
  ctx.fillStyle = colores.secundario;
  ctx.font = fuenteTexto(400, 14);
  for (const l of lineasSub) (ctx.fillText(l, margen, y), (y += 20));
  y += 8;
  ctx.font = fuenteTexto(400, 12);
  for (const f of filasLeyenda) {
    for (const item of f) {
      ctx.fillStyle = item.color;
      ctx.beginPath();
      ctx.roundRect(margen + item.x, y + 1, 12, 12, 3);
      ctx.fill();
      ctx.fillStyle = colores.texto;
      ctx.fillText(item.etiqueta, margen + item.x + 18, y + 1);
    }
    y += 20;
  }
  y += 8;
  ctx.drawImage(img, margen, y, w, h);
  y += Math.ceil(h) + 16;
  ctx.fillStyle = colores.secundario;
  ctx.font = fuenteTexto(400, 12);
  for (const l of lineasPie) (ctx.fillText(l, margen, y), (y += 17));

  const blob = await new Promise((r) => lienzo.toBlob(r, "image/png"));
  bajar(blob, `${nombre}.png`);
}
