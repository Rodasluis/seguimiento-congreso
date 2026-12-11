# Fuentes de datos: verificación (Fase 0)

Fecha de verificación: **11/12/2026**, desde la máquina del proyecto (Windows, Lima). Todas las solicitudes se hicieron con un `User-Agent` identificable (`OFC-tablero-congreso/0.1 …`), una a la vez durante la investigación y con un máximo de 4 simultáneas en el pipeline. El detalle de las fuentes secundarias está en [fuentes-anexo-secundarias.md](fuentes-anexo-secundarias.md).

## Resumen para decidir

| Fuente | Qué usamos | Acceso desde esta máquina | Formato | Cobertura | Estado |
|---|---|---|---|---|---|
| **SMOCIONES** (mociones) | Listado, detalle con firmantes y seguimientos, PDF adjuntos, reporte Excel oficial, padrón de congresistas | `api.congreso.gob.pe/smociones-portal-service`: 200 | JSON (API sin documentar), XLSX, PDF | 2026-2031 (Diputados y Senado) | **Verificada, en uso** |
| **SPLEY** (propuestas legislativas) | Listado con filtros (bancada, proponente, autor principal), dictámenes, autógrafas, periodos | `api.congreso.gob.pe/spley-portal-service`: 200 | JSON (API sin documentar) | 2026-2031 y 2021-2026 | **Verificada, en uso** |
| Exportación Excel de SPLEY | — | 400: exige token de reCAPTCHA | XLSX | — | **No se usa** (control antiautomatización) |
| Detalle de expediente de SPLEY (`/expediente/{token}`) | — | Token cifrado con hora, generado en el navegador | JSON | — | **No se usa** (control de acceso) |
| Visor de sesiones (`service-portal-publico`) | — | 401: requiere autorización | JSON | — | **No se usa** (ver decisión 0002) |
| Asistencias y votaciones del Pleno (`www3…/AsistenciasVotacionesPleno`) | — | Página 200; el listado embebido (`www2…/PlenoComiPerm20112016.nsf`) devolvió un rechazo del cortafuegos (F5) | HTML/PDF | 2011-2026 (unicameral) | **No accesible**; registrado en `data/logs/bloqueos.jsonl` |
| Actas de votación adjuntas a las mociones | Votación nominal y asistencia en las mociones votadas por el Pleno | `api.congreso.gob.pe` (adjuntos de SMOCIONES): 200 | PDF escaneado (requiere OCR) | 2026-2031, solo votaciones de mociones | **Verificada, en uso en la Fase 3** |
| Funcionamiento del Congreso (Área de Estadística Parlamentaria) | Validación de conteos y línea base | `www3.congreso.gob.pe`: 200; `www.` devuelve 404 | PDF | Anual 2021-2022; mensual desde ene-2023; ago-nov 2026 por cámara | **Verificada, en uso en la Fase 4** |
| Resúmenes estadísticos mensuales | Validación de diciembre de 2021 | `www3`: 200 | PDF (1 página) | 2019-2026 | **Verificada** |
| Padrón en las webs de cada cámara | Circunscripción (opcional) | `diputados.congreso.gob.pe`, `senado.congreso.gob.pe`: 200 | HTML con JSON incrustado | 2026-2031 | Verificada, no usada aún |
| Archivo Digital de la Legislación (ADLP) | Leyes del periodo: número, título, fecha de publicación, expediente y PDF de El Peruano | `api.congreso.gob.pe/adlp-visor-service`: 200, sin captcha | JSON (API sin documentar) y PDF con capa de texto | 1904-2026 | **Verificada, en uso desde la Fase 2** |
| Documentos de SPLEY (`/archivo/…`) | Texto de las propuestas | 400: "Token de captcha no proporcionado" | PDF | — | **No se usa** (control antiautomatización) |
| El Peruano / SPIJ | Fecha de publicación | 200 | HTML con datos incrustados | Diario | Parcial; sin API pública ni condiciones de uso localizadas |
| Boletín de pedidos de información | Control político (futuro) | 200 | PDF | 2024-2026 | Verificada, no usada |
| Diario de los Debates | Texto de debates (fase tardía) | 200 | HTML + PDF | 1993-2026 | Verificada, no usada |
| datosabiertos.gob.pe | — | 200; sin conjuntos del Congreso | — | — | Resultado negativo |
| Open Perú | — | No localizada | — | — | No accesible |
| JNE Infogob / ONPE Claridad | Perfil y financiamiento (fase tardía) | Infogob exige correo y captcha; Claridad 403 (Cloudflare) | — | — | No se usa |

