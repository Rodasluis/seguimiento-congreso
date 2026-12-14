---
title: Inicio
toc: false
---

```js
import {cabecera} from "./components/tarjeta.js";
import {entero, pct, fecha, fechaHora} from "./components/formato.js";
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
const fuenteP = I.A1.fuente, fuenteM = I.B1.fuente;
```

```js
display(cabecera({
  titulo: "Congreso de la República 2026-2031",
  texto: "Seguimiento independiente de la actividad legislativa y de control político del Congreso bicameral, elaborado con los registros públicos de la Cámara de Diputados y del Senado. Esta página explica qué son las propuestas legislativas y las mociones, qué trámite siguen y cómo se construyen las cifras; cada sección remite a la pestaña donde están sus datos.",
  corte
}));
```

<h2 id="camaras">Un Congreso con dos cámaras</h2>

```js
const sp = inicio?.senado_propias;
const tipoSp = sp?.por_tipo?.length === 1 ? `todas de ${sp.por_tipo[0].tipo.toLowerCase()}` : sp?.por_tipo?.map((t) => `${t.n} de ${t.tipo.toLowerCase()}`).join(", ");
display(html`<div class="guia">
  <p>La Ley 31988 reformó la Constitución en 2024 y restableció la bicameralidad. Desde el 27 de julio de 2026${dia ? ` (el corte corresponde al día ${dia} del periodo)` : ""}, el Congreso está formado por la Cámara de Diputados y el Senado, cuyos integrantes se eligen por cinco años. La presidencia del Congreso se alterna entre los presidentes de ambas cámaras y, durante el receso, funciona la Comisión Permanente <span class="cita">(${cons("Constitución, art. 90", 5)})</span>.</p>
  <div class="camaras">
    <section class="camara">
      <h3>Cámara de Diputados</h3>
      <p class="escanos">130<small>diputados</small></p>
      <p>Inicia el procedimiento legislativo: aprueba las propuestas que luego revisa el Senado. Es también la cámara del control político: interpela y censura a los ministros, otorga o rehúsa la confianza y conforma comisiones investigadoras.</p>
      <p><strong>${entero(R.D.propuestas_presentadas)}</strong> propuestas y <strong>${entero(R.D.mociones_presentadas)}</strong> mociones registradas al corte.</p>
      <p class="cita">${cons("Constitución, arts. 90 y 102-B", 18)}</p>
    </section>
    <section class="camara">
      <h3>Senado</h3>
      <p class="escanos">60<small>senadores</small></p>
      <p>Aprueba, modifica o rechaza las propuestas que le remite la Cámara de Diputados. Además elige al defensor del pueblo y a los magistrados del Tribunal Constitucional, autoriza los viajes del presidente de la República y el ingreso de tropas extranjeras, y controla los decretos legislativos, los decretos de urgencia y los tratados.</p>
      <p><strong>${entero(totalGrupo("S-remitidas"))}</strong> propuestas recibidas de Diputados${sp ? html`, <strong>${entero(sp.total)}</strong> propias (${tipoSp})` : ""} y <strong>${entero(R.S.mociones_presentadas)}</strong> mociones al corte.</p>
      <p class="cita">${cons("Constitución, arts. 90 y 102-A", 17)}</p>
    </section>
    <section class="camara">
      <h3>Congreso en sesión conjunta</h3>
      <p class="escanos">190<small>escaños en total</small></p>
      <p>Ambas cámaras reunidas. En el sistema de propuestas figura como un registro aparte, con las iniciativas que se tramitan ante el Congreso en su conjunto.</p>
      <p><strong>${entero(a1.C?.presentadas ?? totalGrupo("C"))}</strong> propuestas registradas al corte.</p>
      <p class="cita">${cons("Constitución, art. 90", 5)}</p>
    </section>
  </div>
  <div class="irs"><a class="ir" href="./congresistas">Fichas de diputados y senadores</a><a class="ir" href="./comparacion">Comparación con el Congreso 2021-2026</a></div>
  <p class="cita">Cifras: ${fuenteP} y ${fuenteM}. Corte: ${fechaHora(corte)}.</p>
</div>`);
```

