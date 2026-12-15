# Tablero del desempeño del Congreso bicameral 2026-2031

Proyecto del Observatorio de la Función Congresal (OFC). El encargo completo está en `docs/encargo-original.md` y la propuesta aprobada en `docs/00-propuesta-inicial.md`.

## Forma de trabajo

- Desde el 11/12/2026 el usuario autorizó ejecutar las fases 0 a 5 seguidas, sin esperar visto bueno entre fases. Al final de cada fase se deja un resumen en `docs/fases.md` (qué se hizo, qué no se pudo y por qué) y se continúa con la siguiente.
- La regla 9 sigue vigente: borrar datos, la primera publicación en GitHub Pages y cambiar la definición de un indicador ya publicado se consultan antes.
- Comandos: `uv run python -m pipeline all` (descarga, línea base 2021, silver, gold), luego `pdf`, `votaciones`, otra vez `gold` y `excel`; `bases` hace descarga + silver + gold + Excel en un paso; `empaquetar` y `restaurar` pasan los crudos entre `data/raw/` y los paquetes de la rama `datos`; pruebas con `uv run python -m pipeline test`; el `Makefile` es solo una envoltura para Linux y la CI.

## Decisiones adoptadas (11/12/2026)

- "Congreso total" de propuestas = Diputados + Senado sin las "Remitida por Diputados" + Congreso en sesión conjunta (1,125 únicas en el corte de referencia; 1,144 registros).
- Etapa 4 se llama "Aprobado por la cámara". En el Senado, las propuestas propias y las remitidas se muestran por separado.
- Embudo de mociones por categoría, con el catálogo `pipeline/catalogos/estados.csv`.
- Primera acción de una moción = primer seguimiento posterior a la presentación con un estado distinto de "Para ser vista por la Junta de Portavoces".
- "Por congresista" divide por escaños legales (130 en 2021; 130 + 60 en 2026).
- Los datos crudos se guardan comprimidos en la rama `datos`, no en `main`.
- Publicación (aprobada el 11/12/2026): repositorio público https://github.com/Rodasluis/seguimiento-congreso, sitio en https://rodasluis.github.io/seguimiento-congreso/ desplegado por la acción `actualizar.yml`.

## Decisiones adoptadas (11/12/2026, después de la Fase 5)

- Actualización semanal (lunes 06:00 de Lima); el usuario aceptaría también mensual. El reporte Excel oficial de mociones se baja una vez al mes.
- En la rama `datos`, un paquete `.tar.xz` por corte más el manifiesto, y solo las tablas silver de votaciones (decisión 0003). Silver en Parquet con Zstandard.
- Los votos y firmas requeridos salen de `pipeline/catalogos/umbrales.csv` (Constitución arts. 131-132 con la Ley 31988; Reglamento de la Cámara de Diputados arts. 64, 100, 154, 157 y 161). El usuario indicó que nadie del OFC revisará esa parte: toda cifra debe citar artículo y página. Cuando la norma no precisa la base (el "45 % de votos" del art. 161 a, que se calcula sobre los 130 miembros), la columna `interpretacion` lo dice, y cada regla se contrasta con el resultado del portal en las votaciones reales.
- Las bases en Excel (`pipeline/exportar/`, con xlsxwriter) se generan en cada corte y se publican en la página Descargas. Las bases del OFC en `tests/fixtures/referencia/` son exportaciones públicas y pueden publicarse.

## Decisiones adoptadas (11/12/2026, rediseño del sitio)

- El nombre "Observatorio de la Función Congresal" no aparece en el sitio, en las bases en Excel, en las imágenes exportadas ni en el `User-Agent`: el tablero se presenta como proyecto independiente.
- En 2026-2031 el texto visible dice "diputados" y "senadores" (o "diputados y senadores"); "congresistas" solo para el Congreso unicameral 2021-2026. Las cifras divididas entre los integrantes se llaman "por escaño".
- Maqueta: menú superior sin barra lateral, cifras principales en tarjetas azul marino de contraste, tarjetas en rejillas de dos o tres columnas. Los gráficos siguen la guía de visualización (paleta categórica fija, tooltip en cada uno) y se revisan también a 390 px de ancho.

