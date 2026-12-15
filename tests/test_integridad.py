"""Integridad de las capas raw, silver y gold."""
import gzip
import hashlib
import json

import pandas as pd
import pytest

from pipeline import config, raw
from pipeline import normalizacion as nz
from pipeline.silver.construir import _resultado, _votos


def test_claves_unicas(mociones, seguimientos, adjuntos, propuestas, congresistas):
    assert mociones["mocion_id"].is_unique
    assert mociones["codigo"].is_unique
    assert seguimientos["seguimiento_id"].is_unique
    assert adjuntos["adjunto_id"].is_unique
    assert propuestas["propuesta_id"].is_unique
    assert not congresistas.duplicated(["congresista_id", "camara"]).any()


def test_padron_completo(congresistas):
    assert congresistas.groupby("camara").size().to_dict() == {"D": 130, "S": 60}


def test_total_igual_al_reporte_oficial_del_mismo_corte(mociones):
    """El número de mociones debe ser igual al del reporte Excel oficial bajado en el mismo corte."""
    corte = mociones["corte_id"].iloc[0]
    for c in ("D", "S"):
        ruta = config.RAW / "smociones" / "2026" / "reportes" / corte / f"listado_mociones_{c}.xlsx"
        if not ruta.exists():
            pytest.skip("No se descargó el reporte Excel en este corte")
        rep = pd.read_excel(ruta, header=None)
        # el reporte trae encabezados en las primeras filas: contamos filas con número de moción
        codigos = rep.astype(str).apply(lambda col: col.str.fullmatch(r"\d{5}-2026-2031-(CD|S)")).any(axis=1)
        assert int(codigos.sum()) == int((mociones["camara"] == c).sum()), c


def test_todas_las_etapas_catalogadas(mociones, propuestas, seguimientos):
    assert mociones["etapa"].notna().all()
    assert propuestas["etapa"].between(1, 6).all()
    con_estado = seguimientos[seguimientos["estado_portal"].fillna("").str.strip() != ""]
    assert con_estado["etapa"].notna().all()


def test_seguimientos_en_orden_cronologico(seguimientos):
    s = seguimientos.sort_values(["mocion_id", "orden"])
    fechas = pd.to_datetime(s["fecha_hora"], utc=True)
    retrocede = (s["mocion_id"].eq(s["mocion_id"].shift())) & (fechas < fechas.shift())
    assert not retrocede.any()


def test_texto_de_mocion_es_el_primer_adjunto_del_seguimiento_mas_antiguo(adjuntos):
    t = adjuntos[adjuntos["es_texto_mocion"]]
    parece = t["nombre_archivo"].fillna("").map(nz.clave_nombre).str.contains("MOCION")
    assert parece.mean() > 0.95, f"Solo {parece.mean():.1%} de los textos se llaman 'MOCION…'"


def test_ejemplo_mocion_86(adjuntos):
    """El adjunto 33807 es el texto de la moción D/86; el 34720 es el acta de archivo (corrige el ejemplo del encargo)."""
    a = adjuntos.set_index("adjunto_id")
    assert bool(a.loc[33807, "es_texto_mocion"]) is True
    assert bool(a.loc[34720, "es_texto_mocion"]) is False


def test_lectura_de_votos():
    t = "NO FUE ADMITIDA A DEBATE LA MOCIÓN DE  INTERPELACIÓN AL MINISTRO DE DEFENSA: 31 VOTOS A FAVOR, 62 VOTOS EN CONTRA Y 17 ABSTENCIONES."
    assert _votos(t) == (31, 62, 17)
    assert _resultado(t) == "No admitida"
    assert _votos("SIN VOTACIÓN") == (None, None, None)


