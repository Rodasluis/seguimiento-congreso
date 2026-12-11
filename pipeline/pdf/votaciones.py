"""Fase 3: actas de votación y de asistencia del Pleno, leídas con OCR.

Fuente: los PDF que el portal de mociones adjunta a los seguimientos de las mociones
votadas en el Pleno (tipo de adjunto "Votación" o "Asistencia"). Son hojas escaneadas
con este formato fijo:

- Encabezado: cámara, presidente de la sesión, "Sesión del ...", "VOTACIÓN:" o
  "ASISTENCIA:" con fecha y hora, y en las votaciones el "Asunto".
- Cuerpo: tres columnas de filas "BANCADA  APELLIDOS, NOMBRES  CÓDIGO".
- Pie de las votaciones: cuadro "Resultado de" (totales por opción) y cuadro por
  grupo parlamentario (Sí, No, Abstención y Sin respuesta por bancada).

Cada acta se procesa así:
1. OCR de la página completa (Tesseract, español, 300 ppp) y agrupación de palabras en filas.
2. Las columnas se ubican por la posición de los códigos de bancada; en cada columna, el
   primer token es la bancada, el último bloque es el código de voto o de asistencia y lo
   del medio es el nombre (a veces cortado por el ancho de la columna).
3. Cada nombre se cruza con el padrón de la cámara (silver/congresistas) por similitud de
   texto, con asignación uno a uno.
4. Los cuadros del pie se vuelven a leer recortados a 400 ppp y sirven de control: los
   conteos por bancada y los totales leídos fila por fila deben coincidir con ellos.

Un mismo PDF se adjunta a varias mociones acumuladas: se identifica por su sha256 y se
procesa una sola vez. Las tablas resultantes son silver/votaciones.parquet (una fila por
acta y página) y silver/votos.parquet (una fila por congresista y acta).
"""
from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

import pandas as pd
import pymupdf

from .. import config
from ..http import Cliente, ErrorFuente, en_paralelo
from .markdown import _tessdata

log = logging.getLogger("pipeline.votaciones")

DIR_PDF = config.PDF_CACHE / "votaciones"
DPI = 300
DPI_CUADROS = 400
VERSION_LECTOR = 2

# Descripciones de adjunto que corresponden a actas del Pleno. S/130 trae un oficio de la
# "Caja de Protección y Asistencia Social" que el clasificador marca como "Asistencia".
_ES_ACTA = re.compile(r"VOTACI|ASISTENCIA[\s-]+(?:SESI|PLENO|Y\s+VOTACI)|ADMISI.N A DEBATE", re.I)

# Códigos del acta y su significado (leyenda impresa en las actas)
CODIGOS = {
    "SI": "A favor", "NO": "En contra", "ABST": "Abstención", "SINRES": "Sin respuesta",
    "PRE": "Presente", "AUS": "Ausente", "LO": "Licencia oficial", "LP": "Licencia personal",
    "LE": "Licencia por enfermedad", "LAP": "Licencia por asunto particular", "LV": "Licencia por viaje",
    "LVO": "Licencia por viaje oficial", "LSC": "Licencia por sesión de comisión",
    "LSGH": "Licencia sin goce de haber", "LMD": "Licencia por Mesa Directiva", "SUS": "Suspendido",
    "PRES": "Preside la sesión", "ILEGIBLE": "No legible",
}
LICENCIAS = {"LO", "LP", "LE", "LAP", "LV", "LVO", "LSC", "LSGH", "LMD"}
# Quién cuenta como presente en una votación: quien emite una opción o preside
EMITE_VOTO = {"SI", "NO", "ABST", "SINRES"}


