---
title: Inicio
toc: false
---

```js
import {cifra, tarjeta} from "./components/tarjeta.js";
import {chispa, columnasApiladas, embudo, barrasH, segmentada, lineasComparadas} from "./components/graficos.js";
import {tinta, serie, COLOR_CAMARA, categorica, TEXTO_SOBRE} from "./components/paleta.js";
import {entero, pct, dias, fecha, fechaHoraCorta} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const oscuro = Generators.dark();
```

```js
const {resumen, indicadores: I, semanas: S} = base;
const comparativo = I.D1 ?? null;
const corteP = resumen.fecha_corte_propuestas;
const corteM = resumen.fecha_corte_mociones;
```

<div class="cabecera">
  <h1>¿Qué hace el Congreso 2026-2031?</h1>
  <p>Cuántas propuestas de ley y mociones presentan los diputados y los senadores, en qué etapa están y qué pasa con el control político. Todo sale de los registros públicos del Congreso de la República.</p>
  <div class="chips">
    <span class="chip">Datos al ${fechaHoraCorta(corteP)}</span>
    ${comparativo ? html`<span class="chip">Día ${comparativo.portada.dia} del periodo</span>` : ""}
    <span class="chip">Se actualiza cada lunes</span>
  </div>
</div>

<div class="filtros">

```js
const camaraElegida = view(Inputs.radio(new Map([["Congreso total", "T"], ["Diputados", "D"], ["Senado", "S"]]), {label: "Ver", value: "T"}));
```

```js
const comparar = view(Inputs.toggle({label: "Comparar con 2021-2026", value: false}));
```

</div>

```js
const camara = comparar ? "T" : camaraElegida;
const r = resumen.camaras[camara];
const colores = tinta(oscuro);
const a3 = I.A3.datos;
const tasaS = (g) => a3.find((d) => d.grupo === g);
const cmp = comparar && comparativo ? comparativo.portada : null;
const textoCmp = (clave, fmt = entero) => {
  if (!comparar) return null;
  if (!cmp) return "La comparación con 2021-2026 aún no está disponible.";
  const v = cmp.valores[clave];
  return v == null || v["2021"] == null ? "Sin dato comparable en 2021-2026." : `En 2021-2026, al mismo día: ${fmt(v["2021"])}`;
};
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const semanaTxt = (d) => `Semana del ${d.getUTCDate()} de ${MESES[d.getUTCMonth()]}`;
const serieProp = S.propuestas.map((d) => ({x: new Date(`${d.semana}T00:00:00Z`), y: camara === "S" ? d.S + d.S_rem : d[camara]}));
const serieMoc = S.mociones.map((d) => ({x: new Date(`${d.semana}T00:00:00Z`), y: d[camara]}));
const nombreCamara = {T: "el Congreso total", D: "la Cámara de Diputados", S: "el Senado"}[camara];
```

```js
if (comparar) display(html`<div class="aviso" role="note"><span><strong>Comparación con el Congreso 2021-2026.</strong> Aquel Congreso tenía una sola cámara y 130 congresistas; el actual tiene dos cámaras (130 diputados y 60 senadores). Por eso se compara siempre el Congreso total, en el mismo día de cada periodo. <a href="./comparacion">Ver la comparación completa</a>.</span></div>`);
```