**Hosts del Congreso desde esta máquina:** `api.congreso.gob.pe`, `wb2server.congreso.gob.pe` y `www3.congreso.gob.pe` respondieron 200. `wb2server` **no** dio 403 aquí. `www2.congreso.gob.pe` respondió con un rechazo del cortafuegos.

## SMOCIONES (mociones)

Base: `https://api.congreso.gob.pe/smociones-portal-service`. El portal (`wb2server.congreso.gob.pe/smociones-portal`) es una aplicación Angular que llama a estos endpoints; se identificaron leyendo su código público.

| Endpoint | Uso | Notas |
|---|---|---|
| `GET /general/info-filtros-lista-mociones/{D\|S}/2026` | Catálogos: tipos, estados, bancadas y **padrón** (130 diputados, 60 senadores con `congresistaId`, nombre, sexo, bancada) | Trae el DNI de cada congresista: **el pipeline lo descarta antes de guardar** (minimización de datos personales) |
| `POST /mocion/lista-con-filtros` | Listado paginado | `pageSize` ≤ 100. **Corrige el encargo:** sí existe un endpoint de listado; no hace falta recorrer la numeración 1..N |
| `GET /mocion/lista-con-filtros/exporta/{base64(filtro)}` | Reporte Excel oficial "Listado de mociones" | Sin captcha. Se guarda en el primer corte de cada mes (decisión 0003) y, en ese corte, una prueba compara su total con el del pipeline |
| `GET /mocion/{D\|S}/2026/{n}` | Detalle: firmantes (con `congresistaId` y bancada del firmante), retiros de firma, seguimientos con adjuntos | **`seguimientos[]` llega del más reciente al más antiguo**: el texto de la moción es el primer adjunto del seguimiento **más antiguo** (D/86: adjunto 33807; el 34720 del ejemplo del encargo es el acta de archivo) |
| `GET /seguimiento-adjunto/{base64(id)}/pdf` | PDF de cada adjunto | Incluye actas de votación nominal y asistencia escaneadas |

- Cobertura: solo el periodo 2026-2031. Las mociones de 2021-2026 están en otra aplicación (`wb2server…/vll/mociones`), ver Fase 4.
- Corte de la primera descarga: 11/12/2026 11:06 → 1,400 mociones en Diputados (numeración hasta 1,401: hay un número sin moción) y 331 en el Senado; 1,731 detalles descargados, 0 fallidos.
- Frecuencia: en línea (cambia con cada sesión). Condiciones de uso: no publicadas; es un servicio público de solo lectura.

## SPLEY (propuestas legislativas)

Base: `https://api.congreso.gob.pe/spley-portal-service` (versión del backend 3.5.0).

| Endpoint | Uso | Notas |
|---|---|---|
| `GET /periodo-parlamentario` | Periodos y fechas de inicio | 2021-2026 inicia el 22/07/2021 (periodo legislativo desde el 27/07/2021); 2026-2031 inicia el 27/07/2026 |
| `GET /periodo-parlamentario/{periodo}/filtros?codTipoParl={D\|S\|C}` | Estados, autores, bancadas, proponentes, comisiones | Mismos `congresistaId` que SMOCIONES |
| `POST /proyecto-ley/lista-con-filtro` | Listado paginado (≤ 200) | No trae la bancada ni el rol de cada autor: se obtienen con los filtros `grupoParlamentarioId`, `proponenteId` y `congresistaId` + `tipoFirmanteId` (1 Autor principal, 2 Coautor, 3 Adherente) |
| `POST /dictamen/lista-con-filtro` | Dictámenes con fecha y propuestas vinculadas | Permite medir el tiempo de presentación a dictamen |
| `POST /autografa/lista-con-filtro` | Autógrafas con fecha de aprobación | Permite medir el tiempo de dictamen a aprobación |

