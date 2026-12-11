# Fase 0: verificación de fuentes para el tablero del Congreso 2026-2031 frente a 2021-2026

**Fecha de verificación:** 11/12/2026
**Máquina de prueba:** Windows + Git Bash, `curl 8.23.0`. Todas las solicitudes se hicieron con `-A "OFC-tablero-congreso/0.1 (investigacion de fuentes; uso no comercial)" -m 30`, una a la vez y con una pausa de alrededor de 1 s.
**Alcance:** en este informe no se evalúan SPLEY, SMOCIONES ni "AsistenciasVotacionesPleno", que revisa el solicitante.

**Convenciones**
- **[V]** = verificado con una solicitud real desde esta máquina (se indica el código HTTP).
- **[B]** = solo visto en buscador o en fuentes secundarias, sin solicitud propia.
- **[I]** = inferido (por ejemplo, la frecuencia de actualización a partir de las fechas publicadas).

---

## Tabla resumen

| # | Fuente | URL | HTTP desde esta máquina | Formato | Cobertura | Uso en el proyecto | Estado |
|---|---|---|---|---|---|---|---|
| 1 | Funcionamiento del Congreso (Área de [Investigación y] Estadística Parlamentaria) | https://www3.congreso.gob.pe/GestionInformacionEstadistica/congreso-cifras/funcionamiento-congreso/ | 200 (índice); 200 (PDF); **404 en `www.`** | HTML (índice) + PDF tabulares | 2021-22: solo anual al 26/07/2022. Mensuales desde ene-2023 hasta jul-2026. 2026-27: ago-nov 2026, por cámara | Fuente principal de cifras oficiales agregadas: PL, mociones, pedidos, sesiones y horas | **Verificada** |
| 1b | Resúmenes estadísticos (mensuales, infografía) | https://www3.congreso.gob.pe/GestionInformacionEstadistica/resumenes-estadisticos/ | 200 | HTML + PDF (1 página) | 2019-2026, incluye dic-2021; set-nov 2026 por cámara | Corte mensual de dic-2021 (el más cercano a 10/12/2021) | **Verificada** |
| 1c | Indicadores históricos / Pleno y Comisión Permanente / Publicaciones | `.../congreso-cifras/indicadores-historicos/`, `.../pleno-comision-permanente/`, `.../GestionInformacionEstadistica/publicaciones/` | 200 / 200 / 200 | HTML + PDF; algunos tableros Power BI | 2021-2026 acumulados; 2026-27 por cámara | Acumulados del periodo y carpetas temáticas (leyes, insistencias, censuras) | **Verificada** (índices) |
| 2 | Mociones presentadas 2021-2026 | https://www3.congreso.gob.pe/mocionespresentadas/2021-2026 | 200 (`www.` → 404) | HTML con iframe a una SPA Angular (`wb2server.congreso.gob.pe/vll/mociones/#/periodo/2021`) | 2021-2026 (y 2005-2021) | Equivale a SMOCIONES (fuera de alcance) | **Parcial** |
| 3 | Autógrafas y ADLP | https://www3.congreso.gob.pe/proyectosAprobados-autografas/ · https://wb2server.congreso.gob.pe/adlp-visor/ · https://leyes.congreso.gob.pe/ | 200 / 200 / 200 | HTML; SPA Angular; ASP.NET WebForms (POST) | Desde 1904 hasta la fecha | Número y título de la ley. El PL de origen está en SPLEY y en PDF del Área de Estadística | **Parcial** (sin API documentada) |
| 4 | Boletín Trimestral Especial de Pedidos de Información | https://www3.congreso.gob.pe/boletin-trimestral-pedidos-informacion/ | 200; PDF 200 | HTML + PDF | 2024 (I-IV), 2025 (I-IV), 2026 (I-II) | Control político: pedidos de información | **Verificada** |
| 5 | Open Perú (civic tech) | No localizada | `openperu.pe` 200 (agencia de viajes, no relacionada); `openperu.com` 200 (dominio estacionado); LinkedIn 999 | Desconocido | Según su anuncio: PL 2021-2026 y 2026-2031, más votaciones 2021-2026 [B] | Posible contraste de votaciones | **No accesible / no localizada** |
| 6 | El Peruano: búsqueda de normas legales | https://busquedas.elperuano.pe/ | 200 | HTML con datos incrustados (React Router); PDF; sitemap XML diario | Normas legales (NL) diarias | Fecha de publicación y texto de la ley | **Parcial** (sin API JSON pública documentada) |
| 6b | SPIJ (MINJUSDH) | https://spij.minjus.gob.pe/ | 200 (redirige por meta-refresh a una SPA) | SPA | Legislación nacional | Respaldo | **Parcial** |
| 7 | JNE Infogob / Voto Informado; ONPE Claridad | https://infogob.jne.gob.pe/BaseDatos · https://votoinformado.jne.gob.pe/ · https://claridad.onpe.gob.pe/ | 200 / 200 / **403** | Formulario con correo y captcha (Infogob); SPA (Voto Informado); bloqueo de Cloudflare (Claridad) | Elecciones congresales históricas. EG 2026 no confirmada | Datos electorales de los electos | **Parcial / Claridad no accesible** |
| 8 | Diario de los Debates y actas | https://www3.congreso.gob.pe/diariodebates/diariodebates/ · https://senado.congreso.gob.pe/sesiones_del_pleno/ · https://diputados.congreso.gob.pe/sesiones-del-pleno/ | 200 / 200 / 200 | HTML (Lotus Domino en `www2`) + PDF | 1993-2026 (unicameral); 2026-2031 en los portales de cada cámara | Sesiones, temas tratados, transcripciones | **Verificada** (pleno); actas de comisiones 2026: **parcial** |
| 9 | datosabiertos.gob.pe | https://www.datosabiertos.gob.pe/ | 200; API CKAN → 404 | DKAN (HTML) | No hay conjuntos del Congreso | Ninguno directo | **Verificada (resultado negativo)** |
| 10 | PUCP, *Poder congresal en el Perú: balance a la mitad del periodo 2021-2026* | https://gobierno.pucp.edu.pe/wp-content/uploads/2024/08/poder-congresal.pdf | 200 (HEAD, 6,2 MB) | PDF | 2021 hasta la 1.ª legislatura de 2023 | Definiciones de indicadores (cohesión, participación, etc.) | **Verificada** |
| 11 | Fechas de instalación y número de escaños | comunicaciones.congreso.gob.pe (notas oficiales); El Peruano (Ley 31988) | 200 | HTML | 2021 y 2026 | Hitos del eje temporal y denominadores | **Verificada** (130 en 2021: [B] para el texto constitucional) |
| 12 | Padrón 2026-2031 (diputados y senadores) | https://diputados.congreso.gob.pe/diputado/ · https://senado.congreso.gob.pe/senador/ | 200 / 200 | HTML con **JSON incrustado** (130 y 60 registros); REST de WP sin campos de grupo ni distrito | 2026-2031 | Padrón base con grupo y circunscripción | **Verificada** |

