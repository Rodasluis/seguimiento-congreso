---
title: Comparación con 2021-2026
---

```js
import {tarjeta, cifra, tablaDatos, pieFuente, comoLeer} from "./components/tarjeta.js";
import {lineasComparadas} from "./components/graficos.js";
import {tinta} from "./components/paleta.js";
import {entero, decimal, pct, fecha, fechaHora, fechaHoraCorta} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const oscuro = Generators.dark();
```

```js
const D1 = base.indicadores.D1 ?? null;
const colores = tinta(oscuro);
const P = D1?.portada;
const R = Object.fromEntries((D1?.resumen ?? []).map((r) => [r.medida, r]));
const azul = oscuro ? "#338ced" : "#2370cd", gris = oscuro ? "#9c9c9c" : "#666666";
const itemsLineas = [{etiqueta: "2026-2031", color: azul}, {etiqueta: "2021-2026", color: gris, punteada: true}];
```

<div class="cabecera">
  <h1>Comparación con el Congreso 2021-2026</h1>
  <p>Cada cifra de este Congreso junto a la del anterior, contada el mismo número de días después de su instalación del 27 de julio. Ambos periodos se miden con el mismo método y las mismas fuentes.</p>
  <div class="chips">${P ? html`<span class="chip">Día ${P.dia}: ${fecha(P.fecha_2026)} frente a ${fecha(P.fecha_2021)}</span>` : ""}${D1 ? html`<span class="chip">Datos al ${fechaHoraCorta(D1.fecha_corte)}</span>` : ""}</div>
</div>

```js
if (!D1) display(html`<div class="aviso" role="note">La comparación aún no está disponible: falta la línea base 2021-2026 (<code>uv run python -m pipeline historico</code>).</div>`);
```

```js
if (D1) display(html`<div class="aviso" role="note"><strong>Dos Congresos distintos.</strong> ${D1.notas[0]} Por eso aquí solo se compara el Congreso total, y las cifras "por escaño" dividen entre 130 escaños (2021-2026) y 190 (2026-2031: 130 diputados y 60 senadores).</div>`);
```

```js
const fmtMedida = (clave) => (R[clave]?.tipo === "tasa" ? pct : entero);
const detalleCifra = (clave) => {
  const r = R[clave];
  if (!r) return null;
  if (r.tipo === "tasa") return `Diferencia: ${r.variacion_puntos >= 0 ? "+" : "−"}${decimal(Math.abs(r.variacion_puntos) * 100)} puntos porcentuales`;
  // Con conteos pequeños, "por escaño" redondea a 0.0: se expresa por cada 100 escaños.
  if (Math.max(r.por_congresista_2026, r.por_congresista_2021) < 1)
    return `Por cada 100 escaños: ${decimal(r.por_congresista_2026 * 100)} ahora y ${decimal(r.por_congresista_2021 * 100)} en 2021-2026`;
  return `Por escaño: ${decimal(r.por_congresista_2026)} ahora y ${decimal(r.por_congresista_2021)} en 2021-2026`;
};
if (D1) display(html`<div class="cifras cifras-3">${D1.resumen.map((r) => cifra({
  etiqueta: r.etiqueta,
  valor: fmtMedida(r.medida)(r.valor_2026),
  detalle: detalleCifra(r.medida),
  comparacion: `2021-2026 al día ${P.dia}: ${fmtMedida(r.medida)(r.valor_2021)}`,
  definicion: D1.medidas[r.medida],
  fuente: D1.fuentes_medida[r.medida][0], url: D1.fuentes_medida[r.medida][1], corte: D1.fecha_corte, ancla: "D1"
}))}</div>`);
```

## Todas las medidas de un vistazo

```js
if (D1) display(comoLeer(html`En cada gráfico, la línea azul acumula la cifra de 2026-2031 desde el 27 de julio y la gris punteada, la de 2021-2026 desde su propio 27 de julio. El eje horizontal cuenta los días desde la instalación. Si la azul va por encima, este Congreso lleva más; pasa el cursor para ver las dos fechas de cada día.`));
```

```js
if (D1) display(html`<div class="rejilla rejilla-3" style="margin-top:1rem">${D1.resumen.map((r) => {
  const f = fmtMedida(r.medida);
  const comp = r.valor_2026 === r.valor_2021 ? "igual" : r.valor_2026 > r.valor_2021 ? "más" : "menos";
  return tarjeta({
    id: `D1-${r.medida}`, ancla: "D1", nombre: `D1_${r.medida}`,
    titulo: r.etiqueta,
    subtitulo: html`<strong>${f(r.valor_2026)}</strong> ahora frente a ${f(r.valor_2021)} en 2021-2026 (${comp}).`,
    items: itemsLineas,
    grafico: resize((w) => lineasComparadas(D1.datos, {oscuro, ancho: w, campo: r.medida, diaCorte: P.dia, xMax: P.dia, formato: f, compacto: true,
      ariaLabel: `${r.etiqueta}: 2026-2031 frente a 2021-2026`})),
    definicion: D1.medidas[r.medida],
    fuente: D1.fuentes_medida[r.medida][0], url: D1.fuentes_medida[r.medida][1], corte: D1.fecha_corte, colores
  });
})}</div>`);
```