def _sin_tildes(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _clave(s: str) -> str:
    s = _sin_tildes(s.upper())
    s = re.sub(r"[^A-Z, ]", "", s)
    return re.sub(r"\s+", " ", s).strip(" ,")


# ---------------------------------------------------------------------------------------
# Actas a procesar
# ---------------------------------------------------------------------------------------

def actas() -> pd.DataFrame:
    a = pd.read_parquet(config.SILVER / "adjuntos.parquet")
    m = pd.read_parquet(config.SILVER / "mociones.parquet")[["camara", "numero", "codigo"]]
    x = a[a["tipo_adjunto"].isin(["Votación", "Asistencia"])].copy()
    excluidas = x[~x["descripcion"].fillna("").str.contains(_ES_ACTA)]
    for r in excluidas.itertuples():
        log.info("Adjunto %s (%s/%s) no es un acta del Pleno: %s", r.adjunto_id, r.camara, r.numero, r.descripcion)
    x = x[x["descripcion"].fillna("").str.contains(_ES_ACTA)]
    x = x.merge(m, on=["camara", "numero"], how="left")
    x["pdf"] = x["adjunto_id"].map(lambda i: DIR_PDF / f"{int(i)}.pdf")
    return x.reset_index(drop=True)


def _descargar(cli: Cliente, fila: dict) -> bool:
    destino = fila["pdf"]
    if destino.exists():
        return False
    datos, tipo = cli.get_bytes(fila["url_pdf"])
    if not datos.startswith(b"%PDF"):
        raise ErrorFuente(f"adjunto {fila['adjunto_id']}: la respuesta no es un PDF ({tipo})")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(datos)
    tmp.replace(destino)
    return True


# ---------------------------------------------------------------------------------------
# OCR y lectura de la página
# ---------------------------------------------------------------------------------------

def _tiene_texto(page: pymupdf.Page) -> bool:
    return len(page.get_text().strip()) >= 500


def _palabras(page: pymupdf.Page, tess: str) -> list[tuple]:
    """Palabras de la página: de la capa de texto si el PDF es digital; si es un escaneo, OCR."""
    if _tiene_texto(page):
        return [w[:5] for w in page.get_text("words")]
    tp = page.get_textpage_ocr(language="spa", dpi=DPI, full=True, tessdata=tess)
    return [w[:5] for w in page.get_text("words", textpage=tp)]


def _ocr_recorte(page: pymupdf.Page, clip: pymupdf.Rect, tess: str) -> list[tuple]:
    """Palabras de una región: capa de texto si existe; si no, OCR del recorte a mayor resolución."""
    if _tiene_texto(page):
        return [(w[0] - clip.x0, w[1] - clip.y0, w[2] - clip.x0, w[3] - clip.y0, w[4])
                for w in page.get_text("words", clip=clip)]
    pix = page.get_pixmap(dpi=DPI_CUADROS, clip=clip, colorspace=pymupdf.csGRAY)
    tmp = pymupdf.open()
    pg = tmp.new_page(width=clip.width, height=clip.height)
    pg.insert_image(pg.rect, pixmap=pix)
    tp = pg.get_textpage_ocr(language="spa", dpi=DPI_CUADROS, full=True, tessdata=tess)
    return [w[:5] for w in pg.get_text("words", textpage=tp)]


def _filas(palabras: list[tuple], tolerancia: float = 4) -> list[list[tuple]]:
    """Agrupa palabras en filas por su centro vertical."""
    orden = sorted(palabras, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    filas: list[list[tuple]] = []
    actual: list[tuple] = []
    yref = None
    for w in orden:
        yc = (w[1] + w[3]) / 2
        if yref is None or abs(yc - yref) <= tolerancia:
            actual.append(w)
            yref = yc if yref is None else (yref + yc) / 2
        else:
            filas.append(sorted(actual, key=lambda v: v[0]))
            actual, yref = [w], yc
    if actual:
        filas.append(sorted(actual, key=lambda v: v[0]))
    return filas


def _texto(fila: list[tuple]) -> str:
    return " ".join(w[4] for w in fila)


_MESES = {m: i for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                      "septiembre", "octubre", "noviembre", "diciembre"], 1)}


