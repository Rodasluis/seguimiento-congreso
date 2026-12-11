"""Capa raw: guarda las respuestas tal como llegan, sin modificarlas (regla 5).

Cada archivo se escribe una sola vez (nunca se sobrescribe) y queda registrado en
`data/raw/manifiesto.jsonl` con su corte, URL de origen, hash y tamaño. La única
alteración deliberada es la eliminación del campo `dni` en los catálogos de
congresistas (minimización de datos personales; ver docs/fuentes.md).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import threading
from pathlib import Path
from typing import Any

from . import config

MANIFIESTO = config.RAW / "manifiesto.jsonl"
_lock = threading.Lock()

CAMPOS_PERSONALES = {"dni"}


def _sin_personales(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _sin_personales(v) for k, v in obj.items() if k not in CAMPOS_PERSONALES}
    if isinstance(obj, list):
        return [_sin_personales(v) for v in obj]
    return obj


def sha256(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def guardar_json(ruta_rel: str, obj: Any, *, corte: str, fuente: str, url: str) -> Path:
    datos = json.dumps(_sin_personales(obj), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return guardar_bytes(ruta_rel + ".json.gz", gzip.compress(datos, mtime=0), corte=corte, fuente=fuente, url=url,
                         hash_contenido=sha256(datos))


def guardar_bytes(ruta_rel: str, datos: bytes, *, corte: str, fuente: str, url: str,
                  hash_contenido: str | None = None) -> Path:
    ruta = config.RAW / ruta_rel
    if ruta.exists():
        raise FileExistsError(f"La capa raw es inmutable y {ruta} ya existe")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_bytes(datos)
    tmp.replace(ruta)
    registro = {
        "corte_id": corte,
        "fuente": fuente,
        "archivo": ruta.relative_to(config.RAW).as_posix(),
        "url": url,
        "sha256": hash_contenido or sha256(datos),
        "bytes": len(datos),
        "fecha_hora": config.ahora().isoformat(timespec="seconds"),
    }
    with _lock:
        with open(MANIFIESTO, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return ruta


def leer_json(ruta: Path) -> Any:
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return json.load(f)


def manifiesto() -> list[dict]:
    if not MANIFIESTO.exists():
        return []
    with open(MANIFIESTO, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def ultimo_corte(fuente: str) -> str | None:
    cortes = sorted({r["corte_id"] for r in manifiesto() if r["fuente"] == fuente})
    return cortes[-1] if cortes else None
