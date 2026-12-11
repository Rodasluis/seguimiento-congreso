"""Fase 2: PDF a Markdown de los textos de mociones (salvo saludos) y de las leyes del periodo.

- Los PDF se guardan en .cache/pdf (no van al repositorio, regla 8) y se descargan una sola vez.
- Cada página se extrae con pymupdf4llm si tiene capa de texto; si no, con OCR en español
  (Tesseract a través de PyMuPDF). El método queda registrado por documento y por página.
- Salida: content/mociones/{codigo}.md y content/leyes/ley-{numero}.md con encabezado YAML,
  y data/gold/textos.json (índice) y data/gold/calidad_extraccion.json (calidad por método).
- Incremental: un documento cuyo Markdown ya existe con el mismo adjunto no se vuelve a procesar.
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import median

import pandas as pd
import pymupdf
import yaml

from .. import config
from ..http import Cliente, ErrorFuente, en_paralelo

log = logging.getLogger("pipeline.pdf")

UMBRAL_TEXTO = 80          # caracteres útiles por página para considerar que hay capa de texto
DPI_OCR = 300
DIR_MOCIONES = config.CONTENT / "mociones"
DIR_LEYES = config.CONTENT / "leyes"
VERSION_EXTRACTOR = 1


def _tessdata() -> str | None:
    """Carpeta con los modelos de Tesseract (spa.traineddata). Orden: variable de entorno
    TESSDATA_PREFIX, rutas habituales de Windows y Linux, y la búsqueda de PyMuPDF."""
    import os
    candidatos = [os.environ.get("TESSDATA_PREFIX"),
                  os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Tesseract-OCR", "tessdata"),
                  r"C:\Program Files\Tesseract-OCR\tessdata",
                  "/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata", "/usr/share/tessdata"]
    for c in candidatos:
        if c and (Path(c) / "spa.traineddata").exists():
            return c
    try:
        return pymupdf.get_tessdata()
    except Exception:  # sin Tesseract instalado: el OCR queda deshabilitado y se registra
        return None


# ---------------------------------------------------------------------------------------
# Documentos a procesar
# ---------------------------------------------------------------------------------------

def documentos() -> list[dict]:
    docs: list[dict] = []
    m = pd.read_parquet(config.SILVER / "mociones.parquet")
    a = pd.read_parquet(config.SILVER / "adjuntos.parquet")
    texto = a[a["es_texto_mocion"]].drop_duplicates(["camara", "numero"])
    m = m[~m["es_saludo"]].merge(texto[["camara", "numero", "adjunto_id", "url_pdf", "nombre_archivo"]],
                                 on=["camara", "numero"], how="left")
    for r in m.itertuples():
        if pd.isna(r.adjunto_id):
            log.warning("Moción %s sin adjunto de texto", r.codigo)
            continue
        docs.append({
            "tipo": "mocion", "id": r.codigo, "url_pdf": r.url_pdf,
            "pdf": config.PDF_CACHE / "mociones" / f"{r.codigo}_{int(r.adjunto_id)}.pdf",
            "md": DIR_MOCIONES / f"{r.codigo}.md",
            "meta": {
                "tipo_documento": "Texto de moción", "codigo": r.codigo, "camara": r.camara,
                "camara_nombre": "Diputados" if r.camara == "D" else "Senado", "numero": int(r.numero),
                "categoria": r.categoria, "tipo_portal": r.tipo_portal,
                "fecha_presentacion": r.fecha_presentacion.strftime("%Y-%m-%d") if pd.notna(r.fecha_presentacion) else None,
                "titulo": r.sumilla, "estado_portal": r.estado_portal, "etapa": r.etapa,
                "adjunto_id": int(r.adjunto_id), "url_registro": r.url_portal, "url_pdf": r.url_pdf,
                "fuente": "Portal de mociones (SMOCIONES), Congreso de la República",
            },
        })
    ruta_leyes = config.SILVER / "leyes.parquet"
    if ruta_leyes.exists():
        for r in pd.read_parquet(ruta_leyes).itertuples():
            if not r.tiene_pdf:
                continue
            docs.append({
                "tipo": "ley", "id": f"ley-{r.numero_ley}", "url_pdf": r.url_pdf,
                "pdf": config.PDF_CACHE / "leyes" / f"ley-{r.numero_ley}.pdf",
                "md": DIR_LEYES / f"ley-{r.numero_ley}.md",
                "meta": {
                    "tipo_documento": r.tipo_norma or "Ley", "codigo": f"Ley {r.numero_ley}", "numero_ley": r.numero_ley,
                    "titulo": r.titulo, "fecha_publicacion": r.fecha_publicacion.strftime("%Y-%m-%d") if pd.notna(r.fecha_publicacion) else None,
                    "propuestas": list(r.propuesta_ids), "url_registro": r.url_visor, "url_pdf": r.url_pdf,
                    "fuente": "Archivo Digital de la Legislación del Perú (ADLP), Congreso de la República; texto publicado en El Peruano",
                },
            })
    return docs


def _leer_encabezado(ruta: Path) -> dict:
    if not ruta.exists():
        return {}
    texto = ruta.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    return yaml.safe_load(m.group(1)) if m else {}


def _pendiente(doc: dict) -> bool:
    enc = _leer_encabezado(doc["md"])
    if not enc:
        return True
    if enc.get("version_extractor") != VERSION_EXTRACTOR:
        return True
    return doc["tipo"] == "mocion" and enc.get("adjunto_id") != doc["meta"]["adjunto_id"]


# ---------------------------------------------------------------------------------------
# Descarga
# ---------------------------------------------------------------------------------------

def _descargar(cli: Cliente, doc: dict) -> bool:
    if doc["pdf"].exists():
        return False
    datos, tipo = cli.get_bytes(doc["url_pdf"])
    if not datos.startswith(b"%PDF"):
        raise ErrorFuente(f"{doc['id']}: la respuesta no es un PDF ({tipo}, {datos[:80]!r})")
    doc["pdf"].parent.mkdir(parents=True, exist_ok=True)
    tmp = doc["pdf"].with_suffix(".tmp")
    tmp.write_bytes(datos)
    tmp.replace(doc["pdf"])
    return True


# ---------------------------------------------------------------------------------------
# Extracción
# ---------------------------------------------------------------------------------------

def _limpiar_ocr(texto: str) -> str:
    """Une líneas cortadas del OCR en párrafos y quita guiones de fin de línea."""
    texto = texto.replace("\r", "")
    texto = re.sub(r"(\w)-\n(\w)", r"\1\2", texto)
    parrafos = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", texto)]
    return "\n\n".join(p for p in parrafos if p)


def _escapar(texto: str) -> str:
    """Quita el formato HTML que agrega pymupdf4llm (subrayado, saltos) y evita que el
    resto del texto se interprete como HTML o como expresiones del sitio."""
    texto = re.sub(r"<br\s*/?>", "\n", texto)
    texto = re.sub(r"</?(u|sup|sub|b|i|em|strong|span|mark)>", "", texto)
    texto = re.sub(r"<!--\s*(Start|End) of picture text\s*-->", "", texto)
    return texto.replace("<", "&lt;").replace("${", "$\u200b{")


def extraer(pdf: Path) -> tuple[str, dict]:
    import os
    tessdata = _tessdata()
    if tessdata:  # evita que PyMuPDF busque el ejecutable de Tesseract en cada llamada
        os.environ["TESSDATA_PREFIX"] = tessdata
    import pymupdf4llm

    doc = pymupdf.open(pdf)
    con_texto = [i for i, p in enumerate(doc) if len(re.sub(r"\s", "", p.get_text("text"))) >= UMBRAL_TEXTO]
    trozos: dict[int, str] = {}
    if con_texto:
        for ch in pymupdf4llm.to_markdown(doc, pages=con_texto, page_chunks=True, show_progress=False, use_ocr=False):
            trozos[ch["metadata"].get("page_number", ch["metadata"].get("page")) - 1] = ch["text"].strip()
    metodo_pag: dict[int, str] = {}
    for i, pagina in enumerate(doc):
        if i in trozos and trozos[i]:
            metodo_pag[i] = "texto"
            continue
        if not tessdata:
            metodo_pag[i] = "sin texto"
            trozos[i] = ""
            continue
        tp = pagina.get_textpage_ocr(language="spa", dpi=DPI_OCR, full=True, tessdata=tessdata)
        trozos[i] = _limpiar_ocr(pagina.get_text("text", textpage=tp))
        metodo_pag[i] = "ocr"
    partes = [f"<!-- página {i + 1} ({metodo_pag[i]}) -->\n\n{_escapar(trozos[i])}" for i in range(len(doc))]
    cuerpo = "\n\n".join(partes).strip() + "\n"
    usados = set(metodo_pag.values())
    metodo = "texto" if usados == {"texto"} else "ocr" if usados <= {"ocr"} else "mixto" if "ocr" in usados else "sin texto"
    info = {
        "paginas": len(doc),
        "paginas_ocr": sum(1 for v in metodo_pag.values() if v == "ocr"),
        "metodo": metodo,
        "caracteres": len(re.sub(r"\s", "", cuerpo)),
    }
    doc.close()
    return cuerpo, info


_TOKEN = re.compile(r"[^\W\d_]+", re.UNICODE)


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def tokens(texto: str) -> list[str]:
    texto = re.sub(r"<!--.*?-->", " ", texto)
    return [_sin_tildes(t.lower()) for t in _TOKEN.findall(texto) if len(t) >= 2]


def _bien_formada(t: str) -> bool:
    return bool(re.search(r"[aeiou]", t)) and not re.search(r"(.)\1\1", t)


# ---------------------------------------------------------------------------------------
# Escritura
# ---------------------------------------------------------------------------------------

def _escribir(doc: dict, cuerpo: str, info: dict, sha: str) -> None:
    enc = {**doc["meta"], **info, "sha256_pdf": sha, "version_extractor": VERSION_EXTRACTOR,
           "fecha_extraccion": config.ahora().strftime("%Y-%m-%d")}
    aviso = ("> Texto obtenido por reconocimiento óptico de caracteres (OCR) de un PDF escaneado: puede contener errores. "
             "Consulta el PDF oficial antes de citarlo.\n\n" if info["metodo"] in ("ocr", "mixto") else "")
    doc["md"].parent.mkdir(parents=True, exist_ok=True)
    texto = "---\n" + yaml.safe_dump(enc, allow_unicode=True, sort_keys=False, width=1000) + "---\n\n" + aviso + cuerpo
    doc["md"].write_text(texto, encoding="utf-8", newline="\n")


def procesar(doc: dict) -> dict:
    import hashlib
    sha = hashlib.sha256(doc["pdf"].read_bytes()).hexdigest()
    cuerpo, info = extraer(doc["pdf"])
    _escribir(doc, cuerpo, info, sha)
    return info


def _indice_y_calidad(docs: list[dict]) -> dict[str, int]:
    """Índice de textos para el sitio y tabla de calidad por método de extracción."""
    registros = []
    textos: dict[str, list[str]] = {}
    for d in docs:
        if not d["md"].exists():
            continue
        enc = _leer_encabezado(d["md"])
        cuerpo = d["md"].read_text(encoding="utf-8").split("\n---\n", 1)[-1]
        textos[d["id"]] = tokens(cuerpo)
        registros.append({"id": d["id"], "tipo": d["tipo"], **{k: enc.get(k) for k in (
            "tipo_documento", "codigo", "camara", "camara_nombre", "numero", "numero_ley", "categoria", "fecha_presentacion",
            "fecha_publicacion", "titulo", "etapa", "url_registro", "url_pdf", "metodo", "paginas", "paginas_ocr",
            "caracteres", "propuestas")},
            "ruta_md": d["md"].relative_to(config.ROOT).as_posix()})
    # Léxico de referencia: palabras de los documentos con capa de texto.
    lexico = Counter(t for r in registros if r["metodo"] == "texto" for t in textos[r["id"]])
    lexico_set = {t for t, n in lexico.items() if n >= 2}
    for r in registros:
        toks = textos[r["id"]]
        r["palabras"] = len(toks)
        r["proporcion_bien_formadas"] = round(sum(map(_bien_formada, toks)) / len(toks), 4) if toks else None
        r["proporcion_en_lexico"] = round(sum(t in lexico_set for t in toks) / len(toks), 4) if toks else None
    calidad = []
    for metodo in ("texto", "mixto", "ocr", "sin texto"):
        g = [r for r in registros if r["metodo"] == metodo]
        if not g:
            continue
        calidad.append({
            "metodo": metodo, "documentos": len(g), "paginas": sum(r["paginas"] for r in g),
            "paginas_ocr": sum(r["paginas_ocr"] for r in g),
            "mediana_caracteres_por_pagina": round(median(r["caracteres"] / max(r["paginas"], 1) for r in g), 1),
            "mediana_bien_formadas": median(r["proporcion_bien_formadas"] for r in g if r["proporcion_bien_formadas"] is not None),
            "mediana_en_lexico": median(r["proporcion_en_lexico"] for r in g if r["proporcion_en_lexico"] is not None),
        })
    corte = config.ahora().isoformat(timespec="minutes")
    meta = {
        "fecha_corte": corte,
        "definicion": ("Calidad de la extracción por método. Bien formadas: proporción de palabras con vocal y sin letras "
                       "triplicadas. En el léxico: proporción de palabras que aparecen al menos dos veces en los documentos "
                       "con capa de texto. Son indicadores aproximados del ruido del OCR, no una medida de exactitud."),
        "fuente": "PDF de SMOCIONES y del Archivo Digital de la Legislación; extracción propia con PyMuPDF y Tesseract",
    }
    (config.GOLD / "textos.json").write_text(json.dumps({**meta, "datos": registros}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (config.GOLD / "calidad_extraccion.json").write_text(json.dumps({**meta, "datos": calidad}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    log.info("gold/textos.json: %s documentos; calidad: %s", len(registros), calidad)
    return {"textos": len(registros), "metodos": len(calidad)}


def todo(corte: str, limite: int | None = None) -> dict:
    docs = documentos()
    pendientes = [d for d in docs if _pendiente(d)]
    if limite:
        pendientes = pendientes[:limite]
    log.info("PDF: %s documentos (%s mociones, %s leyes); %s por procesar", len(docs),
             sum(d["tipo"] == "mocion" for d in docs), sum(d["tipo"] == "ley" for d in docs), len(pendientes))
    if not _tessdata():
        log.warning("No se encontró Tesseract (tessdata): las páginas sin capa de texto quedan sin extraer")
    errores = 0
    with Cliente() as cli:
        def bajar(d: dict) -> bool | None:
            try:
                return _descargar(cli, d)
            except Exception as e:
                log.warning("No se pudo descargar %s: %s", d["id"], e)
                return None
        bajados = en_paralelo(bajar, pendientes)
        solicitudes = cli.solicitudes
    metodos = Counter()
    for d, ok in zip(pendientes, bajados):
        if ok is None or not d["pdf"].exists():
            errores += 1
            continue
        try:
            info = procesar(d)
            metodos[info["metodo"]] += 1
        except Exception as e:
            errores += 1
            log.warning("No se pudo extraer %s: %s", d["id"], e)
    n = _indice_y_calidad(docs)
    return {"documentos": len(docs), "procesados": sum(metodos.values()), "metodos": dict(metodos),
            "descargas": sum(1 for b in bajados if b), "solicitudes": solicitudes, "errores": errores, **n}