def _encabezado(filas: list[list[tuple]]) -> dict:
    info: dict = {"tipo": None, "fecha": None, "hora": None, "asunto": None, "presidente": None, "sesion": None}
    asunto: list[str] = []
    leyendo_asunto = False
    for f in filas[:16]:
        t = _texto(f)
        tn = _sin_tildes(t.upper())
        if m := re.search(r"(VOTACION|ASISTENCIA)\s*:?.*?(\d{2}/\d{2}/\d{4}).*?(\d{1,2}:\d{2})\s*([AP]M)?", tn):
            info["tipo"] = "Votación" if m.group(1) == "VOTACION" else "Asistencia"
            d, mth, y = m.group(2).split("/")
            info["fecha"] = f"{y}-{mth}-{d}"
            h, mi = (int(v) for v in m.group(3).split(":"))
            if m.group(4) == "PM" and h < 12:
                h += 12
            info["hora"] = f"{h:02d}:{mi:02d}"
            leyendo_asunto = False
            continue
        if m := re.search(r"PRESIDENTE\s*:\s*(.+)$", tn):
            info["presidente"] = m.group(1).strip()
        if m := re.search(r"SESION DEL (\d{1,2}) DE (\w+) DE (\d{4})", tn):
            info["sesion"] = f"{m.group(3)}-{_MESES.get(m.group(2).lower(), 0):02d}-{int(m.group(1)):02d}"
        if tn.startswith("ASUNTO"):
            leyendo_asunto = True
            resto = t.split(":", 1)[1].strip() if ":" in t else ""
            if resto:
                asunto.append(resto)
            continue
        if leyendo_asunto:
            if len(f) >= 4 and _es_bancada_token(f[0][4]):
                break
            asunto.append(t)
    if asunto:
        info["asunto"] = re.sub(r"\s+", " ", " ".join(asunto)).strip()
    return info


_BANCADAS_ACTA: set[str] = set()


def _es_bancada_token(tok: str) -> bool:
    t = re.sub(r"[^A-Z]", "", _sin_tildes(tok.upper()))
    return t in _BANCADAS_ACTA


def _codigo(texto: str, es_asistencia: bool) -> str:
    """Normaliza el código leído ('NO ---', 'SI +++', y del OCR 'NO—', '1NO—', 'Si', '—Abst', '***')."""
    if "*" in texto and not re.search(r"[A-Za-z]", texto):
        return "PRES"
    t = re.sub(r"[^A-Za-z]", "", _sin_tildes(texto)).upper()
    if not t:
        return "ILEGIBLE"
    if t in CODIGOS and t not in ("PRES", "ILEGIBLE"):
        return t
    if t in ("LVY", "LVI"):
        return "LV"
    if t.startswith("SINR") or t == "SINRES":
        return "SINRES"
    if "ABS" in t:
        return "ABST"
    if "AUS" in t:
        return "AUS"
    if "PRE" in t or t in {"PR", "RE"}:
        return "PRE"
    if t in {"LO", "LE", "LP"}:
        return t
    if "NO" in t:
        return "NO"
    if t in {"SI", "S", "SL", "ST", "SIL"} or t.startswith("SI"):
        return "SI"
    return "ILEGIBLE"


def _anclas(filas: list[list[tuple]]) -> list[float]:
    """Posición x de inicio de cada columna: donde se repiten los códigos de bancada."""
    xs = Counter()
    for f in filas:
        for w in f:
            if _es_bancada_token(w[4]):
                xs[round(w[0] / 10) * 10] += 1
    if not xs:
        return []
    frecuentes = [x for x, n in xs.most_common() if n >= 8]
    anclas: list[float] = []
    for x in sorted(frecuentes):
        if not anclas or x - anclas[-1] > 60:
            anclas.append(x)
    return anclas


