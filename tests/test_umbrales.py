"""Umbrales de firmas y votos (Constitución y Reglamento de la Cámara de Diputados)."""
import json

import pandas as pd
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
    (130, "45/100", "al_menos", 59),  # 58.5 -> 59: aprobación de una comisión de investigación
    (127, "1/2", "mas_de", 64),       # mayoría de 127 hábiles (art. 100)
    (124, "1/2", "mas_de", 63),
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
        assert r["base"] in {"", "numero_legal", "habiles"}, r["clave"]
    # la aprobación de una comisión de investigación es una lectura del tablero: debe decirlo
    assert umbrales.regla("comision_investigacion_aprobacion")["interpretacion"]


@pytest.mark.parametrize("tipo_asunto,categoria,tipo_portal,esperada", [
    ("Admisión a debate de una moción", "Interpelación o censura", "Interpelación a ministros", "interpelacion_admision"),
    ("Admisión a debate de una moción", "Interpelación o censura", "Censura al Consejo de Ministros", None),
    ("Admisión a debate de una moción", "Comisión de investigación", "", "comision_investigacion_admision"),
    ("Moción", "Comisión de investigación", "", "comision_investigacion_aprobacion"),
    ("Texto sustitutorio de una moción", "Comisión de investigación", "", "comision_investigacion_aprobacion"),
    ("Admisión a debate de una moción", "Invitación a ministros", "", "mocion_orden_dia_admision"),
    ("Admisión a debate de una moción", "Comisión especial", "", "mocion_orden_dia_admision"),
    ("Moción", "Invitación a ministros", "", None),  # aprobación sin cifra propia en la norma
    ("Moción", "Interpelación o censura", "Censura al Consejo de Ministros", "censura_aprobacion"),
])
def test_regla_de_cada_votacion(tipo_asunto, categoria, tipo_portal, esperada):
    assert umbrales.para_votacion(tipo_asunto, {categoria}, {tipo_portal}) == esperada


def _seg(*filas):
    return pd.DataFrame(filas, columns=["estado_portal", "resultado_votacion"])


@pytest.mark.parametrize("filas,momento,esperado", [
    ((("AL ARCHIVO", "No admitida"),), "Admisión", "No admitida"),                    # D/86
    ((("ADMITIDA LA MOCIÓN", "Admitida"), ("ADMITIDA LA MOCIÓN", "Aprobada")), "Admisión", "Admitida"),  # D/256
    ((("ADMITIDA A DEBATE", None), ("NO APROBADA", None)), "Admisión", "Admitida"),
    ((("ADMITIDA A DEBATE", None), ("NO APROBADA", None)), "Aprobación", "No aprobada"),
    ((("APROBADA LA CONFORMACIÓN DE LA COMISIÓN", None),), "Aprobación", "Aprobada"),
    ((("EN AGENDA DEL PLENO", None),), "Aprobación", None),                          # sin señal
    ((("ADMITIDA A DEBATE", None), ("NO ADMITIDA", None)), "Admisión", None),         # contradictorio
])
def test_resultado_portal(filas, momento, esperado):
    assert umbrales.resultado_portal(_seg(*filas), momento) == esperado


def test_lecturas_del_45_por_ciento():
    conteo = {"a_favor": 55, "en_contra": 50, "abstencion": 5, "sin_respuesta": 2, "preside": 1, "licencias": 5, "suspendidos": 0}
    lect = {x["base"]: x for x in umbrales.lecturas("comision_investigacion_aprobacion", "D", conteo)}
    assert {b: (x["base_n"], x["requeridos"]) for b, x in lect.items()} == {
        "numero_legal": (130, 59), "habiles": (125, 57), "presentes": (113, 51), "emitidos": (110, 50)}
    assert [b for b, x in lect.items() if x["adoptada"]] == ["numero_legal"]
    assert not lect["numero_legal"]["alcanza"] and lect["emitidos"]["alcanza"]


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


def test_reglas_explican_el_resultado_del_portal():
    """En cada votación con regla y con resultado en el portal, la regla debe explicar ese resultado.

    Si falla en una regla con `interpretacion` (por ejemplo, el 45 % de la comisión de investigación),
    la lectura del tablero no es la que aplica la Cámara: revisa `lecturas` en C1 y el catálogo.
    """
    c1 = _gold("C1_votaciones")
    con_resultado = [v for v in c1["datos"] if v["umbral"] and v["umbral"]["coherente"] is not None]
    if not con_resultado:
        pytest.skip("Ninguna votación con regla tiene resultado en el portal")
    malas = [(v["fecha"], v["hora"], v["mociones"], v["umbral"]["clave"], v["a_favor"], v["umbral"]["requeridos"],
              v["umbral"]["resultado_portal"], [x["base"] for x in v["umbral"].get("lecturas", []) if x["coherente"]])
             for v in con_resultado if not v["umbral"]["coherente"]]
    assert not malas, malas


def test_firmas_registradas():
    for c in _gold("B4_interpelaciones_censuras")["datos"]:
        assert c["firmas_registradas"] == c["n_firmantes"] + c["n_retiros_firma"]
        if c["camara"] == "D" and "INTERPEL" in c["tipo"].upper():
            assert c["firmas_minimas"] == 20
        if c["camara"] == "D" and c["tipo"].upper().startswith("CENSURA AL CONSEJO"):
            assert c["firmas_minimas"] == 33
