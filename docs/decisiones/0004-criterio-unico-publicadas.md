# 0004. Un solo criterio para las normas publicadas

Fecha: 15/12/2026. Estado: adoptada. Pedido del usuario: "Unifica las cifras de leyes publicadas en un solo criterio".

## Problema

El tablero mostraba tres cifras distintas para lo publicado en El Peruano (corte del 15/12/2026, 11:34):

| Dónde | Cifra | Qué contaba |
|---|---|---|
| Inicio y lista de publicadas (A6) | 22 | Registros en estado "Publicada" en los tres listados |
| Propuestas: cifra principal y etapa 5 de "Congreso total" (A2) | 17 | Lo mismo, sin los registros que el Senado abre al recibir una propuesta de Diputados |
| Comparación 2021-2026 (D1) | 10 | Leyes con fecha de publicación en el Archivo Digital de la Legislación (ADLP) |

La diferencia entre 22 y 17 son cinco leyes iniciadas en Diputados y aprobadas por el Senado. Su publicación figura en el registro del Senado; el registro de origen en Diputados queda en "remitida al Senado" (etapa 4).

## Decisión

- **Criterio único:** norma publicada = registro en estado "Publicada en el Diario Oficial El Peruano" en cualquiera de los tres listados (Diputados, Senado con lo recibido de Diputados, y sesión conjunta). Cada norma cuenta una vez, en el registro donde concluyó su trámite. Es el indicador A6.
- **Reparto visible:** la cifra se muestra con sus leyes (incluida la Cuenta General de la República) y sus resoluciones legislativas: 22 = 10 + 12.
- **Embudo de "Congreso total" (A2, versión 2):** la etapa 5 es ese total. Por cada norma publicada que el Senado recibió de Diputados se descuenta una propuesta de la etapa 4, para que la distribución siga sumando el total de propuestas (51 + 873 + 69 + 64 + 22 + 114 = 1,193). Por cámara no cambia nada: cada registro conserva su propio estado, y Diputados + Senado + sesión conjunta suman el total.
- **Comparación 2021-2026:** sigue contando solo leyes, porque el ADLP es la única fuente con fecha de publicación para ambos periodos y no registra las resoluciones legislativas del periodo actual. Es el subconjunto de leyes del total.

## Límites

- SPLEY no enlaza el registro del Senado con la propuesta de origen en Diputados: el listado no trae esa referencia y el detalle del expediente exige un token generado en el navegador, que el proyecto no elude. Por eso el descuento en la etapa 4 es de una propuesta por norma: si una norma reunió varias propuestas de Diputados, las demás siguen en la etapa 4.
- Emparejar por título no sirve: de 27 expedientes recibidos por el Senado, ninguno coincide de forma exacta con un título de Diputados, porque el texto aprobado suele ser un texto sustitutorio.
- Con filtros de fecha, bancada o búsqueda en la página Propuestas, el descuento se aplica sobre la selección y nunca deja la etapa 4 por debajo de cero.
- El ADLP puede incorporar una ley unos días después que SPLEY; en ese lapso, las leyes de Comparación pueden ser menos que las del reparto.

## Dónde se aplica

`pipeline/gold/indicadores.py` (A2 y resumen), `pipeline/gold/definiciones.py` (A2 y A6 en versión 2, medida de leyes de D1), `pipeline/exportar/excel.py` (resumen del Congreso total), `site/src/propuestas.md`, `site/src/index.md` y la prueba `test_publicadas_un_solo_criterio`.
