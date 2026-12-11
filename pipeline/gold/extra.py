"""Indicadores de fases posteriores que dependen de datos opcionales.

- C (votaciones): si existe data/silver/votaciones.parquet (Fase 3).
- D (comparativo 2021-2026): si existe data/silver/propuestas_2021.parquet (Fase 4).
Si los datos no existen, no se genera nada y el sitio muestra la sección como pendiente.
"""
from __future__ import annotations

import logging

from .. import config

log = logging.getLogger("pipeline.gold")


def todo() -> dict[str, int]:
    n: dict[str, int] = {}
    if (config.SILVER / "votaciones.parquet").exists():
        from . import votaciones

        n.update(votaciones.todo())
    if (config.SILVER / "propuestas_2021.parquet").exists():
        from . import comparativo

        n.update(comparativo.todo())
    return n
