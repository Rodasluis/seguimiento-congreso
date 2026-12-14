// Exportación de datos: CSV con encabezados en español, legible en Excel (UTF-8 con BOM).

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
