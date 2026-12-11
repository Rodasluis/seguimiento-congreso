---
title: Mociones
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, mapaCalor, histograma, fijar} from "./components/graficos.js";
import {tinta, serie} from "./components/paleta.js";
import {entero, pct, dias, fecha, fechaHora, fechaHoraCorta, aFecha, diasEntre, mes as nombreMes} from "./components/formato.js";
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

<div class="cabecera">
  <h1>Mociones</h1>
  <p>Una moción es un pedido de uno o más diputados o senadores para que el Pleno se pronuncie: un saludo, una declaración, invitar a un ministro, crear una comisión, interpelar o censurar. Aquí ves cuántas hay, de qué tipo son y cuánto esperan una respuesta.</p>
  <div class="chips"><span class="chip">Datos al ${fechaHoraCorta(corte)}</span><span class="chip">Los filtros cambian todos los gráficos, salvo donde se indica</span></div>
</div>

<div class="filtros">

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
const nSaludos = sel.filter((d) => d.es_saludo).length;
const pendientes = sel.filter((d) => d.etapa === "Presentada");
const conAccionOtras = sel.filter((d) => !d.es_saludo && d.dias_hasta_primera_accion != null);
const medianaOtras = d3.median(conAccionOtras, (d) => d.dias_hasta_primera_accion);
```

```js
display(html`<div class="cifras">
  ${cifra({etiqueta: "Mociones en la selección", valor: entero(sel.length), detalle: contexto.split(". ")[0],
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones que cumplen los filtros.", fuente, url, corte, ancla: "B1"})}
  ${cifra({etiqueta: "Son saludos", valor: pct(sel.length ? nSaludos / sel.length : 0), detalle: `${entero(nSaludos)} de ${entero(sel.length)} mociones`,
    definicion: I.B1.definicion, fuente, url, corte, ancla: "B1"})}
  ${cifra({etiqueta: "Aún esperan una primera acción", valor: entero(pendientes.length), detalle: `Siguen en la etapa Presentada`,
    definicion: "Mociones de la selección cuyo estado sigue en la etapa Presentada, sin una acción posterior a la presentación.", fuente: I.B3.fuente, url: I.B3.url, corte, ancla: "B3"})}
  ${cifra({etiqueta: "Espera hasta la primera acción", valor: medianaOtras == null ? "—" : dias(medianaOtras), detalle: "Mediana de las que no son saludos y ya tuvieron alguna acción",
    definicion: I.B3.definicion, fuente: I.B3.fuente, url: I.B3.url, corte, ancla: "B3"})}
</div>`);
```

## ¿Cuántas se presentan y de qué tipo?

```js
const porCategoria = categorias.map((c) => ({categoria: c, clave: c, valor: sel.filter((d) => d.categoria === c).length}))
  .filter((d) => d.valor > 0)
  .map((d) => ({...d, etiqueta: `${entero(d.valor)} (${pct(sel.length ? d.valor / sel.length : 0)})`}));
