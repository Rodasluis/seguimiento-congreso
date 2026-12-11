// Gráficos reutilizables (Observable Plot) con las reglas de la guía de visualización:
// barras de máximo 24 px con extremo de dato redondeado (4 px), líneas de 2 px,
// rejilla fina y recesiva, etiquetas en tinta de texto y tooltip en cada marca.
import * as Plot from "npm:@observablehq/plot";
import * as d3 from "npm:d3";
import {tinta} from "./paleta.js";

const ALTO_BANDA = 34; // con padding 0.35 deja barras de unos 22 px
const anchoTexto = (textos, min = 40, max = 340) =>
  Math.max(min, Math.min(max, Math.ceil(d3.max(textos, (t) => String(t ?? "").length) * 6.6) + 14));

function estilo(t) {
  return {fontSize: "12px", fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', color: t.texto, background: "transparent"};
}

// Notifica a un input de Observable que su valor cambió.
export function fijar(input, valor) {
  input.value = valor;
  input.dispatchEvent(new Event("input", {bubbles: true}));
}

// Barras horizontales por categoría (una barra por fila de datos).
// datos: [{categoria, valor, etiqueta, color?, detalle?}]
export function barrasH(datos, {oscuro, ancho = 640, dominio, formato = (v) => v, colorFijo, xMax, xEtiqueta = null,
  seleccion = null, ariaLabel = "Gráfico de barras", margenIzq = null, porcentaje = false} = {}) {
  const t = tinta(oscuro);
  const cats = dominio ?? datos.map((d) => d.categoria);
  const max = xMax ?? d3.max(datos, (d) => d.valor) ?? 1;
  return Plot.plot({
    width: ancho,
    height: cats.length * ALTO_BANDA + 30,
    marginLeft: margenIzq ?? anchoTexto(cats, 60, 300),
    marginRight: anchoTexto(datos.map((d) => d.etiqueta ?? formato(d.valor)), 40, 260),
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, max], label: xEtiqueta, grid: false, axis: null, tickFormat: porcentaje ? ".0%" : undefined},
    y: {domain: cats, label: null, padding: 0.35, tickSize: 0},
    marks: [
      Plot.barX(datos, {
        x: "valor", y: "categoria", rx2: 4,
        fill: (d) => (seleccion != null && d.clave !== seleccion ? (oscuro ? "#3a3a3a" : "#d4d4d4") : d.color ?? colorFijo),
        ariaLabel: (d) => `${d.categoria}: ${d.etiqueta ?? formato(d.valor)}`
      }),
      Plot.ruleX([0], {stroke: t.eje}),
      Plot.text(datos, {x: "valor", y: "categoria", text: (d) => d.etiqueta ?? formato(d.valor), dx: 6, textAnchor: "start", fill: t.texto}),
      Plot.tip(datos, Plot.pointerY({
        x: "valor", y: "categoria",
        title: (d) => [d.categoria, d.etiqueta ?? formato(d.valor), d.detalle].filter(Boolean).join("\n"),
        fill: t.superficie, stroke: t.rejilla, textPadding: 8
      }))
    ]
  });
}

