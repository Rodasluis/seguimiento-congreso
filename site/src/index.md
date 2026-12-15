---
title: Inicio
toc: false
---

```js
import {pieFuente} from "./components/tarjeta.js";
import {entero, pct, fechaHora, fechaHoraCorta} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
const T = FileAttachment("data/textos.json").json();
const libros = FileAttachment("descargas/indice.json").json();
```

```js
const {resumen, indicadores: I, inicio} = base;
const R = resumen.camaras;
const corte = resumen.fecha_corte_propuestas;
const corteM = resumen.fecha_corte_mociones;
const dia = I.D1?.portada?.dia;
// Propuestas del Congreso total por etapa, y grupos del embudo (Diputados, Senado propias, remitidas…).
const etapaP = new Map(I.A2.datos.filter((d) => d.grupo === "T").map((d) => [d.etapa, d.propuestas]));
const totalGrupo = (g) => I.A2.datos.find((d) => d.grupo === g)?.total ?? 0;
const a1 = Object.fromEntries(I.A1.datos.map((d) => [d.camara, d]));
// Mociones de ambas cámaras por etapa y por categoría.
const etapaM = new Map(I.B2.datos.filter((d) => d.camara === "T" && d.grupo === "Todas").map((d) => [d.etapa, d.mociones]));
const catM = d3.rollup(I.B2.por_categoria, (v) => d3.sum(v, (d) => d.mociones), (d) => d.categoria);
const U = Object.fromEntries((base.umbrales?.datos ?? []).map((u) => [u.clave, u]));
// Normas: texto consolidado de la Ley 31988 (artículos de la Constitución que modificó) y Reglamento de la Cámara de Diputados.
const LEY = "https://www.leyes.congreso.gob.pe/Documentos/2021_2026/ADLP/Texto_Consolidado/31988-TXM.pdf";
const REGL = U.quorum?.url ?? "https://www.congreso.gob.pe/wp-content/uploads/2026/07/Reglamento-de-la-Camara-de-Diputados.pdf";
const cons = (texto, pag) => html`<a href=${`${LEY}#page=${pag}`} target="_blank" rel="noopener">${texto}</a>`;
const regl = (texto, pag) => html`<a href=${`${REGL}#page=${pag}`} target="_blank" rel="noopener">${texto}</a>`;
// Un paso de la ruta: cuántos registros están hoy en esa etapa, nombre, una frase y la norma.
const paso = (n, nombre, texto, cita, destino) => html`<li>
  ${n == null ? html`<span class="conteo vacio" aria-hidden="true">—</span>` : html`<a class="conteo" href=${destino} title="Registros en esta etapa al corte">${entero(n)}</a>`}
  <h4>${nombre}</h4><p>${texto}</p><p class="cita">${cita}</p></li>`;
```

```js
const sp = inicio?.senado_propias;
display(html`<header class="portada">
  <span class="corte" title=${fechaHora(corte)}>Corte: ${fechaHoraCorta(corte)}${dia ? ` · día ${dia} del periodo` : ""}</span>
  <h1>Congreso de la República 2026-2031</h1>
  <p class="entrada">Seguimiento independiente de las propuestas legislativas, las mociones y el control político del Congreso bicameral, con los registros públicos de ambas cámaras.</p>
</header>
<div class="camaras" id="camaras">
  <section class="camara">
    <h3>Cámara de Diputados</h3>
    <p class="escanos">130<small>diputados</small></p>
    <p>Inicia el trámite de las leyes y ejerce el control político.</p>
    <p class="registros"><strong>${entero(R.D.propuestas_presentadas)}</strong> propuestas · <strong>${entero(R.D.mociones_presentadas)}</strong> mociones</p>
  </section>
  <section class="camara">
    <h3>Senado</h3>
    <p class="escanos">60<small>senadores</small></p>
    <p>Revisa lo que aprueba la Cámara de Diputados: lo aprueba, lo modifica o lo rechaza.</p>
    <p class="registros"><strong>${entero(totalGrupo("S-remitidas"))}</strong> recibidas de Diputados${sp ? html` · <strong>${entero(sp.total)}</strong> propias` : ""} · <strong>${entero(R.S.mociones_presentadas)}</strong> mociones</p>
  </section>
  <section class="camara">
    <h3>Congreso en sesión conjunta</h3>
    <p class="escanos">190<small>escaños en total</small></p>
    <p>Ambas cámaras reunidas, con un registro de propuestas propio.</p>
    <p class="registros"><strong>${entero(a1.C?.presentadas ?? totalGrupo("C"))}</strong> propuestas</p>
  </section>
