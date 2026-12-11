"""Indicador D1: comparativo con el Congreso 2021-2026 al mismo día del periodo (Fase 4).

Ambos periodos se miden con el mismo método, por fechas:
- presentadas: fecha de presentación;
- superaron la comisión: fecha del primer dictamen, de la autógrafa o de la publicación, la que sea primero;
- leyes publicadas: fecha de publicación en el ADLP de las leyes que enlazan una propuesta del periodo;
- mociones: fecha de presentación y tipo del portal.

La tabla de validación compara los conteos de 2021-2026 con los informes del Área de Estadística
(pipeline/catalogos/validacion_2021.csv).
"""
from __future__ import annotations

import logging

import pandas as pd

from .. import config
from .indicadores import _escribir, _leer, _meta, _registros

log = logging.getLogger("pipeline.gold")

ANTERIOR, ACTUAL = config.PERIODO_ANTERIOR, config.PERIODO_ACTUAL
INST = {a: pd.Timestamp(config.INSTALACION[a]) for a in (ANTERIOR, ACTUAL)}
ESCANOS = {a: sum(config.ESCANOS[a].values()) for a in (ANTERIOR, ACTUAL)}
DIAS_SERIE_ANTERIOR = 365  # la serie de 2021-2026 se publica completa para el primer periodo anual

MEDIDAS = [
    # clave, etiqueta, tipo (conteo o tasa)
    ("propuestas_presentadas", "Propuestas legislativas presentadas", "conteo"),
    ("tasa_superaron_comision", "Superaron la etapa de comisión", "tasa"),
    ("leyes_publicadas", "Leyes publicadas en El Peruano", "conteo"),
    ("mociones_presentadas", "Mociones presentadas", "conteo"),
    ("proporcion_saludos", "Mociones de saludo", "tasa"),
    ("interpelaciones_censuras", "Interpelaciones y censuras a ministros", "conteo"),
]


def _dia(fechas: pd.Series, periodo: int) -> pd.Series:
    return (pd.to_datetime(fechas).dt.normalize() - INST[periodo]).dt.days


def _hito(p: pd.DataFrame) -> pd.Series:
    cols = [c for c in ("fecha_primer_dictamen", "fecha_aprobacion_autografa", "fecha_publicacion") if c in p.columns]
    return p[cols].apply(pd.to_datetime).min(axis=1)


def _base_actual() -> dict[str, pd.DataFrame]:
    p = _leer("propuestas")
    p = p[~p["es_remitida"]].copy()  # Congreso total: sin las remitidas entre cámaras
    leyes = _leer("leyes") if (config.SILVER / "leyes.parquet").exists() else pd.DataFrame()
    if len(leyes):
        leyes = leyes[leyes["tipo_norma"].fillna("Ley").str.startswith("Ley")]
        propias = leyes["propuesta_ids"].apply(lambda ids: any(f"-{ACTUAL}-{ACTUAL + 5}-" in i for i in ids))
        leyes = leyes[propias]
        pub = {pid: f for ids, f in zip(leyes["propuesta_ids"], leyes["fecha_publicacion"]) for pid in ids}
        p["fecha_publicacion"] = p["propuesta_id"].map(pub)
    m = _leer("mociones")
    return {"propuestas": p, "leyes": leyes, "mociones": m}


def _base_anterior() -> dict[str, pd.DataFrame]:
    p = _leer("propuestas_2021")
    leyes = _leer("leyes_2021")
    leyes = leyes[leyes["enlaza_2021"] & leyes["tipo_norma"].fillna("Ley").str.startswith("Ley")]
    m = _leer("mociones_2021")
    return {"propuestas": p, "leyes": leyes, "mociones": m}


def _serie(b: dict[str, pd.DataFrame], periodo: int, dias: int) -> pd.DataFrame:
    p, leyes, m = b["propuestas"], b["leyes"], b["mociones"]
    idx = pd.RangeIndex(0, dias + 1, name="dia")

    def acumulado(d: pd.Series) -> pd.Series:
        d = d.dropna()
        d = d[(d >= 0) & (d <= dias)]
        return d.value_counts().reindex(idx, fill_value=0).cumsum()

    dia_p = _dia(p["fecha_presentacion"], periodo)
    dia_h = _dia(_hito(p), periodo)
    presentadas = acumulado(dia_p)
    # una propuesta supera la comisión el día de su primer hito, pero no antes de presentarse
    superaron = acumulado(pd.concat([dia_p, dia_h], axis=1).max(axis=1).where(dia_h.notna()))
    dia_m = _dia(m["fecha_presentacion"], periodo)
    s = pd.DataFrame({
        "propuestas_presentadas": presentadas,
        "propuestas_superaron_comision": superaron,
        "leyes_publicadas": acumulado(_dia(leyes["fecha_publicacion"], periodo)) if len(leyes) else 0,
        "mociones_presentadas": acumulado(dia_m),
        "mociones_saludo": acumulado(dia_m[m["es_saludo"].astype(bool)]),
        "interpelaciones_censuras": acumulado(dia_m[m["categoria"].eq("Interpelación o censura")]),
    })
    s["tasa_superaron_comision"] = (s["propuestas_superaron_comision"] / s["propuestas_presentadas"]).where(s["propuestas_presentadas"] > 0)
    s["proporcion_saludos"] = (s["mociones_saludo"] / s["mociones_presentadas"]).where(s["mociones_presentadas"] > 0)
    s["fecha"] = INST[periodo] + pd.to_timedelta(s.index, unit="D")
    return s