def _entradas(filas: list[list[tuple]], es_asistencia: bool) -> tuple[list[dict], float | None]:
    anclas = _anclas(filas)
    if len(anclas) < 2:
        return [], None
    # El código está a una distancia fija del inicio de la columna: se estima con los
    # tokens que parecen códigos.
    rel = Counter()
    for f in filas:
        for w in f:
            col = max((i for i, a in enumerate(anclas) if w[0] >= a - 12), default=None)
            if col is None:
                continue
            r = w[0] - anclas[col]
            if r > 60 and _codigo(w[4], es_asistencia) not in ("ILEGIBLE", "PRES"):
                rel[round(r / 4) * 4] += 1
    desp_codigo = rel.most_common(1)[0][0] if rel else 150

    def en_ancla(f: list[tuple]) -> int:
        return sum(1 for a in anclas for w in f if abs(w[0] - a) <= 12 and _es_bancada_token(w[4]))

    inicio = next((i for i, f in enumerate(filas) if en_ancla(f) >= 2), 0)
    entradas: list[dict] = []
    fin = None
    for nfila, f in enumerate(filas):
        t = _sin_tildes(_texto(f).upper())
        if nfila > inicio and (t.startswith("RESULTADO") or "GRUPO PARLAMENTARIO" in t):
            fin = min(w[1] for w in f)
            break
        if nfila < inicio:
            continue
        for col, a in enumerate(anclas):
            hasta = anclas[col + 1] - 12 if col + 1 < len(anclas) else 1e9
            celda = [w for w in f if a - 12 <= w[0] < hasta]
            if len(celda) < 2 or abs(celda[0][0] - a) > 12:
                continue
            bancada = re.sub(r"[^A-Z]", "", _sin_tildes(celda[0][4].upper()))
            nombre = [w[4] for w in celda[1:] if w[0] - a < desp_codigo - 14]
            codigo = [w[4] for w in celda[1:] if w[0] - a >= desp_codigo - 14]
            nombre_txt = " ".join(nombre)
            if "," not in nombre_txt and len(nombre) < 2:
                continue
            celda_codigo = (a + desp_codigo - 16, min(w[1] for w in celda) - 2,
                            hasta if hasta < 1e8 else a + desp_codigo + 60, max(w[3] for w in celda) + 2)
            entradas.append({
                "columna": col + 1, "fila": nfila, "y": round(f[0][1], 1), "celda_codigo": celda_codigo,
                "caja": [round(v, 1) for v in (a - 12, min(w[1] for w in celda) - 2, celda_codigo[2], max(w[3] for w in celda) + 2)],
                "bancada_acta": bancada, "nombre_acta": nombre_txt.strip(),
                "codigo_ocr": " ".join(codigo), "codigo": _codigo(" ".join(codigo), es_asistencia),
            })
    return entradas, fin


def _numeros(fila: list[tuple]) -> list[int]:
    """Números de los cuadros. En los escaneos el OCR lee el cero como 'o', '(o', '(1', '1)' o '(1)':
    un número con paréntesis no existe en las actas, así que esas lecturas valen 0."""
    out = []
    for w in fila:
        crudo = w[4].strip(".,;:")
        t = crudo.strip("()")
        if re.fullmatch(r"\d{1,3}", t) and crudo == t:
            out.append(int(t))
        elif re.fullmatch(r"[(]?[o01O][)]?", crudo) and ("(" in crudo or ")" in crudo or t.lower() == "o"):
            out.append(0)
    return out


_ETIQUETAS_RESUMEN = [
    ("A FAVOR", "SI"), ("EN CONTRA", "NO"), ("ABSTENCI", "ABST"), ("SIN RESPUESTA", "SINRES"),
    ("VIAJE OFICIAL", "LVO"), ("ASUNTO PARTICULAR", "LAP"), ("SESION DE COMISION", "LSC"),
    ("SIN GOCE", "LSGH"), ("MESA DIRECTIVA", "LMD"), ("ENFERMEDAD", "LE"), ("POR VIAJE", "LV"),
    ("LIC. OFICIAL", "LO"), ("LIC OFICIAL", "LO"), ("LIC. PERSONAL", "LP"), ("LIC PERSONAL", "LP"),
    ("SUSPENDIDO", "SUS"), ("PARA QUORUM", "QUORUM"), ("AUSENTE", "AUS"), ("PRESENTE", "PRE"),
]
# Columnas del cuadro por grupo parlamentario
_COLS_VOTACION = ["SI", "NO", "ABST", "SINRES"]
_COLS_ASISTENCIA = ["PRESENTES", "AUSENTES", "LICENCIA", "SUSPENDIDOS", "OTROS"]


