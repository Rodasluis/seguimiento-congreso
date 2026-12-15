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

## Fase 2. Textos de mociones y leyes, y buscador (11/12/2026)

**Hecho**

- `uv run python -m pipeline pdf` descarga los PDF (caché en `.cache/pdf/`, fuera del repositorio) y los convierte a Markdown en `content/`, con encabezado YAML: código, cámara, fechas, enlace al registro, enlace al PDF, sha256 del PDF, método y número de páginas leídas por OCR.
  - Mociones: las 189 que no son de saludo (159 de Diputados, 30 del Senado), con el primer adjunto del seguimiento más antiguo.
  - Leyes: las 10 publicadas desde el 27/07/2026, desde el Archivo Digital de la Legislación (ADLP), enlazadas a su propuesta en SPLEY.
  - Es incremental: un documento se vuelve a extraer solo si cambia su PDF o la versión del extractor.
- **Método por página:** capa de texto si la página la tiene; si no, OCR en español con Tesseract 5.4 a 300 ppp. El documento se marca como `texto` (126), `ocr` (72) o `mixto` (1). 199 documentos, 0 errores.
- **Calidad** (`data/gold/textos.json`, tabla en la página Buscar). Medianas por método:
  - texto: 99.4% de palabras bien formadas y 98.5% en el léxico;
  - OCR: 98.9% y 92.1%;
  - mixto: 98.5% y 90.6%.
  - Son indicadores aproximados del ruido, no una medida de exactitud.
- **Revisión manual de 20 documentos** (`docs/revision-textos.md`, semilla 2026, 9 OCR, 1 mixto, 7 texto y 3 leyes): en los 20 el cuerpo del texto es correcto. 6 tienen ruido en membretes, sellos o firmas y 3 tienen errores menores de caracteres (° leído como % o *, espacios perdidos).
- **Sitio:** cada documento tiene su página en `/textos/…` y el buscador de texto completo (Pagefind, 196 páginas indexadas) filtra por tipo, cámara, categoría y método de extracción.

**Decisiones tomadas durante la fase**

- Las leyes 32750, 32751 y 32752 (presupuesto 2027) comparten el mismo PDF de El Peruano, y el portal adjunta el mismo PDF a las mociones 32-S y 45-S. El buscador indexa el texto una vez; las otras páginas enlazan a la principal y lo explican.
- Las etiquetas de formato que trae la capa de texto (`<u>`, `<sup>`, `<mark>`…) se eliminan al convertir.

**No se pudo o queda pendiente**

- **Textos de las propuestas legislativas:** los documentos de SPLEY (`/archivo/…`) exigen un token de captcha. No se usan (regla 6), así que el buscador no incluye propuestas.
- **Resoluciones legislativas:** el ADLP aún no las registra para este periodo; quedan sin texto.

## Fase 3. Votaciones y asistencia (11/12/2026)

**Hecho**

- **Fuente:** las actas nominales que SMOCIONES adjunta a los seguimientos de las mociones votadas (tipo de adjunto "Votación" o "Asistencia"). "Asistencias y votaciones del Pleno" no fue accesible y el Senado no tiene actas adjuntas: la cobertura es solo de la Cámara de Diputados.
- `uv run python -m pipeline votaciones` (`pipeline/pdf/votaciones.py`) lee cada acta fila por fila: 39 adjuntos, 16 PDF distintos, 20 actas tras quitar escaneos duplicados (11 votaciones y 9 pasadas de lista), 2,600 votos.
  - Las actas de septiembre son escaneos y se leen con OCR; las de noviembre y diciembre tienen capa de texto.
  - Cada nombre se cruza con el padrón: 130 de 130 identificados en cada acta.
  - Los códigos ilegibles se releen con OCR de la celda a mayor resolución.
