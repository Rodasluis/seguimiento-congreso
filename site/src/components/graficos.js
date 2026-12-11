// Gráficos reutilizables (Observable Plot) con las reglas de la guía de visualización:
// barras de máximo 24 px con extremo de dato redondeado (4 px), líneas de 2 px,
// rejilla fina y recesiva, etiquetas en tinta de texto y tooltip en cada marca.
import * as Plot from "npm:@observablehq/plot";
import * as d3 from "npm:d3";
import {tinta} from "./paleta.js";

const ALTO_BANDA = 34; // con padding 0.35 deja barras de unos 22 px
const anchoTexto = (textos, min = 40, max = 340) =>
  Math.max(min, Math.min(max, Math.ceil(d3.max(textos, (t) => String(t ?? "").length) * 6.6) + 14));

// En pantallas angostas los márgenes de texto (etiquetas a la izquierda, valores a la derecha)
// no pueden comerse el gráfico: juntos ocupan como máximo una fracción del ancho (`tope`).
// Se achica la columna de etiquetas, cuyos textos se recortan con "…" (el nombre completo
// sigue en el tooltip y en la tabla de datos); los valores de la derecha se mantienen, salvo
// con `ambos`, para textos que se pueden partir en varias líneas.
function margenes(ancho, izq, der, {tope = 0.62, ambos = false} = {}) {
  const max = Math.max(120, ancho * tope);
  if (izq + der <= max) return [izq, der];
  if (ambos) {
    const f = max / (izq + der);
    return [Math.round(izq * f), Math.round(der * f)];
  }
  return [Math.max(56, Math.round(max - der)), der];
}
const recortar = (margen) => (t) => {
  const s = String(t ?? ""), n = Math.max(5, Math.floor((margen - 14) / 6.6));
  return s.length > n ? `${s.slice(0, n - 1)}…` : s;
};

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
  const [izq, der] = margenes(ancho, margenIzq ?? anchoTexto(cats, 60, 300), anchoTexto(datos.map((d) => d.etiqueta ?? formato(d.valor)), 40, 260));
  return Plot.plot({
    width: ancho,
    height: cats.length * ALTO_BANDA + 30,
    marginLeft: izq,
    marginRight: der,
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, max], label: xEtiqueta, grid: false, axis: null, tickFormat: porcentaje ? ".0%" : undefined},
    y: {domain: cats, label: null, padding: 0.35, tickSize: 0, tickFormat: recortar(izq)},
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
  const [izq, der] = margenes(ancho, anchoTexto(datos.map((d) => d.nombre), 60, 230),
    anchoTexto(datos.map((d) => `${d3.format(",")(d.valor)} (${d3.format(".1%")(d.porcentaje)})`), 60, 140), {tope: 0.7});
  const chart = Plot.plot({
    width: ancho,
    height: datos.length * ALTO_BANDA + 20,
    marginLeft: izq,
    marginRight: der,
    style: estilo(t),
    ariaLabel,
    x: {axis: null, domain: [0, d3.max(datos, (d) => d.valor) || 1]},
    y: {domain: datos.map((d) => d.nombre), label: null, padding: 0.35, tickSize: 0, tickFormat: recortar(izq)},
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
  const [izq] = margenes(ancho, anchoTexto(dominioY ?? datos.map((d) => d[y]), 60, 340), 0, {tope: 0.4});
  const chart = Plot.plot({
    width: ancho,
    height: (dominioY?.length ?? 8) * 36 + 50,
    marginLeft: izq,
    marginTop: 30,
    style: estilo(t),
    ariaLabel,
    padding: 0.06,
    x: {domain: dominioX, label: null, tickFormat: formatoX, axis: "top", tickSize: 0},
    y: {domain: dominioY, label: null, tickSize: 0, tickFormat: recortar(izq)},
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
export function curvaConcentracion(puntos, {oscuro, ancho = 420, marca, total, unidad = "Diputados", ariaLabel = "Curva de concentración"} = {}) {
  const u = unidad.toLowerCase();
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
    x: {label: `${unidad} (de más a menos propuestas como autor principal)`, domain: [0, total ?? d3.max(puntos, (d) => d.congresistas)], labelArrow: "none", labelAnchor: "center"},
    y: {label: "Proporción acumulada de propuestas", domain: [0, 1], tickFormat: ".0%", grid: true, labelArrow: "none"},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1}),
      Plot.ruleY([0.5], {stroke: t.secundario, strokeWidth: 1.5, strokeDasharray: "6,4"}),
      Plot.text([0.5], {y: (d) => d, x: total ?? d3.max(puntos, (d) => d.congresistas), text: () => "50%", dy: -8, textAnchor: "end", fill: t.secundario}),
      Plot.line(puntos, {x: "congresistas", y: "proporcion_acumulada", stroke: color, strokeWidth: 2, curve: "step-after"}),
      marca ? Plot.dot([marca], {x: "congresistas", y: "proporcion_acumulada", r: 5, fill: color, stroke: t.superficie, strokeWidth: 2}) : null,
      marca ? Plot.text([marca], {x: "congresistas", y: "proporcion_acumulada", text: (d) => `${d.congresistas} ${u}`, dx: 8, dy: 10, textAnchor: "start", fill: t.texto}) : null,
      Plot.tip(puntos, Plot.pointerX({x: "congresistas", y: "proporcion_acumulada",
        title: (d) => `${d.congresistas} ${u}\n${d3.format(".1%")(d.proporcion_acumulada)} de las propuestas`, fill: t.superficie, stroke: t.rejilla}))
    ]
  });
}

