---
title: Propuestas legislativas
---

# Propuestas legislativas

<p class="entrada">Cuántas propuestas legislativas se presentan, en qué etapa están hoy, cuántas superan la comisión y cuántas terminan publicadas. Los filtros de arriba se aplican a todos los gráficos de la página, salvo donde se indica.</p>

```js
import {tarjeta, tablaDatos} from "./components/tarjeta.js";
import {barrasH, columnasTiempo, embudo, curvaConcentracion, fijar} from "./components/graficos.js";
import {bancadas, tinta, serie} from "./components/paleta.js";
import {entero, pct, fecha, fechaHora, aFecha} from "./components/formato.js";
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
  ["Senado: remitidas por Diputados", "S-remitidas"], ["Congreso en sesión conjunta", "C"]
]);
const enGrupo = (g) => (d) =>
  g === "T" ? !d.es_remitida : g === "S-propias" ? d.camara === "S" && !d.es_remitida : g === "S-remitidas" ? d.camara === "S" && d.es_remitida : d.camara === g;
const nombreGrupo = (g) => [...GRUPOS].find(([, v]) => v === g)?.[0];
```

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
const proponenteSel = view(Inputs.select(["Todos", ...new Set(filas.map((d) => d.tipo_proponente))], {label: "Proponente"}));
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
const restablecer = Inputs.button("Restablecer fechas", {reduce: () => (fijar(desdeInput, INICIO), fijar(hastaInput, FIN))});
display(restablecer);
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
const isoDia = (d) => (d ? d.toISOString().slice(0, 10) : null);
const filtrosActivos = bancadaSel != null || tipoSel !== "Todos" || proponenteSel !== "Todos" || isoDia(desde) !== "2026-07-27" || isoDia(hasta) !== corte.slice(0, 10);
const colores = tinta(oscuro);
const fuente = I.A1.fuente;
const contexto = `${nombreGrupo(grupo)}${bancadaSel ? `, ${bancadaSel === "__sin" ? "sin bancada asignada" : NOMBRES[bancadaSel]}` : ""}${tipoSel !== "Todos" ? `, ${tipoSel}` : ""}${proponenteSel !== "Todos" ? `, ${proponenteSel}` : ""}. Presentadas entre el ${fecha(desde?.toISOString())} y el ${fecha(hasta?.toISOString())}.`;
```

```js
html`<p class="corte">Mostrando <strong>${entero(sel.length)}</strong> propuestas: ${nombreGrupo(grupo)}${filtrosActivos ? ", con filtros" : ""}, presentadas entre el ${fecha(desde?.toISOString())} y el ${fecha(hasta?.toISOString())}. Corte: ${fechaHora(corte)}.</p>`
```

## Presentadas

```js
const semanal = resize((width) => columnasTiempo(filtradasSinFecha, {
  oscuro, ancho: width, desde, hasta: hastaFin, dominio: [INICIO, d3.utcDay.offset(FIN, 1)],
  etiquetaY: "Propuestas por semana", ariaLabel: "Propuestas presentadas por semana",
  alElegir: (r) => (r ? (fijar(desdeInput, d3.utcDay.floor(r[0])), fijar(hastaInput, d3.utcDay.floor(r[1]))) : (fijar(desdeInput, INICIO), fijar(hastaInput, FIN)))
}));
const porMes = d3.rollups(sel, (v) => v.length, (d) => d.mes, (d) => d.tipo_proponente)
  .flatMap(([mes, xs]) => xs.map(([tipo_proponente, propuestas]) => ({mes, tipo_proponente, propuestas})))
  .sort((a, b) => d3.ascending(a.mes, b.mes) || d3.ascending(a.tipo_proponente, b.tipo_proponente));
display(tarjeta({
  id: "A1", titulo: "Propuestas presentadas por semana", contexto,
  subtitulo: `${entero(sel.length)} propuestas en el periodo elegido. Arrastra sobre el gráfico para elegir fechas; las semanas fuera del periodo se muestran en gris.`,
  definicion: I.A1.definicion, grafico: semanal, filas: porMes, columnas: ["mes", "tipo_proponente", "propuestas"],
  nombre: "propuestas_por_mes", fuente, url: I.A1.url, corte, colores
}));
```

```js
const porProponente = d3.rollups(sel, (v) => v.length, (d) => d.tipo_proponente)
  .map(([categoria, valor]) => ({categoria, valor, clave: categoria}))
  .sort((a, b) => d3.descending(a.valor, b.valor));
