"""Bases en Excel para descargar: propuestas legislativas, mociones y comparación 2021-2026.

Reproducen y amplían las bases que el OFC armaba a mano con las exportaciones de los visores
del Congreso, a partir de las capas silver y gold del pipeline (mismas cifras que el tablero):

    uv run python -m pipeline excel    # solo genera los libros desde silver y gold
    uv run python -m pipeline bases    # descarga lo nuevo, recalcula y genera los libros

Los libros quedan en data/exportes/ y el sitio los enlaza desde la página de inicio, la cabecera de cada página y el pie.
"""
from __future__ import annotations

import json
import logging
import re
import subprocess
from pathlib import Path

import pandas as pd

from .. import config
from ..gold import umbrales
from ..gold.definiciones import (FUENTE_ACTAS, FUENTE_SMOCIONES, FUENTE_SPLEY, INDICADORES, URL_ADLP, URL_SMOCIONES,
                                 URL_SPLEY)
from .libro import Col, Libro, Tabla

log = logging.getLogger("pipeline.excel")

EXPORTES = config.DATA / "exportes"
ARCHIVOS = {
    "propuestas": "propuestas-legislativas-2026-2031.xlsx",
    "mociones": "mociones-2026-2031.xlsx",
    "comparacion": "comparacion-2021-2026.xlsx",
}
CAMARA = {"D": "Cámara de Diputados", "S": "Senado de la República", "C": "Congreso de la República (sesión conjunta)"}
SITIO = "Tablero del desempeño del Congreso bicameral 2026-2031"
LICENCIA = ("Datos derivados bajo licencia CC BY 4.0: se pueden usar y compartir citando el tablero "
            "y la fuente oficial. Los registros originales pertenecen al Congreso de la República.")
AUDITAR = ("Las hojas Resumen, Por bancada y Por congresista usan fórmulas CONTAR.SI.CONJUNTO (COUNTIFS) sobre las hojas de "
           "datos: se puede filtrar la hoja de datos con los mismos criterios y comparar. El archivo guarda también el valor "
           "calculado de cada fórmula. Ninguna hoja ordena a congresistas o bancadas por volumen: van en orden alfabético.")


# --------------------------------------------------------------------------- utilidades
def _silver(nombre: str) -> pd.DataFrame:
    return pd.read_parquet(config.SILVER / f"{nombre}.parquet")


def _gold(nombre: str) -> dict | None:
    ruta = config.GOLD / f"{nombre}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def _version_codigo() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.ROOT, capture_output=True,
                              text=True, timeout=10).stdout.strip() or "sin git"
    except (OSError, subprocess.SubprocessError):
        return "sin git"


