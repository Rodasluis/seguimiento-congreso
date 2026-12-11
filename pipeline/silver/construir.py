"""Construye las tablas silver (Parquet) a partir de la capa raw.

Reproducible: lee solo data/raw y los catálogos; no descarga nada. Cada tabla lleva
`corte_id` para que toda cifra pueda rastrearse hasta los archivos crudos.
"""
from __future__ import annotations

import base64
import json
import logging
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

from .. import config, raw
from .. import normalizacion as nz

log = logging.getLogger("pipeline.silver")

_VOTOS_FAVOR = re.compile(r"(\d+)\s+VOTOS?\s+A\s+FAVOR")
_VOTOS_CONTRA = re.compile(r"(\d+)\s+(?:VOTOS?\s+)?EN\s+CONTRA")
_ABST = re.compile(r"(\d+)\s+ABSTENCI")


# ---------------------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------------------

def _guardar(df: pd.DataFrame, nombre: str) -> int:
    ruta = config.SILVER / f"{nombre}.parquet"
    df.to_parquet(ruta, index=False)
    log.info("silver/%s: %s filas", nombre, len(df))
    return len(df)


def _fecha_corte(corte: str) -> str:
    return pd.Timestamp(pd.to_datetime(corte, format="%Y-%m-%dT%H%M")).tz_localize(config.TZ).isoformat()


def _paginas(directorio: Path, prefijo: str) -> list[Path]:
    return sorted(directorio.glob(f"{prefijo}_p[0-9][0-9][0-9].json.gz"))


def _cargar_paginas(directorio: Path, prefijo: str, clave: str) -> tuple[list[dict], int | None]:
    items: list[dict] = []
    total = None
    for p in _paginas(directorio, prefijo):
        data = raw.leer_json(p)["data"]
        if isinstance(data, dict):
            items.extend(data.get(clave) or [])
            total = data.get("rowsTotal", total)
        else:
            items.extend(data or [])
            if data:
                total = data[0].get("rowsTotal", total)
    return items, total


def _corte_completo(base: Path, prefijos: list[str], clave: str) -> str | None:
    """Último corte en el que todos los listados indicados están completos."""
    if not base.exists():
        return None
    for d in sorted((x for x in base.iterdir() if x.is_dir()), reverse=True):
        ok = True
        for pref in prefijos:
            items, total = _cargar_paginas(d, pref, clave)
            if total is None or len(items) != total:
                ok = False
                break
        if ok:
            return d.name
    return None


def _fecha(x: object) -> pd.Timestamp | None:
    if x in (None, ""):
        return None
    return pd.Timestamp(pd.to_datetime(str(x)[:10]))


# ---------------------------------------------------------------------------------------
# mociones
# ---------------------------------------------------------------------------------------

def _votos(detalle: str) -> tuple[int | None, int | None, int | None]:
    t = nz.norm(detalle)
    f = _VOTOS_FAVOR.search(t)
    c = _VOTOS_CONTRA.search(t)
    a = _ABST.search(t)
    return (int(f.group(1)) if f else None, int(c.group(1)) if c else None, int(a.group(1)) if a else None)


def _resultado(detalle: str) -> str | None:
    t = nz.norm(detalle)
    if re.search(r"NO FUE ADMITID|NO SE ADMITI|RECHAZ\w* LA ADMISI|NO ALCANZ", t):
        return "No admitida"
    if re.search(r"NO FUE APROBAD|NO SE APROB|DESAPROB|RECHAZAD", t):
        return "No aprobada"
    if re.search(r"FUE ADMITID|SE ADMITI|ADMITIDA A DEBATE", t):
        return "Admitida"
    if re.search(r"FUE APROBAD|SE APROB|APROBADA", t):
        return "Aprobada"
    return None


def _tipo_adjunto(nombre: str, es_texto: bool) -> str:
    if es_texto:
        return "Texto de la moción"
    n = nz.clave_nombre(nombre)
    if "ASISTENCIA" in n:
        return "Asistencia"
    if "VOTACION" in n or "ADMISION A DEBATE" in n or "VOTO" in n:
        return "Votación"
    if "AGENDA" in n:
        return "Agenda"
    if "ACUERDO" in n or "TRAMITADA" in n:
        return "Acuerdo"
    return "Otro"


