---
title: Control político
---

```js
import {tarjeta, cifra, pieFuente, cabecera, botonExportar, encabezadoTarjeta} from "./components/tarjeta.js";
import {lineaTiempo, barrasH, segmentada, votosApilados, coloresVoto, OPCIONES_VOTO} from "./components/graficos.js";
import {tinta, serie, neutro, categorica} from "./components/paleta.js";
import {entero, pct, fecha, aFecha} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const oscuro = Generators.dark();
```

```js
const I = base.indicadores;
const NOMBRES = Object.fromEntries(base.bancadas.map((b) => [b.id, b.nombre]));
const colores = tinta(oscuro);
const b4 = I.B4, b5 = I.B5, b6 = I.B6;
const votaciones = base.votaciones_mocion ?? {};
const CAMARA = {D: "Diputados", S: "Senado"};
const tipoCorto = (t) => (/censura/i.test(t) ? "Censura" : /interpel/i.test(t) ? "Interpelación" : t);
const etiquetaCaso = (d) => `${tipoCorto(d.tipo)} · moción ${d.numero} (${d.camara === "D" ? "Diputados" : "Senado"})`;
const casos = [...b4.datos].sort((a, b) => d3.ascending(a.fecha_presentacion, b.fecha_presentacion));
const CAT = categorica(oscuro);
const gris = neutro(oscuro);
```

```js
display(cabecera({
  titulo: "Control político",
  texto: "Interpelaciones, censuras, invitaciones a ministros y comisiones de investigación o especiales.",
  corte: b4.fecha_corte,
  enlaces: [{href: "./descargas/mociones-2026-2031.xlsx", texto: "Base en Excel", descarga: true}]
}));
```

```js
const admitidas = casos.filter((c) => /^Admitida/.test(c.resultado)).length;
const invit = d3.sum(b6.resumen, (d) => d.invitaciones), concurrio = d3.sum(b6.resumen, (d) => d.concurrio);
const comisiones = d3.sum(b5.resumen, (d) => d.mociones), aprobadasCom = d3.sum(b5.resumen, (d) => d.aprobadas);
display(html`<div class="cifras">
  ${cifra({etiqueta: "Interpelaciones y censuras", valor: entero(casos.length), detalle: `${entero(casos.filter((c) => /interpel/i.test(c.tipo)).length)} interpelaciones · ${entero(casos.filter((c) => /censura/i.test(c.tipo)).length)} censuras`,
    definicion: b4.definicion, fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte})}
  ${cifra({etiqueta: "Admitidas a debate", valor: entero(admitidas), detalle: `De ${entero(casos.length)} presentadas`,
    definicion: "Mociones de interpelación o censura cuyo resultado, según su recorrido en el portal de mociones, es «Admitida».", fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte})}
  ${cifra({etiqueta: "Invitaciones a ministros", valor: entero(invit), detalle: `El ministro asistió en ${entero(concurrio)}`,
    definicion: b6.definicion, fuente: b6.fuente, url: b6.url, corte: b6.fecha_corte})}
  ${cifra({etiqueta: "Pedidos de comisión", valor: entero(comisiones), detalle: `${entero(aprobadasCom)} aprobados`,
    definicion: b5.definicion, fuente: b5.fuente, url: b5.url, corte: b5.fecha_corte})}
</div>`);
```

## Interpelaciones y censuras

