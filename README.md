# Tablero del desempeño del Congreso bicameral 2026-2031

Tablero web estático e interactivo sobre la actividad del Congreso de la República del Perú 2026-2031: Cámara de Diputados, Senado y Congreso en sesión conjunta. Cada cifra se compara con el Congreso unicameral 2021-2026 en el mismo punto de su periodo. Es un proyecto independiente: no está afiliado al Congreso ni habla en su nombre.

**Sitio:** https://rodasluis.github.io/seguimiento-congreso/ · **Código y datos:** https://github.com/Rodasluis/seguimiento-congreso

Cada cifra visible tiene tres cosas: su **definición exacta**, su **fuente con fecha de corte** y un **enlace al registro oficial**. El tablero describe y no opina: ningún indicador ordena a congresistas de "mejor" a "peor" por volumen.

## Qué mide

| Bloque | Indicadores | Página |
|---|---|---|
| A. Propuestas legislativas | Presentadas (A1), embudo por etapa (A2), superaron la comisión (A3), reingresos (A4), concentración de la autoría (A5), publicadas en El Peruano (A6), tiempos (A7) | Propuestas legislativas |
| B. Mociones y control político | Saludos (B1), embudo por categoría (B2), espera en la Junta de Portavoces (B3), interpelaciones y censuras (B4), comisiones (B5), invitaciones a ministros (B6) | Mociones, Control político |
| C. Votaciones | Votaciones con acta nominal (C1), asistencia y participación (C2), cohesión de bancada con el índice de Rice (C3) | Votaciones |
| D. Comparativo | Mismas medidas que el Congreso 2021-2026 al mismo día del periodo, validadas contra los informes oficiales (D1) | Comparación con 2021-2026 |

Además:

- ficha de cada diputado y senador, y búsqueda en el texto completo de las mociones y de las leyes publicadas desde los filtros de las páginas Propuestas legislativas y Mociones;
- para cada interpelación y censura, los votos que exige la norma (Constitución, arts. 131 y 132; Reglamento de la Cámara de Diputados), calculados con los diputados hábiles de cada acta;
- tres **bases en Excel** para descargar (enlazadas desde la cabecera de cada página, la página de inicio y el pie): propuestas legislativas, mociones y comparación 2021-2026. Traen hojas de datos con filtros, resúmenes con fórmulas auditables y un diccionario de columnas.

Las definiciones completas están en [`docs/indicadores.md`](docs/indicadores.md), que se genera desde [`pipeline/gold/definiciones.py`](pipeline/gold/definiciones.py). Esa es la única fuente de verdad de cada definición.

## Fuentes

Todas son registros públicos del Congreso de la República. El detalle de cada servicio, lo verificado y lo que no se usa está en [`docs/fuentes.md`](docs/fuentes.md).

- **SPLEY**, Sistema de Proposiciones Legislativas: listado de propuestas, dictámenes y autógrafas, periodos 2026-2031 y 2021-2026. En el portal oficial se llama "Listado de proposiciones legislativas".
- **SMOCIONES**, portal de mociones: listado y detalle de cada moción, con firmantes y movimientos, y las actas de votación adjuntas.
- **ADLP**, Archivo Digital de la Legislación del Perú: leyes publicadas, su expediente y el PDF de El Peruano.
- **Área de Estadística del Congreso**: "Funcionamiento del Congreso" y resúmenes mensuales, usados para validar el comparativo.

El tablero no usa servicios que piden verificación anti-robots, credenciales o tokens generados en el navegador. Tampoco intenta eludir esos controles ([`docs/decisiones/0002-controles-de-acceso.md`](docs/decisiones/0002-controles-de-acceso.md)).

## Metodología en breve

- **Capas.** Los datos descargados se guardan sin modificar en `data/raw`, en JSON comprimido y con un manifiesto de URL, hora y sha256. Las tablas limpias van en `data/silver` (Parquet) y los indicadores en `data/gold` (JSON). El sitio lee solo gold. Todo se reproduce con un comando.
- **Catálogos versionados.** Los estados, tipos de moción, proponentes y bancadas se normalizan con los CSV de [`pipeline/catalogos/`](pipeline/catalogos/), sin editar el dato descargado.
- **Congreso total.** Suma Diputados, Senado y sesión conjunta sin contar dos veces las propuestas que una cámara remite a la otra. "Por congresista" divide entre los escaños legales: 130 en 2021-2026 y 190 en 2026-2031.
- **Mismo día del periodo.** El comparativo cuenta desde la instalación del 27 de julio de cada Congreso hasta el mismo número de días transcurridos, con el mismo método en ambos periodos.
- **Textos y actas.** Los PDF se convierten a Markdown (`content/`) con su capa de texto o, si son imágenes, con OCR en español (Tesseract). Cada acta de votación se valida contra los cuadros de totales que ella misma imprime, y una muestra se revisó a mano.
- **Verificación.** Las pruebas comparan los totales con las bases de referencia del OFC y con los informes oficiales del Área de Estadística. Cada corrida registra el conteo de filas por tabla en `data/logs/`.