```js
const tarjetas = [
  cifra({
    etiqueta: "Propuestas de ley presentadas",
    valor: entero(r.propuestas_presentadas),
    detalle: camara === "S" ? `${entero(tasaS("S-propias").presentadas)} propias y ${entero(tasaS("S-remitidas").presentadas)} que llegaron de Diputados` : camara === "T" ? "Sin contar dos veces las que pasan de una cámara a otra" : "Presentadas en la Cámara de Diputados",
    chispa: resize((w) => chispa(serieProp, {ancho: w, formatoX: semanaTxt, unidad: "propuestas", ariaLabel: "Propuestas presentadas por semana"})),
    comparacion: textoCmp("propuestas_presentadas"),
    definicion: "Propuestas legislativas (proyectos de ley, de resolución legislativa y la Cuenta General) registradas en SPLEY con fecha de presentación hasta el corte. El gráfico mínimo muestra cuántas se presentaron cada semana.",
    fuente: "SPLEY, Congreso de la República", url: I.A1.url, corte: corteP, ancla: "A1"
  }),
  cifra({
    etiqueta: "Pasaron la etapa de comisión",
    valor: pct(r.tasa_superaron_comision),
    detalle: camara === "S"
      ? `Propias: ${pct(tasaS("S-propias").tasa)}. Llegadas de Diputados: ${pct(tasaS("S-remitidas").tasa)}`
      : `${entero(r.propuestas_superaron_comision)} de ${entero(r.propuestas_presentadas)} propuestas`,
    comparacion: textoCmp("tasa_superaron_comision", pct),
    definicion: "Propuestas que hoy tienen dictamen, están en el Pleno, fueron aprobadas o publicadas, divididas entre todas las presentadas.",
    fuente: "SPLEY, Congreso de la República", url: I.A3.url, corte: corteP, ancla: "A3"
  }),
  cifra({
    etiqueta: "Publicadas en El Peruano",
    valor: entero(r.propuestas_publicadas),
    detalle: "Leyes, resoluciones legislativas y Cuenta General ya publicadas",
    comparacion: textoCmp("leyes_publicadas"),
    definicion: camara === "T" ? "Registros de Diputados, Senado (incluidas las que llegaron de Diputados) y sesión conjunta cuyo estado en SPLEY es \"Publicada en el Diario Oficial El Peruano\". En la comparación con 2021-2026 se cuentan solo las leyes." : "Propuestas cuyo estado en SPLEY es \"Publicada en el Diario Oficial El Peruano\".",
    fuente: "SPLEY, Congreso de la República", url: I.A6.url, corte: corteP, ancla: "A6"
  }),
  cifra({
    etiqueta: "Vuelven del Congreso anterior",
    valor: entero(r.reingresos),
    detalle: r.propuestas_presentadas ? `${pct(r.reingresos / r.propuestas_presentadas)} de las presentadas` : null,
    comparacion: comparar ? "No aplica a 2021-2026." : null,
    definicion: "Propuestas cuyo título dice \"ANTES PL …\": proyectos de 2021-2026 que se vuelven a presentar por acuerdo de la Junta de Portavoces (reingresos).",
    fuente: "SPLEY, Congreso de la República", url: I.A4.url, corte: corteP, ancla: "A4"
  }),
  cifra({
    etiqueta: "Mociones presentadas",
    valor: entero(r.mociones_presentadas),
    detalle: camara === "T" ? "Diputados y Senado" : camara === "D" ? "En la Cámara de Diputados" : "En el Senado",
    chispa: resize((w) => chispa(serieMoc, {ancho: w, formatoX: semanaTxt, unidad: "mociones", ariaLabel: "Mociones presentadas por semana"})),
    comparacion: textoCmp("mociones_presentadas"),
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones hasta el corte. El gráfico mínimo muestra cuántas se presentaron cada semana.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B1.url, corte: corteM, ancla: "B1"
  }),
  cifra({
    etiqueta: "Son mociones de saludo",
    valor: pct(r.proporcion_saludos),
    detalle: `${entero(Math.round(r.proporcion_saludos * r.mociones_presentadas))} de ${entero(r.mociones_presentadas)} mociones`,
    comparacion: textoCmp("proporcion_saludos", pct),
    definicion: "Mociones de la categoría Saludo (saludos a ciudades, instituciones o personas) divididas entre todas las mociones presentadas.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B1.url, corte: corteM, ancla: "B1"
  }),
  cifra({
    etiqueta: "Mociones que aún esperan",
    valor: entero(r.mociones_pendientes_junta),
    detalle: `Las que no son de saludo tardan ${dias(r.mediana_dias_primera_accion_no_saludo)} (mediana) en tener una primera acción`,
    comparacion: comparar ? "Sin dato comparable para 2021-2026." : null,
    definicion: "Mociones que siguen en la etapa Presentada: todavía no tienen ninguna acción posterior en la Junta de Portavoces o el Pleno.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B3.url, corte: corteM, ancla: "B3"
  }),
  cifra({
    etiqueta: "Interpelaciones y censuras",
    valor: entero(r.interpelaciones_censuras),
    detalle: "Pedidos para interpelar o censurar a ministros",
    comparacion: textoCmp("interpelaciones_censuras"),
    definicion: "Mociones de interpelación a ministros o de censura presentadas en el periodo.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B4.url, corte: corteM, ancla: "B4"
  })
];
display(html`<div class="cifras">${tarjetas}</div>`);
```

