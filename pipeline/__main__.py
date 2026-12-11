"""Punto de entrada del pipeline.

    uv run python -m pipeline all          descarga + línea base 2021 + silver + gold
    uv run python -m pipeline bases        extracción y procesamiento: descarga + silver + gold + bases en Excel
    uv run python -m pipeline descargar    solo descarga (incremental)
    uv run python -m pipeline silver       reconstruye las tablas silver desde data/raw
    uv run python -m pipeline gold         recalcula los indicadores desde data/silver
    uv run python -m pipeline excel        genera las bases en Excel (data/exportes/) desde silver y gold
    uv run python -m pipeline pdf          Fase 2: PDF a Markdown e índice de búsqueda
    uv run python -m pipeline votaciones   Fase 3: actas de votación (OCR)
    uv run python -m pipeline historico    Fase 4: línea base 2021-2026 (solo pide lo que falta)
    uv run python -m pipeline empaquetar   empaqueta los cortes nuevos de data/raw (un .tar.xz por corte)
    uv run python -m pipeline restaurar    reconstruye data/raw desde data/paquetes
    uv run python -m pipeline test         pruebas (pytest)
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys

from . import config


def _configurar_log(corte: str) -> None:
    config.LOGS.mkdir(parents=True, exist_ok=True)
    fmt = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(config.LOGS / f"corrida_{corte}.log", encoding="utf-8"),
        ],
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)


def cmd_descargar(corte: str, args: argparse.Namespace) -> dict:
    from .fuentes import adlp, smociones, spley

    resumen = {}
    if args.fuente in (None, "smociones"):
        resumen["smociones"] = smociones.descargar(corte, completo=args.completo)
    if args.fuente in (None, "spley"):
        resumen["spley"] = spley.descargar(corte)
    if args.fuente in (None, "adlp"):
        resumen["adlp"] = adlp.descargar(corte)
    return resumen


def cmd_silver(corte: str, args: argparse.Namespace) -> dict:
    from .silver import construir

    return construir.todo()


def cmd_gold(corte: str, args: argparse.Namespace) -> dict:
    from .gold import indicadores

    return indicadores.todo()


def cmd_pdf(corte: str, args: argparse.Namespace) -> dict:
    from .pdf import markdown

    return markdown.todo(corte, limite=args.limite)


def cmd_votaciones(corte: str, args: argparse.Namespace) -> dict:
    from .pdf import votaciones

    return votaciones.todo(corte, limite=args.limite)


def cmd_historico(corte: str, args: argparse.Namespace) -> dict:
    from .fuentes import historico

    return historico.descargar(corte)


def cmd_excel(corte: str, args: argparse.Namespace) -> dict:
    from .exportar import excel

    return excel.todo()


def cmd_empaquetar(corte: str, args: argparse.Namespace) -> dict:
    from . import almacen

    return almacen.empaquetar()


def cmd_restaurar(corte: str, args: argparse.Namespace) -> dict:
    from . import almacen

    return almacen.restaurar()


def cmd_test(corte: str, args: argparse.Namespace) -> dict:
    code = subprocess.call([sys.executable, "-m", "pytest", str(config.ROOT / "tests")])
    if code:
        sys.exit(code)
    return {"pytest": "ok"}


def main() -> None:
    p = argparse.ArgumentParser(prog="pipeline", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["all", "bases", "descargar", "silver", "gold", "excel", "pdf", "votaciones", "historico",
                                       "empaquetar", "restaurar", "test"])
    p.add_argument("--fuente", choices=["smociones", "spley", "adlp"], default=None)
    p.add_argument("--completo", action="store_true", help="vuelve a pedir el detalle de todas las mociones")
    p.add_argument("--limite", type=int, default=None, help="máximo de documentos a procesar (pdf, votaciones)")
    args = p.parse_args()

    corte = config.corte_id()
    _configurar_log(corte)
    log = logging.getLogger("pipeline")
    log.info("Inicio '%s' (corte %s)", args.comando, corte)

    pasos = {
        "descargar": [cmd_descargar],
        "silver": [cmd_silver],
        "gold": [cmd_gold],
        "pdf": [cmd_pdf],
        "votaciones": [cmd_votaciones],
        "historico": [cmd_historico],
        "excel": [cmd_excel],
        "empaquetar": [cmd_empaquetar],
        "restaurar": [cmd_restaurar],
        "test": [cmd_test],
        "all": [cmd_descargar, cmd_historico, cmd_silver, cmd_gold],
        "bases": [cmd_descargar, cmd_silver, cmd_gold, cmd_excel],
    }[args.comando]
    resumen = {}
    for paso in pasos:
        resumen[paso.__name__.removeprefix("cmd_")] = paso(corte, args)
    log.info("Resumen: %s", json.dumps(resumen, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
