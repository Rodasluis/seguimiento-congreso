# Rama `datos`

Datos crudos del [Tablero del desempeño del Congreso bicameral 2026-2031](https://rodasluis.github.io/seguimiento-congreso/), tal como se descargaron de los servicios públicos del Congreso de la República. El código, los indicadores y la documentación están en la rama `main`.

- `data/paquetes/`: un archivo `.tar.xz` por corte de descarga, con las respuestas JSON sin modificar. `indice.jsonl` lista cada paquete, su huella sha256 y los archivos que contiene.
- `data/raw/manifiesto.jsonl`: una línea por archivo descargado, con fuente, URL, fecha y hora del corte y huella sha256 del contenido.
- `data/silver/votaciones.parquet` y `votos.parquet`: lectura de las actas de votación del Pleno (OCR), que no se puede rehacer sin los PDF.

Para reconstruir la capa raw desde `main`: copia `data/paquetes/` y `data/raw/manifiesto.jsonl` a tu copia de trabajo y corre `uv run python -m pipeline restaurar`. La acción semanal agrega un paquete por corte; los paquetes anteriores no se modifican. Formato y tamaños: `docs/decisiones/0003-almacenamiento-y-frecuencia.md` en `main`.

Licencia de los datos derivados: CC BY 4.0 (ver `LICENSE-DATOS.md` en `main`).
