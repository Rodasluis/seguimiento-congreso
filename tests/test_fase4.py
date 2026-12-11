"""Pruebas de la Fase 4: línea base 2021-2026 y comparativo D1."""
import json
from datetime import date, timedelta

import pandas as pd
import pytest

from pipeline import config


def _gold(nombre):
    ruta = config.GOLD / f"{nombre}.json"
    if not ruta.exists():
        pytest.skip(f"Falta data/gold/{nombre}.json")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _silver(nombre):
    ruta = config.SILVER / f"{nombre}.parquet"
    if not ruta.exists():
        pytest.skip(f"Falta data/silver/{nombre}.parquet: corre 'python -m pipeline historico' y 'silver'")
    return pd.read_parquet(ruta)


def test_totales_anuales_iguales_al_informe_oficial():
    """Funcionamiento del Congreso 2021-2022: 2,729 propuestas (p. 8) y 3,460 mociones (p. 22)."""
    p, m = _silver("propuestas_2021"), _silver("mociones_2021")
    en_anio = lambda df: df[(df["fecha_presentacion"] >= "2021-07-27") & (df["fecha_presentacion"] <= "2022-07-26")]
    assert len(en_anio(p)) == 2729
    assert len(en_anio(m)) == 3460


def test_toda_diferencia_con_cifras_oficiales_esta_explicada():
    v = _gold("D1_comparativo")["validacion"]
    assert len(v) >= 20
    for fila in v:
        assert fila["coincide"] or fila["nota"], fila
    # los resúmenes mensuales de agosto de 2021 a enero de 2022 coinciden todos
    mensuales = [f for f in v if f["documento"].startswith("Resumen") and "2022-07" not in f["desde"]]
    assert mensuales and all(f["coincide"] for f in mensuales)


def test_mismo_dia_del_periodo():
    d = _gold("D1_comparativo")
    p = d["portada"]
    corte = date.fromisoformat(d["fecha_corte"][:10])
    assert p["dia"] == (corte - date(2026, 7, 27)).days
    assert p["fecha_2021"] == (date(2021, 7, 27) + timedelta(days=p["dia"])).isoformat()
    assert p["fecha_2026"] == corte.isoformat()


def test_valores_2026_iguales_a_la_portada():
    d, r = _gold("D1_comparativo"), _gold("resumen")["camaras"]["T"]
    v = d["portada"]["valores"]
    for clave in ("propuestas_presentadas", "mociones_presentadas", "interpelaciones_censuras"):
        assert v[clave]["2026"] == r[clave], clave
    assert abs(v["proporcion_saludos"]["2026"] - r["proporcion_saludos"]) < 1e-3


def test_series_acumuladas_no_decrecen():
    datos = _gold("D1_comparativo")["datos"]
    for campo in ("propuestas_presentadas", "propuestas_superaron_comision", "leyes_publicadas", "mociones_presentadas",
                  "interpelaciones_censuras"):
        for sufijo in ("_2021", "_2026"):
            serie = [x[campo + sufijo] for x in datos if x.get(campo + sufijo) is not None]
            assert serie == sorted(serie), campo + sufijo
    for x in datos:
        if x.get("propuestas_presentadas_2021"):
            assert x["propuestas_superaron_comision_2021"] <= x["propuestas_presentadas_2021"]


def test_leyes_sin_enlace_son_del_congreso_anterior():
    """Las leyes del ADLP sin enlace a una propuesta de 2021-2026 se publicaron antes de que existiera
    alguna ley originada en el nuevo Congreso: son del Congreso 2016-2021 y no se cuentan."""
    leyes = _silver("leyes_2021")
    primera_propia = leyes.loc[leyes["enlaza_2021"], "fecha_publicacion"].min()
    assert (leyes.loc[~leyes["enlaza_2021"], "fecha_publicacion"] < primera_propia).all()


def test_tipos_de_mocion_2021_catalogados():
    m = _silver("mociones_2021")
    assert m["categoria"].notna().all()
    assert set(m.loc[m["tipo_portal"].isin(["Interpelación", "Censura al Consejo de Ministros"]), "categoria"]) == {"Interpelación o censura"}