<h2 id="propuestas">Propuestas legislativas: de la presentación a la ley</h2>

```js
const tot = a1.T;
display(html`<div class="guia guia-texto">
  <p>Una propuesta legislativa es un proyecto de ley o de resolución legislativa. Tienen iniciativa el presidente de la República y los diputados —en la Cámara, por medio de su grupo parlamentario y con el respaldo de al menos cinco de sus integrantes— y, en las materias que les son propias, otras instituciones públicas y los ciudadanos <span class="cita">(${cons("Constitución, art. 107", 10)}; ${regl("Reglamento de la Cámara de Diputados, art. 107", 74)})</span>.</p>
  <p>Desde la instalación se registraron <strong>${entero(tot.presentadas)}</strong> propuestas en el Congreso total: ${pct(tot.de_parlamentarios / tot.presentadas)} de diputados y senadores, ${pct(tot.de_ejecutivo / tot.presentadas)} del Poder Ejecutivo y ${pct(tot.de_otras / tot.presentadas)} de otras instituciones. <strong>${entero(R.T.reingresos)}</strong> retoman proyectos del Congreso 2021-2026. El trámite ordinario de una ley sigue estos pasos; el número de cada paso indica cuántas propuestas están hoy en esa etapa.</p>
</div>`);
```

```js
const conteo = (n, texto) => html`<a class="conteo" href="./propuestas">${entero(n)} ${texto}</a>`;
display(html`<ol class="ruta" aria-label="Trámite de una propuesta legislativa">
  <li><h4>Presentación</h4>
    <p>Se registra en la mesa de partes y se publica en el sistema de proposiciones legislativas con un número propio. El autor puede retirarla mientras no tenga dictamen.</p>
    ${conteo(etapaP.get(1), "recién presentadas")}
    <p class="cita">${regl("Reglamento, arts. 111 y 112", 78)}</p></li>
  <li><h4>Comisión</h4>
    <p>Se deriva a una o dos comisiones, según la materia. Cada comisión tiene hasta sesenta días hábiles para dictaminar y puede rechazarla de plano o archivarla.</p>
    ${conteo(etapaP.get(2), "en comisión")}
    <p class="cita">${regl("Reglamento, arts. 113 y 114", 79)}</p></li>
  <li><h4>Dictamen y Pleno</h4>
    <p>El dictamen se publica siete días en el portal de la Cámara y pasa al Pleno para su debate. Ninguna ley se aprueba sin dictamen, salvo las excepciones que fija el reglamento.</p>
    ${conteo(etapaP.get(3), "con dictamen o en el Pleno")}
    <p class="cita">${regl("Reglamento, art. 104", 72)}; ${cons("Constitución, art. 105", 9)}</p></li>
  <li><h4>Revisión en el Senado</h4>
    <p>Lo que aprueba la Cámara de Diputados pasa al Senado, que lo aprueba o lo modifica; si lo rechaza, se archiva. Vencido su plazo de revisión, se envía la autógrafa aprobada por Diputados.</p>
    ${conteo(etapaP.get(4), "aprobadas por una cámara")}
    <p class="cita">${cons("Constitución, arts. 105 y 102-A", 9)}</p></li>
  <li><h4>Promulgación</h4>
    <p>La autógrafa va al presidente de la República, que tiene quince días para promulgarla u observarla. Si no la promulga, lo hace el presidente del Congreso; una ley observada se reconsidera con más de la mitad del número legal de cada cámara.</p>
    <p class="cita">${cons("Constitución, art. 108", 10)}</p></li>
  <li><h4>Publicación</h4>
    <p>La ley se publica con su número en el diario oficial El Peruano. Las resoluciones legislativas siguen el mismo camino, sin la revisión del Senado cuando son propias de una cámara.</p>
    ${conteo(R.T.propuestas_publicadas, "publicadas")}
    <p class="cita">${cons("Constitución, art. 108", 10)}</p></li>
