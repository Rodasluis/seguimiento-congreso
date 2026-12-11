# Propuesta inicial (paso 1): tablero del Congreso 2026-2031

Fecha: 11/12/2026. Estado: **pendiente de visto bueno**. No hay código de producción todavía.

Insumos revisados: el prompt del proyecto, `Base Iniciativas Legislativas 2026-2031 SPLEY 10dic2026.xlsx` (hojas Resumen, Por bancada, Por congresista, Propuestas, Metodología), `Base Mociones 2026-2031 SMOCIONES 11dic2026.xlsx` (Resumen, Control político, Por bancada, Por congresista, Seguimientos, Mociones, Metodología) y dos consultas al API de SMOCIONES (`/actuator/health` y `/mocion/D/2026/86`), ambas con respuesta 200.

---

## 1. Ambigüedades y contradicciones

Ordenadas por impacto. Cada una trae una propuesta; las marcadas con **[decides tú]** cambian una cifra o una definición y necesitan tu respuesta.

### Contradicciones verificadas con los datos

1. **El ejemplo del PDF de la moción apunta al documento equivocado.** El API entrega `seguimientos[]` del más reciente al más antiguo. En la moción D/2026/86, el "primer adjunto del primer seguimiento" es el 34720, que es el acta de "No fue admitida a debate y pasó al archivo". El texto de la moción es el adjunto 33807 (`MOCION - 00086-2026-2031-CD.pdf`), que está en el seguimiento más antiguo.
   *Propuesta:* ordenar por `fecSeguimiento` ascendente; texto de la moción = primer adjunto del seguimiento más antiguo; prueba automática de que su nombre empieza con "MOCION".

2. **Los totales de aceptación de la Fase 1 no se pueden cumplir con datos vivos.** El pipeline descarga lo de hoy; mañana habrá más de 1,393 y 331 mociones.
   *Propuesta:* un modo "corte de referencia" que reconstruye todo desde la copia cruda del 10-11/12/2026 y contra el que corren las pruebas. Las corridas diarias se validan contra el reporte Excel del mismo día, si existe.

3. **El 1,144 no es un reporte oficial y cuenta dos veces 19 propuestas.** Es la suma de tus tres listados. Las 19 propuestas del Senado con proponente "Remitida por Diputados" ya están en el listado de Diputados con otro número (tu propia hoja Metodología lo advierte en la Limitación 2). Además, Diputados marca 44 propuestas como "remitida al Senado" y el Senado solo registra 19.
   *Propuesta:* informar 1,144 **registros** (1,092 + 45 + 7) y **1,125 propuestas únicas** para "Congreso total". La prueba de aceptación compara los registros de cada listado. **[decides tú]**

4. **La etapa 4 tiene dos nombres y no significa lo mismo en el Senado.** El prompt la llama "Aprobado y remitido al Senado" y tu Excel "Aprobado por la cámara". En el Senado no hay remisión al Senado.
   *Propuesta:* usar "Aprobado por la cámara" en todas las cámaras.

5. **La tasa del Senado que superó comisión (40%) mezcla dos grupos distintos.** Las propuestas propias van 10 de 26 (38%). Las remitidas por Diputados van 8 de 19 (42%) y ya pasaron un trámite completo en la otra cámara.
   *Propuesta:* en el Senado, mostrar los dos grupos por separado.

6. **"Superaron comisión" incluye propuestas exoneradas de dictamen.** Una propuesta exonerada llega a la etapa 3 o 4 sin dictamen. Y una archivada después del dictamen no cuenta.
   *Propuesta:* mantener tu definición y aclararlo en "¿Cómo se calcula?". No la cambio sin tu permiso.

7. **"Tiempo mediano de presentación a dictamen y de dictamen a Pleno" no se puede calcular con los Excel.** El listado solo trae el estado actual, sin fechas de cada paso.
   *Propuesta:* este indicador depende de que la Fase 0 encuentre el historial de SPLEY (API o página del expediente). Si no aparece, sale de la Fase 1.

