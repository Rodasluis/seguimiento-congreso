---
title: Propuestas legislativas
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente, cabecera, botonExportar, encabezadoTarjeta} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, curvaConcentracion, columnas, segmentada, fijar} from "./components/graficos.js";
import {serie, neutro, categorica} from "./components/paleta.js";
import {filtrosActivos} from "./components/filtros.js";
import {entero, pct, aFecha, mes as nombreMes} from "./components/formato.js";
import {buscarEnTextos, listaCoincidencias, normalizar} from "./components/busqueda.js";
const base = FileAttachment("data/indicadores.json").json();
const lista = FileAttachment("data/propuestas.json").json();
const T = FileAttachment("data/textos.json").json();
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
  etapa_nombre: ETAPAS.get(d.etapa) ?? String(d.etapa),
  _texto: normalizar(`${d.titulo} ${d.autor_principal ?? ""} ${d.primer_firmante ?? ""} ${d.propuesta_id}`)
}));
// Propuestas que originaron cada ley con texto completo en el índice de búsqueda.
const PROPUESTAS_DE_LEY = new Map(T.documentos.filter((d) => d.tipo === "ley").map((d) => [d.id, d.propuestas ?? []]));
const INICIO = aFecha("2026-07-27");
const FIN = aFecha(corte);
const GRUPOS = new Map([
  ["Congreso total", "T"], ["Diputados", "D"], ["Senado: todas", "S"], ["Senado: propias", "S-propias"],
  ["Senado: llegadas de Diputados", "S-remitidas"], ["Congreso en sesión conjunta", "C"]
]);
const enGrupo = (g) => (d) =>
  g === "T" ? !d.es_remitida : g === "S-propias" ? d.camara === "S" && !d.es_remitida : g === "S-remitidas" ? d.camara === "S" && d.es_remitida : d.camara === g;
const nombreGrupo = (g) => [...GRUPOS].find(([, v]) => v === g)?.[0];
const fmtDia = d3.utcFormat("%d/%m/%Y");
```

```js
display(cabecera({
  titulo: "Propuestas legislativas",
  texto: "Proyectos de ley y de resolución legislativa: volumen, autoría, etapa del trámite y leyes publicadas.",
  corte,
  enlaces: [{href: "./descargas/propuestas-legislativas-2026-2031.xlsx", texto: "Base en Excel", descarga: true}]
}));
```

```js
// Controles de filtro; cada uno se muestra en su celda de la barra y la fila de filtros
// aplicados puede restablecerlos.
const consultaInput = Inputs.text({label: "Buscar", placeholder: "Título, número, autor o texto de la ley", type: "search"});
const consulta = Generators.input(consultaInput);
const grupoInput = Inputs.select(GRUPOS, {label: "Cámara", value: "T"});
const grupo = Generators.input(grupoInput);
const bancadaInput = Inputs.select(new Map([["Todas", null], ...ORDEN_BANCADAS.map((b) => [b.nombre, b.id]), ["Sin bancada asignada", "__sin"]]), {label: "Bancada"});
const bancadaSel = Generators.input(bancadaInput);
const tipoInput = Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo))], {label: "Tipo"});
const tipoSel = Generators.input(tipoInput);
const proponenteInput = Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo_proponente))], {label: "Proponente", format: (t) => (t === "Todos" ? t : nombreProponente(t))});
const proponenteSel = Generators.input(proponenteInput);
const desdeInput = Inputs.date({label: "Desde", value: INICIO, min: INICIO, max: FIN});
const hastaInput = Inputs.date({label: "Hasta", value: FIN, min: INICIO, max: FIN});
const desde = Generators.input(desdeInput);
const hasta = Generators.input(hastaInput);
```

<div class="filtros principal">

```js
display(consultaInput);
```

```js
display(grupoInput);
```

```js
display(bancadaInput);
```

```js
display(tipoInput);
```

```js
display(proponenteInput);
```

<div class="rango">

```js
display(desdeInput);
```

```js
display(hastaInput);
```

</div>

</div>

```js
// Búsqueda en el texto completo de las leyes publicadas (índice Pagefind del sitio construido).
const enTexto = buscarEnTextos(consulta, "Ley");
```

```js
const q = normalizar(consulta?.trim());
const idsTexto = new Set(enTexto.resultados.flatMap((r) => PROPUESTAS_DE_LEY.get(r.id) ?? []));
const coincide = (d) => !q || d._texto.includes(q) || idsTexto.has(d.propuesta_id);
// Filas que cumplen los filtros, sin el de fechas (para el gráfico semanal) y con él.
const otrosFiltros = (d) => (bancadaSel == null || (bancadaSel === "__sin" ? !d.bancada_id : d.bancada_id === bancadaSel))
  && (tipoSel === "Todos" || d.tipo === tipoSel)
  && (proponenteSel === "Todos" || d.tipo_proponente === proponenteSel)
  && coincide(d);
