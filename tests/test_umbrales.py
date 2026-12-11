"""Umbrales de firmas y votos (Constitución y Reglamento de la Cámara de Diputados)."""
import json

import pytest

from pipeline import config
from pipeline.gold import umbrales


def _gold(nombre):
    ruta = config.GOLD / f"{nombre}.json"
    if not ruta.exists():
        pytest.skip(f"Falta data/gold/{nombre}.json")
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.mark.parametrize("base,fraccion,calculo,esperado", [
    (124, "1/3", "al_menos", 42),     # 41.33 -> 42
    (123, "1/3", "al_menos", 41),     # exacto
    (117, "1/3", "al_menos", 39),
    (130, "15/100", "al_menos", 20),  # 19.5 -> 20
    (130, "25/100", "al_menos", 33),  # 32.5 -> 33
    (130, "35/100", "al_menos", 46),  # 45.5 -> 46
    (130, "1/2", "mas_de", 66),
    (131, "1/2", "mas_de", 66),
    (117, "1/2", "mitad_mas_uno", 60),  # así imprime el quórum el acta del 03/12/2026
    (124, "1/2", "mitad_mas_uno", 63),
])
def test_aritmetica(base, fraccion, calculo, esperado):
    assert umbrales.requeridos(base, fraccion, calculo) == esperado


def test_catalogo_completo():
    c = umbrales.catalogo()
    assert c["clave"].is_unique
    assert set(c["calculo"]) <= {"al_menos", "mas_de", "mitad_mas_uno", ""}
    for r in c.to_dict("records"):
        assert r["norma"] and r["url"].startswith("https://") and int(r["pagina_pdf"]) > 0, r["clave"]
        assert bool(r["calculo"]) == bool(r["fraccion"]) == bool(r["base"]), r["clave"]


def test_quorum_calculado_igual_al_del_acta():
    """Valida la cuenta de hábiles: con ella se obtiene el quórum impreso en cada acta de asistencia."""
    c1 = _gold("C1_votaciones")
    con_quorum = [p for p in c1["pasadas_de_lista"] if p["quorum"] is not None]
    if not con_quorum:
        pytest.skip("Ninguna acta de asistencia trae el quórum")
    distintas = [(p["fecha"], p["hora"], p["quorum"], p["quorum_calculado"]) for p in con_quorum if p["quorum"] != p["quorum_calculado"]]
    assert not distintas


def test_admision_de_interpelaciones_coherente_con_el_portal():
    """Si el acta muestra que no se alcanzó un tercio de los hábiles, el portal debe registrarla como no admitida, y viceversa."""
    c1, b4 = _gold("C1_votaciones"), _gold("B4_interpelaciones_censuras")
    resultado = {c["codigo"]: c["resultado"] for c in b4["datos"]}
    casos = [v for v in c1["datos"] if v["umbral"] and v["umbral"]["clave"] == "interpelacion_admision"]
    if not casos:
        pytest.skip("No hay admisiones de interpelación con acta")
    for v in casos:
        (cod,) = v["mociones"]
        assert v["umbral"]["base_n"] == v["habiles"] == 130 - v["licencias"] - v["suspendidos"]
        no_admitida = resultado[cod].startswith("No admitida")
        assert v["umbral"]["alcanza"] != no_admitida, (cod, v["a_favor"], v["umbral"]["requeridos"], resultado[cod])


def test_firmas_registradas():
    for c in _gold("B4_interpelaciones_censuras")["datos"]:
        assert c["firmas_registradas"] == c["n_firmantes"] + c["n_retiros_firma"]
        if c["camara"] == "D" and "INTERPEL" in c["tipo"].upper():
            assert c["firmas_minimas"] == 20
        if c["camara"] == "D" and c["tipo"].upper().startswith("CENSURA AL CONSEJO"):
            assert c["firmas_minimas"] == 33