- **Control:** cada acta se compara con los dos cuadros que ella misma imprime (totales y conteo por bancada). Las 20 cuadran: 15 contra ambos cuadros y 5 escaneos solo contra el cuadro por bancada, porque un sello tapa el de totales. Solo se publican actas que cuadran.
- **Muestra manual:** 20 votos individuales (14 de OCR, con sobremuestra de códigos poco frecuentes, y 6 digitales) comparados con la imagen del acta: 20 de 20 coinciden (`data/gold/revision_votos.json`).
- **Indicadores nuevos:** C1 (votaciones con acta nominal), C2 (asistencia y participación por congresista) y C3 (cohesión de bancada, índice de Rice). Página Votaciones, actas en las tarjetas de Control político y sección de votaciones en la ficha de cada diputado.
- Se completó lo pendiente de la Fase 1: la admisión de las interpelaciones 256 (50 a favor, 65 en contra, 1 abstención) y 1070 (46-48-3) está en sus actas. La moción 86 coincide con el seguimiento (31-62-17).

**Decisiones tomadas durante la fase**

- Quien preside no vota: el acta lo cuenta como "sin respuesta" en el cuadro por bancada y en el de asistencia como presente. El tablero lo muestra como "Preside".
- Las licencias no se cuentan como ausencias. La tasa por bancada se calcula sobre el total de registros de sus integrantes.
- Si OCR lee mal la bancada de una fila, se usa la del padrón y se guarda la lectura original (`bancada_ocr`).
- La admisión de una interpelación requiere un tercio de los diputados hábiles (artículo 131 de la Constitución, citado en el seguimiento), no mayoría. Una nota en C1 lo explica.

**No se pudo o queda pendiente**

- La moción 1246 se admitió junto con la 1070 el 4/12/2026, pero el portal no le adjunta acta.
- No hay actas del Senado ni de votaciones de propuestas legislativas: la asistencia de C2 cubre solo las sesiones en que se votaron mociones y no representa la asistencia general al Pleno.

## Fase 4. Comparativo con el Congreso 2021-2026 (11/12/2026)

**Hecho**

- **Fuentes de 2021-2026** (`uv run python -m pipeline historico`, `pipeline/fuentes/historico.py`):
  - Mociones: el portal actual (SMOCIONES) conserva las 22,957 mociones del periodo con la cámara "C". La aplicación anterior (`wb2server…/vll/mociones`) responde 500 para 2021 y la de `www4` da 404.
  - Propuestas, dictámenes y autógrafas: SPLEY con `perParId` 2021. El filtro `perLegId` limita cada lista a un periodo anual de sesiones.
  - Leyes: ADLP, con la fecha de publicación de cada ley y el enlace de su expediente a la propuesta en SPLEY.
  - Solo se baja el periodo anual 2021-2022 (234 consultas, sin bloqueos). El siguiente se descargará solo cuando 2026-2031 pase el día 365; si no falta nada, la corrida diaria no hace consultas.
- **Silver** (`pipeline/silver/historico.py`): mociones_2021 3,460, propuestas_2021 2,731, dictamenes_2021 1,266, autografas_2021 747 y leyes_2021 172 filas.
- **Validación** contra el Área de Estadística (`pipeline/catalogos/validacion_2021.csv`, tabla en la página Comparación): 16 de 20 cifras oficiales coinciden exactamente.
  - Funcionamiento del Congreso 2021-2022: 2,729 propuestas y 3,460 mociones, iguales. También coinciden las 25 interpelaciones.
  - Resúmenes mensuales de agosto de 2021 a enero de 2022: mociones y propuestas iguales mes por mes (12 de 12 cifras).
  - Las 4 diferencias están explicadas:
    - **Propuestas del Poder Ejecutivo (−1):** el informe atribuye a mano la 526 al Poder Ejecutivo.
    - **Censuras a ministros (−1) y saludos (+5):** el informe usa categorías propias, como "Exhortación" o "De felicitación".
    - **Julio de 2022 (−5):** el resumen incluye 5 propuestas del 27/07/2022 que pertenecen al periodo anual siguiente. Se verificó consultando ese periodo.
- **Indicador D1** (`pipeline/gold/comparativo.py`): series diarias de ambos periodos con el mismo método, valores al día del corte y por congresista (130 y 190 escaños).
  - Al día 137 (11/12/2026 frente a 11/12/2021):

    | Medida | 2026-2031 | 2021-2026 |
    |---|---|---|
    | Propuestas presentadas | 1,141 | 961 |
    | Superaron la comisión | 11.7% | 16.7% |
    | Leyes publicadas | 10 | 18 |
    | Mociones | 1,731 | 1,404 |
    | Saludos | 89.1% | 88.0% |
    | Interpelaciones y censuras | 9 | 8 |

