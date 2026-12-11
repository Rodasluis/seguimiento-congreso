"""Umbrales de firmas y de votos que fijan la Constitución y el Reglamento de la Cámara de Diputados.

El catálogo `pipeline/catalogos/umbrales.csv` copia cada regla con su artículo y su página.
Aquí solo se convierte la regla en un número para una votación concreta:

- `al_menos`: al menos esa fracción de la base (se redondea hacia arriba): 1/3 de 124 = 41.3 -> 42.
- `mas_de`: más de esa fracción (la siguiente unidad entera): más de 1/2 de 130 = 66.
- `mitad_mas_uno`: la mitad de la base, redondeada hacia arriba, más uno: es como el Congreso
  calcula el quórum que imprime en sus actas (117 hábiles -> 60).

Los diputados hábiles de una votación se cuentan con su propia acta: número legal menos
licencias y suspendidos (art. 64). La prueba `test_umbrales` comprueba que con esa cuenta
se obtiene el quórum impreso en cada acta de asistencia.

Cuando la norma no precisa la base (el "45 % de votos" del art. 161 a), la columna
`interpretacion` del catálogo dice qué lectura usa el tablero; `lecturas` calcula también
las otras. Cada votación se contrasta con el resultado que registra el portal de mociones
(`resultado_portal`): si la regla no explica ese resultado, la prueba lo señala.
"""
from __future__ import annotations

import math
from fractions import Fraction

import pandas as pd

from .. import config

CATALOGO = config.CATALOGOS / "umbrales.csv"


def catalogo() -> pd.DataFrame:
    return pd.read_csv(CATALOGO, dtype=str, keep_default_na=False)


def regla(clave: str) -> dict:
    c = catalogo()
    fila = c[c["clave"] == clave]
    if fila.empty:
        raise KeyError(f"No hay umbral {clave!r} en {CATALOGO.name}")
    return fila.iloc[0].to_dict()


def requeridos(base: int, fraccion: str, calculo: str) -> int:
    """Número mínimo de votos o firmas que cumple la regla sobre una base entera."""
    x = Fraction(base) * Fraction(fraccion)
    if calculo == "al_menos":
        return math.ceil(x)
    if calculo == "mas_de":
        return math.floor(x) + 1
    if calculo == "mitad_mas_uno":
        return math.ceil(Fraction(base, 2)) + 1
    raise ValueError(f"Cálculo desconocido: {calculo!r}")


def numero_legal(camara: str) -> int:
    return config.ESCANOS[config.PERIODO_ACTUAL][camara]


def habiles(camara: str, licencias: int, suspendidos: int) -> int:
    return numero_legal(camara) - int(licencias) - int(suspendidos)


def aplicar(clave: str, camara: str, *, licencias: int = 0, suspendidos: int = 0) -> dict:
    """Umbral de una regla para una cámara; con base 'habiles' usa las licencias del acta."""
    r = regla(clave)
    base = habiles(camara, licencias, suspendidos) if r["base"] == "habiles" else numero_legal(camara)
    return {
        "clave": clave, "caso": r["caso"], "momento": r["momento"], "regla": r["regla"], "norma": r["norma"],
        "url": r["url"], "pagina_pdf": int(r["pagina_pdf"]), "base": r["base"], "base_n": base,
        "requeridos": requeridos(base, r["fraccion"], r["calculo"]), "interpretacion": r.get("interpretacion", ""),
    }


# Bases posibles cuando la norma no dice sobre qué total se cuenta un porcentaje de votos.
LECTURAS = {
    "numero_legal": "Miembros de la Cámara (número legal)",
    "habiles": "Diputados hábiles según el acta",
    "presentes": "Diputados presentes en la votación (a favor, en contra, abstención, sin respuesta y quien preside)",
    "emitidos": "Votos emitidos (a favor, en contra y abstención)",
}


def lecturas(clave: str, camara: str, conteo: dict) -> list[dict]:
    """La cifra de una regla con cada base posible, para las reglas cuya base es una interpretación."""
    r = regla(clave)
    bases = {
        "numero_legal": numero_legal(camara),
        "habiles": habiles(camara, conteo["licencias"], conteo["suspendidos"]),
        "presentes": conteo["a_favor"] + conteo["en_contra"] + conteo["abstencion"] + conteo["sin_respuesta"] + conteo["preside"],
        "emitidos": conteo["a_favor"] + conteo["en_contra"] + conteo["abstencion"],
    }
    out = []
    for b, n in bases.items():
        req = requeridos(n, r["fraccion"], r["calculo"])
        out.append({"base": b, "lectura": LECTURAS[b], "base_n": n, "requeridos": req,
                    "alcanza": conteo["a_favor"] >= req, "adoptada": b == r["base"]})
    return out