## Cómo avanza el periodo

<p class="bajada">Mostrando ${nombreCamara}. Pasa el cursor sobre los gráficos para ver el detalle.</p>

```js
const CC = COLOR_CAMARA(oscuro);
const seriesProp = camara === "T"
  ? [{clave: "D", nombre: "Diputados", color: CC.D}, {clave: "S", nombre: "Senado", color: CC.S}, {clave: "C", nombre: "Sesión conjunta", color: CC.C}]
  : camara === "D" ? [{clave: "D", nombre: "Diputados", color: CC.D}]
  : [{clave: "S", nombre: "Propias del Senado", color: CC.S}, {clave: "S_rem", nombre: "Llegadas de Diputados", color: CC.D}];
const gris = oscuro ? "#5a5a5a" : "#c9c9c9";
const seriesMoc = [{clave: `${camara}_otras`, nombre: "Otras mociones", color: serie(oscuro)}, {clave: `${camara}_saludo`, nombre: "Saludos", color: gris}];
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "inicio-propuestas", ancla: "A1", nombre: "propuestas_por_semana",
    titulo: "Propuestas presentadas cada semana",
    subtitulo: html`En total, <strong>${entero(r.propuestas_presentadas)}</strong> propuestas desde la instalación del 27 de julio.`,
    explicacion: seriesProp.length > 1 ? "Cada columna es una semana. Los colores muestran de qué cámara viene cada propuesta; la columna completa es el total de la semana." : "Cada columna es una semana; su altura es el número de propuestas presentadas.",
    items: seriesProp.map((s) => ({etiqueta: s.nombre, color: s.color})),
    grafico: resize((w) => columnasApiladas(S.propuestas, {oscuro, ancho: w, series: seriesProp, etiquetaY: "Propuestas", ariaLabel: "Propuestas presentadas por semana"})),
    definicion: "Propuestas legislativas por semana de presentación (de lunes a domingo). El Congreso total no cuenta dos veces las propuestas que Diputados envía al Senado. La última semana puede estar incompleta: llega hasta la fecha de corte.",
    filas: S.propuestas.map((d) => ({semana: d.semana, ...Object.fromEntries(seriesProp.map((s) => [s.nombre, d[s.clave]]))})),
    fuente: I.A1.fuente, url: I.A1.url, corte: corteP, colores
  })}
  ${tarjeta({
    id: "inicio-mociones", ancla: "B1", nombre: "mociones_por_semana",
    titulo: "Mociones presentadas cada semana",
    subtitulo: html`<strong>${pct(r.proporcion_saludos)}</strong> de las mociones son saludos; las demás piden algo al Pleno (invitar a un ministro, crear una comisión, interpelar…).`,
    explicacion: "Cada columna es una semana. La parte gris son los saludos; la parte azul, las demás mociones.",
    items: seriesMoc.map((s) => ({etiqueta: s.nombre, color: s.color})),
    grafico: resize((w) => columnasApiladas(S.mociones, {oscuro, ancho: w, series: seriesMoc, etiquetaY: "Mociones", ariaLabel: "Mociones presentadas por semana"})),
    definicion: "Mociones del periodo 2026-2031 por semana de presentación (de lunes a domingo), separadas entre la categoría Saludo y el resto. La última semana puede estar incompleta.",
    filas: S.mociones.map((d) => ({semana: d.semana, saludos: d[`${camara}_saludo`], otras: d[`${camara}_otras`]})),
    fuente: I.B1.fuente, url: I.B1.url, corte: corteM, colores
  })}
</div>`);
```

```js
const etapas = I.A2.datos.filter((d) => d.grupo === camara).map((d) => ({clave: d.etapa, nombre: d.etapa_nombre, valor: d.propuestas}));
const catMoc = d3.rollups(I.B1.por_categoria.filter((d) => camara === "T" || d.camara === camara), (v) => d3.sum(v, (d) => d.mociones), (d) => d.categoria)
  .map(([categoria, valor]) => ({categoria, clave: categoria, valor}))
  .sort((a, b) => d3.descending(a.valor, b.valor));