8. **"Leyes publicadas: lista, fecha y origen": SPLEY no trae la fecha de publicación ni el número de ley.** Solo trae el estado "Publicada en el Diario Oficial El Peruano".
   *Propuesta:* en la Fase 1, mostrar la lista y el origen, con la fecha "por verificar". La fecha y el número llegan cuando se valide El Peruano o el Archivo Digital.

9. **El embudo de mociones del prompt (7 etapas) no corresponde a los estados reales.** Hay 27 estados distintos en los seguimientos. Entre ellos: "Admitida a debate", "Fundamentada la moción", "Dado cuenta en el Pleno", "En cuarto intermedio", "Reconsideración", "Concurre ministro", "En comisión", "No aprobada". 11 seguimientos no traen estado. Además, el recorrido no es lineal: un saludo termina al ser "leído" o "tramitado" y nunca pasa por "en agenda".
   *Propuesta:* un catálogo `estados.csv` (estado del portal → estado normalizado → etapa), que te presento para aprobar, con un embudo por categoría:
   - Saludo: presentada → leída o tramitada → retirada.
   - Resto de mociones: presentada → en agenda → admitida o no admitida → aprobada, archivada o retirada.

   **[decides tú]**

10. **"Primera acción (Junta de Portavoces o agenda)" es ambiguo.** "Para ser vista por la Junta de Portavoces" es el estado con el que se presenta la moción, no una acción. Tu Excel cuenta como primera acción solo "En agenda del Pleno" o "Tramitada por acuerdo de la Junta de Portavoces", La mediana de 76 días de los saludos de Diputados se calcula sobre las 226 tramitadas. Deja fuera 136 saludos "Leída en sesión" y 14 retirados por su autor.
    *Propuesta:* primera acción = primer seguimiento posterior a la presentación con un estado distinto de "Para ser vista por la Junta de Portavoces". Esto cambia la cifra de 76 días. **[decides tú]**

11. **La ventana "27 de julio al 10 de diciembre" choca con una actualización diaria.** Según el Reglamento, la primera legislatura dura hasta mediados de diciembre y suele ampliarse, así que el 10/12 parece ser la fecha de corte.
    *Propuesta:* el día 0 es la instalación oficial de cada Congreso (la fecha se verifica con una fuente) y la ventana es "los mismos días transcurridos que hoy". El 10/12 queda como el corte de la primera publicación.

12. **¿Qué denominador usa "por congresista"?** 130 y 190 son escaños legales. Los integrantes en funciones cambian por vacancias, suspensiones y accesitarios, sobre todo en 2021-2026.
    *Propuesta:* dividir por escaños legales y dejar una nota visible.

13. **El selector de cámara choca con "Comparar con 2021-2026".** Si eliges "Diputados" y pulsas comparar, la regla D prohíbe comparar por cámara.
    *Propuesta:* al pulsar comparar, el selector pasa a "Congreso total" con un aviso.

### Contradicciones de operación

14. **La acción diaria no puede actualizar las propuestas si SPLEY no tiene API.** Las exportaciones de Excel son manuales. Además, las máquinas de GitHub Actions salen por IP de nube y el cortafuegos del Congreso ya bloquea `wb2server` en algunos entornos. La regla 6 prohíbe eludir ese bloqueo.
    *Propuesta:* en la Fase 0, probar el acceso desde una máquina de GitHub. Si está bloqueado, el pipeline corre en tu PC (con el Programador de tareas de Windows) y sube solo `gold/`; la acción de GitHub solo reconstruye el sitio.

15. **"Datos crudos inmutables" sin subir datos crudos a Git.** La regla 8 no incluye los JSON crudos y la regla 6 pide descarga incremental. Pero una acción de GitHub empieza cada día con una máquina vacía, sin la copia anterior.
    *Propuesta:* guardar en una rama `datos` (o en un Release diario) un JSON comprimido por día, solo con las mociones nuevas o que cambiaron. Una copia completa ronda los 9 MB y las diarias, mucho menos. **[decides tú]**

