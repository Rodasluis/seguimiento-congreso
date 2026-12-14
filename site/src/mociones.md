---
title: Mociones
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente, cabecera, botonExportar} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, mapaCalor, histograma, fijar} from "./components/graficos.js";
import {serie} from "./components/paleta.js";
import {entero, pct, dias, aFecha, diasEntre, mes as nombreMes} from "./components/formato.js";
import {buscarEnTextos, listaCoincidencias, normalizar} from "./components/busqueda.js";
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
  dias_desde_presentacion: diasEntre(d.fecha_presentacion, diaCorte),
  _texto: normalizar(`${d.sumilla} ${d.codigo}`)
}));
const categorias = [...CATEGORIAS, ...new Set(filas.map((d) => d.categoria).filter((c) => !CATEGORIAS.includes(c)))];
const INICIO = aFecha("2026-07-27");
const FIN = aFecha(corte);
const CAMARAS = new Map([["Congreso total", "T"], ["Diputados", "D"], ["Senado", "S"]]);
```

```js
display(cabecera({
  titulo: "Mociones",
  texto: "Pedidos de diputados y senadores para que el Pleno adopte un acuerdo: saludos, pronunciamientos y declaraciones de interés nacional, invitaciones a ministros, comisiones especiales o de investigación, interpelaciones y censuras. Volumen, tipo, etapa y tiempos de espera.",
  corte,
  enlaces: [{href: "./descargas/mociones-2026-2031.xlsx", texto: "Base de mociones (Excel)", descarga: true}]
}));
```

<div class="filtros">

```js
const consulta = view(Inputs.text({label: "Buscar", placeholder: "Sumilla, número o texto completo", type: "search", width: 260}));
```

```js
const camara = view(Inputs.select(CAMARAS, {label: "Cámara", value: "T"}));
```

```js
const bancadaSel = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id])]), {label: "Bancada"}));
```

```js
const categoriaInput = Inputs.select(["Todas", ...categorias], {label: "Tipo de moción"});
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
// Búsqueda en el texto completo de las mociones (índice Pagefind del sitio construido).
const enTexto = buscarEnTextos(consulta, "Moción");
```

```js
const q = normalizar(consulta?.trim());
const idsTexto = new Set(enTexto.resultados.map((r) => r.id));
const coincide = (d) => !q || d._texto.includes(q) || idsTexto.has(d.codigo);
const sinFecha = filas
  .filter((d) => camara === "T" || d.camara === camara)
  .filter((d) => bancadaSel == null || d.bancada_id === bancadaSel)
  .filter((d) => categoriaSel === "Todas" || d.categoria === categoriaSel)
  .filter(coincide);
const hastaFin = hasta ? new Date(+hasta + 864e5 - 1) : null;
const sel = sinFecha.filter((d) => (!desde || d.fecha >= desde) && (!hastaFin || d.fecha <= hastaFin));
const fuente = I.B1.fuente;
const url = I.B1.url;
const nombreCamara = [...CAMARAS].find(([, v]) => v === camara)[0];
const descripcion = `${nombreCamara}${bancadaSel ? `, ${NOMBRES[bancadaSel]}` : ""}${categoriaSel !== "Todas" ? `, ${categoriaSel.toLowerCase()}` : ""}${q ? `, «${consulta.trim()}»` : ""}`;
const nSaludos = sel.filter((d) => d.es_saludo).length;
const pendientes = sel.filter((d) => d.etapa === "Presentada");
const conAccionOtras = sel.filter((d) => !d.es_saludo && d.dias_hasta_primera_accion != null);
const medianaOtras = d3.median(conAccionOtras, (d) => d.dias_hasta_primera_accion);
if (q) {
  const porTexto = filas.filter((d) => idsTexto.has(d.codigo) && !d._texto.includes(q)).length;
  display(html`<p class="estado-busqueda">«${consulta.trim()}» reúne <strong>${entero(filas.filter(coincide).length)}</strong> mociones en todo el periodo${porTexto ? `, ${entero(porTexto)} de ellas solo por su texto completo` : ""}. Los demás filtros se aplican sobre ese resultado. Los saludos no tienen texto completo indexado.${enTexto.disponible ? "" : " El índice de texto completo no está disponible en esta vista: se busca solo en sumillas y números."}</p>`);
  display(listaCoincidencias(enTexto, {consulta: consulta.trim(), nombre: "mociones"}));
}
```

```js
display(html`<div class="cifras">
  ${cifra({etiqueta: "Mociones en la selección", valor: entero(sel.length), detalle: descripcion,
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones de ambas cámaras que cumplen los filtros, según su fecha de presentación.", fuente, url, corte})}
  ${cifra({etiqueta: "Proporción de saludos", valor: pct(sel.length ? nSaludos / sel.length : 0), detalle: `${entero(nSaludos)} de ${entero(sel.length)} mociones`,
    definicion: I.B1.definicion, fuente, url, corte})}
  ${cifra({etiqueta: "Sin trámite posterior a la presentación", valor: entero(pendientes.length), detalle: "En la etapa Presentada al corte",
    definicion: "Mociones de la selección cuyo estado sigue en la etapa Presentada, sin ninguna acción posterior a la presentación.", fuente: I.B3.fuente, url: I.B3.url, corte})}
  ${cifra({etiqueta: "Espera hasta la primera acción", valor: medianaOtras == null ? "—" : dias(medianaOtras), detalle: "Mediana, sin contar los saludos",
    definicion: I.B3.definicion, fuente: I.B3.fuente, url: I.B3.url, corte})}
</div>`);
```

## Presentación y tipos de moción

```js
const porCategoria = categorias.map((c) => ({categoria: c, clave: c, valor: sel.filter((d) => d.categoria === c).length}))
  .filter((d) => d.valor > 0)
  .map((d) => ({...d, etiqueta: `${entero(d.valor)} (${pct(sel.length ? d.valor / sel.length : 0)})`}));