</div>
<p class="cita">Bicameral desde el 27 de julio de 2026 (${cons("Constitución, arts. 90, 102-A y 102-B, según la Ley 31988", 5)}). Cifras: SPLEY y portal de mociones, al corte.
  <a href="./congresistas">Diputados y senadores</a> · <a href="./comparacion">Comparación con 2021-2026</a></p>`);
```

```js
const tot = a1.T;
// Publicadas: un solo criterio en todo el tablero (indicador A6), con su reparto por tipo de norma.
const nLeyes = I.A6.datos.filter((d) => d.tipo !== "Resolución legislativa").length;
const nResol = I.A6.datos.length - nLeyes;
display(html`<section class="tarjeta guia" id="propuestas">
  <div class="tarjeta-cab"><h2>Ruta de una propuesta legislativa</h2><a class="ir" href="./propuestas">Ver propuestas</a></div>
  <p>Proyecto de ley o de resolución legislativa. Se presentaron <strong>${entero(tot.presentadas)}</strong>: ${pct(tot.de_parlamentarios / tot.presentadas)} de diputados y senadores, ${pct(tot.de_ejecutivo / tot.presentadas)} del Poder Ejecutivo y ${pct(tot.de_otras / tot.presentadas)} de otras instituciones. Cada paso indica cuántas están hoy en esa etapa.</p>
  <ol class="ruta" aria-label="Trámite de una propuesta legislativa">
    ${paso(etapaP.get(1), "Presentación", "Se registra y recibe un número.", regl("Reglamento, arts. 111-112", 78), "./propuestas")}
    ${paso(etapaP.get(2), "Comisión", "Tiene hasta 60 días hábiles para dictaminar.", regl("Reglamento, arts. 113-114", 79), "./propuestas")}
    ${paso(etapaP.get(3), "Dictamen y Pleno", "El dictamen se debate y se vota.", html`${regl("Reglamento, art. 104", 72)}; ${cons("Constitución, art. 105", 9)}`, "./propuestas")}
    ${paso(etapaP.get(4), "Aprobación", "Lo aprobado por Diputados pasa a revisión del Senado.", cons("Constitución, arts. 105 y 102-A", 9), "./propuestas")}
    ${paso(null, "Promulgación", "El presidente de la República tiene 15 días.", cons("Constitución, art. 108", 10))}
    ${paso(etapaP.get(5), "Publicación", `En El Peruano: ${nLeyes === 1 ? "1 ley" : `${entero(nLeyes)} leyes`} y ${nResol === 1 ? "1 resolución legislativa" : `${entero(nResol)} resoluciones legislativas`}.`, cons("Constitución, art. 108", 10), "./propuestas")}
  </ol>
  <p class="fuera">Fuera de la ruta: <strong>${entero(etapaP.get(6))}</strong> archivadas o retiradas · <strong>${entero(R.T.reingresos)}</strong> retoman proyectos de 2021-2026.</p>
  <div class="pie">${pieFuente({fuente: I.A1.fuente, corte, url: I.A1.url})}</div>
</section>`);
```