</ol>
<p class="salidas"><strong>Salidas del procedimiento.</strong> El autor puede retirar la propuesta antes del dictamen, la comisión puede rechazarla de plano o archivarla y cualquiera de las cámaras puede rechazarla. Hoy hay <strong>${entero(etapaP.get(6))}</strong> propuestas archivadas o retiradas. <span class="cita">(${regl("Reglamento, arts. 111 y 114", 78)}; ${cons("Constitución, art. 105", 9)})</span></p>
<div class="irs"><a class="ir" href="./propuestas">Ver las propuestas: etapas, bancadas, autoría y leyes publicadas</a></div>
<p class="cita">Cifras del Congreso total (Diputados, Senado y sesión conjunta, sin contar dos veces las propuestas remitidas entre cámaras). Fuente: ${fuenteP}. Corte: ${fechaHora(corte)}. <a href=${I.A1.url} target="_blank" rel="noopener">Registro oficial</a></p>`);
```

<h2 id="mociones">Mociones: los acuerdos que se piden al Pleno</h2>

```js
const totalM = R.T.mociones_presentadas;
const TIPOS = [
  ["Saludo", "Felicitan o reconocen a personas, instituciones o localidades. Se tramitan directamente ante la Junta de Portavoces, sin debate en el Pleno.", regl("Reglamento, art. 100", 69)],
  ["Declaración de interés nacional o necesidad pública", "Piden que el Pleno se pronuncie sobre un asunto de interés nacional o declare de necesidad pública una obra o actividad.", regl("Reglamento, art. 99 f) y h)", 68)],
  ["Invitación a ministros", "Piden que el Consejo de Ministros o un ministro acuda a informar ante el Pleno o una comisión.", regl("Reglamento, art. 99 c)", 68)],
  ["Interpelación o censura", "La interpelación obliga a los ministros a responder ante la Cámara las preguntas que esta les formula por escrito; la censura hace efectiva su responsabilidad política.", cons("Constitución, arts. 131 y 132", 11)],
  ["Comisión de investigación", "Piden crear una comisión que investigue un asunto de interés público; comparecer ante ella es obligatorio.", cons("Constitución, art. 97", 7)],
  ["Comisión especial", "Piden crear una comisión con un encargo determinado, propuesta a través de los grupos parlamentarios.", regl("Reglamento, art. 99 b)", 68)]
];
display(html`<div class="guia guia-texto">
  <p>Las mociones de orden del día son las propuestas con las que los diputados piden al Pleno que adopte un acuerdo sobre asuntos importantes para el país o sobre sus relaciones con el Gobierno <span class="cita">(${regl("Reglamento de la Cámara de Diputados, art. 99", 68)})</span>. No crean normas: sirven para pronunciarse, invitar o interpelar a los ministros, censurarlos o crear comisiones. El Senado las tramita según su propio reglamento; el tablero agrupa las de ambas cámaras en las mismas categorías.</p>
  <p>Hasta el corte se presentaron <strong>${entero(totalM)}</strong> mociones, y el <strong>${pct(R.T.proporcion_saludos)}</strong> son saludos.</p>
</div>
<div class="tipos">${TIPOS.map(([nombre, texto, cita]) => html`<div><strong>${nombre} · <span class="n">${entero(catM.get(nombre) ?? 0)}</span></strong>${texto} <span class="cita">(${cita})</span></div>`)}</div>`);
```

```js
const conteoM = (n, texto) => html`<a class="conteo" href="./mociones">${entero(n ?? 0)} ${texto}</a>`;
display(html`<ol class="ruta" aria-label="Trámite de una moción">
  <li><h4>Presentación</h4>
    <p>Se presenta en la mesa de partes con las firmas que exige cada tipo y se publica en el portal de mociones.</p>
    ${conteoM(etapaM.get("Presentada"), "sin trámite aún")}
    <p class="cita">${regl("Reglamento, art. 99", 68)}</p></li>
  <li><h4>Junta de Portavoces</h4>
    <p>La integran la Mesa Directiva y un portavoz por grupo parlamentario, con voto proporcional a su tamaño. Aprueba la agenda del Pleno y resuelve directamente los saludos.</p>
    ${conteoM(etapaM.get("Tramitada"), "tramitadas")}
    <p class="cita">${regl("Reglamento, arts. 33 y 100", 23)}</p></li>
  <li><h4>Cuenta y agenda</h4>
    <p>Se da cuenta de la moción en el Pleno y pasa a su agenda, que se comunica a los diputados veinticuatro horas antes de la sesión.</p>
    ${conteoM(etapaM.get("Leída"), "leídas")} ${conteoM(etapaM.get("En agenda"), "en agenda")}
    <p class="cita">${regl("Reglamento, art. 33 b)", 23)}</p></li>
  <li><h4>Admisión a debate</h4>
    <p>El autor la fundamenta y el Pleno vota su admisión: por regla general, con la mayoría de los diputados hábiles. Las interpelaciones, censuras y comisiones de investigación tienen reglas propias.</p>
    <p class="cita">${regl("Reglamento, art. 100", 69)}</p></li>
  <li><h4>Votación</h4>
    <p>Admitida, se debate y se vota. Si se aprueba, se ejecuta el acuerdo: se cita al ministro, se instala la comisión o se comunica el pronunciamiento.</p>
    ${conteoM(etapaM.get("Aprobada"), "aprobadas")}
    <p class="cita">${regl("Reglamento, art. 100", 69)}</p></li>