def _cuadros(page: pymupdf.Page, y_inicio: float, anclas_x: float, tess: str, es_asis: bool) -> tuple[dict, dict]:
    """Lee el cuadro 'Resultado de' (izquierda) y el cuadro por grupo parlamentario (derecha)."""
    alto = 150
    izq = pymupdf.Rect(page.rect.x0 + 20, y_inicio - 4, anclas_x - 6, min(page.rect.y1, y_inicio + alto))
    der = pymupdf.Rect(anclas_x - 6, y_inicio - 4, page.rect.x1 - 10, min(page.rect.y1, y_inicio + alto))
    resumen: dict[str, int] = {}
    palabras = _ocr_recorte(page, izq, tess)
    corte_x = izq.width * 0.55
    numeros = [w for w in palabras if w[0] >= corte_x and _numeros([w])]
    etiquetas = [w for w in palabras if w[0] < corte_x]
    for f in _filas(etiquetas, tolerancia=3):
        t = _sin_tildes(_texto(f).upper())
        yc = sum((w[1] + w[3]) / 2 for w in f) / len(f)
        cerca = sorted(numeros, key=lambda w: abs((w[1] + w[3]) / 2 - yc))
        if not cerca or abs((cerca[0][1] + cerca[0][3]) / 2 - yc) > 5:
            continue
        for etiqueta, cod in _ETIQUETAS_RESUMEN:
            if _sin_tildes(etiqueta) in t:
                if cod not in resumen:
                    resumen[cod] = _numeros([cerca[0]])[0]
                break
    # Cuadro por grupo: cada número se asigna a la fila de bancada más cercana en vertical
    grupos: dict[str, dict[str, int]] = {}
    palabras = _ocr_recorte(page, der, tess)
    cols = _COLS_ASISTENCIA if es_asis else _COLS_VOTACION
    filas_b = []
    for w in palabras:
        b = re.sub(r"[^A-Z]", "", _sin_tildes(w[4].upper()))
        if w[0] <= der.width * 0.15 and b in _BANCADAS_ACTA:
            filas_b.append((b, (w[1] + w[3]) / 2))
    if filas_b:
        por_fila: dict[str, list[tuple]] = {b: [] for b, _ in filas_b}
        for n in palabras:
            if n[0] < der.width * 0.4 or not _numeros([n]):
                continue
            yc = (n[1] + n[3]) / 2
            b, yb = min(filas_b, key=lambda fb: abs(fb[1] - yc))
            if abs(yb - yc) <= 6:
                por_fila[b].append(n)
        for b, ns in por_fila.items():
            nums = [_numeros([n])[0] for n in sorted(ns, key=lambda n: n[0])]
            if len(nums) == len(cols):
                grupos[b] = dict(zip(cols, nums))
    return resumen, grupos


# ---------------------------------------------------------------------------------------
# Cruce con el padrón
# ---------------------------------------------------------------------------------------

def _cruzar(entradas: list[dict], padron: pd.DataFrame) -> None:
    """Asigna congresista_id a cada entrada (uno a uno, por mayor similitud)."""
    claves = [(int(r.congresista_id), r.nombre_clave, r.nombre_clave.split(",")[0]) for r in padron.itertuples()]
    pares = []
    for i, e in enumerate(entradas):
        k = _clave(e["nombre_acta"])
        ape = k.split(",")[0]
        for cid, clave, ape_p in claves:
            s_ape = SequenceMatcher(None, ape, ape_p).ratio()
            s_full = SequenceMatcher(None, k, clave[: len(k) + 2]).ratio()
            pares.append((0.6 * s_ape + 0.4 * s_full, i, cid))
    pares.sort(reverse=True)
    usados_e: set[int] = set()
    usados_c: set[int] = set()
    for s, i, cid in pares:
        if i in usados_e or cid in usados_c or s < 0.72:
            continue
        entradas[i]["congresista_id"] = cid
        entradas[i]["similitud"] = round(s, 3)
        usados_e.add(i)
        usados_c.add(cid)
    for i, e in enumerate(entradas):
        if i not in usados_e:
            e["congresista_id"] = None
            e["similitud"] = None


# ---------------------------------------------------------------------------------------
# Proceso
# ---------------------------------------------------------------------------------------