- **Sitio:**
  - Página Comparación: cifras pareadas, gráfico día a día con selector de medida, vista por congresista, opción de ver el primer año completo de 2021-2026 y tabla de validación.
  - El interruptor "Comparar con 2021-2026" de la portada ya muestra la cifra de 2021-2026 en cada tarjeta comparable.
- **Pruebas:** 7 nuevas en `tests/test_fase4.py`, 45 en total, todas aprobadas.

**Decisiones tomadas durante la fase**

- **Por fechas, no por estado:** no hay historial de estados, así que "superaron la comisión" se reconstruye con la fecha del primer dictamen, de la autógrafa o de la publicación, igual en ambos periodos. En 2026-2031 da 11.7%, frente a 11.8% con el estado actual (A3).
- **Leyes, no registros:** el comparativo cuenta leyes publicadas cuyo expediente enlaza una propuesta del propio periodo. No usa los registros en estado "Publicada" porque no tienen fecha. Excluye las resoluciones legislativas, que el ADLP aún no registra para 2026-2031.
  - Las 34 leyes publicadas entre el 27/07 y agosto de 2021 sin enlace son del Congreso anterior; la primera ley propia es del 17/09/2021.
- **Pesar como saludo:** el tipo "Pesar" de 2021-2026 se agrupa con los saludos, porque en 2026-2031 esas mociones se registran como saludo. En 2021-2022 no hubo ninguna con ese tipo en el portal.
- **Día del corte:** el de 2026-2031 puede estar incompleto. 2021-2026 se cuenta hasta el final del día equivalente.

**No se pudo o queda pendiente**

- **Sin historial de etapas:** el embudo (A2) y la espera en la Junta de Portavoces (B3) no se comparan con 2021-2026, porque solo se conoce el estado actual de las propuestas y mociones de ese periodo. La portada lo indica como "sin dato comparable".
- **Reingresos:** no se comparan.
  - En 2021-2026, los proyectos del periodo anterior se actualizaron con el proponente "Congreso-Actualización": 264 en 2021-2022 (el informe anual dice 266) y 148 al día 137. Ninguno lleva "ANTES PL" en el título.
  - En 2026-2031 se identifican por esa marca y la mayoría son del Poder Ejecutivo.
  - Como no miden lo mismo, la portada indica "sin dato comparable".

## Fase 5. Publicación, actualización diaria y documentación (11/12/2026)

**Hecho**

- **`.github/workflows/actualizar.yml`**, cada día a las 06:00 de Lima y también a mano:
  1. Restaura crudos y silver desde la rama `datos`.
  2. Descarga solo lo nuevo, incluida la línea base 2021 cuando haga falta.
  3. Corre silver, textos, actas (OCR con Tesseract `spa`) y gold.
  4. Pasa las pruebas y construye el sitio.
  5. Guarda el corte: gold, textos y conteos en `main`; crudos y silver en `datos`.
  6. Publica en GitHub Pages.
  - Si los servidores del Congreso rechazan al runner, la descarga falla sin detener la acción: se publica el último corte y queda un aviso en el resumen de la corrida.
  - Los PDF de las actas se guardan en la caché de Actions, no en el repositorio (regla 8).
- **`.github/workflows/pruebas.yml`:** pruebas y compilación del sitio en cada cambio de código, sin consultar al Congreso.
- **README** con qué mide, fuentes, metodología, cómo reproducirlo, estructura, actualización automática y cómo citar.
- **Licencias:** `LICENSE` (MIT, código) y `LICENSE-DATOS.md` (CC BY 4.0, datos derivados).
  - La metodología del sitio, la cita y el pie mencionan las tres fuentes (SPLEY, SMOCIONES y ADLP).
- **Verificación:**
  - La lógica de la rama `datos` se probó con un repositorio de prueba: la primera corrida crea la rama y la segunda restaura y agrega el corte.
  - La cadena diaria (`pipeline all`) corrió completa en local.
  - 45 pruebas aprobadas, sitio compilado sin errores ni enlaces rotos.

**No se pudo o queda pendiente (requiere al usuario)**

