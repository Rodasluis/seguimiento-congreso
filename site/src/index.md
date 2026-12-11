---
title: Inicio
toc: false
---

```js
import {cifra} from "./components/tarjeta.js";
import {entero, pct, dias, fechaHora} from "./components/formato.js";
import {CAMARAS} from "./components/paleta.js";
const base = FileAttachment("data/indicadores.json").json();
```

```js
const {resumen, indicadores: I} = base;
const comparativo = I.D1 ?? null; // indicador D1 (Fase 4)
```

# Congreso bicameral 2026-2031: qué presenta y qué tramita

<p class="entrada">Cifras sobre propuestas legislativas, mociones y control político de la Cámara de Diputados, el Senado y el Congreso en sesión conjunta, tomadas de los registros públicos del Congreso de la República. Cada cifra indica su definición, su fuente y la fecha en que se consultó.</p>

<div class="filtros">

```js
const comparar = view(Inputs.toggle({label: "Comparar con 2021-2026", value: false}));
```

```js
const camaraElegida = view(Inputs.radio(new Map([["Congreso total", "T"], ["Diputados", "D"], ["Senado", "S"]]), {label: "Cámara", value: "T", disabled: comparar}));
```

</div>

```js
const camara = comparar ? "T" : camaraElegida;
const r = resumen.camaras[camara];
const corteP = resumen.fecha_corte_propuestas;
const corteM = resumen.fecha_corte_mociones;
const a3 = I.A3.datos;
const tasaS = (g) => a3.find((d) => d.grupo === g);
const cmp = comparar && comparativo ? comparativo.portada : null;
const textoCmp = (clave, fmt = entero, sufijo = "") => {
  if (!comparar) return null;
  if (!cmp) return "La comparación con 2021-2026 aún no está disponible para esta cifra.";
  const v = cmp.valores[clave];
  return v == null || v["2021"] == null ? "Sin dato comparable en 2021-2026." : `2021-2026 al mismo día del periodo (día ${cmp.dia}): ${fmt(v["2021"])}${sufijo}`;
};
const mismoMetodo = (clave, fmt, unidad = "") => cmp?.valores[clave]
  ? ` (2026-2031 con el mismo método: ${fmt(cmp.valores[clave]["2026"])}${unidad})` : "";
```

```js
comparar
  ? html`<div class="aviso" role="note"><strong>Comparación con el Congreso 2021-2026.</strong> ${comparativo?.notas?.[0] ?? "El Congreso 2021-2026 era unicameral y el actual es bicameral: las cifras por cámara no son directamente comparables. Al comparar se muestra siempre el Congreso total."} <a href="./comparacion">Ver la comparación completa</a>.</div>`
  : html`<p class="corte">Mostrando: <strong>${CAMARAS[camara]}</strong>. Corte de propuestas: ${fechaHora(corteP)}. Corte de mociones: ${fechaHora(corteM)}.</p>`
```

