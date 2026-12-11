# 0003. Frecuencia semanal y almacenamiento compacto de los datos crudos

Fecha: 11/12/2026. Estado: adoptada. Pedido del usuario: "No es necesaria una actualización diaria; pienso en una semanal o incluso mensual. Sobre el espacio de almacenamiento, evalúa otros formatos que pesen menos."

## Decisión

| Tema | Antes | Ahora |
|---|---|---|
| Frecuencia | Cada día, 06:00 de Lima | Cada lunes, 06:00 de Lima; a mano cuando haga falta. Para pasar a mensual se cambia una línea del cron (`"0 11 1 * *"`) |
| Datos crudos en la rama `datos` | Un `.json.gz` por respuesta, sueltos | Un paquete `.tar.xz` por corte con el JSON sin comprimir adentro (`data/paquetes/`), más el manifiesto |
| Tablas silver en la rama `datos` | Todas, reemplazadas en cada corte (la historia de git guarda cada versión) | Solo `votaciones` y `votos` (lecturas de actas por OCR, que no se pueden rehacer sin los PDF). Las demás se reconstruyen desde los crudos en 6 segundos |
| Compresión de Parquet | Snappy | Zstandard |
| Reporte Excel oficial de mociones | En cada corte | El primer corte de cada mes (`OFC_REPORTE_EXCEL=siempre` vuelve al comportamiento anterior) |
| Actas de votación (PDF) | Se volvían a bajar si se perdía la caché de la acción | Un acta ya leída con la misma versión del lector no se vuelve a bajar: la lectura vive en silver |

En la copia de trabajo (`data/raw/`) nada cambia: el pipeline sigue leyendo un `.json.gz` por respuesta. `uv run python -m pipeline empaquetar` crea los paquetes de los cortes nuevos y `uv run python -m pipeline restaurar` reconstruye `data/raw/` desde ellos.

## Mediciones (datos del 11/12/2026, día 137 del periodo)

Cada celda es el tamaño total del grupo (KB). Medido con `zstandard` 0.23 y `lzma` de Python 3.12. Ningún formato altera el contenido.

| Grupo | Archivos | JSON sin comprimir | gzip por archivo (antes) | xz por archivo | zstd 19 por archivo | zstd 19 con diccionario | **tar.xz por corte (elegido)** | tar.zst 19 por corte |
|---|---|---|---|---|---|---|---|---|
| Listado de SPLEY (se baja completo en cada corte) | 241 | 3,429 | 603 | 529 | 546 | 366 | **113** | 123 |
| Listados y filtros de mociones (cada corte) | 22 | 1,373 | 220 | 194 | 202 | 227 | **112** | 118 |
| Detalle de cada moción (solo nuevas o con cambios) | 1,731 | 5,803 | 1,940 | 2,002 | 1,943 | 667 | **387** | 423 |
| Línea base 2021-2026 (se baja una vez) | 234 | 5,844 | 971 | 834 | 869 | 690 | **426** | 461 |

- **Paquete por corte frente a archivos sueltos:** comprimir cada archivo por separado (xz o zstd) apenas mejora el gzip, porque cada respuesta es pequeña. Comprimir el corte entero como un solo bloque aprovecha que las páginas de un listado repiten las mismas claves y valores, y pesa de 2 a 5 veces menos.
- **xz frente a zstd:** xz da un 5 % a 10 % menos y viene con Python, sin dependencias nuevas. zstd es más rápido, pero aquí la velocidad no importa: empaquetar todo tarda 15 segundos y restaurar, 1.6 segundos.
- **Diccionario zstd:** queda entre ambos y obliga a guardar y versionar el diccionario.
- **Reporte Excel de mociones (297 KB por corte):** ya es un ZIP y no se comprime más. Es casi la mitad de lo que crece cada corte semanal, y por eso se baja una vez al mes.
- **Silver:** pasa de 1,904 KB a 1,244 KB con Zstandard. Igual sale de la rama `datos`: se reconstruye desde los crudos en cada corrida.

Prueba de ida y vuelta: los 2,245 archivos del 11/12/2026 caben en 5 paquetes que suman 1,236 KB (los `.gz` sueltos pesan 4,046 KB). Al restaurarlos en una carpeta vacía, los 2,245 tienen el mismo contenido (`tests/test_almacen.py` lo comprueba con datos de prueba en cada corrida).

## Cuánto crecerá la rama `datos`

Estimación por corte semanal: listados de SPLEY y de mociones completos, más el detalle de las mociones nuevas o con cambios, más un reporte Excel al mes.

| | Diario con el formato anterior | Semanal con paquetes | Mensual con paquetes |
|---|---|---|---|
| Hoy (día 137) | ~3.4 MB por corte (1.5 crudos + 1.9 silver) | ~0.3 MB por corte + 0.3 MB al mes | ~0.6 MB por corte |
| Primer año | ~1.2 GB | ~30 MB | ~10 MB |
| Periodo completo (5 años; los listados crecen con el número de propuestas y mociones) | más de 6 GB | ~0.5 GB | ~150-250 MB |

GitHub recomienda mantener un repositorio por debajo de 1 GB y lo limita a 5 GB. Con la frecuencia semanal y los paquetes, el periodo completo cabe con holgura.

## Alternativas evaluadas y no adoptadas

- **Delta entre cortes:** guardar solo lo que cambió respecto del corte anterior, con zstd `--patch-from` o un diccionario igual al corte previo. Pesaría mucho menos, porque de una semana a otra los listados casi no cambian. A cambio, cada corte dependería del anterior: un paquete dañado rompería la cadena y restaurar sería más lento. Queda como siguiente paso si la rama `datos` pasa de unos 500 MB.
- **Dejar que git haga el delta:** git ya comprime por diferencias entre versiones de un mismo archivo. Exigiría reorganizar la capa raw en un "último listado" que se sobrescribe, con la historia solo en git, y la copia de trabajo crecería con cada corte. Es un cambio mayor del pipeline.
- **Borrar cortes antiguos de la rama:** la regla 9 exige consultar antes de borrar datos. No se hace.
