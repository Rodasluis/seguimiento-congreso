"""Pruebas de las Fases 2 (textos) y 3 (votaciones)."""
import json
import re

import pandas as pd
import pytest

from pipeline import config


def _gold(nombre):
    ruta = config.GOLD / f"{nombre}.json"
    if not ruta.exists():
        pytest.skip(f"Falta data/gold/{nombre}.json")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _silver_opcional(nombre):
    ruta = config.SILVER / f"{nombre}.parquet"
    if not ruta.exists():
        pytest.skip(f"Falta data/silver/{nombre}.parquet: corre 'python -m pipeline votaciones'")
    return pd.read_parquet(ruta)


# --- Fase 2: textos ---------------------------------------------------------

def test_toda_mocion_no_saludo_tiene_texto(mociones):
    textos = _gold("textos")["datos"]
    con_texto = {d["codigo"] for d in textos if d["tipo"] == "mocion"}
    no_saludo = set(mociones.loc[~mociones["es_saludo"].astype(bool), "codigo"])
    assert no_saludo <= con_texto, sorted(no_saludo - con_texto)[:10]


def test_markdown_existe_y_sin_etiquetas_html():
    textos = _gold("textos")["datos"]
    for d in textos:
        ruta = config.ROOT / d["ruta_md"]
        assert ruta.exists(), d["ruta_md"]
        contenido = ruta.read_text(encoding="utf-8")
        assert contenido.startswith("---\n"), d["ruta_md"]
        assert not re.search(r"&lt;/?(mark|u|sup|sub|span)>|<(mark|u|sup|sub|span)>", contenido), d["ruta_md"]
        assert "\r" not in contenido, d["ruta_md"]


def test_metodo_de_extraccion_valido():
    textos = _gold("textos")["datos"]
    assert {d["metodo"] for d in textos} <= {"texto", "ocr", "mixto"}
    for d in textos:
        assert 0 <= d["paginas_ocr"] <= d["paginas"]
        assert (d["metodo"] == "texto") == (d["paginas_ocr"] == 0)


def test_revision_manual_de_textos():
    rev = _gold("revision_textos")
    assert rev["resumen"]["revisados"] == len(rev["datos"]) == 20


# --- Fase 3: votaciones -------------------------------------------------------

def test_actas_cuadran_y_padron_completo():
    v = _silver_opcional("votaciones")
    assert len(v) > 0
    assert v["cuadra"].all(), v.loc[~v["cuadra"], ["votacion_id", "diferencias"]].to_dict("records")
    assert (v["n_registros"] == 130).all()
    assert (v["n_identificados"] == v["n_registros"]).all()
    assert (v["n_ilegible"] == 0).all()


def test_votos_identificados_y_unicos():
    vo = _silver_opcional("votos")
    assert vo["congresista_id"].notna().all()
    assert not vo.duplicated(["votacion_id", "congresista_id"]).any()


def test_conteo_de_votos_igual_a_suma_de_filas():
    vo = _silver_opcional("votos")
    c1 = _gold("C1_votaciones")
    filas = vo[vo["tipo"] == "Votación"].groupby("votacion_id")["codigo"].value_counts().unstack(fill_value=0)
    for d in c1["datos"]:
        f = filas.loc[d["votacion_id"]]
        assert d["a_favor"] == f.get("SI", 0)
        assert d["en_contra"] == f.get("NO", 0)
        assert d["abstencion"] == f.get("ABST", 0)


def test_admision_mocion_86_igual_al_seguimiento(seguimientos, mociones):
    vm = _gold("votaciones_mocion")["datos"]
    actas = [x for x in vm["00086-2026-2031-CD"] if x["tipo_asunto"].startswith("Admisión")]
    assert len(actas) == 1
    a = actas[0]
    mid = mociones.loc[mociones["codigo"] == "00086-2026-2031-CD", "mocion_id"].iloc[0]
    s = seguimientos[(seguimientos["mocion_id"] == mid) & seguimientos["votos_favor"].notna()].iloc[0]
    assert (a["a_favor"], a["en_contra"], a["abstencion"]) == (s["votos_favor"], s["votos_contra"], s["abstenciones"]) == (31, 62, 17)


def test_tasas_e_indice_de_rice_en_rango():
    for d in _gold("C2_asistencia")["datos"]:
        for k in ("tasa_asistencia", "tasa_participacion"):
            if d[k] is not None:
                assert 0 <= d[k] <= 1, (d["congresista_id"], k)
        assert d["presente"] + d["ausente"] + d["licencia"] <= d["pasadas_de_lista"]
    for d in _gold("C3_cohesion")["datos"]:
        if d["rice"] is not None:
            assert 0 <= d["rice"] <= 1


def test_muestra_manual_de_votos():
    rev = _gold("revision_votos")
    assert rev["resumen"]["revisados"] == len(rev["datos"]) == 20
    assert rev["resumen"]["coinciden"] == 20