// Columnas por periodo (semana o mes) con un rango resaltado y pincel para elegirlo.
// filas: objetos con un campo de fecha (Date). Devuelve el SVG con la propiedad onRango.
export function columnasTiempo(filas, {oscuro, ancho = 640, campo = "fecha", intervalo = d3.utcWeek, desde, hasta,
  dominio, alElegir, etiquetaY = "Propuestas por semana", ariaLabel = "Columnas por semana"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  const tenue = oscuro ? "#3a3a3a" : "#d4d4d4";
  const fmt = d3.utcFormat("%d/%m/%Y");
  const periodos = d3.rollups(filas, (v) => v.length, (d) => +intervalo.floor(d[campo]))
    .map(([inicio, n]) => {
      const i = new Date(inicio), f = intervalo.offset(i, 1);
      return {inicio: i, fin: f, medio: new Date((+i + +f) / 2), n,
        dentro: (!desde || f > desde) && (!hasta || i <= hasta)};
    })
    .sort((a, b) => a.inicio - b.inicio);
  const MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"];
  const chart = Plot.plot({
    width: ancho,
    height: 220,
    marginLeft: 44,
    marginBottom: 30,
    style: estilo(t),
    ariaLabel,
    x: {type: "utc", domain: dominio, label: null, ticks: d3.utcMonth, tickFormat: (d) => `${MESES[d.getUTCMonth()]} ${d.getUTCFullYear()}`},
    y: {label: etiquetaY, labelArrow: "none"},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1}),
      Plot.rectY(periodos, {
        x1: "inicio", x2: "fin", y: "n", ry2: 4, insetLeft: 1, insetRight: 1,
        fill: (d) => (d.dentro ? color : tenue)
      }),
      Plot.ruleY([0], {stroke: t.eje}),
      Plot.tip(periodos, Plot.pointerX({
        x: "medio", y: "n",
        title: (d) => `Del ${fmt(d.inicio)} al ${fmt(new Date(+d.fin - 864e5))}\n${d.n} registros`,
        fill: t.superficie, stroke: t.rejilla
      }))
    ]
  });
  if (alElegir) {
    const x = chart.scale("x");
    const y = chart.scale("y");
    const [y0, y1] = y.range;
    const pincel = d3.brushX()
      .extent([[x.range[0], Math.min(y0, y1)], [x.range[1], Math.max(y0, y1)]])
      .on("end", ({selection, sourceEvent}) => {
        if (!sourceEvent) return;
        if (!selection) return alElegir(null);
        alElegir(selection.map((px) => x.invert(px)));
      });
    const g = d3.select(chart).append("g").attr("class", "pincel").attr("aria-hidden", "true").call(pincel);
    g.selectAll(".selection").attr("fill", t.secundario).attr("fill-opacity", 0.15).attr("stroke", t.secundario);
  }
  return chart;
}

