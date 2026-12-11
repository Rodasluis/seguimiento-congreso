---
title: Comparación con 2021-2026
---

# Comparación con el Congreso 2021-2026

<p class="entrada">Cada cifra del Congreso 2026-2031 junto a la del Congreso 2021-2026 en el mismo punto de su periodo: el mismo número de días desde la instalación del 27 de julio. Ambos periodos se miden con el mismo método y la misma fuente.</p>

```js
import {tarjeta, cifra, tablaDatos} from "./components/tarjeta.js";
import {lineasComparadas} from "./components/graficos.js";
import {tinta} from "./components/paleta.js";
import {entero, decimal, pct, fecha, fechaHora} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const oscuro = Generators.dark();
```

```js
const D1 = base.indicadores.D1 ?? null;
const colores = tinta(oscuro);
```

```js
if (!D1) display(html`<div class="aviso" role="note">La comparación aún no está disponible: falta la línea base 2021-2026 (<code>uv run python -m pipeline historico</code>).</div>`);
```

```js
if (D1) display(html`<div class="aviso" role="note"><strong>Dos Congresos distintos.</strong> ${D1.notas[0]} Por eso aquí solo se compara el total, y las cifras por congresista dividen entre 130 escaños (2021-2026) y 190 (2026-2031).</div>`);
```

```js
const P = D1?.portada;
const R = Object.fromEntries((D1?.resumen ?? []).map((r) => [r.medida, r]));
const diaTxt = P ? `día ${P.dia}: ${fecha(P.fecha_2026)} y ${fecha(P.fecha_2021)}` : "";
const fmtMedida = (clave) => (R[clave]?.tipo === "tasa" ? pct : entero);
const detalleCifra = (clave) => {
  const r = R[clave];
  if (!r) return null;
  if (r.tipo === "tasa") return `Diferencia: ${r.variacion_puntos >= 0 ? "+" : "−"}${decimal(Math.abs(r.variacion_puntos) * 100)} puntos porcentuales`;
  // Con conteos pequeños, "por congresista" redondea a 0.0: se expresa por cada 100 congresistas.
  if (Math.max(r.por_congresista_2026, r.por_congresista_2021) < 1)
    return `Por cada 100 congresistas: ${decimal(r.por_congresista_2026 * 100)} en 2026-2031 y ${decimal(r.por_congresista_2021 * 100)} en 2021-2026`;
  return `Por congresista: ${decimal(r.por_congresista_2026)} en 2026-2031 y ${decimal(r.por_congresista_2021)} en 2021-2026`;
};
```

```js
if (D1) display(html`<p class="corte">Mismo punto del periodo, ${diaTxt}. Corte de los datos de 2026-2031: ${fechaHora(D1.fecha_corte)}.</p>`);
```

```js
if (D1) display(html`<div class="cifras">${D1.resumen.map((r) => cifra({
  etiqueta: r.etiqueta,
  valor: fmtMedida(r.medida)(r.valor_2026),
  detalle: detalleCifra(r.medida),
  comparacion: `2021-2026 al día ${P.dia} (${fecha(P.fecha_2021)}): ${fmtMedida(r.medida)(r.valor_2021)}`,
  definicion: D1.medidas[r.medida],
  fuente: D1.fuentes_medida[r.medida][0], url: D1.fuentes_medida[r.medida][1], corte: D1.fecha_corte, ancla: "D1"
}))}</div>`);
```

## Día a día

<div class="filtros">

```js
const opciones = new Map((D1?.resumen ?? []).map((r) => [r.etiqueta, r.medida]));
const medida = view(Inputs.select(opciones, {label: "Medida", value: "propuestas_presentadas"}));
```

```js
const esTasa = R[medida]?.tipo === "tasa";
const escala = view(Inputs.radio(new Map([["Total", "total"], ["Por congresista", "congresista"]]), {label: "Valores", value: "total", disabled: esTasa}));
```

```js
const anioCompleto = view(Inputs.toggle({label: "Ver el primer año completo de 2021-2026", value: false}));
```

</div>

```js
const porCongresista = escala === "congresista" && !esTasa;
const e21 = porCongresista ? D1.escanos["2021"] : 1;
const e26 = porCongresista ? D1.escanos["2026"] : 1;
const formato = esTasa ? pct : porCongresista ? (v) => decimal(v) : entero;
const xMax = anioCompleto ? D1.datos.length - 1 : P.dia;
const etiqueta = R[medida].etiqueta;
const filasTabla = D1.datos.filter((d) => d.dia <= xMax).map((d) => ({
  dia: d.dia, fecha_2026: d.dia <= P.dia ? d.fecha_2026 : null,
  valor_2026: d.dia <= P.dia ? (d[`${medida}_2026`] == null ? null : d[`${medida}_2026`] / e26) : null,
  fecha_2021: d.fecha_2021, valor_2021: d[`${medida}_2021`] == null ? null : d[`${medida}_2021`] / e21
})).reverse();
```

