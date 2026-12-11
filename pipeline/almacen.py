"""Almacenamiento compacto de la capa raw para la rama `datos` (docs/decisiones/0003-almacenamiento-y-frecuencia.md).

`data/raw/` sigue siendo la copia de trabajo: un .json.gz por respuesta, como llega del
servidor (regla 5). Para guardarla en git se empaqueta cada corte en un solo archivo
`data/paquetes/{corte}.tar.xz` con el JSON sin comprimir adentro: la compresión sólida
aprovecha que las páginas de un listado y los detalles de las mociones se parecen entre sí
y pesa unas cinco veces menos que los .gz sueltos.

El contenido no cambia: cada archivo conserva el sha256 que registró el manifiesto al
descargarlo, y `restaurar` lo comprueba antes de escribir. `indice.jsonl` dice qué
archivos tiene cada paquete; un paquete nunca se reescribe (si aparecen archivos nuevos de
un corte ya empaquetado, van a un paquete adicional `{corte}_2.tar.xz`).
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import logging
import lzma
import tarfile
from collections import defaultdict
from pathlib import Path

from . import config

log = logging.getLogger("pipeline.almacen")

PAQUETES = config.DATA / "paquetes"
PRESET_XZ = 9 | lzma.PRESET_EXTREME


def _sha(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _miembro(archivo: str) -> str:
    """Nombre dentro del paquete: el .json.gz se guarda como .json (sin la compresión individual)."""
    return archivo[:-3] if archivo.endswith(".gz") else archivo


def _leer_jsonl(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def indice(dir_paquetes: Path = PAQUETES) -> list[dict]:
    return _leer_jsonl(dir_paquetes / "indice.jsonl")


def _tar(miembros: list[tuple[str, bytes]]) -> bytes:
    """tar determinista: mismo contenido, mismos bytes (sin fechas, dueños ni permisos variables)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as t:
        for nombre, datos in miembros:
            info = tarfile.TarInfo(nombre)
            info.size, info.mtime, info.mode = len(datos), 0, 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            t.addfile(info, io.BytesIO(datos))
    return buf.getvalue()


def empaquetar(dir_raw: Path = config.RAW, dir_paquetes: Path = PAQUETES) -> dict:
    """Empaqueta los archivos del manifiesto que aún no están en ningún paquete, un paquete por corte."""
    registros = _leer_jsonl(dir_raw / "manifiesto.jsonl")
    ya = {a for p in indice(dir_paquetes) for a in p["archivos"]}
    por_corte: dict[str, list[dict]] = defaultdict(list)
    for r in registros:
        if r["archivo"] not in ya:
            por_corte[r["corte_id"]].append(r)
    dir_paquetes.mkdir(parents=True, exist_ok=True)
    resumen = {"paquetes_nuevos": 0, "archivos": 0, "bytes_gz": 0, "bytes_paquetes": 0, "faltantes": []}
    for corte in sorted(por_corte):
        miembros, archivos, bytes_gz = [], [], 0
        for r in sorted(por_corte[corte], key=lambda r: r["archivo"]):
            ruta = dir_raw / r["archivo"]
            if not ruta.exists():
                resumen["faltantes"].append(r["archivo"])
                continue
            datos = ruta.read_bytes()
            plano = gzip.decompress(datos) if r["archivo"].endswith(".gz") else datos
            if _sha(plano) != r["sha256"]:
                raise ValueError(f"{r['archivo']}: el contenido no coincide con el sha256 del manifiesto")
            miembros.append((_miembro(r["archivo"]), plano))
            archivos.append(r["archivo"])
            bytes_gz += len(datos)
        if not miembros:
            continue
        nombre, k = f"{corte}.tar.xz", 2
        while (dir_paquetes / nombre).exists():
            nombre, k = f"{corte}_{k}.tar.xz", k + 1
        comprimido = lzma.compress(_tar(miembros), preset=PRESET_XZ)
        tmp = dir_paquetes / (nombre + ".tmp")
        tmp.write_bytes(comprimido)
        tmp.replace(dir_paquetes / nombre)
        with open(dir_paquetes / "indice.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"paquete": nombre, "corte_id": corte, "sha256": _sha(comprimido), "bytes": len(comprimido),
                                "bytes_gz_sueltos": bytes_gz, "archivos": archivos}, ensure_ascii=False) + "\n")
        log.info("Paquete %s: %s archivos, %s KB (los .gz sueltos pesan %s KB)", nombre, len(archivos),
                 len(comprimido) // 1024, bytes_gz // 1024)
        resumen["paquetes_nuevos"] += 1
        resumen["archivos"] += len(archivos)
        resumen["bytes_gz"] += bytes_gz
        resumen["bytes_paquetes"] += len(comprimido)
    if resumen["faltantes"]:
        log.warning("%s archivos del manifiesto no están en data/raw y no se empaquetaron", len(resumen["faltantes"]))
    return resumen


def restaurar(dir_paquetes: Path = PAQUETES, dir_raw: Path = config.RAW) -> dict:
    """Reconstruye data/raw desde los paquetes; no toca los archivos que ya existen."""
    manifiesto = {r["archivo"]: r for r in _leer_jsonl(dir_raw / "manifiesto.jsonl")}
    escritos = existentes = 0
    for p in indice(dir_paquetes):
        comprimido = (dir_paquetes / p["paquete"]).read_bytes()
        if _sha(comprimido) != p["sha256"]:
            raise ValueError(f"El paquete {p['paquete']} está dañado (sha256 distinto al del índice)")
        archivo_de = {_miembro(a): a for a in p["archivos"]}
        with tarfile.open(fileobj=io.BytesIO(lzma.decompress(comprimido)), mode="r:") as t:
            for info in t.getmembers():
                archivo = archivo_de[info.name]
                destino = dir_raw / archivo
                if destino.exists():
                    existentes += 1
                    continue
                plano = t.extractfile(info).read()
                esperado = manifiesto.get(archivo, {}).get("sha256")
                if esperado and _sha(plano) != esperado:
                    raise ValueError(f"{archivo}: el contenido del paquete no coincide con el manifiesto")
                destino.parent.mkdir(parents=True, exist_ok=True)
                tmp = destino.with_name(destino.name + ".tmp")
                tmp.write_bytes(gzip.compress(plano, mtime=0) if archivo.endswith(".gz") else plano)
                tmp.replace(destino)
                escritos += 1
    log.info("Restaurados %s archivos crudos desde %s paquetes (%s ya existían)", escritos, len(indice(dir_paquetes)), existentes)
    return {"paquetes": len(indice(dir_paquetes)), "restaurados": escritos, "ya_existian": existentes}