## Decisiones adoptadas (14/12/2026, segunda revisión del sitio)

- Redacción formal y analítica, sin explicaciones de lectura ("Cómo leer este gráfico", "Se actualiza cada lunes" y similares no se usan). Títulos declarativos, no preguntas; una frase con el hallazgo.
- Cada tarjeta muestra la definición exacta y sus notas a la vista, en el recuadro sombreado de azul (sin el rótulo "Definición exacta y notas"). No hay tabla plegable ni botón de imagen: un solo botón "Exportar datos" (CSV con los datos del gráfico).
- Siete pestañas: Inicio, Propuestas, Mociones, Control político, Votaciones, Diputados y senadores, Comparación 2021-2026. No hay páginas Buscar, Descargas ni Metodología.
- La búsqueda (título, número, autor y texto completo con Pagefind) es un filtro más de Propuestas y Mociones y afecta a toda la página; los resultados del índice se depuran para descartar emparejamientos difusos con ruido de OCR.
- Inicio es una guía explicativa sin gráficos repetidos: bicameralidad, ruta de una propuesta y de una moción (líneas de tiempo con artículo y página de la norma, y conteos al corte), control político con las firmas y votos exigidos, y "Cómo se elaboró este tablero" (`#metodologia`) con fuentes, términos, limitaciones, cita y licencias resumidos.
- Las bases en Excel se enlazan desde la cabecera de cada página, desde Inicio y desde el pie; `postbuild.mjs` las copia a `dist/descargas/` con nombre estable. La tabla de firmas y votos que exige la norma está en Control político (`#umbrales`).

## Decisiones adoptadas (15/12/2026, tercera revisión del sitio)

- Estilo minimalista: tipografía Geist (licencia OFL, alojada en `site/fuentes/` y copiada por `postbuild.mjs`), interfaz sobria con pocos colores (la paleta vigente es "cobalto y coral", más abajo; reemplazó al acento único verde esmeralda de esta revisión). Sin degradados, sombras decorativas ni barras de acento. Las barras por bancada llevan el color fijo de cada bancada (`bancadas.csv`; pedido del 15/12/2026), con "Multipartidario" y "Sin bancada" en gris; el resto de gráficos usa el color único de serie.
- Poco texto: cada tarjeta lleva título, una frase con el hallazgo, el gráfico y una línea corta de fuente. La definición exacta, las notas y la fuente completa se abren con el botón ⓘ de cada tarjeta y de cada cifra (reemplaza al recuadro azul a la vista de la revisión del 14/12/2026; la regla 3 se cumple desde ese panel).
- Filtros: etiqueta sobre el campo, selectores con flecha propia, opciones excluyentes como control segmentado, interruptores y una fila de fichas con los filtros aplicados (cada ficha quita el suyo; "Limpiar filtros" los quita todos).
- Inicio abreviado: las tres cámaras en cifras, las dos rutas como pasos numerados con conteo y norma, las reglas de control político como números, y "Cómo se elaboró este tablero" en cinco apartados plegados.

## Decisiones adoptadas (15/12/2026, criterio único de publicadas)

- "Publicadas en El Peruano" es una sola cifra en todo el tablero (indicador A6): cada norma cuenta una vez, en el registro donde concluyó su trámite, sumando Diputados, Senado (también lo que recibió de Diputados) y sesión conjunta. Siempre se muestra con su reparto en leyes y resoluciones legislativas.
- En "Congreso total", la etapa 5 del embudo (A2) es ese total; por cada norma publicada que el Senado recibió de Diputados se descuenta una propuesta de la etapa 4, donde queda su registro de origen (SPLEY no enlaza ambos registros y el detalle del expediente exige un token del navegador, que no se elude). El campo `segun_registro` conserva el conteo por registro. Lo mismo vale en el resumen del Excel de propuestas. Detalle en `docs/decisiones/0004-criterio-unico-publicadas.md`.
- La Comparación 2021-2026 cuenta solo leyes, por su fecha de publicación en el ADLP: es el subconjunto de leyes del total anterior.