- **Primera publicación:** no se subió nada a GitHub ni se activó GitHub Pages: por la regla 9 se consulta antes. Faltan la cuenta u organización y el nombre del repositorio. `gh` no está instalado en este equipo.
  - Pasos: crear el repositorio, subir `main`, subir la rama `datos` con los datos locales (evita repetir la descarga completa) y, en Settings → Pages, elegir "GitHub Actions" como origen.
- **Riesgo del cortafuegos:** el Congreso podría rechazar las IP de GitHub, como ya hace `www2.congreso.gob.pe` desde aquí. No se puede comprobar sin una corrida real. Si pasa, la acción publica el último corte y avisa. La alternativa sería correr la descarga desde un equipo propio con un runner autohospedado.
- **Crecimiento de la rama `datos`:** la capa raw nunca se borra y cada corte suma unos 2.5 MB (listados completos de SPLEY y de mociones, y los detalles que cambiaron). Son unos 1 GB al año. Reducirlo, por ejemplo conservando solo un corte semanal de los listados completos, implica borrar datos: se consulta antes (regla 9).
- **Bases de referencia del OFC:** `tests/fixtures/referencia/` contiene los dos Excel consolidados del OFC. Al publicar el repositorio quedarán públicos; confirmar que se pueden publicar o moverlos fuera del repositorio.

## Ajustes posteriores a la Fase 5 (11/12/2026)

Pedido del usuario: las bases en Excel son exportaciones públicas de los sistemas del Congreso; agregar un script de extracción y procesamiento con mejoras de formato y organización; buscar en las normas los votos requeridos; pasar a una actualización semanal o mensual; y evaluar formatos de almacenamiento más livianos.

**Hecho**

- **Votos y firmas que exige la norma** (`pipeline/catalogos/umbrales.csv`, `pipeline/gold/umbrales.py`):
  - Fuentes: Constitución con la Ley 31988 (arts. 131 y 132) y Reglamento de la Cámara de Diputados (arts. 64, 100, 154, 157 y 161), con URL y página. Detalle en `docs/fuentes.md`.
  - Cada votación de C1 trae los diputados hábiles del acta, los votos requeridos y si los alcanzó. Cada interpelación y censura de B4 trae las firmas mínimas para presentarla.
  - Verificación: el quórum calculado coincide con las 9 actas de asistencia, y las tres admisiones de interpelación votadas coinciden con el resultado del portal (D/86: 31 votos de 42 requeridos, no admitida; D/256: 50 de 42; D/1070: 46 de 39).
  - El sitio lo muestra en Control político, en Votaciones y en una tabla nueva de Metodología. Se cambió la nota de C1 que remitía al art. 131 sin cifras; la definición de los indicadores no cambió.
- **Bases en Excel** (`pipeline/exportar/`, comando `uv run python -m pipeline bases` o solo `excel`):
  - Tres libros en `data/exportes/`: propuestas legislativas 2026-2031, mociones 2026-2031 y comparación con 2021-2026. Se publican en la página nueva **Descargas**.
  - Organización: hoja Léeme (fuentes, cortes, versión del código), resúmenes con fórmulas sobre las hojas de datos, una hoja por tabla con filtros y paneles inmovilizados, catálogos (estados, categorías, umbrales) y un Diccionario con la definición de cada columna.
  - Mejoras frente a las bases manuales: fechas reales (no texto), enlaces al registro oficial en cada fila, bancada de cada firmante (la del portal y la normalizada), columnas Sí/No en vez de marcas, una fila por firmante y por seguimiento, y los totales del resumen como fórmulas `CONTAR.SI.CONJUNTO` que se pueden auditar.
  - Verificación: una prueba reevalúa las 3,811 fórmulas con la semántica de Excel y las compara con los valores calculados por el pipeline; ninguna celda tiene errores; el número de filas de cada hoja es igual al de silver.
- **Frecuencia semanal:** la acción corre cada lunes a las 06:00 de Lima (cambiar el `cron` a `"0 11 1 * *"` la vuelve mensual). El reporte Excel oficial de mociones se baja solo en el primer corte de cada mes.
- **Almacenamiento:** los crudos se guardan en la rama `datos` como un paquete `.tar.xz` por corte (`empaquetar` y `restaurar`), silver usa Zstandard y solo las lecturas de actas viajan en la rama. Las actas ya leídas no se vuelven a descargar. Evaluación y cifras en `docs/decisiones/0003-almacenamiento-y-frecuencia.md`: la rama `datos` pasa de unos 1.2 GB a unos 30 MB en el primer año.
- **Bases de referencia del OFC:** el usuario confirmó que son públicas; se mantienen en `tests/fixtures/referencia/`.

