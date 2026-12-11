---
title: Propuestas legislativas
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, curvaConcentracion, columnas, segmentada, fijar} from "./components/graficos.js";
import {bancadas, tinta, serie, categorica, TEXTO_SOBRE} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, fechaHoraCorta, aFecha, mes as nombreMes} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
import {ETIQUETAS} from "./components/etiquetas.js";
const base = FileAttachment("data/indicadores.json").json();
const lista = FileAttachment("data/propuestas.json").json();
const oscuro = Generators.dark();
```

```js
const I = base.indicadores;
const corte = lista.fecha_corte;
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const ORDEN_BANCADAS = [...base.bancadas].sort((a, b) => a.orden - b.orden);
const ETAPAS = new Map(I.A2.datos.filter((d) => d.grupo === "T").map((d) => [d.etapa, d.etapa_nombre]));
// Nombre visible del tipo de proponente (el dato conserva el valor del portal).
const PROPONENTE = {"Parlamentario": "Diputados y senadores", "Remitida por la otra cámara": "Llegada de la otra cámara"};
const nombreProponente = (t) => PROPONENTE[t] ?? t;
const filas = lista.datos.map((d) => ({
  ...d,
  fecha: aFecha(d.fecha_presentacion),
  bancada: NOMBRES[d.bancada_id] ?? "",
  etapa_nombre: ETAPAS.get(d.etapa) ?? String(d.etapa)
}));
const INICIO = aFecha("2026-07-27");
const FIN = aFecha(corte);
const GRUPOS = new Map([
  ["Congreso total", "T"], ["Diputados", "D"], ["Senado: todas", "S"], ["Senado: propias", "S-propias"],
  ["Senado: llegadas de Diputados", "S-remitidas"], ["Congreso en sesión conjunta", "C"]
]);
const enGrupo = (g) => (d) =>
  g === "T" ? !d.es_remitida : g === "S-propias" ? d.camara === "S" && !d.es_remitida : g === "S-remitidas" ? d.camara === "S" && d.es_remitida : d.camara === g;
const nombreGrupo = (g) => [...GRUPOS].find(([, v]) => v === g)?.[0];
```

<div class="cabecera">
  <h1>Propuestas de ley</h1>
  <p>Son los proyectos de ley y de resolución legislativa que presentan los diputados, los senadores, el Poder Ejecutivo y otras instituciones. Aquí ves cuántas hay, en qué etapa del trámite están y cuántas terminan publicadas como ley.</p>
  <div class="chips"><span class="chip">Datos al ${fechaHoraCorta(corte)}</span><span class="chip">Los filtros cambian todos los gráficos, salvo donde se indica</span></div>
</div>

<div class="filtros">

```js
const grupo = view(Inputs.select(GRUPOS, {label: "Cámara", value: "T"}));
```

```js
const bancadaSel = view(Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id]), ["Sin bancada asignada", "__sin"]]), {label: "Bancada"}));
```

```js
const tipoSel = view(Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo))], {label: "Tipo"}));
```

```js
const proponenteSel = view(Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo_proponente))], {label: "Quién la presenta", format: (t) => (t === "Todos" ? t : nombreProponente(t))}));
```

```js
const desdeInput = Inputs.date({label: "Desde", value: INICIO, min: INICIO, max: FIN});
const hastaInput = Inputs.date({label: "Hasta", value: FIN, min: INICIO, max: FIN});
const desde = Generators.input(desdeInput);
const hasta = Generators.input(hastaInput);
display(desdeInput);
display(hastaInput);
```

```js
display(Inputs.button("Restablecer fechas", {reduce: () => (fijar(desdeInput, INICIO), fijar(hastaInput, FIN))}));
```

</div>

```js
// Filas que cumplen los filtros, sin el de fechas (para el gráfico semanal) y con él.
const filtradasSinFecha = filas.filter(enGrupo(grupo))
  .filter((d) => bancadaSel == null || (bancadaSel === "__sin" ? !d.bancada_id : d.bancada_id === bancadaSel))
  .filter((d) => tipoSel === "Todos" || d.tipo === tipoSel)
  .filter((d) => proponenteSel === "Todos" || d.tipo_proponente === proponenteSel);