16. **Faltan las exportaciones originales.** La carpeta tiene tus bases consolidadas, que ya llevan columnas calculadas. No tiene los "Listado de proposiciones legislativas" de Diputados y del Senado, el archivo de iniciativas del Congreso (hoja 2026-2031), los "Listado de mociones" de ambas cámaras ni el Excel de iniciativas 2021-2031. Por la regla 5, esos archivos son la capa `raw/`.
    *Propuesta:* tus bases consolidadas pasan a `tests/fixtures/referencia/` como valores esperados.

17. **El prompt pide Python 3.12 y `make`, pero en esta máquina hay Python 3.14 y no hay `make` ni `uv`.**
    *Propuesta:* instalar `uv`, que maneja Python 3.12 sin tocar el 3.14. El pipeline tendría un punto de entrada multiplataforma (`python -m pipeline all` y `python -m pipeline test`) y un `Makefile` delgado para Linux y la CI. **[decides tú: instalar uv]**

### Definiciones abiertas menores

18. **Las bancadas tienen nombres distintos según la fuente.** SPLEY dice "Juntos Por El Perú" y "Partido Del Buen Gobierno"; SMOCIONES dice "Juntos por el Perú" y "Partido del Buen Gobierno". "Multipartidario" no es una bancada y hay una moción "Sin bancada en el portal".
    *Propuesta:* un catálogo `bancadas.csv` con nombre canónico, variantes y color. "Multipartidario" se muestra aparte y no entra en comparaciones entre bancadas.

19. **No hay una fuente para el padrón de congresistas.** SMOCIONES trae un `congresistaId`, pero SPLEY solo trae nombres en mayúsculas, así que el cruce por nombre puede confundir homónimos.
    *Propuesta:* buscar en la Fase 0 el padrón oficial (páginas de Diputados y del Senado, o un API). Hasta entonces, el cruce se hace por nombre normalizado y los casos dudosos se registran en un log.

20. **"Invitaciones a ministros y asistencia": ¿asistencia de quién?**
    *Propuesta:* se refiere a si el ministro concurrió, según el estado "Concurre ministro" del seguimiento.

21. **"0 errores de fórmula".** El pipeline no genera Excel con fórmulas.
    *Propuesta:* leerlo como "0 errores de validación y de carga". Si quieres además una exportación a Excel auditable con fórmulas, como tus bases, dímelo.

22. **"Reingresos: propuestas que repiten una anterior" puede leerse en sentido amplio.**
    *Propuesta:* usar tu regla: el título contiene "ANTES PL" (actualización acordada por la Junta de Portavoces). No intento detectar textos parecidos.

### Hallazgos útiles

- Los seguimientos de las mociones votadas traen PDF de **asistencia y votación del Pleno** (por ejemplo, "ASISTENCIA SESIÓN PLENO-DIPUTADOS…" en la moción D/2026/86). Pueden servir como fuente para el bloque C si `AsistenciasVotacionesPleno` no cubre 2026-2031.
- El texto del seguimiento trae los votos en un formato fácil de leer ("31 VOTOS A FAVOR, 62 VOTOS EN CONTRA Y 17 ABSTENCIONES").
- Observable Framework: en la Fase 0 verifico que siga mantenido y que compile con Node 26 antes de comprometerme con él.

---

## 2. Estructura de carpetas