const semanas = d3.utcWeek.count(desde ?? INICIO, hastaFin ?? FIN) || 1;
const mayor = porCategoria.length ? d3.greatest(porCategoria, (d) => d.valor) : null;
display(html`<div class="rejilla rejilla-2-1">
  ${tarjeta({
    id: "B1", nombre: "mociones_por_mes", titulo: "Mociones presentadas por semana",
    subtitulo: html`<strong>${entero(sel.length)}</strong> mociones en el periodo elegido, un promedio de ${entero(Math.round(sel.length / semanas))} por semana. Al seleccionar un tramo del gráfico se ajustan las fechas de toda la página.`,
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones, por semana de presentación (de lunes a domingo).",
    grafico: sinFecha.length ? resize((width) => columnasTiempo(sinFecha, {oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
      etiquetaY: "Mociones por semana", ariaLabel: "Mociones presentadas por semana",
      alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))})) : html`<p class="definicion">Ninguna moción cumple los filtros.</p>`,
    filas: d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.categoria).flatMap(([mes, xs]) => xs.map(([categoria, mociones]) => ({mes, categoria, mociones}))).sort((a, b) => d3.ascending(a.mes, b.mes)),
    fuente, url, corte
  })}
  ${tarjeta({
    id: "B1-tipo", nombre: "mociones_por_categoria", titulo: "Mociones por tipo",
    subtitulo: mayor ? html`<strong>${mayor.categoria}</strong> es la categoría más frecuente: ${pct(mayor.valor / sel.length)} de la selección.` : null,
    definicion: "Categoría que agrupa los tipos de moción de ambas cámaras según el catálogo del proyecto (los nombres de tipo difieren entre Diputados y Senado).",
    grafico: porCategoria.length ? resize((width) => barrasH(porCategoria, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones por tipo"})) : "",
    filas: porCategoria.map((d) => ({categoria: d.categoria, mociones: d.valor})),
    fuente, url, corte
  })}
</div>`);
```

## Bancadas

<p class="bajada">Bancada que el portal asigna a cada moción. Las bancadas siguen el orden del catálogo, no el de su resultado.</p>

```js
const saludoBancada = ORDEN_BANCADAS.map((b) => {
  const de = sel.filter((d) => d.bancada_id === b.id);
  const s = de.filter((d) => d.es_saludo).length;
  return {categoria: b.nombre, clave: b.id, mociones: de.length, saludos: s, valor: de.length ? s / de.length : 0,
    etiqueta: `${pct(de.length ? s / de.length : 0)} (${s} de ${de.length})`, color: oscuro ? b.color_oscuro : b.color_claro};
}).filter((d) => d.mociones > 0);
const cuentaBancada = saludoBancada.map((d) => ({...d, valor: d.mociones - d.saludos, etiqueta: `${entero(d.mociones - d.saludos)} de ${entero(d.mociones)}`}));
const sinDatos = html`<p class="definicion">Ninguna moción cumple los filtros.</p>`;
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B1-bancada", nombre: "mociones_no_saludo_por_bancada", titulo: "Mociones distintas de saludos, por bancada",
    subtitulo: html`<strong>${entero(sel.length - nSaludos)}</strong> mociones de la selección son pronunciamientos, invitaciones, comisiones, interpelaciones o censuras.`,
    grafico: cuentaBancada.length ? resize((width) => barrasH(cuentaBancada, {oscuro, ancho: width, ariaLabel: "Mociones que no son saludos, por bancada"})) : sinDatos,
    definicion: "Mociones de la selección de cualquier categoría distinta de Saludo, según la bancada asignada por el portal. Junto a cada barra, el total de mociones de la bancada.",
    nota: "Las bancadas tienen tamaños distintos, y la cantidad de mociones no mide su calidad ni su importancia.",
    filas: cuentaBancada.map((d) => ({bancada: d.categoria, mociones: d.mociones, saludos: d.saludos})),
    fuente, url, corte
  })}
  ${tarjeta({
    id: "B1-saludos", nombre: "proporcion_saludos_por_bancada", titulo: "Proporción de saludos, por bancada",
    subtitulo: html`En el conjunto de la selección, <strong>${pct(sel.length ? nSaludos / sel.length : 0)}</strong> (${entero(nSaludos)} de ${entero(sel.length)}).`,
    definicion: I.B1.definicion,
    grafico: saludoBancada.length ? resize((width) => barrasH(saludoBancada, {oscuro, ancho: width, xMax: 1, ariaLabel: "Proporción de mociones de saludo por bancada"})) : sinDatos,
    filas: saludoBancada.map((d) => ({bancada: d.categoria, mociones: d.mociones, saludos: d.saludos, proporcion_saludos: Math.round(d.valor * 1000) / 1000})),
    fuente, url, corte
  })}