const hastaFin = hasta ? new Date(+hasta + 864e5 - 1) : null;
const sel = filtradasSinFecha.filter((d) => (!desde || d.fecha >= desde) && (!hastaFin || d.fecha <= hastaFin));
const colores = tinta(oscuro);
const fuente = I.A1.fuente;
const contexto = `${nombreGrupo(grupo)}${bancadaSel ? `, ${bancadaSel === "__sin" ? "sin bancada asignada" : NOMBRES[bancadaSel]}` : ""}${tipoSel !== "Todos" ? `, ${tipoSel}` : ""}${proponenteSel !== "Todos" ? `, ${nombreProponente(proponenteSel)}` : ""}. Presentadas entre el ${fecha(desde?.toISOString())} y el ${fecha(hasta?.toISOString())}.`;
const supera = (d) => d.etapa >= 3 && d.etapa <= 5;
const nSupera = sel.filter(supera).length;
const nPublicadas = sel.filter((d) => d.etapa === 5).length;
const nReingresos = sel.filter((d) => d.es_reingreso).length;
```

```js
display(html`<div class="cifras">
  ${cifra({etiqueta: "Propuestas en la selección", valor: entero(sel.length), detalle: contexto.split(". ")[0],
    definicion: I.A1.definicion, fuente, url: I.A1.url, corte, ancla: "A1"})}
  ${cifra({etiqueta: "Pasaron la etapa de comisión", valor: pct(sel.length ? nSupera / sel.length : 0), detalle: `${entero(nSupera)} de ${entero(sel.length)} tienen dictamen, están en el Pleno o ya fueron aprobadas`,
    definicion: I.A3.definicion, fuente, url: I.A3.url, corte, ancla: "A3"})}
  ${cifra({etiqueta: "Publicadas en El Peruano", valor: entero(nPublicadas), detalle: "Su estado en SPLEY es «Publicada en el Diario Oficial El Peruano»",
    definicion: "Propuestas de la selección que están hoy en la etapa 5 (publicada en El Peruano).", fuente, url: I.A6.url, corte, ancla: "A6"})}
  ${cifra({etiqueta: "Vuelven del Congreso anterior", valor: entero(nReingresos), detalle: `${pct(sel.length ? nReingresos / sel.length : 0)} de la selección (reingresos)`,
    definicion: I.A4.definicion, fuente, url: I.A4.url, corte, ancla: "A4"})}
</div>`);
```

## ¿Cuántas se presentan y quién las presenta?

```js
const semanal = resize((width) => columnasTiempo(filtradasSinFecha, {
  oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
  etiquetaY: "Propuestas por semana", ariaLabel: "Propuestas presentadas por semana",
  alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))
}));
const porMes = d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.tipo_proponente)
  .flatMap(([mes, xs]) => xs.map(([tipo_proponente, propuestas]) => ({mes, tipo_proponente: nombreProponente(tipo_proponente), propuestas})))
  .sort((a, b) => d3.ascending(a.mes, b.mes) || d3.ascending(a.tipo_proponente, b.tipo_proponente));
const porProponente = d3.rollups(sel, (v) => v.length, (d) => d.tipo_proponente)
  .map(([t, valor]) => ({categoria: nombreProponente(t), valor, clave: t, etiqueta: `${entero(valor)} (${pct(sel.length ? valor / sel.length : 0)})`}))
  .sort((a, b) => d3.descending(a.valor, b.valor));
const CAT = categorica(oscuro);
const porTipo = d3.rollups(sel, (v) => v.length, (d) => d.tipo).sort((a, b) => d3.descending(a[1], b[1]))
  .map(([nombre, valor], i) => ({nombre, valor, color: CAT[i % 3], texto: TEXTO_SOBRE[CAT[i % 3]]}));
