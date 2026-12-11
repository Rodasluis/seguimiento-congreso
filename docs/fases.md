# Avance por fases

Resumen de cada fase: qué se hizo, qué no se pudo y por qué. Las fases 0 a 5 se ejecutan seguidas desde el 11/12/2026, por autorización del usuario.

## Fase 0. Fuentes (11/12/2026)

**Hecho**

- Inventario de fuentes verificado a mano en `docs/fuentes.md`, con un anexo de fuentes secundarias (`docs/fuentes-anexo-secundarias.md`).
- Servicios públicos que usan los portales:
  - SMOCIONES: listado, detalle de cada moción con sus movimientos, firmantes y adjuntos, y el reporte Excel oficial.
  - SPLEY: listado con filtros por bancada, proponente y autor, dictámenes y autógrafas, para los periodos 2026 y 2021.
- Decisiones de alcance en `docs/decisiones/0001-decisiones-iniciales.md`.
- Controles de acceso que se respetan en `docs/decisiones/0002-controles-de-acceso.md`.

**No se pudo**

- La exportación a Excel de SPLEY pide reCAPTCHA y el expediente detallado usa un token cifrado con marca de tiempo. Por la regla 6 no se usan.
  - Lo mismo se reconstruye con los filtros del listado.
- El visor de sesiones del Pleno (`service-portal-publico`) pide credenciales y la lista de votaciones de `www2` rechaza consultas automatizadas. Tampoco se usan.
  - Las votaciones de la Fase 3 salen de los PDF adjuntos a las mociones.

## Fase 1. Pipeline, indicadores A y B y sitio (11/12/2026)

**Hecho**

- **Pipeline reproducible** con `uv run python -m pipeline all`:
  - Descarga: incremental, con 4 conexiones como máximo, reintentos con espera creciente y registro de bloqueos.
  - Capa raw inmutable, con manifiesto y sha256.
  - Capa silver: 11 tablas Parquet con contratos de esquema y catálogos versionados.
  - Capa gold: 13 indicadores en JSON, cada uno con definición, fuente, enlace y fecha de corte.
- **Primera descarga completa** (corte 2026-12-11T11:06): 1,995 consultas sin fallos ni bloqueos.
  - Mociones: 1,400 de Diputados y 331 del Senado, con el detalle de las 1,731.
  - Propuestas: 1,108 de Diputados, 46 del Senado y 7 del Congreso en sesión conjunta.
- **Conteo de filas en silver:** bancadas 9, congresistas 190, mociones 1,731, seguimientos 3,527, adjuntos 3,498, firmantes 2,793, propuestas 1,161, autores 6,416, dictámenes 154, autógrafas 21, cortes 3.
- **Verificación contra las bases de referencia del usuario** (`tests/fixtures/referencia/`):
  - Mociones: 1,393 de Diputados y 331 del Senado.
  - Propuestas: 1,144 registros y 1,125 en "Congreso total".
  - También coinciden las categorías, las bancadas, el tipo de proponente y los 201 reingresos.
  - Desde el corte de referencia, 16 propuestas cambiaron de etapa y 1 moción cambió de estado.
- **Verificación contra el reporte Excel oficial de SMOCIONES** del mismo corte: los totales coinciden.
- **Pruebas:** `uv run python -m pipeline test`, 23 en `test_referencia` y `test_integridad` más 5 de control político y publicadas, todas aprobadas.
- **Sitio** en `site/` con Observable Framework 1.13 y Plot 0.6.19, en español y con modo claro u oscuro según el sistema:
  - Inicio: 8 cifras con definición, fuente, corte y enlaces, más selector de cámara.
  - Propuestas: semanas con pincel de fechas, embudo con clic que filtra la tabla de registros, tasa por bancada, reingresos, concentración, publicadas y tiempos.
  - Mociones: saludos por bancada, embudo, matriz de categoría por etapa, espera en la Junta y mapa de calor de mes por bancada.
  - Control político: línea de tiempo de interpelaciones y censuras, invitaciones y comisiones.
  - Ficha por congresista y tabla general en orden alfabético.
  - Metodología generada desde las definiciones.
  - Cada gráfico tiene vista de tabla, descarga en CSV y PNG (con título, fuente y fecha de corte) y el enlace "¿Cómo se calcula?".
  - Se revisó en Edge sin interfaz: ninguna página tiene errores, y el clic, el pincel y las descargas funcionan.
- `docs/indicadores.md` se genera desde `pipeline/gold/definiciones.py` en cada corrida de gold.

**Decisiones tomadas durante la fase**

- **Publicadas en "Congreso total":** se suman los tres listados, contando las remitidas por Diputados al Senado.
  - SPLEY no enlaza el registro de Diputados con el que abre el Senado, y el de Diputados se queda en "remitida" aunque la ley se publique. Así, el total no cuenta dos veces.
  - En el corte son 21 publicadas, no 16. Una prueba verifica que no haya duplicados.
- **Embudo de "Congreso total":** las propuestas que Diputados remitió al Senado quedan en la etapa 4 según su registro de origen.
  - El gráfico lo explica y dice cuántas remitidas hay en cada etapa del Senado.
- **Reingresos:** se desagregan por tipo de proponente y no por bancada, porque 200 de los 201 no tienen bancada (160 son del Poder Ejecutivo).
- **Dos propuestas** (00052 y 00899-CD) tienen proponente "Senado de la República" pero autores diputados. Se clasifican como de parlamentario y se marcan con `proponente_inconsistente`.

**No se pudo o queda pendiente**

- Las votaciones de admisión de las interpelaciones admitidas (256, 1070 y 1246) no traen conteo en el texto del portal. Se completan en la Fase 3 con los PDF nominales.
- El sitio todavía no está publicado. La primera publicación en GitHub Pages se consulta antes (regla 9).