</div>`);
```

## Etapa del trámite

```js
const etapaInput = Inputs.select(["Todas", ...ETAPAS], {label: "Etapa"});
const etapaSel = Generators.input(etapaInput);
```

```js
const conteo = ETAPAS.map((e) => ({clave: e, nombre: e, valor: sel.filter((d) => d.etapa === e).length}));
const matriz = categorias.flatMap((c) => ETAPAS.map((e) => {
  const n = sel.filter((d) => d.categoria === c && d.etapa === e).length;
  const tot = sel.filter((d) => d.categoria === c).length;
  return {categoria: c, etapa: e, valor: n, total: tot};
})).filter((d) => d.total > 0);
const sal = sel.filter((d) => d.es_saludo), otras = sel.filter((d) => !d.es_saludo);
const enPresentada = (g) => pct(g.length ? g.filter((d) => d.etapa === "Presentada").length / g.length : 0);
display(html`<div class="rejilla rejilla-1-2">
  ${tarjeta({
    id: "B2", titulo: "Mociones según su etapa en el trámite",
    subtitulo: html`<strong>${pct(sel.length ? pendientes.length / sel.length : 0)}</strong> de la selección permanece en la etapa Presentada. Al elegir una etapa, el registro inferior muestra sus mociones.`,
    definicion: I.B2.definicion,
    grafico: resize((width) => embudo(conteo, {oscuro, ancho: width, unidad: "mociones", seleccion: etapaSel === "Todas" ? null : etapaSel,
      ariaLabel: "Mociones por etapa", alElegir: (k) => fijar(etapaInput, k === etapaSel ? "Todas" : k)})),
    filas: conteo.map((d) => ({etapa: d.nombre, mociones: d.valor})),
    nota: I.B2.notas.join(" "),
    fuente, url: I.B2.url, corte
  })}
  ${tarjeta({
    id: "B2-tipo", nombre: "mociones_categoria_etapa", titulo: "Etapa del trámite por tipo de moción",
    subtitulo: html`Permanecen en la etapa Presentada <strong>${enPresentada(otras)}</strong> de las mociones distintas de saludos y ${enPresentada(sal)} de los saludos. Al elegir una celda se filtran el tipo y la etapa.`,
    definicion: "Mociones de la selección por categoría y etapa al corte. La intensidad del color es proporcional al número de mociones de cada celda.",
    grafico: matriz.length ? resize((width) => mapaCalor(matriz, {oscuro, ancho: width, x: "etapa", y: "categoria", dominioX: ETAPAS, dominioY: categorias.filter((c) => matriz.some((d) => d.categoria === c)),
      etiquetaColor: "Mociones", ariaLabel: "Mociones por tipo y etapa",
      titulo: (d) => `${d.categoria}\n${d.etapa}: ${entero(d.valor)} de ${entero(d.total)} (${pct(d.total ? d.valor / d.total : 0)})`,
      alElegir: (d) => (fijar(categoriaInput, d.categoria), fijar(etapaInput, d.etapa))})) : sinDatos,
    filas: matriz.map(({categoria, etapa, valor, total}) => ({categoria, etapa, mociones: valor, total})),
    fuente, url: I.B2.url, corte
  })}
</div>`);
```