def _leer_pdf(ruta, padron: pd.DataFrame, bancadas: pd.DataFrame, tess: str) -> list[dict]:
    doc = pymupdf.open(ruta)
    paginas = []
    for n, page in enumerate(doc, 1):
        palabras = _palabras(page, tess)
        filas = _filas(palabras)
        info = _encabezado(filas)
        if info["tipo"] is None:
            log.warning("%s p%s: no se reconoce como acta de votación ni de asistencia", ruta.name, n)
            continue
        es_asis = info["tipo"] == "Asistencia"
        entradas, fin = _entradas(filas, es_asis)
        _cruzar(entradas, padron)
        abrev = dict(zip(bancadas["bancada_id"], bancadas["abreviatura"]))
        bancada_padron = {int(c): abrev.get(b, "") for c, b in zip(padron["congresista_id"], padron["bancada_actual_id"])}
        for e in entradas:
            e["bancada_ocr"] = e["bancada_acta"]
            if e["bancada_acta"] not in _BANCADAS_ACTA and e["congresista_id"] is not None:
                e["bancada_acta"] = bancada_padron.get(e["congresista_id"], e["bancada_acta"])
            e["releido"] = False
            if e["codigo"] == "ILEGIBLE" and not _tiene_texto(page):
                nuevo = _ocr_recorte(page, pymupdf.Rect(*e["celda_codigo"]), tess)
                cod = _codigo(" ".join(w[4] for w in nuevo), es_asis)
                if cod != "ILEGIBLE":
                    e["codigo"], e["codigo_ocr"], e["releido"] = cod, " ".join(w[4] for w in nuevo), True
        anclas = _anclas(filas)
        resumen, grupos = ({}, {})
        if fin is not None and len(anclas) >= 2:
            resumen, grupos = _cuadros(page, fin, anclas[1], tess, es_asis)
        # El presidente de la sesión aparece con *** (o un punto): se marca con PRES
        if info["presidente"]:
            ape_pres = _clave(info["presidente"]).split(",")[0]
            for e in entradas:
                if _clave(e["nombre_acta"]).split(",")[0] == ape_pres and e["codigo"] == "ILEGIBLE":
                    e["codigo"] = "PRES"
        paginas.append({"pagina": n, "info": info, "entradas": entradas, "resumen": resumen, "grupos": grupos,
                        "metodo": "texto" if _tiene_texto(page) else "ocr"})
    return paginas


def _control(pag: dict, bancada_de: dict[int, str]) -> dict:
    """Compara los conteos leídos fila por fila con los cuadros impresos del acta."""
    ent = pag["entradas"]
    es_asis = pag["info"]["tipo"] == "Asistencia"
    cont = Counter(e["codigo"] for e in ent)
    out: dict = {f"n_{k.lower()}": int(cont.get(k, 0)) for k in CODIGOS}
    out["n_registros"] = len(ent)
    out["n_identificados"] = sum(1 for e in ent if e["congresista_id"] is not None)
    for k, v in pag["resumen"].items():
        out[f"acta_{k.lower()}"] = v

    # Cómo cuenta el sistema del Pleno: quien preside figura como "Sin respuesta" en el
    # cuadro de la votación y como presente en el de asistencia.
    def grupo(codigo: str) -> str:
        if es_asis:
            return {"PRE": "PRESENTES", "PRES": "PRESENTES", "AUS": "AUSENTES", "SUS": "SUSPENDIDOS"}.get(
                codigo, "LICENCIA" if codigo in LICENCIAS else "OTROS")
        return "SINRES" if codigo == "PRES" else codigo

    # Cuadro "Resultado de": en la asistencia, el código tal cual (quien preside, presente);
    # en la votación, las opciones (quien preside, sin respuesta)
    cont_cuadro = Counter(("PRE" if e["codigo"] == "PRES" else e["codigo"]) if es_asis else grupo(e["codigo"])
                          for e in ent)
    difs = []
    suma_resumen = sum(v for k, v in pag["resumen"].items() if k != "QUORUM")
    resumen_valido = bool(pag["resumen"]) and suma_resumen == len(ent)
    out["suma_cuadro_resumen"] = suma_resumen if pag["resumen"] else None
    if resumen_valido:
        for k, v in pag["resumen"].items():
            if k != "QUORUM" and v != cont_cuadro.get(k, 0):
                difs.append(f"{k}: acta {v}, leído {cont_cuadro.get(k, 0)}")
    if pag["grupos"]:
        por_b = Counter((e["bancada_acta"], grupo(e["codigo"])) for e in ent)
        for b, vals in pag["grupos"].items():
            for k, v in vals.items():
                if por_b.get((b, k), 0) != v:
                    difs.append(f"{b} {k}: acta {v}, leído {por_b.get((b, k), 0)}")
    out["cuadro_resumen_leido"] = resumen_valido
    out["cuadro_grupos_leido"] = bool(pag["grupos"])
    out["diferencias"] = difs
    out["cuadra"] = (not difs) if (resumen_valido or pag["grupos"]) else None
    return out