const totalCat = d3.sum(catMoc, (d) => d.valor);
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "inicio-etapas", ancla: "A2", nombre: "propuestas_por_etapa",
    titulo: "¿En qué etapa están las propuestas?",
    subtitulo: html`La mayoría sigue <strong>en comisión</strong>: ${pct(etapas.find((d) => d.clave === 2)?.valor / d3.sum(etapas, (d) => d.valor))} del total.`,
    explicacion: "Cada barra es una etapa del trámite, de la presentación a la publicación. El número dice cuántas propuestas están hoy en esa etapa y qué parte del total representan.",
    grafico: resize((w) => embudo(etapas, {oscuro, ancho: w, ariaLabel: "Propuestas por etapa", alElegir: () => { location.href = "./propuestas#registros"; }})),
    definicion: I.A2.definicion,
    filas: etapas.map((d) => ({etapa_nombre: d.nombre, propuestas: d.valor})),
    fuente: I.A2.fuente, url: I.A2.url, corte: corteP, colores
  })}
  ${tarjeta({
    id: "inicio-categorias", ancla: "B1", nombre: "mociones_por_categoria",
    titulo: "¿De qué tratan las mociones?",
    subtitulo: html`Los saludos son mayoría; <strong>${entero(totalCat - (catMoc.find((d) => d.categoria === "Saludo")?.valor ?? 0))}</strong> mociones piden otra cosa.`,
    explicacion: "Cada barra es un tipo de moción, de la más a la menos frecuente. El número es la cantidad de mociones de ese tipo.",
    grafico: resize((w) => barrasH(catMoc.map((d) => ({...d, etiqueta: `${entero(d.valor)} (${pct(d.valor / totalCat)})`})), {oscuro, ancho: w, colorFijo: serie(oscuro), ariaLabel: "Mociones por categoría"})),
    definicion: "Categoría que agrupa los tipos de moción de ambas cámaras según el catálogo del tablero (pipeline/catalogos/tipos_mocion.csv).",
    filas: catMoc.map((d) => ({categoria: d.categoria, mociones: d.valor})),
    fuente: I.B1.fuente, url: I.B1.url, corte: corteM, colores
  })}
</div>`);
```