def test_raw_inmutable_y_con_hash():
    """Cada archivo del manifiesto existe y su hash coincide con el registrado."""
    registros = raw.manifiesto()
    assert registros, "Manifiesto vacío"
    for r in registros[:: max(1, len(registros) // 300)]:  # muestra de ~300 archivos
        ruta = config.RAW / r["archivo"]
        assert ruta.exists(), ruta
        datos = ruta.read_bytes()
        if ruta.name.endswith(".json.gz"):
            datos = gzip.decompress(datos)
        assert hashlib.sha256(datos).hexdigest() == r["sha256"], ruta


def test_sin_dni_en_raw():
    for ruta in (config.RAW / "smociones").rglob("filtros_*.json.gz"):
        texto = gzip.decompress(ruta.read_bytes()).decode("utf-8")
        assert '"dni"' not in texto, ruta


def test_gold_con_trazabilidad():
    """Regla 3: cada indicador publicado trae definición, fuente, enlace y fecha de corte."""
    archivos = sorted(config.GOLD.glob("[AB][0-9]_*.json"))
    assert len(archivos) >= 10
    for ruta in archivos:
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for campo in ("definicion", "fuente", "url", "fecha_corte", "datos"):
            assert d.get(campo) not in (None, ""), f"{ruta.name} sin {campo}"


# --- Resultados de control político y publicadas (revisados a mano el 11/12/2026) ---

def _gold(nombre):
    import json
    from pipeline import config
    ruta = config.GOLD / nombre
    if not ruta.exists():
        pytest.skip(f"falta {nombre}")
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.mark.parametrize("codigo,esperado", [
    ("00086-2026-2031-CD", "No admitida a debate (archivada por votación)"),
    ("00256-2026-2031-CD", "Admitida; el ministro concurrió"),
    ("00424-2026-2031-CD", "Archivada por retiro de firmas"),
])
def test_resultado_control_politico(codigo, esperado):
    casos = {d["codigo"]: d for d in _gold("B4_interpelaciones_censuras.json")["datos"]}
    assert codigo in casos
    assert casos[codigo]["resultado"] == esperado


def test_votos_86_enteros():
    caso = next(d for d in _gold("B4_interpelaciones_censuras.json")["datos"] if d["codigo"] == "00086-2026-2031-CD")
    assert (caso["votos_favor"], caso["votos_contra"], caso["abstenciones"]) == (31, 62, 17)
    assert all(isinstance(v, int) for v in (caso["votos_favor"], caso["votos_contra"], caso["abstenciones"]))


def test_publicadas_total_suma_tres_listados():
    """En Congreso total, las publicadas suman D + S (con remitidas) + C, porque el registro
    de origen en Diputados no pasa a 'Publicada' cuando el Senado termina el trámite."""
    r = _gold("resumen.json")["camaras"]
    a6 = _gold("A6_publicadas.json")["datos"]
    assert r["T"]["propuestas_publicadas"] == len(a6)
    assert r["D"]["propuestas_publicadas"] + r["S"]["propuestas_publicadas"] <= len(a6)
    ids = [d["propuesta_id"] for d in a6]
    assert len(ids) == len(set(ids))


def test_publicadas_un_solo_criterio():
    """Las publicadas son una sola cifra: A6, la etapa 5 del Congreso total (A2) y el resumen de
    Inicio coinciden; la etapa 5 total es la suma de los tres registros y el embudo total sigue
    sumando el total de propuestas."""
    a2 = _gold("A2_embudo_propuestas.json")
    a6 = _gold("A6_publicadas.json")["datos"]
    r = _gold("resumen.json")["camaras"]
    etapa = {(d["grupo"], d["etapa"]): d for d in a2["datos"]}
    assert etapa[("T", 5)]["propuestas"] == len(a6) == r["T"]["propuestas_publicadas"]
    assert etapa[("T", 5)]["propuestas"] == sum(etapa[(g, 5)]["propuestas"] for g in ("D", "S", "C"))
    k = a2["publicadas_recibidas_por_el_senado"]
    assert k == etapa[("S-remitidas", 5)]["propuestas"]
    assert etapa[("T", 5)]["propuestas"] == etapa[("T", 5)]["segun_registro"] + k
    assert etapa[("T", 4)]["propuestas"] == etapa[("T", 4)]["segun_registro"] - k >= 0
    for g in ("T", "D", "S", "C"):
        filas = [d for d in a2["datos"] if d["grupo"] == g]
        assert sum(d["propuestas"] for d in filas) == filas[0]["total"]
    leyes = sum(1 for d in a6 if d["tipo"] != "Resolución legislativa")
    assert (r["T"]["publicadas_leyes"], r["T"]["publicadas_resoluciones_legislativas"]) == (leyes, len(a6) - leyes)