const filtradasSinFecha = filas.filter(enGrupo(grupo)).filter(otrosFiltros);
const hastaFin = hasta ? new Date(+hasta + 864e5 - 1) : null;
const enFechas = (d) => (!desde || d.fecha >= desde) && (!hastaFin || d.fecha <= hastaFin);
const sel = filtradasSinFecha.filter(enFechas);
const fuente = I.A1.fuente;
const supera = (d) => d.etapa >= 3 && d.etapa <= 5;
const nSupera = sel.filter(supera).length;
// Publicadas, un solo criterio: cada norma cuenta una vez, en el registro donde terminó su trámite.
// En Congreso total entran también las que el Senado recibió de Diputados, cuyo registro de origen
// sigue en la etapa 4.
const recibidasPublicadas = grupo === "T" ? filas.filter((d) => d.es_remitida && d.etapa === 5).filter(otrosFiltros).filter(enFechas) : [];
const publicadas = [...sel.filter((d) => d.etapa === 5), ...recibidasPublicadas];
const nPublicadas = publicadas.length;
const nLeyesPub = publicadas.filter((d) => d.tipo !== "Resolución legislativa").length;
const plural = (n, uno, varios) => `${entero(n)} ${n === 1 ? uno : varios}`;
const desglosePub = [nLeyesPub && plural(nLeyesPub, "ley", "leyes"),
  (nPublicadas - nLeyesPub) && plural(nPublicadas - nLeyesPub, "resolución legislativa", "resoluciones legislativas")]
  .filter(Boolean).join(" y ") || "Ninguna en la selección";