**Hallazgos que cambian definiciones del encargo:**
- SPLEY **sí identifica al autor principal** (rol "Autor principal"). El indicador de concentración usa ese rol; el primer firmante se muestra solo como comparación.
- El proponente oficial "CÁMARA DE DIPUTADOS - ACTUALIZACIÓN" marca 11 propuestas; la regla "ANTES PL" del título marca 201. Son conceptos distintos y se informan por separado.
- Dos propuestas de Diputados (00052 y 00899) tienen como proponente "Senado de la República" pero las presentaron diputados: se cuentan como propuestas de parlamentarios y se marcan como `proponente_inconsistente`.

**No se usan, a propósito** (regla 6: no eludir controles del servidor; ver [decisiones/0002-controles-de-acceso.md](decisiones/0002-controles-de-acceso.md)):
- `/proyecto-ley/lista-con-filtro/exporta/…` responde "Token de captcha no proporcionado". La exportación a Excel queda como descarga manual opcional.
- `/expediente/{token}`: el token es un JSON con la hora actual cifrado con AES-GCM en el navegador. Replicarlo sería eludir un control. Por eso no hay historial completo de estados por propuesta; los tiempos se calculan con las fechas de dictámenes y autógrafas.

## Archivo Digital de la Legislación (ADLP) — añadido en la Fase 2

Base: `https://api.congreso.gob.pe/adlp-visor-service` (lo usa el visor `wb2server.congreso.gob.pe/adlp-visor`). Verificado el 11/12/2026.

| Endpoint | Uso | Notas |
|---|---|---|
| `GET /ley/leyes?pagina&tam_pagina&tiponorma&nroley1&nroley2` | Listado de normas (1 Ley, 2 Resolución Legislativa, 4 Decreto Ley) | `tiponorma` es obligatorio; los filtros de fecha devolvieron 0 filas, por eso se filtra por número desde la Ley 32600 y luego por fecha de publicación ≥ 27/07/2026 |
| `GET /expediente/ley?numley={n}` | Datos de la ley y enlaces a su expediente en SPLEY | El enlace trae el número y periodo de la propuesta, que se cruza con SPLEY |
| `GET /recurso/obtener-alfresco?nroley={n}` | PDF de El Peruano | Tiene capa de texto. Las leyes 32750, 32751 y 32752 (presupuesto 2027) comparten la misma separata de 84 páginas |

Resultado al corte: 10 leyes publicadas desde el 27/07/2026, todas enlazadas a su propuesta en SPLEY. Las resoluciones legislativas del periodo no figuran todavía en el ADLP.

**Documentos de SPLEY:** `/archivo/uuid/{uuid}` y `/archivo/{id}/pdf` responden 400 "Token de captcha no proporcionado". No se usan (regla 6), así que el buscador no incluye el texto de las propuestas legislativas.

## Votaciones