display(html`<div class="rejilla rejilla-2-1">
  ${tarjeta({
    id: "A1", titulo: "Propuestas presentadas cada semana", contexto,
    subtitulo: html`<strong>${entero(sel.length)}</strong> propuestas en las fechas elegidas.`,
    explicacion: "Cada columna es una semana; su altura es el número de propuestas presentadas. Arrastra el cursor sobre el gráfico para elegir un rango de fechas: las semanas fuera del rango se ven en gris.",
    definicion: I.A1.definicion, grafico: semanal, filas: porMes, columnas: ["mes", "tipo_proponente", "propuestas"],
    nombre: "propuestas_por_mes", fuente, url: I.A1.url, corte, colores
  })}
  ${tarjeta({
    id: "A1", nombre: "propuestas_por_proponente", contexto, titulo: "¿Quién las presenta?",
    subtitulo: porProponente[0] ? html`La mayoría viene de <strong>${porProponente[0].categoria.toLowerCase()}</strong>.` : null,
    explicacion: "Cada barra es un tipo de autor. Debajo, la barra de colores reparte las mismas propuestas según su tipo.",
    definicion: "Tipo de proponente según el campo Proponente del listado de SPLEY: diputados y senadores (parlamentario), Poder Ejecutivo, otras instituciones o llegada de la otra cámara. Tipo de propuesta: proyecto de ley, de resolución legislativa u otro, según SPLEY.",
    grafico: html`${resize((width) => barrasH(porProponente, {oscuro, ancho: width, colorFijo: serie(oscuro), formato: entero, ariaLabel: "Propuestas por tipo de proponente"}))}
      <p class="definicion" style="margin:0.4rem 0 0"><strong>Por tipo de propuesta</strong></p>${segmentada(porTipo, {unidad: "propuestas", ariaLabel: "Propuestas por tipo"})}`,
    filas: porProponente.map(({categoria, valor}) => ({tipo_proponente: categoria, propuestas: valor})),
    fuente, url: I.A1.url, corte, colores
  })}
</div>`);
```

## ¿En qué etapa están?

```js
const etapaInput = Inputs.select(new Map([["Todas las etapas", null], ...[...ETAPAS].map(([k, v]) => [v, k])]), {label: "Etapa"});
const etapaSel = Generators.input(etapaInput);
```

```js
// En Congreso total, lo aprobado por Diputados queda en la etapa 4; su avance sigue en el Senado.
const remitidas = filas.filter((d) => d.camara === "S" && d.es_remitida);
const notaTotal = `Las propuestas que Diputados aprobó y envió al Senado quedan aquí en la etapa 4, según su registro de origen: SPLEY no enlaza ese registro con el que abre el Senado. En el Senado hay ${remitidas.length} expedientes llegados de Diputados: ${[...ETAPAS].map(([k, v]) => [v, remitidas.filter((d) => d.etapa === k).length]).filter(([, n]) => n).map(([v, n]) => `${n} en «${v.replace(/^\d\. /, "")}»`).join(", ")}. Elige «Senado: llegadas de Diputados» para verlos.`;
const conteoEtapas = [...ETAPAS].map(([clave, nombre]) => ({clave, nombre, valor: sel.filter((d) => d.etapa === clave).length}));
const enComision = conteoEtapas.find((d) => d.clave === 2)?.valor ?? 0;
const tipos = [...new Set(sel.map((d) => d.tipo_proponente))].sort();
const re = tipos.map((t) => {
  const de = sel.filter((d) => d.tipo_proponente === t);
  const n = de.filter((d) => d.es_reingreso).length;
  return {categoria: nombreProponente(t), clave: t, presentadas: de.length, cumplen: n, valor: de.length ? n / de.length : 0,
    etiqueta: `${pct(de.length ? n / de.length : 0)} (${n} de ${de.length})`};
});
const gris = oscuro ? "#5a5a5a" : "#c9c9c9";
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A2", titulo: "El camino de una propuesta: ¿dónde están hoy?", contexto,
    subtitulo: html`<strong>${pct(sel.length ? enComision / sel.length : 0)}</strong> sigue en comisión, esperando dictamen.`,
    explicacion: "Cada barra es una etapa del trámite, en orden: se presenta, pasa a comisión, recibe dictamen o va al Pleno, la cámara la aprueba y se publica. La última barra son las archivadas o retiradas. Haz clic en una barra para ver esas propuestas en la tabla de abajo.",
    definicion: I.A2.definicion,
    grafico: resize((width) => embudo(conteoEtapas, {oscuro, ancho: width, seleccion: etapaSel, ariaLabel: "Propuestas por etapa",
      alElegir: (k) => fijar(etapaInput, k === etapaSel ? null : k)})),
    filas: conteoEtapas.map((d) => ({etapa_nombre: d.nombre, propuestas: d.valor})),
    nota: grupo === "S" ? "En el Senado se mezclan propuestas propias y las que llegaron de Diputados (que ya pasaron un trámite completo). Elige «Senado: propias» o «Senado: llegadas de Diputados» para verlas por separado."
      : grupo === "T" ? notaTotal : null,
    fuente, url: I.A2.url, corte, colores
  })}
  ${tarjeta({
    id: "A4", titulo: "¿Cuántas vuelven del Congreso anterior?",
    subtitulo: html`<strong>${entero(nReingresos)}</strong> de ${entero(sel.length)} propuestas son reingresos de 2021-2026.`,
    explicacion: "La barra de arriba reparte la selección entre propuestas nuevas y reingresos. Las barras de abajo muestran, para cada tipo de autor, qué parte de sus propuestas son reingresos.",
    contexto, definicion: I.A4.definicion,
    grafico: html`${segmentada([{nombre: "Nuevas", valor: sel.length - nReingresos, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"},
      {nombre: "Reingresos", valor: nReingresos, color: gris, texto: oscuro ? "#efefef" : "#191919"}], {unidad: "propuestas", ariaLabel: "Propuestas nuevas y reingresos"})}
      ${re.length ? resize((width) => barrasH(re, {oscuro, ancho: width, colorFijo: serie(oscuro), xMax: Math.max(0.01, d3.max(re, (d) => d.valor)), ariaLabel: "Proporción de reingresos por tipo de proponente"})) : ""}`,
    nota: "La mayoría de reingresos los presentan el Poder Ejecutivo y otras instituciones, que no tienen bancada.",
    filas: re.map((d) => ({tipo_proponente: d.categoria, presentadas: d.presentadas, reingresos: d.cumplen, proporcion: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A4.url, corte, colores
  })}
</div>`);
```

```js
const textoBusqueda = Inputs.text({label: "Buscar", placeholder: "Palabra del título o nombre del autor"});
const busqueda = Generators.input(textoBusqueda);
```

```js
const normalizar = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const registros = sel
  .filter((d) => etapaSel == null || d.etapa === etapaSel)
  .filter((d) => !busqueda || normalizar(`${d.titulo} ${d.autor_principal ?? ""} ${d.primer_firmante ?? ""} ${d.propuesta_id}`).includes(normalizar(busqueda)))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion));
const COLUMNAS = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "tipo_proponente", "bancada", "autor_principal", "etapa_nombre", "estado_spley", "url_expediente"];
const botonCSV = html`<button type="button">Descargar estas ${entero(registros.length)} filas (CSV)</button>`;
botonCSV.onclick = () => descargarCSV(registros, `propuestas_${corte.slice(0, 10)}`, COLUMNAS, ETIQUETAS);
display(html`<section class="tarjeta" id="registros">
  <h3>Lista de propuestas ${etapaSel == null ? "" : `en la etapa «${ETAPAS.get(etapaSel)}»`}</h3>
  <p class="mensaje"><strong>${entero(registros.length)}</strong> propuestas. Cada fila enlaza a su expediente oficial; haz clic en un encabezado para ordenar.</p>
  <div class="filtros">${etapaInput}${textoBusqueda}</div>
  ${tablaDatos(registros, {columnas: COLUMNAS, filasVisibles: 12, formatos: {tipo_proponente: nombreProponente, titulo: (t) => html`<span title=${t}>${t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie">${pieFuente({fuente, corte, url: I.A1.url, ancla: "A2"})}<div class="acciones">${botonCSV}</div></div>
</section>`);
```

## ¿Qué pasa en cada bancada?

<p class="bajada">Solo propuestas de diputados y senadores, que son las que tienen bancada. Las bancadas siempre van en el mismo orden (el del catálogo), no según su resultado.</p>

```js
function porBancada(filasBase, condicion) {
  return ORDEN_BANCADAS.map((b) => {
    const de = filasBase.filter((d) => d.bancada_id === b.id);
    const si = de.filter(condicion).length;
    return {categoria: b.nombre, clave: b.id, presentadas: de.length, cumplen: si, valor: de.length ? si / de.length : 0,
      etiqueta: de.length ? `${pct(si / de.length)} (${si} de ${de.length})` : "sin propuestas",
      color: oscuro ? b.color_oscuro : b.color_claro};
  }).filter((d) => d.presentadas > 0);
}
const tasaBancada = porBancada(sel, supera);
const cuentaBancada = tasaBancada.map((d) => ({...d, valor: d.presentadas, etiqueta: entero(d.presentadas)}));
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A1", nombre: "propuestas_por_bancada", titulo: "¿Cuántas presenta cada bancada?", contexto,
    subtitulo: html`<strong>${entero(d3.sum(cuentaBancada, (d) => d.presentadas))}</strong> propuestas con bancada en la selección.`,
    explicacion: "Cada barra es una bancada y su largo es el número de propuestas que presentó. Las bancadas tienen distinto número de integrantes, así que una barra más larga no significa más trabajo por persona.",
    grafico: cuentaBancada.length ? resize((width) => barrasH(cuentaBancada, {oscuro, ancho: width, ariaLabel: "Propuestas por bancada"})) : html`<p class="definicion">No hay propuestas con bancada en la selección.</p>`,
    definicion: "Propuestas de la selección según la bancada que SPLEY asigna a cada una. No se dividen entre el número de integrantes.",
    nota: "No es un ranking: la cantidad de propuestas no mide su calidad ni su importancia.",
    filas: cuentaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas})),
    fuente, url: I.A1.url, corte, colores
  })}
  ${tarjeta({
    id: "A3", titulo: "¿Qué parte pasa la etapa de comisión?", contexto,
    subtitulo: html`En toda la selección: <strong>${pct(sel.length ? nSupera / sel.length : 0)}</strong> (${entero(nSupera)} de ${entero(sel.length)}).`,
    explicacion: "Para cada bancada, qué porcentaje de sus propuestas ya tiene dictamen, está en el Pleno o fue aprobada. Entre paréntesis, cuántas son. Con pocas propuestas, un solo caso cambia mucho el porcentaje.",
    definicion: I.A3.definicion,
    grafico: tasaBancada.length ? resize((width) => barrasH(tasaBancada, {oscuro, ancho: width, xMax: Math.max(0.01, d3.max(tasaBancada, (d) => d.valor)), ariaLabel: "Porcentaje que pasó la comisión, por bancada"})) : html`<p class="definicion">No hay propuestas con bancada en la selección.</p>`,
    filas: tasaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas, superaron: d.cumplen, tasa: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A3.url, corte, colores
  })}
