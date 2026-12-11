# Prompt para Claude Code: Tablero del desempeño del Congreso bicameral 2026-2031

Pega este archivo completo como primer mensaje en Claude Code, dentro de un repositorio vacío. Guarda también la sección "Reglas del proyecto" como `CLAUDE.md`.

---

## 1. Objetivo

Construye un repositorio de GitHub con un tablero web estático e interactivo que mida el desempeño del Congreso de la República del Perú 2026-2031: Cámara de Diputados, Senado y Congreso en sesión conjunta. El tablero compara cada indicador con el Congreso unicameral 2021-2026 en el mismo punto de su periodo. Lo usará el Observatorio de la Función Congresal (OFC) para publicar contenido en Instagram, así que cada gráfico debe poder explicarse en una lámina y su cifra debe poder auditarse.

Ya tengo datos de prueba y endpoints verificados (sección 3). Empieza por ahí y no inventes fuentes.

## 2. Reglas del proyecto (van en CLAUDE.md)

1. Idioma: todo en español (interfaz, README, documentación, nombres de columnas visibles). Código y nombres de archivo en inglés o español, pero consistentes.
2. Terminología: usa "propuestas legislativas" en el texto visible. El nombre oficial "Listado de proposiciones legislativas" solo aparece en las líneas de fuente.
3. Cada cifra visible tiene tres cosas: definición exacta, fuente con fecha de corte y enlace al registro oficial. Nada de cifras sin trazabilidad.
4. Neutralidad: el tablero describe y no opina. Ningún indicador es un "ranking de mejores y peores congresistas" basado solo en volumen. Los ordenamientos muestran la definición al lado.
5. Datos crudos inmutables: nunca modifiques lo descargado; las transformaciones se hacen en capas posteriores y son reproducibles con un solo comando.
6. Cortesía con los servidores del Congreso: máximo 4 conexiones simultáneas, reintentos con espera creciente, `User-Agent` identificable, caché local y descarga incremental (solo lo nuevo o lo que cambió de estado). Nunca eludas un bloqueo del servidor: si un host devuelve 403, regístralo y sigue con otra fuente.
7. Antes de dar algo por terminado, verifica: totales contra los reportes oficiales, 0 errores de fórmula o de carga, y un conteo de filas por tabla en el log.
8. No subas PDFs al repositorio (pesan GB). Sube solo los Markdown derivados, los Parquet/JSON agregados y el código.
9. Pregúntame antes de: borrar datos, publicar en GitHub Pages por primera vez, o cambiar la definición de un indicador ya publicado.

## 3. Fuentes ya verificadas (usa estas primero)

**SMOCIONES (mociones)** — API pública de solo lectura, base `https://api.congreso.gob.pe/smociones-portal-service`:
- `GET /mocion/{D|S}/2026/{n}`: JSON con `mocion`, `fecPresentacion`, `desTipoMocion`, `sumilla`, `desEstadoMocion`, `desGpar` (bancada), `firmantes[]` (con `tipoFirmanteId`), `firmantesRetiroFirma[]`, `seguimientos[]` (fecha, estado, `detalle` con el texto de la votación, `adjuntos[]`), `documentosDespacho[]`, `documentacionesAnexas[]`, `agrupados[]`. `D` = Diputados, `S` = Senado.
- `GET /seguimiento-adjunto/{base64(seguimientoAdjuntoId)}/pdf`: el PDF. Ejemplo: id 34720 → `MzQ3MjA=`. El primer adjunto del primer seguimiento es el texto de la moción.
- `GET /actuator/health` para comprobar que el servicio responde.
- No existe un endpoint de listado: se recorre la numeración 1..N hasta que haya 404 sostenidos (hubo un hueco aislado en Diputados, así que tolera 404 sueltos). Para saber N, usa el reporte Excel "Listado de mociones" descargado del portal (`wb2server.congreso.gob.pe/smociones-portal`).
- Corte de referencia (11/12/2026 ~09:07): 1,393 mociones de Diputados y 331 del Senado. El 88.6% y el 90.9% son mociones de saludo.

