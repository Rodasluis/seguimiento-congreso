"""Criterio de aceptación de la Fase 1: los totales coinciden con el corte de referencia.

Corte de referencia (bases del usuario en tests/fixtures/referencia):
- Mociones: reportes oficiales del 11/12/2026 ~09:07 → 1,393 de Diputados y 331 del Senado.
- Propuestas: listados del 10/12/2026 ~16:32 → 1,092 Diputados, 45 Senado, 7 Congreso (1,144 registros).

Lo que no cambia con el tiempo (existencia, tipo, categoría, proponente, bancada) debe
coincidir exactamente para esos expedientes. Los estados sí pueden cambiar entre el corte
de referencia y la descarga, por eso solo se informan (test_diferencias_de_estado).
"""
import pandas as pd

from pipeline import normalizacion as nz


def _cam(x: str) -> str:
    return "D" if str(x).startswith("Cámara de Diputados") else ("S" if str(x).startswith("Senado") else "C")


# ------------------------------- mociones -------------------------------------------

def test_mociones_de_referencia_estan_todas(mociones, ref_mociones):
    ref = set(ref_mociones["N° de moción"])
    faltan = ref - set(mociones["codigo"])
    assert not faltan, f"Mociones del corte de referencia ausentes: {sorted(faltan)[:10]}"


def test_total_mociones_referencia(mociones, ref_mociones):
    sub = mociones[mociones["codigo"].isin(ref_mociones["N° de moción"])]
    assert (sub["camara"] == "D").sum() == 1393
    assert (sub["camara"] == "S").sum() == 331


def test_categorias_mociones_referencia(mociones, ref_mociones):
    esperado = {
        ("D", "Saludo"): 1234, ("D", "Declaración de interés nacional o necesidad pública"): 97,
        ("D", "Comisión especial"): 30, ("D", "Comisión de investigación"): 17,
        ("D", "Invitación a ministros"): 6, ("D", "Interpelación o censura"): 9,
        ("S", "Saludo"): 301, ("S", "Declaración de interés nacional o necesidad pública"): 8,
        ("S", "Comisión especial"): 12, ("S", "Invitación a ministros"): 10,
    }
    sub = mociones[mociones["codigo"].isin(ref_mociones["N° de moción"])]
    obtenido = sub.groupby(["camara", "categoria"]).size().to_dict()
    assert obtenido == esperado


def test_bancada_mociones_igual_a_referencia(mociones, ref_mociones):
    ref = ref_mociones.assign(b=ref_mociones["Bancada"].map(lambda x: nz.bancada_id(x)))
    unido = mociones.merge(ref[["N° de moción", "b"]], left_on="codigo", right_on="N° de moción")
    distintas = unido[unido["bancada_id"] != unido["b"]]
    assert len(distintas) == 0, distintas[["codigo", "bancada_id", "b"]].head().to_string()


def test_proporcion_saludos_referencia(mociones, ref_mociones):
    sub = mociones[mociones["codigo"].isin(ref_mociones["N° de moción"])]
    p = sub.groupby("camara")["es_saludo"].mean()
    assert round(p["D"], 3) == 0.886 and round(p["S"], 3) == 0.909


# ------------------------------- propuestas -----------------------------------------

def test_propuestas_de_referencia_estan_todas(propuestas, ref_propuestas):
    faltan = set(ref_propuestas["Número"]) - set(propuestas["propuesta_id"])
    assert not faltan, f"Propuestas del corte de referencia ausentes: {sorted(faltan)[:10]}"


def test_total_propuestas_referencia(propuestas, ref_propuestas):
    sub = propuestas[propuestas["propuesta_id"].isin(ref_propuestas["Número"])]
    assert sub.groupby("camara").size().to_dict() == {"C": 7, "D": 1092, "S": 45}
    assert len(sub) == 1144
    assert (~sub["es_remitida"]).sum() == 1125, "Congreso total sin duplicados bicamerales"


def test_tipo_proponente_referencia(propuestas, ref_propuestas):
    sub = propuestas[propuestas["propuesta_id"].isin(ref_propuestas["Número"])]
    obtenido = sub.groupby(["camara", "tipo_proponente"]).size().to_dict()
    esperado = (ref_propuestas.assign(c=ref_propuestas["Cámara"].map(_cam))
                .groupby(["c", "Tipo de proponente"]).size().to_dict())
    assert obtenido == esperado


def test_bancada_propuestas_igual_a_referencia(propuestas, ref_propuestas):
    ref = ref_propuestas.dropna(subset=["Bancada"])
    ref = ref.assign(b=ref["Bancada"].map(lambda x: nz.bancada_id(x)))
    unido = propuestas.merge(ref[["Número", "b"]], left_on="propuesta_id", right_on="Número")
    distintas = unido[unido["bancada_id"] != unido["b"]]
    assert len(distintas) == 0, distintas[["propuesta_id", "bancada_id", "b"]].head().to_string()


def test_reingresos_referencia(propuestas, ref_propuestas):
    ids = set(ref_propuestas.loc[ref_propuestas["Reingreso del Congreso anterior"] == "Sí", "Número"])
    sub = propuestas[propuestas["propuesta_id"].isin(ref_propuestas["Número"])]
    assert set(sub.loc[sub["es_reingreso"], "propuesta_id"]) == ids


def test_tipo_propuesta_referencia(propuestas, ref_propuestas):
    unido = propuestas.merge(ref_propuestas[["Número", "Tipo"]], left_on="propuesta_id", right_on="Número")
    assert (unido["tipo"] == unido["Tipo"]).all()


def test_diferencias_de_estado(propuestas, ref_propuestas, mociones, ref_mociones, capsys):
    """Informativo: cuántos expedientes cambiaron de etapa desde el corte de referencia."""
    u = propuestas.merge(ref_propuestas[["Número", "Etapa"]], left_on="propuesta_id", right_on="Número")
    cambio_p = (u["etapa_nombre"].str[:1] != u["Etapa"].str[:1]).sum()
    v = mociones.merge(ref_mociones[["N° de moción", "Estado actual"]], left_on="codigo", right_on="N° de moción")
    cambio_m = (v["estado_portal"].map(nz.norm) != v["Estado actual"].map(nz.norm)).sum()
    with capsys.disabled():
        print(f"\n  Propuestas que cambiaron de etapa desde el corte de referencia: {cambio_p}")
        print(f"  Mociones que cambiaron de estado desde el corte de referencia: {cambio_m}")
    assert cambio_p < 0.1 * len(u) and cambio_m < 0.1 * len(v)