display(tarjeta({
  id: "A1", nombre: "propuestas_por_proponente", contexto, titulo: "Propuestas por tipo de proponente",
  definicion: "Tipo de proponente según el campo Proponente del listado: parlamentario, Poder Ejecutivo, otras instituciones o remitida por la otra cámara.",
  grafico: resize((width) => barrasH(porProponente, {oscuro, ancho: width, colorFijo: serie(oscuro), formato: entero,
    ariaLabel: "Propuestas por tipo de proponente"})),
  filas: porProponente.map(({categoria, valor}) => ({tipo_proponente: categoria, propuestas: valor})),
  fuente, url: I.A1.url, corte, colores
}));
```

## En qué etapa están

```js
const etapaInput = Inputs.select(new Map([["Todas las etapas", null], ...[...ETAPAS].map(([k, v]) => [v, k])]), {label: "Etapa elegida"});
const etapaSel = Generators.input(etapaInput);
```

```js
// En Congreso total, lo aprobado por Diputados queda en la etapa 4; su avance sigue en el Senado.
const remitidas = filas.filter((d) => d.camara === "S" && d.es_remitida);
const notaTotal = `Las propuestas que Diputados aprobó y remitió al Senado quedan aquí en la etapa 4, según su registro de origen: SPLEY no enlaza ese registro con el que abre el Senado. En el Senado hay ${remitidas.length} expedientes remitidos por Diputados: ${[...ETAPAS].map(([k, v]) => [v, remitidas.filter((d) => d.etapa === k).length]).filter(([, n]) => n).map(([v, n]) => `${n} en «${v.replace(/^\d\. /, "")}»`).join(", ")}. Elige «Senado: remitidas por Diputados» para verlos.`;
const conteoEtapas = [...ETAPAS].map(([clave, nombre]) => ({clave, nombre, valor: sel.filter((d) => d.etapa === clave).length}));
display(tarjeta({
  id: "A2", titulo: "Embudo de propuestas por etapa", contexto,
  subtitulo: "Haz clic en una barra para ver sus propuestas en la tabla de abajo.",
  definicion: I.A2.definicion,
  grafico: resize((width) => embudo(conteoEtapas, {oscuro, ancho: width, seleccion: etapaSel, ariaLabel: "Embudo de propuestas por etapa",
    alElegir: (k) => fijar(etapaInput, k === etapaSel ? null : k)})),
  filas: conteoEtapas.map((d) => ({etapa_nombre: d.nombre, propuestas: d.valor})),
  nota: grupo === "S" ? "En el Senado se mezclan propuestas propias y remitidas por Diputados (que ya pasaron un trámite completo). Elige \"Senado: propias\" o \"Senado: remitidas\" para verlas por separado."
    : grupo === "T" ? notaTotal : null,
  fuente, url: I.A2.url, corte, colores
}));
```

```js
const textoBusqueda = Inputs.text({label: "Buscar en el título o autor", placeholder: "Por ejemplo: agua, Puno, pensiones"});
const busqueda = Generators.input(textoBusqueda);
```

```js
const normalizar = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const registros = sel
  .filter((d) => etapaSel == null || d.etapa === etapaSel)
  .filter((d) => !busqueda || normalizar(`${d.titulo} ${d.autor_principal ?? ""} ${d.primer_firmante ?? ""} ${d.propuesta_id}`).includes(normalizar(busqueda)))
  .sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion));