```
seguimiento-congreso/
├── CLAUDE.md                      reglas del proyecto
├── README.md                      metodología, cómo citar, cómo correr
├── LICENSE                        código (propuesta: MIT)
├── LICENSE-DATOS.md               datos derivados (propuesta: CC BY 4.0)
├── Makefile                       envoltura de "python -m pipeline …" para Linux y CI
├── pyproject.toml, uv.lock        Python 3.12 fijado
├── .github/workflows/
│   ├── actualizar.yml             diaria: datos → gold → sitio; falla si cambia un esquema
│   └── pruebas.yml                en cada cambio: python -m pipeline test
├── docs/
│   ├── 00-propuesta-inicial.md    este documento
│   ├── fuentes.md                 Fase 0: cada fuente verificada, con fecha
│   ├── indicadores.md             diccionario de indicadores (definición exacta, versión)
│   ├── metodologia.md
│   ├── limitaciones.md
│   └── decisiones/                una nota corta por decisión (qué, por qué, fecha)
├── pipeline/
│   ├── __main__.py                all | descargar | silver | gold | test | referencia
│   ├── config.py                  hosts, límites (4 conexiones), User-Agent, rutas
│   ├── http.py                    cliente cortés: reintentos con espera creciente, caché, registro de 403
│   ├── fuentes/
│   │   ├── smociones.py           recorrido 1..N tolerante a 404 sueltos, incremental
│   │   ├── spley.py               API si existe; si no, cargador de Excel
│   │   └── excel.py               lector de los reportes del portal
│   ├── esquemas/                  contratos por fuente; si cambian, la corrida falla con mensaje claro
│   ├── catalogos/                 estados.csv, tipos_mocion.csv, bancadas.csv (editables, revisables)
│   ├── silver/                    una función por tabla
│   ├── gold/                      un módulo por indicador
│   └── pdf/                       Fase 2: descarga por hash, texto u OCR, Markdown
├── tests/
│   ├── fixtures/referencia/       tus bases del 10-11/12/2026 como valores esperados
│   └── test_*.py
├── data/
│   ├── raw/                       inmutable, con fecha en el nombre (dónde se guarda: punto 15)
│   │   ├── smociones/2026-12-11/D/00086.json
│   │   └── spley/2026-12-10/listado_diputados.xlsx
│   ├── silver/*.parquet
│   ├── gold/*.json                lo único que lee el sitio
│   └── logs/                      conteo de filas por tabla y por corrida
├── content/                       Fase 2: mociones/*.md, leyes/*.md con encabezado YAML
├── site/                          Observable Framework
│   ├── observablehq.config.js
│   └── src/
│       ├── index.md               6 a 8 indicadores clave, selector de cámara, comparar
│       ├── propuestas.md          embudo, bancadas, autoría
│       ├── mociones.md            saludos, embudo, tiempos, cola de la Junta
│       ├── control-politico.md    interpelaciones, censuras, comisiones
│       ├── congresistas/[id].md   ficha por congresista
│       ├── buscar.md              Fase 2
│       ├── metodologia.md
│       ├── data/                  cargadores que leen data/gold
│       └── components/            gráfico con "Descargar imagen" y "Descargar datos",
│                                  "¿Cómo se calcula?", pie de página con aviso de independencia
└── .cache/                        PDF y respuestas HTTP (ignorada por Git)
```

---

## 3. Tablas silver

Convenciones:
- `camara` toma los valores `D` (Diputados), `S` (Senado) y `C` (Congreso en sesión conjunta, serie -CR).
- Las fechas son `date`; las fechas con hora son `timestamp` con zona America/Lima.
- Toda tabla lleva `corte_id`, que apunta a `cortes`, para cumplir la regla 3.
- Los textos se guardan como vienen; los valores normalizados llevan el sufijo `_norm`.

Al listado del prompt le agrego cinco tablas: `adjuntos`, `autores`, `bancadas`, `cortes` y `votos`. Las razones van en cada tabla.

### `cortes`: una fila por descarga o archivo ingerido
Esta tabla hace auditable cualquier cifra: dice de qué archivo y de qué hora sale.

| columna | tipo | origen y nota |
|---|---|---|
| corte_id | str | p. ej. `smociones-api-2026-12-11T09:07` |
| fuente | str | `smociones_api`, `smociones_excel`, `spley_excel`, `spley_api`, … |
| fecha_hora_corte | timestamp | hora de la descarga o la del reporte ("generado el …") |
| archivo_raw | str | ruta en `data/raw/` |
| sha256 | str | hash del archivo crudo |
| filas | int | registros leídos |
| esquema_hash | str | huella de las columnas o campos; si cambia, la corrida falla |