Las fuentes, los términos y las limitaciones se resumen en la sección **Cómo se elaboró este tablero** de la página de inicio. Lo hecho y lo pendiente de cada fase está en [`docs/fases.md`](docs/fases.md).

## Cómo reproducirlo

Requisitos:

- [uv](https://docs.astral.sh/uv/), que instala Python 3.12;
- Node.js 18 o superior;
- para los textos y las actas, Tesseract 5 con el modelo `spa` (en Ubuntu: `sudo apt-get install tesseract-ocr tesseract-ocr-spa`).

```sh
uv sync                                   # dependencias de Python
uv run python -m pipeline all             # descarga incremental + línea base 2021 + silver + gold
uv run python -m pipeline pdf             # textos de mociones y leyes (Markdown)
uv run python -m pipeline votaciones      # actas de votación (OCR)
uv run python -m pipeline gold            # recalcula los indicadores con todo lo anterior
uv run python -m pipeline excel           # bases en Excel en data/exportes/
uv run python -m pipeline test            # pruebas

cd site && npm ci && npm run build        # sitio estático en site/dist
npm run dev                               # vista previa local
```

Para obtener solo las bases en Excel actualizadas (extracción y procesamiento en un paso):

```sh
uv run python -m pipeline bases           # descarga lo nuevo + silver + gold + Excel (data/exportes/)
```

Los datos crudos de la rama `datos` vienen empaquetados por corte. Para trabajar con ellos:

```sh
git worktree add .datos datos && cp -a .datos/data/paquetes data/ && mkdir -p data/raw && cp .datos/data/raw/manifiesto.jsonl data/raw/
uv run python -m pipeline restaurar       # reconstruye data/raw desde data/paquetes
uv run python -m pipeline empaquetar      # empaqueta los cortes nuevos
```

En Linux, el `Makefile` ofrece los mismos pasos (`make all`, `make test`, `make site`).

## Estructura

```
pipeline/            código: fuentes/ (descarga), silver/, gold/, pdf/ (textos y actas), catalogos/
data/gold/           indicadores en JSON (los lee el sitio)
data/raw, data/silver  datos crudos y tablas limpias (copia de trabajo; no se versionan en `main`)
data/paquetes/       datos crudos empaquetados por corte (.tar.xz): viven en la rama `datos`
data/exportes/       bases en Excel generadas en cada corte (se publican en el sitio)
content/             textos de mociones y leyes en Markdown (sin los PDF)
site/                sitio en Observable Framework
docs/                fuentes, indicadores, decisiones y avance por fases
tests/               pruebas y bases de referencia del OFC
```

## Actualización automática

La acción [`actualizar.yml`](.github/workflows/actualizar.yml) corre cada lunes a las 06:00 de Lima. También se puede lanzar a mano desde la pestaña Actions. Para pasar a una actualización mensual, basta cambiar su `cron` por `"0 11 1 * *"`. En cada corrida:

1. Restaura los datos crudos desde los paquetes de la rama `datos`.
2. Descarga solo lo nuevo o lo que cambió.
3. Recalcula las capas, genera las bases en Excel y pasa las pruebas.
4. Publica el sitio en GitHub Pages.
5. Guarda el corte: gold y textos en `main`; los crudos del corte, en un paquete `.tar.xz` en `datos`.

La rama `datos` crece unos 30 MB en el primer año y alrededor de 0.5 GB en el periodo completo. La evaluación de formatos y las cifras medidas están en [`docs/decisiones/0003-almacenamiento-y-frecuencia.md`](docs/decisiones/0003-almacenamiento-y-frecuencia.md).

Si los servidores del Congreso rechazan la conexión desde GitHub, la acción lo registra y publica con el último corte disponible.

**Cortesía con los servidores:**

- como máximo 4 conexiones simultáneas;
- pausas entre consultas y reintentos con espera creciente;
- `User-Agent` identificable y caché local;
- si un servidor responde 403, se registra en `data/logs/bloqueos.jsonl` y no se insiste.

## Cómo citar

> *Tablero del desempeño del Congreso bicameral 2026-2031.* Datos del Congreso de la República (SPLEY, SMOCIONES y Archivo Digital de la Legislación), corte del [fecha de corte de la cifra citada]. https://rodasluis.github.io/seguimiento-congreso/. Consultado el [fecha de consulta].

Indica siempre la fecha de corte que aparece debajo de cada gráfico: las cifras cambian con cada actualización.

## Licencias

- **Código:** MIT ([`LICENSE`](LICENSE)).
- **Datos derivados:** tablas, indicadores y textos en Markdown que produce este repositorio, bajo Creative Commons Atribución 4.0 Internacional ([`LICENSE-DATOS.md`](LICENSE-DATOS.md)).
- **Datos de origen:** pertenecen al Congreso de la República.
- **Tipografía del sitio:** Geist, bajo SIL Open Font License 1.1 ([`site/fuentes/LICENCIA-Geist.txt`](site/fuentes/LICENCIA-Geist.txt)).
