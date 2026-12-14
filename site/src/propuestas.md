---
title: Propuestas legislativas
---

```js
import {tarjeta, tablaDatos, cifra, pieFuente, cabecera, botonExportar} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, curvaConcentracion, columnas, segmentada, fijar} from "./components/graficos.js";
import {serie, categorica, TEXTO_SOBRE} from "./components/paleta.js";
import {entero, pct, fecha, aFecha, mes as nombreMes} from "./components/formato.js";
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
```

```js
display(cabecera({
  titulo: "Propuestas legislativas",
  texto: "Proyectos de ley y de resolución legislativa presentados por diputados, senadores, el Poder Ejecutivo y otras instituciones con iniciativa: volumen, autoría, etapa del trámite y leyes publicadas.",
  corte,
  enlaces: [{href: "./descargas/propuestas-legislativas-2026-2031.xlsx", texto: "Base de propuestas (Excel)", descarga: true}]
}));
```

<div class="filtros">

```js
const consulta = view(Inputs.text({label: "Buscar", placeholder: "Título, número, autor o texto de la ley", type: "search", width: 260}));
```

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
const proponenteSel = view(Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo_proponente))], {label: "Proponente", format: (t) => (t === "Todos" ? t : nombreProponente(t))}));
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
// Búsqueda en el texto completo de las leyes publicadas (índice Pagefind del sitio construido).
const enTexto = buscarEnTextos(consulta, "Ley");
```

```js
const q = normalizar(consulta?.trim());
const idsTexto = new Set(enTexto.resultados.flatMap((r) => PROPUESTAS_DE_LEY.get(r.id) ?? []));
const coincide = (d) => !q || d._texto.includes(q) || idsTexto.has(d.propuesta_id);
// Filas que cumplen los filtros, sin el de fechas (para el gráfico semanal) y con él.
const filtradasSinFecha = filas.filter(enGrupo(grupo))
  .filter((d) => bancadaSel == null || (bancadaSel === "__sin" ? !d.bancada_id : d.bancada_id === bancadaSel))
  .filter((d) => tipoSel === "Todos" || d.tipo === tipoSel)
  .filter((d) => proponenteSel === "Todos" || d.tipo_proponente === proponenteSel)
  .filter(coincide);
