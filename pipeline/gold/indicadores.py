"""Calcula los indicadores (capa gold) a partir de las tablas silver.

Cada archivo data/gold/<id>.json lleva la definición, la fuente, la fecha de corte y los
datos. El sitio solo lee data/gold.
"""
from __future__ import annotations

import re

import json
import logging
import math
from typing import Any

import numpy as np
import pandas as pd

from .. import config
from .. import normalizacion as nz
from . import umbrales
from .definiciones import INDICADORES

log = logging.getLogger("pipeline.gold")


def _leer(nombre: str) -> pd.DataFrame:
    return pd.read_parquet(config.SILVER / f"{nombre}.parquet")


def _limpio(v: Any) -> Any:
    if isinstance(v, (pd.Timestamp,)):
        return None if pd.isna(v) else v.strftime("%Y-%m-%d")
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if (v is None or math.isnan(v)) else round(float(v), 4)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if v is pd.NaT:
        return None
    if isinstance(v, dict):
        return {k: _limpio(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_limpio(x) for x in v]
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return v


def _registros(df: pd.DataFrame) -> list[dict]:
    return [_limpio(r) for r in df.to_dict(orient="records")]


def _escribir(nombre: str, contenido: dict) -> int:
    ruta = config.GOLD / f"{nombre}.json"
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(_limpio(contenido), f, ensure_ascii=False, separators=(",", ":"))
    n = len(contenido.get("datos", [])) if isinstance(contenido.get("datos"), list) else 1
    log.info("gold/%s.json: %s registros", nombre, n)
    return n


def _meta(ind_id: str, fecha_corte: str, **extra: Any) -> dict:
    d = dict(INDICADORES[ind_id])
    d.update({"id": ind_id, "fecha_corte": fecha_corte, "generado": config.ahora().isoformat(timespec="seconds")})
    d.update(extra)
    return d


def _mediana(s: pd.Series) -> float | None:
    s = s.dropna()
    return float(s.median()) if len(s) else None


def _p90(s: pd.Series) -> float | None:
    s = s.dropna()
    return float(s.quantile(0.9)) if len(s) else None


CAMARA_NOMBRE = {"D": "Diputados", "S": "Senado", "C": "Congreso (sesión conjunta)", "T": "Congreso total"}


# ---------------------------------------------------------------------------------------
# A. Producción legislativa
# ---------------------------------------------------------------------------------------

def _propuestas() -> pd.DataFrame:
    p = _leer("propuestas")
    p["mes"] = pd.to_datetime(p["fecha_presentacion"]).dt.strftime("%Y-%m")
    return p


def a1(p: pd.DataFrame, fc: str) -> int:
    filas = []
    for c, g in list(p.groupby("camara")) + [("T", p[~p["es_remitida"]])]:
        filas.append({"camara": c, "camara_nombre": CAMARA_NOMBRE[c], "presentadas": len(g),
                      **{f"de_{k}": int((g["tipo_proponente"] == v).sum()) for k, v in
                         [("parlamentarios", "Parlamentario"), ("ejecutivo", "Poder Ejecutivo"),
                          ("otras", "Otras instituciones")]},
                      "remitidas_otra_camara": int(g["es_remitida"].sum())})
    por_mes = (p.groupby(["camara", "mes", "tipo_proponente"]).size().rename("presentadas").reset_index())
    por_bancada = (p[p["tipo_proponente"] == "Parlamentario"].groupby(["camara", "bancada_id"], dropna=False)
                   .size().rename("presentadas").reset_index())
    return _escribir("A1_propuestas_presentadas", _meta("A1", fc, datos=filas, por_mes=_registros(por_mes),
                                                         por_bancada=_registros(por_bancada)))


def _grupos_camara(p: pd.DataFrame) -> list[tuple[str, str, pd.DataFrame]]:
    out = [("D", "Diputados", p[p.camara == "D"]),
           ("S", "Senado: total", p[p.camara == "S"]),
           ("S-propias", "Senado: propias", p[(p.camara == "S") & ~p.es_remitida]),
           ("S-remitidas", "Senado: remitidas por Diputados", p[(p.camara == "S") & p.es_remitida]),
           ("C", "Congreso (sesión conjunta)", p[p.camara == "C"]),
           ("T", "Congreso total", p[~p.es_remitida])]
    return out


def a2(p: pd.DataFrame, fc: str) -> int:
    filas = []
    # Criterio único de publicadas (igual que A6): cada norma cuenta una vez, en el registro donde
    # terminó su trámite. Las que el Senado recibió de Diputados se publican en el registro del
    # Senado, mientras su registro de origen queda en la etapa 4. En "Congreso total" esas normas
    # pasan a la etapa 5 y se descuenta una propuesta de la etapa 4 por cada una.
    recibidas_publicadas = int((p["es_remitida"] & (p["etapa"] == 5)).sum())
    for clave, nombre, g in _grupos_camara(p):
        total = len(g)
        for e, en in nz.ETAPAS_PROPUESTA.items():
            registro = int((g["etapa"] == e).sum())
            n = registro
            if clave == "T" and e == 5:
                n = registro + recibidas_publicadas
            elif clave == "T" and e == 4:
                n = registro - recibidas_publicadas
                if n < 0:
                    raise ValueError("A2: hay más normas publicadas recibidas por el Senado que propuestas en la etapa 4 del Congreso total")
            filas.append({"grupo": clave, "grupo_nombre": nombre, "etapa": e, "etapa_nombre": en, "propuestas": n,
                          "segun_registro": registro, "porcentaje": n / total if total else None, "total": total})
    return _escribir("A2_embudo_propuestas", _meta("A2", fc, datos=filas,
                                                    publicadas_recibidas_por_el_senado=recibidas_publicadas))


def a3(p: pd.DataFrame, fc: str) -> int:
    filas = []
    for clave, nombre, g in _grupos_camara(p):
        filas.append({"grupo": clave, "grupo_nombre": nombre, "presentadas": len(g),
                      "superaron": int(g["supero_comision"].sum()),
                      "tasa": g["supero_comision"].mean() if len(g) else None})
    parl = p[p["tipo_proponente"] == "Parlamentario"]
    por_b = (parl.groupby(["camara", "bancada_id"], dropna=False)
             .agg(presentadas=("propuesta_id", "count"), superaron=("supero_comision", "sum"))
             .reset_index())
    por_b["tasa"] = por_b["superaron"] / por_b["presentadas"]
    return _escribir("A3_superaron_comision", _meta("A3", fc, datos=filas, por_bancada=_registros(por_b)))


def a4(p: pd.DataFrame, fc: str) -> int:
    filas = []
    for clave, nombre, g in _grupos_camara(p):
        filas.append({"grupo": clave, "grupo_nombre": nombre, "presentadas": len(g),
                      "reingresos_antes_pl": int(g["es_reingreso"].sum()),
                      "proporcion": g["es_reingreso"].mean() if len(g) else None,
                      "proponente_actualizacion": int(g["es_actualizacion"].sum())})
    por_b = (p[p["tipo_proponente"] == "Parlamentario"].groupby(["camara", "bancada_id"], dropna=False)
             .agg(presentadas=("propuesta_id", "count"), reingresos=("es_reingreso", "sum")).reset_index())
    por_b["proporcion"] = por_b["reingresos"] / por_b["presentadas"]
    # La mayoría de reingresos los presenta el Poder Ejecutivo u otras instituciones: se desagrega por proponente.
    por_t = (p[~p.es_remitida].groupby(["camara", "tipo_proponente"])
             .agg(presentadas=("propuesta_id", "count"), reingresos=("es_reingreso", "sum")).reset_index())
    por_t["proporcion"] = por_t["reingresos"] / por_t["presentadas"]
    return _escribir("A4_reingresos", _meta("A4", fc, datos=filas, por_bancada=_registros(por_b),
                                             por_proponente=_registros(por_t)))


def _concentracion(conteos: pd.Series) -> tuple[int, int, list[dict]]:
    conteos = conteos.sort_values(ascending=False)
    total = int(conteos.sum())
    acum = conteos.cumsum()
    n50 = int((acum < total * 0.5).sum() + 1) if total else 0
    curva = [{"congresistas": i + 1, "proporcion_acumulada": float(v) / total} for i, v in enumerate(acum.values)]
    return n50, total, curva


def a5(p: pd.DataFrame, fc: str) -> int:
    filas, curvas = [], {}
    congres = _leer("congresistas")
    for c in ("D", "S"):
        g = p[(p.camara == c) & (p.tipo_proponente == "Parlamentario")]
        principal = g["autor_principal_id"].dropna().astype(int).value_counts()
        n50, total, curva = _concentracion(principal)
        primer = g["primer_firmante"].dropna().value_counts()
        n50_pf, total_pf, _ = _concentracion(primer)
        n_cong = int((congres.camara == c).sum())
        filas.append({"camara": c, "camara_nombre": CAMARA_NOMBRE[c], "propuestas_con_autor_principal": total,
                      "propuestas_de_parlamentarios": len(g), "congresistas_con_propuestas": int(len(principal)),
                      "congresistas_en_camara": n_cong, "congresistas_para_50": n50,
                      "congresistas_para_50_primer_firmante": n50_pf})
        curvas[c] = curva
    return _escribir("A5_concentracion_autoria", _meta("A5", fc, datos=filas, curvas=curvas))


def a6(p: pd.DataFrame, fc: str) -> int:
    pub = p[p["etapa"] == 5].copy()
    # Control de doble conteo: una ley que termina en el Senado no debe figurar
    # también como publicada en el listado de Diputados.
    clave = pub["titulo"].map(lambda t: re.sub(r"^.*?(PROYECTO|PROPOSICI[OÓ]N)\s+(DE\s+)?(LEY|RESOLUCI[OÓ]N LEGISLATIVA)\s*", "",
                                                 nz.norm(t or "")))
    duplicadas = pub[clave.duplicated(keep=False) & (clave != "")]
    if len(duplicadas):
        log.warning("A6: posibles publicadas duplicadas entre cámaras: %s", duplicadas["propuesta_id"].tolist())
    pub["origen"] = pub["tipo_proponente"]
    # Número y fecha de publicación de la ley (Archivo Digital de la Legislación), cuando existe.
    ruta_leyes = config.SILVER / "leyes.parquet"
    if ruta_leyes.exists():
        leyes = pd.read_parquet(ruta_leyes).explode("propuesta_ids").rename(columns={"propuesta_ids": "propuesta_id"})
        leyes = leyes[["propuesta_id", "numero_ley", "fecha_publicacion", "url_visor"]].rename(columns={"url_visor": "url_ley"})
        pub = pub.merge(leyes.drop_duplicates("propuesta_id"), on="propuesta_id", how="left")
        sin_ley = pub[(pub["tipo"] != "Resolución legislativa") & pub["numero_ley"].isna()]
        if len(sin_ley):
            log.warning("A6: publicadas sin número de ley en el ADLP: %s", sin_ley["propuesta_id"].tolist())
    else:
        pub["numero_ley"] = pub["fecha_publicacion"] = pub["url_ley"] = None
    cols = ["propuesta_id", "camara", "fecha_presentacion", "titulo", "tipo", "origen", "proponente",
            "bancada_id", "fecha_aprobacion_autografa", "numero_ley", "fecha_publicacion", "url_ley", "url_expediente"]
    pub = pub.sort_values("fecha_presentacion")[cols]
    resumen = pub.groupby(["tipo", "origen"]).size().rename("propuestas").reset_index()
    return _escribir("A6_publicadas", _meta("A6", fc, datos=_registros(pub), resumen=_registros(resumen)))


def a7(p: pd.DataFrame, fc: str) -> int:
    q = p.copy()
    q["dias_a_dictamen"] = (pd.to_datetime(q["fecha_primer_dictamen"]) - pd.to_datetime(q["fecha_presentacion"])).dt.days
    q["dias_dictamen_a_aprobacion"] = (pd.to_datetime(q["fecha_aprobacion_autografa"]) - pd.to_datetime(q["fecha_primer_dictamen"])).dt.days
    filas = []
    for clave, nombre, g in _grupos_camara(q):
        a = g["dias_a_dictamen"][g["dias_a_dictamen"] >= 0]
        b = g["dias_dictamen_a_aprobacion"][g["dias_dictamen_a_aprobacion"] >= 0]
        filas.append({"grupo": clave, "grupo_nombre": nombre,
                      "con_dictamen": int(a.count()), "mediana_dias_a_dictamen": _mediana(a),
                      "con_aprobacion": int(b.count()), "mediana_dias_dictamen_a_aprobacion": _mediana(b)})
    return _escribir("A7_tiempos_propuestas", _meta("A7", fc, datos=filas))


# ---------------------------------------------------------------------------------------
# B. Control político
# ---------------------------------------------------------------------------------------

def _mociones() -> pd.DataFrame:
    m = _leer("mociones")
    m["mes"] = pd.to_datetime(m["fecha_presentacion"]).dt.strftime("%Y-%m")
    return m


def b1(m: pd.DataFrame, fc: str) -> int:
    filas = []
    for c, g in list(m.groupby("camara")) + [("T", m)]:
        filas.append({"camara": c, "camara_nombre": CAMARA_NOMBRE[c], "mociones": len(g),
                      "saludos": int(g["es_saludo"].sum()), "proporcion_saludos": g["es_saludo"].mean(),
                      "no_saludo": int((~g["es_saludo"]).sum())})
    por_b = (m.groupby(["camara", "bancada_id"]).agg(mociones=("mocion_id", "count"), saludos=("es_saludo", "sum"))
             .reset_index())
    por_b["proporcion_saludos"] = por_b["saludos"] / por_b["mociones"]
    por_mes = (m.groupby(["camara", "mes", "categoria"]).size().rename("mociones").reset_index())
    por_cat = (m.groupby(["camara", "categoria"]).size().rename("mociones").reset_index())
    return _escribir("B1_saludos", _meta("B1", fc, datos=filas, por_bancada=_registros(por_b),
                                         por_mes=_registros(por_mes), por_categoria=_registros(por_cat)))


def b2(m: pd.DataFrame, fc: str) -> int:
    m = m.copy()
    m["grupo"] = np.where(m["es_saludo"], "Saludo", "Resto")
    filas = []
    for c, g in list(m.groupby("camara")) + [("T", m)]:
        for grupo, gg in [("Todas", g)] + list(g.groupby("grupo")):
            for i, etapa in enumerate(nz.ETAPAS_MOCION, start=1):
                n = int((gg["etapa"] == etapa).sum())
                filas.append({"camara": c, "camara_nombre": CAMARA_NOMBRE[c], "grupo": grupo, "etapa_orden": i,
                              "etapa": etapa, "mociones": n, "porcentaje": n / len(gg) if len(gg) else None,
                              "total": len(gg)})
    por_cat = m.groupby(["camara", "categoria", "etapa_orden", "etapa"]).size().rename("mociones").reset_index()
    return _escribir("B2_embudo_mociones", _meta("B2", fc, datos=filas, por_categoria=_registros(por_cat)))


def b3(m: pd.DataFrame, fc: str) -> int:
    filas = []
    for c, g in list(m.groupby("camara")) + [("T", m)]:
        for grupo, gg in [("Saludo", g[g.es_saludo]), ("Resto", g[~g.es_saludo]), ("Todas", g)]:
            atend = gg["dias_hasta_primera_accion"].dropna()
            pend = gg[gg["etapa"] == "Presentada"]["dias_desde_presentacion"]
            filas.append({"camara": c, "camara_nombre": CAMARA_NOMBRE[c], "grupo": grupo,
                          "con_accion": int(atend.count()), "mediana_dias_primera_accion": _mediana(atend),
                          "pendientes": int(pend.count()), "mediana_dias_pendientes": _mediana(pend),
                          "p90_dias_pendientes": _p90(pend)})
    return _escribir("B3_espera_junta", _meta("B3", fc, datos=filas))


def _recorrido(seg: pd.DataFrame) -> list[dict]:
    cols = ["fecha", "estado_portal", "etapa", "detalle", "votos_favor", "votos_contra", "abstenciones", "resultado_votacion"]
    return _registros(seg.sort_values("orden")[cols])


def resultado_control(r: Any, s: pd.DataFrame) -> str:
    """Resultado de una interpelación o censura a partir de los estados y textos de su recorrido."""
    estados = set(s["estado_portal"].fillna("").map(nz.norm))
    textos = " ".join(s["detalle"].fillna("").map(nz.norm))
    resultados = set(s["resultado_votacion"].dropna())
    es_censura = "CENSURA" in nz.norm(r.tipo_portal)
    if estados & {"NO ADMITIDA", "NO ADMITIDA A DEBATE", "RECHAZADA LA ADMISIÓN A DEBATE"} or "No admitida" in resultados:
        return "No admitida a debate (archivada por votación)"
    if r.etapa == "Archivada" and ("FIRMAS" in textos or r.n_retiros_firma > 0):
        return "Archivada por retiro de firmas"
    if r.etapa == "Retirada":
        return "Retirada por sus autores"
    if es_censura and "APROBADA" in estados:
        return "Censura aprobada"
    if es_censura and estados & {"NO APROBADA", "RECHAZADA"}:
        return "Censura no aprobada"
    if any(e.startswith("CONCURRE") for e in estados):
        return "Admitida; el ministro concurrió"
    if estados & {"ADMITIDA LA MOCIÓN", "ADMITIDA A DEBATE"} or "FUE ADMITIDA" in textos:
        return "Admitida; pendiente de que concurra el ministro"
    if r.etapa == "Archivada":
        return "Archivada"
    return "En trámite"


def b4(m: pd.DataFrame, seg: pd.DataFrame, fc: str) -> int:
    casos = []
    sel = m[m["categoria"].isin(["Interpelación o censura", "Censura a la Mesa Directiva", "Vacancia presidencial"])]
    for r in sel.sort_values(["camara", "numero"]).itertuples():
        s = seg[seg["mocion_id"] == r.mocion_id]
        votadas = s.dropna(subset=["votos_favor"])
        ultima_vot = votadas.sort_values("orden").iloc[-1] if len(votadas) else None
        clave_firmas = umbrales.para_firmas(r.categoria, r.tipo_portal)
        firmas = umbrales.aplicar(clave_firmas, r.camara) if clave_firmas and r.camara == "D" else None
        casos.append({
            "codigo": r.codigo, "camara": r.camara, "numero": r.numero, "tipo": r.tipo_portal,
            "fecha_presentacion": r.fecha_presentacion, "sumilla": r.sumilla, "bancada_id": r.bancada_id,
            "n_firmantes": r.n_firmantes, "n_retiros_firma": r.n_retiros_firma,
            "firmas_registradas": int(r.n_firmantes + r.n_retiros_firma),
            "firmas_minimas": firmas["requeridos"] if firmas else None,
            "regla_firmas": f"{firmas['regla']} ({firmas['norma']})" if firmas else None,
            "estado": r.estado_portal,
            "etapa": r.etapa,
            "resultado": resultado_control(r, s),
            "votos_favor": None if ultima_vot is None else ultima_vot["votos_favor"],
            "votos_contra": None if ultima_vot is None else ultima_vot["votos_contra"],
            "abstenciones": None if ultima_vot is None else ultima_vot["abstenciones"],
            "url_portal": r.url_portal, "recorrido": _recorrido(s),
        })
    return _escribir("B4_interpelaciones_censuras", _meta("B4", fc, datos=casos))


def b5(m: pd.DataFrame, seg: pd.DataFrame, fc: str) -> int:
    sel = m[m["categoria"].isin(["Comisión de investigación", "Comisión especial"])]
    corte_dia = pd.Timestamp(m["corte_id"].iloc[0][:10])
    casos = []
    for r in sel.sort_values(["camara", "numero"]).itertuples():
        s = seg[(seg["mocion_id"] == r.mocion_id) & (seg["etapa"] == "En agenda")]
        entrada = s["fecha"].min() if len(s) else None
        casos.append({"codigo": r.codigo, "camara": r.camara, "categoria": r.categoria, "sumilla": r.sumilla,
                      "fecha_presentacion": r.fecha_presentacion, "estado": r.estado_portal, "etapa": r.etapa,
                      "fecha_entrada_agenda": entrada,
                      "dias_en_agenda": (corte_dia - pd.Timestamp(entrada)).days if (r.etapa == "En agenda" and entrada is not None and not pd.isna(entrada)) else None,
                      "bancada_id": r.bancada_id, "url_portal": r.url_portal})
    df = pd.DataFrame(casos)
    resumen = []
    for (c, cat), g in df.groupby(["camara", "categoria"]):
        en_ag = g["dias_en_agenda"].dropna()
        resumen.append({"camara": c, "categoria": cat, "mociones": len(g), "en_agenda": int(en_ag.count()),
                        "mediana_dias_en_agenda": _mediana(en_ag), "max_dias_en_agenda": float(en_ag.max()) if len(en_ag) else None,
                        "aprobadas": int((g["etapa"] == "Aprobada").sum())})
    return _escribir("B5_comisiones", _meta("B5", fc, datos=casos, resumen=resumen))


def b6(m: pd.DataFrame, seg: pd.DataFrame, fc: str) -> int:
    sel = m[m["categoria"] == "Invitación a ministros"]
    casos = []
    for r in sel.sort_values(["camara", "numero"]).itertuples():
        s = seg[seg["mocion_id"] == r.mocion_id]
        conc = s[s["estado_portal"].fillna("").str.upper().str.startswith("CONCURRE")]
        casos.append({"codigo": r.codigo, "camara": r.camara, "sumilla": r.sumilla,
                      "fecha_presentacion": r.fecha_presentacion, "estado": r.estado_portal, "etapa": r.etapa,
                      "concurrio": bool(len(conc)), "fecha_concurrencia": conc["fecha"].min() if len(conc) else None,
                      "bancada_id": r.bancada_id, "url_portal": r.url_portal})
    df = pd.DataFrame(casos)
    resumen = [{"camara": c, "invitaciones": len(g), "concurrio": int(g["concurrio"].sum())} for c, g in df.groupby("camara")]
    return _escribir("B6_invitaciones", _meta("B6", fc, datos=casos, resumen=resumen))


# ---------------------------------------------------------------------------------------
# tablas para el sitio
# ---------------------------------------------------------------------------------------

def listas(p: pd.DataFrame, m: pd.DataFrame, fc_p: str, fc_m: str) -> int:
    cols_p = ["propuesta_id", "camara", "fecha_presentacion", "mes", "titulo", "tipo", "estado_spley", "etapa",
              "tipo_proponente", "es_remitida", "bancada_id", "autor_principal", "primer_firmante", "n_autores",
              "es_reingreso", "url_expediente"]
    _escribir("propuestas", {"fecha_corte": fc_p, "fuente": INDICADORES["A1"]["fuente"], "datos": _registros(p[cols_p])})
    mm = m.copy()
    mm["sumilla"] = mm["sumilla"].fillna("").str.slice(0, 400)
    cols_m = ["codigo", "camara", "numero", "fecha_presentacion", "mes", "tipo_portal", "categoria", "es_saludo",
              "estado_portal", "etapa", "bancada_id", "n_firmantes", "dias_hasta_primera_accion",
              "dias_sin_movimiento", "sumilla", "url_portal"]
    return _escribir("mociones", {"fecha_corte": fc_m, "fuente": INDICADORES["B1"]["fuente"], "datos": _registros(mm[cols_m])})


def actividad_mes_bancada(p: pd.DataFrame, m: pd.DataFrame, fc: str) -> int:
    a = (p[p.tipo_proponente == "Parlamentario"].groupby(["camara", "mes", "bancada_id"]).size()
         .rename("valor").reset_index().assign(medida="Propuestas de parlamentarios"))
    b = m.groupby(["camara", "mes", "bancada_id"]).size().rename("valor").reset_index().assign(medida="Mociones (todas)")
    c = (m[~m.es_saludo].groupby(["camara", "mes", "bancada_id"]).size().rename("valor").reset_index()
         .assign(medida="Mociones que no son de saludo"))
    df = pd.concat([a, b, c], ignore_index=True)
    return _escribir("actividad_mes_bancada", {"fecha_corte": fc, "titulo": "Actividad por mes y bancada",
                                               "definicion": "Propuestas de parlamentarios y mociones presentadas cada mes, por bancada asignada por el portal.",
                                               "datos": _registros(df)})


def congresistas_ficha(p: pd.DataFrame, m: pd.DataFrame, fc: str) -> int:
    cong = _leer("congresistas")
    aut = _leer("autores")
    fir = _leer("firmantes")
    msal = m.set_index("mocion_id")["es_saludo"]
    fir = fir.assign(es_saludo=fir["mocion_id"].map(msal))
    filas = []
    for r in cong.itertuples():
        a = aut[aut["congresista_id"] == r.congresista_id]
        f = fir[(fir["congresista_id"] == r.congresista_id) & ~fir["retiro_firma"]]
        ppal = p[p["autor_principal_id"] == r.congresista_id]
        filas.append({
            "congresista_id": r.congresista_id, "nombre": r.nombre_canonico, "camara": r.camara, "sexo": r.sexo,
            "bancada_id": r.bancada_actual_id, "bancada": r.bancada_actual,
            "propuestas_como_autor_principal": len(ppal),
            "propuestas_como_firmante": int(a["propuesta_id"].nunique()),
            "propuestas_principal_superaron_comision": int(ppal["supero_comision"].sum()),
            "mociones_firmadas": int(f["mocion_id"].nunique()),
            "mociones_firmadas_no_saludo": int(f[f["es_saludo"] == False]["mocion_id"].nunique()),  # noqa: E712
            "propuestas_principal": _registros(ppal[["propuesta_id", "fecha_presentacion", "titulo", "etapa", "url_expediente"]]
                                               .sort_values("fecha_presentacion", ascending=False)),
            "mociones": _registros(m[m["mocion_id"].isin(f["mocion_id"])][["codigo", "fecha_presentacion", "categoria", "etapa", "url_portal"]]
                                   .sort_values("fecha_presentacion", ascending=False)),
        })
    return _escribir("congresistas", {"fecha_corte": fc, "titulo": "Ficha de diputados y senadores",
                                      "definicion": ("Propuestas en las que el diputado o senador figura como autor principal (rol de SPLEY) o entre los autores, "
                                                     "y mociones que firmó sin retirar su firma (SMOCIONES)."),
                                      "aviso": "No es un ranking: la cantidad de propuestas o mociones no mide su calidad ni su importancia.",
                                      "datos": filas})


def resumen_inicio(p: pd.DataFrame, m: pd.DataFrame, fc_p: str, fc_m: str) -> int:
    def kp(camara: str) -> dict:
        pp = p[p.camara == camara] if camara != "T" else p[~p.es_remitida]
        mm = m[m.camara == camara] if camara != "T" else m
        atend = mm[~mm.es_saludo]["dias_hasta_primera_accion"].dropna()
        pub = p if camara == "T" else p[p.camara == camara]
        return {
            "propuestas_presentadas": len(pp),
            "propuestas_superaron_comision": int(pp["supero_comision"].sum()),
            "tasa_superaron_comision": pp["supero_comision"].mean() if len(pp) else None,
            # Publicadas: en Congreso total se suman los tres listados, remitidas incluidas
            # (el registro de origen en Diputados no pasa a "Publicada"; ver A6). Es la etapa 5 de A2.
            "propuestas_publicadas": int((pub["etapa"] == 5).sum()),
            "publicadas_leyes": int(((pub["etapa"] == 5) & (pub["tipo"] != "Resolución legislativa")).sum()),
            "publicadas_resoluciones_legislativas": int(((pub["etapa"] == 5) & (pub["tipo"] == "Resolución legislativa")).sum()),
            "reingresos": int(pp["es_reingreso"].sum()),
            "mociones_presentadas": len(mm) if camara != "C" else None,
            "proporcion_saludos": mm["es_saludo"].mean() if len(mm) else None,
            "mociones_pendientes_junta": int((mm["etapa"] == "Presentada").sum()) if len(mm) else None,
            "mediana_dias_primera_accion_no_saludo": _mediana(atend),
            "interpelaciones_censuras": int(mm["categoria"].isin(["Interpelación o censura"]).sum()) if len(mm) else None,
        }
    return _escribir("resumen", {"fecha_corte_propuestas": fc_p, "fecha_corte_mociones": fc_m,
                                 "camaras": {c: kp(c) for c in ("D", "S", "T")}})


def todo() -> dict[str, int]:
    p = _propuestas()
    m = _mociones()
    seg = _leer("seguimientos")
    fc_p = p["fecha_corte"].iloc[0]
    fc_m = m["fecha_corte"].iloc[0]
    n = {
        "A1": a1(p, fc_p), "A2": a2(p, fc_p), "A3": a3(p, fc_p), "A4": a4(p, fc_p), "A5": a5(p, fc_p),
        "A6": a6(p, fc_p), "A7": a7(p, fc_p),
        "B1": b1(m, fc_m), "B2": b2(m, fc_m), "B3": b3(m, fc_m), "B4": b4(m, seg, fc_m), "B5": b5(m, seg, fc_m),
        "B6": b6(m, seg, fc_m),
        "listas": listas(p, m, fc_p, fc_m), "actividad": actividad_mes_bancada(p, m, fc_m),
        "congresistas": congresistas_ficha(p, m, fc_m), "resumen": resumen_inicio(p, m, fc_p, fc_m),
    }
    with open(config.GOLD / "indicadores.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({k: {**v, "id": k} for k, v in INDICADORES.items()}, f, ensure_ascii=False, indent=1)
    n["umbrales"] = _escribir("umbrales", {"fuente": "Constitución Política del Perú (texto modificado por la Ley 31988) "
                                                     "y Reglamento de la Cámara de Diputados (edición oficial del Congreso, 2026)",
                                           "datos": umbrales.tabla()})
    from . import documentar
    n["docs_indicadores"] = documentar.escribir()
    from . import extra  # indicadores de fases posteriores (votaciones, comparativo) si hay datos
    n.update(extra.todo())
    with open(config.LOGS / "conteo_gold.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"fecha_hora": config.ahora().isoformat(timespec="seconds"), "registros": n}, f, ensure_ascii=False, indent=2)
    return n