def mociones(periodo: int = config.PERIODO_ACTUAL) -> dict[str, int]:
    base = config.RAW / "smociones" / str(periodo)
    corte = _corte_completo(base / "listas", ["lista_D", "lista_S"], "mociones")
    if corte is None:
        raise RuntimeError("No hay un listado de mociones completo en data/raw/smociones")
    fecha_corte = _fecha_corte(corte)
    filas_m, filas_s, filas_a, filas_f = [], [], [], []
    sin_detalle = []
    for c in ("D", "S"):
        lista, _ = _cargar_paginas(base / "listas" / corte, f"lista_{c}", "mociones")
        for item in lista:
            num = int(item["mocionNum"])
            copias = sorted((base / "detalle" / c / f"{num:05d}").glob("*.json.gz"))
            if not copias:
                sin_detalle.append(f"{c}/{num}")
                continue
            d = raw.leer_json(copias[-1])["data"]
            corte_det = copias[-1].name.split(".")[0]
            categoria, control = nz.categoria_mocion(c, d["desTipoMocion"])
            # el listado es más reciente que el detalle: el estado actual sale del listado
            estado = item["desEstadoMocion"]
            etapa_orden, etapa = nz.etapa_mocion(estado)
            segs = sorted(d.get("seguimientos") or [], key=lambda s: (s["fecSeguimiento"] or "", s["seguimientoId"]))
            fecha_pres = _fecha(d["fecPresentacion"])
            primera = None
            for i, s in enumerate(segs, start=1):
                est = s.get("desEstadoMocion")
                es_primera = False
                if i > 1 and primera is None and nz.norm(est) and nz.norm(est) != "PARA SER VISTA POR LA JUNTA DE PORTAVOCES":
                    primera = s
                    es_primera = True
                vf, vc, va = _votos(s.get("detalle") or "")
                e_orden, e_etapa = nz.etapa_mocion(est)
                adj = s.get("adjuntos") or []
                filas_s.append({
                    "seguimiento_id": s["seguimientoId"], "mocion_id": d["mocionId"], "camara": c, "numero": num,
                    "orden": i, "fecha_hora": s["fecSeguimiento"], "fecha": _fecha(s["fecSeguimiento"]),
                    "estado_portal": est, "etapa_orden": e_orden, "etapa": e_etapa, "detalle": s.get("detalle"),
                    "es_presentacion": i == 1, "es_primera_accion": es_primera,
                    "votos_favor": vf, "votos_contra": vc, "abstenciones": va,
                    "resultado_votacion": _resultado(s.get("detalle") or ""), "n_adjuntos": len(adj),
                    "flag_migrado": s.get("flagMigrado"), "corte_id": corte_det,
                })
                for j, a in enumerate(adj, start=1):
                    es_texto = i == 1 and j == 1
                    filas_a.append({
                        "adjunto_id": a["seguimientoAdjuntoId"], "seguimiento_id": s["seguimientoId"],
                        "mocion_id": d["mocionId"], "camara": c, "numero": num, "orden_en_seguimiento": j,
                        "descripcion": a.get("descripcion"), "nombre_archivo": a.get("nombreArchivo"),
                        "uuid": a.get("uuid"), "enlace": a.get("enlace"), "activo": a.get("activo"),
                        "url_pdf": f"{config.API_SMOCIONES}/seguimiento-adjunto/"
                                   f"{base64.b64encode(str(a['seguimientoAdjuntoId']).encode()).decode()}/pdf",
                        "es_texto_mocion": es_texto,
                        "tipo_adjunto": _tipo_adjunto(a.get("nombreArchivo") or "", es_texto),
                        "fecha_seguimiento": _fecha(s["fecSeguimiento"]), "corte_id": corte_det,
                    })
            firmantes = d.get("firmantes") or []
            retiros = {f.get("congresistaId") for f in (d.get("firmantesRetiroFirma") or [])}
            for k, f in enumerate(firmantes, start=1):
                filas_f.append({
                    "mocion_id": d["mocionId"], "camara": c, "numero": num, "firmante_id": f["firmanteId"],
                    "orden": k, "es_primer_firmante": k == 1, "congresista_id": f["congresistaId"],
                    "nombre_portal": f["nombre"], "tipo_firmante_id": f["tipoFirmanteId"],
                    "bancada_firmante": f.get("desGpar"),
                    "bancada_id": nz.bancada_id(f.get("desGpar")) if f.get("desGpar") else "sin",
                    "sexo": f.get("sexo"), "retiro_firma": f["congresistaId"] in retiros, "corte_id": corte_det,
                })
            for f in d.get("firmantesRetiroFirma") or []:
                if f.get("congresistaId") not in {x["congresistaId"] for x in firmantes}:
                    filas_f.append({
                        "mocion_id": d["mocionId"], "camara": c, "numero": num, "firmante_id": f.get("firmanteId"),
                        "orden": None, "es_primer_firmante": False, "congresista_id": f.get("congresistaId"),
                        "nombre_portal": f.get("nombre"), "tipo_firmante_id": f.get("tipoFirmanteId"),
                        "bancada_firmante": f.get("desGpar"),
                        "bancada_id": nz.bancada_id(f.get("desGpar")) if f.get("desGpar") else "sin",
                        "sexo": f.get("sexo"), "retiro_firma": True, "corte_id": corte_det,
                    })
            fecha_primera = _fecha(primera["fecSeguimiento"]) if primera else None
            ultimo = segs[-1] if segs else None
            fecha_ult = _fecha(ultimo["fecSeguimiento"]) if ultimo else fecha_pres
            corte_dia = pd.Timestamp(corte[:10])
            filas_m.append({
                "mocion_id": d["mocionId"], "camara": c, "numero": num, "codigo": d["mocion"],
                "periodo": d.get("desPerParAbrev"), "legislatura": d.get("desLegis"),
                "fecha_presentacion": fecha_pres, "tipo_portal": d["desTipoMocion"], "categoria": categoria,
                "control_politico": control, "es_saludo": categoria == "Saludo", "sumilla": d.get("sumilla"),
                "estado_portal": estado, "etapa_orden": etapa_orden, "etapa": etapa,
                "bancada_portal": item.get("desGpar") or d.get("desGpar"),
                "bancada_id": nz.bancada_id(item.get("desGpar") or d.get("desGpar") or "Sin bancada"),
                "bancada_primer_firmante_id": (nz.bancada_id(firmantes[0].get("desGpar")) if firmantes and firmantes[0].get("desGpar") else None),
                "n_firmantes": len(firmantes), "n_retiros_firma": len(d.get("firmantesRetiroFirma") or []),
                "registro_unico": d.get("observacion"), "n_seguimientos": len(segs),
                "n_agrupados": len(d.get("agrupados") or []), "n_docs_despacho": len(d.get("documentosDespacho") or []),
                "n_docs_anexos": len(d.get("documentacionesAnexas") or []),
                "fecha_primera_accion": fecha_primera,
                "estado_primera_accion": primera.get("desEstadoMocion") if primera else None,
                "dias_hasta_primera_accion": (fecha_primera - fecha_pres).days if fecha_primera is not None else None,
                "fecha_ultimo_movimiento": fecha_ult,
                "dias_sin_movimiento": (corte_dia - fecha_ult).days if fecha_ult is not None else None,
                "dias_desde_presentacion": (corte_dia - fecha_pres).days,
                "url_portal": nz.url_mocion(c, periodo, num), "url_api": f"{config.API_SMOCIONES}/mocion/{c}/{periodo}/{num}",
                "corte_id": corte, "corte_detalle": corte_det, "fecha_corte": fecha_corte,
            })
    if sin_detalle:
        raise RuntimeError(f"{len(sin_detalle)} mociones del listado no tienen detalle descargado: {sin_detalle[:10]}")
    n = {}
    n["mociones"] = _guardar(pd.DataFrame(filas_m), "mociones")
    dfs = pd.DataFrame(filas_s)
    for col in ("votos_favor", "votos_contra", "abstenciones", "etapa_orden"):
        dfs[col] = dfs[col].astype("Int64")
    n["seguimientos"] = _guardar(dfs, "seguimientos")
    n["adjuntos"] = _guardar(pd.DataFrame(filas_a), "adjuntos")
    n["firmantes"] = _guardar(pd.DataFrame(filas_f), "firmantes")
    return n