```js
const fila = (c) => I.A1.datos.find((d) => d.camara === c) ?? {};
const sumar = (campo, cs) => d3.sum(cs, (c) => fila(c)[campo] ?? 0);
const cams = camara === "T" ? ["D", "S", "C"] : [camara];
const CAT = categorica(oscuro);
const partesProp = [
  {nombre: "Diputados y senadores", valor: sumar("de_parlamentarios", cams), color: CAT[0]},
  {nombre: "Poder Ejecutivo", valor: sumar("de_ejecutivo", cams), color: CAT[1]},
  {nombre: "Otras instituciones", valor: sumar("de_otras", cams), color: CAT[2]},
  ...(camara === "S" ? [{nombre: "Llegadas de Diputados", valor: sumar("remitidas_otra_camara", ["S"]), color: CAT[3]}] : [])
].map((d) => ({...d, texto: TEXTO_SOBRE[d.color]}));
const b1 = I.B1.datos.find((d) => d.camara === camara);
const partesMoc = [
  {nombre: "Saludos", valor: b1.saludos, color: gris, texto: oscuro ? "#efefef" : "#191919"},
  {nombre: "Otras mociones", valor: b1.no_saludo, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"}
];
const partesReing = [
  {nombre: "Nuevas", valor: r.propuestas_presentadas - r.reingresos, color: serie(oscuro), texto: oscuro ? "#0b0b0b" : "#ffffff"},
  {nombre: "Vuelven de 2021-2026 (reingresos)", valor: r.reingresos, color: gris, texto: oscuro ? "#efefef" : "#191919"}
];
const cmpD = comparativo ? resize((w) => lineasComparadas(comparativo.datos, {oscuro, ancho: w, campo: "propuestas_presentadas", diaCorte: comparativo.portada.dia,
  xMax: comparativo.portada.dia, formato: entero, compacto: true, ariaLabel: "Propuestas acumuladas: 2026-2031 frente a 2021-2026"})) : null;
const azul = oscuro ? "#338ced" : "#2370cd", grisCmp = oscuro ? "#9c9c9c" : "#666666";
display(html`<div class="rejilla rejilla-2">
  <section class="tarjeta">
    <h3>De un vistazo: cómo se reparten propuestas y mociones</h3>
    <p class="mensaje">Cada barra suma el 100 %. Pasa el cursor sobre una parte para ver la cifra exacta.</p>
    <p class="definicion"><strong>Propuestas por quién las presenta</strong></p>
    ${segmentada(partesProp, {unidad: "propuestas", ariaLabel: "Propuestas por tipo de proponente"})}
    <p class="definicion" style="margin-top:0.6rem"><strong>Propuestas nuevas y las que vuelven del Congreso anterior</strong></p>
    ${segmentada(partesReing, {unidad: "propuestas", ariaLabel: "Propuestas nuevas y reingresos"})}
    <p class="definicion" style="margin-top:0.6rem"><strong>Mociones: saludos y otras</strong></p>
    ${segmentada(partesMoc, {unidad: "mociones", ariaLabel: "Mociones de saludo y otras"})}
    <div class="extras"><details class="mas"><summary>Definición exacta y notas</summary>
      <p>Tipo de proponente según el campo Proponente del listado de SPLEY. "Diputados y senadores" corresponde a las propuestas de parlamentarios. ${camara === "S" ? "En el Senado se cuentan también las propuestas que llegaron aprobadas desde Diputados." : camara === "T" ? "El Congreso total no cuenta las que pasan de una cámara a otra." : ""} Reingresos: propuestas cuyo título dice "ANTES PL …". Mociones de saludo: categoría Saludo del catálogo de tipos de moción.</p></details></div>
    <div class="pie"><p>Fuentes: SPLEY y SMOCIONES, Congreso de la República · Corte: ${fechaHoraCorta(corteP)} · <a href=${I.A1.url} target="_blank" rel="noopener">Registro oficial</a> · <a href="./metodologia#A1">¿Cómo se calcula?</a></p></div>
  </section>
  ${comparativo ? tarjeta({
    id: "inicio-comparacion", ancla: "D1", nombre: "comparacion_propuestas",
    titulo: "¿Más o menos propuestas que el Congreso anterior?",
    subtitulo: html`Al día ${comparativo.portada.dia}: <strong>${entero(comparativo.portada.valores.propuestas_presentadas["2026"])}</strong> propuestas ahora y ${entero(comparativo.portada.valores.propuestas_presentadas["2021"])} en 2021-2026.`,
    explicacion: "La línea azul suma las propuestas presentadas desde el 27 de julio de 2026; la gris punteada, las del Congreso 2021-2026 contadas desde su propio 27 de julio. Si la azul va arriba, este Congreso lleva más.",
    items: [{etiqueta: "2026-2031", color: azul}, {etiqueta: "2021-2026", color: grisCmp, punteada: true}],
    grafico: cmpD,
    definicion: comparativo.medidas.propuestas_presentadas,
    nota: "El Congreso anterior tenía 130 escaños y el actual 190. Ver la página Comparación para las cifras por escaño y otras medidas.",
    fuente: comparativo.fuentes_medida.propuestas_presentadas[0], url: comparativo.fuentes_medida.propuestas_presentadas[1], corte: comparativo.fecha_corte, colores
  }) : ""}
</div>`);
```

## Explora el tablero

<div class="accesos">
  <a href="./propuestas"><strong>Propuestas de ley</strong><span>Cuántas se presentan, en qué etapa están y cuántas se publican.</span></a>
  <a href="./mociones"><strong>Mociones</strong><span>Saludos y pedidos al Pleno, y cuánto esperan una respuesta.</span></a>
  <a href="./control-politico"><strong>Control político</strong><span>Interpelaciones, censuras, invitaciones a ministros y comisiones.</span></a>
  <a href="./votaciones"><strong>Votaciones</strong><span>Cómo votó cada bancada y la asistencia de los diputados.</span></a>
  <a href="./congresistas"><strong>Diputados y senadores</strong><span>Ficha de cada uno con sus propuestas, mociones y votos.</span></a>
  <a href="./comparacion"><strong>Comparación 2021-2026</strong><span>Cada cifra junto a la del Congreso anterior, al mismo día.</span></a>
  <a href="./buscar"><strong>Buscar en los textos</strong><span>Palabras dentro de mociones y leyes publicadas.</span></a>
  <a href="./descargas"><strong>Descargas</strong><span>Las bases completas en Excel.</span></a>
</div>

<div class="aviso" role="note"><span>Este tablero describe lo que registra el Congreso; no califica a diputados, senadores ni bancadas. Presentar más propuestas o mociones no significa trabajar mejor: la cantidad no mide la calidad ni la importancia.</span></div>