// Línea de tiempo de casos: un renglón por caso, un punto por movimiento.
// En pantallas angostas (< 600 px) el nombre del caso y su resultado van sobre la línea,
// en vez de ocupar márgenes que dejarían el gráfico sin espacio.
export function lineaTiempo(eventos, {oscuro, ancho = 900, casos, dominioX, ariaLabel = "Línea de tiempo"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  const ultimo = d3.rollup(eventos, (v) => d3.greatest(v, (d) => d.fecha), (d) => d.caso);
  const primero = d3.rollup(eventos, (v) => d3.least(v, (d) => d.fecha), (d) => d.caso);
  const tramos = casos.map((c) => ({caso: c, x1: primero.get(c)?.fecha, x2: ultimo.get(c)?.fecha, resultado: eventos.find((e) => e.caso === c && e.resultado)?.resultado ?? ""}));
  const angosto = ancho < 600;
  const [izq, der] = angosto ? [10, 18] : margenes(ancho, anchoTexto(casos, 80, 320), 230, {tope: 0.7, ambos: true});
  const tip = Plot.tip(eventos, Plot.pointer({x: "fecha", y: "caso",
    title: (d) => `${d.caso}\n${d3.utcFormat("%d/%m/%Y")(d.fecha)}\n${d.estado}${d.detalle ? `\n${d.detalle.slice(0, 220)}${d.detalle.length > 220 ? "…" : ""}` : ""}`,
    fill: t.superficie, stroke: t.rejilla, lineWidth: angosto ? 24 : 40}));
  return Plot.plot({
    width: ancho,
    height: casos.length * (angosto ? 66 : 38) + 50,
    marginLeft: izq,
    marginRight: der,
    marginTop: angosto ? 46 : 20,
    style: estilo(t),
    ariaLabel,
    x: {type: "utc", domain: dominioX, label: null, grid: true, ticks: Math.max(2, Math.floor((ancho - izq - der) / 90)),
      tickFormat: (d) => d3.utcFormat("%d/%m")(d)},
    y: angosto ? {domain: casos, axis: null} : {domain: casos, label: null, tickSize: 0, tickFormat: recortar(izq)},
    marks: [
      Plot.gridX({stroke: t.rejilla, strokeOpacity: 1, ticks: Math.max(2, Math.floor((ancho - izq - der) / 90))}),
      Plot.link(tramos, {x1: "x1", x2: "x2", y1: "caso", y2: "caso", stroke: t.eje, strokeWidth: 2}),
      Plot.dot(eventos, {x: "fecha", y: "caso", r: 5, fill: color, stroke: t.superficie, strokeWidth: 2}),
      // En el celular: el caso en negrita y debajo su resultado, ambos sobre la línea.
      angosto ? Plot.text(tramos, {y: "caso", frameAnchor: "left", dy: -27, textAnchor: "start", fill: t.texto, fontWeight: 600,
        text: "caso", lineWidth: Math.floor((ancho - izq - der) / 12), textOverflow: "ellipsis"}) : null,
      angosto ? Plot.text(tramos, {y: "caso", frameAnchor: "left", dy: -13, textAnchor: "start", fill: t.secundario,
        text: "resultado", lineWidth: Math.floor((ancho - izq - der) / 11), textOverflow: "ellipsis"}) : null,
      angosto ? null : Plot.text(tramos, {x: "x2", y: "caso", text: "resultado", dx: 10, textAnchor: "start", fill: t.texto,
            lineWidth: Math.max(6, Math.floor((der - 16) / 11))}),
      tip
    ]
  });
}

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
  const conUmbral = filas.filter((d) => d.requeridos != null);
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
  const [izq, der] = margenes(ancho, anchoTexto(cats, 80, 330), 92, {tope: 0.66});
  const chart = Plot.plot({
    width: ancho,
    height: cats.length * ALTO_BANDA + 30,
    marginLeft: izq,
    marginRight: der,
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, max], axis: null},
    y: {domain: cats, label: null, padding: 0.35, tickSize: 0, tickFormat: recortar(izq)},
    marks: [
      Plot.rectX(segmentos, {
        x1: "x1", x2: "x2", y: "categoria", insetRight: 1, insetLeft: 1,
        fill: (d) => col[d.clave_opcion], fillOpacity: (d) => (tenue(d) ? 0.28 : 1),
        rx: 3, ariaLabel: (d) => `${d.categoria}: ${d.opcion} ${d.n}`
      }),
      Plot.ruleX([0], {stroke: t.eje}),
      // Votos a favor que exige la norma: raya vertical en tinta de texto.
      Plot.tickX(conUmbral, {x: "requeridos", y: "categoria", stroke: t.texto, strokeWidth: 2, inset: -3}),
      Plot.text(filas, {
        x: (d) => d.a_favor + d.abstencion + d.en_contra, y: "categoria", dx: 6, textAnchor: "start", fill: t.texto,
        text: (d) => `${d.a_favor} · ${d.abstencion} · ${d.en_contra}`
      }),
      Plot.tip(segmentos, Plot.pointer({
        x: (d) => (d.x1 + d.x2) / 2, y: "categoria",
        title: (d) => [d.categoria, `${d.opcion}: ${d.n}`, d.requeridos != null ? `Votos a favor requeridos: ${d.requeridos}` : null, d.detalle].filter(Boolean).join("\n"),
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
  escala21 = 1, escala26 = 1, compacto = false, ariaLabel = "Comparación por día del periodo"} = {}) {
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
    height: compacto ? 170 : 340,
    marginLeft: compacto ? 44 : 52,
    marginRight: compacto ? 12 : 150,
    marginBottom: compacto ? 28 : 40,
    marginTop: compacto ? 12 : 20,
    style: estilo(t),
    ariaLabel,
    x: {domain: [0, xMax], label: compacto ? null : "Días desde la instalación (27 de julio) →", labelAnchor: "left", grid: false, ticks: compacto ? 4 : undefined},
    y: {domain: [0, yMax * 1.08], label: null, grid: true, tickFormat: formato, ticks: compacto ? 3 : 5},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1, ticks: compacto ? 3 : 5}),
      Plot.ruleY([0], {stroke: t.eje}),
      compacto ? null : Plot.ruleX([diaCorte], {stroke: t.eje, strokeDasharray: "2,3"}),
      compacto ? null : Plot.text([diaCorte], {x: (d) => d, frameAnchor: "top", dy: -2, text: () => `Corte: día ${diaCorte}`, fill: t.secundario, textAnchor: "end", dx: -4}),
      Plot.lineY(visibles, {x: "dia", y: v21, stroke: gris, strokeWidth: 2, strokeDasharray: "6,4", curve: "step-after"}),
      Plot.lineY(visibles.filter((d) => d.dia <= diaCorte), {x: "dia", y: v26, stroke: azul, strokeWidth: 2, curve: "step-after"}),
      Plot.dot([hoy], {x: "dia", y: v26, r: 4, fill: azul, stroke: t.superficie, strokeWidth: 2}),
      Plot.dot([hoy], {x: "dia", y: v21, r: 4, fill: gris, stroke: t.superficie, strokeWidth: 2}),
      compacto ? null : Plot.text([hoy], {x: "dia", y: v26, text: () => `2026-2031: ${formato(a)}`, textAnchor: "start", dx: 8, dy: arriba26 ? -7 : 9, fill: t.texto, fontWeight: 600}),
      compacto ? null : Plot.text([hoy], {x: "dia", y: v21, text: () => `2021-2026: ${formato(b)}`, textAnchor: "start", dx: 8, dy: arriba26 ? 9 : -7, fill: t.texto}),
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

// Gráfico mínimo (chispa) para las cifras de la portada, sobre fondo azul marino:
// la serie en tono atenuado y el último periodo en el acento, con tooltip.
export function chispa(serie, {ancho = 240, alto = 46, formatoX = (d) => d, unidad = "", ariaLabel = "Tendencia"} = {}) {
  const tenue = "rgba(255, 255, 255, 0.55)";
  const acento = "#9dc8f7";
  const ultimo = serie.at(-1);
  return Plot.plot({
    width: ancho, height: alto, margin: 4, marginTop: 6, marginBottom: 4,
    style: {color: "#ffffff", background: "transparent", fontSize: "11px", fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'},
    ariaLabel,
    x: {axis: null, type: "utc"}, y: {axis: null, domain: [0, d3.max(serie, (d) => d.y) || 1]},
    marks: [
      Plot.areaY(serie, {x: "x", y: "y", fill: "rgba(255, 255, 255, 0.10)", curve: "monotone-x"}),
      Plot.lineY(serie, {x: "x", y: "y", stroke: tenue, strokeWidth: 2, curve: "monotone-x"}),
      Plot.dot([ultimo], {x: "x", y: "y", r: 4, fill: acento, stroke: "#0f2a4f", strokeWidth: 2}),
      Plot.tip(serie, Plot.pointerX({x: "x", y: "y", title: (d) => `${formatoX(d.x)}\n${d3.format(",")(d.y)} ${unidad}`,
        fill: "#0b1f3a", stroke: "rgba(255,255,255,0.25)", textPadding: 6}))
    ]
  });
}

// Barra segmentada alta (una sola barra que se reparte en partes), con la proporción
// impresa en cada parte que tenga espacio, leyenda y tooltip al pasar o enfocar.
// partes: [{nombre, valor, color, texto?}]
export function segmentada(partes, {unidad = "", ariaLabel = "Distribución"} = {}) {
  const total = d3.sum(partes, (d) => d.valor) || 1;
  const visibles = partes.filter((d) => d.valor > 0);
  const fmt = d3.format(".0%");
  const cont = document.createElement("div");
  const barra = document.createElement("div");
  barra.className = "segmentada";
  barra.setAttribute("role", "img");
  barra.setAttribute("aria-label", `${ariaLabel}: ${visibles.map((d) => `${d.nombre} ${d3.format(",")(d.valor)} (${fmt(d.valor / total)})`).join("; ")}`);
  for (const d of visibles) {
    const p = d.valor / total;
    const seg = document.createElement("div");
    seg.style.flex = `${p} 1 0`;
    seg.style.background = d.color;
    seg.style.color = d.texto ?? "#ffffff";
    seg.tabIndex = 0;
    seg.dataset.tip = `${d.nombre}\n${d3.format(",")(d.valor)} ${unidad} (${d3.format(".1%")(p)})`;
    if (p >= 0.07) seg.innerHTML = `<span>${fmt(p)}</span>`;
    barra.append(seg);
  }
  const ley = document.createElement("div");
  ley.className = "leyenda";
  ley.innerHTML = visibles.map((d) => `<span><i style="background:${d.color}"></i>${d.nombre}: ${d3.format(",")(d.valor)}</span>`).join("");
  cont.append(barra, ley);
  return cont;
}

// Columnas apiladas por semana (series fijas, p. ej. por cámara), con 2 px de separación
// entre segmentos y tooltip con el desglose de la semana.
// filas: [{semana: "AAAA-MM-DD", <serie>: n, ...}], series: [{clave, nombre, color}]
export function columnasApiladas(filas, {oscuro, ancho = 640, alto = 220, series, etiquetaY = "Por semana", ariaLabel = "Columnas por semana"} = {}) {
  const t = tinta(oscuro);
  const MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"];
  const fmt = d3.utcFormat("%d/%m/%Y");
  const largo = filas.map((f) => {
    const inicio = new Date(`${f.semana}T00:00:00Z`);
    return {...f, inicio, fin: d3.utcDay.offset(inicio, 7), medio: d3.utcDay.offset(inicio, 3.5), total: d3.sum(series, (s) => f[s.clave] ?? 0)};
  });
  // Apilado calculado aquí (y1, y2) para no depender del agrupamiento por intervalos.
  const segs = largo.flatMap((f) => {
    let y = 0;
    return series.map((s) => {
      const n = f[s.clave] ?? 0;
      const seg = {...f, serie: s.nombre, color: s.color, n, y1: y, y2: y + n};
      y += n;
      return seg;
    });
  }).filter((d) => d.n > 0);
  return Plot.plot({
    width: ancho, height: alto, marginLeft: 40, marginBottom: 28,
    style: estilo(t), ariaLabel,
    x: {type: "utc", label: null, ticks: d3.utcMonth, tickFormat: (d) => `${MESES[d.getUTCMonth()]}`},
    y: {label: etiquetaY, labelArrow: "none", ticks: 4},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1, ticks: 4}),
      Plot.rectY(segs, {x1: "inicio", x2: "fin", y1: "y1", y2: "y2", fill: "color", insetLeft: 1.5, insetRight: 1.5, insetTop: 1, insetBottom: 1}),
      Plot.ruleY([0], {stroke: t.eje}),
      Plot.tip(largo, Plot.pointerX({x: "medio", y: "total",
        title: (d) => [`Semana del ${fmt(d.inicio)} al ${fmt(d3.utcDay.offset(d.fin, -1))}`, ...series.map((s) => `${s.nombre}: ${d3.format(",")(d[s.clave] ?? 0)}`), `Total: ${d3.format(",")(d.total)}`].join("\n"),
        fill: t.superficie, stroke: t.rejilla, textPadding: 8}))
    ]
  });
}

