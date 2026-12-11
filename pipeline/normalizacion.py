"""Catálogos versionados y funciones de normalización.

Los catálogos viven en pipeline/catalogos/*.csv y se revisan como código. Si aparece un
valor que ningún catálogo contempla (un estado o tipo nuevo del portal), el pipeline
falla con un mensaje que dice qué agregar: así un cambio de la fuente nunca se clasifica
en silencio.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

import pandas as pd

from . import config


class ValorNoCatalogado(Exception):
    pass


def norm(texto: object) -> str:
    """Mayúsculas, sin espacios dobles ni en los extremos. Conserva las tildes."""
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return ""
    return re.sub(r"\s+", " ", str(texto)).strip().upper()


def clave_nombre(nombre: object) -> str:
    """Clave para cruzar nombres entre fuentes: sin tildes, mayúsculas, solo letras y coma."""
    s = unicodedata.normalize("NFKD", norm(nombre))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^A-Z, ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


@lru_cache
def _csv(nombre: str) -> pd.DataFrame:
    return pd.read_csv(config.CATALOGOS / nombre, dtype=str, keep_default_na=False)


def bancadas() -> pd.DataFrame:
    df = _csv("bancadas.csv").copy()
    df["orden"] = df["orden"].astype(int)
    df["es_bancada"] = df["es_bancada"] == "true"
    return df


@lru_cache
def _bancada_por_nombre() -> dict[str, str]:
    m: dict[str, str] = {}
    for _, r in bancadas().iterrows():
        for v in r["variantes"].split("|"):
            m[norm(v)] = r["bancada_id"]
        m[norm(r["nombre_canonico"])] = r["bancada_id"]
    return m


@lru_cache
def _bancada_por_gid() -> dict[str, str]:
    return {r["grupo_parlamentario_id"]: r["bancada_id"] for _, r in bancadas().iterrows() if r["grupo_parlamentario_id"]}


def bancada_id(nombre: object = None, grupo_id: object = None) -> str:
    if grupo_id not in (None, "") and not (isinstance(grupo_id, float) and pd.isna(grupo_id)):
        gid = str(int(grupo_id))
        if gid in _bancada_por_gid():
            return _bancada_por_gid()[gid]
        raise ValorNoCatalogado(f"Grupo parlamentario {gid} ({nombre}) no está en pipeline/catalogos/bancadas.csv")
    n = norm(nombre)
    if n in _bancada_por_nombre():
        return _bancada_por_nombre()[n]
    raise ValorNoCatalogado(f"Bancada '{nombre}' no está en pipeline/catalogos/bancadas.csv (columna variantes)")


@lru_cache
def _tipos_mocion() -> dict[tuple[str, str], tuple[str, bool]]:
    return {(r["camara"], norm(r["tipo_portal"])): (r["categoria"], r["control_politico"] == "true")
            for _, r in _csv("tipos_mocion.csv").iterrows()}


def categoria_mocion(camara: str, tipo_portal: str) -> tuple[str, bool]:
    clave = (camara, norm(tipo_portal))
    if clave not in _tipos_mocion():
        raise ValorNoCatalogado(f"Tipo de moción '{tipo_portal}' ({camara}) no está en pipeline/catalogos/tipos_mocion.csv")
    return _tipos_mocion()[clave]


@lru_cache
def _estados_mocion() -> dict[str, tuple[int, str]]:
    return {norm(r["estado_portal"]): (int(r["etapa_orden"]), r["etapa"]) for _, r in _csv("estados_mocion.csv").iterrows()}


ETAPAS_MOCION = ["Presentada", "Leída", "En agenda", "Tramitada", "Aprobada", "Archivada", "Retirada"]


def etapa_mocion(estado: object) -> tuple[int | None, str | None]:
    n = norm(estado)
    if not n:
        return None, None
    if n not in _estados_mocion():
        raise ValorNoCatalogado(f"Estado de moción '{estado}' no está en pipeline/catalogos/estados_mocion.csv")
    return _estados_mocion()[n]


@lru_cache
def _estados_propuesta() -> dict[tuple[int, str], int]:
    return {(int(r["periodo"]), norm(r["estado_portal"])): int(r["etapa"]) for _, r in _csv("estados_propuesta.csv").iterrows()}


ETAPAS_PROPUESTA = {
    1: "1. Presentado",
    2: "2. En comisión",
    3: "3. Con dictamen o en Pleno",
    4: "4. Aprobado por la cámara",
    5: "5. Publicada en El Peruano",
    6: "6. Archivado o retirado",
}


def etapa_propuesta(periodo: int, estado: object) -> int:
    clave = (periodo, norm(estado))
    if clave not in _estados_propuesta():
        raise ValorNoCatalogado(f"Estado de propuesta '{estado}' ({periodo}) no está en pipeline/catalogos/estados_propuesta.csv")
    return _estados_propuesta()[clave]


@lru_cache
def _proponentes() -> dict[tuple[str, str], str]:
    return {(r["camara"], norm(r["proponente_portal"])): r["tipo_proponente"] for _, r in _csv("proponentes.csv").iterrows()}


def tipo_proponente(camara: str, proponente: object) -> str:
    p = _proponentes()
    return p.get((camara, norm(proponente))) or p[(camara, "*")]


def tipo_propuesta(titulo: object) -> str:
    """Regla de la base de referencia: resolución legislativa si el título dice 'resoluci';
    Cuenta General si el título empieza así; el resto se cuenta como ley."""
    t = norm(titulo)
    if t.startswith("CUENTA GENERAL"):
        return "Cuenta General de la República"
    if "RESOLUCI" in t:
        return "Resolución legislativa"
    return "Ley (propuesta o proyecto)"


_ANTES_PL = re.compile(r"ANTES\s+(?:PL|P\.L\.)\s*[-]?\s*(?:N\.?[°º]?\s*)?([0-9][0-9/\-, Y]*)")


def reingreso(titulo: object) -> tuple[bool, str | None]:
    m = _ANTES_PL.search(norm(titulo))
    if not m:
        return False, None
    return True, m.group(1).strip(" ,-")


def url_expediente(camara: str, periodo: int, numero: int) -> str:
    prefijo = {"D": "diputados", "S": "senado", "C": "congreso"}[camara]
    return f"{config.PORTAL_SPLEY}/#/{prefijo}/expediente/{periodo}/{numero}"


def url_mocion(camara: str, periodo: int, numero: int) -> str:
    return f"{config.PORTAL_SMOCIONES}/#/expediente/{camara}/{periodo}/{numero}"
