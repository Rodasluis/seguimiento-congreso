---
title: Mociones
---

# Mociones

<p class="entrada">Las mociones son pedidos que los congresistas presentan para que el Pleno se pronuncie: saludos, declaraciones de interés, invitaciones a ministros, comisiones investigadoras o especiales, interpelaciones y censuras. Aquí se ve cuántas son de saludo, en qué etapa está cada categoría y cuánto esperan en la Junta de Portavoces.</p>

```js
import {tarjeta, tablaDatos} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, mapaCalor, fijar} from "./components/graficos.js";
import {tinta, serie} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, aFecha, diasEntre, mes as nombreMes} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const lista = FileAttachment("data/mociones.json").json();
const actividad = FileAttachment("data/actividad.json").json();
const oscuro = Generators.dark();
```

```js
const I = base.indicadores;
const corte = lista.fecha_corte;
const diaCorte = corte.slice(0, 10);
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const ORDEN_BANCADAS = [...base.bancadas].sort((a, b) => a.orden - b.orden);
const ETAPAS = ["Presentada", "Leída", "En agenda", "Tramitada", "Aprobada", "Archivada", "Retirada"];
const CATEGORIAS = ["Saludo", "Declaración de interés nacional o necesidad pública", "Invitación a ministros", "Comisión especial", "Comisión de investigación", "Interpelación o censura"];
const filas = lista.datos.map((d) => ({
  ...d,
  fecha: aFecha(d.fecha_presentacion),
  bancada: NOMBRES[d.bancada_id] ?? "",
  camara_nombre: d.camara === "D" ? "Diputados" : "Senado",
  dias_desde_presentacion: diasEntre(d.fecha_presentacion, diaCorte)
}));
const categorias = [...CATEGORIAS, ...new Set(filas.map((d) => d.categoria).filter((c) => !CATEGORIAS.includes(c)))];
const INICIO = aFecha("2026-07-27");
const FIN = aFecha(corte);
const CAMARAS = new Map([["Congreso total", "T"], ["Diputados", "D"], ["Senado", "S"]]);
```

<div class="filtros">

```js
const camara = view(Inputs.select(CAMARAS, {label: "Cámara", value: "T"}));
```

```js
const bancadaSel = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id])]), {label: "Bancada"}));
```

```js
const categoriaInput = Inputs.select(["Todas", ...categorias], {label: "Categoría"});
const categoriaSel = Generators.input(categoriaInput);
display(categoriaInput);
```

```js
const desdeInput = Inputs.date({label: "Desde", value: INICIO, min: INICIO, max: FIN});
const hastaInput = Inputs.date({label: "Hasta", value: FIN, min: INICIO, max: FIN});
const desde = Generators.input(desdeInput);
const hasta = Generators.input(hastaInput);
display(desdeInput);
display(hastaInput);
display(Inputs.button("Restablecer", {reduce: () => (fijar(desdeInput, INICIO), fijar(hastaInput, FIN), fijar(categoriaInput, "Todas"))}));
```

</div>

```js
const sinFecha = filas
  .filter((d) => camara === "T" || d.camara === camara)
  .filter((d) => bancadaSel == null || d.bancada_id === bancadaSel)
  .filter((d) => categoriaSel === "Todas" || d.categoria === categoriaSel);
const hastaFin = hasta ? new Date(+hasta + 864e5 - 1) : null;
const sel = sinFecha.filter((d) => (!desde || d.fecha >= desde) && (!hastaFin || d.fecha <= hastaFin));
const colores = tinta(oscuro);
const fuente = I.B1.fuente;
const url = I.B1.url;
const nombreCamara = [...CAMARAS].find(([, v]) => v === camara)[0];
const contexto = `${nombreCamara}${bancadaSel ? `, ${NOMBRES[bancadaSel]}` : ""}${categoriaSel !== "Todas" ? `, ${categoriaSel}` : ""}. Presentadas entre el ${fecha(desde?.toISOString())} y el ${fecha(hasta?.toISOString())}.`;
```

```js
html`<p class="corte">Mostrando <strong>${entero(sel.length)}</strong> mociones: ${nombreCamara}${bancadaSel ? `, ${NOMBRES[bancadaSel]}` : ""}${categoriaSel !== "Todas" ? `, ${categoriaSel}` : ""}, presentadas entre el ${fecha(desde?.toISOString())} y el ${fecha(hasta?.toISOString())}. Corte: ${fechaHora(corte)}.</p>`
```