- `www3.congreso.gob.pe/AsistenciasVotacionesPleno` incrusta un listado en `www2.congreso.gob.pe/Sicr/RelatAgenda/PlenoComiPerm20112016.nsf/new_asistenciavotacion`, que devolvió "The requested URL was rejected" (F5). Se registró y no se insistió.
- El visor de sesiones (`wb2server.congreso.gob.pe/visor-sesiones`) usa `api.congreso.gob.pe/service-portal-publico`, que responde **401** sin credenciales. El cliente web envía una cabecera `Authorization: Basic` con credenciales fijas incrustadas en su código. **No las usamos**: son credenciales que el Congreso no nos dio. Si el OFC quiere esa fuente, debe pedir acceso (por ejemplo, mediante una solicitud de acceso a la información pública).
- **Fuente utilizable:** las actas de votación nominal adjuntas a los seguimientos de las mociones votadas por el Pleno. Traen el voto de cada congresista (Sí, No, Abstención, Ausente, Licencia…) y el resumen por bancada. Las de septiembre son escaneos (requieren OCR en español, Tesseract `spa`); las de noviembre y diciembre son PDF digitales con capa de texto. Cobertura limitada: solo las votaciones de mociones (admisión de interpelaciones, censuras, comisiones). Al corte: 39 adjuntos, 16 PDF distintos, 11 votaciones y 9 pasadas de lista, todas de la Cámara de Diputados. Detalle en la Fase 3 (`docs/fases.md`).
- El adjunto 35180 de S/130 está clasificado como "Asistencia" pero es un oficio ("Caja de Protección y Asistencia Social"): se excluye por su descripción.

## Línea base 2021-2026

- Propuestas: SPLEY cubre el periodo 2021-2026 (`perParId` 2021, `codTipoParl` C) con el mismo API.
- Mociones 2021-2026: `www3.congreso.gob.pe/mocionespresentadas/2021-2026` embebe dos aplicaciones que **no sirven** (verificado el 11/12/2026): `wb2server.congreso.gob.pe/vll/mociones` (su API `/vll/mociones/api/periodo/2021/pageable` responde 500 "SQLGrammarException"; funciona para 2016) y `www4.congreso.gob.pe/mociones/n_mocion2021.asp` (404). **Fuente usada:** el portal actual SMOCIONES, que conserva las 22,957 mociones del periodo con `codTipoParl` "C" y `perParId` 2021 (mismo formato que 2026-2031; acepta `perLegId` para filtrar por periodo anual). El detalle responde en `GET /mocion/C/2021/{n}`.
- SPLEY 2021-2026: 14,864 propuestas en total; el filtro `perLegId` (2021 = 27/07/2021 a 26/07/2022) también funciona en `/dictamen/lista-con-filtro` y `/autografa/lista-con-filtro`, donde filtra por la fecha del dictamen o de la autógrafa.
- Leyes 2021-2026: ADLP `ley/leyes` por rango de números (desde la 31300) y `expediente/ley`. De las 172 leyes publicadas entre el 27/07/2021 y el 26/07/2022, 138 enlazan una propuesta de 2021-2026 (formato `spley-portal/#/congreso/expediente/2021/{n}`); las 34 restantes se publicaron antes del 01/09/2021 y vienen del Congreso anterior.
- Validación: "Funcionamiento del Congreso" 2021-2022 (anual, del 27/07/2021 al 26/07/2022; pp. 8, 22 y 24) y los Resúmenes Estadísticos Mensuales de agosto de 2021 a enero de 2022 y de julio de 2022 (`www3…/GestionInformacionEstadistica/resumenes-estadisticos/`). **No existe un informe acumulado al 10/12/2021**: la validación usa esas ventanas, contadas por fecha de presentación. Las cifras oficiales y sus páginas están en `pipeline/catalogos/validacion_2021.csv`; los PDF se guardan en `.cache/referencias/` (fuera del repositorio).
- En los resúmenes mensuales, el total de mociones es el cuadro "Presentación de mociones de orden del día" y el de propuestas el cuadro "Presentación de proyectos de ley" (en el PDF, el primero y el segundo "Total:" de la página).

## Fechas y escaños

- Instalación 2021-2026: 27/07/2021 (inicio del primer periodo legislativo en SPLEY; nota oficial del Congreso).
- Instalación 2026-2031: 27/07/2026 (instalación de la primera legislatura de ambas cámaras; inicio del periodo en SPLEY).
- Escaños: 130 en 2021-2026; 130 diputados y 60 senadores en 2026-2031 (Ley 31988).

## Normas para firmas y votos requeridos