</ol>
<p class="salidas"><strong>Salidas del procedimiento.</strong> Una moción puede archivarse (por no ser admitida, por rechazo o por retiro de firmas) o ser retirada por sus autores. Hoy hay <strong>${entero(etapaM.get("Archivada") ?? 0)}</strong> archivadas y <strong>${entero(etapaM.get("Retirada") ?? 0)}</strong> retiradas.</p>
<div class="irs"><a class="ir" href="./mociones">Ver las mociones: tipos, etapas, bancadas y tiempos de espera</a></div>
<p class="cita">Cifras de ambas cámaras. Fuente: ${fuenteM}. Corte: ${fechaHora(corteM)}. <a href=${I.B1.url} target="_blank" rel="noopener">Registro oficial</a></p>`);
```

<h2 id="control">Control político y votaciones</h2>

```js
const b4 = I.B4, b5 = I.B5, b6 = I.B6, c1 = I.C1;
const admitidas = b4.datos.filter((c) => /^Admitida/.test(c.resultado)).length;
const invit = d3.sum(b6.resumen, (d) => d.invitaciones), concurrio = d3.sum(b6.resumen, (d) => d.concurrio);
const pedidosCom = d3.sum(b5.resumen, (d) => d.mociones), aprobadasCom = d3.sum(b5.resumen, (d) => d.aprobadas);
const UNIDAD = {"Presentación": "firmas", "Sesión": "diputados presentes"};
const regla = (clave) => {
  const u = U[clave];
  if (!u) return "";
  return html`<div class="regla"><span class="regla-n">${u.requeridos_con_todos ?? "—"}</span><div><b>${u.momento}</b> · ${UNIDAD[u.momento] ?? "votos a favor"}
    <small>${u.regla.split(". ")[0].replace(/\.$/, "").replace(/(\d) %/g, "$1\u00a0%")}. <a href=${`${u.url}#page=${u.pagina_pdf}`} target="_blank" rel="noopener">${u.norma.replace(" (Ley 31988)", "")}</a>${u.interpretacion ? " (lectura del tablero)" : ""}</small></div></div>`;
};
display(html`<div class="guia guia-texto">
  <p>La Cámara de Diputados controla al Gobierno: puede interpelar y censurar a los ministros, otorgar o rehusar la confianza que plantea el Consejo de Ministros y conformar comisiones para investigar cualquier asunto de interés público <span class="cita">(${cons("Constitución, arts. 97, 102-B, 131 y 132", 7)})</span>. Cualquier diputado o senador puede, además, pedir por escrito informes a los ministros y a otras entidades públicas <span class="cita">(${cons("art. 96", 7)})</span>. Cada procedimiento exige un número mínimo de firmas para presentarse y de votos para avanzar.</p>
</div>
<div class="tipos cuatro">
  <div><strong>Interpelación</strong>${regla("interpelacion_firmas")}${regla("interpelacion_admision")}</div>
  <div><strong>Censura a ministros</strong>${regla("censura_firmas")}${regla("censura_aprobacion")}</div>
  <div><strong>Comisión de investigación</strong>${regla("comision_investigacion_admision")}${regla("comision_investigacion_aprobacion")}</div>
  <div><strong>Demás mociones de orden del día</strong>${regla("mocion_orden_dia_admision")}${regla("quorum")}</div>
