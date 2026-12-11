"""Configuración central del pipeline: rutas, hosts y reglas de cortesía."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
LOGS = DATA / "logs"
CACHE = ROOT / ".cache"
PDF_CACHE = CACHE / "pdf"
CONTENT = ROOT / "content"
CATALOGOS = Path(__file__).resolve().parent / "catalogos"
ESQUEMAS = Path(__file__).resolve().parent / "esquemas"
REFERENCIA = ROOT / "tests" / "fixtures" / "referencia"

TZ = ZoneInfo("America/Lima")

# --- Hosts verificados en la Fase 0 (ver docs/fuentes.md) ---
API_SMOCIONES = "https://api.congreso.gob.pe/smociones-portal-service"
API_SPLEY = "https://api.congreso.gob.pe/spley-portal-service"
PORTAL_SMOCIONES = "https://wb2server.congreso.gob.pe/smociones-portal"
PORTAL_SPLEY = "https://wb2server.congreso.gob.pe/spley-portal"

# --- Cortesía con los servidores del Congreso (regla 6) ---
USER_AGENT = os.environ.get(
    "OFC_USER_AGENT",
    "OFC-tablero-congreso/0.1 (proyecto independiente; uso no comercial; +https://github.com/Rodasluis/seguimiento-congreso)",
)
MAX_CONEXIONES = 4          # máximo de solicitudes simultáneas
PAUSA_ENTRE_SOLICITUDES = 0.25  # segundos que cada hilo espera tras cada solicitud
REINTENTOS = 5              # con espera creciente 1, 2, 4, 8, 16 s
TIEMPO_ESPERA = 60          # segundos por solicitud

# Reporte Excel oficial de mociones: "mensual" (el primer corte de cada mes) o "siempre".
REPORTE_EXCEL = os.environ.get("OFC_REPORTE_EXCEL", "mensual")

# --- Periodos ---
PERIODO_ACTUAL = 2026
PERIODO_ANTERIOR = 2021
INSTALACION = {
    # Día 0 del comparativo: inicio del periodo legislativo según el API de SPLEY
    # (periodo-parlamentario: fecIni del primer periodo legislativo). Ver docs/fuentes.md.
    2021: "2021-07-27",
    2026: "2026-07-27",
}
ESCANOS = {2021: {"C": 130}, 2026: {"D": 130, "S": 60}}

CAMARAS = {"D": "Cámara de Diputados", "S": "Senado de la República", "C": "Congreso de la República"}


def ahora() -> datetime:
    return datetime.now(TZ)


def corte_id(momento: datetime | None = None) -> str:
    """Identificador de corte: fecha y hora de Lima, p. ej. 2026-12-11T1105."""
    m = momento or ahora()
    return m.strftime("%Y-%m-%dT%H%M")


for _p in (RAW, SILVER, GOLD, LOGS, PDF_CACHE):
    _p.mkdir(parents=True, exist_ok=True)