```js
const grafico = resize((w) => lineasComparadas(D1.datos, {
  oscuro, ancho: Math.min(w, 960), campo: medida, diaCorte: P.dia, xMax, formato, escala21: e21, escala26: e26,
  ariaLabel: `${etiqueta}: acumulado por día del periodo, 2026-2031 frente a 2021-2026`
}));
display(tarjeta({
  id: "D1", titulo: `${etiqueta}${porCongresista ? " por congresista" : ""}, acumulado desde la instalación`,
  subtitulo: `2026-2031 hasta el día ${P.dia} frente a 2021-2026 ${anioCompleto ? "durante su primer año" : "hasta el mismo día"}`,
  definicion: D1.medidas[medida],
  grafico,
  items: [{etiqueta: "2026-2031 (línea continua)", color: oscuro ? "#338ced" : "#2370cd"}, {etiqueta: "2021-2026 (línea punteada)", color: oscuro ? "#9c9c9c" : "#666666"}],
  nota: porCongresista ? `Por congresista: total entre ${D1.escanos["2026"]} escaños en 2026-2031 y entre ${D1.escanos["2021"]} en 2021-2026.` : null,
  filas: filasTabla, columnas: ["dia", "fecha_2026", "valor_2026", "fecha_2021", "valor_2021"],
  formatos: {valor_2021: formato, valor_2026: formato},
  nombre: `D1_${medida}${porCongresista ? "_por_congresista" : ""}`,
  fuente: D1.fuentes_medida[medida][0], url: D1.fuentes_medida[medida][1], corte: D1.fecha_corte, colores,
  contexto: `Día ${P.dia} del periodo: ${fecha(P.fecha_2026)} (2026-2031) y ${fecha(P.fecha_2021)} (2021-2026)`
}));
```

## Validación de las cifras de 2021-2026

```js
const V = D1?.validacion ?? [];
const nOk = V.filter((v) => v.coincide).length;
const filasV = V.map((v) => ({...v, medida: ({
  propuestas: "Propuestas presentadas", propuestas_poder_ejecutivo: "Propuestas del Poder Ejecutivo", mociones: "Mociones presentadas",
  mociones_interpelacion: "Mociones de interpelación", mociones_censura_ministros: "Mociones de censura a ministros",
  mociones_saludo: "Mociones de saludo"
})[v.medida] ?? v.medida, documento: `${v.documento.replace("Funcionamiento del Congreso", "Funcionamiento").replace("Resumen Estadístico Mensual", "Resumen mensual")} (p. ${v.pagina})`, periodo: `${fecha(v.desde)} a ${fecha(v.hasta)}`}));
if (D1) display(tarjeta({
  id: "D1-validacion", ancla: "D1", titulo: "Conteos del tablero frente a los informes oficiales del Congreso",
  subtitulo: `${nOk} de ${V.length} cifras oficiales coinciden exactamente; las diferencias se explican en la tabla`,
  definicion: "Antes de publicar el comparativo, los conteos de 2021-2026 se compararon con el informe anual \"Funcionamiento del Congreso 2021-2022\" y con los resúmenes estadísticos mensuales del Área de Estadística, para las mismas fechas. Los meses se cuentan por fecha de presentación.",
  filas: filasV, columnas: ["documento", "periodo", "medida", "valor_oficial", "valor_tablero", "diferencia", "url"],
  nota: html`<strong>Diferencias y notas de comparabilidad.</strong><ul>${filasV.filter((v) => v.nota).map((v) =>
    html`<li>${v.documento}, ${v.medida} (${v.diferencia === 0 ? "coincide" : `diferencia ${v.diferencia > 0 ? "+" : ""}${v.diferencia}`}): ${v.nota}</li>`)}</ul>`,
  tablaAbierta: true, filasVisibles: 25, nombre: "D1_validacion",
  fuente: "Área de Estadística del Congreso de la República (informes citados en cada fila)", url: null, corte: D1.fecha_corte
}));
```

## Cómo se compara

```js
if (D1) display(html`<section class="tarjeta">
  <p class="definicion">${D1.definicion}</p>
  <ul>${Object.entries(D1.medidas).map(([k, v]) => html`<li><strong>${R[k]?.etiqueta ?? k}.</strong> ${v}</li>`)}</ul>
  <ul>${D1.notas.slice(1).map((n) => html`<li>${n}</li>`)}</ul>
  <div class="pie"><p>Fuentes de 2021-2026: <a href=${D1.url_2021.propuestas} target="_blank" rel="noopener">SPLEY (periodo 2021-2026)</a>, <a href=${D1.url_2021.mociones} target="_blank" rel="noopener">portal de mociones (periodo 2021-2026)</a> y <a href="https://wb2server.congreso.gob.pe/adlp-visor/#/" target="_blank" rel="noopener">Archivo Digital de la Legislación</a>. <a href="./metodologia#D1">¿Cómo se calcula?</a></p></div>
</section>`);
```