Catálogo versionado: `pipeline/catalogos/umbrales.csv` (una fila por regla, con artículo, URL y página del PDF). Se aplica en `pipeline/gold/umbrales.py` y se muestra en Metodología, en Control político y en las bases en Excel (hoja Umbrales). Los PDF se guardan en `.cache/referencias/normas/`, fuera del repositorio. Verificado el 11/12/2026.

| Norma | URL | Qué se usa |
|---|---|---|
| Constitución, texto consolidado con la Ley 31988 (bicameralidad) | https://www.leyes.congreso.gob.pe/Documentos/2021_2026/ADLP/Texto_Consolidado/31988-TXM.pdf | Art. 131 (p. 11): la interpelación se presenta con al menos el 15 % del número legal de diputados y se admite con al menos un tercio de los diputados hábiles. Art. 132 (p. 12): la censura se presenta con al menos el 25 % del número legal y se aprueba con más de la mitad del número legal |
| Reglamento de la Cámara de Diputados (2026) | https://www.congreso.gob.pe/wp-content/uploads/2026/07/Reglamento-de-la-Camara-de-Diputados.pdf | Art. 64 (p. 47): quórum de la mitad más uno de los hábiles y definición de hábiles (número legal menos licencias, suspendidos y no incorporados). Art. 100 (p. 69): admisión de las mociones de orden del día y censura a la Mesa Directiva con el 15 % de firmas. Art. 154 (pp. 105-106): interpelación. Art. 157 (p. 108): censura a ministros. Art. 161 (pp. 112-113): comisiones de investigación (admisión con el 35 % de los miembros) |

- **Cifras para la Cámara de Diputados (número legal 130):** interpelación, 20 firmas; censura, 33 firmas y 66 votos para aprobarla; comisión de investigación, 46 votos para admitirla. La admisión de una interpelación y la de las demás mociones dependen de los hábiles de cada sesión, que se leen del acta (con 124 hábiles: 42 votos para una interpelación y 63 para otra moción).
- **Reglas con lectura del tablero** (columna `interpretacion` del catálogo):
  - *Aprobación de una comisión de investigación* (art. 161 a): "Se aprueba con el 45 % de votos", sin decir sobre qué total. El tablero usa los miembros de la Cámara (59 de 130), la base que la oración anterior fija para la admisión. Los integrantes de la comisión no pueden ser la base, porque el presidente de la Cámara los propone después de que el Pleno la aprueba (art. 161 b). Cada votación muestra también la cifra con los hábiles, los presentes y los votos emitidos.
  - *Admisión de las demás mociones de orden del día* (art. 100): "la mayoría de los diputados hábiles" se lee como más de la mitad de los hábiles de la sesión.
  - El art. 64 no resuelve la duda: solo dice que los acuerdos se toman por mayoría simple de los presentes salvo que una norma fije otra mayoría. Los proponentes tampoco coinciden: las mociones D/307 y D/475 copian "45 % de votos" y la D/463 lo lee como "45 % de los miembros hábiles".
- **Validación con votaciones reales:** cada votación con regla se contrasta con el resultado que registra el portal de mociones ese mismo día (admitida o aprobada, o no). Al corte coinciden las 3 admisiones de interpelación (D/86, D/256 y D/1070) y las 3 admisiones de otras mociones (D/186, D/1105 y las D/15, 46, 85 y 90 votadas juntas). Ninguna de las 17 mociones de comisión de investigación se ha votado todavía (16 están en la agenda del Pleno), así que la lectura del 45 % queda sin comprobar; la prueba `test_reglas_explican_el_resultado_del_portal` detendrá la actualización si la primera votación la contradice. El quórum calculado coincide además con las 9 actas de asistencia.
- **Lectura del Reglamento:** el PDF usa una fuente con los códigos de carácter desplazados en 29 posiciones, así que la extracción de texto común devuelve símbolos. Se leyó con PyMuPDF sumando 29 a cada código; las páginas citadas se comprobaron también a la vista.
- **Senado:** su reglamento no se usó porque, al corte, no hay votaciones del Senado en las actas disponibles.