- **Votos para aprobar una comisión de investigación** (pedido del usuario: calcular el "45 % de votos" del art. 161 a y comprobarlo con votaciones reales):
  - Se calcula sobre los miembros de la Cámara (59 de 130), la base de la oración anterior del mismo artículo; los integrantes de la comisión no sirven de base porque se designan después de aprobarla. El catálogo lo marca como lectura del tablero y cada votación muestra también la cifra con los hábiles, los presentes y los votos emitidos.
  - La admisión de las demás mociones (art. 100, "mayoría de los diputados hábiles") pasó a calcularse como más de la mitad de los hábiles.
  - Comprobación nueva para todas las reglas: los votos a favor frente a la cifra deben explicar el resultado que registra el portal ese día. Coinciden 6 de 6 votaciones (3 admisiones de interpelación y 3 de otras mociones). Una discrepancia hace fallar las pruebas y detiene la actualización.
  - **No se pudo comprobar el 45 %:** ninguna de las 17 mociones de comisión de investigación se ha votado al corte. Las tres admisiones de otras mociones tampoco distinguen entre lecturas: superan la cifra con cualquier base.

**No se pudo o queda pendiente**

- **Validación contra el reporte oficial:** en una corrida semanal sin reporte Excel del mes, la prueba que compara el total de mociones con ese reporte se omite (tres de cada cuatro semanas). Las demás pruebas corren siempre.
- **Umbrales del Senado:** no se cargaron, porque al corte no hay actas de votación del Senado.
- **Primera publicación** (aprobada por el usuario el 11/12/2026): repositorio público https://github.com/Rodasluis/seguimiento-congreso, con `main` y la rama `datos` subidas desde este equipo; GitHub Pages con origen "GitHub Actions" y sitio en https://rodasluis.github.io/seguimiento-congreso/. Antes de subir se reemplazaron en todo el historial las rutas de carpetas locales que aparecían en CLAUDE.md y en el anexo de fuentes.

## Segunda revisión del sitio (14/12/2026)

Pedido del usuario: redacción menos básica y sin explicaciones de lectura; la definición exacta en el recuadro azul; solo un botón "Exportar datos"; menos pestañas (búsqueda dentro de los filtros, sin Descargas); Inicio sin gráficos repetidos, con la explicación de las propuestas y mociones y la metodología resumida.

**Hecho**

- Componentes: la tarjeta muestra la definición y las notas en el recuadro, sin tabla plegable ni botón de imagen; "Exportar datos" descarga el CSV. Nuevo `components/busqueda.js` (Pagefind con depuración de coincidencias difusas).
- Propuestas y Mociones: el campo "Buscar" filtra toda la página por título, número o autor y por el texto completo de las leyes publicadas (Propuestas) o de las mociones (Mociones), con la lista de coincidencias resaltadas.
- Inicio: bicameralidad (Constitución, arts. 90, 102-A y 102-B), ruta de seis pasos de una propuesta y de cinco de una moción, tipos de moción, reglas de firmas y votos, y "Cómo se elaboró este tablero". Cada paso cita artículo y página y muestra su conteo al corte.
- Se eliminaron las páginas Buscar, Descargas y Metodología. La tabla de umbrales pasó a Control político; las bases en Excel se enlazan desde las cabeceras, Inicio y el pie.
- Textos del pipeline y del README que remitían a esas páginas actualizados (sin cambio de definiciones); `docs/indicadores.md` regenerado.
- Verificación: 18 revisiones (9 páginas a 1360 px en modo claro y 390 px en oscuro) sin errores ni desborde; búsquedas de prueba en ambas páginas sin errores, incluida una sin resultados; las tres bases responden; 92 pruebas aprobadas.

## Tercera revisión del sitio (15/12/2026)

Pedido del usuario: un estilo propio (la tipografía y los colores anteriores se parecían a los de un documento generado), menos texto en todas las pestañas y sobre todo en Inicio, página minimalista y moderna, y filtros modernos.

**Hecho**