### `mociones`: una fila por moción

| columna | tipo | origen y nota |
|---|---|---|
| mocion_id | int | `mocionId` (clave) |
| camara | str | D o S |
| numero | int | `mocionNum` |
| codigo | str | `mocion` (`00086-2026-2031-CD`) |
| periodo, legislatura | str | `desPerParAbrev`, `desLegis` |
| fecha_presentacion | date | `fecPresentacion` |
| tipo_portal | str | `desTipoMocion`, sin cambios |
| categoria | str | catálogo `tipos_mocion.csv` (las 6 categorías de tu Excel) |
| es_saludo | bool | categoria = Saludo |
| sumilla | str | `sumilla` |
| estado_portal | str | `desEstadoMocion` |
| estado_norm, etapa_embudo | str | catálogo `estados.csv` (punto 9) |
| bancada_portal | str | `desGpar` de la moción |
| bancada_id | str | catálogo `bancadas.csv` |
| bancada_primer_firmante_id | str | `desGpar` del primer firmante (difiere en unas 44 mociones) |
| n_firmantes | int | largo de `firmantes[]` (se usa el JSON, no el Excel) |
| n_retiros_firma | int | largo de `firmantesRetiroFirma[]` |
| registro_unico | str | `observacion` (p. ej. `RU-4057-CD RU-9712-CD`) |
| n_seguimientos, n_agrupados, n_docs_despacho, n_docs_anexos | int | largos de las listas |
| fecha_primera_accion, dias_hasta_primera_accion | date, int | definición pendiente (punto 10) |
| fecha_ultimo_movimiento, dias_sin_movimiento | date, int | al corte |
| url_portal, url_api | str | enlaces al registro oficial |
| corte_id | str | |

### `seguimientos`: una fila por movimiento de una moción

| columna | tipo | origen y nota |
|---|---|---|
| seguimiento_id | int | `seguimientoId` (clave) |
| mocion_id | int | |
| orden | int | 1 = el más antiguo (el API los entrega al revés) |
| fecha_hora, fecha | timestamp, date | `fecSeguimiento` |
| estado_portal | str | puede venir vacío (11 casos) |
| estado_norm | str | catálogo |
| detalle | str | texto libre |
| es_presentacion, es_primera_accion | bool | |
| votos_favor, votos_contra, abstenciones | int (puede faltar) | extraídos del `detalle`; vacíos si el texto no los trae |
| resultado_votacion | str (puede faltar) | admitida, no admitida, aprobada o no aprobada, según el texto |
| n_adjuntos | int | `adjuntos` puede venir `null` |
| flag_migrado | bool | `flagMigrado` |
| corte_id | str | |

### `adjuntos`: una fila por archivo adjunto de un seguimiento
Una tabla propia porque la Fase 2 la necesita para el control de descargas por hash.

| columna | tipo | origen y nota |
|---|---|---|
| adjunto_id | int | `seguimientoAdjuntoId` (clave) |
| seguimiento_id, mocion_id | int | |
| descripcion, nombre_archivo, uuid, enlace | str | |
| activo | bool | |
| url_pdf | str | `/seguimiento-adjunto/{base64(id)}/pdf` |
| es_texto_mocion | bool | primer adjunto del seguimiento más antiguo |
| tipo_adjunto | str | texto de la moción, acuerdo, votación, asistencia u otro (heurística sobre el nombre, revisable) |
| pdf_sha256, pdf_bytes, pdf_metodo | str, int, str | se llenan en la Fase 2 (`texto` u `ocr`) |

### `firmantes`: una fila por firma en una moción