```js
const tarjetas = [
  cifra({
    etiqueta: "Propuestas legislativas presentadas",
    valor: entero(r.propuestas_presentadas),
    detalle: camara === "S" ? `${entero(tasaS("S-propias").presentadas)} propias y ${entero(tasaS("S-remitidas").presentadas)} remitidas por Diputados` : camara === "T" ? "Sin contar dos veces las remitidas entre cámaras" : null,
    comparacion: textoCmp("propuestas_presentadas"),
    definicion: "Registros del listado de SPLEY 2026-2031 con fecha de presentación hasta el corte.",
    fuente: "SPLEY, Congreso de la República", url: I.A1.url, corte: corteP, ancla: "A1"
  }),
  cifra({
    etiqueta: "Superaron la etapa de comisión",
    valor: pct(r.tasa_superaron_comision),
    detalle: camara === "S"
      ? `Propias: ${pct(tasaS("S-propias").tasa)} (${tasaS("S-propias").superaron} de ${tasaS("S-propias").presentadas}). Remitidas: ${pct(tasaS("S-remitidas").tasa)} (${tasaS("S-remitidas").superaron} de ${tasaS("S-remitidas").presentadas})`
      : `${entero(r.propuestas_superaron_comision)} de ${entero(r.propuestas_presentadas)} propuestas`,
    comparacion: textoCmp("tasa_superaron_comision", pct, mismoMetodo("tasa_superaron_comision", pct)),
    definicion: "Propuestas que hoy tienen dictamen, están en el Pleno, fueron aprobadas o publicadas, entre las presentadas.",
    fuente: "SPLEY, Congreso de la República", url: I.A3.url, corte: corteP, ancla: "A3"
  }),
  cifra({
    etiqueta: "Publicadas en El Peruano",
    valor: entero(r.propuestas_publicadas),
    detalle: "Leyes, resoluciones legislativas y Cuenta General",
    comparacion: textoCmp("leyes_publicadas", entero, ` leyes${mismoMetodo("leyes_publicadas", entero, " leyes")}`),
    definicion: camara === "T" ? "Registros de Diputados, Senado (incluidas las remitidas por Diputados) y sesión conjunta cuyo estado en SPLEY es \"Publicada en el Diario Oficial El Peruano\"." : "Propuestas cuyo estado en SPLEY es \"Publicada en el Diario Oficial El Peruano\".",
    fuente: "SPLEY, Congreso de la República", url: I.A6.url, corte: corteP, ancla: "A6"
  }),
  cifra({
    etiqueta: "Reingresos del Congreso anterior",
    valor: entero(r.reingresos),
    detalle: r.propuestas_presentadas ? `${pct(r.reingresos / r.propuestas_presentadas)} de las presentadas` : null,
    comparacion: comparar ? "Sin dato comparable para 2021-2026." : null,
    definicion: "Propuestas cuyo título indica \"ANTES PL …\": proyectos de 2021-2026 actualizados por acuerdo de la Junta de Portavoces.",
    fuente: "SPLEY, Congreso de la República", url: I.A4.url, corte: corteP, ancla: "A4"
  }),
  cifra({
    etiqueta: "Mociones presentadas",
    valor: entero(r.mociones_presentadas),
    detalle: camara === "T" ? "Diputados y Senado" : null,
    comparacion: textoCmp("mociones_presentadas"),
    definicion: "Mociones del periodo 2026-2031 registradas en el portal de mociones hasta el corte.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B1.url, corte: corteM, ancla: "B1"
  }),
  cifra({
    etiqueta: "Mociones de saludo",
    valor: pct(r.proporcion_saludos),
    detalle: `${entero(Math.round(r.proporcion_saludos * r.mociones_presentadas))} de ${entero(r.mociones_presentadas)} mociones`,
    comparacion: textoCmp("proporcion_saludos", pct),
    definicion: "Mociones de la categoría Saludo entre las mociones presentadas.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B1.url, corte: corteM, ancla: "B1"
  }),
  cifra({
    etiqueta: "Mociones pendientes en la Junta de Portavoces",
    valor: entero(r.mociones_pendientes_junta),
    detalle: `Las que no son de saludo esperan una mediana de ${dias(r.mediana_dias_primera_accion_no_saludo)} hasta su primera acción`,
    comparacion: comparar ? "Sin dato comparable para 2021-2026." : null,
    definicion: "Mociones cuyo estado sigue en la etapa Presentada (aún sin una acción posterior).",
    fuente: "SMOCIONES, Congreso de la República", url: I.B3.url, corte: corteM, ancla: "B3"
  }),
  cifra({
    etiqueta: "Interpelaciones y censuras",
    valor: entero(r.interpelaciones_censuras),
    detalle: "Mociones presentadas, con su recorrido y resultado",
    comparacion: textoCmp("interpelaciones_censuras"),
    definicion: "Mociones de interpelación a ministros o de censura presentadas en el periodo.",
    fuente: "SMOCIONES, Congreso de la República", url: I.B4.url, corte: corteM, ancla: "B4"
  })
];
display(html`<div class="cifras">${tarjetas}</div>`);
```

## Secciones

- [Propuestas legislativas](./propuestas): cuántas se presentan, en qué etapa están, cuántas superan la comisión y cuántas se publican.
- [Mociones](./mociones): saludos y mociones con efecto, embudo por categoría, espera en la Junta de Portavoces y actividad mensual por bancada.
- [Control político](./control-politico): interpelaciones, censuras, invitaciones a ministros y comisiones investigadoras.
- [Votaciones](./votaciones): asistencia y voto de cada diputado en las actas nominales que el portal adjunta a las mociones.
- [Por congresista](./congresistas): ficha con las propuestas, mociones y votaciones de cada congresista. No es un ranking.
- [Comparación con 2021-2026](./comparacion): cada cifra junto a la del Congreso anterior en el mismo día de su periodo, con la validación contra los informes oficiales.
- [Buscar en los textos](./buscar): texto completo de las mociones y de las leyes publicadas.
- [Metodología](./metodologia): definiciones exactas, fuentes, fechas de corte y limitaciones.

<div class="aviso" role="note">Este tablero describe la actividad registrada; no califica a congresistas ni bancadas. La cantidad de propuestas o mociones no mide su calidad ni su importancia.</div>