# ---------------------------------------------------------------------------------------
# congresistas
# ---------------------------------------------------------------------------------------

def congresistas(periodo: int = config.PERIODO_ACTUAL) -> dict[str, int]:
    base = config.RAW / "smociones" / str(periodo) / "filtros"
    corte = sorted(d.name for d in base.iterdir() if d.is_dir())[-1]
    filas = []
    for c in ("D", "S"):
        data = raw.leer_json(base / corte / f"filtros_{c}.json.gz")["data"]
        grupos = {g["grupoParlamentarioId"]: g["desGpar"] for g in data["gruposParlamentarios"]}
        for x in data["congresistas"]:
            filas.append({
                "congresista_id": x["congresistaId"], "nombre_canonico": x["nombre"],
                "nombre_clave": nz.clave_nombre(x["nombre"]), "nombre_corto": x.get("nombreAbr"),
                "camara": c, "periodo": f"{periodo}-{periodo + 5}", "sexo": x.get("sexo"),
                "grupo_parlamentario_id": x.get("grupoParlamentarioId"),
                "bancada_actual": grupos.get(x.get("grupoParlamentarioId")),
                "bancada_actual_id": nz.bancada_id(grupos.get(x.get("grupoParlamentarioId")), x.get("grupoParlamentarioId")),
                "activo": x.get("activo"), "fuente_padron": "SMOCIONES: info-filtros-lista-mociones",
                "corte_id": corte,
            })
    df = pd.DataFrame(filas).drop_duplicates(["congresista_id", "camara"])
    return {"congresistas": _guardar(df, "congresistas")}


