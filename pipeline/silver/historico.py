"""Silver de la línea base 2021-2026 (Fase 4).

Tablas:
- mociones_2021     una fila por moción presentada (listado de SMOCIONES, cámara "C")
- propuestas_2021   una fila por propuesta, con las fechas de sus hitos:
                    primer dictamen, aprobación de la autógrafa y publicación de la ley
- dictamenes_2021   una fila por dictamen y propuesta vinculada
- autografas_2021   una fila por autógrafa y propuesta vinculada
- leyes_2021        leyes publicadas desde el 27/07/2021, con el enlace a su propuesta en SPLEY

La fecha de publicación de una propuesta viene del ADLP: la ley enlaza su propuesta principal
y la autógrafa que contiene esa propuesta da las propuestas acumuladas, que se publican con ella.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict

import pandas as pd

from .. import config, raw
from .. import normalizacion as nz
from ..fuentes import adlp, historico

log = logging.getLogger("pipeline.silver.historico")

PERIODO = config.PERIODO_ANTERIOR
_ENLACE = re.compile(r"spley-portal/#/(?:congreso/)?expediente/(\d{4})/(\d+)")


def _fecha(x: object) -> pd.Timestamp | None:
    if not x:
        return None
    return pd.Timestamp(str(x)[:10])


def _paginas(prefijo: str) -> tuple[list[dict], str | None]:
    """Último corte con el listado completo."""
    for d in reversed(historico.directorios()):
        paginas = sorted(d.glob(f"{prefijo}_p[0-9][0-9][0-9].json.gz"))
        if not paginas:
            continue
        items, total = [], None
        for p in paginas:
            data = raw.leer_json(p)["data"]
            if isinstance(data, dict):
                items += data.get("mociones") or data.get("proyectos") or []
                total = data.get("rowsTotal", total)
            else:
                items += data or []
                total = data[0].get("rowsTotal", total) if data else total
        if total is not None and len(items) == total:
            return items, d.name
    return [], None


def _guardar(df: pd.DataFrame, nombre: str) -> int:
    ruta = config.SILVER / f"{nombre}.parquet"
    df.to_parquet(ruta, index=False, compression="zstd")
    log.info("silver/%s.parquet: %s filas", nombre, len(df))
    return len(df)


def _anuales() -> list[int]:
    return sorted({int(m.group(1)) for d in historico.directorios()
                   for p in d.glob("mociones_C_L*_p000.json.gz") for m in [re.search(r"_L(\d{4})_", p.name)] if m})


def mociones() -> pd.DataFrame:
    filas = []
    for a in _anuales():
        items, corte = _paginas(f"mociones_C_L{a}")
        if corte is None:
            raise RuntimeError(f"Listado de mociones 2021-2026 incompleto para el periodo anual {a}")
        for it in items:
            categoria, control = nz.categoria_mocion("C", it["desTipoMocion"])
            numero = int(it["mocionNum"])
            filas.append({
                "numero": numero, "codigo": it["mocion"], "periodo": PERIODO, "periodo_anual": a,
                "fecha_presentacion": _fecha(it["fecPresentacion"]), "tipo_portal": it["desTipoMocion"],
                "categoria": categoria, "control_politico": control, "es_saludo": categoria == "Saludo",
                "estado_portal": it.get("desEstadoMocion"), "bancada_portal": it.get("desGpar"),
                "n_autores": len([x for x in (it.get("autores") or "").split(";") if x.strip()]),
                "flag_migrado": it.get("flagMigrado"),
                "url_registro": nz.url_mocion("C", PERIODO, numero), "corte_id": corte,
            })
    return pd.DataFrame(filas).sort_values("numero").reset_index(drop=True)


def leyes() -> pd.DataFrame:
    lista = {}
    for d in historico.directorios():
        for p in sorted(d.glob("leyes_*_p[0-9][0-9][0-9].json.gz")):
            for f in (raw.leer_json(p) or {}).get("data") or []:
                lista[f["numLey"]] = f
    filas = []
    for ruta in sorted((historico.BASE / "expedientes").glob("*.json.gz")):
        d = (raw.leer_json(ruta) or {}).get("data") or {}
        ley = d.get("ley") or {}
        numero = str(ley.get("numLey") or ruta.name.split(".")[0])
        enlaces = sorted({(int(m.group(1)), int(m.group(2))) for r in d.get("recursos") or []
                          for m in [_ENLACE.search(r.get("enlace") or "")] if m})
        meta = lista.get(numero, {})
        filas.append({
            "numero_ley": numero, "tipo_norma": ley.get("tipoNorma") or meta.get("tipoNorma"),
            "titulo": (ley.get("tituloLey") or meta.get("ley") or "").strip(),
            "fecha_publicacion": _fecha(meta.get("fpublicacion")),
            "propuestas_2021": [n for p, n in enlaces if p == PERIODO],
            "enlaces_otros_periodos": [f"{p}/{n}" for p, n in enlaces if p != PERIODO],
            "url_visor": adlp.url_visor(numero),
        })
    df = pd.DataFrame(filas)
    df["enlaza_2021"] = df["propuestas_2021"].str.len() > 0
    return df.sort_values("numero_ley").reset_index(drop=True)


def propuestas(df_leyes: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    filas_p, filas_d, filas_au = [], [], []
    for a in _anuales():
        lista, corte = _paginas(f"propuestas_C_L{a}")
        if corte is None:
            raise RuntimeError(f"Listado de propuestas 2021-2026 incompleto para el periodo anual {a}")
        for it in lista:
            etapa = nz.etapa_propuesta(PERIODO, it["desEstado"])
            filas_p.append({
                "propuesta_id": it["proyectoLey"], "numero": int(it["pleyNum"]), "periodo": PERIODO, "periodo_anual": a,
                "fecha_presentacion": _fecha(it["fecPresentacion"]), "titulo": it["titulo"],
                "tipo": nz.tipo_propuesta(it["titulo"]), "estado_spley": it["desEstado"], "etapa": etapa,
                "proponente": it.get("desProponente"), "tipo_proponente": nz.tipo_proponente("C", it.get("desProponente")),
                "es_reingreso": nz.reingreso(it["titulo"])[0],
                "n_acumulados": max(len(it.get("proposiciones") or []) - 1, 0),
                "url_expediente": nz.url_expediente("C", PERIODO, int(it["pleyNum"])), "corte_id": corte,
            })
        for rec, filas in (("dictamenes", filas_d), ("autografas", filas_au)):
            items, corte_r = _paginas(f"{rec}_C_L{a}")
            if corte_r is None:
                raise RuntimeError(f"Listado de {rec} 2021-2026 incompleto para el periodo anual {a}")
            for x in items:
                for prop in x.get("proposiciones") or []:
                    if prop.get("perParId") != PERIODO:
                        continue
                    fila = {"numero": int(prop["pleyNum"]), "propuesta_id": prop.get("proyectoLey"),
                            "es_principal": prop.get("principal"), "fecha": _fecha(x.get("fecha")), "corte_id": corte_r}
                    if rec == "dictamenes":
                        fila.update({"dictamen_id": x["dictamenId"], "tipo_dictamen": x.get("desTipoDictamen")})
                    else:
                        fila.update({"autografa_id": x["autografaId"], "fecha_aprobacion": _fecha(x.get("fechaAprobacion"))})
                    filas.append(fila)
    dfp, dfd, dfau = pd.DataFrame(filas_p), pd.DataFrame(filas_d), pd.DataFrame(filas_au)
    dfp = dfp.merge(dfd.groupby("numero")["fecha"].min().rename("fecha_primer_dictamen"),
                    left_on="numero", right_index=True, how="left")
    dfp = dfp.merge(dfau.groupby("numero")["fecha_aprobacion"].min().rename("fecha_aprobacion_autografa"),
                    left_on="numero", right_index=True, how="left")

    # Publicación: la ley enlaza su propuesta principal; las acumuladas en la misma autógrafa se publican con ella.
    grupo_de: dict[int, set[int]] = defaultdict(set)
    for _, g in dfau.groupby("autografa_id"):
        nums = set(g["numero"])
        for n in nums:
            grupo_de[n] |= nums
    pub: dict[int, tuple[pd.Timestamp, str]] = {}
    for ley in df_leyes[df_leyes["enlaza_2021"]].itertuples():
        for n in ley.propuestas_2021:
            for m in grupo_de.get(n, {n}):
                if m not in pub or ley.fecha_publicacion < pub[m][0]:
                    pub[m] = (ley.fecha_publicacion, ley.numero_ley)
    dfp["fecha_publicacion"] = dfp["numero"].map(lambda n: pub.get(n, (pd.NaT, None))[0])
    dfp["numero_ley"] = dfp["numero"].map(lambda n: pub.get(n, (None, None))[1])
    dfp["fecha_publicacion"] = pd.to_datetime(dfp["fecha_publicacion"])
    return dfp.sort_values("numero").reset_index(drop=True), dfd, dfau


def todo() -> dict[str, int]:
    if not historico.directorios():
        return {}
    n = {}
    df_m = mociones()
    df_l = leyes()
    df_p, df_d, df_au = propuestas(df_l)
    n["mociones_2021"] = _guardar(df_m, "mociones_2021")
    n["propuestas_2021"] = _guardar(df_p, "propuestas_2021")
    n["dictamenes_2021"] = _guardar(df_d, "dictamenes_2021")
    n["autografas_2021"] = _guardar(df_au, "autografas_2021")
    n["leyes_2021"] = _guardar(df_l, "leyes_2021")
    return n