// Embudo: una barra por etapa; el clic elige la etapa (alElegir recibe la clave).
export function embudo(etapas, {oscuro, ancho = 640, seleccion = null, alElegir, ariaLabel = "Embudo por etapa", unidad = "propuestas"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  const tenue = oscuro ? "#3a3a3a" : "#d4d4d4";
  const total = d3.sum(etapas, (d) => d.valor);
  const datos = etapas.map((d) => ({...d, porcentaje: total ? d.valor / total : 0}));
  const chart = Plot.plot({
    width: ancho,
    height: datos.length * ALTO_BANDA + 20,
    marginLeft: 210,
    marginRight: 130,
    style: estilo(t),
    ariaLabel,
    x: {axis: null, domain: [0, d3.max(datos, (d) => d.valor) || 1]},
    y: {domain: datos.map((d) => d.nombre), label: null, padding: 0.35, tickSize: 0},
    marks: [
      Plot.barX(datos, {
        x: "valor", y: "nombre", rx2: 4,
        fill: (d) => (seleccion == null || d.clave === seleccion ? color : tenue),
        ariaLabel: (d) => `${d.nombre}: ${d.valor} ${unidad}`
      }),
      Plot.ruleX([0], {stroke: t.eje}),
      Plot.text(datos, {
        x: "valor", y: "nombre", dx: 6, textAnchor: "start", fill: t.texto,
        text: (d) => `${d3.format(",")(d.valor)} (${d3.format(".1%")(d.porcentaje)})`
      }),
      Plot.tip(datos, Plot.pointerY({
        x: "valor", y: "nombre",
        title: (d) => `${d.nombre}\n${d3.format(",")(d.valor)} ${unidad} (${d3.format(".1%")(d.porcentaje)})\nClic para ver los registros`,
        fill: t.superficie, stroke: t.rejilla
      }))
    ]
  });
  chart.style.cursor = "pointer";
  if (alElegir) chart.addEventListener("click", () => chart.value && alElegir(chart.value.clave));
  return chart;
}

// Mapa de calor (filas × columnas) con un solo tono secuencial y el valor en cada celda.
export function mapaCalor(datos, {oscuro, ancho = 900, x = "mes", y = "fila", valor = "valor", dominioX, dominioY,
  formatoX = (d) => d, etiquetaColor = "Cantidad", ariaLabel = "Mapa de calor", alElegir, titulo = (d) => ""} = {}) {
  const t = tinta(oscuro);
  const max = d3.max(datos, (d) => d[valor]) || 1;
  const rango = oscuro ? ["#1f2a38", "#9dc8f7"] : ["#eef5fe", "#0f4a96"];
  const chart = Plot.plot({
    width: ancho,
    height: (dominioY?.length ?? 8) * 36 + 50,
    marginLeft: anchoTexto(dominioY ?? datos.map((d) => d[y]), 60, 340),
    marginTop: 30,
    style: estilo(t),
    ariaLabel,
    padding: 0.06,
    x: {domain: dominioX, label: null, tickFormat: formatoX, axis: "top", tickSize: 0},
    y: {domain: dominioY, label: null, tickSize: 0},
    color: {type: "linear", domain: [0, max], range: rango, label: etiquetaColor},
    marks: [
      Plot.cell(datos, {x, y, fill: valor, rx: 3, inset: 1}),
      Plot.text(datos, {
        x, y, text: (d) => (d[valor] ? d3.format(",")(d[valor]) : ""),
        fill: (d) => (oscuro ? (d[valor] / max > 0.55 ? "#0b0b0b" : "#efefef") : d[valor] / max > 0.5 ? "#ffffff" : "#191919")
      }),
      Plot.tip(datos, Plot.pointer({x, y, title: titulo, fill: t.superficie, stroke: t.rejilla}))
    ]
  });
  if (alElegir) {
    chart.style.cursor = "pointer";
    chart.addEventListener("click", () => chart.value && alElegir(chart.value));
  }
  return chart;
}

// Curva acumulada (concentración) con línea de referencia del 50%.
export function curvaConcentracion(puntos, {oscuro, ancho = 420, marca, total, ariaLabel = "Curva de concentración"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  return Plot.plot({
    width: ancho,
    height: 260,
    marginLeft: 48,
    marginRight: 20,
    marginBottom: 40,
    style: estilo(t),
    ariaLabel,
    x: {label: "Congresistas (de más a menos propuestas como autor principal)", domain: [0, total ?? d3.max(puntos, (d) => d.congresistas)], labelArrow: "none", labelAnchor: "center"},
    y: {label: "Proporción acumulada de propuestas", domain: [0, 1], tickFormat: ".0%", grid: true, labelArrow: "none"},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1}),
      Plot.ruleY([0.5], {stroke: t.secundario, strokeWidth: 1.5, strokeDasharray: "6,4"}),
      Plot.text([0.5], {y: (d) => d, x: total ?? d3.max(puntos, (d) => d.congresistas), text: () => "50%", dy: -8, textAnchor: "end", fill: t.secundario}),
      Plot.line(puntos, {x: "congresistas", y: "proporcion_acumulada", stroke: color, strokeWidth: 2, curve: "step-after"}),
      marca ? Plot.dot([marca], {x: "congresistas", y: "proporcion_acumulada", r: 5, fill: color, stroke: t.superficie, strokeWidth: 2}) : null,
      marca ? Plot.text([marca], {x: "congresistas", y: "proporcion_acumulada", text: (d) => `${d.congresistas} congresistas`, dx: 8, dy: 10, textAnchor: "start", fill: t.texto}) : null,
      Plot.tip(puntos, Plot.pointerX({x: "congresistas", y: "proporcion_acumulada",
        title: (d) => `${d.congresistas} congresistas\n${d3.format(".1%")(d.proporcion_acumulada)} de las propuestas`, fill: t.superficie, stroke: t.rejilla}))
    ]
  });
}

