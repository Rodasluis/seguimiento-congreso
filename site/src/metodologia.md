---
title: Metodología
toc: true
---

<div class="metodologia">

```js
import {fechaHora, fechaHoraCorta} from "./components/formato.js";
const base = FileAttachment("data/indicadores.json").json();
```

<div class="cabecera">
  <h1>Metodología, fuentes y limitaciones</h1>
  <p>De dónde sale cada cifra, cómo se calcula y qué no muestra el tablero.</p>
</div>

```js
const {resumen, definiciones: D, indicadores: I} = base;
```

## Qué es este tablero

Un tablero independiente que describe la actividad registrada del Congreso bicameral del Perú en el periodo 2026-2031 (Cámara de Diputados, Senado y Congreso en sesión conjunta). No está afiliado al Congreso de la República ni habla en su nombre.

El tablero describe y no opina: ningún indicador califica a diputados, senadores o bancadas, y la cantidad de propuestas o mociones no mide su calidad ni su importancia.

## Fuentes y fechas de corte

```js
html`<dl>
  <dt>Propuestas legislativas</dt><dd>${I.A1.fuente}. <a href=${I.A1.url} target="_blank" rel="noopener">${I.A1.url}</a>. Corte: ${fechaHora(resumen.fecha_corte_propuestas)}.</dd>
  <dt>Mociones</dt><dd>${I.B1.fuente}. <a href=${I.B1.url} target="_blank" rel="noopener">${I.B1.url}</a>. Corte: ${fechaHora(resumen.fecha_corte_mociones)}.</dd>
  ${I.C1 ? html`<dt>Votaciones y asistencia del Pleno</dt><dd>${I.C1.fuente}. Se leen los PDF adjuntos a los movimientos de cada moción. Corte: el de las mociones.</dd>` : ""}
  ${I.D1 ? html`<dt>Línea base 2021-2026</dt><dd>Los mismos servicios de SPLEY y del portal de mociones, consultados para el periodo 2021-2026 (Congreso unicameral, código "C"), y el ADLP para las leyes publicadas desde el 27/07/2021. Es un periodo cerrado: se descarga una vez. Validada contra los informes del Área de Estadística del Congreso (página <a href="./comparacion">Comparación</a>).</dd>` : ""}
  <dt>Textos de leyes</dt><dd>Archivo Digital de la Legislación del Perú (ADLP), Congreso de la República: <a href="https://www.leyes.congreso.gob.pe/" target="_blank" rel="noopener">www.leyes.congreso.gob.pe</a>, con el PDF de El Peruano de cada ley.</dd>
</dl>`
```

Los datos se consultan de forma automatizada en los servicios públicos que usan esos portales, con un máximo de 4 conexiones simultáneas, pausas entre consultas y descarga incremental. Lo descargado se guarda sin modificar; todas las transformaciones se hacen en capas posteriores y se pueden reproducir con un solo comando (`uv run python -m pipeline all`). El código y la lista completa de fuentes consultadas están en el repositorio del proyecto (`docs/fuentes.md`).

La fecha de corte es el momento de la descarga. Los portales del Congreso se actualizan durante el día, así que una cifra puede diferir de la que se vea en el portal unas horas después.

## Términos

- **Propuestas legislativas.** Proyectos de ley, de resolución legislativa y la Cuenta General de la República registrados en SPLEY. En las fuentes oficiales el listado se llama "Listado de proposiciones legislativas".
- **Congreso total.** Diputados, Senado y Congreso en sesión conjunta, sin contar dos veces las propuestas que una cámara remite a la otra.
- **Bancada.** La que el portal asigna a cada propuesta o moción. En las mociones puede diferir de la del primer firmante.
- **Por escaño.** Cuando un indicador se divide entre los integrantes del Congreso, se usa el número legal de escaños: 130 congresistas en el Congreso 2021-2026 y 190 (130 diputados y 60 senadores) en el actual.
- **Diputados, senadores y congresistas.** En el periodo 2026-2031 se habla de diputados (Cámara de Diputados) y senadores (Senado). "Congresistas" se usa solo para el Congreso unicameral 2021-2026.