display(html`<div class="rejilla rejilla-2-1">
  ${tarjeta({
    id: "B1", nombre: "mociones_por_semana", contexto, titulo: "Mociones presentadas cada semana",
    subtitulo: html`<strong>${entero(sel.length)}</strong> mociones en las fechas elegidas.`,
    explicacion: "Cada columna es una semana; su altura es el número de mociones presentadas. Arrastra el cursor sobre el gráfico para elegir un rango de fechas.",
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones, por semana de presentación.",
    grafico: resize((width) => columnasTiempo(sinFecha, {oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
      etiquetaY: "Mociones por semana", ariaLabel: "Mociones presentadas por semana",
      alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))})),
    filas: d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.categoria).flatMap(([mes, xs]) => xs.map(([categoria, mociones]) => ({mes, categoria, mociones}))).sort((a, b) => d3.ascending(a.mes, b.mes)),
    fuente, url, corte, colores
  })}
  ${tarjeta({
    id: "B1", nombre: "mociones_por_categoria", contexto, titulo: "¿De qué tipo son?",
    subtitulo: porCategoria.length ? html`El tipo más frecuente: <strong>${d3.greatest(porCategoria, (d) => d.valor).categoria.toLowerCase()}</strong>.` : null,
    explicacion: "Cada barra es un tipo de moción. El número es la cantidad y, entre paréntesis, qué parte del total representa.",
    definicion: "Categoría que agrupa los tipos de moción de ambas cámaras (catálogo pipeline/catalogos/tipos_mocion.csv).",
    grafico: resize((width) => barrasH(porCategoria, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones por tipo"})),
    filas: porCategoria.map((d) => ({categoria: d.categoria, mociones: d.valor})),
    fuente, url, corte, colores
  })}
</div>`);
```

## ¿Qué presenta cada bancada?

<p class="bajada">Bancada que el portal asigna a cada moción. Las bancadas siempre van en el mismo orden (el del catálogo), no según su resultado.</p>

```js
const saludoBancada = ORDEN_BANCADAS.map((b) => {
  const de = sel.filter((d) => d.bancada_id === b.id);
  const s = de.filter((d) => d.es_saludo).length;
  return {categoria: b.nombre, clave: b.id, mociones: de.length, saludos: s, valor: de.length ? s / de.length : 0,
    etiqueta: `${pct(de.length ? s / de.length : 0)} (${s} de ${de.length})`, color: oscuro ? b.color_oscuro : b.color_claro};
}).filter((d) => d.mociones > 0);
const cuentaBancada = saludoBancada.map((d) => ({...d, valor: d.mociones - d.saludos, etiqueta: `${entero(d.mociones - d.saludos)} de ${entero(d.mociones)}`}));
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B1", nombre: "mociones_no_saludo_por_bancada", titulo: "Mociones que no son saludos, por bancada", contexto,
    subtitulo: html`<strong>${entero(sel.length - nSaludos)}</strong> mociones de la selección piden algo distinto de un saludo.`,
    explicacion: "Cada barra es una bancada; su largo es el número de mociones que no son saludos (invitaciones, comisiones, interpelaciones…). Al lado, de cuántas mociones en total.",
    grafico: cuentaBancada.length ? resize((width) => barrasH(cuentaBancada, {oscuro, ancho: width, ariaLabel: "Mociones que no son saludos, por bancada"})) : html`<p class="definicion">Sin mociones en la selección.</p>`,
    definicion: "Mociones de la selección de cualquier categoría distinta de Saludo, según la bancada asignada por el portal. Las bancadas tienen distinto número de integrantes.",
    nota: "No es un ranking: la cantidad de mociones no mide su calidad ni su importancia.",
    filas: cuentaBancada.map((d) => ({bancada: d.categoria, mociones: d.mociones, saludos: d.saludos})),
    fuente, url, corte, colores
  })}
  ${tarjeta({
    id: "B1", titulo: "¿Qué parte de sus mociones son saludos?", contexto,
    subtitulo: html`En toda la selección: <strong>${pct(sel.length ? nSaludos / sel.length : 0)}</strong> (${entero(nSaludos)} de ${entero(sel.length)}).`,
    explicacion: "Para cada bancada, qué porcentaje de sus mociones son saludos. Entre paréntesis, cuántas son.",
    definicion: I.B1.definicion,
    grafico: saludoBancada.length ? resize((width) => barrasH(saludoBancada, {oscuro, ancho: width, xMax: 1, ariaLabel: "Proporción de mociones de saludo por bancada"})) : html`<p class="definicion">Sin mociones en la selección.</p>`,
    filas: saludoBancada.map((d) => ({bancada: d.categoria, mociones: d.mociones, saludos: d.saludos, proporcion_saludos: Math.round(d.valor * 1000) / 1000})),
    fuente, url, corte, colores
  })}
</div>`);
```