| columna | tipo | origen y nota |
|---|---|---|
| mocion_id, firmante_id | int | clave compuesta |
| orden, es_primer_firmante | int, bool | posición en `firmantes[]` |
| congresista_id | int | `congresistaId` |
| nombre_portal | str | `nombre` |
| tipo_firmante_id | int | significado por confirmar (en la muestra todos valen 1) |
| bancada_firmante, bancada_id | str | `desGpar` del firmante |
| sexo | str | `sexo` |
| retiro_firma | bool | aparece en `firmantesRetiroFirma[]` |
| corte_id | str | |

### `propuestas`: una fila por registro de un listado de SPLEY

| columna | tipo | origen y nota |
|---|---|---|
| propuesta_id | str | número completo (`01092-2026-2031-CD`) (clave) |
| camara | str | D, S o C |
| numero | int | |
| periodo | str | |
| fecha_presentacion | date | |
| titulo | str | sin cambios |
| tipo | str | Ley, Resolución legislativa o Cuenta General (tu regla sobre el título) |
| estado_spley | str | sin cambios |
| etapa, etapa_nombre | int, str | 1 a 6 (tu agrupación) |
| supero_comision | bool | etapa 3, 4 o 5 |
| proponente | str | campo crudo |
| tipo_proponente | str | Parlamentario, Poder Ejecutivo, Otras instituciones o Remitida por Diputados |
| bancada_listado, bancada_id | str | campo Grupo Parlamentario y catálogo |
| n_autores | int | |
| primer_firmante, primer_firmante_id | str, int | primer nombre de Autores; id por cruce con `congresistas` |
| es_reingreso, pl_anterior | bool, str | "ANTES PL …" y el número extraído |
| propuesta_origen_id | str | en las remitidas al Senado, el número -CD de origen si se puede enlazar |
| es_duplicado_bicameral | bool | sale del "Congreso total" (punto 3) |
| url_expediente | str | enlace al registro oficial |
| corte_id | str | |

### `autores`: una fila por autor de una propuesta
Una tabla propia porque el indicador de concentración y la ficha por congresista la necesitan.

| columna | tipo | origen y nota |
|---|---|---|
| propuesta_id, orden | str, int | clave compuesta |
| nombre_listado | str | sin cambios |
| congresista_id | int | por cruce de nombre normalizado; los dudosos van a un log |
| es_primer_firmante | bool | orden = 1 |
| marca_p | bool | la "(P)" del Excel; solo informativa, no identifica al autor |
| corte_id | str | |

### `congresistas`: una fila por congresista del periodo

| columna | tipo | origen y nota |
|---|---|---|
| congresista_id | int | `congresistaId` de SMOCIONES; si alguien no aparece ahí, se le asigna un id propio estable |
| nombre_canonico | str | `Apellidos, Nombres` |
| nombre_clave | str | sin tildes y en mayúsculas, para los cruces |
| variantes_nombre | list | cómo aparece en cada fuente |
| camara, periodo, sexo | str | |
| bancada_actual_id | str | |
| circunscripcion | str | fuente por verificar (Fase 0) |
| url_perfil | str | |
| fuente_padron, corte_id | str | |

### `bancadas`: catálogo versionado (no se descarga)

| columna | tipo | nota |
|---|---|---|
| bancada_id | str | slug |
| nombre_canonico | str | |
| variantes | list | todas las grafías vistas |
| es_bancada | bool | falso para Multipartidario y Sin bancada |
| color_hex, patron | str | paleta validada para daltonismo, más una trama para no depender del color |
| orden | int | orden fijo en las leyendas |

### `votaciones` y `votos`: Fase 3, si se valida una fuente

- `votaciones`: `votacion_id`, `camara`, `fecha_hora`, `sesion`, `asunto`, `tipo`, `resultado`, `a_favor`, `en_contra`, `abstenciones`, `presentes`, `quorum`, `url_fuente`, `corte_id`.
- `votos`: `votacion_id`, `congresista_id`, `voto` (Sí, No, Abstención, Ausente, Licencia, …), `bancada_id_en_fecha`. La bancada a la fecha del voto permite medir cambios de bancada.