def todo(corte: str, limite: int | None = None) -> dict:
    global _BANCADAS_ACTA
    tess = _tessdata()
    if tess is None:
        log.error("Tesseract no está instalado: no se pueden leer las actas (Fase 3).")
        return {"error": "sin Tesseract"}
    bancadas = pd.read_parquet(config.SILVER / "bancadas.parquet")
    _BANCADAS_ACTA = set(bancadas["abreviatura"].dropna()) - {"", "MULTI"}
    padron_total = pd.read_parquet(config.SILVER / "congresistas.parquet")

    x = actas()
    if limite:
        x = x.head(limite)

    # Incremental: un PDF ya leído con la misma versión del lector no se vuelve a leer ni a
    # descargar. Las lecturas previas viven en silver (rama `datos`), así que el PDF no hace
    # falta en la caché: la acción semanal puede perder su caché sin volver a bajar las actas.
    previas_v = previas_x = None
    if (config.SILVER / "votaciones.parquet").exists() and (config.SILVER / "votos.parquet").exists():
        previas_v = pd.read_parquet(config.SILVER / "votaciones.parquet")
        previas_x = pd.read_parquet(config.SILVER / "votos.parquet")
        if "version_lector" not in previas_v or "sha256_pdf" not in previas_v:
            previas_v = previas_x = None
    sha_leido: dict[int, str] = {}
    if previas_v is not None:
        for ids, sha, ver in zip(previas_v["adjunto_ids"], previas_v["sha256_pdf"], previas_v["version_lector"]):
            if ver == VERSION_LECTOR:
                sha_leido.update({int(i): sha for i in ids})
    por_bajar = [f for f in x.to_dict("records") if int(f["adjunto_id"]) not in sha_leido]
    with Cliente() as cli:
        nuevos = en_paralelo(lambda f: _descargar(cli, f), por_bajar)
    log.info("Actas: %s adjuntos, %s ya leídos, %s PDF descargados ahora", len(x), len(x) - len(por_bajar),
             sum(bool(n) for n in nuevos))

    x["sha256"] = [sha_leido.get(int(a)) or hashlib.sha256(p.read_bytes()).hexdigest()
                   for a, p in zip(x["adjunto_id"], x["pdf"])]
    abrev = dict(zip(bancadas["bancada_id"], bancadas["abreviatura"]))
    filas_v, filas_x = [], []
    reutilizadas = 0
    for sha, grupo in x.groupby("sha256", sort=False):
        g = grupo.sort_values("adjunto_id")
        r0 = g.iloc[0]
        if previas_v is not None:
            pv = previas_v[(previas_v["sha256_pdf"] == sha) & (previas_v["version_lector"] == VERSION_LECTOR)]
            if not pv.empty:
                pv = pv.copy()
                pv["mociones"] = [sorted(set(g["codigo"].dropna()))] * len(pv)
                pv["adjunto_ids"] = [[int(v) for v in g["adjunto_id"]]] * len(pv)
                filas_v.extend(pv.to_dict("records"))
                filas_x.extend(previas_x[previas_x["votacion_id"].isin(pv["votacion_id"])].to_dict("records"))
                reutilizadas += 1
                continue
        padron = padron_total[padron_total["camara"] == r0["camara"]]
        bancada_de = {int(c): abrev.get(b, "") for c, b in zip(padron["congresista_id"], padron["bancada_actual_id"])}
        for pag in _leer_pdf(r0["pdf"], padron, bancadas, tess):
            vid = f"{sha[:12]}-{pag['pagina']}"
            info = pag["info"]
            ctrl = _control(pag, bancada_de)
            filas_v.append({
                "votacion_id": vid, "tipo": info["tipo"], "camara": r0["camara"],
                "fecha": info["fecha"] or info["sesion"], "hora": info["hora"], "fecha_sesion": info["sesion"],
                "asunto": info["asunto"], "presidente_acta": info["presidente"],
                "mociones": sorted(set(g["codigo"].dropna())), "adjunto_ids": [int(v) for v in g["adjunto_id"]],
                "descripcion_adjunto": r0["descripcion"], "url_pdf": r0["url_pdf"], "pagina": pag["pagina"],
                "sha256_pdf": sha, "metodo": pag["metodo"], "version_lector": VERSION_LECTOR,
                **{k: v for k, v in ctrl.items() if k != "diferencias"},
                "diferencias": "; ".join(ctrl["diferencias"]),
                "fuente": "Portal de mociones (SMOCIONES): adjuntos del seguimiento", "corte_id": corte,
            })
            for e in pag["entradas"]:
                cid = e["congresista_id"]
                filas_x.append({
                    "votacion_id": vid, "tipo": info["tipo"], "camara": r0["camara"],
                    "congresista_id": cid, "nombre_acta": e["nombre_acta"], "bancada_acta": e["bancada_acta"],
                    "bancada_padron": bancada_de.get(cid) if cid is not None else None,
                    "codigo": e["codigo"], "codigo_ocr": e["codigo_ocr"], "significado": CODIGOS[e["codigo"]],
                    "similitud": e["similitud"], "columna": e["columna"], "fila": e["fila"],
                    "bancada_ocr": e["bancada_ocr"], "codigo_releido": e["releido"], "pagina": pag["pagina"],
                    "caja_pdf": e["caja"],
                })
            log.info("Acta %s (%s %s %s): %s registros, %s identificados, cuadra=%s %s", vid, info["tipo"],
                     info["fecha"], info["hora"], ctrl["n_registros"], ctrl["n_identificados"], ctrl["cuadra"],
                     "; ".join(ctrl["diferencias"][:6]))
    v = pd.DataFrame(filas_v)
    w = pd.DataFrame(filas_x)
    log.info("Actas reutilizadas de la corrida anterior: %s", reutilizadas)

    # La misma acta escaneada dos veces (PDF distintos, mismo contenido): se deja una sola fila
    # con los adjuntos y mociones de ambas.
    if not v.empty:
        firma = {vid: tuple(sorted(zip(gr["congresista_id"].astype("string").fillna(""), gr["codigo"])))
                 for vid, gr in w.groupby("votacion_id")}
        v["_firma"] = v["votacion_id"].map(lambda i: hash((firma.get(i),)))
        v = v.sort_values(["fecha", "hora", "votacion_id"]).reset_index(drop=True)
        quitar = []
        for _, gr in v.groupby(["tipo", "fecha", "hora", "_firma"]):
            if len(gr) > 1:
                i0 = gr.index[0]
                v.at[i0, "adjunto_ids"] = sorted({a for l in gr["adjunto_ids"] for a in l})
                v.at[i0, "mociones"] = sorted({m for l in gr["mociones"] for m in l})
                v.at[i0, "duplicados"] = ", ".join(gr["votacion_id"].iloc[1:])
                quitar.extend(gr["votacion_id"].iloc[1:])
                log.info("Acta %s repetida en %s: se conserva una", gr["votacion_id"].iloc[0], list(gr["votacion_id"].iloc[1:]))
        v = v[~v["votacion_id"].isin(quitar)].drop(columns="_firma")
        w = w[~w["votacion_id"].isin(quitar)]
    if not v.empty:
        w["congresista_id"] = w["congresista_id"].astype("Int64")
        v.to_parquet(config.SILVER / "votaciones.parquet", index=False, compression="zstd")
        w.to_parquet(config.SILVER / "votos.parquet", index=False, compression="zstd")
    log.info("silver/votaciones: %s filas; silver/votos: %s filas", len(v), len(w))
    return {"actas_adjuntas": len(x), "actas_unicas": int(x["sha256"].nunique()), "votaciones": len(v), "votos": len(w),
            "cuadran": int((v["cuadra"] == True).sum()) if not v.empty else 0}  # noqa: E712