## Día a día, en detalle

<div class="filtros">

```js
const opciones = new Map((D1?.resumen ?? []).map((r) => [r.etiqueta, r.medida]));
const medida = view(Inputs.select(opciones, {label: "Medida", value: "propuestas_presentadas"}));
```

```js
const esTasa = R[medida]?.tipo === "tasa";
const escala = view(Inputs.radio(new Map([["Total", "total"], ["Por escaño", "escano"]]), {label: "Valores", value: "total", disabled: esTasa}));
```

```js
const anioCompleto = view(Inputs.toggle({label: "Ver el primer año completo de 2021-2026", value: false}));
```

</div>

```js
const porEscano = escala === "escano" && !esTasa;
const e21 = porEscano ? D1.escanos["2021"] : 1;
const e26 = porEscano ? D1.escanos["2026"] : 1;
const formato = esTasa ? pct : porEscano ? (v) => decimal(v) : entero;
const xMax = anioCompleto ? D1.datos.length - 1 : P.dia;
const etiqueta = R[medida].etiqueta;
const filasTabla = D1.datos.filter((d) => d.dia <= xMax).map((d) => ({
  dia: d.dia, fecha_2026: d.dia <= P.dia ? d.fecha_2026 : null,
  valor_2026: d.dia <= P.dia ? (d[`${medida}_2026`] == null ? null : d[`${medida}_2026`] / e26) : null,
  fecha_2021: d.fecha_2021, valor_2021: d[`${medida}_2021`] == null ? null : d[`${medida}_2021`] / e21
})).reverse();
```

```js
display(tarjeta({
  id: "D1", titulo: `${etiqueta}${porEscano ? " por escaño" : ""}, sumadas desde la instalación`,
  subtitulo: `2026-2031 hasta el día ${P.dia} frente a 2021-2026 ${anioCompleto ? "durante su primer año completo" : "hasta el mismo día"}.`,
  explicacion: anioCompleto
    ? "La línea gris continúa hasta el final del primer año de 2021-2026: muestra hacia dónde fue el Congreso anterior. La azul se detiene en el día de hoy."
    : "La línea azul es este Congreso y la gris punteada, el anterior. La raya vertical marca el día de hoy. Pasa el cursor sobre el gráfico para ver ambas cifras en cada día.",
  definicion: D1.medidas[medida],
  grafico: resize((w) => lineasComparadas(D1.datos, {
    oscuro, ancho: Math.min(w, 1100), campo: medida, diaCorte: P.dia, xMax, formato, escala21: e21, escala26: e26,
    ariaLabel: `${etiqueta}: acumulado por día del periodo, 2026-2031 frente a 2021-2026`
  })),
  items: itemsLineas,
  nota: porEscano ? `Por escaño: total entre ${D1.escanos["2026"]} escaños en 2026-2031 y entre ${D1.escanos["2021"]} en 2021-2026.` : null,
  filas: filasTabla, columnas: ["dia", "fecha_2026", "valor_2026", "fecha_2021", "valor_2021"],
  formatos: {valor_2021: formato, valor_2026: formato},
  nombre: `D1_${medida}${porEscano ? "_por_escano" : ""}`,
  fuente: D1.fuentes_medida[medida][0], url: D1.fuentes_medida[medida][1], corte: D1.fecha_corte, colores,
  contexto: `Día ${P.dia} del periodo: ${fecha(P.fecha_2026)} (2026-2031) y ${fecha(P.fecha_2021)} (2021-2026)`
}));
```

## ¿Las cifras de 2021-2026 son confiables?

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
  subtitulo: html`<strong>${nOk} de ${V.length}</strong> cifras oficiales coinciden exactamente; las diferencias se explican abajo.`,
  explicacion: "Antes de publicar la comparación, los conteos de 2021-2026 se compararon con el informe anual «Funcionamiento del Congreso 2021-2022» y con los resúmenes estadísticos mensuales del Área de Estadística, para las mismas fechas.",
  definicion: "Los meses se cuentan por fecha de presentación. Diferencia = cifra del tablero menos cifra oficial.",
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
  <p class="mensaje">${D1.definicion}</p>
  <ul>${Object.entries(D1.medidas).map(([k, v]) => html`<li><strong>${R[k]?.etiqueta ?? k}.</strong> ${v}</li>`)}</ul>
  <ul>${D1.notas.slice(1).map((n) => html`<li>${n}</li>`)}</ul>
  <div class="pie"><p>Fuentes de 2021-2026: <a href=${D1.url_2021.propuestas} target="_blank" rel="noopener">SPLEY (periodo 2021-2026)</a>, <a href=${D1.url_2021.mociones} target="_blank" rel="noopener">portal de mociones (periodo 2021-2026)</a> y <a href="https://wb2server.congreso.gob.pe/adlp-visor/#/" target="_blank" rel="noopener">Archivo Digital de la Legislación</a> · <a href="./metodologia#D1">¿Cómo se calcula?</a></p></div>
</section>`);
```