```js
const totalM = R.T.mociones_presentadas;
const TIPOS = [
  ["Saludo", "Saludo", "Felicitan o reconocen a personas, instituciones o localidades; las resuelve la Junta de Portavoces, sin debate en el Pleno (Reglamento, art. 100)."],
  ["Declaración de interés nacional o necesidad pública", "Interés nacional o necesidad pública", "Piden que el Pleno se pronuncie sobre un asunto de interés nacional o declare de necesidad pública una obra o actividad (Reglamento, art. 99)."],
  ["Invitación a ministros", "Invitación a ministros", "Piden que un ministro acuda a informar ante el Pleno o una comisión (Reglamento, art. 99)."],
  ["Interpelación o censura", "Interpelación o censura", "La interpelación obliga a los ministros a responder ante la Cámara; la censura hace efectiva su responsabilidad política (Constitución, arts. 131 y 132)."],
  ["Comisión de investigación", "Comisión de investigación", "Piden crear una comisión que investigue un asunto de interés público (Constitución, art. 97)."],
  ["Comisión especial", "Comisión especial", "Piden crear una comisión con un encargo determinado (Reglamento, art. 99)."]
];
const leidas = etapaM.get("Leída") ?? 0, enAgenda = etapaM.get("En agenda") ?? 0;
display(html`<section class="tarjeta guia" id="mociones">
  <div class="tarjeta-cab"><h2>Ruta de una moción</h2><a class="ir" href="./mociones">Ver mociones</a></div>
  <p>Pedido para que el Pleno adopte un acuerdo; no crea normas. Se presentaron <strong>${entero(totalM)}</strong> y el <strong>${pct(R.T.proporcion_saludos)}</strong> son saludos.</p>
  <div class="tipos" role="list" aria-label="Mociones por tipo">${TIPOS.map(([clave, nombre, texto]) => html`<span role="listitem" title=${texto}>${nombre} <b>${entero(catM.get(clave) ?? 0)}</b></span>`)}</div>
  <ol class="ruta" aria-label="Trámite de una moción">
    ${paso(etapaM.get("Presentada") ?? 0, "Presentación", "Con las firmas que exige cada tipo.", regl("Reglamento, art. 99", 68), "./mociones")}
    ${paso(etapaM.get("Tramitada") ?? 0, "Junta de Portavoces", "Fija la agenda del Pleno y resuelve los saludos.", regl("Reglamento, arts. 33 y 100", 23), "./mociones")}
    ${paso(leidas + enAgenda, "Cuenta y agenda", `${entero(leidas)} leídas en el Pleno y ${entero(enAgenda)} en su agenda.`, regl("Reglamento, art. 33 b)", 23), "./mociones")}
    ${paso(null, "Admisión a debate", "El Pleno vota si la debate.", regl("Reglamento, art. 100", 69))}
    ${paso(etapaM.get("Aprobada") ?? 0, "Votación", "Se debate y se vota el acuerdo.", regl("Reglamento, art. 100", 69), "./mociones")}
  </ol>
  <p class="fuera">Fuera de la ruta: <strong>${entero(etapaM.get("Archivada") ?? 0)}</strong> archivadas · <strong>${entero(etapaM.get("Retirada") ?? 0)}</strong> retiradas.</p>
  <div class="pie">${pieFuente({fuente: I.B1.fuente, corte: corteM, url: I.B1.url})}</div>
</section>`);
```