**SPLEY (propuestas legislativas)** — portal `wb2server.congreso.gob.pe/spley-portal`. Hoy solo tengo las exportaciones Excel manuales ("Listado de proposiciones legislativas" de Diputados y Senado, más la hoja 2026-2031 del archivo de iniciativas del Congreso en sesión conjunta). Primera tarea de investigación: ver si SPLEY tiene un API análogo al de SMOCIONES, inspeccionando las llamadas de red del portal. Si lo hay, úsalo; si no, deja el cargador de Excel como interfaz oficial de ingesta.

Sobre estos datos ya construí una base consolidada de 1,144 propuestas (1,092 Diputados, 45 Senado, 7 del Congreso en sesión conjunta) con etapas del embudo: 1 Presentado, 2 En comisión, 3 Con dictamen/En agenda/En debate, 4 Aprobado y remitido al Senado, 5 Publicada, 6 Archivado o retirado. "Superaron comisión" = etapas 3, 4 y 5. Replica esa lógica.

**Hosts del Congreso a los que tengo acceso:** `api.congreso.gob.pe` y `www3.congreso.gob.pe` funcionan. `wb2server.congreso.gob.pe` puede devolver 403 desde algunos entornos (cortafuegos del propio Congreso). Prueba desde mi máquina y reporta.

## 4. Fuentes por investigar y validar (verifica cada una antes de depender de ella)

Para cada una: confirma URL, formato, frecuencia de actualización, cobertura histórica y condiciones de uso, y deja el resultado en `docs/fuentes.md` con la fecha de verificación.

| Fuente | Qué aporta | Estado |
|---|---|---|
| Asistencias y votaciones del Pleno (`www3.congreso.gob.pe/AsistenciasVotacionesPleno`) | Voto nominal por congresista, asistencia, descuentos por inasistencia, temas tratados, informes de gestión | Existe; falta revisar formato y si cubre 2026-2031 |
| "Funcionamiento del Congreso" (Área de Estadística Parlamentaria, PDF mensuales en `congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/funcionamiento-congreso/`) | Cifras oficiales de iniciativas presentadas y aprobadas por grupo parlamentario, mociones, pedidos de información, sesiones y horas | Existe, hay series de 2021-2026; sirve para validar mis conteos y como línea base del comparativo |
| Mociones presentadas 2021-2026 (`congreso.gob.pe/mocionespresentadas/2021-2026`) | Línea base de mociones del Congreso anterior | Referenciada en los PDF anteriores; verificar |
| SPLEY periodo 2021-2026 | Línea base de propuestas legislativas del Congreso anterior | Tengo un Excel de iniciativas 2021-2031; verificar completitud |
| Autógrafas y Archivo Digital de la Legislación del Perú | Leyes aprobadas y su texto | Existe; verificar |
| Boletín Trimestral de Pedidos de Información | Control político: pedidos al Ejecutivo | Existe; verificar |
| Open Perú (iniciativa civic-tech) | Votaciones del Congreso anterior ya procesadas; prevé API abierta | Contactar y revisar licencia antes de reutilizar nada |
| El Peruano / SPIJ | Fecha de publicación y número de cada ley | Verificar acceso programático |
| JNE (Voto Informado, Infogob) y ONPE | Perfil y hoja de vida del congresista, financiamiento de campaña | Opcional, fase tardía |
| Diario de los Debates y actas de comisiones | Texto de debates y acuerdos | Opcional, fase tardía |
| datosabiertos.gob.pe | Búsqueda de otros conjuntos del Congreso | Revisar |

Referencia metodológica útil: el informe "Poder congresal en el Perú: balance a la mitad del periodo 2021-2026" (PUCP), que define indicadores de votaciones, comisiones y control político.

## 5. Arquitectura

Capas de datos (carpeta `data/`):
- `raw/`: respuestas tal como llegan (JSON del API, Excel descargados), con fecha en el nombre.
- `silver/`: tablas limpias en Parquet (`mociones`, `seguimientos`, `firmantes`, `propuestas`, `congresistas`, `votaciones`).
- `gold/`: tablas agregadas por indicador, en JSON/Parquet pequeños que consume el tablero.

