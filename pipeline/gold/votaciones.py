"""Indicadores C (Fase 3): votaciones del Pleno con acta nominal, asistencia y cohesión.

Lee silver/votaciones y silver/votos (pipeline/pdf/votaciones.py). Solo usa actas que
cuadran con sus cuadros impresos; las demás se listan aparte para revisión.
"""
from __future__ import annotations

import json
import logging
import re

import pandas as pd

from .. import config
from . import umbrales
from .indicadores import _escribir, _leer, _meta, _registros

log = logging.getLogger("pipeline.gold")

LICENCIAS = {"LO", "LP", "LE", "LAP", "LV", "LVO", "LSC", "LSGH", "LMD"}
EMITIDOS = {"SI", "NO", "ABST"}


def _tipo_asunto(asunto: str | None) -> str:
    a = (asunto or "").upper()
    if re.search(r"ADMISI", a):
        return "Admisión a debate de una moción"
    if "TEXTO SUSTITUTORIO" in a:
        return "Texto sustitutorio de una moción"
    if re.search(r"PROPUESTA DE LA (PRESIDENCIA|MESA)", a):
        return "Propuesta de la Mesa Directiva"
    return "Moción" if "MOCI" in a else "Otro asunto"


def _fecha_corte(v: pd.DataFrame) -> str:
    """El corte de las votaciones es el de las mociones de las que salen sus actas."""
    m = _leer("mociones")
    return m["fecha_corte"].iloc[0] if "fecha_corte" in m else str(v["corte_id"].max())


def _conteo(g: pd.DataFrame) -> dict:
    c = g["codigo"].value_counts()
    return {
        "a_favor": int(c.get("SI", 0)), "en_contra": int(c.get("NO", 0)), "abstencion": int(c.get("ABST", 0)),
        "sin_respuesta": int(c.get("SINRES", 0)), "preside": int(c.get("PRES", 0)),
        "ausentes": int(c.get("AUS", 0)), "licencias": int(sum(c.get(k, 0) for k in LICENCIAS)),
        "suspendidos": int(c.get("SUS", 0)), "registros": int(len(g)),
    }


def _resultado_portal(seg_de: dict, mociones, fecha: str, momento: str) -> str | None:
    """Resultado que registra el portal el día de la votación; None si las mociones agrupadas no coinciden."""
    res = set()
    for c in mociones:
        g = seg_de.get(c)
        res.add(umbrales.resultado_portal(g[g["fecha"].astype(str) == str(fecha)] if g is not None else pd.DataFrame(), momento))
    return res.pop() if len(res) == 1 else None


def _contraste(filas: list[dict]) -> dict:
    """Por regla: votaciones con acta, cuántas tienen resultado en el portal y en cuántas la regla lo explica."""
    out: dict[str, dict] = {}
    for f in filas:
        u = f["umbral"]
        if not u:
            continue
        c = out.setdefault(u["clave"], {"votaciones": 0, "con_resultado": 0, "coherentes": 0})
        c["votaciones"] += 1
        if u["coherente"] is not None:
            c["con_resultado"] += 1
            c["coherentes"] += int(u["coherente"])
            for x in u.get("lecturas", []):  # qué bases alternativas también explican el resultado
                c.setdefault("lecturas_coherentes", {}).setdefault(x["base"], 0)
                c["lecturas_coherentes"][x["base"]] += int(bool(x["coherente"]))
    for clave, c in sorted(out.items()):
        log.info("Contraste de %s con el portal: %s votaciones, %s con resultado, %s explicadas por la regla",
                 clave, c["votaciones"], c["con_resultado"], c["coherentes"])
    return out


def _rice(si: int, no: int) -> float | None:
    return abs(si - no) / (si + no) if (si + no) >= 2 else None