</div>`);
```

## ¿Cuántas personas concentran las propuestas?

<p class="bajada">Estos dos gráficos no cambian con los filtros: usan todas las propuestas de diputados y de senadores hasta el corte.</p>

```js
const a5 = I.A5;
const curvas = ["D", "S"].filter((c) => a5.curvas[c]?.length).map((c) => {
  const resumenC = a5.datos.find((d) => d.camara === c);
  const puntos = [{congresistas: 0, proporcion_acumulada: 0}, ...a5.curvas[c]];
  const marca = puntos.find((p) => p.congresistas === resumenC.congresistas_para_50);
  const quienes = c === "D" ? "diputados" : "senadores";
  return tarjeta({
    id: "A5", nombre: `concentracion_${c}`, titulo: c === "D" ? "Cámara de Diputados" : "Senado",
    subtitulo: html`<strong>${resumenC.congresistas_para_50} de ${resumenC.congresistas_en_camara}</strong> ${quienes} presentaron la mitad de las ${entero(resumenC.propuestas_con_autor_principal)} propuestas con autor principal.`,
    explicacion: `La línea sube a medida que se suman ${quienes}, empezando por quien presentó más. Donde cruza la línea punteada del 50 % se lee cuántos ${quienes} reúnen la mitad de las propuestas. Si todos presentaran lo mismo, la línea sería recta.`,
    definicion: a5.definicion,
    grafico: resize((width) => curvaConcentracion(puntos, {oscuro, ancho: width, marca, total: resumenC.congresistas_en_camara, unidad: c === "D" ? "Diputados" : "Senadores", ariaLabel: `Concentración de la autoría en ${resumenC.camara_nombre}`})),
    nota: `${resumenC.congresistas_con_propuestas} ${quienes} tienen al menos una propuesta como autor principal. No es un ranking: la cantidad de propuestas no mide su calidad ni su importancia.`,
    filas: a5.curvas[c].map((d) => ({[quienes]: d.congresistas, proporcion_acumulada: d.proporcion_acumulada})), fuente: a5.fuente, url: a5.url, corte: a5.fecha_corte, colores
  });
});
display(html`<div class="rejilla rejilla-2">${curvas}</div>`);
```