Código:
- `pipeline/` en Python 3.12 con DuckDB y pandas; un comando `make all` descarga, limpia y agrega; `make test` valida.
- `site/` tablero estático con Observable Framework (cargadores de datos en Python, gráficos con Observable Plot y D3 o ECharts para los más interactivos). Si encuentras una razón técnica fuerte para elegir otro marco, plantéala antes de usarlo.
- `.github/workflows/`: una acción programada diaria que actualiza datos y reconstruye el sitio hacia GitHub Pages; falla con alerta si cambian los esquemas de las fuentes.
- `docs/`: fuentes, diccionario de indicadores, metodología, limitaciones.

## 6. De PDF a Markdown

No conviertas todos los PDF. Un muestreo mío indicó unos 3,490 adjuntos de seguimientos (unos 3.6 GB) y alrededor de un tercio de los PDF no trae texto seleccionable.

1. Alcance de la fase 1: el texto de las mociones que no son de saludo (~190) y los dictámenes/textos de las leyes publicadas.
2. Extracción: `pymupdf4llm` para PDF con capa de texto; OCR en español (OCRmyPDF con Tesseract `spa`) para los escaneados. Detecta automáticamente cuál aplica por página.
3. Salida: un `.md` por documento en `content/mociones/`, `content/leyes/`, con encabezado YAML (cámara, número, fecha, tipo, estado, bancada, firmantes, URL de origen, hash del PDF, método de extracción `texto` u `ocr`, calidad estimada).
4. Los PDF se descargan a una carpeta ignorada por Git, con descarga incremental por hash.
5. Búsqueda: índice de texto completo en el cliente (por ejemplo MiniSearch o Pagefind) sobre los Markdown para que el usuario busque dentro del tablero.
6. Marca claramente en la interfaz los documentos con OCR, con aviso de posibles errores de lectura.

## 7. Indicadores (definiciones exactas; no cambies sin avisarme)

**A. Producción legislativa**
- Propuestas presentadas por cámara, mes, bancada y origen (parlamentarios, Poder Ejecutivo, otras instituciones).
- Embudo por etapas (sección 3) y tasa de "superaron comisión" = (etapas 3+4+5) / presentadas, por bancada y por cámara.
- Tiempo mediano de presentación a dictamen y de dictamen a Pleno.
- Reingresos (propuestas que repiten una anterior) como proporción del total.
- Leyes publicadas: lista, fecha y origen (parlamentario o Ejecutivo).
- Concentración de la autoría (cuántos congresistas firman como primer firmante el 50% de las propuestas). Aviso en pantalla: la marca "(P)" del Excel no identifica al autor principal; usa el primer firmante.

**B. Control político**
- Embudo de mociones: presentada, leída, en agenda, tramitada, aprobada, archivada, retirada.
- Proporción de mociones de saludo frente al resto, por cámara y bancada.
- Tiempo mediano hasta la primera acción (Junta de Portavoces o agenda), separando saludos y demás.
- Cola pendiente en la Junta de Portavoces: cuántas y cuántos días de espera.
- Interpelaciones y censuras: línea de tiempo por caso, resultado (admitida, archivada por votación, archivada por retiro de firmas), votos si el texto del seguimiento los trae.
- Comisiones de investigación y especiales: días en agenda sin ser votadas.
- Invitaciones a ministros y asistencia.

**C. Votaciones y representación (cuando la fuente esté validada)**
- Asistencia a votaciones del Pleno por congresista y bancada.
- Cohesión de bancada (índice de Rice) por votación y promedio.
- Votaciones por tipo y resultado; quórum.
- Cambios de bancada (transfuguismo) si la fuente lo permite.