// Línea de tiempo de casos: un renglón por caso, un punto por movimiento.
export function lineaTiempo(eventos, {oscuro, ancho = 900, casos, dominioX, ariaLabel = "Línea de tiempo"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  const ultimo = d3.rollup(eventos, (v) => d3.greatest(v, (d) => d.fecha), (d) => d.caso);
  const primero = d3.rollup(eventos, (v) => d3.least(v, (d) => d.fecha), (d) => d.caso);
  const tramos = casos.map((c) => ({caso: c, x1: primero.get(c)?.fecha, x2: ultimo.get(c)?.fecha, resultado: eventos.find((e) => e.caso === c && e.resultado)?.resultado ?? ""}));
  return Plot.plot({
    width: ancho,
    height: casos.length * 38 + 50,
    marginLeft: anchoTexto(casos, 80, 320),
    marginRight: 230,
    style: estilo(t),
    ariaLabel,
    x: {type: "utc", domain: dominioX, label: null, grid: true, tickFormat: (d) => d3.utcFormat("%d/%m")(d)},
    y: {domain: casos, label: null, tickSize: 0},
    marks: [
      Plot.gridX({stroke: t.rejilla, strokeOpacity: 1}),
      Plot.link(tramos, {x1: "x1", x2: "x2", y1: "caso", y2: "caso", stroke: t.eje, strokeWidth: 2}),
      Plot.dot(eventos, {x: "fecha", y: "caso", r: 5, fill: color, stroke: t.superficie, strokeWidth: 2}),
      Plot.text(tramos, {x: "x2", y: "caso", text: "resultado", dx: 10, textAnchor: "start", fill: t.texto, lineWidth: 22}),
      Plot.tip(eventos, Plot.pointer({x: "fecha", y: "caso",
        title: (d) => `${d3.utcFormat("%d/%m/%Y")(d.fecha)}\n${d.estado}${d.detalle ? `\n${d.detalle.slice(0, 220)}${d.detalle.length > 220 ? "…" : ""}` : ""}`,
        fill: t.superficie, stroke: t.rejilla, lineWidth: 40}))
    ]
  });
}

// Colores de las opciones de voto: escala divergente azul ↔ rojo con gris neutro al centro
// (validada con validate_palette.js; el gris falla el piso de croma por diseño, es el punto medio).
export function coloresVoto(oscuro) {
  return oscuro
    ? {a_favor: "#338ced", abstencion: "#c8c8c8", en_contra: "#eb6263"}
    : {a_favor: "#2370cd", abstencion: "#9c9c9c", en_contra: "#ec4647"};
}
export const OPCIONES_VOTO = [
  {clave: "a_favor", etiqueta: "A favor"},
  {clave: "abstencion", etiqueta: "Abstención"},
  {clave: "en_contra", etiqueta: "En contra"}
];

// Barras horizontales apiladas por opción de voto. filas: {clave, categoria, a_favor, abstencion,
// en_contra, detalle}. Hueco de 2 px entre segmentos; clic en una fila llama a alElegir(clave).
export function votosApilados(filas, {oscuro, ancho = 760, xMax, seleccion = null, alElegir, ariaLabel = "Votos por opción"} = {}) {
  const t = tinta(oscuro);
  const col = coloresVoto(oscuro);
  const cats = filas.map((d) => d.categoria);
  const max = xMax ?? d3.max(filas, (d) => d.a_favor + d.abstencion + d.en_contra) ?? 1;
  const segmentos = filas.flatMap((d) => {
    let x = 0;
    return OPCIONES_VOTO.map((o) => {
      const s = {...d, opcion: o.etiqueta, clave_opcion: o.clave, x1: x, x2: x + d[o.clave], n: d[o.clave]};
      x += d[o.clave];
      return s;
    }).filter((s) => s.n > 0);
  });
  const tenue = (d) => seleccion != null && d.clave !== seleccion;
  const chart = Plot.plot({
    width: ancho,
    height: cats.length * ALTO_BANDA + 30,
    marginLeft: anchoTexto(cats, 80, 330),
    marginRight: 92,
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, max], axis: null},
    y: {domain: cats, label: null, padding: 0.35, tickSize: 0},
    marks: [
      Plot.rectX(segmentos, {
        x1: "x1", x2: "x2", y: "categoria", insetRight: 1, insetLeft: 1,
        fill: (d) => col[d.clave_opcion], fillOpacity: (d) => (tenue(d) ? 0.28 : 1),
        rx: 3, ariaLabel: (d) => `${d.categoria}: ${d.opcion} ${d.n}`
      }),
      Plot.ruleX([0], {stroke: t.eje}),
      Plot.text(filas, {
        x: (d) => d.a_favor + d.abstencion + d.en_contra, y: "categoria", dx: 6, textAnchor: "start", fill: t.texto,
        text: (d) => `${d.a_favor} · ${d.abstencion} · ${d.en_contra}`
      }),
      Plot.tip(segmentos, Plot.pointer({
        x: (d) => (d.x1 + d.x2) / 2, y: "categoria",
        title: (d) => [d.categoria, `${d.opcion}: ${d.n}`, d.detalle].filter(Boolean).join("\n"),
        fill: t.superficie, stroke: t.rejilla, textPadding: 8
      }))
    ]
  });
  if (alElegir) {
    chart.style.cursor = "pointer";
    chart.addEventListener("click", () => chart.value && alElegir(chart.value.clave));
  }
  return chart;
}