## Publicadas y tiempos de trámite

<p class="bajada">Esta sección no cambia con los filtros.</p>

```js
const a6 = I.A6, a7 = I.A7;
const pubMes = d3.rollups(a6.datos.filter((d) => d.fecha_publicacion), (v) => v.length, (d) => d.fecha_publicacion.slice(0, 7))
  .map(([categoria, valor]) => ({categoria, valor})).sort((a, b) => d3.ascending(a.categoria, b.categoria));
const tiempos = a7.datos.filter((d) => d.con_dictamen > 0).map((d) => ({
  categoria: d.grupo_nombre, clave: d.grupo, valor: d.mediana_dias_a_dictamen,
  etiqueta: `${d.mediana_dias_a_dictamen} días (${d.con_dictamen} con dictamen)`
}));
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A6", nombre: "publicadas_por_mes", titulo: "Publicadas en El Peruano, por mes",
    subtitulo: html`<strong>${a6.datos.length}</strong> propuestas publicadas en todo el periodo.`,
    explicacion: "Cada columna es un mes y su altura es el número de propuestas publicadas en el diario oficial ese mes. Suma Diputados, Senado y sesión conjunta.",
    grafico: resize((width) => columnas(pubMes, {oscuro, ancho: width, formatoX: nombreMes, ariaLabel: "Propuestas publicadas por mes"})),
    definicion: a6.definicion, nota: a6.notas.join(" "),
    filas: pubMes.map((d) => ({mes: d.categoria, propuestas: d.valor})),
    fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte, colores
  })}
  ${tarjeta({
    id: "A7", titulo: "¿Cuánto tarda el primer dictamen?",
    subtitulo: "Días desde que se presenta una propuesta hasta su primer dictamen (mediana).",
    explicacion: "La mediana es el valor del medio: la mitad de las propuestas con dictamen tardó menos y la otra mitad, más. Solo cuenta las que ya tienen dictamen.",
    definicion: a7.definicion,
    grafico: resize((width) => barrasH(tiempos, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta el primer dictamen"})),
    filas: a7.datos.map(({grupo, ...resto}) => resto),
    nota: a7.notas.join(" "), fuente: a7.fuente, url: a7.url, corte: a7.fecha_corte, colores
  })}
</div>`);
display(tarjeta({
  id: "A6", titulo: "Lista de propuestas publicadas",
  subtitulo: "Con su número de ley, fecha de publicación y enlace al texto oficial.",
  filas: a6.datos.map((d) => ({...d, camara: d.camara === "D" ? "Diputados" : d.camara === "S" ? "Senado" : "Congreso"})),
  columnas: ["propuesta_id", "camara", "titulo", "tipo", "origen", "fecha_aprobacion_autografa", "numero_ley", "fecha_publicacion", "url_ley", "url_expediente"],
  formatos: {titulo: (t) => html`<span title=${t}>${t && t.length > 90 ? t.slice(0, 90) + "…" : t}</span>`},
  tablaAbierta: true, definicion: a6.definicion,
  fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte, colores
}));
```