const hastaFin = hasta ? new Date(+hasta + 864e5 - 1) : null;
const sel = filtradasSinFecha.filter((d) => (!desde || d.fecha >= desde) && (!hastaFin || d.fecha <= hastaFin));
const fuente = I.A1.fuente;
const descripcion = `${nombreGrupo(grupo)}${bancadaSel ? `, ${bancadaSel === "__sin" ? "sin bancada asignada" : NOMBRES[bancadaSel]}` : ""}${tipoSel !== "Todos" ? `, ${tipoSel.toLowerCase()}` : ""}${proponenteSel !== "Todos" ? `, ${nombreProponente(proponenteSel).toLowerCase()}` : ""}${q ? `, «${consulta.trim()}»` : ""}`;
const supera = (d) => d.etapa >= 3 && d.etapa <= 5;
const nSupera = sel.filter(supera).length;
const nPublicadas = sel.filter((d) => d.etapa === 5).length;
const nReingresos = sel.filter((d) => d.es_reingreso).length;
if (q) {
  const porTexto = filas.filter((d) => idsTexto.has(d.propuesta_id) && !d._texto.includes(q)).length;
  display(html`<p class="estado-busqueda">«${consulta.trim()}» reúne <strong>${entero(filas.filter(coincide).length)}</strong> propuestas en todo el periodo${porTexto ? `, ${entero(porTexto)} de ellas solo por el texto completo de la ley que originaron` : ""}. Los demás filtros se aplican sobre ese resultado.${enTexto.disponible ? "" : " El índice de texto completo no está disponible en esta vista: se busca solo en títulos, números y autores."}</p>`);
  display(listaCoincidencias(enTexto, {consulta: consulta.trim(), nombre: "leyes publicadas"}));
}
```

```js
display(html`<div class="cifras">
  ${cifra({etiqueta: "Propuestas en la selección", valor: entero(sel.length), detalle: descripcion,
    definicion: I.A1.definicion, fuente, url: I.A1.url, corte})}
  ${cifra({etiqueta: "Superaron la etapa de comisión", valor: pct(sel.length ? nSupera / sel.length : 0), detalle: `${entero(nSupera)} de ${entero(sel.length)} con dictamen, en el Pleno o aprobadas`,
    definicion: I.A3.definicion, fuente, url: I.A3.url, corte})}
  ${cifra({etiqueta: "Publicadas en El Peruano", valor: entero(nPublicadas), detalle: "Estado «Publicada en el Diario Oficial El Peruano»",
    definicion: "Propuestas de la selección que están en la etapa 5 al corte: su estado en el sistema de proposiciones legislativas es «Publicada en el Diario Oficial El Peruano».", fuente, url: I.A6.url, corte})}
  ${cifra({etiqueta: "Reingresos del periodo 2021-2026", valor: entero(nReingresos), detalle: `${pct(sel.length ? nReingresos / sel.length : 0)} de la selección`,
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
  .map(([nombre, valor], i) => ({nombre, valor, color: CAT[i % 3], texto: TEXTO_SOBRE[CAT[i % 3]]}));
const semanas = d3.utcWeek.count(desde ?? INICIO, hastaFin ?? FIN) || 1;
display(html`<div class="rejilla rejilla-2-1">
  ${tarjeta({
    id: "A1", titulo: "Propuestas presentadas por semana",
    subtitulo: html`<strong>${entero(sel.length)}</strong> propuestas en el periodo elegido, un promedio de ${entero(Math.round(sel.length / semanas))} por semana. Al seleccionar un tramo del gráfico se ajustan las fechas de toda la página.`,
    definicion: I.A1.definicion, nota: "Semanas de lunes a domingo según la fecha de presentación registrada en el sistema.",
    grafico: semanal, filas: porMes, columnas: ["mes", "tipo_proponente", "propuestas"],
    nombre: "propuestas_por_mes", fuente, url: I.A1.url, corte
  })}
  ${tarjeta({
    id: "A1-proponente", nombre: "propuestas_por_proponente", titulo: "Proponente y tipo de propuesta",
    subtitulo: porProponente[0] ? html`${pct(porProponente[0].valor / sel.length)} de la selección proviene de <strong>${porProponente[0].categoria.toLowerCase()}</strong>.` : null,
    definicion: "Tipo de proponente según el campo Proponente del listado: diputados y senadores (parlamentario), Poder Ejecutivo, otras instituciones con iniciativa o propuesta llegada de la otra cámara. La barra inferior reparte la selección por tipo de propuesta (proyecto de ley, de resolución legislativa u otro).",
    grafico: sel.length ? html`${resize((width) => barrasH(porProponente, {oscuro, ancho: width, colorFijo: serie(oscuro), formato: entero, ariaLabel: "Propuestas por tipo de proponente"}))}
      <p class="definicion" style="margin:0.4rem 0 0"><strong>Por tipo de propuesta</strong></p>${segmentada(porTipo, {unidad: "propuestas", ariaLabel: "Propuestas por tipo"})}` : "",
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
const notaTotal = `Las propuestas que la Cámara de Diputados aprobó y remitió al Senado permanecen en la etapa 4 según su registro de origen, porque el sistema no enlaza ese registro con el que abre el Senado. El Senado registra ${remitidas.length} expedientes llegados de Diputados: ${[...ETAPAS].map(([k, v]) => [v, remitidas.filter((d) => d.etapa === k).length]).filter(([, n]) => n).map(([v, n]) => `${n} en «${v.replace(/^\d\. /, "")}»`).join(", ")}; se consultan con la opción «Senado: llegadas de Diputados».`;
const conteoEtapas = [...ETAPAS].map(([clave, nombre]) => ({clave, nombre, valor: sel.filter((d) => d.etapa === clave).length}));
const enComision = conteoEtapas.find((d) => d.clave === 2)?.valor ?? 0;
const tipos = [...new Set(sel.map((d) => d.tipo_proponente))].sort();
const re = tipos.map((t) => {
  const de = sel.filter((d) => d.tipo_proponente === t);
  const n = de.filter((d) => d.es_reingreso).length;
  return {categoria: nombreProponente(t), clave: t, presentadas: de.length, cumplen: n, valor: de.length ? n / de.length : 0,
    etiqueta: `${pct(de.length ? n / de.length : 0)} (${n} de ${de.length})`};
});
const reMax = re.filter((d) => d.presentadas >= 5).sort((x, y) => d3.descending(x.valor, y.valor))[0];
const gris = oscuro ? "#5a5a5a" : "#c9c9c9";
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A2", titulo: "Propuestas según su etapa en el trámite",
    subtitulo: html`<strong>${pct(sel.length ? enComision / sel.length : 0)}</strong> de la selección sigue en comisión, a la espera de dictamen. Al elegir una etapa, el registro inferior muestra sus propuestas.`,
    definicion: I.A2.definicion,
    grafico: resize((width) => embudo(conteoEtapas, {oscuro, ancho: width, seleccion: etapaSel, ariaLabel: "Propuestas por etapa",
      alElegir: (k) => fijar(etapaInput, k === etapaSel ? null : k)})),
    filas: conteoEtapas.map((d) => ({etapa_nombre: d.nombre, propuestas: d.valor})),
    nota: grupo === "S" ? "El Senado reúne propuestas propias y las que llegaron de la Cámara de Diputados, que ya completaron un trámite; las opciones «Senado: propias» y «Senado: llegadas de Diputados» las separan."
      : grupo === "T" ? notaTotal : null,
    fuente, url: I.A2.url, corte
  })}
  ${tarjeta({
    id: "A4", titulo: "Reingresos del Congreso 2021-2026",
    subtitulo: html`<strong>${entero(nReingresos)}</strong> de ${entero(sel.length)} propuestas retoman un proyecto del periodo anterior.${reMax ? ` La proporción más alta corresponde a ${reMax.categoria.toLowerCase()} (${pct(reMax.valor)}).` : ""}`,
    definicion: I.A4.definicion, nota: "La barra superior separa propuestas nuevas y reingresos; las inferiores dan la proporción de reingresos por tipo de proponente.",
    grafico: sel.length ? html`${segmentada([{nombre: "Nuevas", valor: sel.length - nReingresos, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"},
      {nombre: "Reingresos", valor: nReingresos, color: gris, texto: oscuro ? "#efefef" : "#191919"}], {unidad: "propuestas", ariaLabel: "Propuestas nuevas y reingresos"})}
      ${re.length ? resize((width) => barrasH(re, {oscuro, ancho: width, colorFijo: serie(oscuro), xMax: Math.max(0.01, d3.max(re, (d) => d.valor)), ariaLabel: "Proporción de reingresos por tipo de proponente"})) : ""}` : "",
    filas: re.map((d) => ({tipo_proponente: d.categoria, presentadas: d.presentadas, reingresos: d.cumplen, proporcion: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A4.url, corte
  })}
</div>`);
```

```js
const registros = sel
  .filter((d) => etapaSel == null || d.etapa === etapaSel)
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion));
const COLUMNAS = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "tipo_proponente", "bancada", "autor_principal", "etapa_nombre", "estado_spley", "url_expediente"];
display(html`<section class="tarjeta" id="registros">
  <h3>Registro de propuestas${etapaSel == null ? "" : ` en la etapa «${ETAPAS.get(etapaSel)}»`}</h3>
  <p class="mensaje"><strong>${entero(registros.length)}</strong> propuestas, de la más reciente a la más antigua. Cada fila enlaza a su expediente oficial.</p>
  <div class="filtros">${etapaInput}</div>
  ${tablaDatos(registros.map((d) => ({...d, tipo_proponente: nombreProponente(d.tipo_proponente)})), {columnas: COLUMNAS, filasVisibles: 12, formatos: {titulo: (t) => html`<span title=${t}>${t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie">${pieFuente({fuente, corte, url: I.A1.url})}<div class="acciones">${botonExportar(registros.map((d) => ({...d, tipo_proponente: nombreProponente(d.tipo_proponente)})), `propuestas_${corte.slice(0, 10)}`, COLUMNAS)}</div></div>
</section>`);
```

## Bancadas

<p class="bajada">Solo las propuestas de diputados y senadores, que son las que tienen bancada asignada. Las bancadas siguen el orden del catálogo, no el de su resultado.</p>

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
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A1-bancada", nombre: "propuestas_por_bancada", titulo: "Propuestas presentadas por bancada",
    subtitulo: html`<strong>${entero(d3.sum(cuentaBancada, (d) => d.presentadas))}</strong> propuestas con bancada en la selección.`,
    grafico: cuentaBancada.length ? resize((width) => barrasH(cuentaBancada, {oscuro, ancho: width, ariaLabel: "Propuestas por bancada"})) : sinDatos,
    definicion: "Propuestas de la selección según la bancada que el sistema de proposiciones legislativas asigna a cada una. Las cifras no se dividen entre el número de integrantes de la bancada.",
    nota: "Las bancadas tienen tamaños distintos, y la cantidad de propuestas no mide su calidad ni su importancia.",
    filas: cuentaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas})),
    fuente, url: I.A1.url, corte
  })}
  ${tarjeta({
    id: "A3", titulo: "Proporción que superó la etapa de comisión, por bancada",
    subtitulo: html`En el conjunto de la selección, <strong>${pct(sel.length ? nSupera / sel.length : 0)}</strong> (${entero(nSupera)} de ${entero(sel.length)}).`,
    definicion: I.A3.definicion, nota: "En las bancadas con pocas propuestas, un solo caso modifica de forma notable el porcentaje.",
    grafico: tasaBancada.length ? resize((width) => barrasH(tasaBancada, {oscuro, ancho: width, xMax: Math.max(0.01, d3.max(tasaBancada, (d) => d.valor)), ariaLabel: "Porcentaje que superó la comisión, por bancada"})) : sinDatos,
    filas: tasaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas, superaron: d.cumplen, tasa: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A3.url, corte
  })}
</div>`);
```

## Concentración de la autoría

<p class="bajada">Todas las propuestas con autor principal de cada cámara hasta el corte; los filtros no se aplican.</p>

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

<p class="bajada">Todo el periodo y las tres instancias (Diputados, Senado y sesión conjunta); los filtros no se aplican.</p>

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
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "A6", nombre: "publicadas_por_mes", titulo: "Propuestas publicadas en El Peruano, por mes",
    subtitulo: html`<strong>${a6.datos.length}</strong> propuestas publicadas desde el inicio del periodo.`,
    grafico: resize((width) => columnas(pubMes, {oscuro, ancho: width, formatoX: nombreMes, ariaLabel: "Propuestas publicadas por mes"})),
    definicion: a6.definicion, nota: a6.notas.join(" "),
    filas: pubMes.map((d) => ({mes: d.categoria, propuestas: d.valor})),
    fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte
  })}
  ${tarjeta({
    id: "A7", titulo: "Tiempo hasta el primer dictamen",
    subtitulo: "Mediana de días entre la presentación y el primer dictamen, por cámara.",
    definicion: a7.definicion,
    grafico: resize((width) => barrasH(tiempos, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta el primer dictamen"})),
    filas: a7.datos.map(({grupo, ...resto}) => resto),
    nota: a7.notas.join(" "), fuente: a7.fuente, url: a7.url, corte: a7.fecha_corte
  })}
</div>`);
display(tarjeta({
  id: "A6-lista", nombre: "leyes_publicadas", titulo: "Leyes y resoluciones legislativas publicadas",
  subtitulo: "Número de ley, fecha de publicación y enlace al texto oficial de cada propuesta publicada.",
  definicion: a6.definicion,
  grafico: tablaDatos(leyes, {columnas: COLS_LEYES, filasVisibles: 12, formatos: {titulo: (t) => html`<span title=${t}>${t && t.length > 90 ? t.slice(0, 90) + "…" : t}</span>`}}),
  filas: leyes, columnas: COLS_LEYES,
  fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte
}));
```
