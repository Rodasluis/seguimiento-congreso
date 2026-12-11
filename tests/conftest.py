import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import config  # noqa: E402

REF_MOC = config.REFERENCIA / "Base Mociones 2026-2031 SMOCIONES 11dic2026.xlsx"
REF_PROP = config.REFERENCIA / "Base Iniciativas Legislativas 2026-2031 SPLEY 10dic2026.xlsx"


def _silver(nombre):
    ruta = config.SILVER / f"{nombre}.parquet"
    if not ruta.exists():
        pytest.skip(f"Falta data/silver/{nombre}.parquet: corre 'python -m pipeline all' primero")
    return pd.read_parquet(ruta)


@pytest.fixture(scope="session")
def mociones():
    return _silver("mociones")


@pytest.fixture(scope="session")
def seguimientos():
    return _silver("seguimientos")


@pytest.fixture(scope="session")
def adjuntos():
    return _silver("adjuntos")


@pytest.fixture(scope="session")
def firmantes():
    return _silver("firmantes")


@pytest.fixture(scope="session")
def propuestas():
    return _silver("propuestas")


@pytest.fixture(scope="session")
def congresistas():
    return _silver("congresistas")


@pytest.fixture(scope="session")
def ref_mociones():
    return pd.read_excel(REF_MOC, sheet_name="Mociones")


@pytest.fixture(scope="session")
def ref_propuestas():
    return pd.read_excel(REF_PROP, sheet_name="Propuestas")