# ---------------------------------------------------------------------------------------
# propuestas
# ---------------------------------------------------------------------------------------

def propuestas(periodo: int = config.PERIODO_ACTUAL, sufijo: str = "") -> dict[str, int]:
    base = config.RAW / "spley" / str(periodo)
    camaras = ("D", "S", "C") if periodo >= 2026 else ("C",)
    corte = _corte_completo(base, [f"lista_{c}" for c in camaras], "proyectos")
    if corte is None:
        raise RuntimeError(f"No hay un listado SPLEY completo para {periodo} en data/raw/spley")
    d = base / corte
    fecha_corte = _fecha_corte(corte)
    congres = pd.read_parquet(config.SILVER / "congresistas.parquet") if periodo >= 2026 else pd.DataFrame()
    por_clave = {(r.camara, r.nombre_clave): r.congresista_id for r in congres.itertuples()} if len(congres) else {}

    filas_p, filas_a, filas_d, filas_au = [], [], [], []
    for c in camaras:
        filtros = raw.leer_json(d / f"filtros_{c}.json.gz")["data"]
        lista, _ = _cargar_paginas(d, f"lista_{c}", "proyectos")
        # bancada: listado filtrado por grupo parlamentario
        grupo_de: dict[str, list[tuple[int, str]]] = defaultdict(list)
        for g in filtros["gruposParlamentarios"]:
            items, _ = _cargar_paginas(d, f"grupo_{c}_{g['id']}", "proyectos")
            for it in items:
                grupo_de[it["proyectoLey"]].append((g["id"], g["descripcion"]))
        prop_de: dict[str, str] = {}
        for p in filtros["proponentes"]:
            items, _ = _cargar_paginas(d, f"proponente_{c}_{p['id']}", "proyectos")
            for it in items:
                prop_de[it["proyectoLey"]] = p["descripcion"]
        principal_de: dict[str, list[int]] = defaultdict(list)
        for a in filtros["autores"]:
            items, _ = _cargar_paginas(d, f"autor_{c}_{a['id']}_t1", "proyectos")
            for it in items:
                principal_de[it["proyectoLey"]].append(a["id"])
        nombres_autor = {a["id"]: a["descripcion"] for a in filtros["autores"]}

        for it in lista:
            pid = it["proyectoLey"]
            grupos = grupo_de.get(pid, [])
            proponente = prop_de.get(pid, it.get("desProponente"))
            tprop = nz.tipo_proponente(c, proponente)
            proponente_inconsistente = False
            if tprop.startswith("Remitida") and (it.get("autores") or "").strip():
                # Las remitidas reales llegan sin autores. Con autores de la propia cámara, el campo
                # Proponente está mal registrado en el portal: se cuenta como propuesta de parlamentarios.
                tprop, proponente_inconsistente = "Parlamentario", True
            es_reing, pl_ant = nz.reingreso(it["titulo"])
            etapa = nz.etapa_propuesta(periodo, it["desEstado"])
            principales = principal_de.get(pid, [])
            autores = [x.strip() for x in (it.get("autores") or "").split(";") if x.strip()]
            filas_p.append({
                "propuesta_id": pid, "camara": c, "numero": int(it["pleyNum"]), "periodo": periodo,
                "fecha_presentacion": _fecha(it["fecPresentacion"]), "titulo": it["titulo"],
                "tipo": nz.tipo_propuesta(it["titulo"]), "estado_spley": it["desEstado"], "etapa": etapa,
                "etapa_nombre": nz.ETAPAS_PROPUESTA[etapa], "supero_comision": etapa in (3, 4, 5),
                "aprobada_por_camara": etapa in (4, 5),
                "proponente": proponente, "tipo_proponente": tprop,
                "proponente_inconsistente": proponente_inconsistente,
                "es_remitida": tprop.startswith("Remitida"),
                "bancada_listado": grupos[0][1] if len(grupos) == 1 else (None if not grupos else "Varias"),
                "bancada_id": (nz.bancada_id(grupos[0][1], grupos[0][0]) if len(grupos) == 1 and periodo >= 2026
                               else (None if not grupos else ("varias" if len(grupos) > 1 else nz.clave_nombre(grupos[0][1])))),
                "n_bancadas_api": len(grupos), "n_autores": len(autores),
                "primer_firmante": autores[0] if autores else None,
                "autor_principal_id": principales[0] if len(principales) == 1 else None,
                "autor_principal": nombres_autor.get(principales[0]) if len(principales) == 1 else None,
                "n_autores_principales_api": len(principales),
                "es_reingreso": es_reing, "pl_anterior": pl_ant,
                "es_actualizacion": nz.norm(proponente).endswith("ACTUALIZACIÓN"),
                "camara_actual": it.get("codTipoParlActual"),
                "n_acumulados": max(len(it.get("proposiciones") or []) - 1, 0),
                "url_expediente": nz.url_expediente(c, periodo, int(it["pleyNum"])),
                "corte_id": corte, "fecha_corte": fecha_corte,
            })
            for k, nombre in enumerate(autores, start=1):
                cid = por_clave.get((c, nz.clave_nombre(nombre)))
                filas_a.append({
                    "propuesta_id": pid, "camara": c, "orden": k, "nombre_listado": nombre,
                    "congresista_id": cid, "es_primer_firmante": k == 1,
                    "es_autor_principal": cid is not None and cid in principales,
                    "corte_id": corte,
                })
        for rec, filas, contrato in (("dictamen", filas_d, "dictamen"), ("autografa", filas_au, "autografa")):
            items, _ = _cargar_paginas(d, f"{rec}_{c}", "")
            for x in items:
                for prop in x.get("proposiciones") or []:
                    base_fila = {
                        "camara": c, "propuesta_id": prop.get("proyectoLey"), "es_principal": prop.get("principal"),
                        "fecha": _fecha(x.get("fecha")), "estado": x.get("desEstado"), "corte_id": corte,
                    }
                    if rec == "dictamen":
                        base_fila.update({"dictamen_id": x["dictamenId"], "tipo_dictamen": x.get("desTipoDictamen"),
                                          "comisiones": x.get("desComisiones"), "descripcion": x.get("descripcion")})
                    else:
                        base_fila.update({"autografa_id": x["autografaId"], "fecha_aprobacion": _fecha(x.get("fechaAprobacion")),
                                          "descripcion": x.get("descripcion"), "num_sobre": x.get("numSobre")})
                    filas.append(base_fila)

    dfp = pd.DataFrame(filas_p)
    dfd = pd.DataFrame(filas_d)
    dfau = pd.DataFrame(filas_au)
    if len(dfd):
        primera = dfd.groupby("propuesta_id")["fecha"].min().rename("fecha_primer_dictamen")
        dfp = dfp.merge(primera, left_on="propuesta_id", right_index=True, how="left")
    else:
        dfp["fecha_primer_dictamen"] = pd.NaT
    if len(dfau):
        aprob = dfau.groupby("propuesta_id")["fecha_aprobacion"].min().rename("fecha_aprobacion_autografa")
        dfp = dfp.merge(aprob, left_on="propuesta_id", right_index=True, how="left")
    else:
        dfp["fecha_aprobacion_autografa"] = pd.NaT
    n = {}
    n[f"propuestas{sufijo}"] = _guardar(dfp, f"propuestas{sufijo}")
    n[f"autores{sufijo}"] = _guardar(pd.DataFrame(filas_a), f"autores{sufijo}")
    n[f"dictamenes{sufijo}"] = _guardar(dfd, f"dictamenes{sufijo}")
    n[f"autografas{sufijo}"] = _guardar(dfau, f"autografas{sufijo}")
    return n