const nReingresos = sel.filter((d) => d.es_reingreso).length;
const fechasCambiadas = !desde || !hasta || fmtDia(desde) !== fmtDia(INICIO) || fmtDia(hasta) !== fmtDia(FIN);
display(filtrosActivos([
  q && {etiqueta: `«${consulta.trim()}»`, quitar: () => fijar(consultaInput, "")},
  grupo !== "T" && {etiqueta: nombreGrupo(grupo), quitar: () => fijar(grupoInput, "T")},
  bancadaSel != null && {etiqueta: bancadaSel === "__sin" ? "Sin bancada asignada" : NOMBRES[bancadaSel], quitar: () => fijar(bancadaInput, null)},
  tipoSel !== "Todos" && {etiqueta: tipoSel, quitar: () => fijar(tipoInput, "Todos")},
  proponenteSel !== "Todos" && {etiqueta: nombreProponente(proponenteSel), quitar: () => fijar(proponenteInput, "Todos")},
  fechasCambiadas && {etiqueta: `${desde ? fmtDia(desde) : "…"} – ${hasta ? fmtDia(hasta) : "…"}`, quitar: () => (fijar(desdeInput, INICIO), fijar(hastaInput, FIN))}
]));
if (q) {
  const porTexto = filas.filter((d) => idsTexto.has(d.propuesta_id) && !d._texto.includes(q)).length;
  display(html`<p class="estado-busqueda">«${consulta.trim()}»: <strong>${entero(filas.filter(coincide).length)}</strong> propuestas en todo el periodo${porTexto ? `; ${entero(porTexto)} solo por el texto de la ley que originaron` : ""}.${enTexto.disponible ? "" : " El índice de texto completo no está disponible en esta vista: se busca en títulos, números y autores."}</p>`);
  display(listaCoincidencias(enTexto, {consulta: consulta.trim(), nombre: "leyes publicadas"}));
}
```

```js
display(html`<div class="cifras">
  ${cifra({etiqueta: "Propuestas", valor: entero(sel.length), detalle: nombreGrupo(grupo),
    definicion: I.A1.definicion, fuente, url: I.A1.url, corte})}
  ${cifra({etiqueta: "Superaron la comisión", valor: pct(sel.length ? nSupera / sel.length : 0), detalle: `${entero(nSupera)} de ${entero(sel.length)}`,
    definicion: I.A3.definicion, fuente, url: I.A3.url, corte})}
  ${cifra({etiqueta: "Publicadas en El Peruano", valor: entero(nPublicadas), detalle: desglosePub,
    definicion: I.A6.definicion,
    nota: grupo === "T" ? "En Congreso total se suman los tres registros. Una norma que el Senado recibió de Diputados figura como publicada en el registro del Senado; el de origen queda como aprobado por la cámara." : "Cuenta las normas cuyo trámite concluyó en este registro. Las leyes iniciadas en Diputados y aprobadas por el Senado figuran como publicadas en el registro del Senado.",
    fuente, url: I.A6.url, corte})}
  ${cifra({etiqueta: "Reingresos de 2021-2026", valor: entero(nReingresos), detalle: `${pct(sel.length ? nReingresos / sel.length : 0)} de la selección`,
    definicion: I.A4.definicion, fuente, url: I.A4.url, corte})}
</div>`);
```

## Presentación y autoría

```js
const semanal = filtradasSinFecha.length ? resize((width) => columnasTiempo(filtradasSinFecha, {
  oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
  etiquetaY: "Propuestas por semana", ariaLabel: "Propuestas presentadas por semana",
  alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))
})) : html`<p class="definicion">Ninguna propuesta cumple los filtros.</p>`;
const porMes = d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.tipo_proponente)
  .flatMap(([mes, xs]) => xs.map(([tipo_proponente, propuestas]) => ({mes, tipo_proponente: nombreProponente(tipo_proponente), propuestas})))
  .sort((a, b) => d3.ascending(a.mes, b.mes) || d3.ascending(a.tipo_proponente, b.tipo_proponente));
const porProponente = d3.rollups(sel, (v) => v.length, (d) => d.tipo_proponente)
  .map(([t, valor]) => ({categoria: nombreProponente(t), valor, clave: t, etiqueta: `${entero(valor)} (${pct(sel.length ? valor / sel.length : 0)})`}))
  .sort((a, b) => d3.descending(a.valor, b.valor));
const CAT = categorica(oscuro);
const porTipo = d3.rollups(sel, (v) => v.length, (d) => d.tipo).sort((a, b) => d3.descending(a[1], b[1]))
  .map(([nombre, valor], i) => ({nombre, valor, color: CAT[i % 3]}));