---

## Observaciones transversales

1. **Migración de `www` a `www3` [V].** `www.congreso.gob.pe` es ahora un sitio WordPress ("Parlamento Peruano"). Las rutas heredadas, como `/GestionInformacionEstadistica/...`, `/mocionespresentadas/...` y `/Docs/DGP/...pdf`, devuelven **404** en `www.`. Las mismas rutas funcionan en **`www3.congreso.gob.pe`**. Ejemplo: `jul-25-funcionamiento-congreso.pdf` devuelve 404 en `www` y 200 (3,2 MB) en `www3`. Los buscadores todavía indexan muchas URL con `www.`, que ya no sirven. **Conviene normalizar a `www3` en el *scraper*.**
2. **Nuevos sitios por cámara [V]:** `diputados.congreso.gob.pe` y `senado.congreso.gob.pe`, ambos en WordPress con `wp-json` expuesto.
3. **Aplicaciones SPA en `wb2server.congreso.gob.pe`** (ADLP, mociones, pedidos, visor de sesiones). Sus backends no están documentados. En la Fase 1 habría que revisarlos con las herramientas de red del navegador y respetar la cortesía.
4. **Bloqueos:** `claridad.onpe.gob.pe` devolvió **403** con un reto de Cloudflare ("Just a moment..."). `resultadoelectoral.onpe.gob.pe` devolvió **202 con cuerpo vacío**. No se intentó eludir ninguno de los dos. Ningún host `*.congreso.gob.pe` devolvió 403.
5. **Calidad de datos en los PDF:** hay erratas de fecha ("27/07/2025" en lugar de 2026), totales que no cuadran entre tablas (ver §1) y cambios de categorías entre periodos. Hace falta una capa de validación.

---

## 1. "Funcionamiento del Congreso" (Área de Estadística Parlamentaria)