**D. Comparativo con el Congreso 2021-2026**
- Mismo punto del periodo: alinea por días desde la instalación (primera legislatura, 27 de julio al 10 de diciembre en cada año) y no por fecha calendario.
- Muestra cifras absolutas y por congresista (130 en 2021; 130 diputados + 60 senadores en 2026).
- Advertencia visible y permanente: el Congreso 2021-2026 era unicameral y el actual es bicameral, así que las cifras por cámara no son directamente equivalentes. El tablero compara "Congreso total" contra "Congreso total" y muestra las cámaras por separado solo en el eje 2026.
- Valida mis conteos contra los PDF "Funcionamiento del Congreso" del periodo anterior antes de publicar el comparativo.

## 8. Experiencia del tablero

Todo en HTML, sin servidor, interactivo y dinámico:
- Página de inicio: 6 a 8 indicadores clave con corte de datos, selector de cámara (Diputados, Senado, Congreso) y botón "Comparar con 2021-2026".
- Embudo interactivo (Sankey o barras escalonadas) con clic para ver las propuestas o mociones de cada etapa.
- Burbujas o dispersión por bancada con filtros (cámara, tipo, mes) y brush para seleccionar un rango de fechas que actualice todos los gráficos de la página.
- Línea de tiempo por caso (interpelaciones, censuras, comisiones de investigación).
- Ficha por congresista: propuestas, mociones firmadas, votaciones, con enlace a cada registro oficial.
- Mapa de calor de actividad por mes y bancada; tabla ordenable y exportable a CSV.
- Buscador sobre los Markdown de PDF.
- Botón "Descargar imagen" en cada gráfico (PNG con título, fuente y fecha de corte), pensado para láminas de Instagram, y "Descargar datos".
- Accesibilidad: contraste suficiente, no depender solo del color, texto alternativo, usable en móvil. Modo claro y oscuro. Paleta consistente por bancada, validada para daltonismo.
- Cada gráfico tiene un enlace "¿Cómo se calcula?" que abre su definición.

## 9. Fases y criterios de aceptación

**Fase 0 (investigación, sin código de producción):** `docs/fuentes.md` con las fuentes de la sección 4 verificadas, y un informe de qué endpoint de SPLEY y de votaciones es utilizable. Criterio: yo puedo leerlo y decidir.

**Fase 1 (mociones y propuestas, solo 2026-2031):** pipeline reproducible, tablas silver, indicadores A y B, sitio con inicio y embudo. Criterio: los totales coinciden con los reportes oficiales (1,393 y 331 mociones en el corte de referencia; 1,144 propuestas) y `make test` pasa.

**Fase 2 (PDF a Markdown):** alcance de la sección 6, con buscador. Criterio: tabla de calidad por método de extracción y 20 documentos revisados a mano.

**Fase 3 (votaciones):** indicador C si hay fuente. Criterio: asistencia por congresista validada contra la fuente oficial en una muestra.

**Fase 4 (comparativo 2021-2026):** indicador D con la validación contra "Funcionamiento del Congreso". Criterio: discrepancias documentadas y explicadas.

**Fase 5 (publicación):** GitHub Pages, acción diaria, README con la metodología y cómo citar, licencia de datos y de código.

Al terminar cada fase, resume qué hiciste y qué no pudiste, y espera mi visto bueno.

## 10. Limitaciones que debes reflejar en la documentación y el tablero

- El portal de mociones guarda el estado, no el resultado de la votación. El resultado está en el texto libre del seguimiento y no siempre sigue un formato fijo.
- La bancada de una moción es la que asigna el portal y difiere de la del primer firmante en unas 44 de 1,724.
- El conteo de firmantes del Excel puede diferir del JSON (usa el JSON).
- Los estados son una fotografía a una hora del día; el Pleno puede cambiarlos el mismo día.
- El API no es un API documentado oficialmente. Puede cambiar sin aviso. Diseña el pipeline para detectar cambios de esquema y fallar con claridad.
- Estas son fuentes públicas del Congreso; el proyecto es independiente y no está afiliado a la institución. Dilo en el pie de cada página.

## 11. Primer paso

Antes de escribir código: léeme este prompt, dime qué te parece ambiguo o contradictorio, propón la estructura de carpetas, la lista de tablas silver con sus columnas y los 10 indicadores que construirías primero. Después de mi visto bueno, empieza la Fase 0.
