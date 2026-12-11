"""Contratos de esquema de las fuentes.

El API del Congreso no está documentado y puede cambiar sin aviso (sección 10 del encargo).
Cada respuesta que usamos se compara con los campos esperados: si falta un campo que el
pipeline necesita, la corrida falla con un mensaje claro (y la acción semanal alerta).
Los campos nuevos solo se anotan en el log.
"""
from __future__ import annotations

import json
import logging

from . import config

log = logging.getLogger("pipeline.esquemas")


class CambioDeEsquema(Exception):
    pass


def _contratos() -> dict[str, list[str]]:
    with open(config.ESQUEMAS / "contratos.json", encoding="utf-8") as f:
        return json.load(f)


_CONTRATOS = _contratos()
_avisados: set[tuple[str, str]] = set()


def verificar(nombre: str, registro: dict, contexto: str = "") -> None:
    """Comprueba que `registro` tiene los campos del contrato `nombre`."""
    esperados = _CONTRATOS[nombre]
    faltan = [c for c in esperados if c not in registro]
    if faltan:
        raise CambioDeEsquema(
            f"La fuente cambió de esquema en '{nombre}' {contexto}: faltan los campos {faltan}. "
            f"Campos recibidos: {sorted(registro)}. Revisa pipeline/esquemas/contratos.json y el código que los usa."
        )
    for nuevo in sorted(set(registro) - set(esperados)):
        if (nombre, nuevo) not in _avisados:
            _avisados.add((nombre, nuevo))
            log.info("Campo no contemplado en '%s': %s", nombre, nuevo)