</div>
<p class="cita">Cifras con los 130 escaños hábiles; en cada votación se usan los hábiles de su propia acta. <a href="./control-politico#umbrales">Tabla completa con su contraste frente a las votaciones</a>.</p>
<div class="guia guia-texto">
  <p>Hasta el corte se presentaron <strong>${entero(b4.datos.length)}</strong> mociones de interpelación o censura (<strong>${entero(admitidas)}</strong> admitidas a debate), <strong>${entero(invit)}</strong> invitaciones a ministros (el ministro asistió en ${entero(concurrio)}) y <strong>${entero(pedidosCom)}</strong> pedidos de comisión investigadora o especial (${entero(aprobadasCom)} aprobados).</p>
  ${c1?.resumen ? html`<p>Las votaciones nominales disponibles son las actas que el portal de mociones adjunta a las mociones votadas: <strong>${entero(c1.resumen.votaciones)}</strong> votaciones y <strong>${entero(c1.resumen.pasadas_de_lista)}</strong> pasadas de lista, todas de la Cámara de Diputados. Con ellas se calcula cómo votó cada bancada, la asistencia y la participación de cada diputado y la cohesión de las bancadas, y se contrasta cada resultado con los votos que exige la norma.</p>` : ""}
</div>
<div class="irs"><a class="ir" href="./control-politico">Ver el control político</a><a class="ir" href="./votaciones">Ver las votaciones del Pleno</a></div>
<p class="cita">Fuente: ${b4.fuente}. Corte: ${fechaHora(b4.fecha_corte)}. <a href=${b4.url} target="_blank" rel="noopener">Registro oficial</a></p>`);
```

<h2 id="metodologia">Cómo se elaboró este tablero</h2>