**Página índice confirmada [V, 200]:**
https://www3.congreso.gob.pe/GestionInformacionEstadistica/congreso-cifras/funcionamiento-congreso/
(página padre: https://www3.congreso.gob.pe/GestionInformacionEstadistica/congreso-cifras/ [V, 200])

**Directorio de los PDF:** `https://www3.congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/funcionamiento-congreso/`. El listado del directorio no es navegable: `www.` → 404. Los PDF solo se obtienen desde el índice HTML.

**Patrón de nombres [V]**, poco regular:
- 2023-2026 (unicameral): `{mes}-{aa}-func-congreso.pdf`, `{mes}-{aa}-funcionamiento-congreso.pdf` y `{mes}-{aa}-funcionamiento-del-congreso.pdf`. Hay variantes: `funcio-`, `fun-`, `funcion-del-`, `enero-2024-...`, `func-del-congreso-dic-23.pdf`.
- Cortes a mitad de mes: `jun-15-25-...`, `dic-15-25-...` y `jun-15-26-...`, que coinciden con el cierre de legislatura (15/06 y 15/12).
- 2026-2031 (bicameral): `{mes}-26-funcionamiento-diputados.pdf` y `{mes}-26-funcionamiento-senado.pdf`.
- Meses: `ene, feb, mar, abr, may, jun, jul, ago, set|sep, oct, nov, dic`.
- Anual 2021-2022 (fuera del subdirectorio): `/files/funcionamiento-congreso-2021-2022.pdf`.
- **Recomendación:** extraer los enlaces del HTML del índice en lugar de construir las URL.

**Meses disponibles según el índice (11/12/2026) [V]:**

| Periodo anual | Archivos (fecha de corte) |
|---|---|
| 2021-2022 | **Solo el anual** `funcionamiento-congreso-2021-2022.pdf` (al 26/07/2022). **No hay mensuales.** |
| 2022-2023 | ene, feb, mar, abr, may, jun y jul-2023. **No hay ago a dic de 2022.** |
| 2023-2024 | ago, set, oct, nov y dic-2023; ene a jul-2024 |
| 2024-2025 | ago a dic-2024; ene a may-2025; jun-15-2025; jun-2025; jul-2025 (26/07) |
| 2025-2026 | ago a nov-2025; dic-15-2025; dic-2025; ene a may-2026; jun-15-2026; jun-2026; jul-2026 (26/07) |
| 2026-2027 (Diputados) | ago, set, oct y nov-2026 (corte 30/11/2026; Last-Modified 04/12/2026) |
| 2026-2027 (Senado) | ago, set, oct y nov-2026 |

- **[V] Comprobación en Wayback (CDX):** los PDF archivados de `files/func*` empiezan en ene-2023. No hay archivos `dic-21`, `ago-22` ni similares. **No existe un informe "Funcionamiento" con corte en diciembre de 2021.**
- **[I] Frecuencia:** mensual, publicada unos 4 días después del cierre de mes, con cortes adicionales al 15/06 y al 15/12. Es probable que aparezca un `dic-15-26` tras el cierre de la 1.ª legislatura 2026-27.

**Productos relacionados en la misma área [V]:**
- **Resúmenes estadísticos (mensuales):** https://www3.congreso.gob.pe/GestionInformacionEstadistica/resumenes-estadisticos/ (200).
  - 2021: `/files/resumen2021/26-8-21-r-agosto-2021-old.pdf`, `30-09-21-resumen.pdf`, `resumen-octubre-2021-1a.pdf`, `resumen-noviembre-2021.pdf` (Last-Modified **09/12/2021**) y **`31-12-21-r-diciembre.pdf`** (Last-Modified 13/01/2022).
  - 2022: `/files/comunicados21-22/resumen2022/...`.
  - 2026-27: `/files/resumen24/resumen-{mes}-2026-{diputado|senado|congreso}.pdf`.
- **Indicadores históricos** (acumulados del periodo: función legislativa, control político y funciones especiales): `/files/historicos/26-07-22-h-func-*.pdf`, `/files/historicos-26/{mes}-26-hist-*.pdf`.
- **Pleno y Comisión Permanente:** `/files/pleno_del_congreso/pleno-y-comis-permanente-21-22.pdf`, `nov-26-pleno-{diputados|senado|del-congreso}.pdf`.
- **"Reporte de Gestión de Proyectos de Ley 2021-2026"** (`/Docs/DGP/DIDP/RGPL.php`), **Normas publicadas** (`RNP.php`), **Dictámenes** (`RD.php`) y **Acusaciones constitucionales** (`RAC.php`) [V, 200]. Son iframes de **Power BI**, sin descarga directa.

### Muestras descargadas (6,0 MB en total)

| Archivo local | URL de origen | Páginas | Corte |
|---|---|---|---|
| `<carpeta de trabajo local, no publicada>/fase0_fuentes/muestras/31-12-21-r-diciembre.pdf` | https://www3.congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/resumen2021/31-12-21-r-diciembre.pdf | 1 | Mes de diciembre de 2021 (flujo del mes, **no acumulado**) |
| `<carpeta de trabajo local, no publicada>/fase0_fuentes/muestras/funcionamiento-congreso-2021-2022.pdf` | https://www3.congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/funcionamiento-congreso-2021-2022.pdf | 40 | 27/07/2021 al 26/07/2022 (anual) |
| `<carpeta de trabajo local, no publicada>/fase0_fuentes/muestras/nov-26-funcionamiento-diputados.pdf` | https://www3.congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/funcionamiento-congreso/nov-26-funcionamiento-diputados.pdf | 20 | 27/07/2026 al 30/11/2026 (Cámara de Diputados) |

- No se descargó la versión del Senado de nov-2026 (`nov-26-funcionamiento-senado.pdf`). Se verificó con HEAD: 200, 1,5 MB.
- Los textos extraídos con pymupdf están en `<carpeta de trabajo local, no publicada>/fase0_fuentes/texto/`.
- Los renders del resumen de dic-2021 están en `<carpeta de trabajo local, no publicada>/fase0_fuentes/render/`.

### 1.A Cifras textuales: Resumen Estadístico Mensual, diciembre de 2021 (corte más cercano a 10/12/2021)

> **Aclaración:** no existe un informe "Funcionamiento" mensual de 2021 (ver arriba). El producto con corte más cercano es el **Resumen Estadístico Mensual – Diciembre de 2021**, que cubre los flujos del 1 al 31/12/2021 y no acumula desde el 27/07/2021. El de noviembre de 2021 (publicado el 09/12/2021) cubre solo noviembre. Para obtener un acumulado al 10/12/2021 habría que **sumar los resúmenes de ago a nov-2021 más una fracción de diciembre**, o reconstruirlo desde SPLEY y SMOCIONES por fecha de presentación.

Archivo `31-12-21-r-diciembre.pdf`, **página 1 (única)**.
- Los números se extrajeron como texto con pymupdf.
- Las etiquetas de grupo están en el gráfico y se leyeron del render ampliado.
- Los totales cuadran con la suma de las barras.

**"PRESENTACIÓN DE PROYECTOS DE LEY" — "Total: 225"** (p. 1)

| Grupo (etiqueta del gráfico) | Cifra |
|---|---|
| Perú Libre | 71 |
| Fuerza Popular | 11 |
| Acción Popular | 34 |
| Alianza para el Progreso | 22 |
| Avanza País - Partido de Integración… | 12 |
| Renovación Popular | 3 |
| Juntos por el Perú | 15 |
| Podemos Perú | 5 |
| Somos Perú | 5 |
| Multipartidario | 2 |
| No agrupado | 9 |
| Congreso 2016-2021 | 30 |
| **Subtotal (suma de barras)** | **219** |

Gráfico circular, misma página: "Poder Legislativo" **219**, "Poder Ejecutivo" **2**, "Otros" **4** (219 + 2 + 4 = 225).
Fuente citada en el PDF: "(1) Portal institucional del Congreso de la República, (2) Sistema de proyectos de ley del Área de Trámite y Digitalización de Documentos."

**"PRESENTACIÓN DE MOCIONES DE ORDEN DEL DÍA" — "Total: 266"** (p. 1)

| Grupo | Cifra |
|---|---|
| Perú Libre | 62 |
| Fuerza Popular | 40 |
| Acción Popular | 44 |
| Alianza para el Progreso | 60 |
| Avanza País - Partido… | 21 |
| Renovación Popular | 13 |
| Juntos por el Perú | 3 |
| Podemos Perú | 3 |
| Somos Perú | 5 |
| Multipartidario | 4 |
| No agrupado | 11 |

Fuente citada: "(1) Portal institucional del Congreso de la República, (2) Sistema de mociones del Área de Trámite y Digitalización de Documentos."

**"DEBATE EN EL PLENO"** (p. 1). La correspondencia entre leyenda y valor se tomó del orden del texto y se contrastó con el render.

| Concepto | Cifra |
|---|---|
| Proyectos de ley: aprobados en 1a votación y exonerados de 2a votación | 17 |
| Proyectos de ley: aprobados en 1a votación | 2 |
| Proyectos de ley: aprobados en 2a votación | 1 |
| Proyectos de ley: insistencia aprobada | 1 |
| Proyectos de Resoluciones Legislativas: aprobadas | 8 |
| Proyecto de Resolución Legislativa del Congreso: archivado | 1 |
| Interpelación a Ministro de Estado | 1 |
| Mociones de Orden del Día: admitidas y aprobadas | 4 |
| Moción de Censura a Ministro de Estado: se dio cuenta | 1 |
| Moción de Censura a Ministro de Estado: aprobada | 1 |
| Moción de Vacancia de la Presidencia de la República: no admitida | 1 |
| Moción de Censura a la Presidencia del Congreso: no admitida | 1 |

Además, en la misma página:
- Pleno: "3 Sesiones", "36:08 Horas sesionadas". **Cuadra con el anual 2021-2022, p. 31: "Diciembre 2021: 3 sesiones, 36:08:00".**
- Comisiones: "51 Sesiones", "101:29 Horas sesionadas", con detalle por comisión.

### 1.B Cifras textuales: Funcionamiento del Congreso 2021-2022 (anual, al 26/07/2022)

Archivo `funcionamiento-congreso-2021-2022.pdf`, 40 páginas. Su índice (p. 3) incluye:
- 1.1 Proposiciones legislativas presentadas y aprobadas por grupo parlamentario y por proponente.
- 1.2 Proposiciones COVID-19.
- 1.3 Mociones de Orden del Día por grupo y por tipo.
- 1.4 Pedidos de información por grupo y por sector.
- II. Sesiones y horas de Pleno, Comisión Permanente, Consejo Directivo, Junta de Portavoces y Mesa Directiva.

**Proposiciones legislativas por grupo parlamentario (pp. 5-6), "Del 27 de julio de 2021 al 26 de julio de 2022".** Columnas: presentadas / aprobadas por el Pleno o la Comisión Permanente / no aprobadas.

| Grupo | Present. | Aprob. | No aprob. |
|---|---|---|---|
| Fuerza Popular | 199 | 58 | 5 |
| Perú Libre | 687 | 114 | 3 |
| Acción Popular | 382 | 85 | 1 |
| Alianza para el Progreso | 223 | 57 | 4 |
| Avanza País - Partido de Integración Social | 168 | 34 | 0 |
| Bloque Magisterial de Concertación Nacional | 71 | 2 | 0 |
| Renovación Popular | 121 | 26 | 1 |
| Perú Democrático | 75 | 6 | 0 |
| Somos Perú | 34 | 4 | 0 |
| Cambio Democrático - Junto por el Perú | 111 | 22 | 0 |
| Perú Bicentenario | 12 | 0 | 0 |
| Podemos Perú (*) | 77 | 31 | 0 |
| Somos Perú - Partido Morado (*) | 20 | 7 | 0 |
| Multipartidario | 8 | 0 | 0 |
| No agrupado | 70 | 7 | 0 |
| Congreso (****) | 9 | 9 | 0 |
| Comisión Especial (***) | 3 | 1 | 0 |
| Congreso actualizados 2016-2021 (**) | 266 | 106 | 2 |
| **Total** | **2,536** | **569** | **16** |

**Por proponente (p. 8):**
- "Congreso de la República 2,536 / 576 / 9"
- "Poder Ejecutivo 135 / 68 / 2"
- "Poder Judicial 7 / 1 / 0"
- "Ministerio Público 5 / 3 / 0"
- "Tribunal Constitucional 1 / 0 / 0"
- "Contraloría General de la República 5 / 3 / 0"
- "Defensoría del Pueblo 2 / 1 / 0"
- "Jurado Nacional de Elecciones 1 / 1 / 0"
- "Junta Nacional de Justicia 0 / 0 / 0"
- "Gobiernos Regionales 7 / 0 / 0"
- "Gobiernos Locales 19 / 0 / 0"
- "Colegios Profesionales 8 / 0 / 0"
- "Iniciativas Ciudadanas 3 / 0 / 0"
- **"Total 2,729 / 653 / 11"**

⚠ **Inconsistencia interna:** "Congreso" figura con 576 aprobadas y 9 no aprobadas en la p. 8, pero con 569 y 16 en la p. 6.

**Mociones de Orden del Día por grupo (p. 22).** Columnas: presentadas / para ser vistas por el Consejo Directivo / tramitadas.

| Grupo | Present. | Consejo Dir. | Tramit. |
|---|---|---|---|
| Fuerza Popular | 556 | 43 | 513 |
| Perú Libre | 833 | 112 | 721 |
| Acción Popular | 510 | 39 | 471 |
| Alianza Para el Progreso | 547 | 58 | 489 |
| Avanza país - Partido de integración Social | 301 | 33 | 268 |
| Bloque Magisterial de Concertación Nacional | 47 | 23 | 24 |
| Renovación Popular | 212 | 30 | 182 |
| Perú Democrático | 111 | 11 | 100 |
| Somos Perú | 63 | 16 | 47 |
| Cambio Democrático - Juntos por el Perú | 49 | 1 | 48 |
| Perú Bicentenario | 16 | 12 | 4 |
| Podemos Perú (*) | 17 | 1 | 16 |
| Somos Perú - Partido Morado (*) | 57 | 0 | 57 |
| Multipartidario | 91 | 4 | 87 |
| No Agrupado | 50 | 3 | 47 |
| **Total** | **3,460** | **386** | **3,074** |

**Mociones por tipo (p. 24).** Columnas: presentadas / Consejo Directivo / tramitadas.
- "Censura de los miembros del Consejo de ministros 7/0/7"
- "Censura … Mesa Directiva 11/0/11"
- "Comisiones Especiales 67/3/64"
- "Comisiones de Investigación 58/2/56"
- "Exhortación 29/0/29"
- "De felicitación 41/0/41"
- "De interés Nacional 8/0/8"
- "Interpelación 25/0/25"
- "Invitación a Ministros 63/6/57"
- "Otorgar facultades de investigación 5/0/5"
- "Otras 84/6/78"
- "De pesar 3/0/3"
- "Saludo y homenaje 3,057/369/2,688"
- "Vacancia 2/0/2"
- **"Total 3,460/386/3,074"**

**Pedidos de información por grupo (p. 26):** "Total 1468 presentados / 624 atendidos / 844 pendientes". Hay detalle por grupo y por sector (p. 28).

**Sesiones y horas:**
- Pleno (p. 31): "47 sesiones / 530:16:00", con detalle mensual.
- Comisión Permanente (p. 33): 7 / 14:16.
- Consejo Directivo (p. 35): 16 / 20:48.
- Junta de Portavoces (p. 37): 45 / 52:01.
- Mesa Directiva (p. 39): 57 / 19:05.

### 1.C Contenido del informe más reciente (Cámara de Diputados, nov-2026)

Archivo `nov-26-funcionamiento-diputados.pdf`. Lo elabora el "Área de Investigación y Estadística Parlamentaria", con la denominación renovada. Periodo: "Del 27 de julio al 30 de noviembre de 2026".

**Proposiciones por proponente (p. 5):**
- "Cámara de Diputados 766 presentadas / 26 aprobadas"
- "Senado de la República 2"
- "Poder Ejecutivo 172 / 5"
- "Poder Judicial 18"
- "Defensoría del Pueblo 10"
- "Colegios Profesionales 22 / 1"
- **"Total 1000 / 32"**

Las columnas nuevas son: Reconsideración, Reforma constitucional aprobada, No aprobadas (archivo), Cuestión previa (retorno a comisión) y Tramitadas.

**Por grupo parlamentario (p. 6):**
- Fuerza Popular 100/1
- Juntos por El Perú 238/6
- Renovación Popular 171/5
- Partido del Buen Gobierno 60/4
- Partido Cívico Obras 66/2
- Ahora Nación 114/6
- Multipartidario 9/2
- Actualización 10/–
- **"Total 768 / 26"**

**Mociones de Orden del Día (p. 7):** **"Total 1,221 presentadas / 813 para ser vistas por la Junta de Portavoces / 408 tramitadas"**. Por tipo (p. 8): "Saludo y Homenaje 1080". La categoría cambió: antes era el **Consejo Directivo** y ahora es la **Junta de Portavoces**.

**Pedidos de información (pp. 9-12):** "Total 768 ingresados / 713 tramitados / 46 reiterativos / 9 atendidos", con detalle por sector.
- ⚠ Las categorías difieren de las de 2021-22, que eran presentados / atendidos / pendientes.
- ⚠ El total (768) coincide exactamente con el de proposiciones por grupo. **Hay que verificar si es una coincidencia o un error de copia.**

**Sesiones (pp. 14-20):**
- Pleno: 14 sesiones / 48:39.
- Mesa Directiva: 9 / 4:10.
- Junta de Portavoces: 13 / 9:10.

Las tablas traen detalle por fecha. ⚠ La sesión de instalación aparece fechada "27/07/2025" por errata.

### Utilidad y riesgos

**Utilidad:** es la serie oficial más completa para comparar flujos agregados (PL, mociones, pedidos, sesiones y horas) por grupo y por proponente. Desde ago-2026 viene **separada por cámara**.

**Riesgos:**
1. PDF generados desde PowerPoint o Word. Las tablas se extraen como texto plano en orden variable, y los gráficos son vectoriales o imagen, así que hace falta un *parser* por plantilla.
2. Falta el mensual de 2021-22 y de ago a dic-2022.
3. Cambios de categorías entre periodos (Consejo Directivo → Junta de Portavoces; atendidos → tramitados / reiterativos / atendidos).
4. Inconsistencias internas de totales.
5. Los PL "actualizados" del periodo anterior se cuentan como presentados (266 en 2021-22; 30 en dic-2021). **Hay que separarlos al comparar.**
6. Los nombres de archivo no son predecibles.
7. Los enlaces `www.` están rotos.

---

## 2. Mociones presentadas 2021-2026

- **[V] 200** https://www3.congreso.gob.pe/mocionespresentadas/2021-2026, que es una página HTML del portal. **[V] 404** en `https://www.congreso.gob.pe/mocionespresentadas/2021-2026`.
- **Formato:** la página contiene un iframe activo a `https://wb2server.congreso.gob.pe/vll/mociones/#/periodo/2021`. Ese recurso es una SPA Angular "VllMociones": [V] 200, shell HTML de 702 bytes; los datos se cargan por JS.
- El iframe antiguo `https://www4.congreso.gob.pe/mociones/n_mocion2021.asp` está comentado en el HTML y devuelve **[V] 404**.
- La página enlaza también a periodos anteriores (2005-2006, 2006-2011, 2011-2016 y 2016-2021) y al portal SMOCIONES (`/smociones-portal/#/expediente/search`).
- **Cobertura:** 2021-2026 según la ruta. No se inspeccionó el contenido porque depende del backend de SMOCIONES, que queda fuera de alcance.
- **Utilidad:** es redundante con SMOCIONES. Sirve como respaldo o enlace ciudadano.
- **Riesgo:** depende de una SPA sin API documentada.

---

## 3. Autógrafas y Archivo Digital de la Legislación del Perú (ADLP)

- **Autógrafas [V 200]:** https://www3.congreso.gob.pe/proyectosAprobados-autografas/ es un HTML informativo que enlaza a:
  - "Ver Autógrafas por Períodos Legislativos": `https://wb2server.congreso.gob.pe/spley-portal/#/autografas/search` (módulo de SPLEY, fuera de alcance).
  - "Autógrafas anteriores": `https://www3.congreso.gob.pe/autografas` (no comprobado).
- **ADLP nuevo [V 200]:** https://wb2server.congreso.gob.pe/adlp-visor/ es una SPA Angular. Se revisaron `main-*.js` y dos *chunks* y **no se encontró la URL del backend**, que probablemente está en *chunks* cargados de forma diferida.
- **ADLP clásico [V 200]:** https://leyes.congreso.gob.pe/ y `LeyNumePP.aspx` son ASP.NET WebForms con AjaxControlToolkit.
  - Búsqueda **por fecha de publicación**, **por número de norma** (rango) o **por texto del título**.
  - Tipos: Ley/RL/DL, DS, D.Leg., DU, Ley Constitucional, Ley Regional, DS Extraordinario.
  - Cobertura: "desde el año 1904 hasta la fecha".
  - Requiere *postback* con `__VIEWSTATE`. No se ejecutó ningún POST.
  - PDF por norma bajo `leyes.congreso.gob.pe/Documentos/2021_2026/ADLP/...` [B].
- **¿Número de ley, fecha y PL de origen?**
  - El ADLP da **número y fecha de publicación**, según los campos del formulario [V].
  - El **PL de origen no aparece en el ADLP**. Se obtiene de SPLEY (expediente → ley) o de los PDF del Área de Estadística, por ejemplo:
    - "Normas Publicadas en el Diario Oficial El Peruano" (`/files/publicaciones-25/normas-publicadas[r].pdf`)
    - "Leyes por grupo parlamentario 2021-2026" (`/files/publicaciones-25/4._leyes_por_grupo_parlamentario_2021-2026.pdf`) [B]
    - "Leyes aprobadas por insistencia 2021-2026" [V, enlace en el índice]
  - El anual 2021-22 (pp. 10-20) ya cruza PL → "Ley 31458", etc.
- **Formato descargable o API:** no hay API documentada [V para la ausencia en HTML; B para la documentación]. El "Reporte de Normas Publicadas" (`/Docs/DGP/DIDP/RNP.php`) es Power BI [V 200].
- **Riesgo:** *scraping* de WebForms (frágil) o de una SPA; Power BI no es descargable.

---

## 4. Boletín Trimestral Especial de Pedidos de Información

- **[V 200]** https://www3.congreso.gob.pe/boletin-trimestral-pedidos-informacion/, en la ruta Control político > Acciones parlamentarias.
- **Formato:** HTML con enlaces a PDF en `/Docs/spa/files/boletin-trimestral-pedidos-info/...`.
  - 2024: I, II, III (en `/files/representacion/`) y IV.
  - 2025: I a IV.
  - 2026: I (`Primer-Boletín-Trimestral-2026.pdf`) y II (`/Docs/spa/files/ii-boletin-trimestral-2026cuadros-reportes.pdf`, [V HEAD 200], 1,1 MB, Last-Modified 02/12/2026).
- **[I] Frecuencia:** trimestral, con retraso. El II de 2026 se subió en dic-2026 y no hay III-2026.
- **Cobertura:** no hay boletines de 2021-2023 en esta página, así que la serie no cubre la primera mitad de 2021-2026.
- **Relacionados:**
  - Visor `https://wb2server.congreso.gob.pe/visor-pedidos-informacion/` [V 200], SPA "Sistema de gestión de pedidos de información".
  - Las tablas de pedidos del informe "Funcionamiento" (§1).
- **Riesgo:** cobertura incompleta y PDF de reportes sin formato tabular estable. No se descargó ninguno.

---

## 5. Open Perú

- **No se localizó la URL** del proyecto.
- La única referencia es una publicación en LinkedIn de sus autores, Marcel Carranza y Jose Pajuelo [B]. WebFetch a LinkedIn devolvió **HTTP 999**, el bloqueo anti-bots de LinkedIn.
- Según esos resultados de búsqueda [B], la plataforma reúne PL de 2021-2026 y 2026-2031 (autores, trámite, documentos) y "un primer lote de votaciones verificadas" del Congreso anterior. Sería un lanzamiento temprano.
- **Dominios probados [V]:**
  - `openperu.pe` → 200, pero es una **agencia de viajes en Cusco** (no relacionada).
  - `openperu.com` → 200, dominio estacionado que redirige a `/lander`.
  - `openperu.org`, `open-peru.org` y `openperu.lat` → sin respuesta.
  - `openperu.vercel.app` → 404.
  - En GitHub, `openperu` solo devuelve repositorios antiguos no relacionados.
- **Licencia, API y datos descargables:** desconocidos.
- **Alternativas descubiertas en la API de GitHub [V para la existencia de los repositorios; no evaluados]:**
  - `proyecto-ushnu/ushnu-congreso-datos`: "Asistencia y votaciones del Congreso bicameral del Perú (2026–2031), leídas de las actas"; *homepage* `congreso.proyecto-ushnu.org`; actualizado el 11/12/2026.
  - `fabrizziomilla711/votaciones-congreso`
  - `josedante/RindiendoCuentas.pe`
  - `aladelca/votaciones_congreso_peru`
  - Pueden servir para contrastar votaciones. Su licencia no está declarada en la API.
- **Acción sugerida:** pedir al solicitante la URL exacta o contactar a los autores.

---

## 6. El Peruano / SPIJ (normas legales)

- **busquedas.elperuano.pe [V 200].** Búsqueda por parámetros GET, por ejemplo:
  - `/?fechaIni=AAAAMMDD&fechaFin=AAAAMMDD&tipoPublicacion=NL&ci=ONLY&start=0`
  - `/?q=texto&fechaIni=..&fechaFin=..&ci=full&start=0`
- La consulta `q=ley 32500` para nov-2026 devolvió `totalHits 137` [V]. Paginación de 20 resultados (`paginatedBy 20`, `hasNext`).
- **Formato:**
  - HTML renderizado en el servidor, con los datos **incrustados en formato *turbo-stream* de React Router**. Campos vistos: `fechaPublicacion`, `urlPDF`, `tipoPublicacion`, `totalHits`, `hits`.
  - No es JSON plano ni hay un endpoint `/api` de búsqueda documentado. Solo se vieron `/api/archivo/file/...pdf` y `/api/archivo/thumbnail/...`.
  - Hay además un script ofuscado, probablemente anti-bot.
- **Ficha por norma [V 200]:** `https://busquedas.elperuano.pe/dispositivo/NL/{id}-{n}`. Por ejemplo, `2272076-2` (Ley 31988) incluye el **texto completo** de la norma en el HTML.
- **Sitemap [V 200]:** `https://busquedas.elperuano.pe/sitemap/sitemap-normas_legales.xml`, unos 6,6 KB, con solo las normas del día (`changefreq daily`). `robots.txt`: `Allow: /`.
- **Diario oficial [V 200]:** `https://diariooficial.elperuano.pe/Normas`, con formularios `Normas/Filtro` y `Normas/LoadNormasLegales` (POST, HTML parcial).
- **SPIJ [V 200]:** `https://spij.minjus.gob.pe/` redirige por meta-refresh a la SPA `https://spij.minjus.gob.pe/spij-ext-web/#/inicio`. No se identificó su backend.
- **Condiciones de uso:** no se encontraron para la búsqueda [B]. Solo aparecen los términos de la suscripción DOP Digital [B].
- **Utilidad:** confirma la fecha oficial de publicación y el texto de la ley, por ejemplo mediante búsqueda por número.
- **Riesgos:** formato interno no estable (*turbo-stream*), posible protección anti-bot y ausencia de términos de reutilización explícitos. **Se recomienda que la fuente primaria de "fecha de publicación" sea el ADLP o SPLEY, y usar El Peruano solo para verificar muestras.**

---

## 7. JNE (Voto Informado, Infogob) y ONPE (Claridad)

- **Infogob [V 200]:** https://infogob.jne.gob.pe/ y **Base de datos** https://infogob.jne.gob.pe/BaseDatos.
  - Tipos de proceso: presidenciales, **congresales**, Parlamento Andino, regionales, municipales y revocatoria.
  - La descarga exige **formulario con correo electrónico y captcha**, y el enlace llega por correo.
  - Pide citar como "Infogob-Jurado Nacional de Elecciones (2017). [base de datos en línea]". Pie: "Infogob ® derechos reservados - JNE".
  - **No se envió el formulario**, porque implicaría datos personales. No se confirmó si ya existen bases de las EG 2026 (diputados y senadores).
- **Voto Informado [V 200]:** https://votoinformado.jne.gob.pe/ es hoy una SPA dedicada a la "Segunda Elección Regional 2026", con Cloudflare Turnstile para el chat. **Ya no muestra las EG 2026.**
- **ONPE Claridad [V 403]:** https://claridad.onpe.gob.pe/ responde con reto Cloudflare ("Just a moment..."). **No se intentó eludirlo.**
- **ONPE resultados [V 202, cuerpo vacío]:** https://resultadoelectoral.onpe.gob.pe/.
- **Hechos de contexto [B]:**
  - Proclamación de 60 senadores y 130 diputados por el JNE el 19/06/2026.
  - Entrega de credenciales el 25 y 26/06/2026.
  - Res. N.° 2181-2026-JNE, que da por concluidas las EG 2026 (El Peruano, La República).
- **Utilidad:** atributos electorales de los electos (votos, lista, circunscripción). Para el padrón y la pertenencia a grupo es mejor la §12.
- **Riesgos:** descarga mediada por correo, bloqueos anti-bot y portales que cambian con cada proceso.

---

## 8. Diario de los Debates y actas

**Unicameral (hasta 2021-2026):**
- Portal del Diario de los Debates [V 200]: https://www3.congreso.gob.pe/diariodebates/diariodebates/. Contiene un iframe a la vista Lotus Domino `https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/new_sesionespleno` [V 200], organizada por periodo desde "1.- Periodo Parlamentario 2021 - 2026" hasta 1993-1995.
- Los PDF de transcripciones siguen el patrón `/Docs/DGP/diariodebates/files/diario-debates/plo-2021-1-sesiÓn-instalaciÓn.pdf` [B]. También hay tomos (`/diariodebates/tomos/...`) y áreas temáticas (vacancia, insistencias, bicameralidad...).
- **Actas de comisiones** [V 200]: https://www3.congreso.gob.pe/actascomisiones/ contiene un iframe a `https://www2.congreso.gob.pe/Sicr/ApoyComisiones/comision2011.nsf/03pa_actas2305` [V 200], vista Domino de "Actas de las Comisiones Ordinarias".
- También existen `actaspleno/`, `actascomisionpermanente/` y `actasjuntasportavoces/` (enlazados, no comprobados).

**Bicameral (2026-2031):**
- Senado [V 200]: https://senado.congreso.gob.pe/sesiones_del_pleno/
- Cámara de Diputados [V 200]: https://diputados.congreso.gob.pe/sesiones-del-pleno/
- Ambas son tablas HTML con columnas "Fecha / Sesión / Temas tratados / Votaciones y Asistencias / Diario de los Debates / Video", con PDF en `wp-content/uploads/2026/MM/`. Hay 80 PDF en el Senado y 84 en Diputados. Patrones:
  - `PLO-2026-N-SENADO.pdf` y `PLO-2026-N-DIPUTADOS.pdf` (Diario de los Debates).
  - `TT_NN_ctt_DD.mmm_.2026Senado.pdf` y `NN_ctt_DD.mmm_.2026.CD_.pdf` (temas tratados).
  - `Asistencias_y_votaciones_sesion_...pdf` y `ASISTENCIA-VOTACION-PLENO-DIPUTADOS-...pdf`.
  - `AGENDA-PLENO-...pdf`. ⚠ Algunas agendas llevan errata de año ("...-05-08-2025.pdf").
- **Comisiones 2026-27:** `https://diputados.congreso.gob.pe/comisiones/2026-2027/{slug}/` [V 200].
  - La página de la comisión probada (Constitución) **no contiene PDF de actas en el HTML**.
  - Probablemente se sirven por el **visor de sesiones** `https://wb2server.congreso.gob.pe/visor-sesiones/` [V 200], SPA "Sesiones de Comisiones".

**Utilidad:** sesiones, horas y temas tratados para contrastar con §1. Las transcripciones permiten análisis de debate.
**Riesgos:** PDF sin estructura, nombres irregulares, dos sistemas distintos (Domino para el periodo unicameral y WordPress para el bicameral) y SPA para comisiones.

---

## 9. datosabiertos.gob.pe

- **[V 200]** https://www.datosabiertos.gob.pe/ es DKAN (Drupal).
- La API CKAN `/api/3/action/package_search?q=congreso` **redirige a una página 404** [V].
- `/group/congreso-de-la-rep%C3%BAblica` → **404** [V].
- **Búsquedas [V 200]:**
  - `query=congreso de la república`: 1 resultado irrelevante (OEFA).
  - `query=congreso`: ONPE, "Resultados por mesa de las Elecciones Congresales" **2006, 2011 y 2016** (xlsx, csv o zip). Slugs: `/dataset/resultados-por-mesa-de-las-elecciones-congresales-{2006|2011|2016}-oficina-nacional-de-procesos`.
  - `query=congresistas`: ONPE, Elecciones Internas 2020 (29-nov y 06-dic) para congresistas.
  - `query=proyectos de ley`: nada legislativo.
  - `query=elecciones generales 2026`: solo "RENIEC - Población electoral (EG 2021)".
- **Conclusión:** **no hay conjuntos de datos publicados por el Congreso de la República** en la plataforma nacional (al 11/12/2026), así que no aplica la fecha de última actualización. Tampoco aparecen datos de resultados congresales de 2021 ni de 2026.
- **Riesgo / nota:** la API no está disponible y la búsqueda solo funciona vía HTML.

---

## 10. Informe PUCP "Poder congresal en el Perú: un balance a la mitad del periodo 2021-2026"

**Ficha**
- URL [V HEAD 200, 6,2 MB, Last-Modified 19/08/2024]: https://gobierno.pucp.edu.pe/wp-content/uploads/2024/08/poder-congresal.pdf
- Escuela de Gobierno y Políticas Públicas PUCP. Autores: Jorge Aragón, Marylia Cruz, Karina Alcántara y Paolo Sánchez. Primera edición digital, junio de 2024. ISBN 978-612-47713-1-6.
- Licencia: "**Todos los derechos reservados**". Se pueden citar sus definiciones, pero no reproducir el contenido.
- El texto se leyó desde la copia guardada por WebFetch y no se descargó a la carpeta de muestras.

**Definiciones útiles:**
1. **Cobertura:** del 27/07/2021 hasta el cierre de la **1.ª legislatura de 2023**. Cuatro dimensiones: comportamiento congresal, función legislativa, función de control y fiscalización y función de representación.
2. **Cohesión de bancada (§1.4, p. 28 impresa):** se calcula un índice por bancada y por cada votación del Pleno, como el porcentaje de miembros alineados con el voto mayoritario (a favor, en contra o abstención). Luego se **promedia sobre todas las votaciones**. Ejemplo del informe: 9 de 10 a favor da 0,9. Umbrales usados: ≥0,95 alta; 0,90-0,95 media; <0,90 baja. Promedio del Congreso: 0,935.
3. **Disciplina parlamentaria (individual):** «la capacidad de obediencia del legislador para votar un asunto en una línea determinada» (Petri & Vargas). Se operacionaliza como cohesión con el voto mayoritario de su bancada.
4. **Participación en el Pleno (§1.3):** basada en las "Asistencias y votaciones a las sesiones del Pleno" del portal. Se analizaron 156 sesiones.
5. **Titularidad en comisiones (§1.2 y apéndice):** número de comisiones **ordinarias** en las que el congresista es titular (entre 1 y 5).
6. **Permanencia en la bancada / transfuguismo (§1.1):** número de cambios de bancada. No cuenta pasar a "no agrupado" tras renuncia o suspensión. Sí cuenta el paso de Somos Perú a Somos Perú–Partido Morado.
7. **Función legislativa:**
   - Productividad: número de PL presentados por autor.
   - Eficacia: PL convertidos en leyes **publicadas en El Peruano**, con un tratamiento de los PL **acumulados** (§2.4).
   - También analiza la exoneración de segunda votación.
8. **Control político (§3.1):** mociones de **invitación a ministros, interpelación y censura** (dirigidas a ministros) y **vacancia** (dirigidas a la presidencia). Se cuentan las presentadas y las aprobadas por bancada: 169 mociones, 163 a ministros y 6 al presidente.
9. **Pedidos de información (§3.2):** número de pedidos (art. 69 del Reglamento) y proporción **respondida** por la entidad: 5 035 pedidos, y "poco menos de la mitad" respondidos. Fuente: portal de pedidos de información.
10. **Apéndice "Indicadores de desempeño congresal":**
    - Todos los indicadores se estandarizan a una escala de 0 a 1.
    - Se presentan en gráficos radiales por congresista.
    - No se agregan por bancada "debido al fenómeno del transfuguismo".

**Utilidad:** sirve como marco metodológico citable para cohesión, participación y control político, y como punto de comparación a mitad de periodo.

---

## 11. Fechas oficiales de instalación y número de escaños

**Congreso 2021-2026 (unicameral):**
- Mesa Directiva de la Junta Preparatoria instalada el 15/07/2021 [B].
- Juramentación desde el 23/07/2021 [B].
- **Instalación de la 1.ª legislatura ordinaria del periodo anual 2021-2022: martes 27/07/2021** [V 200]. Nota oficial "Quedó instalada la primera legislatura del periodo anual de sesiones 2021-2022", publicada el 27/07/2021: https://comunicaciones.congreso.gob.pe/noticias/quedo-instalada-la-primera-legislatura-del-periodo-anual-de-sesiones-2021-2022/
  - La nota dice "período anual de sesiones 2020-2021" en un párrafo, por errata, y "2021-2022" en la cita textual.
  - El acta del Diario de los Debates `plo-2021-1-sesiÓn-instalaciÓn.pdf` [B] indica sesión de 9:13 a 9:48 h.

**Congreso 2026-2031 (bicameral):**
- **Mesa Directiva de la Junta Preparatoria:** 15/07/2026 [V 200]: https://comunicaciones.congreso.gob.pe/noticias/se-instalo-la-mesa-directiva-de-la-junta-preparatoria-del-congreso-2026-2031/ (publicada el 15/07/2026).
- **Senado:** el **27/07/2026** se declaró instalada la 1.ª legislatura ordinaria del Periodo Anual de Sesiones 2026-2027 [V 200]: https://comunicaciones.congreso.gob.pe/noticias/se-declara-instalada-la-primera-legislatura-del-senado-de-la-republica/ (publicada el 27/07/2026).
- **Cámara de Diputados:** "declaró instalada, este lunes 27, la primera legislatura ordinaria", es decir, el **27/07/2026** [V 200]: https://comunicaciones.congreso.gob.pe/noticias/quedo-instalada-la-primera-legislatura-de-la-camara-de-diputados/
- **Congreso de la República (sesión conjunta):** convocada el **lunes 27/07/2026 a las 12:00** [V 200]: https://comunicaciones.congreso.gob.pe/noticias/este-lunes-sera-la-sesion-de-instalacion-del-congreso-de-la-republica/ (aviso publicado el 26/07/2026). No se localizó la nota posterior que confirme su realización. Una nota de El Peruano la sitúa el 28/07 [B]. **Conviene confirmarlo con el acta.**
- **Reglas comunes (citadas en las notas oficiales):** periodo anual del 27/07 al 26/07; 1.ª legislatura del 27/07 al 15/12; 2.ª legislatura del 01/03 al 15/06.

**Escaños:**
- **2021: 130 congresistas.** Art. 90 de la Constitución, modificado por la Ley 29402 (08/09/2009): "El número de congresistas es de ciento treinta" [B: Justia / juris.pe]. El padrón de 2021-2026 en `https://www3.congreso.gob.pe/pleno/congresistas/` [V 200] se puede usar para contrastar.
- **2026: 130 diputados y 60 senadores.**
  - Texto de la **Ley 31988** (reforma constitucional de bicameralidad) en El Peruano [V 200], https://busquedas.elperuano.pe/dispositivo/NL/2272076-2: «El Senado está conformado por un número mínimo de sesenta senadores… asegurando que, por lo menos, se elija a un representante por cada circunscripción electoral, mientras que los restantes son elegidos por distrito único…» y «La Cámara de Diputados cuenta con un número mínimo de ciento treinta diputados… El número de diputados puede ser incrementado mediante ley orgánica…».
  - Publicada el 20/03/2024 [B].
  - Confirmación empírica [V]: el padrón de Diputados tiene 130 registros y el del Senado 60 (§12).

---

## 12. Padrón de congresistas 2026-2031

**Cámara de Diputados [V 200]:** https://diputados.congreso.gob.pe/diputado/
- El HTML contiene `<script type="application/json" data-congresista-dataset>` con **130 registros**.
- Campos: `name, partido, group, group_color, district, gender, condition, period, email, photo, url, campo_adicional`.
- `period` = "2026 - 2031" en los 130 registros. 129 están "En Ejercicio" y 1 tiene la condición vacía.
- 27 distritos electorales (Lima Metropolitana: 32).
- **Grupos:** Fuerza Popular 41, Juntos por el Perú 32, Partido del Buen Gobierno 18, Renovación Popular 15, Partido Cívico Obras 14, Ahora Nación 10.

**Senado [V 200]:** https://senado.congreso.gob.pe/senador/
- Misma estructura, con **60 registros**.
- Distritos: "Nacional (Distrito Único)" 30 y los 30 restantes en circunscripciones múltiples (Lima Metropolitana 4).
- **Grupos:** Fuerza Popular 22, Juntos por el Perú 14, Renovación Popular 8, Partido del Buen Gobierno 6, Partido Cívico Obras 5, Ahora Nación 4, Grupo Mixto 1.
- 56 están "En Ejercicio" y 4 tienen la condición vacía, lo que conviene revisar (posibles accesitarios o desistimientos).

**REST de WordPress [V 200]:**
- `https://diputados.congreso.gob.pe/wp-json/wp/v2/types` expone los tipos de contenido `diputado`, `actividad_diaria`, `registro_acuerdo` y `viaje`.
- `/wp-json/wp/v2/diputado?per_page=…` devuelve JSON con `X-WP-Total: 130`, pero `acf: []`: **sin grupo ni distrito**. Solo trae id, slug, título y enlace. Sirve para IDs estables y para detectar altas y bajas.
- Se presume lo mismo en el Senado (`/wp-json/` está enlazado), sin comprobarlo.

**Padrón 2021-2026 [V 200]:** https://www3.congreso.gob.pe/pleno/congresistas/ es una tabla HTML con filtros por POST (periodo `idRegistroPadre=13` = 2021-2026, género, distrito y grupo) y lista los grupos finales del periodo.

**Utilidad:** padrón base con grupo y circunscripción (HTML con JSON, fácil de parsear).

**Riesgos:**
- El JSON incrustado depende del tema de WordPress (`congreso-multisite-disputados`) y puede cambiar sin aviso.
- Contiene datos personales (correo y foto). **Se recomienda no almacenar correos en el tablero.**
- Los nombres de grupo del padrón ("Juntos por el Perú") difieren levemente de los de los PDF ("Juntos por El Perú", "Multipartidario", "Actualización"), así que hace falta una tabla de equivalencias.

---

## Anexo: inventario de archivos generados

**Muestras (PDF):** `<carpeta de trabajo local, no publicada>/fase0_fuentes/muestras/`
- `31-12-21-r-diciembre.pdf` (0,7 MB)
- `funcionamiento-congreso-2021-2022.pdf` (3,2 MB)
- `nov-26-funcionamiento-diputados.pdf` (2,4 MB)

**Texto extraído:** `<carpeta de trabajo local, no publicada>/fase0_fuentes/texto/` (incluye `pucp_poder_congresal.txt`)

**Renders del resumen de dic-2021:** `<carpeta de trabajo local, no publicada>/fase0_fuentes/render/`

**HTML y JSON de verificación:** `<carpeta de trabajo local, no publicada>/fase0_fuentes/html/`

**Scripts auxiliares (no de producción):** `<carpeta de trabajo local, no publicada>/fase0_scripts/`
- `chk.sh`
- `extract.py`
- `render.py`
- `padron.py`