const semanas = d3.utcWeek.count(desde ?? INICIO, hastaFin ?? FIN) || 1;
display(html`<div class="rejilla rejilla-2-1">
  ${tarjeta({
    id: "A1", titulo: "Propuestas presentadas por semana",
    subtitulo: html`<strong>${entero(sel.length)}</strong> en el periodo elegido; ${entero(Math.round(sel.length / semanas))} por semana en promedio.`,
    definicion: I.A1.definicion, nota: "Semanas de lunes a domingo según la fecha de presentación. Al arrastrar sobre el gráfico se acotan las fechas de toda la página.",
    grafico: semanal, filas: porMes, columnas: ["mes", "tipo_proponente", "propuestas"],
    nombre: "propuestas_por_mes", fuente, url: I.A1.url, corte
  })}
  ${tarjeta({
    id: "A1-proponente", nombre: "propuestas_por_proponente", titulo: "Proponente y tipo de propuesta",
    subtitulo: porProponente[0] ? html`<strong>${pct(porProponente[0].valor / sel.length)}</strong> proviene de ${porProponente[0].categoria.toLowerCase()}.` : null,
    definicion: "Tipo de proponente según el campo Proponente del listado: diputados y senadores (parlamentario), Poder Ejecutivo, otras instituciones con iniciativa o propuesta llegada de la otra cámara. La barra inferior reparte la selección por tipo de propuesta (proyecto de ley, de resolución legislativa u otro).",
    grafico: sel.length ? html`${resize((width) => barrasH(porProponente, {oscuro, ancho: width, formato: entero, ariaLabel: "Propuestas por tipo de proponente"}))}
      <p class="definicion"><strong>Por tipo de propuesta</strong></p>${segmentada(porTipo, {unidad: "propuestas", ariaLabel: "Propuestas por tipo"})}` : "",
    filas: porProponente.map(({categoria, valor}) => ({tipo_proponente: categoria, propuestas: valor})),
    fuente, url: I.A1.url, corte
  })}
</div>`);
```

## Etapa del trámite

```js
const etapaInput = Inputs.select(new Map([["Todas las etapas", null], ...[...ETAPAS].map(([k, v]) => [v, k])]), {label: "Etapa"});
const etapaSel = Generators.input(etapaInput);
```

```js
// En Congreso total, lo aprobado por Diputados queda en la etapa 4; su avance sigue en el Senado.
const remitidas = filas.filter((d) => d.camara === "S" && d.es_remitida);
const notaTotal = `Las propuestas que la Cámara de Diputados aprobó y remitió al Senado permanecen en la etapa 4 según su registro de origen, porque el sistema no enlaza ese registro con el que abre el Senado. Cuando el Senado publica una de ellas, la norma se cuenta en la etapa 5 y se descuenta una propuesta de la etapa 4${recibidasPublicadas.length ? ` (${recibidasPublicadas.length} en esta selección)` : ""}; si una norma reunió varias propuestas, las demás siguen en la etapa 4. El Senado registra ${remitidas.length} expedientes llegados de Diputados: ${[...ETAPAS].map(([k, v]) => [v, remitidas.filter((d) => d.etapa === k).length]).filter(([, n]) => n).map(([v, n]) => `${n} en «${v.replace(/^\d\. /, "")}»`).join(", ")}; se consultan con la opción «Senado: llegadas de Diputados».`;
const kPub = recibidasPublicadas.length;
const conteoEtapas = [...ETAPAS].map(([clave, nombre]) => {
  const registro = sel.filter((d) => d.etapa === clave).length;
  if (!kPub || (clave !== 4 && clave !== 5)) return {clave, nombre, valor: registro};
  return clave === 5
    ? {clave, nombre, valor: registro + kPub, detalle: `${registro} en su registro de origen y ${kPub} en el registro del Senado`}
    : {clave, nombre, valor: Math.max(0, registro - kPub), detalle: `${registro} según su registro, menos ${kPub} ya publicadas por el Senado`};
});
const enComision = conteoEtapas.find((d) => d.clave === 2)?.valor ?? 0;
const tipos = [...new Set(sel.map((d) => d.tipo_proponente))].sort();
const re = tipos.map((t) => {
  const de = sel.filter((d) => d.tipo_proponente === t);
  const n = de.filter((d) => d.es_reingreso).length;
  return {categoria: nombreProponente(t), clave: t, presentadas: de.length, cumplen: n, valor: de.length ? n / de.length : 0,
    etiqueta: `${pct(de.length ? n / de.length : 0)} (${n} de ${de.length})`};
});
const notaEtapa = grupo === "S" ? "El Senado reúne propuestas propias y las que llegaron de la Cámara de Diputados, que ya completaron un trámite; las opciones «Senado: propias» y «Senado: llegadas de Diputados» las separan."
  : grupo === "T" ? notaTotal : "";
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A2", titulo: "Propuestas según su etapa",
    subtitulo: html`<strong>${pct(sel.length ? enComision / sel.length : 0)}</strong> sigue en comisión, a la espera de dictamen.`,
    definicion: I.A2.definicion,
    grafico: resize((width) => embudo(conteoEtapas, {oscuro, ancho: width, seleccion: etapaSel, ariaLabel: "Propuestas por etapa",
      alElegir: (k) => fijar(etapaInput, k === etapaSel ? null : k)})),
    filas: conteoEtapas.map((d) => ({etapa_nombre: d.nombre, propuestas: d.valor})),
    nota: `${notaEtapa} Al elegir una etapa, el registro inferior muestra sus propuestas.`.trim(),
    fuente, url: I.A2.url, corte
  })}
  ${tarjeta({
    id: "A4", titulo: "Reingresos del Congreso 2021-2026",
    subtitulo: html`<strong>${entero(nReingresos)}</strong> de ${entero(sel.length)} retoman un proyecto del periodo anterior.`,
    definicion: I.A4.definicion, nota: "La barra superior separa propuestas nuevas y reingresos; las inferiores dan la proporción de reingresos por tipo de proponente.",
    grafico: sel.length ? html`${segmentada([{nombre: "Nuevas", valor: sel.length - nReingresos, color: neutro(oscuro)},
      {nombre: "Reingresos", valor: nReingresos, color: serie(oscuro)}], {unidad: "propuestas", ariaLabel: "Propuestas nuevas y reingresos"})}
      ${re.length ? resize((width) => barrasH(re, {oscuro, ancho: width, xMax: Math.max(0.01, d3.max(re, (d) => d.valor)), ariaLabel: "Proporción de reingresos por tipo de proponente"})) : ""}` : "",
    filas: re.map((d) => ({tipo_proponente: d.categoria, presentadas: d.presentadas, reingresos: d.cumplen, proporcion: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A4.url, corte
  })}
</div>`);
```

```js
const registros = (etapaSel === 5 ? publicadas : sel.filter((d) => etapaSel == null || d.etapa === etapaSel))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion));
const avisoRegistro = !kPub ? "" : etapaSel === 4 ? ` Incluye las propuestas de origen de ${plural(kPub, "norma que el Senado ya publicó", "normas que el Senado ya publicó")}, contadas en la etapa 5.`
  : etapaSel === 5 ? ` Incluye ${plural(kPub, "norma publicada", "normas publicadas")} con el registro que abrió el Senado al recibirlas de Diputados.` : "";
const COLUMNAS = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "tipo_proponente", "bancada", "autor_principal", "etapa_nombre", "estado_spley", "url_expediente"];
display(html`<section class="tarjeta" id="registros">
  ${encabezadoTarjeta(`Registro de propuestas${etapaSel == null ? "" : `: ${ETAPAS.get(etapaSel).replace(/^\d\. /, "").toLowerCase()}`}`,
    {definicion: "Propuestas de la selección, de la más reciente a la más antigua, con su estado en el sistema de proposiciones legislativas y el enlace a su expediente oficial.", fuente, corte, url: I.A1.url})}
  <p class="mensaje"><strong>${entero(registros.length)}</strong> propuestas, de la más reciente a la más antigua.${avisoRegistro}</p>
  <div class="filtros">${etapaInput}</div>
  ${tablaDatos(registros.map((d) => ({...d, tipo_proponente: nombreProponente(d.tipo_proponente)})), {columnas: COLUMNAS, filasVisibles: 12, formatos: {titulo: (t) => html`<span title=${t}>${t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie">${pieFuente({fuente, corte, url: I.A1.url})}<div class="acciones">${botonExportar(registros.map((d) => ({...d, tipo_proponente: nombreProponente(d.tipo_proponente)})), `propuestas_${corte.slice(0, 10)}`, COLUMNAS)}</div></div>
</section>`);
```

## Bancadas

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
const sinDatos = html`<p class="definicion">Ninguna propuesta con bancada cumple los filtros.</p>`;
const notaBancadas = "Solo las propuestas de diputados y senadores tienen bancada asignada. Las bancadas siguen el orden del catálogo, no el de su resultado; tienen tamaños distintos, y la cantidad de propuestas no mide su calidad ni su importancia.";
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A1-bancada", nombre: "propuestas_por_bancada", titulo: "Propuestas presentadas, por bancada",
    subtitulo: html`<strong>${entero(d3.sum(cuentaBancada, (d) => d.presentadas))}</strong> propuestas con bancada en la selección.`,
    grafico: cuentaBancada.length ? resize((width) => barrasH(cuentaBancada, {oscuro, ancho: width, ariaLabel: "Propuestas por bancada"})) : sinDatos,
    definicion: "Propuestas de la selección según la bancada que el sistema de proposiciones legislativas asigna a cada una. Las cifras no se dividen entre el número de integrantes de la bancada.",
    nota: notaBancadas,
    filas: cuentaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas})),
    fuente, url: I.A1.url, corte
  })}
  ${tarjeta({
    id: "A3", titulo: "Proporción que superó la comisión, por bancada",
    subtitulo: html`<strong>${pct(sel.length ? nSupera / sel.length : 0)}</strong> en el conjunto de la selección.`,
    definicion: I.A3.definicion, nota: `En las bancadas con pocas propuestas, un solo caso modifica de forma notable el porcentaje. ${notaBancadas}`,
    grafico: tasaBancada.length ? resize((width) => barrasH(tasaBancada, {oscuro, ancho: width, xMax: Math.max(0.01, d3.max(tasaBancada, (d) => d.valor)), ariaLabel: "Porcentaje que superó la comisión, por bancada"})) : sinDatos,
    filas: tasaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas, superaron: d.cumplen, tasa: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A3.url, corte
  })}
</div>`);
```

## Concentración de la autoría

<p class="bajada">Todo el periodo; los filtros no se aplican.</p>

```js
const a5 = I.A5;
const curvas = ["D", "S"].filter((c) => a5.curvas[c]?.length).map((c) => {
  const resumenC = a5.datos.find((d) => d.camara === c);
  const puntos = [{congresistas: 0, proporcion_acumulada: 0}, ...a5.curvas[c]];
  const marca = puntos.find((p) => p.congresistas === resumenC.congresistas_para_50);
  const quienes = c === "D" ? "diputados" : "senadores";
  return tarjeta({
    id: `A5-${c}`, nombre: `concentracion_${c}`, titulo: c === "D" ? "Cámara de Diputados" : "Senado",
    subtitulo: html`<strong>${resumenC.congresistas_para_50} de ${resumenC.congresistas_en_camara}</strong> ${quienes} reúnen la mitad de las ${entero(resumenC.propuestas_con_autor_principal)} propuestas con autor principal.`,
    definicion: a5.definicion,
    grafico: resize((width) => curvaConcentracion(puntos, {oscuro, ancho: width, marca, total: resumenC.congresistas_en_camara, unidad: c === "D" ? "Diputados" : "Senadores", ariaLabel: `Concentración de la autoría en ${resumenC.camara_nombre}`})),
    nota: `${resumenC.congresistas_con_propuestas} ${quienes} figuran como autor principal de al menos una propuesta. Una autoría repartida por igual produciría una línea recta.`,
    filas: a5.curvas[c].map((d) => ({[quienes]: d.congresistas, proporcion_acumulada: d.proporcion_acumulada})), fuente: a5.fuente, url: a5.url, corte: a5.fecha_corte
  });
});
display(html`<div class="rejilla rejilla-2">${curvas}</div>`);
```

## Leyes publicadas y tiempos de trámite

<p class="bajada">Todo el periodo y las tres instancias; los filtros no se aplican.</p>

```js
const a6 = I.A6, a7 = I.A7;
const pubMes = d3.rollups(a6.datos.filter((d) => d.fecha_publicacion), (v) => v.length, (d) => d.fecha_publicacion.slice(0, 7))
  .map(([categoria, valor]) => ({categoria, valor})).sort((a, b) => d3.ascending(a.categoria, b.categoria));
const tiempos = a7.datos.filter((d) => d.con_dictamen > 0).map((d) => ({
  categoria: d.grupo_nombre, clave: d.grupo, valor: d.mediana_dias_a_dictamen,
  etiqueta: `${d.mediana_dias_a_dictamen} días (${d.con_dictamen} con dictamen)`
}));
const COLS_LEYES = ["propuesta_id", "camara", "titulo", "tipo", "origen", "fecha_aprobacion_autografa", "numero_ley", "fecha_publicacion", "url_ley", "url_expediente"];
const leyes = a6.datos.map((d) => ({...d, camara: d.camara === "D" ? "Diputados" : d.camara === "S" ? "Senado" : "Congreso"}));
const nLeyesA6 = a6.datos.filter((d) => d.tipo !== "Resolución legislativa").length;
const nResolA6 = a6.datos.length - nLeyesA6;
const conFecha = a6.datos.filter((d) => d.fecha_publicacion).length;
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A6", nombre: "publicadas_por_mes", titulo: "Leyes publicadas en El Peruano, por mes",
    subtitulo: html`<strong>${conFecha}</strong> de las ${a6.datos.length} normas publicadas tienen fecha de publicación: las leyes.`,
    grafico: resize((width) => columnas(pubMes, {oscuro, ancho: width, formatoX: nombreMes, ariaLabel: "Leyes publicadas por mes"})),
    definicion: a6.definicion, nota: `El gráfico incluye las normas con fecha de publicación en el Archivo Digital de la Legislación, que son las leyes; las resoluciones legislativas no tienen fecha en ese archivo. ${a6.notas.join(" ")}`,
    filas: pubMes.map((d) => ({mes: d.categoria, propuestas: d.valor})),
    fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte
  })}
  ${tarjeta({
    id: "A7", titulo: "Días hasta el primer dictamen",
    subtitulo: "Mediana desde la presentación, por cámara.",
    definicion: a7.definicion,
    grafico: resize((width) => barrasH(tiempos, {oscuro, ancho: width, ariaLabel: "Mediana de días hasta el primer dictamen"})),
    filas: a7.datos.map(({grupo, ...resto}) => resto),
    nota: a7.notas.join(" "), fuente: a7.fuente, url: a7.url, corte: a7.fecha_corte
  })}
</div>`);
display(tarjeta({
  id: "A6-lista", nombre: "leyes_publicadas", titulo: "Leyes y resoluciones legislativas publicadas",
  subtitulo: html`<strong>${a6.datos.length}</strong> normas: ${plural(nLeyesA6, "ley", "leyes")} y ${plural(nResolA6, "resolución legislativa", "resoluciones legislativas")}.`,
  definicion: a6.definicion, nota: a6.notas.join(" "),
  grafico: tablaDatos(leyes, {columnas: COLS_LEYES, filasVisibles: 12, formatos: {titulo: (t) => html`<span title=${t}>${t && t.length > 90 ? t.slice(0, 90) + "…" : t}</span>`}}),
  filas: leyes, columnas: COLS_LEYES,
  fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte
}));
```