```js
const docs = T.documentos ?? [];
const nMoc = docs.filter((d) => d.tipo === "mocion").length, nLey = docs.filter((d) => d.tipo === "ley").length;
const porMetodo = Object.fromEntries((T.calidad ?? []).map((d) => [d.metodo, d.documentos]));
const conOcr = (porMetodo.ocr ?? 0) + (porMetodo.mixto ?? 0);
const peso = (archivo) => {
  const b = libros.find((d) => d.archivo === archivo)?.bytes;
  return b == null ? "" : b >= 1048576 ? ` (${(b / 1048576).toFixed(1)} MB)` : ` (${Math.round(b / 1024)} KB)`;
};
const ADLP = "https://www.leyes.congreso.gob.pe/";
display(html`<div class="metodo">
  <section class="tarjeta">
    <h3>Fuentes y fecha de corte</h3>
    <dl>
      <dt>Propuestas</dt><dd>${I.A1.fuente}. <a href=${I.A1.url} target="_blank" rel="noopener">Portal</a></dd>
      <dt>Mociones</dt><dd>${I.B1.fuente}. <a href=${I.B1.url} target="_blank" rel="noopener">Portal</a></dd>
      <dt>Leyes</dt><dd>Archivo Digital de la Legislación del Perú (ADLP), con el número de ley y el texto publicado en El Peruano. <a href=${ADLP} target="_blank" rel="noopener">Portal</a></dd>
      <dt>Votaciones</dt><dd>Actas de asistencia y votación del Pleno adjuntas a las mociones en el portal de mociones.</dd>
    </dl>
    <p>Los datos se descargan una vez por semana de los servicios públicos de esos portales, con un máximo de cuatro conexiones simultáneas. La fecha de corte, que acompaña a cada cifra, es el momento de la descarga: los portales cambian durante el día.</p>
  </section>
  <section class="tarjeta">
    <h3>Tratamiento de los datos</h3>
    <p>Lo descargado se conserva sin modificar. Los estados y tipos, que cambian de nombre entre cámaras, se agrupan con catálogos versionados, y cada cifra se puede reproducir con un solo comando a partir del código abierto del proyecto.</p>
    <p>El texto completo de ${entero(nMoc)} mociones (todas salvo los saludos) y de ${entero(nLey)} leyes se extrajo de los PDF oficiales: ${entero(porMetodo.texto ?? 0)} directamente de su capa de texto y ${entero(conOcr)} con reconocimiento óptico de caracteres (OCR), que puede confundir letras. Esos textos se pueden buscar desde los filtros de Propuestas y Mociones.</p>
    <p>Las actas de votación se leen fila por fila y solo se usan las que cuadran con los totales impresos en ellas.</p>
  </section>
  <section class="tarjeta">
    <h3>Términos</h3>
    <dl>
      <dt>Congreso total</dt><dd>Diputados, Senado y sesión conjunta, sin contar dos veces las propuestas que una cámara remite a la otra.</dd>
      <dt>Etapa</dt><dd>Agrupación del estado que registra el portal al corte. Es una fotografía, no un historial: una propuesta archivada después de tener dictamen figura solo como archivada.</dd>
      <dt>Bancada</dt><dd>La que el portal asigna a cada propuesta o moción; puede diferir de la del primer firmante.</dd>
      <dt>Por escaño</dt><dd>Cifra dividida entre los escaños legales: 130 en el Congreso unicameral 2021-2026 y 190 en el actual. "Congresistas" se usa solo para el periodo anterior.</dd>
      <dt>Hábiles</dt><dd>Número legal de diputados menos los que tienen licencia o están suspendidos según el acta de cada sesión.</dd>
    </dl>
  </section>
  <section class="tarjeta">
    <h3>Limitaciones</h3>
    <ul>
      <li>El sistema de propuestas no enlaza el registro de Diputados con el que abre el Senado al recibir lo aprobado: en el Congreso total, esas propuestas quedan en la etapa 4 según su registro de origen.</li>
      <li>Las votaciones cubren solo las actas que el portal de mociones adjunta a una moción; el registro completo de asistencias y votaciones del Pleno no fue accesible de forma automatizada.</li>
      <li>El resultado de las mociones se lee del texto libre de sus movimientos; cuando no se puede leer, queda vacío.</li>
      <li>Los textos de las propuestas legislativas no se descargan: el portal exige una verificación anti-robots que el proyecto no elude.</li>
      <li>El Congreso 2021-2026 era unicameral: la comparación usa el Congreso total, el mismo día del periodo y, cuando corresponde, valores por escaño.</li>
    </ul>
  </section>
  <section class="tarjeta">
    <h3>Neutralidad, cita y licencias</h3>
    <p>El tablero describe y no califica: ningún indicador evalúa a diputados, senadores o bancadas, y la cantidad de propuestas o mociones no mide su calidad ni su importancia. Los ordenamientos son alfabéticos o siguen el catálogo de bancadas.</p>
    <blockquote><em>Tablero del Congreso bicameral 2026-2031.</em> Datos del Congreso de la República (SPLEY, SMOCIONES y Archivo Digital de la Legislación), corte del [fecha de la cifra citada]. https://rodasluis.github.io/seguimiento-congreso/</blockquote>
    <p>Código bajo licencia MIT; datos derivados bajo CC BY 4.0, citando el tablero y la fuente oficial. Los datos de origen pertenecen al Congreso de la República.</p>
  </section>
  <section class="tarjeta">
    <h3>Bases de datos completas</h3>
    <p>Tres libros de Excel con las mismas cifras del tablero: una hoja Léeme con el corte, las fuentes y la licencia; hojas de datos con una fila por registro y enlace a su fuente oficial; resúmenes con fórmulas que se pueden auditar, y un diccionario de columnas.</p>
    <div class="bases">
      <a class="ir" href="./descargas/propuestas-legislativas-2026-2031.xlsx" download>Propuestas legislativas${peso("propuestas-legislativas-2026-2031.xlsx")}</a>
      <a class="ir" href="./descargas/mociones-2026-2031.xlsx" download>Mociones, control político y votaciones${peso("mociones-2026-2031.xlsx")}</a>
      <a class="ir" href="./descargas/comparacion-2021-2026.xlsx" download>Comparación 2021-2026${peso("comparacion-2021-2026.xlsx")}</a>
    </div>
    <p class="cita">Cada gráfico del tablero también permite exportar sus datos en CSV.</p>
  </section>
</div>`);
```