```js
const GRUPO_RESULTADO = (r) => /^Admitida/.test(r) ? "Admitidas" : /^En trámite/.test(r) ? "En trámite" : /^No admitida/.test(r) ? "No admitidas" : /retiro/i.test(r) ? "Archivadas por retiro de firmas" : r;
const ORDEN_R = ["Admitidas", "En trámite", "No admitidas", "Archivadas por retiro de firmas"];
const conteoR = d3.rollup(casos, (v) => v.length, (d) => GRUPO_RESULTADO(d.resultado));
const partesR = [...ORDEN_R, ...[...conteoR.keys()].filter((k) => !ORDEN_R.includes(k))]
  .map((nombre, i) => ({nombre, valor: conteoR.get(nombre) ?? 0, color: i < 3 ? CAT[i] : gris}));
// Votaciones del Pleno con acta nominal de estos casos, con los votos que exige la norma.
const filasVoto = casos.flatMap((c) => (votaciones[c.codigo] ?? []).map((v) => ({
  clave: v.votacion_id, categoria: `Moción ${c.numero} · ${fecha(v.fecha).slice(0, 5)} · ${v.tipo_asunto.replace(" de una moción", "").replace("Admisión a debate", "Admisión")}`,
  a_favor: v.a_favor, abstencion: v.abstencion, en_contra: v.en_contra, requeridos: v.umbral?.requeridos ?? null,
  detalle: v.umbral ? `${v.umbral.alcanza ? "Alcanzó" : "No alcanzó"} los votos requeridos (${v.umbral.norma})` : null,
  fecha: v.fecha, hora: v.hora, tipo_asunto: v.tipo_asunto, codigo: c.codigo, url_pdf: v.url_pdf,
  votos_requeridos: v.umbral?.requeridos ?? null, alcanza: v.umbral?.alcanza ?? null, resultado_portal: v.umbral?.resultado_portal ?? null
})));
const CV = coloresVoto(oscuro);
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B4", nombre: "resultado_interpelaciones", titulo: "Situación de las interpelaciones y censuras",
    subtitulo: html`<strong>${entero(admitidas)} de ${entero(casos.length)}</strong> fueron admitidas a debate.`,
    grafico: html`<p class="definicion"><strong>Por situación al corte</strong></p>${segmentada(partesR, {unidad: "mociones", ariaLabel: "Interpelaciones y censuras por resultado"})}
      <p class="definicion" style="margin-top:0.6rem"><strong>Por tipo de pedido</strong></p>${segmentada([
        {nombre: "Interpelaciones", valor: casos.filter((c) => /interpel/i.test(c.tipo)).length, color: CAT[0]},
        {nombre: "Censuras", valor: casos.filter((c) => /censura/i.test(c.tipo)).length, color: CAT[1]}], {unidad: "mociones", ariaLabel: "Interpelaciones y censuras por tipo"})}`,
    definicion: b4.definicion, nota: b4.notas.join(" "),
    filas: casos.map((c) => ({codigo: c.codigo, tipo: c.tipo, resultado: c.resultado})),
    fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte
  })}
  ${tarjeta({
    id: "B4-votos", nombre: "votos_interpelaciones", titulo: "Votos obtenidos frente a los exigidos",
    subtitulo: filasVoto.length ? html`<strong>${entero(filasVoto.filter((d) => d.alcanza).length)} de ${entero(filasVoto.length)}</strong> votaciones con acta alcanzaron los votos que exige la norma.` : "Aún no hay votaciones con acta nominal para estos casos.",
    items: [...OPCIONES_VOTO.map((o) => ({etiqueta: o.etiqueta, color: CV[o.clave]})), {etiqueta: "Votos requeridos", color: colores.texto}],
    grafico: filasVoto.length ? resize((width) => votosApilados(filasVoto, {oscuro, ancho: width, xMax: 130, ariaLabel: "Votos de las interpelaciones y censuras"})) : null,
    definicion: "Votaciones del Pleno con acta nominal adjunta en el portal de mociones. La marca vertical indica los votos a favor que exige la norma, calculados con los diputados hábiles de cada acta cuando la regla lo establece.",
    nota: "Las reglas, con su artículo y página, figuran en la tabla de firmas y votos al final de esta página.",
    filas: filasVoto, columnas: ["codigo", "fecha", "hora", "tipo_asunto", "a_favor", "en_contra", "abstencion", "votos_requeridos", "alcanza", "resultado_portal", "url_pdf"],
    fuente: I.C1?.fuente ?? b4.fuente, url: b4.url, corte: b4.fecha_corte
  })}
</div>`);
```

```js
const eventos = casos.flatMap((c) => c.recorrido.map((e, i) => ({
  caso: etiquetaCaso(c), fecha: aFecha(e.fecha), estado: e.estado_portal || "(sin estado)", detalle: e.detalle,
  resultado: i === c.recorrido.length - 1 ? c.resultado : null
})));
const porCamara = d3.rollups(casos, (v) => v.length, (d) => d.camara).map(([c, n]) => `${CAMARA[c]}: ${n}`).join("; ");
display(tarjeta({
  id: "B4-recorrido", nombre: "recorrido_interpelaciones", titulo: "Recorrido de cada interpelación y censura",
  subtitulo: `${casos.length} mociones (${porCamara || "ninguna"}).`,
  definicion: `${b4.definicion} Cada punto es un movimiento registrado en el portal; a la derecha, la situación al corte.`,
  grafico: casos.length ? resize((width) => lineaTiempo(eventos, {oscuro, ancho: width, casos: casos.map(etiquetaCaso),
    dominioX: [aFecha("2026-07-27"), aFecha(b4.fecha_corte)], ariaLabel: "Línea de tiempo de interpelaciones y censuras"})) : html`<p class="definicion">No hay mociones de interpelación o censura en el periodo.</p>`,
  nota: [...b4.notas, ...(casos.some((c) => c.camara === "S") ? [] : ["El Senado no registra mociones de interpelación ni de censura hasta el corte."])].join(" "),
  filas: casos.map((c) => ({codigo: c.codigo, camara: CAMARA[c.camara], tipo: c.tipo, fecha_presentacion: c.fecha_presentacion, bancada: NOMBRES[c.bancada_id] ?? "",
    n_firmantes: c.n_firmantes, n_retiros_firma: c.n_retiros_firma, firmas_minimas: c.firmas_minimas, resultado: c.resultado, votos_favor: c.votos_favor, votos_contra: c.votos_contra, abstenciones: c.abstenciones, url_portal: c.url_portal})),
  fuente: b4.fuente, url: b4.url, corte: b4.fecha_corte
}));
```

```js
const fichas = casos.map((c) => {
  const vs = votaciones[c.codigo] ?? [];
  const textoPortal = c.votos_favor != null
    ? `Votación registrada en el texto del portal: ${c.votos_favor} a favor, ${c.votos_contra} en contra, ${c.abstenciones} abstenciones.`
    : vs.length ? "" : "El portal no registra el conteo de votos en el texto de sus movimientos.";
  const otras = (u) => (u.lecturas ?? []).filter((x) => !x.adoptada).map((x) => `${x.requeridos} sobre ${x.lectura.split(" (")[0].toLowerCase()}`).join("; ");
  const umbralTexto = (u) => u ? html` <span class="umbral">Votos requeridos: ${u.requeridos} (${u.regla.split(".")[0].toLowerCase()}; ${u.base === "habiles" ? `${u.base_n} hábiles según el acta` : `número legal: ${u.base_n}`}; ${u.norma}). ${u.alcanza ? "Alcanzó" : "No alcanzó"} esa cifra.${u.resultado_portal ? ` El portal la registra como ${u.resultado_portal.toLowerCase()}.` : ""}${u.interpretacion ? ` La norma no precisa la base; con otras lecturas: ${otras(u)}.` : ""}</span>` : "";
  const votos = html`${textoPortal}${vs.length ? html`<br>Según las actas nominales del Pleno: ${vs.map((v, i) => html`${i ? "; " : ""}${fecha(v.fecha)} ${v.hora}, ${v.tipo_asunto.toLowerCase()}: ${v.a_favor} a favor, ${v.en_contra} en contra, ${v.abstencion} abstenciones (<a href=${v.url_pdf} target="_blank" rel="noopener">acta</a>).${umbralTexto(v.umbral)}`)} <a href="./votaciones">Detalle por bancada</a>.` : ""}`;
  return html`<div class="caso">
    <strong>${etiquetaCaso(c)}</strong> <span class="insignia">${c.resultado}</span><br>
    <span class="corte">${fecha(c.fecha_presentacion)} · ${c.n_firmantes} firmantes${c.n_retiros_firma ? ` y ${c.n_retiros_firma} ${c.n_retiros_firma === 1 ? "retiro" : "retiros"} de firma` : ""}${c.firmas_minimas ? ` (mínimo: ${c.firmas_minimas})` : ""} · ${NOMBRES[c.bancada_id] ?? "sin bancada"} · <a href=${c.url_portal} target="_blank" rel="noopener">Registro oficial</a></span>
    <details><summary>Sumilla, votaciones y movimientos (${c.recorrido.length})</summary>
      <p>${c.sumilla}</p>
      <p>${votos}</p>
      <ol>${c.recorrido.map((e) => html`<li><strong>${fecha(e.fecha)}</strong> · ${e.estado_portal || "(sin estado)"}${e.detalle && e.detalle !== c.sumilla ? html`<br><span class="corte">${e.detalle}</span>` : ""}</li>`)}</ol>
    </details>
  </div>`;
});
display(html`<section class="tarjeta">
  ${encabezadoTarjeta("Expediente de cada caso", {definicion: "Sumilla de la moción, votaciones con acta y movimientos registrados en el portal, en orden cronológico.", nota: b4.notas.join(" "), fuente: b4.fuente, corte: b4.fecha_corte, url: b4.url})}
  ${fichas}
  <div class="pie">${pieFuente({fuente: b4.fuente, corte: b4.fecha_corte, url: b4.url})}</div></section>`);