- Identidad visual: tipografía Geist servida desde el propio sitio (`site/fuentes/`, licencia OFL), interfaz en blanco, negro y grises con un único acento verde esmeralda en los datos; tarjetas planas con borde fino. Paletas validadas con el validador de la guía de visualización en modo claro y oscuro.
- Texto: Inicio pasó a 658 palabras, con las cámaras en cifras, las rutas como pasos numerados y la metodología en apartados plegados. En las demás pestañas la definición exacta, las notas y la fuente completa se abren con el botón ⓘ de cada tarjeta y cifra; a la vista queda una línea corta de fuente, corte y registro oficial.
- Filtros: rejilla con etiqueta sobre cada campo, buscador con icono, control segmentado para Cámara, interruptor en Comparación y fichas de filtros aplicados con "Limpiar filtros".
- Gráficos: un solo color de serie; etiquetas con halo donde cruzan una línea; rótulos de columna inclinados en el mapa de calor cuando no caben; más espacio para los nombres en tarjetas angostas.
- Verificación: 18 revisiones (9 páginas a 1360 px en claro y 390 px en oscuro) sin errores de consola, celdas rotas ni desborde; búsqueda, fichas de filtros, panel ⓘ (también en celular) y controles probados sin errores; las tres bases en Excel responden; 92 pruebas aprobadas.

**Cambia respecto de la segunda revisión**

- La definición ya no está a la vista en un recuadro: se abre con ⓘ. Las barras por bancada ya no llevan un color por bancada.

## Criterio único de publicadas y colores por bancada (15/12/2026)

Pedido del usuario: unificar las cifras de leyes publicadas en un solo criterio y que las barras por bancada tengan un color por bancada.

**Hecho**

- Publicadas: una sola cifra en Inicio, Propuestas, el embudo de "Congreso total" y el Excel (22 en el corte del 15/12/2026: 10 leyes y 12 resoluciones legislativas). Antes Inicio mostraba 22 y Propuestas 17. Decisión y límites en `docs/decisiones/0004-criterio-unico-publicadas.md`; A2 y A6 pasan a la versión 2.
- En "Congreso total", la etapa 4 baja de 69 a 64 y la 5 sube de 17 a 22: las cinco leyes que el Senado recibió de Diputados se cuentan como publicadas y se descuentan de las aprobadas por la cámara.
- El gráfico mensual de publicadas pasó a llamarse "Leyes publicadas en El Peruano, por mes": solo las leyes tienen fecha de publicación en el ADLP.
- Barras por bancada con el color de cada bancada en Propuestas, Mociones y Votaciones; "Multipartidario" y "Sin bancada" en gris. Los siete colores pasan la separación entre vecinos del validador, también para daltonismo.
- Verificación: 18 revisiones de página sin errores ni desborde; la cifra de publicadas comprobada con ocho combinaciones de filtros; 92 pruebas aprobadas y 1 omitida (la comparación con el reporte Excel oficial de mociones, que solo corre en el primer corte del mes).

**No se pudo**

- Enlazar cada registro del Senado con su propuesta de origen en Diputados: el sistema no publica esa referencia.

## Paleta cobalto y coral (15/12/2026)

**Hecho**

- Se prepararon tres paletas con más color (cobalto y coral, violeta y magenta, un color por pestaña) como vistas previas sobre el sitio real, sin publicar ninguna; el usuario eligió "cobalto y coral".
- Azul cobalto en la tarjeta principal de cada página, la Cámara de Diputados en Inicio y las series de un solo color; coral en la pestaña activa, las fichas de filtros aplicados y la segunda serie; fondo y bordes en gris azulado. En Inicio, el Senado y la sesión conjunta llevan su color en tono suave y los pasos numerados de las rutas van en azul.
- Las bancadas cambiaron de color (`pipeline/catalogos/bancadas.csv`). Los votos a favor, las abstenciones y los votos en contra siguen en verde, gris y rojo.
- Verificación: la paleta categórica pasa el verificador en claro y en oscuro (banda de luminosidad, croma, separación entre vecinos también para daltonismo y contraste 3:1 con la superficie); 18 revisiones de página sin errores ni desborde; 12 pruebas de filtros sin errores; 92 pruebas aprobadas y 1 omitida (la comparación con el reporte Excel oficial de mociones).

**No se pudo**

- Nada pendiente.