---

## 4. Los 10 primeros indicadores

Todos se pueden construir con las dos fuentes que ya tienes. La última columna trae el valor de tu Excel, que sirve como prueba de aceptación en el corte de referencia.

| # | Indicador | Definición exacta | Se desagrega por | Valor de referencia |
|---|---|---|---|---|
| A1 | Propuestas presentadas | Registros del listado SPLEY del periodo 2026-2031 con fecha de presentación hasta el corte. "Congreso total" = D + S sin las remitidas por Diputados + C | cámara, mes, tipo de proponente, bancada | D 1,092 · S 45 (26 propias, 19 remitidas) · C 7 |
| A2 | Embudo de propuestas | Número y % de propuestas en cada etapa 1 a 6 según su estado actual | cámara, bancada, tipo | D: 40 / 828 / 52 / 59 / 1 / 112 |
| A3 | Tasa que superó la comisión | (etapas 3 + 4 + 5) / presentadas | cámara (S: propias y remitidas por separado), bancada (solo parlamentarios) | D 10.3% (112/1,092) · S 40.0% (18/45): propias 10/26, remitidas 8/19 |
| A4 | Proporción de reingresos | Propuestas con "ANTES PL" en el título / presentadas | cámara, bancada | D 18.4% (201/1,092) · S 0 · C 0 |
| A5 | Concentración de la autoría | Menor número de congresistas que, como primer firmante, suman al menos el 50% de las propuestas de parlamentarios. Con el aviso de que la "(P)" no identifica al autor | cámara | por calcular |
| A6 | Publicadas en El Peruano | Propuestas en la etapa 5: lista con tipo y origen (fecha y número de ley pendientes de validar) | tipo, origen | 21: 9 leyes, 11 resoluciones legislativas, 1 Cuenta General |
| B1 | Proporción de mociones de saludo | Mociones de categoría Saludo / mociones presentadas | cámara, bancada del portal, mes | D 88.6% (1,234/1,393) · S 90.9% (301/331) |
| B2 | Embudo de mociones | Mociones por etapa según el catálogo de estados aprobado (punto 9), con embudos separados para saludos y para el resto | cámara, categoría, bancada | catálogo por aprobar |
| B3 | Espera en la Junta de Portavoces | Mociones ya atendidas: mediana de días entre la presentación y la primera acción. Pendientes: cuántas son, y la mediana y el percentil 90 de los días transcurridos hasta el corte | cámara, saludo o resto | mediana del saludo en D: 76 días (n = 226; cambia según el punto 10) · pendientes en D: 887 |
| B4 | Interpelaciones y censuras | Una fila por caso: línea de tiempo de estados, resultado (admitida, no admitida, archivada por votación o por retiro de firmas) y votos, si el seguimiento los trae | cámara, tipo | 9 casos en D (7 interpelaciones, 2 censuras), 0 en S; p. ej. D/86: no admitida por 31 a favor, 62 en contra y 17 abstenciones |

Vienen después:
- Tiempo de presentación a dictamen (depende de la Fase 0).
- Días en agenda de las comisiones de investigación y especiales.
- Invitaciones a ministros y si concurrieron.
- El mapa de calor por mes y bancada (sale de A1 y B1 sin trabajo nuevo).

---

## 5. Lo que necesito de ti para empezar la Fase 0

1. Tu visto bueno, o tus cambios, a la estructura, las tablas y los 10 indicadores.
2. Tus decisiones en los puntos 3 (1,125 propuestas únicas), 9 (embudo de mociones), 10 (primera acción) y 15 (dónde guardar los datos crudos).
3. Permiso para instalar `uv` (punto 17).
4. Las exportaciones originales de Excel en esta carpeta (punto 16).
5. Para más adelante (Fase 5): en qué cuenta u organización de GitHub va el repositorio y si será público.