```

## Invitaciones a ministros y comisiones

```js
const partesInv = (c) => {
  const d = b6.resumen.find((x) => x.camara === c) ?? {invitaciones: 0, concurrio: 0};
  return [{nombre: "El ministro asistió", valor: d.concurrio, color: serie(oscuro)},
    {nombre: "Sin asistencia registrada", valor: d.invitaciones - d.concurrio, color: gris}];
};
const resumen5 = b5.resumen.map((d) => ({categoria: `${d.categoria} (${CAMARA[d.camara]})`, clave: `${d.camara}-${d.categoria}`,
  valor: d.mediana_dias_en_agenda ?? 0,
  etiqueta: d.en_agenda ? `${d.mediana_dias_en_agenda} días (${d.en_agenda} en agenda)` : "ninguna en agenda"}));
const partesCom = [
  {nombre: "Aprobadas", valor: aprobadasCom, color: serie(oscuro)},
  {nombre: "En la agenda del Pleno", valor: d3.sum(b5.resumen, (d) => d.en_agenda), color: CAT[1]},
  {nombre: "Otras etapas", valor: Math.max(0, comisiones - aprobadasCom - d3.sum(b5.resumen, (d) => d.en_agenda)), color: gris}
];
display(html`<div class="rejilla rejilla-2">
  ${tarjeta({
    id: "B6", nombre: "invitaciones_ministros", titulo: "Asistencia de los ministros invitados",
    subtitulo: html`El portal registra la asistencia del ministro en <strong>${entero(concurrio)} de ${entero(invit)}</strong>.`,
    grafico: html`<p class="definicion"><strong>Cámara de Diputados</strong></p>${segmentada(partesInv("D"), {unidad: "invitaciones", ariaLabel: "Invitaciones de Diputados"})}
      <p class="definicion" style="margin-top:0.6rem"><strong>Senado</strong></p>${segmentada(partesInv("S"), {unidad: "invitaciones", ariaLabel: "Invitaciones del Senado"})}`,
    definicion: b6.definicion, nota: b6.notas.join(" "),
    filas: [...b6.datos].sort((a, b) => d3.descending(a.fecha_presentacion, b.fecha_presentacion)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
    columnas: ["codigo", "camara", "fecha_presentacion", "sumilla", "bancada", "etapa", "concurrio", "fecha_concurrencia", "url_portal"],
    fuente: b6.fuente, url: b6.url, corte: b6.fecha_corte
  })}
  ${tarjeta({
    id: "B5", nombre: "comisiones", titulo: "Comisiones de investigación y especiales",
    subtitulo: html`<strong>${entero(aprobadasCom)} de ${entero(comisiones)}</strong> pedidos fueron aprobados. Las barras dan la mediana de días en la agenda del Pleno.`,
    grafico: html`${segmentada(partesCom, {unidad: "mociones", ariaLabel: "Pedidos de comisión por situación"})}
      ${resize((width) => barrasH(resumen5, {oscuro, ancho: width, ariaLabel: "Mediana de días en agenda de comisiones"}))}`,
    definicion: b5.definicion,
    nota: b5.resumen.map((d) => `${d.categoria}, ${CAMARA[d.camara]}: ${d.mociones} mociones, ${d.en_agenda} en agenda, ${d.aprobadas} aprobadas.`).join(" "),
    filas: [...b5.datos].sort((a, b) => d3.descending(a.dias_en_agenda ?? -1, b.dias_en_agenda ?? -1)).map((d) => ({...d, camara: CAMARA[d.camara], bancada: NOMBRES[d.bancada_id] ?? ""})),
    columnas: ["codigo", "camara", "categoria", "fecha_presentacion", "sumilla", "bancada", "etapa", "estado", "dias_en_agenda", "url_portal"],
    fuente: b5.fuente, url: b5.url, corte: b5.fecha_corte
  })}
</div>`);
```

## Firmas y votos que exige la norma

```js
const U = base.umbrales;
const contraste = I.C1?.resumen?.contraste_umbrales ?? {};
const comprobacion = (u) => {
  if (u.momento === "Presentación" || u.momento === "Sesión") return "No aplica";
  const c = contraste[u.clave];
  if (!c) return "Sin votaciones con acta al corte";
  if (!c.con_resultado) return `${c.votaciones} con acta, sin resultado en el portal`;
  return `${c.coherentes} de ${c.con_resultado} coinciden con el resultado del portal`;
};
const conLectura = U ? U.datos.filter((u) => u.interpretacion) : [];
const nota = (u) => conLectura.indexOf(u) + 1;
const nbsp = (t) => t.replace(/(\d) %/g, "$1 %");  // que el % no quede solo al cortar la línea
const COLS_U = ["caso", "momento", "regla", "norma", "pagina_pdf", "requeridos_con_todos", "interpretacion", "url"];
const abrirLectura = (n) => {
  const d = document.querySelector("#lecturas");
  if (!d) return;
  d.open = true;
  d.querySelector(`#lectura-${n}`)?.scrollIntoView({behavior: "smooth", block: "center"});
};
const botonLectura = (n) => {
  const b = html`<button type="button" class="interpretacion">Lectura del tablero (nota ${n})</button>`;
  b.onclick = () => abrirLectura(n);
  return b;
};
if (U) display(html`<section id="umbrales" class="tarjeta">
  ${encabezadoTarjeta("Reglas de la Cámara de Diputados", {
    definicion: "Firmas para presentar cada moción y votos para admitirla o aprobarla. La columna «Con los 130 hábiles» da la cifra que resulta si ningún diputado tiene licencia ni está suspendido; en cada votación se usa el número de hábiles de su propia acta.",
    nota: "«Comprobación» contrasta cada regla con las votaciones reales: si los votos a favor alcanzaron la cifra, el portal de mociones debe registrar la moción como admitida o aprobada ese día; si no la alcanzaron, como no admitida o no aprobada. Las reglas de presentación (firmas) y de sesión (quórum) no se contrastan con votaciones; el número de firmantes de cada interpelación y censura figura en su expediente.",
    fuente: U.fuente})}
  <p class="mensaje">Constitución (arts. 131 y 132, según la Ley 31988) y Reglamento de la Cámara de Diputados, con artículo y página.</p>
  <div class="tabla-umbrales"><table>
    <thead><tr><th>Caso</th><th>Momento</th><th>Regla</th><th>Norma</th><th>Con los 130 hábiles</th><th>Comprobación</th></tr></thead>
    <tbody>${U.datos.map((u) => html`<tr><td>${u.caso}</td><td>${u.momento}</td><td>${nbsp(u.regla)}${u.interpretacion ? html` ${botonLectura(nota(u))}` : ""}</td>
      <td><a href=${`${u.url}#page=${u.pagina_pdf}`} target="_blank" rel="noopener">${u.norma}, pág. ${u.pagina_pdf}</a></td>
      <td>${u.requeridos_con_todos ?? "No se calcula"}</td><td>${comprobacion(u)}</td></tr>`)}</tbody>
  </table></div>
  ${conLectura.length ? html`<details id="lecturas"><summary>Lecturas adoptadas cuando la norma no precisa la base (${conLectura.length})</summary>
    <ol class="lecturas">${conLectura.map((u) => html`<li id=${`lectura-${nota(u)}`}><strong>${u.caso}, ${u.momento.toLowerCase()}.</strong> ${nbsp(u.interpretacion)}</li>`)}</ol></details>` : ""}
  <div class="pie"><p>Fuente: <a href="https://www.leyes.congreso.gob.pe/Documentos/2021_2026/ADLP/Texto_Consolidado/31988-TXM.pdf" target="_blank" rel="noopener">Constitución (Ley 31988)</a> · <a href=${U.datos[0].url} target="_blank" rel="noopener">Reglamento de la Cámara de Diputados</a></p>
    <div class="acciones">${botonExportar(U.datos, "firmas_y_votos_requeridos", COLS_U)}</div></div>
</section>`);
```