// Histograma de personas (cuántos diputados o senadores tienen 0, 1, 2… registros) con la
// columna de la persona elegida resaltada. Cuenta personas, no ordena a nadie.
export function histograma(valores, {oscuro, ancho = 640, alto = 200, marca = null, etiquetaX = "Cantidad", unidad = "personas", ariaLabel = "Distribución"} = {}) {
  const t = tinta(oscuro);
  const max = d3.max(valores) ?? 0;
  const paso = max <= 30 ? 1 : Math.ceil(max / 25);
  const bins = d3.range(0, max + 1, paso).map((x0) => {
    const x1 = x0 + paso;
    const n = valores.filter((v) => v >= x0 && v < x1).length;
    return {x0, x1, n, elegido: marca != null && marca >= x0 && marca < x1,
      rango: paso === 1 ? `${x0}` : `${x0} a ${x1 - 1}`};
  });
  const acento = oscuro ? "#338ced" : "#2370cd";
  const gris = oscuro ? "#4a4a4a" : "#c9c9c9";
  return Plot.plot({
    width: ancho, height: alto, marginLeft: 40, marginBottom: 36,
    style: estilo(t), ariaLabel,
    x: {label: etiquetaX, labelAnchor: "center", labelArrow: "none", domain: [0, max + paso]},
    y: {label: `Número de ${unidad}`, labelArrow: "none", ticks: 4},
    marks: [
      Plot.gridY({stroke: t.rejilla, strokeOpacity: 1, ticks: 4}),
      Plot.rectY(bins, {x1: "x0", x2: "x1", y: "n", insetLeft: 1, insetRight: 1, ry2: 3, fill: (d) => (d.elegido ? acento : gris)}),
      Plot.ruleY([0], {stroke: t.eje}),
      Plot.tip(bins, Plot.pointerX({x: (d) => (d.x0 + d.x1) / 2, y: "n",
        title: (d) => `${d.rango}: ${d.n} ${unidad}${d.elegido ? "\n(aquí está la persona elegida)" : ""}`, fill: t.superficie, stroke: t.rejilla}))
    ]
  });
}