```js
const b4 = I.B4, b5 = I.B5, b6 = I.B6, c1 = I.C1;
const admitidas = b4.datos.filter((c) => /^Admitida/.test(c.resultado)).length;
const invit = d3.sum(b6.resumen, (d) => d.invitaciones);
const pedidosCom = d3.sum(b5.resumen, (d) => d.mociones);
const normaCorta = (u) => u.norma.split("; ").at(-1).replace("Reglamento de la Cámara de Diputados,", "Reglamento,").replace(" (Ley 31988)", "");
const regla = (clave, texto) => {
  const u = U[clave];
  if (!u) return "";
  return html`<div class="regla"><span class="regla-n">${u.requeridos_con_todos ?? "—"}</span><span>${texto}${u.interpretacion ? "*" : ""}
    <a href=${`${u.url}#page=${u.pagina_pdf}`} target="_blank" rel="noopener">${normaCorta(u)}, p. ${u.pagina_pdf}</a></span></div>`;
};
display(html`<section class="tarjeta guia" id="control">
  <div class="tarjeta-cab"><h2>Control político</h2><div class="irs"><a class="ir" href="./control-politico">Ver control político</a><a class="ir" href="./votaciones">Ver votaciones</a></div></div>
  <p>La Cámara de Diputados interpela y censura a los ministros y crea comisiones de investigación. Cada paso exige un mínimo de firmas o de votos.</p>
  <div class="reglas">
    <div><h4>Interpelación</h4>${regla("interpelacion_firmas", "firmas para presentarla")}${regla("interpelacion_admision", "votos para admitirla")}</div>
    <div><h4>Censura a ministros</h4>${regla("censura_firmas", "firmas para presentarla")}${regla("censura_aprobacion", "votos para aprobarla")}</div>
    <div><h4>Comisión de investigación</h4>${regla("comision_investigacion_admision", "votos para admitirla")}${regla("comision_investigacion_aprobacion", "votos para aprobarla")}</div>
    <div><h4>Demás mociones</h4>${regla("mocion_orden_dia_admision", "votos para admitirla")}${regla("quorum", "diputados para sesionar")}</div>
  </div>
  <p class="cita">Con los 130 diputados hábiles; cada votación usa los hábiles de su acta. * La norma no precisa la base del cálculo: <a href="./control-politico#umbrales">lectura adoptada y tabla completa</a>.</p>
  <p class="fuera"><strong>${entero(b4.datos.length)}</strong> interpelaciones o censuras (${entero(admitidas)} admitidas) · <strong>${entero(invit)}</strong> invitaciones a ministros · <strong>${entero(pedidosCom)}</strong> pedidos de comisión${c1?.resumen ? html` · <strong>${entero(c1.resumen.votaciones)}</strong> votaciones con acta` : ""}</p>
  <div class="pie">${pieFuente({fuente: b4.fuente, corte: b4.fecha_corte, url: b4.url})}</div>
</section>`);
```