def _validacion(b: dict[str, pd.DataFrame]) -> list[dict]:
    ref = pd.read_csv(config.ROOT / "pipeline" / "catalogos" / "validacion_2021.csv", dtype=str, keep_default_na=False)
    p, m = b["propuestas"], b["mociones"]
    filtros = {
        "propuestas": (p, None),
        "propuestas_poder_ejecutivo": (p, p["tipo_proponente"].eq("Poder Ejecutivo")),
        "mociones": (m, None),
        "mociones_interpelacion": (m, m["tipo_portal"].eq("Interpelación")),
        "mociones_censura_ministros": (m, m["tipo_portal"].eq("Censura al Consejo de Ministros")),
        "mociones_saludo": (m, m["es_saludo"].astype(bool)),
    }
    filas = []
    for r in ref.itertuples():
        df, mask = filtros[r.medida]
        f = pd.to_datetime(df["fecha_presentacion"])
        sel = (f >= r.desde) & (f <= r.hasta)
        if mask is not None:
            sel &= mask
        valor = int(sel.sum())
        oficial = int(r.valor_oficial)
        filas.append({
            "documento": r.documento, "url": r.url, "pagina": int(r.pagina), "desde": r.desde, "hasta": r.hasta,
            "medida": r.medida, "valor_oficial": oficial, "valor_tablero": valor, "diferencia": valor - oficial,
            "coincide": valor == oficial, "nota": r.nota or None,
        })
    return filas


def todo() -> dict[str, int]:
    actual, anterior = _base_actual(), _base_anterior()
    fc = str(actual["propuestas"]["fecha_corte"].iloc[0])
    dia_corte = int((pd.Timestamp(fc[:10]) - INST[ACTUAL]).days)
    s26 = _serie(actual, ACTUAL, dia_corte)
    s21 = _serie(anterior, ANTERIOR, max(DIAS_SERIE_ANTERIOR, dia_corte))

    columnas = ["propuestas_presentadas", "propuestas_superaron_comision", "tasa_superaron_comision", "leyes_publicadas",
                "mociones_presentadas", "mociones_saludo", "proporcion_saludos", "interpelaciones_censuras"]
    serie = s21[["fecha"] + columnas].add_suffix("_2021").rename(columns={"fecha_2021": "fecha_2021"})
    serie = serie.join(s26[["fecha"] + columnas].add_suffix("_2026"))
    serie = serie.reset_index()

    hoy21, hoy26 = s21.loc[dia_corte], s26.loc[dia_corte]
    resumen = []
    for clave, etiqueta, tipo in MEDIDAS:
        fila = {"medida": clave, "etiqueta": etiqueta, "tipo": tipo, "valor_2021": hoy21[clave], "valor_2026": hoy26[clave]}
        if tipo == "conteo":
            fila["por_congresista_2021"] = hoy21[clave] / ESCANOS[ANTERIOR]
            fila["por_congresista_2026"] = hoy26[clave] / ESCANOS[ACTUAL]
            fila["variacion"] = (hoy26[clave] / hoy21[clave] - 1) if hoy21[clave] else None
        else:
            fila["variacion_puntos"] = hoy26[clave] - hoy21[clave]
        resumen.append(fila)

    validacion = _validacion(anterior)
    portada = {"dia": dia_corte, "fecha_2026": hoy26["fecha"], "fecha_2021": hoy21["fecha"],
               "valores": {r["medida"]: {"2021": r["valor_2021"], "2026": r["valor_2026"]} for r in resumen}}
    contenido = _meta("D1", fc, datos=_registros(serie), resumen=resumen, portada=portada, validacion=validacion,
                      escanos={str(k): v for k, v in ESCANOS.items()},
                      instalacion={str(k): v.strftime("%Y-%m-%d") for k, v in INST.items()},
                      url_2021={"propuestas": "https://wb2server.congreso.gob.pe/spley-portal/#/expediente/search",
                                "mociones": "https://wb2server.congreso.gob.pe/smociones-portal/#/expediente/search"})
    n_ok = sum(v["coincide"] for v in validacion)
    log.info("Comparativo al día %s (%s vs %s): validación %s de %s cifras oficiales iguales",
             dia_corte, hoy26["fecha"].date(), hoy21["fecha"].date(), n_ok, len(validacion))
    for v in validacion:
        if not v["coincide"]:
            log.warning("Validación 2021: %s %s del %s al %s: tablero %s, oficial %s", v["documento"], v["medida"], v["desde"],
                        v["hasta"], v["valor_tablero"], v["valor_oficial"])
    return {"D1": _escribir("D1_comparativo", contenido)}