```js
const registros = sel
  .filter((d) => etapaSel === "Todas" || d.etapa === etapaSel)
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion) || d3.descending(a.numero, b.numero));
const COLUMNAS = ["codigo", "camara_nombre", "fecha_presentacion", "categoria", "sumilla", "bancada", "n_firmantes", "etapa", "estado_portal", "dias_sin_movimiento", "url_portal"];
display(html`<section class="tarjeta" id="registros">
  <h3>Registro de mociones${etapaSel === "Todas" ? "" : ` en la etapa «${etapaSel}»`}${categoriaSel !== "Todas" ? ` (${categoriaSel})` : ""}</h3>
  <p class="mensaje"><strong>${entero(registros.length)}</strong> mociones, de la más reciente a la más antigua. Cada fila enlaza a su registro oficial.</p>
  <div class="filtros">${etapaInput}</div>
  ${tablaDatos(registros, {columnas: COLUMNAS, filasVisibles: 12, formatos: {camara_nombre: (c) => c, sumilla: (t) => html`<span title=${t}>${t && t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie">${pieFuente({fuente, corte, url})}<div class="acciones">${botonExportar(registros, `mociones_${diaCorte}`, COLUMNAS)}</div></div>
</section>`);
```

## Tiempos de espera

<p class="bajada">Tras su presentación, cada moción espera el trámite de la Junta de Portavoces, integrada por la Mesa Directiva y los portavoces de los grupos parlamentarios. La primera acción es el primer movimiento registrado después de la presentación con un estado distinto de «Para ser vista por la Junta de Portavoces».</p>

```js
const grupos = [["Saludos", (d) => d.es_saludo], ["Otras mociones", (d) => !d.es_saludo]];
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
const pendOtras = pendientes.filter((d) => !d.es_saludo).map((d) => d.dias_desde_presentacion);
display(html`<div class="rejilla rejilla-3">
  ${tarjeta({
    id: "B3", nombre: "espera_primera_accion", titulo: "Días hasta la primera acción",
    subtitulo: "Mediana entre las mociones que ya registran alguna acción.",
    definicion: I.B3.definicion,
    grafico: barrasAccion.length ? resize((width) => barrasH(barrasAccion, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta la primera acción"})) : html`<p class="definicion">Ninguna moción de la selección registra una acción.</p>`,
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte
  })}
  ${tarjeta({
    id: "B3-pendientes", nombre: "mociones_pendientes", titulo: "Mociones sin trámite",
    subtitulo: "Mociones sin ninguna acción desde su presentación y mediana de días transcurridos.",
    definicion: "Mociones de la selección cuyo estado sigue en la etapa Presentada, es decir, sin una acción posterior a la presentación. Días contados hasta la fecha de corte.",
    grafico: barrasPend.length ? resize((width) => barrasH(barrasPend, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones pendientes"})) : html`<p class="definicion">No hay mociones pendientes en la selección.</p>`,
    nota: I.B3.notas.join(" "),
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte
  })}
  ${tarjeta({
    id: "B3-dias", nombre: "dias_espera_pendientes", titulo: "Antigüedad de las mociones pendientes",
    subtitulo: html`<strong>${entero(pendOtras.length)}</strong> mociones distintas de saludos siguen sin acción.`,
    definicion: "Distribución de los días transcurridos entre la presentación y la fecha de corte de las mociones que no son de saludo y siguen en la etapa Presentada.",
    grafico: pendOtras.length ? resize((width) => histograma(pendOtras, {oscuro, ancho: width, alto: 170, etiquetaX: "Días esperando", unidad: "mociones", ariaLabel: "Días de espera de las mociones pendientes"})) : html`<p class="definicion">No hay mociones pendientes que no sean saludos.</p>`,
    filas: d3.rollups(pendOtras, (v) => v.length, (v) => v).sort((a, b) => a[0] - b[0]).map(([dias_desde_presentacion, mociones]) => ({dias_desde_presentacion, mociones})),
    fuente: I.B3.fuente, url: I.B3.url, corte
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
const medidaTxt = medida === "Propuestas de parlamentarios" ? "Propuestas de diputados y senadores" : medida;
display(tarjeta({
  id: "B1-actividad", nombre: "actividad_mes_bancada", titulo: `${medidaTxt}, por mes y bancada`,
  subtitulo: `${nombreCamara}. Esta matriz responde solo al filtro de cámara.`,
  definicion: actividad.definicion,
  grafico: resize((width) => mapaCalor(celdas, {oscuro, ancho: width, x: "mes", y: "fila", dominioX: meses, dominioY: filasCalor, formatoX: nombreMes,
    etiquetaColor: medidaTxt, ariaLabel: `${medidaTxt} por mes y bancada`, titulo: (d) => `${d.fila}\n${nombreMes(d.mes)}: ${entero(d.valor)}`})),
  nota: "Julio de 2026 incluye solo los días desde la instalación (27 de julio) y el último mes llega hasta la fecha de corte. La intensidad del color es proporcional a la cantidad del mes.",
  filas: celdas.map((d) => ({bancada: d.fila, mes: d.mes, valor: d.valor})),
  fuente: medida.startsWith("Propuestas") ? I.A1.fuente : fuente, url: medida.startsWith("Propuestas") ? I.A1.url : url, corte
}));
```