## Definición de cada indicador

```js
display(html`${Object.entries(D).map(([id, d]) => html`<section id=${id} class="tarjeta">
  <h3>${id}. ${d.titulo}</h3>
  <dl>
    <dt>Definición</dt><dd>${d.definicion}</dd>
    <dt>Unidad</dt><dd>${d.unidad}</dd>
    <dt>Fuente</dt><dd>${d.fuente}. <a href=${d.url} target="_blank" rel="noopener">${d.url}</a></dd>
    <dt>Desagregaciones</dt><dd>${d.desagregaciones.join("; ")}</dd>
    ${d.medidas ? html`<dt>Medidas</dt><dd><ul>${Object.entries(d.medidas).map(([k, v]) => html`<li><strong>${k.replaceAll("_", " ")}.</strong> ${v}${d.fuentes_medida?.[k] ? html` Fuente: ${d.fuentes_medida[k][0]}.` : ""}</li>`)}</ul></dd>` : ""}
    ${d.notas.length ? html`<dt>Notas</dt><dd><ul>${d.notas.map((n) => html`<li>${n}</li>`)}</ul></dd>` : ""}
    <dt>Versión</dt><dd>${d.version}</dd>
  </dl>
</section>`)}`);
```

<section id="fichas" class="tarjeta">
<h3>Fichas de diputados y senadores</h3>

Para cada diputado y senador se cuentan: las propuestas en las que SPLEY lo registra con el rol "Autor principal"; cuántas de ellas están hoy en las etapas 3, 4 o 5; las propuestas en las que figura entre los autores con cualquier rol; y las mociones que firmó sin retirar su firma, separando las que no son de saludo. La lista de diputados y senadores es la que publica el portal de mociones para cada cámara. Las fichas no ordenan a nadie: la tabla general se muestra en orden alfabético.