```js
const docs = T.documentos ?? [];
const nMoc = docs.filter((d) => d.tipo === "mocion").length, nLey = docs.filter((d) => d.tipo === "ley").length;
const porMetodo = Object.fromEntries((T.calidad ?? []).map((d) => [d.metodo, d.documentos]));
const conOcr = (porMetodo.ocr ?? 0) + (porMetodo.mixto ?? 0);
const peso = (archivo) => {
  const b = libros.find((d) => d.archivo === archivo)?.bytes;
  return b == null ? "" : b >= 1048576 ? ` · ${(b / 1048576).toFixed(1)} MB` : ` · ${Math.round(b / 1024)} KB`;
};
const descarga = html`<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v8M4.8 7.6 8 10.8l3.2-3.2M3 13.2h10"/></svg>`;
const base_ = (archivo, nombre) => html`<a class="boton" href=${`./descargas/${archivo}`} download>${descarga.cloneNode(true)}${nombre}${peso(archivo)}</a>`;
display(html`<section class="tarjeta guia" id="metodologia">
  <div class="tarjeta-cab"><h2>Cómo se elaboró este tablero</h2></div>
  <p>Datos públicos del Congreso, conservados sin modificar y procesados con código abierto. Cada cifra indica su fuente y su fecha de corte.</p>
  <div class="acordeon">
    <details><summary>Fuentes y fecha de corte</summary><div class="cuerpo">
      <dl>
        <dt>Propuestas</dt><dd>${I.A1.fuente}. <a href=${I.A1.url} target="_blank" rel="noopener">Portal</a></dd>
        <dt>Mociones</dt><dd>${I.B1.fuente}. <a href=${I.B1.url} target="_blank" rel="noopener">Portal</a></dd>
        <dt>Leyes</dt><dd>Archivo Digital de la Legislación del Perú (ADLP): número de ley y texto publicado en El Peruano. <a href="https://www.leyes.congreso.gob.pe/" target="_blank" rel="noopener">Portal</a></dd>
        <dt>Votaciones</dt><dd>Actas de asistencia y votación del Pleno adjuntas a las mociones en el portal de mociones.</dd>
      </dl>
      <p>La descarga es semanal, con un máximo de cuatro conexiones simultáneas. La fecha de corte es el momento de la descarga: los portales cambian durante el día.</p>
    </div></details>
    <details><summary>Tratamiento de los datos</summary><div class="cuerpo">
      <p>Los estados y tipos, que cambian de nombre entre cámaras, se agrupan con catálogos versionados; cada cifra se reproduce con un solo comando.</p>
      <p>El texto de ${entero(nMoc)} mociones (todas salvo los saludos) y de ${entero(nLey)} leyes se extrajo de los PDF oficiales: ${entero(porMetodo.texto ?? 0)} de su capa de texto y ${entero(conOcr)} con reconocimiento óptico de caracteres (OCR), que puede confundir letras. Se busca desde los filtros de Propuestas y Mociones.</p>
      <p>Las actas de votación se leen fila por fila y solo se usan las que cuadran con sus totales impresos.</p>
    </div></details>
    <details><summary>Términos</summary><div class="cuerpo">
      <dl>
        <dt>Congreso total</dt><dd>Diputados, Senado y sesión conjunta, sin contar dos veces lo que una cámara remite a la otra.</dd>
        <dt>Etapa</dt><dd>Agrupación del estado que registra el portal al corte: una fotografía, no un historial.</dd>
        <dt>Bancada</dt><dd>La que el portal asigna a cada propuesta o moción; puede diferir de la del primer firmante.</dd>
        <dt>Por escaño</dt><dd>Cifra dividida entre los escaños legales: 130 en 2021-2026 y 190 en el Congreso actual. «Congresistas» se usa solo para el periodo anterior.</dd>
        <dt>Hábiles</dt><dd>Número legal de diputados menos los que tienen licencia o están suspendidos según el acta de cada sesión.</dd>
      </dl>
    </div></details>
    <details><summary>Limitaciones</summary><div class="cuerpo">
      <ul>
        <li>El sistema no enlaza el registro de Diputados con el que abre el Senado al recibir lo aprobado: en el Congreso total esas propuestas quedan en la etapa 4.</li>
        <li>Las votaciones cubren solo las actas adjuntas a una moción; el registro completo del Pleno no fue accesible de forma automatizada.</li>
        <li>El resultado de las mociones se lee del texto libre de sus movimientos; cuando no se puede leer, queda vacío.</li>
        <li>Los textos de las propuestas no se descargan: el portal exige una verificación anti-robots que el proyecto no elude.</li>
        <li>El Congreso 2021-2026 era unicameral: la comparación usa el Congreso total, el mismo día del periodo y valores por escaño.</li>
      </ul>
    </div></details>
    <details><summary>Neutralidad, cita y licencias</summary><div class="cuerpo">
      <p>El tablero describe y no califica: la cantidad de propuestas o mociones no mide su calidad ni su importancia, y los ordenamientos son alfabéticos o siguen el catálogo de bancadas.</p>
      <blockquote><em>Tablero del Congreso bicameral 2026-2031.</em> Datos del Congreso de la República (SPLEY, SMOCIONES y Archivo Digital de la Legislación), corte del [fecha de la cifra citada]. https://rodasluis.github.io/seguimiento-congreso/</blockquote>
      <p>Código bajo licencia MIT; datos derivados bajo CC BY 4.0. Los datos de origen pertenecen al Congreso de la República.</p>
    </div></details>
  </div>
  <div class="bases" aria-label="Bases de datos en Excel">
    ${base_("propuestas-legislativas-2026-2031.xlsx", "Propuestas (Excel)")}
    ${base_("mociones-2026-2031.xlsx", "Mociones y votaciones (Excel)")}
    ${base_("comparacion-2021-2026.xlsx", "Comparación 2021-2026 (Excel)")}
  </div>
</section>`);
```