## ¿En qué etapa están?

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
display(html`<div class="rejilla rejilla-1-2">
  ${tarjeta({
    id: "B2", titulo: "El camino de una moción: ¿dónde están hoy?", contexto,
    subtitulo: html`<strong>${pct(sel.length ? pendientes.length / sel.length : 0)}</strong> sigue en la primera etapa (Presentada).`,
    explicacion: "Cada barra es una etapa: se presenta, se lee en el Pleno, entra en la agenda, se tramita, se aprueba, o se archiva o retira. Haz clic en una barra para ver esas mociones en la tabla de abajo.",
    definicion: I.B2.definicion,
    grafico: resize((width) => embudo(conteo, {oscuro, ancho: width, unidad: "mociones", seleccion: etapaSel === "Todas" ? null : etapaSel,
      ariaLabel: "Mociones por etapa", alElegir: (k) => fijar(etapaInput, k === etapaSel ? "Todas" : k)})),
    filas: conteo.map((d) => ({etapa: d.nombre, mociones: d.valor})),
    nota: I.B2.notas.join(" "),
    fuente, url: I.B2.url, corte, colores
  })}
  ${tarjeta({
    id: "B2", nombre: "mociones_categoria_etapa", contexto, titulo: "Etapa de cada tipo de moción",
    subtitulo: (() => {
      const sal = sel.filter((d) => d.es_saludo), otras = sel.filter((d) => !d.es_saludo);
      const p = (g) => pct(g.length ? g.filter((d) => d.etapa === "Presentada").length / g.length : 0);
      return html`Siguen en la etapa Presentada: <strong>${p(otras)}</strong> de las mociones que no son saludos y ${p(sal)} de los saludos.`;
    })(),
    explicacion: "Cada fila es un tipo de moción y cada columna una etapa. El número dice cuántas mociones de ese tipo están hoy en esa etapa; el azul es más oscuro cuantas más hay. Haz clic en una celda para ver esas mociones.",
    definicion: "El mismo conteo por etapa, separado por categoría de moción.",
    grafico: resize((width) => mapaCalor(matriz, {oscuro, ancho: width, x: "etapa", y: "categoria", dominioX: ETAPAS, dominioY: categorias.filter((c) => matriz.some((d) => d.categoria === c)),
      etiquetaColor: "Mociones", ariaLabel: "Mociones por tipo y etapa",
      titulo: (d) => `${d.categoria}\n${d.etapa}: ${entero(d.valor)} de ${entero(d.total)} (${pct(d.total ? d.valor / d.total : 0)})`,
      alElegir: (d) => (fijar(categoriaInput, d.categoria), fijar(etapaInput, d.etapa))})),
    filas: matriz.map(({categoria, etapa, valor, total}) => ({categoria, etapa, mociones: valor, total})),
    fuente, url: I.B2.url, corte, colores
  })}
</div>`);
```

```js
const textoBusqueda = Inputs.text({label: "Buscar", placeholder: "Palabra de la sumilla, por ejemplo: ministro, Puno, salud"});
const busqueda = Generators.input(textoBusqueda);
```

```js
const normalizar = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const registros = sel
  .filter((d) => etapaSel === "Todas" || d.etapa === etapaSel)
  .filter((d) => !busqueda || normalizar(`${d.sumilla} ${d.codigo}`).includes(normalizar(busqueda)))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion) || d3.descending(a.numero, b.numero));