</section>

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
const pct = (t) => t.replace(/(\d) %/g, "$1\u00a0%");  // que el % no quede solo al cortar la línea
if (U) display(html`<section id="umbrales" class="tarjeta">
  <p>Reglas de la Cámara de Diputados copiadas de la Constitución (artículos 131 y 132, modificados por la Ley 31988) y del Reglamento de la Cámara de Diputados. La penúltima columna es la cifra que resulta si los 130 escaños están hábiles; en cada votación, el tablero usa los hábiles de su propia acta (número legal menos licencias y suspendidos). Las firmas mínimas se comprueban con el quórum impreso en las actas de asistencia (columna "Comprobación": no aplica).</p>
  <p>La última columna contrasta cada regla con las votaciones reales: si el número de votos a favor alcanzó la cifra, el portal de mociones debe registrar la moción como admitida o aprobada ese día, y si no la alcanzó, como no admitida o no aprobada. Cuando la norma no precisa la base del cálculo, la regla dice qué lectura usa el tablero.</p>
  <div class="tabla-umbrales"><table>
    <thead><tr><th>Caso</th><th>Momento</th><th>Regla</th><th>Norma</th><th>Con los 130 escaños hábiles</th><th>Comprobación</th></tr></thead>
    <tbody>${U.datos.map((u) => html`<tr><td>${u.caso}</td><td>${u.momento}</td><td>${pct(u.regla)}${u.interpretacion ? html` <a class="interpretacion" href=${`#lectura-${nota(u)}`}>Lectura del tablero (nota ${nota(u)})</a>` : ""}</td>
      <td><a href=${`${u.url}#page=${u.pagina_pdf}`} target="_blank" rel="noopener">${u.norma}</a></td>
      <td>${u.requeridos_con_todos ?? "No se calcula"}</td><td>${comprobacion(u)}</td></tr>`)}</tbody>
  </table></div>
  ${conLectura.length ? html`<ol class="lecturas">${conLectura.map((u) => html`<li id=${`lectura-${nota(u)}`}><strong>${u.caso}, ${u.momento.toLowerCase()}.</strong> ${pct(u.interpretacion)}</li>`)}</ol>` : ""}
  <div class="pie"><p>Fuente: ${U.fuente}. <a href=${U.datos[0].url} target="_blank" rel="noopener">Reglamento de la Cámara de Diputados (PDF)</a> · <a href="https://www.leyes.congreso.gob.pe/Documentos/2021_2026/ADLP/Texto_Consolidado/31988-TXM.pdf" target="_blank" rel="noopener">Ley 31988 (texto consolidado)</a></p></div>
</section>`);
```

## Limitaciones

1. **Fotografía del estado actual.** Las etapas de propuestas y mociones son las del estado registrado al corte, no un historial. Una propuesta archivada después de tener dictamen figura solo como archivada.
2. **Propuestas que pasan de una cámara a otra.** SPLEY no enlaza el registro de Diputados con el que abre el Senado al recibir lo aprobado. En "Congreso total" esas propuestas quedan en la etapa 4 según su registro de origen; su avance en el Senado se ve en "Senado: remitidas por Diputados". Las publicadas del Congreso total se cuentan sumando los tres listados.
3. **Textos libres.** El resultado de las votaciones de mociones y los votos se leen del texto de cada movimiento, que no sigue un formato fijo. Cuando no se pueden leer, quedan vacíos.
4. **Estados con nombres distintos.** Las cámaras usan nombres distintos para estados equivalentes, y algunos movimientos no traen estado. La equivalencia está en catálogos versionados (`pipeline/catalogos/`), sin editar el dato descargado.
5. **Comparación con 2021-2026.** El Congreso anterior era unicameral y tenía 130 congresistas. Las cifras por cámara no son directamente comparables; la comparación usa "Congreso total", el mismo día del periodo y, cuando corresponde, valores por escaño. Como no hay historial de estados, la tasa que superó la comisión se reconstruye con las fechas de dictámenes, autógrafas y leyes, igual en ambos periodos. Las leyes del comparativo excluyen las resoluciones legislativas, que el ADLP aún no registra para 2026-2031.
6. **Reingresos.** Se identifican por la marca "ANTES PL" en el título. No se intenta detectar propuestas de texto parecido a otras anteriores.
7. **Bancadas pequeñas.** Con pocas propuestas o mociones, un porcentaje puede cambiar mucho con un solo caso. Por eso cada porcentaje muestra también el número de casos.
8. **Votaciones: solo las actas adjuntas.** El registro completo de asistencias y votaciones del Pleno no fue accesible de forma automatizada (su servidor rechazó la consulta). Por eso el bloque de votaciones cubre solo las actas que el portal de mociones adjunta a las mociones votadas, todas de la Cámara de Diputados hasta el corte. Las actas escaneadas se leen con OCR; cada una se valida contra los cuadros de totales que imprime y una muestra de registros se revisó a mano.
9. **Textos de los documentos.** Los textos de mociones y leyes se convierten de PDF a texto. Cuando el PDF es una imagen se usa OCR, que puede confundir letras: esos textos llevan un aviso y la calidad por método se publica en "Buscar en textos". Los textos de las propuestas legislativas no se descargan porque el portal pide una verificación anti-robots.
10. **Fuentes no usadas.** Algunos servicios del Congreso piden verificación anti-robots, credenciales o rechazan las consultas automatizadas. El tablero no los usa ni intenta eludir esos controles.

## Cómo citar

> *Tablero del desempeño del Congreso bicameral 2026-2031.* Datos del Congreso de la República (SPLEY, SMOCIONES y Archivo Digital de la Legislación), corte del [fecha que figura en la cifra citada]. https://rodasluis.github.io/seguimiento-congreso/. Consultado el [fecha de consulta].

Al citar una cifra, indica también su fecha de corte, que aparece debajo de cada gráfico.

## Licencias

El código del tablero se publica bajo licencia MIT. Los datos derivados (tablas y archivos que produce el tablero) se publican bajo la licencia Creative Commons Atribución 4.0 Internacional (CC BY 4.0). Los datos de origen pertenecen al Congreso de la República. El código y los datos derivados están en el repositorio del proyecto, con las instrucciones para reproducir cada cifra.

</div>