def todo() -> dict[str, int]:
    v = _leer("votaciones")
    w = _leer("votos")
    cong = _leer("congresistas")
    banc = _leer("bancadas")
    fc = _fecha_corte(v)
    abrev_a_id = dict(zip(banc["abreviatura"], banc["bancada_id"]))
    nombre_b = dict(zip(banc["bancada_id"], banc["nombre_canonico"]))

    no_cuadran = v[v["cuadra"] != True]  # noqa: E712
    for r in no_cuadran.itertuples():
        log.warning("Acta %s no cuadra con sus cuadros impresos (%s): queda fuera de los indicadores C", r.votacion_id, r.diferencias)
    v = v[v["cuadra"] == True].copy()  # noqa: E712
    w = w[w["votacion_id"].isin(v["votacion_id"])].copy()
    w["bancada_id"] = w["bancada_acta"].map(abrev_a_id)

    # ---- C1: votaciones ------------------------------------------------------------
    m = _leer("mociones")
    cat_de = dict(zip(m["codigo"], m["categoria"]))
    tipo_de = dict(zip(m["codigo"], m["tipo_portal"]))
    seg = _leer("seguimientos").merge(m[["mocion_id", "codigo"]], on="mocion_id")
    seg_de = {c: g for c, g in seg.groupby("codigo")}
    vot = v[v["tipo"] == "Votación"].sort_values(["fecha", "hora"])
    asis = v[v["tipo"] == "Asistencia"].sort_values(["fecha", "hora"])
    filas, por_b = [], []
    for r in vot.itertuples():
        g = w[w["votacion_id"] == r.votacion_id]
        conteo = _conteo(g)
        tipo_asunto = _tipo_asunto(r.asunto)
        clave = umbrales.para_votacion(tipo_asunto, {cat_de.get(c) for c in r.mociones}, {tipo_de.get(c) or "" for c in r.mociones})
        umbral = None
        if clave:
            umbral = umbrales.aplicar(clave, r.camara, licencias=conteo["licencias"], suspendidos=conteo["suspendidos"])
            umbral["alcanza"] = conteo["a_favor"] >= umbral["requeridos"]
            umbral["resultado_portal"] = _resultado_portal(seg_de, r.mociones, r.fecha, umbral["momento"])
            umbral["coherente"] = umbrales.contrastar(umbral, umbral["resultado_portal"])
            if umbral["interpretacion"]:
                umbral["lecturas"] = umbrales.lecturas(clave, r.camara, conteo)
                for x in umbral["lecturas"]:
                    x["coherente"] = umbrales.contrastar(x, umbral["resultado_portal"])
            if umbral["coherente"] is False:
                log.warning("La regla %s no explica el resultado del portal en %s %s (%s): %s a favor, %s requeridos, portal: %s",
                            clave, r.fecha, r.hora, ", ".join(r.mociones), conteo["a_favor"], umbral["requeridos"], umbral["resultado_portal"])
        filas.append({
            "votacion_id": r.votacion_id, "camara": r.camara, "fecha": r.fecha, "hora": r.hora,
            "tipo_asunto": tipo_asunto, "asunto": r.asunto, "mociones": list(r.mociones),
            **conteo, "habiles": umbrales.habiles(r.camara, conteo["licencias"], conteo["suspendidos"]), "umbral": umbral,
            "metodo": r.metodo, "url_pdf": r.url_pdf, "adjunto_ids": list(r.adjunto_ids),
            "control": ("cuadro de totales y cuadro por bancada" if r.cuadro_resumen_leido and r.cuadro_grupos_leido
                        else "cuadro por bancada" if r.cuadro_grupos_leido else "cuadro de totales"),
        })
        for b, gb in g.groupby("bancada_id"):
            c = _conteo(gb)
            por_b.append({"votacion_id": r.votacion_id, "fecha": r.fecha, "hora": r.hora, "bancada_id": b,
                          "bancada": nombre_b.get(b, b), **c, "rice": _rice(c["a_favor"], c["en_contra"])})
    pasadas = []
    for r in asis.itertuples():
        g = w[w["votacion_id"] == r.votacion_id]
        c = g["codigo"].value_counts()
        lic, sus = int(sum(c.get(k, 0) for k in LICENCIAS)), int(c.get("SUS", 0))
        hab = umbrales.habiles(r.camara, lic, sus)
        pasadas.append({
            "votacion_id": r.votacion_id, "camara": r.camara, "fecha": r.fecha, "hora": r.hora, "mociones": list(r.mociones),
            "presentes": int(c.get("PRE", 0) + c.get("PRES", 0)), "ausentes": int(c.get("AUS", 0)),
            "licencias": lic, "suspendidos": sus, "habiles": hab,
            "quorum_calculado": umbrales.aplicar("quorum", r.camara, licencias=lic, suspendidos=sus)["requeridos"],
            "registros": int(len(g)), "quorum": None if pd.isna(getattr(r, "acta_quorum", None)) else int(r.acta_quorum),
            "metodo": r.metodo, "url_pdf": r.url_pdf,
        })
    revision = None
    ruta_rev = config.GOLD / "revision_votos.json"
    if ruta_rev.exists():
        revision = json.loads(ruta_rev.read_text(encoding="utf-8"))
    n1 = _escribir("C1_votaciones", _meta("C1", fc, datos=filas, por_bancada=por_b, pasadas_de_lista=pasadas,
                                          actas_excluidas=_registros(no_cuadran[["votacion_id", "tipo", "fecha", "hora", "diferencias"]]),
                                          resumen={"votaciones": len(filas), "pasadas_de_lista": len(pasadas),
                                                   "contraste_umbrales": _contraste(filas),
                                                   "actas_pdf": int(v["sha256_pdf"].nunique()),
                                                   "fechas": sorted(v["fecha"].dropna().unique().tolist()),
                                                   "camaras": sorted(v["camara"].unique().tolist())},
                                          revision_muestra=revision))

    # ---- C2: asistencia y participación por congresista -------------------------------
    tipos = w[["votacion_id", "tipo"]].drop_duplicates().set_index("votacion_id")["tipo"]
    w["tipo"] = w["votacion_id"].map(tipos)
    pers = []
    padron = cong[cong["camara"].isin(v["camara"].unique())]
    for r in padron.itertuples():
        g = w[w["congresista_id"] == r.congresista_id]
        ga, gv = g[g["tipo"] == "Asistencia"], g[g["tipo"] == "Votación"]
        presente = int(ga["codigo"].isin(["PRE", "PRES"]).sum())
        preside = int((gv["codigo"] == "PRES").sum())
        emitidos = int(gv["codigo"].isin(EMITIDOS).sum())
        base_v = len(gv) - preside
        pers.append({
            "congresista_id": int(r.congresista_id), "nombre": r.nombre_canonico, "camara": r.camara,
            "bancada_id": r.bancada_actual_id, "bancada": r.bancada_actual,
            "pasadas_de_lista": len(ga), "presente": presente, "ausente": int((ga["codigo"] == "AUS").sum()),
            "licencia": int(ga["codigo"].isin(LICENCIAS).sum()),
            "tasa_asistencia": presente / len(ga) if len(ga) else None,
            "votaciones": len(gv), "a_favor": int((gv["codigo"] == "SI").sum()), "en_contra": int((gv["codigo"] == "NO").sum()),
            "abstencion": int((gv["codigo"] == "ABST").sum()), "sin_respuesta": int((gv["codigo"] == "SINRES").sum()),
            "ausente_votacion": int((gv["codigo"] == "AUS").sum()), "licencia_votacion": int(gv["codigo"].isin(LICENCIAS).sum()),
            "preside": preside, "votos_emitidos": emitidos,
            "tasa_participacion": emitidos / base_v if base_v else None,
        })
    pdf = pd.DataFrame(pers)
    por_banc = []
    for b, g in pdf.groupby("bancada_id"):
        pl, vt = g["pasadas_de_lista"].sum(), (g["votaciones"] - g["preside"]).sum()
        por_banc.append({"bancada_id": b, "bancada": nombre_b.get(b, b), "congresistas": len(g),
                         "tasa_asistencia": g["presente"].sum() / pl if pl else None,
                         "tasa_participacion": g["votos_emitidos"].sum() / vt if vt else None,
                         "ausencias": int(g["ausente"].sum()), "licencias": int(g["licencia"].sum())})
    # Cambios de bancada: bancada del acta (leída) distinta de la bancada actual del padrón
    validas = w[w["bancada_ocr"] == w["bancada_acta"]]
    actual = dict(zip(cong["congresista_id"], cong["bancada_actual_id"]))
    cambios = validas[validas["congresista_id"].notna()].copy()
    cambios["bancada_actual_id"] = cambios["congresista_id"].map(lambda c: actual.get(int(c)))
    cambios = cambios[cambios["bancada_id"] != cambios["bancada_actual_id"]]
    cambios = cambios.merge(v[["votacion_id", "fecha"]], on="votacion_id")
    cambios_l = _registros(cambios.groupby(["congresista_id", "bancada_id", "bancada_actual_id"], as_index=False)
                           .agg(ultima_fecha_en_acta=("fecha", "max"), actas=("votacion_id", "nunique")))
    n2 = _escribir("C2_asistencia", _meta("C2", fc, datos=_registros(pdf.sort_values("nombre")),
                                          por_bancada=por_banc, cambios_bancada=cambios_l))

    # ---- C3: cohesión ----------------------------------------------------------------
    pb = pd.DataFrame(por_b)
    res = []
    if not pb.empty:
        for b, g in pb.dropna(subset=["rice"]).groupby("bancada_id"):
            res.append({"bancada_id": b, "bancada": nombre_b.get(b, b), "votaciones": len(g),
                        "rice_promedio": g["rice"].mean(), "rice_minimo": g["rice"].min(),
                        "votaciones_unanimes": int((g["rice"] == 1).sum())})
    n3 = _escribir("C3_cohesion", _meta("C3", fc, datos=_registros(pb[["votacion_id", "fecha", "hora", "bancada_id", "bancada",
                                                                      "a_favor", "en_contra", "abstencion", "rice"]]) if not pb.empty else [],
                                        resumen=res))

    # ---- Votaciones por moción (control político) y votos por congresista (fichas) -----
    vm: dict[str, list] = {}
    for f in filas:
        for cod in f["mociones"]:
            vm.setdefault(cod, []).append({k: f[k] for k in ("votacion_id", "fecha", "hora", "tipo_asunto", "asunto", "a_favor",
                                                             "en_contra", "abstencion", "sin_respuesta", "ausentes", "licencias",
                                                             "habiles", "umbral", "url_pdf")})
    _escribir("votaciones_mocion", {"fecha_corte": fc, "datos": vm})
    vv = w[w["tipo"] == "Votación"].merge(vot[["votacion_id", "fecha", "hora", "asunto", "url_pdf"]], on="votacion_id")
    vv["asunto_tipo"] = vv["asunto"].map(_tipo_asunto)
    votos_c = {str(int(c)): _registros(g.sort_values(["fecha", "hora"])[["votacion_id", "fecha", "hora", "asunto_tipo", "asunto",
                                                                         "codigo", "significado", "bancada_acta", "url_pdf"]])
               for c, g in vv[vv["congresista_id"].notna()].groupby("congresista_id")}
    _escribir("votos_congresista", {"fecha_corte": fc, "datos": votos_c})
    return {"C1": n1, "C2": n2, "C3": n3}