const COLUMNAS = ["codigo", "camara_nombre", "fecha_presentacion", "categoria", "sumilla", "bancada", "n_firmantes", "etapa", "estado_portal", "dias_sin_movimiento", "url_portal"];
const boton = html`<button type="button">Descargar estas ${entero(registros.length)} filas (CSV)</button>`;
boton.onclick = () => descargarCSV(registros, `mociones_${diaCorte}`, COLUMNAS, ETIQUETAS);
display(html`<section class="tarjeta" id="registros">
  <h3>Lista de mociones ${etapaSel === "Todas" ? "" : `en la etapa «${etapaSel}»`}${categoriaSel !== "Todas" ? ` (${categoriaSel})` : ""}</h3>
  <p class="mensaje"><strong>${entero(registros.length)}</strong> mociones. Cada fila enlaza a su registro oficial; haz clic en un encabezado para ordenar.</p>
  <div class="filtros">${etapaInput}${textoBusqueda}</div>
  ${tablaDatos(registros, {columnas: COLUMNAS, filasVisibles: 12, formatos: {camara_nombre: (c) => c, sumilla: (t) => html`<span title=${t}>${t && t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie">${pieFuente({fuente, corte, url, ancla: "B2"})}<div class="acciones">${boton}</div></div>
</section>`);
```

## ¿Cuánto esperan una respuesta?

<p class="bajada">Después de presentarse, cada moción espera a que la Junta de Portavoces (los voceros de las bancadas) le dé trámite. La "primera acción" es el primer movimiento registrado después de la presentación.</p>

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
    id: "B3", titulo: "Días hasta la primera acción", contexto,
    subtitulo: "Mediana, entre las mociones que ya tuvieron alguna acción.",
    explicacion: "La mediana es el valor del medio: la mitad de las mociones esperó menos y la otra mitad, más.",
    definicion: I.B3.definicion,
    grafico: barrasAccion.length ? resize((width) => barrasH(barrasAccion, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta la primera acción"})) : html`<p class="definicion">Ninguna moción de la selección tuvo acción todavía.</p>`,
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte, colores
  })}
  ${tarjeta({
    id: "B3", nombre: "mociones_pendientes", contexto, titulo: "¿Cuántas siguen esperando?",
    subtitulo: "Mociones sin ninguna acción desde que se presentaron.",
    explicacion: "Cada barra cuenta las mociones que siguen en la etapa Presentada. Entre paréntesis, cuántos días llevan esperando (mediana).",
    definicion: "Mociones de la selección cuyo estado sigue en la etapa Presentada, es decir, sin una acción posterior a la presentación. Días contados hasta la fecha de corte.",
    grafico: barrasPend.length ? resize((width) => barrasH(barrasPend, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mociones pendientes"})) : html`<p class="definicion">No hay mociones pendientes en la selección.</p>`,
    nota: I.B3.notas.join(" "),
    filas: espera, fuente: I.B3.fuente, url: I.B3.url, corte, colores
  })}
  ${tarjeta({
    id: "B3", nombre: "dias_espera_pendientes", contexto, titulo: "¿Cuánto llevan esperando las que no son saludos?",
    subtitulo: html`<strong>${entero(pendOtras.length)}</strong> mociones que no son saludos siguen sin acción.`,
    explicacion: "Cada columna agrupa las mociones según los días que llevan esperando, desde su presentación hasta el corte. Las columnas de la derecha son las que esperan desde hace más tiempo.",
    definicion: "Días desde la presentación hasta la fecha de corte de las mociones que no son de saludo y siguen en la etapa Presentada.",
    grafico: pendOtras.length ? resize((width) => histograma(pendOtras, {oscuro, ancho: width, alto: 170, etiquetaX: "Días esperando", unidad: "mociones", ariaLabel: "Días de espera de las mociones pendientes"})) : html`<p class="definicion">No hay mociones pendientes que no sean saludos.</p>`,
    filas: d3.rollups(pendOtras, (v) => v.length, (v) => v).sort((a, b) => a[0] - b[0]).map(([dias_desde_presentacion, mociones]) => ({dias_desde_presentacion, mociones})),
    fuente: I.B3.fuente, url: I.B3.url, corte, colores
  })}
</div>`);
```

## Actividad de cada bancada mes a mes

<div class="filtros">

```js
const medida = view(Inputs.radio(["Mociones (todas)", "Mociones que no son de saludo", "Propuestas de parlamentarios"], {label: "Qué contar", value: "Mociones que no son de saludo"}));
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
  id: "B1", nombre: "actividad_mes_bancada", contexto: `${nombreCamara}. ${medidaTxt} por mes.`, titulo: `${medidaTxt}, por mes y bancada`,
  subtitulo: `${nombreCamara}. Este gráfico solo responde al filtro de cámara.`,
  explicacion: "Cada fila es una bancada y cada columna un mes. El número es la cantidad registrada ese mes; el azul es más oscuro cuantas más hay.",
  definicion: actividad.definicion,
  grafico: resize((width) => mapaCalor(celdas, {oscuro, ancho: width, x: "mes", y: "fila", dominioX: meses, dominioY: filasCalor, formatoX: nombreMes,
    etiquetaColor: medidaTxt, ariaLabel: `${medidaTxt} por mes y bancada`, titulo: (d) => `${d.fila}\n${nombreMes(d.mes)}: ${entero(d.valor)}`})),
  nota: "Julio de 2026 solo incluye los días desde la instalación (27 de julio) y el último mes llega hasta la fecha de corte. Las bancadas van en el orden fijo del catálogo.",
  filas: celdas.map((d) => ({bancada: d.fila, mes: d.mes, valor: d.valor})),
  fuente: medida.startsWith("Propuestas") ? I.A1.fuente : fuente, url: medida.startsWith("Propuestas") ? I.A1.url : url, corte, colores
}));
```