## Presentadas y proporción de saludos

```js
display(tarjeta({
  id: "B1", nombre: "mociones_por_semana", contexto, titulo: "Mociones presentadas por semana",
  subtitulo: `${entero(sel.length)} mociones en el periodo elegido. Arrastra sobre el gráfico para elegir fechas.`,
  definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones, por semana de presentación.",
  grafico: resize((width) => columnasTiempo(sinFecha, {oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
    etiquetaY: "Mociones por semana", ariaLabel: "Mociones presentadas por semana",
    alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))})),
  filas: d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.categoria).flatMap(([mes, xs]) => xs.map(([categoria, mociones]) => ({mes, categoria, mociones}))).sort((a, b) => d3.ascending(a.mes, b.mes)),
  fuente, url, corte, colores
}));
```

```js
const nSaludos = sel.filter((d) => d.es_saludo).length;
const saludoBancada = ORDEN_BANCADAS.map((b) => {
  const de = sel.filter((d) => d.bancada_id === b.id);
  const s = de.filter((d) => d.es_saludo).length;
  return {categoria: b.nombre, clave: b.id, mociones: de.length, saludos: s, valor: de.length ? s / de.length : 0,
    etiqueta: `${pct(de.length ? s / de.length : 0)} (${s} de ${de.length})`, color: oscuro ? b.color_oscuro : b.color_claro};
}).filter((d) => d.mociones > 0);
const porCategoria = categorias.map((c) => ({categoria: c, clave: c, valor: sel.filter((d) => d.categoria === c).length}))
  .filter((d) => d.valor > 0)
  .map((d) => ({...d, etiqueta: `${entero(d.valor)} (${pct(sel.length ? d.valor / sel.length : 0)})`}));
display(html`<div class="fila-dos">
  ${tarjeta({
    id: "B1", titulo: "Proporción de mociones de saludo, por bancada", contexto,
    subtitulo: `${pct(sel.length ? nSaludos / sel.length : 0)} de las mociones de la selección son de saludo (${entero(nSaludos)} de ${entero(sel.length)}).`,
    definicion: I.B1.definicion,
    grafico: saludoBancada.length ? resize((width) => barrasH(saludoBancada, {oscuro, ancho: width, xMax: 1, ariaLabel: "Proporción de mociones de saludo por bancada"})) : html`<p>Sin mociones en la selección.</p>`,
    nota: "Bancada asignada por el portal a cada moción. Las bancadas van en el orden fijo del catálogo, no según su resultado.",
    filas: saludoBancada.map((d) => ({bancada: d.categoria, mociones: d.mociones, saludos: d.saludos, proporcion_saludos: Math.round(d.valor * 1000) / 1000})),
    fuente, url, corte, colores
  })}
  ${tarjeta({
    id: "B1", nombre: "mociones_por_categoria", contexto, titulo: "Mociones por categoría",
    definicion: "Categoría que agrupa los tipos de moción de ambas cámaras (catálogo tipos_mocion.csv).",
    grafico: resize((width) => barrasH(porCategoria, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones por categoría"})),
    filas: porCategoria.map((d) => ({categoria: d.categoria, mociones: d.valor})),
    fuente, url, corte, colores
  })}
</div>`);
```

## En qué etapa están

```js
const etapaInput = Inputs.select(["Todas", ...ETAPAS], {label: "Etapa elegida"});
const etapaSel = Generators.input(etapaInput);
```

```js
const conteo = ETAPAS.map((e) => ({clave: e, nombre: e, valor: sel.filter((d) => d.etapa === e).length}));
const matriz = categorias.flatMap((c) => ETAPAS.map((e) => {
  const n = sel.filter((d) => d.categoria === c && d.etapa === e).length;
  const tot = sel.filter((d) => d.categoria === c).length;
  return {categoria: c, etapa: e, valor: n, total: tot};
})).filter((d) => d.total > 0);
display(tarjeta({
  id: "B2", titulo: "Embudo de mociones por etapa", contexto,
  subtitulo: "Haz clic en una barra para ver sus mociones en la tabla de abajo.",
  definicion: I.B2.definicion,
  grafico: resize((width) => embudo(conteo, {oscuro, ancho: width, unidad: "mociones", seleccion: etapaSel === "Todas" ? null : etapaSel,
    ariaLabel: "Embudo de mociones por etapa", alElegir: (k) => fijar(etapaInput, k === etapaSel ? "Todas" : k)})),
  filas: conteo.map((d) => ({etapa: d.nombre, mociones: d.valor})),
  nota: I.B2.notas.join(" "),
  fuente, url: I.B2.url, corte, colores
}));
display(tarjeta({
  id: "B2", nombre: "mociones_categoria_etapa", contexto, titulo: "Mociones por categoría y etapa",
  subtitulo: "Cada celda es el número de mociones de esa categoría que hoy están en esa etapa. Haz clic en una celda para ver sus mociones.",
  definicion: "Mismo embudo, separado por categoría. El color es más oscuro cuantas más mociones hay en la celda.",
  grafico: resize((width) => mapaCalor(matriz, {oscuro, ancho: width, x: "etapa", y: "categoria", dominioX: ETAPAS, dominioY: categorias.filter((c) => matriz.some((d) => d.categoria === c)),
    etiquetaColor: "Mociones", ariaLabel: "Mociones por categoría y etapa",
    titulo: (d) => `${d.categoria}\n${d.etapa}: ${entero(d.valor)} de ${entero(d.total)} (${pct(d.total ? d.valor / d.total : 0)})`,
    alElegir: (d) => (fijar(categoriaInput, d.categoria), fijar(etapaInput, d.etapa))})),
  filas: matriz.map(({categoria, etapa, valor, total}) => ({categoria, etapa, mociones: valor, total})),
  fuente, url: I.B2.url, corte, colores
}));
```

```js
const textoBusqueda = Inputs.text({label: "Buscar en la sumilla", placeholder: "Por ejemplo: ministro, Puno, salud"});
const busqueda = Generators.input(textoBusqueda);
```

```js
const normalizar = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const registros = sel
  .filter((d) => etapaSel === "Todas" || d.etapa === etapaSel)
  .filter((d) => !busqueda || normalizar(`${d.sumilla} ${d.codigo}`).includes(normalizar(busqueda)))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion) || d3.descending(a.numero, b.numero));
const COLUMNAS = ["codigo", "camara_nombre", "fecha_presentacion", "categoria", "sumilla", "bancada", "n_firmantes", "etapa", "estado_portal", "dias_sin_movimiento", "url_portal"];
const boton = html`<button type="button" class="boton">Descargar estas ${entero(registros.length)} filas (CSV)</button>`;
boton.onclick = () => descargarCSV(registros, `mociones_${diaCorte}`, COLUMNAS, ETIQUETAS);
display(html`<section class="tarjeta" id="registros">
  <h3>Mociones ${etapaSel === "Todas" ? "en todas las etapas" : `en la etapa «${etapaSel}»`}${categoriaSel !== "Todas" ? ` (${categoriaSel})` : ""}</h3>
  <p class="definicion">Una fila por moción, con enlace a su registro en el portal de mociones. Puedes ordenar por cualquier columna haciendo clic en su encabezado.</p>
  <div class="filtros">${etapaInput}${textoBusqueda}</div>
  ${tablaDatos(registros, {columnas: COLUMNAS, filasVisibles: 15, formatos: {camara_nombre: (c) => c, sumilla: (t) => html`<span title=${t}>${t && t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie"><p>Fuente: ${fuente}. Corte: ${fechaHora(corte)}. <a href=${url} target="_blank" rel="noopener">Registro oficial</a> · <a href="./metodologia#B2">¿Cómo se calcula?</a></p><div class="acciones">${boton}</div></div>
</section>`);
```

## Espera en la Junta de Portavoces

```js
const grupos = [["Saludo", (d) => d.es_saludo], ["Resto (no son de saludo)", (d) => !d.es_saludo]];
const espera = grupos.map(([nombre, f]) => {
  const g = sel.filter(f);
  const con = g.filter((d) => d.dias_hasta_primera_accion != null);
  const pend = g.filter((d) => d.etapa === "Presentada");
  return {grupo: nombre, con_accion: con.length, mediana_dias_primera_accion: d3.median(con, (d) => d.dias_hasta_primera_accion) ?? null,
    pendientes: pend.length, mediana_dias_pendientes: d3.median(pend, (d) => d.dias_desde_presentacion) ?? null,
    p90_dias_pendientes: pend.length ? d3.quantile(pend, 0.9, (d) => d.dias_desde_presentacion) : null};
});
const barrasAccion = espera.filter((d) => d.con_accion).map((d) => ({categoria: d.grupo, clave: d.grupo, valor: d.mediana_dias_primera_accion,
  etiqueta: `${d.mediana_dias_primera_accion} días (${entero(d.con_accion)} mociones)`}));
const barrasPend = espera.filter((d) => d.pendientes).map((d) => ({categoria: d.grupo, clave: d.grupo, valor: d.pendientes,
  etiqueta: `${entero(d.pendientes)} (mediana: ${d.mediana_dias_pendientes} días)`}));
display(html`<div class="fila-dos">
  ${tarjeta({
    id: "B3", titulo: "Días hasta la primera acción (mediana)", contexto,
    subtitulo: "Mociones de la selección que ya tuvieron alguna acción.",
    definicion: I.B3.definicion,
    grafico: barrasAccion.length ? resize((width) => barrasH(barrasAccion, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta la primera acción"})) : html`<p>Ninguna moción de la selección tuvo acción todavía.</p>`,
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte, colores
  })}
  ${tarjeta({
    id: "B3", nombre: "mociones_pendientes", contexto, titulo: "Mociones que aún esperan (etapa Presentada)",
    subtitulo: "Cantidad y mediana de días transcurridos desde su presentación hasta el corte.",
    definicion: "Mociones de la selección cuyo estado sigue en la etapa Presentada, es decir, sin una acción posterior a la presentación.",
    grafico: barrasPend.length ? resize((width) => barrasH(barrasPend, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones pendientes"})) : html`<p>No hay mociones pendientes en la selección.</p>`,
    nota: I.B3.notas.join(" "),
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte, colores
  })}
</div>`);
```

## Actividad mensual por bancada

<div class="filtros">

```js
const medida = view(Inputs.radio(["Mociones (todas)", "Mociones que no son de saludo", "Propuestas de parlamentarios"], {label: "Medida", value: "Mociones que no son de saludo"}));
```

</div>

```js
const act = actividad.datos.filter((d) => d.medida === medida && (camara === "T" || d.camara === camara));
const celdas = d3.rollups(act, (v) => d3.sum(v, (d) => d.valor), (d) => d.bancada_id, (d) => d.mes)
  .flatMap(([b, xs]) => xs.map(([mes, valor]) => ({fila: NOMBRES[b] ?? "Sin bancada", mes, valor})));
const meses = [...new Set(actividad.datos.map((d) => d.mes))].sort();
const filasCalor = ORDEN_BANCADAS.map((b) => b.nombre).filter((n) => celdas.some((d) => d.fila === n));
// Celdas sin registros = 0, para que la cuadrícula quede completa.
for (const fila of filasCalor) for (const m of meses) if (!celdas.some((d) => d.fila === fila && d.mes === m)) celdas.push({fila, mes: m, valor: 0});
display(tarjeta({
  id: "B1", nombre: "actividad_mes_bancada", contexto: `${nombreCamara}. ${medida} por mes.`, titulo: `${medida} por mes y bancada`,
  subtitulo: `${nombreCamara}. No responde a los filtros de bancada, categoría ni fechas.`,
  definicion: actividad.definicion,
  grafico: resize((width) => mapaCalor(celdas, {oscuro, ancho: width, x: "mes", y: "fila", dominioX: meses, dominioY: filasCalor, formatoX: nombreMes,
    etiquetaColor: medida, ariaLabel: `${medida} por mes y bancada`, titulo: (d) => `${d.fila}\n${nombreMes(d.mes)}: ${entero(d.valor)}`})),
  nota: "Julio de 2026 solo incluye los días desde la instalación (27 de julio) y el último mes llega hasta la fecha de corte. Las bancadas van en el orden fijo del catálogo.",
  filas: celdas.map((d) => ({bancada: d.fila, mes: d.mes, valor: d.valor})),
  fuente: medida.startsWith("Propuestas") ? I.A1.fuente : fuente, url: medida.startsWith("Propuestas") ? I.A1.url : url, corte, colores
}));
```