# ---------------------------------------------------------------------------------------
# catálogos y cortes
# ---------------------------------------------------------------------------------------

_CAMARA_URL = {"diputados": "CD", "senado": "S", "congreso": "CR"}
_ENLACE_SPLEY = re.compile(r"spley-portal/#/(diputados|senado|congreso)/expediente/(\d{4})/(\d+)")


def leyes() -> dict[str, int]:
    """Leyes publicadas en el periodo según el Archivo Digital de la Legislación, con la
    propuesta de SPLEY a la que enlaza su expediente."""
    from ..fuentes import adlp

    base = config.RAW / "adlp"
    if not base.exists():
        return {}
    cortes_lista = sorted(p.name for p in base.iterdir() if p.is_dir() and p.name != "expedientes")
    if not cortes_lista:
        return {}
    corte = cortes_lista[-1]
    lista = {}
    for pag in sorted((base / corte).glob("leyes_t*_p*.json.gz")):
        for f in (raw.leer_json(pag) or {}).get("data") or []:
            lista[f["numLey"]] = f
    filas = []
    for ruta in sorted((base / "expedientes").glob("*.json.gz")):
        d = (raw.leer_json(ruta) or {}).get("data") or {}
        ley = d.get("ley") or {}
        numero = str(ley.get("numLey") or ruta.name.split(".")[0])
        enlaces = sorted({m.groups() for r in d.get("recursos") or [] for m in [_ENLACE_SPLEY.search(r.get("enlace") or "")] if m})
        propuestas_ids = [f"{int(n):05d}-{p}-{int(p) + 5}-{_CAMARA_URL[c]}" for c, p, n in enlaces]
        tiene_pdf = any(r.get("tipoRecursoLeyItemMenu") == 1 and r.get("contentType") == "application/pdf" for r in d.get("recursos") or [])
        meta = lista.get(numero, {})
        filas.append({
            "numero_ley": numero,
            "tipo_norma": ley.get("tipoNorma") or meta.get("tipoNorma"),
            "titulo": (ley.get("tituloLey") or meta.get("ley") or "").strip(),
            "fecha_publicacion": _fecha(meta.get("fpublicacion")),
            "propuesta_ids": propuestas_ids,
            "propuesta_principal": propuestas_ids[0] if propuestas_ids else None,
            "tiene_pdf": tiene_pdf,
            "url_visor": adlp.url_visor(numero),
            "url_pdf": adlp.url_pdf(numero),
            "corte_id": corte,
        })
    df = pd.DataFrame(filas)
    if len(df):
        df = df[df["fecha_publicacion"] >= pd.Timestamp(config.INSTALACION[config.PERIODO_ACTUAL])]
        df = df.sort_values("numero_ley").reset_index(drop=True)
    return {"leyes": _guardar(df, "leyes")}


def bancadas() -> dict[str, int]:
    return {"bancadas": _guardar(nz.bancadas(), "bancadas")}


def cortes() -> dict[str, int]:
    m = pd.DataFrame(raw.manifiesto())
    if m.empty:
        return {"cortes": 0}
    g = (m.groupby(["corte_id", "fuente"])
         .agg(fecha_hora_inicio=("fecha_hora", "min"), fecha_hora_fin=("fecha_hora", "max"),
              archivos=("archivo", "count"), bytes=("bytes", "sum"))
         .reset_index())
    return {"cortes": _guardar(g, "cortes")}


def todo() -> dict[str, int]:
    n: dict[str, int] = {}
    n.update(bancadas())
    n.update(congresistas())
    n.update(mociones())
    n.update(propuestas())
    if (config.RAW / "spley" / str(config.PERIODO_ANTERIOR)).exists():
        n.update(propuestas(config.PERIODO_ANTERIOR, sufijo="_2021"))
    n.update(leyes())
    n.update(cortes())
    with open(config.LOGS / "conteo_silver.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"fecha_hora": config.ahora().isoformat(timespec="seconds"), "filas": n}, f, ensure_ascii=False, indent=2)
    return n