## Decisiones adoptadas (15/12/2026, paleta cobalto y coral)

- El usuario eligió la paleta "cobalto y coral" entre tres vistas previas. Azul cobalto (`#2563eb`) para las cifras principales (primera tarjeta de cada página y Cámara de Diputados en Inicio) y las series de un solo color; coral (`#f2603b`) como segundo color (pestaña activa, fichas de filtros aplicados, segunda serie); neutros en gris azulado. El resto de la tercera revisión sigue vigente (Geist, poco texto, panel ⓘ, filtros).
- En Inicio, el Senado y la sesión conjunta llevan en tono suave el color de su serie (`COLOR_CAMARA`: Diputados azul, Senado coral, sesión conjunta turquesa).
- Las bancadas cambiaron de color con la paleta (orden fijo de `bancadas.csv`: azul, coral, turquesa, morado, ámbar, rosa y verde lima; "Multipartidario" y "Sin bancada" en gris). Los votos a favor, las abstenciones y los votos en contra siguen en verde, gris y rojo.
- Los valores están en `site/src/estilo.css`, `site/src/components/paleta.js` y `pipeline/catalogos/bancadas.csv`, y deben coincidir. Al cambiar un color se vuelve a pasar el verificador de paletas en claro (superficie `#ffffff`) y en oscuro (`#12141a`).

## Reglas del proyecto

1. Idioma: todo en español (interfaz, README, documentación, nombres de columnas visibles). Código y nombres de archivo en inglés o español, pero consistentes.
2. Terminología: usa "propuestas legislativas" en el texto visible. El nombre oficial "Listado de proposiciones legislativas" solo aparece en las líneas de fuente.
3. Cada cifra visible tiene tres cosas: definición exacta, fuente con fecha de corte y enlace al registro oficial. Nada de cifras sin trazabilidad.
4. Neutralidad: el tablero describe y no opina. Ningún indicador es un "ranking de mejores y peores congresistas" basado solo en volumen. Los ordenamientos muestran la definición al lado.
5. Datos crudos inmutables: nunca modifiques lo descargado; las transformaciones se hacen en capas posteriores y son reproducibles con un solo comando.
6. Cortesía con los servidores del Congreso: máximo 4 conexiones simultáneas, reintentos con espera creciente, `User-Agent` identificable, caché local y descarga incremental (solo lo nuevo o lo que cambió de estado). Nunca eludas un bloqueo del servidor: si un host devuelve 403, regístralo y sigue con otra fuente.
7. Antes de dar algo por terminado, verifica: totales contra los reportes oficiales, 0 errores de fórmula o de carga, y un conteo de filas por tabla en el log.
8. No subas PDFs al repositorio (pesan GB). Sube solo los Markdown derivados, los Parquet/JSON agregados y el código.
9. Pregúntame antes de: borrar datos, publicar en GitHub Pages por primera vez, o cambiar la definición de un indicador ya publicado.

## Notas técnicas verificadas

- 11/12/2026: `GET /mocion/{D|S}/2026/{n}` devuelve `seguimientos[]` del más reciente al más antiguo. Ordena siempre por `fecSeguimiento` ascendente. El texto de la moción es el primer adjunto del seguimiento más antiguo (en D/2026/86 es el adjunto 33807, no el 34720).
- 11/12/2026: cada firmante del JSON trae `congresistaId`, `nombre`, `sexo` y `desGpar` (bancada del firmante); la moción trae `mocionId`, `desLegis` y `observacion` (números de registro único).
- Los nombres de estado varían entre cámaras ("TRAMITADA POR ACUERDO DE JUNTA DE PORTAVOCES" en el Senado, "... DE LA JUNTA ..." en Diputados) y algunos seguimientos no traen estado: normaliza con un catálogo versionado, nunca editando el dato crudo.
- Entorno local: Windows 10, Node 26, Git, `uv` en `%USERPROFILE%\.local\bin` con Python 3.12 (el Python 3.14 del sistema no se usa). No hay `make`; `gh` está instalado. Los comandos del pipeline deben poder correr sin `make`.