// Comparativo 2021-2026 vs 2026-2031 por día del periodo: dos líneas acumuladas.
// 2026-2031 en azul continuo; 2021-2026, la referencia, en gris punteado. Ambas con
// etiqueta directa al día del corte, regla vertical en ese día y tooltip con las dos fechas.
export function lineasComparadas(filas, {oscuro, ancho = 760, campo, diaCorte, xMax, formato = (v) => v,
  escala21 = 1, escala26 = 1, ariaLabel = "Comparación por día del periodo"} = {}) {
  const t = tinta(oscuro);
  const azul = oscuro ? "#338ced" : "#2370cd";
  const gris = oscuro ? "#9c9c9c" : "#666666";
  const v21 = (d) => (d[`${campo}_2021`] == null ? null : d[`${campo}_2021`] / escala21);
  const v26 = (d) => (d[`${campo}_2026`] == null ? null : d[`${campo}_2026`] / escala26);
  const visibles = filas.filter((d) => d.dia <= xMax);
  const hoy = filas.find((d) => d.dia === diaCorte) ?? {};
  const a = v26(hoy), b = v21(hoy);
  const arriba26 = (a ?? 0) >= (b ?? 0);
  const fechaTxt = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : "—");
  const yMax = d3.max(visibles, (d) => Math.max(v21(d) ?? 0, v26(d) ?? 0)) || 1;
  return Plot.plot({
    width: ancho,
    height: 340,
    marginLeft: 52,
    marginRight: 150,
    marginBottom: 40,
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, xMax], label: "Días desde la instalación (27 de julio) →", labelAnchor: "left", grid: false},
    y: {domain: [0, yMax * 1.08], label: null, grid: true, tickFormat: formato, ticks: 5},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1}),
      Plot.ruleY([0], {stroke: t.eje}),
      Plot.ruleX([diaCorte], {stroke: t.eje, strokeDasharray: "2,3"}),
      Plot.text([diaCorte], {x: (d) => d, frameAnchor: "top", dy: -2, text: () => `Corte: día ${diaCorte}`, fill: t.secundario, textAnchor: "end", dx: -4}),
      Plot.lineY(visibles, {x: "dia", y: v21, stroke: gris, strokeWidth: 2, strokeDasharray: "6,4", curve: "step-after"}),
      Plot.lineY(visibles.filter((d) => d.dia <= diaCorte), {x: "dia", y: v26, stroke: azul, strokeWidth: 2, curve: "step-after"}),
      Plot.dot([hoy], {x: "dia", y: v26, r: 4, fill: azul, stroke: t.superficie, strokeWidth: 2}),
      Plot.dot([hoy], {x: "dia", y: v21, r: 4, fill: gris, stroke: t.superficie, strokeWidth: 2}),
      Plot.text([hoy], {x: "dia", y: v26, text: () => `2026-2031: ${formato(a)}`, textAnchor: "start", dx: 8, dy: arriba26 ? -7 : 9, fill: t.texto, fontWeight: 600}),
      Plot.text([hoy], {x: "dia", y: v21, text: () => `2021-2026: ${formato(b)}`, textAnchor: "start", dx: 8, dy: arriba26 ? 9 : -7, fill: t.texto}),
      Plot.ruleX(visibles, Plot.pointerX({x: "dia", stroke: t.eje})),
      Plot.tip(visibles, Plot.pointerX({
        x: "dia", y: (d) => Math.max(v21(d) ?? 0, v26(d) ?? 0),
        title: (d) => [`Día ${d.dia}`,
          `2026-2031 (${fechaTxt(d.fecha_2026)}): ${d.dia <= diaCorte ? formato(v26(d)) : "aún no llega"}`,
          `2021-2026 (${fechaTxt(d.fecha_2021)}): ${formato(v21(d))}`].join("\n"),
        fill: t.superficie, stroke: t.rejilla, textPadding: 8
      }))
    ]
  });
}