def _corte_legible(corte: str) -> str:
    """'2026-12-11T1106', '2026-12-11T11:06' o ISO con zona -> '11/12/2026 11:06 (hora de Lima)'."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):?(\d{2})", corte)
    if not m:
        return corte
    a, me, d, h, mi = m.groups()
    return f"{d}/{me}/{a} {h}:{mi} (hora de Lima)"


def _nombres_bancada() -> dict[str, str]:
    b = _silver("bancadas")
    return dict(zip(b["bancada_id"], b["nombre_canonico"]))


def _orden_bancadas() -> list[str]:
    b = _silver("bancadas").sort_values("orden")
    return b["nombre_canonico"].tolist()


def _seccion(lb: Libro, ws, fila: int, textos: list[str]) -> int:
    for j, t in enumerate(textos):
        ws.write(fila, j, t, lb.f["seccion"] if j == 0 or not t.replace(".", "").isdigit() else lb.f["seccion_num"])
    return fila + 1


def _comun(corte: str, fuentes: list[tuple], hojas: list[tuple], advertencias: list[str]) -> list[tuple]:
    return [
        ("Corte de los datos", [("Fecha y hora", _corte_legible(corte))]),
        ("Hojas de este libro", [(h, d) for h, d in hojas]),
        ("Fuentes oficiales", fuentes),
        ("Advertencias", [("", a) for a in advertencias]),
        ("Cómo auditar las cifras", [("", AUDITAR)]),
        ("Cómo se elaboró", [("", "Generado automáticamente por el pipeline del tablero (comando: uv run python -m pipeline bases), "
                                  f"versión del código {_version_codigo()}. Los datos descargados no se modifican: las columnas calculadas "
                                  "se definen en la hoja Diccionario y en la sección «Cómo se elaboró este tablero» de la página de inicio del tablero.")]),
        ("Cómo citar", [("", f"{SITIO}. Datos al {_corte_legible(corte)}. https://rodasluis.github.io/seguimiento-congreso/")]),
        ("Licencia", [("", LICENCIA)]),
    ]


# --------------------------------------------------------------------------- propuestas
def libro_propuestas(destino: Path) -> Libro:
    p = _silver("propuestas")
    a = _silver("autores")
    cong = _silver("congresistas")
    leyes = _silver("leyes")
    nombre_b = _nombres_bancada()
    corte = str(p["corte_id"].iloc[0])

    p = p.copy()
    p["camara_nombre"] = p["camara"].map(CAMARA)
    p["bancada"] = p["bancada_id"].map(nombre_b)
    p["en_total"] = ~p["es_remitida"].astype(bool)
    ley_de: dict[str, tuple] = {}
    for r in leyes.itertuples():
        for pid in r.propuesta_ids:
            ley_de[pid] = (r.numero_ley, r.fecha_publicacion, r.url_visor)
    p["numero_ley"] = p["propuesta_id"].map(lambda x: ley_de.get(x, (None,))[0])
    p["fecha_ley"] = p["propuesta_id"].map(lambda x: ley_de.get(x, (None, None))[1])
    p["url_ley"] = p["propuesta_id"].map(lambda x: ley_de.get(x, (None, None, None))[2])
    p = p.sort_values(["camara", "numero"], ascending=[True, False])

    cong = cong.copy()
    cong["camara_nombre"] = cong["camara"].map(CAMARA)
    cong["bancada"] = cong["bancada_actual_id"].map(nombre_b).fillna(cong["bancada_actual"])
    nombre_c = dict(zip(cong["congresista_id"], cong["nombre_canonico"]))
    a = a.merge(p[["propuesta_id", "etapa_nombre", "supero_comision", "camara_nombre"]], on="propuesta_id", how="left",
                suffixes=("", "_p"))
    a["congresista"] = a["congresista_id"].map(nombre_c)
    a = a.sort_values(["propuesta_id", "orden"])

    lb = Libro(destino, "Propuestas legislativas 2026-2031", corte, "Propuestas legislativas del Congreso bicameral")
    ws_leeme, ws_res, ws_banc, ws_cong = lb.hoja("Léeme"), lb.hoja("Resumen"), lb.hoja("Por bancada"), lb.hoja("Por congresista")

    # Hojas de datos
    ws = lb.hoja("Propuestas")
    tp = lb.tabla(ws, p, [
        Col("propuesta_id", "Código", "codigo", "Número de la propuesta con su periodo y cámara (-CD Diputados, -S Senado, -CR Congreso)."),
        Col("camara_nombre", "Cámara", definicion="Cámara en cuyo listado figura la propuesta.", ancho=26),
        Col("numero", "Número", "entero", "Número correlativo de la propuesta en su cámara."),
        Col("fecha_presentacion", "Fecha de presentación", "fecha", "Fecha de presentación registrada en SPLEY."),
        Col("tipo", "Tipo", definicion="Resolución legislativa si el título lo dice; Cuenta General de la República si el título empieza así; el resto, ley.", ancho=22),
        Col("titulo", "Título", "largo", "Título de la propuesta tal como figura en SPLEY."),
        Col("estado_spley", "Estado en SPLEY", definicion="Último estado procesal registrado en SPLEY al corte.", ancho=30),
        Col("etapa_nombre", "Etapa", definicion="Agrupación del estado en seis etapas (catálogo estados_propuesta.csv): 1 Presentado; 2 En comisión; 3 Con dictamen o en Pleno; 4 Aprobado por la cámara; 5 Publicada en El Peruano; 6 Archivado o retirado.", ancho=24),
        Col("supero_comision", "Superó la comisión", "sino", "Sí si hoy está en la etapa 3, 4 o 5."),
        Col("aprobada_por_camara", "Aprobada por la cámara", "sino", "Sí si hoy está en la etapa 4 o 5."),
        Col("proponente", "Proponente", definicion="Campo Proponente del listado de SPLEY.", ancho=28),
        Col("tipo_proponente", "Tipo de proponente", definicion="Parlamentario, Poder Ejecutivo, Otras instituciones o Remitida por Diputados (catálogo proponentes.csv).", ancho=22),
        Col("es_remitida", "Remitida por Diputados", "sino", "Sí si es una propuesta aprobada por Diputados que ingresó al Senado con un nuevo número."),
        Col("en_total", "Cuenta en el Congreso total", "sino", "Sí salvo las remitidas por Diputados: evita contar dos veces la misma propuesta (-CD y -S)."),
        Col("bancada_listado", "Grupo parlamentario (SPLEY)", definicion="Campo Grupo Parlamentario del listado, tal como llega.", ancho=26),
        Col("bancada", "Bancada", definicion="Grupo parlamentario normalizado con el catálogo bancadas.csv. Vacío si no es de parlamentarios.", ancho=24),
        Col("n_autores", "Número de autores", "entero", "Congresistas registrados como autores (cualquier rol)."),
        Col("autor_principal", "Autor principal", definicion="Congresista con el rol \"Autor principal\" en SPLEY.", ancho=30),
        Col("primer_firmante", "Primer firmante", definicion="Primer nombre de la lista de autores del listado.", ancho=30),
        Col("es_reingreso", "Reingreso (ANTES PL)", "sino", "Sí si el título indica \"ANTES PL …\": proyecto del Congreso 2021-2026 actualizado por acuerdo de la Junta de Portavoces."),
        Col("pl_anterior", "Proyecto anterior", definicion="Número del proyecto 2021-2026 que se reingresa, si el título lo indica.", ancho=16),
        Col("n_acumulados", "Propuestas acumuladas", "entero", "Número de otras propuestas acumuladas a esta según SPLEY."),
        Col("fecha_primer_dictamen", "Fecha del primer dictamen", "fecha", "Fecha del primer dictamen registrado en SPLEY."),
        Col("fecha_aprobacion_autografa", "Fecha de aprobación de la autógrafa", "fecha", "Fecha de aprobación de la autógrafa registrada en SPLEY."),
        Col("numero_ley", "Ley publicada (número)", definicion="Número de ley del Archivo Digital de la Legislación (ADLP) cuyo expediente enlaza esta propuesta.", ancho=14),
        Col("fecha_ley", "Fecha de publicación de la ley", "fecha", "Fecha de publicación en El Peruano según el ADLP."),
        Col("url_expediente", "Expediente", "url", "Enlace al expediente en SPLEY.", texto_url="Ver expediente"),
        Col("url_ley", "Ley en el ADLP", "url", "Enlace a la ley en el ADLP.", texto_url="Ver ley"),
    ], nombre="tPropuestas", congelar=2)

    ws = lb.hoja("Autores")
    ta = lb.tabla(ws, a, [
        Col("propuesta_id", "Código", "codigo", "Propuesta (ver hoja Propuestas)."),
        Col("camara_nombre", "Cámara", definicion="Cámara de la propuesta.", ancho=26),
        Col("orden", "Orden", "entero", "Posición del nombre en la lista de autores."),
        Col("nombre_listado", "Nombre en el listado", definicion="Nombre tal como figura en SPLEY.", ancho=32),
        Col("congresista", "Congresista", definicion="Nombre normalizado del padrón del portal de mociones (vacío si no se pudo identificar).", ancho=32),
        Col("congresista_id", "ID del congresista", "entero", "Identificador del congresista en los portales del Congreso."),
        Col("es_autor_principal", "Autor principal", "sino", "Sí si SPLEY le asigna el rol \"Autor principal\"."),
        Col("es_primer_firmante", "Primer firmante", "sino", "Sí si es el primer nombre de la lista."),
        Col("etapa_nombre", "Etapa de la propuesta", definicion="Etapa actual de la propuesta.", ancho=24),
        Col("supero_comision", "Superó la comisión", "sino", "Sí si la propuesta está en la etapa 3, 4 o 5."),
    ], nombre="tAutores")

    ws = lb.hoja("Leyes")
    lyes = leyes.sort_values("numero_ley").copy()
    lb.tabla(ws, lyes, [
        Col("numero_ley", "Número de ley", ancho=12, definicion="Número de la norma en el ADLP."),
        Col("tipo_norma", "Tipo de norma", definicion="Ley o resolución legislativa, según el ADLP.", ancho=16),
        Col("titulo", "Título", "largo", "Título de la norma en el ADLP."),
        Col("fecha_publicacion", "Fecha de publicación", "fecha", "Fecha de publicación en El Peruano."),
        Col("propuesta_ids", "Propuestas vinculadas", "lista", "Propuestas 2026-2031 que enlaza el expediente de la ley."),
        Col("propuesta_principal", "Propuesta principal", "codigo", "Primera propuesta enlazada."),
        Col("url_visor", "Ley en el ADLP", "url", "Enlace a la ley en el visor del ADLP.", texto_url="Ver ley"),
        Col("url_pdf", "Texto (PDF)", "url", "Texto de la norma en el ADLP.", texto_url="Ver PDF"),
    ], nombre="tLeyes", titulo="Leyes publicadas en el periodo",
        nota="Normas del Archivo Digital de la Legislación (ADLP) cuyo expediente enlaza una propuesta del periodo 2026-2031.")

    ws = lb.hoja("Congresistas")
    cong = cong.sort_values(["camara", "nombre_canonico"])
    tc = lb.tabla(ws, cong, [
        Col("congresista_id", "ID del congresista", "entero", "Identificador en los portales del Congreso."),
        Col("nombre_canonico", "Congresista", definicion="Nombre según el padrón del portal de mociones.", ancho=34),
        Col("camara_nombre", "Cámara", ancho=26, definicion="Cámara a la que pertenece."),
        Col("bancada", "Bancada actual", ancho=24, definicion="Bancada según el padrón del portal de mociones al corte."),
    ], nombre="tCongresistas")

    # Resumen
    ws = ws_res
    ws.set_column(0, 0, 58); ws.set_column(1, 2, 12); ws.set_column(3, 3, 80)
    ws.write(0, 0, "Propuestas legislativas del Congreso bicameral 2026-2031: resumen", lb.f["titulo"])
    ws.write(1, 0, f"Corte: {_corte_legible(corte)}. Fórmulas sobre la hoja Propuestas.", lb.f["nota"])
    fila = 3
    etapas = sorted(p["etapa_nombre"].dropna().unique())
    bloques = [("D", [("Cámara", CAMARA["D"])]), ("S", [("Cámara", CAMARA["S"])]), ("C", [("Cámara", CAMARA["C"])]),
               ("T", [("Cuenta en el Congreso total", "Sí")])]
    titulos = {"D": CAMARA["D"].upper(), "S": CAMARA["S"].upper(), "C": CAMARA["C"].upper(),
               "T": "CONGRESO TOTAL (DIPUTADOS + SENADO + SESIÓN CONJUNTA, SIN LAS REMITIDAS POR DIPUTADOS)"}
    for clave, base in bloques:
        fila = _seccion(lb, ws, fila, [titulos[clave], "Cantidad", "% del total", "Cómo se calcula"])
        total_fila = fila
        total = lb.conteo(ws, fila, 1, tp, base)
        ws.write(fila, 0, "Total de propuestas", lb.f["etiqueta"])
        ws.write(fila, 3, "Filas de la hoja Propuestas con " + " y ".join(f"{t} = {v}" for t, v in base), lb.f["texto"])
        fila += 1
        tipos = [("Parlamentario", "   De parlamentarios"), ("Poder Ejecutivo", "   Del Poder Ejecutivo"),
                 ("Otras instituciones", "   De otras instituciones")]
        if clave == "S":
            tipos.append(("Remitida por Diputados", "   Remitidas por la Cámara de Diputados"))
        for valor, etiqueta in tipos:
            n = lb.conteo(ws, fila, 1, tp, base + [("Tipo de proponente", valor)])
            lb.razon(ws, fila, 2, (fila, 1, n), (total_fila, 1, total))
            ws.write(fila, 0, etiqueta, lb.f["celda"])
            ws.write(fila, 3, f"Tipo de proponente = {valor}", lb.f["texto"])
            fila += 1
        n = lb.conteo(ws, fila, 1, tp, base + [("Reingreso (ANTES PL)", "Sí")])
        lb.razon(ws, fila, 2, (fila, 1, n), (total_fila, 1, total))
        ws.write(fila, 0, "   De ellas, reingresos del Congreso 2021-2026 (ANTES PL)", lb.f["celda"])
        ws.write(fila, 3, "Reingreso (ANTES PL) = Sí", lb.f["texto"])
        fila += 1
        primera_etapa, suma = fila, 0
        # Criterio único de publicadas: en el Congreso total cada norma publicada cuenta una vez en la
        # etapa 5, también la que el Senado recibió de Diputados; su registro de origen se descuenta de la 4.
        etapa5 = next((x for x in etapas if x.startswith("5")), None)
        for e in etapas:
            if clave == "T" and etapa5 and e.startswith("4"):
                n = lb.conteo_menos(ws, fila, 1, tp, base + [("Etapa", e)], [("Remitida por Diputados", "Sí"), ("Etapa", etapa5)])
                como = (f"Etapa = {e} entre las que cuentan en el Congreso total, menos las normas publicadas que el Senado recibió "
                        f"de Diputados (Remitida por Diputados = Sí y Etapa = {etapa5}), que se cuentan en la etapa 5.")
            elif clave == "T" and e == etapa5:
                n = lb.conteo(ws, fila, 1, tp, [("Etapa", e)])
                como = f"Etapa = {e} en toda la hoja (los tres registros): cada norma publicada cuenta una sola vez."
            else:
                n = lb.conteo(ws, fila, 1, tp, base + [("Etapa", e)])
                como = f"Etapa = {e}"
            lb.razon(ws, fila, 2, (fila, 1, n), (total_fila, 1, total))
            ws.write(fila, 0, f"Etapa {e}", lb.f["celda"])
            ws.write(fila, 3, como, lb.f["texto"])
            suma += n
            fila += 1
        lb.suma(ws, fila, 1, (primera_etapa, 1), (fila - 1, 1), suma, fmt="total")
        ws.write(fila, 0, "Suma de control (debe igualar el total)", lb.f["etiqueta"])
        fila += 1
        for col, etiqueta, nota in [("Superó la comisión", "Superaron la comisión (etapas 3, 4 y 5)", "No incluye archivadas o retiradas aunque hayan tenido dictamen."),
                                    ("Aprobada por la cámara", "Aprobadas por la cámara (etapas 4 y 5)", "")]:
            n = lb.conteo(ws, fila, 1, tp, base + [(col, "Sí")])
            lb.razon(ws, fila, 2, (fila, 1, n), (total_fila, 1, total))
            ws.write(fila, 0, etiqueta, lb.f["etiqueta"])
            ws.write(fila, 3, f"{col} = Sí. {nota}".strip(), lb.f["texto"])
            fila += 1
        fila += 1
    fila = _seccion(lb, ws, fila, ["NORMAS PUBLICADAS EN EL PERUANO (los tres registros; cada norma una vez)", "Cantidad", "", "Cómo se calcula"])
    for t in sorted(p["tipo"].dropna().unique()):
        lb.conteo(ws, fila, 1, tp, [("Etapa", "5. Publicada en El Peruano"), ("Tipo", t)])
        ws.write(fila, 0, f"   {t}", lb.f["celda"])
        ws.write(fila, 3, f"Etapa = 5. Publicada en El Peruano y Tipo = {t}, en toda la hoja. La norma que el Senado recibió de Diputados figura como publicada solo en el registro del Senado.", lb.f["texto"])
        fila += 1
    ws.write(fila, 0, "   Leyes publicadas según el ADLP", lb.f["celda"])
    ws.write_number(fila, 1, int((leyes["tipo_norma"] == "Ley").sum()), lb.f["entero"])
    ws.write(fila, 3, "Filas de la hoja Leyes con Tipo de norma = Ley (las leyes del comparativo D1; sin resoluciones legislativas).", lb.f["texto"])

    # Por bancada
    ws = ws_banc
    ws.write(0, 0, "Propuestas por bancada y etapa", lb.f["titulo"])
    ws.write(1, 0, "Bancada de la propuesta (campo Grupo Parlamentario, normalizado). Solo propuestas de parlamentarios. "
                   "Integrantes: congresistas de la bancada en el padrón al corte. Orden: el del catálogo de bancadas, no por volumen.", lb.f["nota"])
    encab = ["Cámara", "Bancada", "Integrantes actuales", "Presentadas"] + [f"Etapa {e}" for e in etapas] + ["Superaron la comisión", "% que superó la comisión"]
    for j, t in enumerate(encab):
        ws.write(3, j, t, lb.f["seccion"])
    ws.set_column(0, 0, 24); ws.set_column(1, 1, 26); ws.set_column(2, len(encab) - 1, 13)
    ws.set_row(3, 42)
    fila = 4
    orden = _orden_bancadas()
    for c in ("D", "S"):
        presentes = set(p.loc[(p["camara"] == c), "bancada"].dropna())
        for bnom in [b for b in orden if b in presentes]:
            base = [("Cámara", CAMARA[c]), ("Bancada", bnom)]
            ws.write(fila, 0, CAMARA[c], lb.f["celda"]); ws.write(fila, 1, bnom, lb.f["celda"])
            lb.conteo(ws, fila, 2, tc, [("Cámara", CAMARA[c]), ("Bancada actual", bnom)])
            pres = lb.conteo(ws, fila, 3, tp, base)
            for k, e in enumerate(etapas):
                lb.conteo(ws, fila, 4 + k, tp, base + [("Etapa", e)])
            sup = lb.conteo(ws, fila, 4 + len(etapas), tp, base + [("Superó la comisión", "Sí")])
            lb.razon(ws, fila, 5 + len(etapas), (fila, 4 + len(etapas), sup), (fila, 3, pres))
            fila += 1
    ws.freeze_panes(4, 2)

    # Por congresista
    ws = ws_cong
    ws.write(0, 0, "Propuestas por congresista", lb.f["titulo"])
    ws.write(1, 0, "Autor o coautor: cualquier rol en la lista de autores. Autor principal: rol \"Autor principal\" en SPLEY. "
                   "Orden alfabético: no es un ranking (el volumen no mide calidad).", lb.f["nota"])
    encab = (["ID", "Congresista", "Cámara", "Bancada actual", "Propuestas como autor o coautor", "Como autor principal"]
             + [f"Como autor principal: etapa {e}" for e in etapas] + ["Como autor principal: superaron la comisión"])
    for j, t in enumerate(encab):
        ws.write(3, j, t, lb.f["seccion"])
    ws.set_row(3, 54); ws.set_column(0, 0, 7); ws.set_column(1, 1, 34); ws.set_column(2, 2, 22); ws.set_column(3, 3, 22)
    ws.set_column(4, len(encab) - 1, 13)
    fila = 4
    for r in cong.itertuples():
        cid = int(r.congresista_id)
        ws.write_number(fila, 0, cid, lb.f["entero"]); ws.write(fila, 1, r.nombre_canonico, lb.f["celda"])
        ws.write(fila, 2, r.camara_nombre, lb.f["celda"]); ws.write(fila, 3, r.bancada or "", lb.f["celda"])
        lb.conteo(ws, fila, 4, ta, [("ID del congresista", cid)])
        lb.conteo(ws, fila, 5, ta, [("ID del congresista", cid), ("Autor principal", "Sí")])
        for k, e in enumerate(etapas):
            lb.conteo(ws, fila, 6 + k, ta, [("ID del congresista", cid), ("Autor principal", "Sí"), ("Etapa de la propuesta", e)])
        lb.conteo(ws, fila, 6 + len(etapas), ta, [("ID del congresista", cid), ("Autor principal", "Sí"), ("Superó la comisión", "Sí")])
        fila += 1
    ws.autofilter(3, 0, fila - 1, len(encab) - 1)
    ws.freeze_panes(4, 2)

    # Estados (catálogo con su etapa)
    ws = lb.hoja("Estados")
    est = pd.read_csv(config.CATALOGOS / "estados_propuesta.csv", dtype=str, keep_default_na=False)
    est = est[est["periodo"] == str(config.PERIODO_ACTUAL)]
    nombre_etapa = dict(zip(p["etapa"].astype(str), p["etapa_nombre"]))
    est["etapa_nombre"] = est["etapa"].map(nombre_etapa).fillna(est["etapa"])
    lb.tabla(ws, est, [Col("estado_portal", "Estado en SPLEY", ancho=60, definicion="Estado procesal tal como lo escribe SPLEY."),
                       Col("etapa_nombre", "Etapa", ancho=26, definicion="Etapa del tablero a la que se asigna."),
                       Col("nota", "Nota", "largo", "Aclaración del catálogo.")],
             nombre="tEstados", titulo="Estados de SPLEY y su etapa",
             nota="Catálogo versionado pipeline/catalogos/estados_propuesta.csv. Un estado nuevo que no esté aquí detiene el pipeline.")

    lb.leeme(ws_leeme, "Propuestas legislativas del Congreso bicameral 2026-2031", _comun(
        corte,
        fuentes=[(f"SPLEY", f"{FUENTE_SPLEY}.", URL_SPLEY),
                 ("Leyes", "Archivo Digital de la Legislación del Perú (ADLP), Congreso de la República.", URL_ADLP)],
        hojas=[("Resumen", "Totales por cámara y para el Congreso total: tipo de proponente, reingresos, etapa, superaron la comisión."),
               ("Por bancada", "Propuestas de parlamentarios por bancada y etapa."),
               ("Por congresista", "Propuestas como autor o coautor y como autor principal, por etapa."),
               ("Propuestas", "Una fila por propuesta, con su estado, etapa, autores, fechas y enlaces."),
               ("Autores", "Una fila por propuesta y autor (formato largo, para filtrar o cruzar)."),
               ("Leyes", "Leyes y resoluciones legislativas publicadas que enlazan una propuesta del periodo."),
               ("Congresistas", "Padrón de congresistas con su bancada actual."),
               ("Estados", "Catálogo de estados de SPLEY y la etapa que les asigna el tablero."),
               ("Diccionario", "Definición de cada columna.")],
        advertencias=["Una propuesta aprobada por Diputados que pasa al Senado aparece en los dos listados con números distintos (-CD y -S). "
                      "Para el Congreso total se excluyen las \"Remitidas por Diputados\" (columna Cuenta en el Congreso total).",
                      "Publicadas: cada norma cuenta una vez, en el registro donde concluyó su trámite. En el resumen del Congreso total, la etapa 5 "
                      "incluye las que el Senado recibió de Diputados y por cada una se descuenta una propuesta de la etapa 4 (su registro de origen).",
                      "El estado es el del corte; puede cambiar al día siguiente.",
                      "Para citar una ley concreta, verifica su número en El Peruano o en el ADLP (hoja Leyes)."]))
    return lb


# --------------------------------------------------------------------------- mociones
def _recorridos(seg: pd.DataFrame) -> dict[str, str]:
    s = seg.sort_values(["mocion_id", "orden"])
    out = {}
    for mid, g in s.groupby("mocion_id"):
        out[mid] = " → ".join(f"{f:%d/%m/%Y} {e.strip().capitalize() if isinstance(e, str) and e.strip() else '(sin estado)'}"
                              for f, e in zip(g["fecha"], g["estado_portal"]) if not pd.isna(f))
    return out


def libro_mociones(destino: Path) -> Libro:
    m = _silver("mociones").copy()
    seg = _silver("seguimientos").copy()
    fir = _silver("firmantes").copy()
    cong = _silver("congresistas").copy()
    nombre_b = _nombres_bancada()
    corte = str(m["corte_id"].iloc[0])
    b4 = {c["codigo"]: c for c in (_gold("B4_interpelaciones_censuras") or {}).get("datos", [])}
    b6 = {c["codigo"]: c for c in (_gold("B6_invitaciones") or {}).get("datos", [])}
    c1 = _gold("C1_votaciones") or {"datos": [], "pasadas_de_lista": []}
    vm = (_gold("votaciones_mocion") or {}).get("datos", {})

    m["camara_nombre"] = m["camara"].map(CAMARA)
    m["bancada"] = m["bancada_id"].map(nombre_b)
    m["no_saludo"] = ~m["es_saludo"].astype(bool)
    m = m.sort_values(["camara", "numero"], ascending=[True, False])
    codigo_de = dict(zip(m["mocion_id"], m["codigo"]))
    cat_de = dict(zip(m["mocion_id"], m["categoria"]))
    saludo_de = dict(zip(m["mocion_id"], m["es_saludo"]))
    nombre_c = dict(zip(cong["congresista_id"], cong["nombre_canonico"]))

    fir["codigo"] = fir["mocion_id"].map(codigo_de)
    fir["camara_nombre"] = fir["camara"].map(CAMARA)
    fir["categoria"] = fir["mocion_id"].map(cat_de)
    fir["es_saludo"] = fir["mocion_id"].map(saludo_de)
    fir["congresista"] = fir["congresista_id"].map(nombre_c)
    fir["bancada"] = fir["bancada_id"].map(nombre_b)
    fir = fir.sort_values(["camara", "numero", "orden"], ascending=[True, False, True])

    seg["codigo"] = seg["mocion_id"].map(codigo_de)
    seg["camara_nombre"] = seg["camara"].map(CAMARA)
    seg = seg.sort_values(["camara", "numero", "orden"], ascending=[True, False, True])

    lb = Libro(destino, "Mociones 2026-2031", corte, "Mociones del Congreso bicameral")
    ws_leeme, ws_res, ws_cp, ws_banc, ws_cong = (lb.hoja("Léeme"), lb.hoja("Resumen"), lb.hoja("Control político"),
                                                lb.hoja("Por bancada"), lb.hoja("Por congresista"))

    ws = lb.hoja("Mociones")
    tm = lb.tabla(ws, m, [
        Col("codigo", "Código", "codigo", "Número de la moción con su periodo y cámara (-CD Diputados, -S Senado)."),
        Col("camara_nombre", "Cámara", ancho=24, definicion="Cámara en la que se presentó."),
        Col("numero", "Número", "entero", "Número correlativo en su cámara."),
        Col("fecha_presentacion", "Fecha de presentación", "fecha", "Fecha del movimiento de presentación."),
        Col("tipo_portal", "Tipo en el portal", ancho=34, definicion="Tipo de moción tal como lo registra el portal."),
        Col("categoria", "Categoría", ancho=28, definicion="Agrupación del tipo (catálogo tipos_mocion.csv)."),
        Col("es_saludo", "Es saludo", "sino", "Sí si la categoría es Saludo."),
        Col("estado_portal", "Estado actual", ancho=34, definicion="Estado del movimiento más reciente."),
        Col("etapa", "Etapa", ancho=12, definicion="Agrupación del estado (catálogo estados_mocion.csv): Presentada, Leída, Tramitada, En agenda, Aprobada, Archivada, Retirada."),
        Col("bancada_portal", "Grupo parlamentario (portal)", ancho=24, definicion="Grupo parlamentario que el portal asigna a la moción."),
        Col("bancada", "Bancada", ancho=24, definicion="Grupo parlamentario normalizado (catálogo bancadas.csv)."),
        Col("n_firmantes", "Firmantes", "entero", "Firmas vigentes (sin las retiradas)."),
        Col("n_retiros_firma", "Retiros de firma", "entero", "Firmas retiradas."),
        Col("sumilla", "Sumilla", "largo", "Resumen de la moción según el portal."),
        Col("n_seguimientos", "Movimientos registrados", "entero", "Número de movimientos (seguimientos) de la moción."),
        Col("fecha_primera_accion", "Fecha de la primera acción", "fecha", "Primer movimiento posterior a la presentación con un estado distinto de \"Para ser vista por la Junta de Portavoces\"."),
        Col("dias_hasta_primera_accion", "Días hasta la primera acción", "entero", "Días entre la presentación y la primera acción."),
        Col("fecha_ultimo_movimiento", "Fecha del último movimiento", "fecha", "Fecha del movimiento más reciente."),
        Col("dias_sin_movimiento", "Días sin movimiento al corte", "entero", "Días entre el último movimiento y la fecha del corte."),
        Col("n_docs_anexos", "Archivos adjuntos", "entero", "Documentos anexos registrados."),
        Col("registro_unico", "Registro único", ancho=18, definicion="Números de registro único (campo observación del portal)."),
        Col("url_portal", "Registro", "url", "Enlace a la moción en el portal.", texto_url="Ver moción"),
    ], nombre="tMociones", congelar=2)

    ws = lb.hoja("Firmantes")
    tf = lb.tabla(ws, fir, [
        Col("codigo", "Código", "codigo", "Moción (ver hoja Mociones)."),
        Col("camara_nombre", "Cámara", ancho=24, definicion="Cámara de la moción."),
        Col("orden", "Orden", "entero", "Posición en la lista de firmantes."),
        Col("nombre_portal", "Nombre en el portal", ancho=32, definicion="Nombre tal como lo registra el portal."),
        Col("congresista", "Congresista", ancho=32, definicion="Nombre normalizado del padrón."),
        Col("congresista_id", "ID del congresista", "entero", "Identificador del congresista en el portal."),
        Col("bancada_firmante", "Bancada del firmante (portal)", ancho=24, definicion="Bancada del firmante según el portal."),
        Col("bancada", "Bancada", ancho=24, definicion="Bancada normalizada."),
        Col("es_primer_firmante", "Primer firmante", "sino", "Sí si es la primera firma."),
        Col("retiro_firma", "Retiró su firma", "sino", "Sí si figura en la lista de firmas retiradas."),
        Col("categoria", "Categoría de la moción", ancho=28, definicion="Categoría de la moción firmada."),
        Col("es_saludo", "Es saludo", "sino", "Sí si la moción es de saludo."),
    ], nombre="tFirmantes")

    ws = lb.hoja("Seguimientos")
    lb.tabla(ws, seg, [
        Col("codigo", "Código", "codigo", "Moción (ver hoja Mociones)."),
        Col("camara_nombre", "Cámara", ancho=24, definicion="Cámara de la moción."),
        Col("orden", "Orden", "entero", "Orden cronológico del movimiento dentro de la moción (1 = presentación)."),
        Col("fecha_hora", "Fecha y hora", "fechahora", "Fecha y hora del movimiento (hora de Lima)."),
        Col("estado_portal", "Estado", ancho=34, definicion="Estado registrado en el movimiento (vacío si el portal no lo trae)."),
        Col("etapa", "Etapa", ancho=12, definicion="Agrupación del estado."),
        Col("detalle", "Detalle", "largo", "Texto libre del movimiento."),
        Col("votos_favor", "Votos a favor", "entero", "Votos a favor leídos del texto del movimiento, si los trae."),
        Col("votos_contra", "Votos en contra", "entero", "Votos en contra leídos del texto del movimiento."),
        Col("abstenciones", "Abstenciones", "entero", "Abstenciones leídas del texto del movimiento."),
        Col("resultado_votacion", "Resultado de la votación", ancho=16, definicion="Resultado leído del texto del movimiento."),
        Col("n_adjuntos", "Adjuntos", "entero", "Archivos adjuntos al movimiento."),
    ], nombre="tSeguimientos")

    # Votaciones del Pleno (actas)
    filas_v = []
    for v in c1["datos"]:
        u = v.get("umbral") or {}
        otras = "; ".join(f"{x['requeridos']} sobre {x['lectura'].split(' (')[0].lower()} ({x['base_n']})"
                          for x in u.get("lecturas", []) if not x["adoptada"])
        filas_v.append({**v, "tipo": "Votación", "presentes": None, "regla": f"{u['regla']} ({u['norma']})" if u else None,
                        "votos_requeridos": u.get("requeridos"), "alcanza": u.get("alcanza"),
                        "resultado_portal": u.get("resultado_portal"), "coincide_portal": u.get("coherente"),
                        "otras_lecturas": otras or None, "quorum": None, "quorum_calculado": None})
    for pdl in c1["pasadas_de_lista"]:
        filas_v.append({**pdl, "tipo": "Asistencia", "tipo_asunto": "Pasada de lista", "asunto": None})
    votac = pd.DataFrame(filas_v)
    if not votac.empty:
        votac = votac.sort_values(["fecha", "hora"])
    ws = lb.hoja("Votaciones")
    lb.tabla(ws, votac, [
        Col("votacion_id", "Acta", ancho=16, definicion="Identificador de la página del acta (huella del PDF y página)."),
        Col("tipo", "Tipo", ancho=11, definicion="Votación o asistencia (pasada de lista)."),
        Col("fecha", "Fecha", "fecha", "Fecha de la votación según el acta."),
        Col("hora", "Hora", ancho=7, definicion="Hora según el acta."),
        Col("tipo_asunto", "Tipo de asunto", ancho=26, definicion="Admisión a debate, moción, texto sustitutorio, propuesta de la Mesa o pasada de lista."),
        Col("asunto", "Asunto", "largo", "Asunto impreso en el acta."),
        Col("mociones", "Mociones", "lista", "Mociones a cuyo seguimiento está adjunta el acta."),
        Col("a_favor", "A favor", "entero", "Votos a favor (conteo fila por fila del acta)."),
        Col("en_contra", "En contra", "entero", "Votos en contra."),
        Col("abstencion", "Abstención", "entero", "Abstenciones."),
        Col("sin_respuesta", "Sin respuesta", "entero", "Diputados presentes que no marcaron opción."),
        Col("presentes", "Presentes", "entero", "Presentes en la pasada de lista."),
        Col("ausentes", "Ausentes", "entero", "Ausentes."),
        Col("licencias", "Con licencia", "entero", "Diputados con licencia (todas las clases que registra el acta)."),
        Col("suspendidos", "Suspendidos", "entero", "Diputados suspendidos."),
        Col("habiles", "Diputados hábiles", "entero", "Número legal (130) menos licencias y suspendidos (Reglamento de la Cámara de Diputados, art. 64)."),
        Col("quorum", "Quórum según el acta", "entero", "Quórum impreso en el acta de asistencia."),
        Col("quorum_calculado", "Quórum calculado", "entero", "La mitad más uno de los hábiles (art. 64): coincide con el del acta."),
        Col("regla", "Regla de votación aplicable", "largo", "Regla de la Constitución o del Reglamento que fija una cifra para este tipo de votación."),
        Col("votos_requeridos", "Votos requeridos", "entero", "Cifra que exige la regla con los hábiles de esta acta."),
        Col("alcanza", "Alcanzó los votos requeridos", "sino", "Sí si los votos a favor igualan o superan los requeridos."),
        Col("resultado_portal", "Resultado según el portal", ancho=14,
            definicion="Admitida, no admitida, aprobada o no aprobada según los movimientos de la moción del mismo día; vacío si el portal no lo registra."),
        Col("coincide_portal", "La regla explica el resultado del portal", "sino",
            definicion="Sí si alcanzó los votos requeridos y el portal la registra como admitida o aprobada, o si no los alcanzó y la registra como no admitida o no aprobada."),
        Col("otras_lecturas", "Cifra con otras lecturas", "largo",
            "Solo cuando la norma no precisa la base del porcentaje: votos requeridos con otras bases (hábiles, presentes, votos emitidos o número legal)."),
        Col("url_pdf", "Acta (PDF)", "url", "Enlace al acta en el portal de mociones.", texto_url="Ver acta"),
    ], nombre="tVotaciones", titulo="Votaciones y pasadas de lista del Pleno con acta nominal",
        nota=f"{FUENTE_ACTAS}. Solo actas que cuadran con sus cuadros impresos. Votos individuales en la hoja Votos.")

    ws = lb.hoja("Votos")
    votos = _silver("votos") if (config.SILVER / "votos.parquet").exists() else pd.DataFrame()
    if not votos.empty:
        ok = {v["votacion_id"] for v in c1["datos"]} | {pdl["votacion_id"] for pdl in c1["pasadas_de_lista"]}
        votos = votos[votos["votacion_id"].isin(ok)].copy()
        cab = votac.set_index("votacion_id")[["fecha", "hora"]] if not votac.empty else None
        votos["fecha"] = votos["votacion_id"].map(cab["fecha"]) if cab is not None else None
        votos["hora"] = votos["votacion_id"].map(cab["hora"]) if cab is not None else None
        votos["congresista"] = votos["congresista_id"].map(nombre_c)
        votos = votos.sort_values(["fecha", "hora", "votacion_id", "congresista"])
    lb.tabla(ws, votos, [
        Col("votacion_id", "Acta", ancho=16, definicion="Acta (ver hoja Votaciones)."),
        Col("fecha", "Fecha", "fecha", "Fecha del acta."),
        Col("hora", "Hora", ancho=7, definicion="Hora del acta."),
        Col("tipo", "Tipo", ancho=11, definicion="Votación o asistencia."),
        Col("congresista", "Congresista", ancho=32, definicion="Nombre normalizado del padrón."),
        Col("congresista_id", "ID del congresista", "entero", "Identificador del congresista."),
        Col("nombre_acta", "Nombre en el acta", ancho=30, definicion="Nombre tal como se lee en el acta."),
        Col("bancada_acta", "Bancada en el acta", ancho=12, definicion="Abreviatura de la bancada impresa en el acta."),
        Col("codigo", "Código en el acta", ancho=10, definicion="SI, NO, ABST, SINRES, PRES, PRE, AUS, LO, LE, LP, etc."),
        Col("significado", "Voto o situación", ancho=24, definicion="Significado del código del acta."),
    ], nombre="tVotos")

    # Control político
    control = ["Interpelación o censura", "Censura a la Mesa Directiva", "Vacancia presidencial", "Invitación a ministros",
               "Comisión de investigación", "Comisión especial"]
    cp = m[m["categoria"].isin(control)].copy()
    rec = _recorridos(seg)
    cp["recorrido"] = cp["mocion_id"].map(rec)
    cp["resultado"] = cp["codigo"].map(lambda c: b4.get(c, {}).get("resultado")
                                       or ({True: "El ministro concurrió", False: "Sin concurrencia registrada"}.get(b6[c].get("concurrio")) if c in b6 else None))
    cp["firmas_minimas"] = cp["codigo"].map(lambda c: b4.get(c, {}).get("firmas_minimas"))

    def votacion_clave(cod: str) -> dict:
        vs = vm.get(cod, [])
        con_umbral = [v for v in vs if v.get("umbral")]
        return (con_umbral or vs or [{}])[-1]
    vc = {c: votacion_clave(c) for c in cp["codigo"]}
    cp["vot_fecha"] = cp["codigo"].map(lambda c: vc[c].get("fecha"))
    cp["vot_asunto"] = cp["codigo"].map(lambda c: vc[c].get("tipo_asunto"))
    cp["vot_favor"] = cp["codigo"].map(lambda c: vc[c].get("a_favor") if vc[c] else b4.get(c, {}).get("votos_favor"))
    cp["vot_contra"] = cp["codigo"].map(lambda c: vc[c].get("en_contra") if vc[c] else b4.get(c, {}).get("votos_contra"))
    cp["vot_abst"] = cp["codigo"].map(lambda c: vc[c].get("abstencion") if vc[c] else b4.get(c, {}).get("abstenciones"))
    cp["habiles"] = cp["codigo"].map(lambda c: vc[c].get("habiles"))
    cp["votos_requeridos"] = cp["codigo"].map(lambda c: (vc[c].get("umbral") or {}).get("requeridos"))
    cp["alcanza"] = cp["codigo"].map(lambda c: (vc[c].get("umbral") or {}).get("alcanza"))
    cp["orden_cat"] = cp["categoria"].map({c: i for i, c in enumerate(control)})
    cp = cp.sort_values(["orden_cat", "camara", "fecha_presentacion"])
    lb.tabla(ws_cp, cp, [
        Col("codigo", "Código", "codigo", "Moción (ver hoja Mociones)."),
        Col("camara_nombre", "Cámara", ancho=22, definicion="Cámara de la moción."),
        Col("categoria", "Categoría", ancho=26, definicion="Categoría de control político."),
        Col("fecha_presentacion", "Fecha de presentación", "fecha", "Fecha de presentación."),
        Col("estado_portal", "Estado actual", ancho=30, definicion="Estado del movimiento más reciente."),
        Col("resultado", "Resultado", ancho=34, definicion="Interpelaciones y censuras: resultado según los estados y textos del recorrido (indicador B4). Invitaciones: si el ministro concurrió (B6)."),
        Col("bancada", "Bancada", ancho=22, definicion="Bancada asignada por el portal."),
        Col("n_firmantes", "Firmantes", "entero", "Firmas vigentes."),
        Col("n_retiros_firma", "Retiros de firma", "entero", "Firmas retiradas."),
        Col("firmas_minimas", "Firmas mínimas para presentarla", "entero", "15 % del número legal (interpelación, censura a la Mesa) o 25 % (censura a ministros): Constitución arts. 131 y 132; Reglamento de la Cámara de Diputados arts. 100, 154 y 157."),
        Col("vot_fecha", "Fecha de la votación", "fecha", "Votación con acta nominal más relevante: la que tiene una regla de votos aplicable o, si no, la última."),
        Col("vot_asunto", "Asunto votado", ancho=24, definicion="Tipo de asunto de esa votación."),
        Col("vot_favor", "A favor", "entero", "Votos a favor (acta; si no hay acta, el texto del movimiento)."),
        Col("vot_contra", "En contra", "entero", "Votos en contra."),
        Col("vot_abst", "Abstenciones", "entero", "Abstenciones."),
        Col("habiles", "Diputados hábiles", "entero", "Hábiles según el acta de esa votación."),
        Col("votos_requeridos", "Votos requeridos", "entero", "Cifra que exige la norma con esos hábiles (ver hoja Umbrales)."),
        Col("alcanza", "Alcanzó los votos requeridos", "sino", "Sí si los votos a favor igualan o superan los requeridos."),
        Col("dias_sin_movimiento", "Días sin movimiento al corte", "entero", "Días desde el último movimiento."),
        Col("sumilla", "Sumilla", "largo", "Resumen de la moción."),
        Col("recorrido", "Recorrido (fecha y estado)", "largo", "Movimientos en orden cronológico."),
        Col("url_portal", "Registro", "url", "Enlace a la moción en el portal.", texto_url="Ver moción"),
    ], nombre="tControl", titulo="Mociones de control político",
        nota="Interpelación, censura, vacancia, invitación a ministros y comisiones de investigación o especiales, con su recorrido completo.",
        congelar=1)

    # Resumen
    ws = ws_res
    ws.set_column(0, 0, 52); ws.set_column(1, 6, 13)
    ws.write(0, 0, "Mociones del Congreso bicameral 2026-2031: resumen", lb.f["titulo"])
    ws.write(1, 0, f"Corte: {_corte_legible(corte)}. Fórmulas sobre la hoja Mociones.", lb.f["nota"])
    camaras = [("D", CAMARA["D"]), ("S", CAMARA["S"])]
    categorias = (m.groupby("categoria").size().sort_values(ascending=False).index.tolist())
    etapas_m = (pd.read_csv(config.CATALOGOS / "estados_mocion.csv", dtype=str).sort_values("etapa_orden")["etapa"]
                .drop_duplicates().tolist())

    def tabla_cruzada(fila: int, titulo: str, campo: str, valores: list[str], total_extra: tuple | None = None) -> int:
        fila = _seccion(lb, ws, fila, [titulo, "Diputados", "% Diputados", "Senado", "% Senado", "Total", "% Total"])
        tot_fila = fila + len(valores) + (1 if total_extra else 0)
        totales = {c: int((m["camara"] == c).sum()) for c, _ in camaras}
        tot_all = sum(totales.values())
        for v in valores:
            ws.write(fila, 0, v, lb.f["celda"])
            vals = []
            for k, (c, nombre) in enumerate(camaras):
                n = lb.conteo(ws, fila, 1 + 2 * k, tm, [("Cámara", nombre), (campo, v)])
                lb.razon(ws, fila, 2 + 2 * k, (fila, 1 + 2 * k, n), (tot_fila, 1 + 2 * k, totales[c]))
                vals.append(n)
            n = lb.conteo(ws, fila, 5, tm, [(campo, v)])
            lb.razon(ws, fila, 6, (fila, 5, n), (tot_fila, 5, tot_all))
            fila += 1
        if total_extra:
            etiqueta, crit = total_extra
            ws.write(fila, 0, etiqueta, lb.f["etiqueta"])
            for k, (c, nombre) in enumerate(camaras):
                n = lb.conteo(ws, fila, 1 + 2 * k, tm, [("Cámara", nombre), crit])
                lb.razon(ws, fila, 2 + 2 * k, (fila, 1 + 2 * k, n), (tot_fila, 1 + 2 * k, totales[c]))
            n = lb.conteo(ws, fila, 5, tm, [crit])
            lb.razon(ws, fila, 6, (fila, 5, n), (tot_fila, 5, tot_all))
            fila += 1
        ws.write(fila, 0, "Total", lb.f["etiqueta"])
        for k, (c, nombre) in enumerate(camaras):
            lb.conteo(ws, fila, 1 + 2 * k, tm, [("Cámara", nombre)], fmt="total")
        lb.sumar(ws, fila, 5, [(fila, 1), (fila, 3)], tot_all, fmt="total")
        return fila + 2

    fila = tabla_cruzada(3, "Categoría de moción", "Categoría", categorias, ("Mociones que no son de saludo", ("Es saludo", "No")))
    fila = tabla_cruzada(fila, "Etapa actual", "Etapa", [e for e in etapas_m if e in set(m["etapa"])])
    estados = m.groupby("estado_portal").size().sort_index().index.tolist()
    fila = tabla_cruzada(fila, "Estado actual en el portal", "Estado actual", estados)

    # Por bancada
    ws = ws_banc
    ws.write(0, 0, "Mociones por bancada y categoría", lb.f["titulo"])
    ws.write(1, 0, "Bancada que el portal asigna a la moción. Orden: el del catálogo de bancadas, no por volumen.", lb.f["nota"])
    encab = ["Cámara", "Bancada", "Total"] + categorias + ["% de saludos", "Mociones que no son de saludo"]
    for j, t in enumerate(encab):
        ws.write(3, j, t, lb.f["seccion"])
    ws.set_row(3, 54); ws.set_column(0, 0, 24); ws.set_column(1, 1, 26); ws.set_column(2, len(encab) - 1, 14)
    fila = 4
    orden = _orden_bancadas()
    for c, nombre in camaras:
        presentes = set(m.loc[m["camara"] == c, "bancada"].dropna())
        for bnom in [b for b in orden if b in presentes]:
            base = [("Cámara", nombre), ("Bancada", bnom)]
            ws.write(fila, 0, nombre, lb.f["celda"]); ws.write(fila, 1, bnom, lb.f["celda"])
            tot = lb.conteo(ws, fila, 2, tm, base)
            sal = 0
            for k, cat in enumerate(categorias):
                n = lb.conteo(ws, fila, 3 + k, tm, base + [("Categoría", cat)])
                if cat == "Saludo":
                    sal, col_sal = n, 3 + k
            lb.razon(ws, fila, 3 + len(categorias), (fila, col_sal, sal), (fila, 2, tot))
            lb.conteo(ws, fila, 4 + len(categorias), tm, base + [("Es saludo", "No")])
            fila += 1
    ws.freeze_panes(4, 2)

    # Por congresista
    ws = ws_cong
    ws.write(0, 0, "Firmas de mociones por congresista", lb.f["titulo"])
    ws.write(1, 0, "Firmas vigentes (sin las retiradas). Orden alfabético por cámara: no es un ranking.", lb.f["nota"])
    encab = ["ID", "Congresista", "Cámara", "Bancada actual", "Firmas en total", "Firmas en mociones que no son de saludo"] + categorias
    for j, t in enumerate(encab):
        ws.write(3, j, t, lb.f["seccion"])
    ws.set_row(3, 54); ws.set_column(0, 0, 7); ws.set_column(1, 1, 34); ws.set_column(2, 3, 22); ws.set_column(4, len(encab) - 1, 13)
    fila = 4
    cong["camara_nombre"] = cong["camara"].map(CAMARA)
    cong["bancada"] = cong["bancada_actual_id"].map(nombre_b).fillna(cong["bancada_actual"])
    for r in cong.sort_values(["camara", "nombre_canonico"]).itertuples():
        cid = int(r.congresista_id)
        ws.write_number(fila, 0, cid, lb.f["entero"]); ws.write(fila, 1, r.nombre_canonico, lb.f["celda"])
        ws.write(fila, 2, r.camara_nombre, lb.f["celda"]); ws.write(fila, 3, r.bancada or "", lb.f["celda"])
        base = [("ID del congresista", cid), ("Retiró su firma", "No")]
        lb.conteo(ws, fila, 4, tf, base)
        lb.conteo(ws, fila, 5, tf, base + [("Es saludo", "No")])
        for k, cat in enumerate(categorias):
            lb.conteo(ws, fila, 6 + k, tf, base + [("Categoría de la moción", cat)])
        fila += 1
    ws.autofilter(3, 0, fila - 1, len(encab) - 1)
    ws.freeze_panes(4, 2)

    # Catálogos
    ws = lb.hoja("Categorías")
    tipos = pd.read_csv(config.CATALOGOS / "tipos_mocion.csv", dtype=str, keep_default_na=False)
    tipos = tipos[tipos["camara"].isin(["D", "S"])].copy()
    tipos["camara_nombre"] = tipos["camara"].map(CAMARA)
    lb.tabla(ws, tipos, [Col("camara_nombre", "Cámara", ancho=24, definicion="Cámara."),
                         Col("tipo_portal", "Tipo en el portal", ancho=60, definicion="Tipo de moción tal como lo escribe el portal."),
                         Col("categoria", "Categoría", ancho=34, definicion="Categoría del tablero."),
                         Col("nota", "Nota", "largo", "Aclaración del catálogo.")],
             nombre="tCategorias", titulo="Tipos de moción y su categoría",
             nota="Catálogo versionado pipeline/catalogos/tipos_mocion.csv.")
    ws = lb.hoja("Estados")
    em = pd.read_csv(config.CATALOGOS / "estados_mocion.csv", dtype=str, keep_default_na=False)
    lb.tabla(ws, em, [Col("estado_portal", "Estado en el portal", ancho=60, definicion="Estado tal como lo escribe el portal."),
                      Col("etapa", "Etapa", ancho=14, definicion="Etapa del tablero."),
                      Col("nota", "Nota", "largo", "Aclaración del catálogo.")],
             nombre="tEstadosMocion", titulo="Estados de las mociones y su etapa",
             nota="Catálogo versionado pipeline/catalogos/estados_mocion.csv (los nombres varían entre cámaras).")
    ws = lb.hoja("Umbrales")
    contraste = (c1.get("resumen") or {}).get("contraste_umbrales", {})

    def _comprobacion(u: dict) -> str:
        if u["momento"] in ("Presentación", "Sesión"):
            return "No aplica"
        c = contraste.get(u["clave"])
        if not c:
            return "Sin votaciones con acta al corte"
        if not c["con_resultado"]:
            return f"{c['votaciones']} con acta, sin resultado en el portal"
        return f"{c['coherentes']} de {c['con_resultado']} coinciden con el resultado del portal"

    tabla_u = pd.DataFrame(umbrales.tabla())
    tabla_u["comprobacion"] = [_comprobacion(u) for u in tabla_u.to_dict("records")]
    lb.tabla(ws, tabla_u, [
        Col("caso", "Caso", ancho=30, definicion="Tipo de moción o de sesión."),
        Col("momento", "Momento", ancho=14, definicion="Presentación (firmas), admisión, aprobación o sesión (quórum)."),
        Col("regla", "Regla", "largo", "Texto de la norma, resumido sin cambiar su sentido."),
        Col("norma", "Norma", ancho=48, definicion="Artículo de la Constitución o del Reglamento de la Cámara de Diputados."),
        Col("pagina_pdf", "Página del PDF", "entero", "Página del PDF del Reglamento (o de la Ley 31988) donde está el artículo."),
        Col("requeridos_con_todos", "Cifra con los 130 escaños hábiles", "entero", "Firmas o votos que resultan si todos los escaños están hábiles; vacío si la norma no permite calcular un número."),
        Col("interpretacion", "Lectura del tablero", "largo", "Cuando la norma no precisa la base del cálculo: qué lectura usa el tablero y por qué."),
        Col("comprobacion", "Comprobación con votaciones", ancho=34,
            definicion="Votaciones con acta en las que la regla explica el resultado que registra el portal de mociones (admitida o aprobada, o no)."),
        Col("url", "Documento", "url", "Reglamento de la Cámara de Diputados (edición oficial).", texto_url="Ver PDF"),
    ], nombre="tUmbrales", titulo="Firmas y votos que exige la norma (Cámara de Diputados)",
        nota="Constitución, arts. 131 y 132 (modificados por la Ley 31988), y Reglamento de la Cámara de Diputados, arts. 64, 100, 154, 157 y 161.")

    lb.leeme(ws_leeme, "Mociones del Congreso bicameral 2026-2031", _comun(
        corte,
        fuentes=[("Portal de mociones", f"{FUENTE_SMOCIONES}.", URL_SMOCIONES),
                 ("Actas del Pleno", f"{FUENTE_ACTAS}.", URL_SMOCIONES),
                 ("Reglamento", "Reglamento de la Cámara de Diputados (edición oficial del Congreso).", umbrales.catalogo()["url"].iloc[0])],
        hojas=[("Resumen", "Mociones por categoría, etapa y estado, por cámara."),
               ("Control político", "Interpelaciones, censuras, invitaciones a ministros y comisiones, con su recorrido, sus votos y los votos que exige la norma."),
               ("Por bancada", "Mociones por bancada y categoría."),
               ("Por congresista", "Firmas vigentes por congresista y categoría."),
               ("Mociones", "Una fila por moción."),
               ("Firmantes", "Una fila por moción y firmante (incluye firmas retiradas)."),
               ("Seguimientos", "Una fila por movimiento de cada moción."),
               ("Votaciones", "Votaciones y pasadas de lista del Pleno con acta nominal."),
               ("Votos", "Una fila por acta y congresista."),
               ("Categorías / Estados / Umbrales", "Catálogos que usa el tablero."),
               ("Diccionario", "Definición de cada columna.")],
        advertencias=["Los seguimientos llegan del más reciente al más antiguo; aquí van en orden cronológico.",
                      "Las actas de votación son las que el portal adjunta a las mociones: no son todas las votaciones del Pleno.",
                      "Los votos y el resultado leídos del texto libre de los movimientos pueden faltar cuando el texto no sigue un formato fijo."]))
    return lb


# --------------------------------------------------------------------------- comparación
def libro_comparacion(destino: Path) -> Libro | None:
    d1 = _gold("D1_comparativo")
    if not d1 or not (config.SILVER / "propuestas_2021.parquet").exists():
        log.warning("Sin línea base 2021-2026: no se genera el libro de comparación")
        return None
    p21, m21, l21 = _silver("propuestas_2021"), _silver("mociones_2021"), _silver("leyes_2021")
    corte = d1["fecha_corte"] if "fecha_corte" in d1 else str(_silver("propuestas")["corte_id"].iloc[0])
    defs = INDICADORES["D1"]
    lb = Libro(destino, "Comparación con el Congreso 2021-2026", corte, "Comparación al mismo día del periodo")
    ws_leeme = lb.hoja("Léeme")
    dia = d1["portada"]["dia"]

    res = pd.DataFrame(d1["resumen"])
    res["definicion"] = res["medida"].map(defs["medidas"])
    res["fuente"] = res["medida"].map(lambda k: defs["fuentes_medida"].get(k, ["", ""])[0])
    ws = lb.hoja("Resumen")
    lb.tabla(ws, res, [
        Col("etiqueta", "Medida", ancho=36, definicion="Medida comparada."),
        Col("valor_2021", "2021-2026", "decimal", f"Valor del Congreso 2021-2026 al día {dia} de su periodo."),
        Col("valor_2026", "2026-2031", "decimal", f"Valor del Congreso 2026-2031 al día {dia} de su periodo."),
        Col("por_congresista_2021", "Por congresista 2021-2026", "decimal", "Valor dividido entre 130 escaños."),
        Col("por_congresista_2026", "Por congresista 2026-2031", "decimal", "Valor dividido entre 190 escaños (130 diputados y 60 senadores)."),
        Col("variacion", "Variación", "pct", "(2026-2031 − 2021-2026) / 2021-2026, para conteos."),
        Col("variacion_puntos", "Variación (puntos porcentuales)", "pct", "2026-2031 − 2021-2026, para tasas."),
        Col("definicion", "Definición", "largo", "Definición exacta de la medida."),
        Col("fuente", "Fuente", "largo", "Fuente oficial de la medida."),
    ], nombre="tResumen", titulo=f"Comparación al día {dia} del periodo ({d1['portada']['fecha_2026']} frente a {d1['portada']['fecha_2021']})",
        nota=defs["notas"][0])
    ws = lb.hoja("Serie diaria")
    serie = pd.DataFrame(d1["datos"])
    cols = [Col("dia", "Día del periodo", "entero", "Días desde la instalación (27 de julio)."),
            Col("fecha_2021", "Fecha en 2021-2026", "fecha", "Fecha equivalente del periodo 2021-2026."),
            Col("fecha_2026", "Fecha en 2026-2031", "fecha", "Fecha del periodo 2026-2031.")]
    for k, etiqueta in [("propuestas_presentadas", "Propuestas presentadas"), ("propuestas_superaron_comision", "Propuestas que superaron la comisión"),
                        ("tasa_superaron_comision", "Tasa que superó la comisión"), ("leyes_publicadas", "Leyes publicadas"),
                        ("mociones_presentadas", "Mociones presentadas"), ("mociones_saludo", "Mociones de saludo"),
                        ("proporcion_saludos", "Proporción de saludos"), ("interpelaciones_censuras", "Interpelaciones y censuras")]:
        tipo = "pct" if k.startswith(("tasa", "proporcion")) else "entero"
        for per in ("2021", "2026"):
            cols.append(Col(f"{k}_{per}", f"{etiqueta} {per}-{int(per) + 5}", tipo, f"Acumulado al día del periodo ({per}-{int(per) + 5})."))
    lb.tabla(ws, serie, cols, nombre="tSerie", congelar=1)
    ws = lb.hoja("Validación")
    lb.tabla(ws, pd.DataFrame(d1["validacion"]), [
        Col("documento", "Documento", ancho=40, definicion="Informe oficial del Área de Estadística del Congreso."),
        Col("pagina", "Página", "entero", "Página del informe."),
        Col("desde", "Desde", "fecha", "Inicio del periodo que informa."),
        Col("hasta", "Hasta", "fecha", "Fin del periodo que informa."),
        Col("medida", "Medida", ancho=26, definicion="Medida comparada."),
        Col("valor_oficial", "Cifra oficial", "entero", "Cifra del informe."),
        Col("valor_tablero", "Cifra del tablero", "entero", "Misma medida calculada con la línea base."),
        Col("diferencia", "Diferencia", "entero", "Tablero menos oficial."),
        Col("coincide", "Coincide", "sino", "Sí si la diferencia es cero."),
        Col("nota", "Explicación", "largo", "Explicación de la diferencia."),
        Col("url", "Documento oficial", "url", "Enlace al PDF del informe.", texto_url="Ver PDF"),
    ], nombre="tValidacion", titulo="Validación de la línea base contra los informes oficiales")
    ws = lb.hoja("Propuestas 2021-2026")
    lb.tabla(ws, p21.sort_values("numero", ascending=False), [
        Col("propuesta_id", "Código", "codigo", "Número de la propuesta 2021-2026."),
        Col("numero", "Número", "entero", "Número correlativo."),
        Col("periodo_anual", "Periodo anual", ancho=12, definicion="Periodo anual de sesiones."),
        Col("fecha_presentacion", "Fecha de presentación", "fecha", "Fecha de presentación."),
        Col("tipo", "Tipo", ancho=22, definicion="Ley, resolución legislativa o Cuenta General."),
        Col("titulo", "Título", "largo", "Título en SPLEY."),
        Col("estado_spley", "Estado en SPLEY (hoy)", ancho=30, definicion="Estado actual (el periodo ya terminó)."),
        Col("proponente", "Proponente", ancho=26, definicion="Campo Proponente."),
        Col("tipo_proponente", "Tipo de proponente", ancho=20, definicion="Parlamentario, Poder Ejecutivo u Otras instituciones."),
        Col("fecha_primer_dictamen", "Fecha del primer dictamen", "fecha", "Primer dictamen registrado."),
        Col("fecha_aprobacion_autografa", "Fecha de aprobación de la autógrafa", "fecha", "Aprobación de la autógrafa."),
        Col("numero_ley", "Ley publicada (número)", ancho=12, definicion="Ley del ADLP que enlaza la propuesta."),
        Col("fecha_publicacion", "Fecha de publicación de la ley", "fecha", "Publicación en El Peruano."),
        Col("url_expediente", "Expediente", "url", "Enlace al expediente.", texto_url="Ver expediente"),
    ], nombre="tPropuestas2021", titulo="Propuestas legislativas 2021-2026 del primer periodo anual",
        nota="Propuestas del periodo de sesiones 2021-2022 (perLegId 2021 en SPLEY). Las fechas de los hitos permiten reconstruir el estado a cualquier día del periodo.")
    ws = lb.hoja("Mociones 2021-2026")
    lb.tabla(ws, m21.sort_values("numero", ascending=False), [
        Col("codigo", "Código", "codigo", "Número de la moción 2021-2026."),
        Col("numero", "Número", "entero", "Número correlativo."),
        Col("periodo_anual", "Periodo anual", ancho=12, definicion="Periodo anual de sesiones."),
        Col("fecha_presentacion", "Fecha de presentación", "fecha", "Fecha de presentación."),
        Col("tipo_portal", "Tipo en el portal", ancho=34, definicion="Tipo de moción en el portal."),
        Col("categoria", "Categoría", ancho=28, definicion="Categoría del tablero (el tipo \"Pesar\" se cuenta como Saludo)."),
        Col("estado_portal", "Estado (hoy)", ancho=28, definicion="Estado actual."),
        Col("bancada_portal", "Grupo parlamentario (portal)", ancho=26, definicion="Grupo parlamentario que asigna el portal."),
        Col("n_autores", "Autores", "entero", "Número de autores."),
        Col("url_registro", "Registro", "url", "Enlace al registro.", texto_url="Ver moción"),
    ], nombre="tMociones2021", titulo="Mociones 2021-2026 del primer periodo anual")
    ws = lb.hoja("Leyes 2021-2026")
    lb.tabla(ws, l21.sort_values("numero_ley"), [
        Col("numero_ley", "Número de ley", ancho=12, definicion="Número en el ADLP."),
        Col("tipo_norma", "Tipo de norma", ancho=16, definicion="Ley o resolución legislativa."),
        Col("titulo", "Título", "largo", "Título."),
        Col("fecha_publicacion", "Fecha de publicación", "fecha", "Publicación en El Peruano."),
        Col("propuestas_2021", "Propuestas 2021-2026 vinculadas", "lista", "Propuestas del periodo que enlaza el expediente."),
        Col("enlaza_2021", "Enlaza una propuesta 2021-2026", "sino", "No: leyes de propuestas del Congreso anterior, publicadas en los primeros días del periodo."),
        Col("url_visor", "Ley en el ADLP", "url", "Enlace al ADLP.", texto_url="Ver ley"),
    ], nombre="tLeyes2021", titulo="Leyes publicadas en el primer periodo anual 2021-2026")

    lb.leeme(ws_leeme, "Comparación con el Congreso 2021-2026 al mismo día del periodo", _comun(
        str(_silver("propuestas")["corte_id"].iloc[0]),
        fuentes=[("SPLEY", f"{FUENTE_SPLEY}.", URL_SPLEY), ("Portal de mociones", f"{FUENTE_SMOCIONES}.", URL_SMOCIONES),
                 ("Leyes", "Archivo Digital de la Legislación del Perú (ADLP).", URL_ADLP),
                 ("Validación", "Informes Funcionamiento del Congreso y Resumen Estadístico Mensual (Área de Estadística del Congreso). Ver hoja Validación.", "")],
        hojas=[("Resumen", f"Las seis medidas al día {dia} de cada periodo."), ("Serie diaria", "Acumulado día por día del primer año de cada periodo."),
               ("Validación", "Cifras de la línea base frente a los informes oficiales."),
               ("Propuestas / Mociones / Leyes 2021-2026", "Registros del primer periodo anual 2021-2026 que usa la comparación."),
               ("Diccionario", "Definición de cada columna.")],
        advertencias=[defs["notas"][0], *defs["notas"][1:3]]))
    return lb


# --------------------------------------------------------------------------- todo
def todo(destino: Path = EXPORTES) -> dict:
    destino.mkdir(parents=True, exist_ok=True)
    resumen = {}
    for clave, fn in [("propuestas", libro_propuestas), ("mociones", libro_mociones), ("comparacion", libro_comparacion)]:
        ruta = destino / ARCHIVOS[clave]
        lb = fn(ruta)
        if lb is None:
            continue
        lb.cerrar()
        resumen[clave] = {"archivo": ruta.name, "kb": ruta.stat().st_size // 1024, "formulas": len(lb.formulas)}
        log.info("Excel %s: %s KB, %s fórmulas", ruta.name, ruta.stat().st_size // 1024, len(lb.formulas))
    return resumen