# Lo que registra el portal de mociones el día de la votación, según el momento de la regla.
# Un movimiento "APROBADA" también prueba la admisión (no se aprueba lo que no se admitió).
_POSITIVO = {
    "Admisión": ({"ADMITIDA A DEBATE", "ADMITIDA LA MOCIÓN", "APROBADA", "APROBADA LA CONFORMACIÓN DE LA COMISIÓN"},
                 {"Admitida", "Aprobada"}),
    "Aprobación": ({"APROBADA", "APROBADA LA CONFORMACIÓN DE LA COMISIÓN"}, {"Aprobada"}),
}
_NEGATIVO = {
    "Admisión": ({"NO ADMITIDA", "NO ADMITIDA A DEBATE", "RECHAZADA LA ADMISIÓN A DEBATE"}, {"No admitida"}),
    "Aprobación": ({"NO APROBADA", "RECHAZADA"}, {"No aprobada"}),
}
_TEXTO = {"Admisión": ("Admitida", "No admitida"), "Aprobación": ("Aprobada", "No aprobada")}


def resultado_portal(seguimientos: pd.DataFrame, momento: str) -> str | None:
    """Resultado de una votación según los movimientos de la moción de ese mismo día.

    `seguimientos` trae las columnas `estado_portal` y `resultado_votacion`. Devuelve
    "Admitida"/"No admitida" o "Aprobada"/"No aprobada", o None si no hay señal o es contradictoria.
    """
    if momento not in _TEXTO or seguimientos.empty:
        return None
    estados = set(seguimientos["estado_portal"].fillna("").str.strip().str.upper())
    resultados = set(seguimientos["resultado_votacion"].dropna())
    si = bool(estados & _POSITIVO[momento][0] or resultados & _POSITIVO[momento][1])
    no = bool(estados & _NEGATIVO[momento][0] or resultados & _NEGATIVO[momento][1])
    if si == no:
        return None
    return _TEXTO[momento][0] if si else _TEXTO[momento][1]


def contrastar(umbral: dict, resultado: str | None) -> bool | None:
    """¿La regla explica el resultado del portal? None si el portal no registra resultado."""
    if resultado is None:
        return None
    return umbral["alcanza"] == (resultado in ("Admitida", "Aprobada"))


def tabla() -> list[dict]:
    """Catálogo para el sitio, con el número que resulta si todos los escaños están hábiles."""
    filas = []
    for r in catalogo().to_dict("records"):
        n = numero_legal(r["camara"])
        filas.append({**r, "pagina_pdf": int(r["pagina_pdf"]),
                      "numero_legal": n,
                      "requeridos_con_todos": requeridos(n, r["fraccion"], r["calculo"]) if r["calculo"] else None})
    return filas


def para_votacion(tipo_asunto: str, categorias: set[str], tipos_portal: set[str]) -> str | None:
    """Qué regla de votos aplica a una votación del Pleno de Diputados, si la norma fija una cifra."""
    tipos = " ".join(tipos_portal).upper()
    if len(categorias) != 1:
        return None
    cat = next(iter(categorias))
    if tipo_asunto == "Admisión a debate de una moción":
        if cat == "Interpelación o censura":
            return "interpelacion_admision" if "INTERPEL" in tipos else None
        if cat == "Comisión de investigación":
            return "comision_investigacion_admision"
        if cat == "Censura a la Mesa Directiva":
            return None  # art. 100: su admisión "se consulta", sin cifra propia
        return "mocion_orden_dia_admision"  # art. 100, regla general
    if tipo_asunto in ("Moción", "Texto sustitutorio de una moción"):
        if cat == "Interpelación o censura" and "CENSURA" in tipos:
            return "censura_aprobacion"
        if cat == "Comisión de investigación":
            return "comision_investigacion_aprobacion"
    return None


def para_firmas(categoria: str, tipo_portal: str) -> str | None:
    t = (tipo_portal or "").upper()
    if categoria == "Interpelación o censura":
        return "censura_firmas" if "CENSURA" in t else "interpelacion_firmas" if "INTERPEL" in t else None
    if categoria == "Censura a la Mesa Directiva":
        return "censura_mesa_firmas"
    return None