const COLUMNAS = ["propuesta_id", "fecha_presentacion", "titulo", "tipo", "tipo_proponente", "bancada", "autor_principal", "etapa_nombre", "estado_spley", "url_expediente"];
const botonCSV = html`<button type="button" class="boton">Descargar estas ${entero(registros.length)} filas (CSV)</button>`;
botonCSV.onclick = () => descargarCSV(registros, `propuestas_${corte.slice(0, 10)}`, COLUMNAS, ETIQUETAS);
display(html`<section class="tarjeta" id="registros">
  <h3>Propuestas ${etapaSel == null ? "en todas las etapas" : `en la etapa «${ETAPAS.get(etapaSel)}»`}</h3>
  <p class="definicion">Una fila por propuesta, con enlace a su expediente en SPLEY. Puedes ordenar por cualquier columna haciendo clic en su encabezado.</p>
  <div class="filtros">${etapaInput}${textoBusqueda}</div>
  ${tablaDatos(registros, {columnas: COLUMNAS, filasVisibles: 15, formatos: {titulo: (t) => html`<span title=${t}>${t.length > 110 ? t.slice(0, 110) + "…" : t}</span>`}})}
  <div class="pie"><p>Fuente: ${I.A1.fuente}. Corte: ${fechaHora(corte)}. <a href=${I.A1.url} target="_blank" rel="noopener">Registro oficial</a> · <a href="./metodologia#A2">¿Cómo se calcula?</a></p><div class="acciones">${botonCSV}</div></div>
</section>`);
```

## Cuántas superan la comisión

```js
// Tasa por bancada: solo propuestas con bancada asignada (las de parlamentarios).
function porBancada(filasBase, condicion) {
  return ORDEN_BANCADAS.map((b) => {
    const de = filasBase.filter((d) => d.bancada_id === b.id);
    const si = de.filter(condicion).length;
    return {categoria: b.nombre, clave: b.id, presentadas: de.length, cumplen: si, valor: de.length ? si / de.length : 0,
      etiqueta: de.length ? `${pct(si / de.length)} (${si} de ${de.length})` : "sin propuestas",
      color: oscuro ? b.color_oscuro : b.color_claro};
  }).filter((d) => d.presentadas > 0);
}
const supera = (d) => d.etapa >= 3 && d.etapa <= 5;
const tasaBancada = porBancada(sel, supera);
const totalSel = sel.length, superanSel = sel.filter(supera).length;
display(html`<div class="fila-dos">
  ${tarjeta({
    id: "A3", titulo: "Superaron la etapa de comisión", contexto,
    subtitulo: `${pct(totalSel ? superanSel / totalSel : 0)}: ${entero(superanSel)} de ${entero(totalSel)} propuestas de la selección.`,
    definicion: I.A3.definicion,
    grafico: tasaBancada.length ? resize((width) => barrasH(tasaBancada, {oscuro, ancho: width, xMax: Math.max(0.01, d3.max(tasaBancada, (d) => d.valor)), ariaLabel: "Tasa que superó la comisión, por bancada"})) : html`<p>No hay propuestas con bancada en la selección.</p>`,
    nota: "Por bancada (solo propuestas de parlamentarios). Las bancadas van en el orden fijo del catálogo, no según su resultado. Con pocas propuestas, un porcentaje puede cambiar mucho con un solo caso.",
    filas: tasaBancada.map((d) => ({bancada: d.categoria, presentadas: d.presentadas, superaron: d.cumplen, tasa: Math.round(d.valor * 1000) / 1000})),
    fuente, url: I.A3.url, corte, colores
  })}
  ${(() => {
    const tipos = [...new Set(sel.map((d) => d.tipo_proponente))].sort();
    const re = tipos.map((t) => {
      const de = sel.filter((d) => d.tipo_proponente === t);
      const n = de.filter((d) => d.es_reingreso).length;
      return {categoria: t, clave: t, presentadas: de.length, cumplen: n, valor: de.length ? n / de.length : 0,
        etiqueta: `${pct(de.length ? n / de.length : 0)} (${n} de ${de.length})`};
    });
    const n = sel.filter((d) => d.es_reingreso).length;
    return tarjeta({
      id: "A4", titulo: "Reingresos del Congreso anterior, por tipo de proponente",
      subtitulo: `${entero(n)} de ${entero(totalSel)} propuestas de la selección (${pct(totalSel ? n / totalSel : 0)}).`,
      contexto,
      definicion: I.A4.definicion,
      grafico: re.length ? resize((width) => barrasH(re, {oscuro, ancho: width, colorFijo: serie(oscuro), xMax: Math.max(0.01, d3.max(re, (d) => d.valor)), ariaLabel: "Proporción de reingresos por tipo de proponente"})) : html`<p>Sin propuestas en la selección.</p>`,
      nota: "La mayoría de reingresos los presentan el Poder Ejecutivo y otras instituciones, que no tienen bancada.",
      filas: re.map((d) => ({tipo_proponente: d.categoria, presentadas: d.presentadas, reingresos: d.cumplen, proporcion: Math.round(d.valor * 1000) / 1000})),
      fuente, url: I.A4.url, corte, colores
    });
  })()}
</div>`);
```

## Concentración de la autoría

<p class="definicion">Este gráfico no responde a los filtros de arriba: usa todas las propuestas de parlamentarios de cada cámara hasta el corte.</p>

```js
const a5 = I.A5;
const curvas = ["D", "S"].filter((c) => a5.curvas[c]?.length).map((c) => {
  const resumenC = a5.datos.find((d) => d.camara === c);
  const puntos = [{congresistas: 0, proporcion_acumulada: 0}, ...a5.curvas[c]];
  const marca = puntos.find((p) => p.congresistas === resumenC.congresistas_para_50);
  return tarjeta({
    id: "A5", nombre: `concentracion_${c}`, titulo: `${resumenC.camara_nombre}: concentración de la autoría`,
    subtitulo: `${resumenC.congresistas_para_50} de ${resumenC.congresistas_en_camara} congresistas suman el 50% de las ${entero(resumenC.propuestas_con_autor_principal)} propuestas con autor principal registrado. ${resumenC.congresistas_con_propuestas} congresistas tienen al menos una.`,
    definicion: a5.definicion,
    grafico: resize((width) => curvaConcentracion(puntos, {oscuro, ancho: width, marca, total: resumenC.congresistas_en_camara, ariaLabel: `Curva de concentración de la autoría en ${resumenC.camara_nombre}`})),
    nota: "No es un ranking: la cantidad de propuestas no mide su calidad ni su importancia.",
    filas: a5.curvas[c], fuente: a5.fuente, url: a5.url, corte: a5.fecha_corte, colores
  });
});
display(html`<div class="fila-dos">${curvas}</div>`);
```

## Publicadas y tiempos de trámite

```js
const a6 = I.A6;
display(tarjeta({
  id: "A6", titulo: "Propuestas publicadas en El Peruano",
  subtitulo: `${a6.datos.length} propuestas en todo el periodo, sumando Diputados, Senado (incluidas las remitidas por Diputados) y sesión conjunta. No responde a los filtros.`,
  definicion: a6.definicion,
  filas: a6.datos.map((d) => ({...d, camara: d.camara === "D" ? "Diputados" : d.camara === "S" ? "Senado" : "Congreso"})),
  columnas: ["propuesta_id", "camara", "titulo", "tipo", "origen", "fecha_aprobacion_autografa", "numero_ley", "fecha_publicacion", "url_ley", "url_expediente"],
  tablaAbierta: true, nota: a6.notas.join(" "),
  fuente: a6.fuente, url: a6.url, corte: a6.fecha_corte, colores
}));
```

```js
const a7 = I.A7;
const tiempos = a7.datos.filter((d) => d.con_dictamen > 0).map((d) => ({
  categoria: d.grupo_nombre, clave: d.grupo, valor: d.mediana_dias_a_dictamen,
  etiqueta: `${d.mediana_dias_a_dictamen} días (${d.con_dictamen} con dictamen)`
}));
display(tarjeta({
  id: "A7", titulo: "Días desde la presentación hasta el primer dictamen (mediana)",
  subtitulo: "No responde a los filtros. Solo cuenta las propuestas que ya tienen dictamen.",
  definicion: a7.definicion,
  grafico: resize((width) => barrasH(tiempos, {oscuro, ancho: width, colorFijo: serie(oscuro), ariaLabel: "Mediana de días hasta el primer dictamen"})),
  filas: a7.datos.map(({grupo, ...resto}) => resto),
  nota: a7.notas.join(" "), fuente: a7.fuente, url: a7.url, corte: a7.fecha_corte, colores
}));
```
