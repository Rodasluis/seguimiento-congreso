# Indicadores

<!-- Archivo generado por pipeline/gold/documentar.py desde pipeline/gold/definiciones.py. No editar a mano. -->

Cada indicador del tablero tiene una definición exacta, una fuente y un enlace al registro oficial. Cambiar la definición de un indicador ya publicado requiere consultarlo antes y subir su versión.

> El Congreso 2021-2026 era unicameral y el actual es bicameral: las cifras por cámara no son directamente comparables con el periodo anterior. El comparativo usa "Congreso total".

| Id | Indicador | Unidad | Versión |
|---|---|---|---|
| [A1](#a1) | Propuestas legislativas presentadas | propuestas | 1 |
| [A2](#a2) | Embudo de propuestas por etapa | propuestas | 1 |
| [A3](#a3) | Tasa de propuestas que superaron la comisión | porcentaje | 1 |
| [A4](#a4) | Proporción de reingresos del Congreso anterior | porcentaje | 1 |
| [A5](#a5) | Concentración de la autoría | congresistas | 1 |
| [A6](#a6) | Propuestas publicadas en El Peruano | propuestas | 1 |
| [A7](#a7) | Tiempo mediano de trámite de las propuestas | días | 1 |
| [B1](#b1) | Proporción de mociones de saludo | porcentaje | 1 |
| [B2](#b2) | Embudo de mociones por etapa | mociones | 1 |
| [B3](#b3) | Espera en la Junta de Portavoces | días | 1 |
| [B4](#b4) | Interpelaciones y censuras | casos | 1 |
| [B5](#b5) | Comisiones de investigación y especiales: días en agenda | días | 1 |
| [B6](#b6) | Invitaciones a ministros | mociones | 1 |

## A1

**Propuestas legislativas presentadas**

- **Definición:** Número de registros del listado de SPLEY del periodo 2026-2031 con fecha de presentación hasta el corte. "Congreso total" suma Diputados, Senado y Congreso en sesión conjunta, sin contar dos veces las propuestas que una cámara remite a la otra (proponente "Cámara de Diputados" en el Senado, o "Senado de la República" en Diputados).
- **Unidad:** propuestas
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara; mes; tipo de proponente; bancada
- **Notas:**
  - El tipo de proponente sale del campo Proponente del listado (consultado con el filtro de proponente del portal).
  - La bancada es la que el portal asigna a la propuesta (filtro de grupo parlamentario); vacía para propuestas que no son de parlamentarios.
- **Versión:** 1

## A2

**Embudo de propuestas por etapa**

- **Definición:** Distribución de las propuestas según la etapa en que está hoy su estado en SPLEY: 1 Presentado; 2 En comisión; 3 Con dictamen o en Pleno (con dictamen, en agenda del Pleno, en debate, en reconsideración); 4 Aprobado por la cámara (aprobado o remitido a la otra cámara); 5 Publicada en El Peruano; 6 Archivado o retirado.
- **Unidad:** propuestas
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara; bancada; tipo; origen en el Senado (propias o remitidas)
- **Notas:**
  - Es una fotografía del estado al corte, no un historial: una propuesta archivada después de tener dictamen figura solo como archivada.
  - En "Congreso total", las propuestas que Diputados aprobó y remitió al Senado quedan en la etapa 4 según su registro de origen: SPLEY no enlaza ese registro con el que abre el Senado. Su avance posterior se ve en "Senado: remitidas por Diputados". Por eso la etapa 5 del embudo total puede ser menor que el total de publicadas (A6).
  - La equivalencia completa entre estados y etapas está en pipeline/catalogos/estados_propuesta.csv.
- **Versión:** 1

## A3

**Tasa de propuestas que superaron la comisión**

- **Definición:** (Propuestas en las etapas 3, 4 y 5) / propuestas presentadas.
- **Unidad:** porcentaje
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara; bancada (solo propuestas de parlamentarios); Senado: propias y remitidas por Diputados
- **Notas:**
  - Incluye propuestas exoneradas de dictamen que llegaron al Pleno.
  - No incluye propuestas archivadas o retiradas, aunque hayan tenido dictamen antes.
  - En el Senado se separan las propuestas propias de las remitidas por Diputados, que ya pasaron un trámite completo.
- **Versión:** 1

## A4

**Proporción de reingresos del Congreso anterior**

- **Definición:** Propuestas cuyo título indica "ANTES PL …" (proyectos del Congreso 2021-2026 actualizados por acuerdo de la Junta de Portavoces) / propuestas presentadas.
- **Unidad:** porcentaje
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara; tipo de proponente; bancada
- **Notas:**
  - La mayoría de reingresos los presentan el Poder Ejecutivo y otras instituciones, que no tienen bancada; por eso el tablero los desagrega por tipo de proponente.
  - Se informa aparte el proponente oficial "Cámara de Diputados - Actualización", que marca un grupo más pequeño de propuestas: son conceptos distintos.
  - No se intenta detectar propuestas de texto parecido a otras anteriores.
- **Versión:** 1

## A5

**Concentración de la autoría**

- **Definición:** Menor número de congresistas que, como autor principal, suman al menos el 50% de las propuestas presentadas por parlamentarios en la cámara.
- **Unidad:** congresistas
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara
- **Notas:**
  - El autor principal es el congresista que SPLEY registra con el rol "Autor principal" (filtro tipo de firmante = 1).
  - La marca "(P)" de los reportes en Excel no identifica al autor principal; aquí no se usa.
  - Se muestra también el cálculo con el primer firmante de la lista de autores, para comparar.
  - No es un ranking: la cantidad de propuestas no mide su calidad ni su importancia.
- **Versión:** 1

## A6

**Propuestas publicadas en El Peruano**

- **Definición:** Propuestas cuyo estado en SPLEY es "Publicada en el Diario Oficial El Peruano" (etapa 5), con su tipo, su origen y la fecha de aprobación de la autógrafa cuando SPLEY la registra.
- **Unidad:** propuestas
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** tipo (ley, resolución legislativa, Cuenta General); origen; cámara
- **Notas:**
  - El número de ley y la fecha de publicación deben verificarse en El Peruano; SPLEY solo registra el estado.
  - Una propuesta aprobada por Diputados y remitida al Senado figura en ambos listados con números distintos (-CD y -S). El registro de Diputados se queda en "remitida" aunque el Senado publique la ley, así que en "Congreso total" se suman las publicadas de los tres listados (Diputados, Senado con las remitidas, y sesión conjunta) sin contar dos veces.
- **Versión:** 1

## A7

**Tiempo mediano de trámite de las propuestas**

- **Definición:** Mediana de días entre la presentación y el primer dictamen, y entre el primer dictamen y la aprobación en el Pleno (fecha de aprobación de la autógrafa), entre las propuestas que alcanzaron cada hito.
- **Unidad:** días
- **Fuente:** Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "Listado de proposiciones legislativas" consultado mediante el servicio público del portal (listados de dictámenes y autógrafas) (https://wb2server.congreso.gob.pe/spley-portal/)
- **Desagregaciones:** cámara
- **Notas:**
  - Solo cuenta propuestas que ya alcanzaron el hito: las más lentas aún no entran en la mediana.
  - Un dictamen puede agrupar varias propuestas (acumuladas): cada una toma la fecha de ese dictamen.
- **Versión:** 1

## B1

**Proporción de mociones de saludo**

- **Definición:** Mociones de la categoría Saludo / mociones presentadas.
- **Unidad:** porcentaje
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara; bancada asignada por el portal; mes
- **Notas:**
  - La categoría agrupa los tipos de moción de ambas cámaras (pipeline/catalogos/tipos_mocion.csv).
  - La bancada es la que el portal asigna a la moción y difiere de la del primer firmante en algunos casos.
- **Versión:** 1

## B2

**Embudo de mociones por etapa**

- **Definición:** Mociones según la etapa de su estado actual: Presentada, Leída, En agenda, Tramitada, Aprobada, Archivada y Retirada, por categoría.
- **Unidad:** mociones
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara; categoría; bancada
- **Notas:**
  - El portal guarda el estado, no el resultado de la votación; el resultado está en el texto del seguimiento.
  - Los saludos terminan al ser leídos o tramitados y no pasan por la agenda del Pleno.
  - La equivalencia completa está en pipeline/catalogos/estados_mocion.csv.
- **Versión:** 1

## B3

**Espera en la Junta de Portavoces**

- **Definición:** Mociones con alguna acción: mediana de días entre la presentación y la primera acción (primer movimiento posterior a la presentación con un estado distinto de "Para ser vista por la Junta de Portavoces"). Mociones pendientes (aún en etapa Presentada): cantidad, mediana y percentil 90 de los días desde la presentación hasta el corte.
- **Unidad:** días
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara; saludo o resto
- **Notas:**
  - Los estados son una fotografía del momento de la descarga; el Pleno puede cambiarlos el mismo día.
- **Versión:** 1

## B4

**Interpelaciones y censuras**

- **Definición:** Cada moción de interpelación o censura con su recorrido (fecha y estado de cada movimiento), su resultado y los votos cuando el texto del movimiento los trae.
- **Unidad:** casos
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara; tipo
- **Notas:**
  - El resultado y los votos se leen del texto libre del movimiento, que no sigue un formato fijo; cuando no se pueden leer quedan vacíos.
- **Versión:** 1

## B5

**Comisiones de investigación y especiales: días en agenda**

- **Definición:** Para las mociones de comisión de investigación o especial que hoy están en la etapa En agenda: días desde su primer movimiento en esa etapa hasta el corte.
- **Unidad:** días
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara; categoría
- **Versión:** 1

## B6

**Invitaciones a ministros**

- **Definición:** Mociones de invitación a ministros y si el ministro concurrió (estado "Concurre …" en algún movimiento).
- **Unidad:** mociones
- **Fuente:** Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción (https://wb2server.congreso.gob.pe/smociones-portal/)
- **Desagregaciones:** cámara
- **Notas:**
  - "Concurrió" se basa en el estado registrado en el portal, no en el acta de la sesión.
- **Versión:** 1