// Columnas verticales simples por categoría ordenada (p. ej. meses), con el valor encima.
// datos: [{categoria, valor, etiqueta?, detalle?}]
export function columnas(datos, {oscuro, ancho = 520, alto = 200, formatoX = (d) => d, etiquetaY = null, ariaLabel = "Columnas"} = {}) {
  const t = tinta(oscuro);
  const color = oscuro ? "#338ced" : "#2370cd";
  const multilinea = datos.some((d) => String(formatoX(d.categoria)).includes("\n"));
  return Plot.plot({
    width: ancho, height: alto, marginLeft: 36, marginBottom: multilinea ? 42 : 28, marginTop: 22,
    style: estilo(t), ariaLabel,
    x: {domain: datos.map((d) => d.categoria), label: null, tickFormat: formatoX, tickSize: 0, padding: 0.3},
    y: {label: etiquetaY, labelArrow: "none", ticks: 4, grid: false, axis: null},
    marks: [
      Plot.barY(datos, {x: "categoria", y: "valor", fill: color, ry1: 0, ry2: 4}),
      Plot.ruleY([0], {stroke: t.eje}),
      Plot.text(datos, {x: "categoria", y: "valor", text: (d) => d.etiqueta ?? d3.format(",")(d.valor), dy: -8, fill: t.texto}),
      Plot.tip(datos, Plot.pointerX({x: "categoria", y: "valor", title: (d) => [String(formatoX(d.categoria)).replace("\n", " "), d.etiqueta ?? d3.format(",")(d.valor), d.detalle].filter(Boolean).join("\n"),
        fill: t.superficie, stroke: t.rejilla}))
    ]
  });
}
