"""Libro de Excel con formato homogéneo para las bases descargables.

- Cada hoja de datos es una tabla de Excel (filtro, filas alternas, encabezado fijo).
- Las fechas son fechas de Excel (no texto ni números de serie sueltos) y los sí/no son "Sí"/"No".
- Los enlaces al registro oficial son hipervínculos.
- Los resúmenes usan fórmulas CONTAR.SI.CONJUNTO (COUNTIFS) sobre las hojas de datos y el archivo
  guarda además el valor calculado, para que se vea igual en visores que no recalculan.
- La hoja Diccionario define cada columna de cada hoja.

`Libro.formulas` registra cada fórmula con sus criterios: las pruebas recalculan cada una
leyendo el archivo generado y comprueban que coincide con el valor guardado.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

LIMITE_TEXTO = 32_000  # Excel admite 32,767 caracteres por celda
AUTOR = "Tablero del Congreso 2026-2031"

ANCHOS = {"texto": 24, "largo": 70, "entero": 11, "decimal": 11, "pct": 10, "fecha": 12, "fechahora": 17,
          "sino": 10, "url": 16, "lista": 30, "codigo": 21}


@dataclass
class Col:
    campo: str
    titulo: str
    tipo: str = "texto"  # texto | largo | codigo | entero | decimal | pct | fecha | fechahora | sino | url | lista
    definicion: str = ""
    ancho: float | None = None
    texto_url: str = "Abrir"


@dataclass
class Tabla:
    """Una tabla ya escrita: dónde está y qué valores visibles tiene (para fórmulas y pruebas)."""
    hoja: str
    letras: dict[str, str]
    primera: int  # fila de Excel (desde 1) del primer dato
    ultima: int
    visibles: pd.DataFrame

    def rango(self, titulo: str) -> str:
        letra = self.letras[titulo]
        return f"'{self.hoja}'!${letra}${self.primera}:${letra}${max(self.ultima, self.primera)}"


def _vacio(v: Any) -> bool:
    if v is None or v is pd.NA or v is pd.NaT:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    return isinstance(v, str) and v.strip() == ""


def _fecha(v: Any) -> dt.datetime | None:
    if _vacio(v):
        return None
    if isinstance(v, str):
        v = pd.Timestamp(v)
    if isinstance(v, pd.Timestamp):
        if v.tzinfo is not None:
            v = v.tz_localize(None)  # hora local de Lima tal como la registra la fuente
        return v.to_pydatetime()
    if isinstance(v, dt.datetime):
        return v.replace(tzinfo=None)
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    return None


def _criterio(valor: Any) -> str:
    """Criterio de COUNTIFS que exige igualdad exacta (sin comodines ni operadores)."""
    if isinstance(valor, bool):
        raise TypeError("Usa 'Sí'/'No' como criterio")
    if isinstance(valor, (int, float)):
        return repr(valor) if isinstance(valor, float) else str(valor)
    texto = str(valor).replace("~", "~~").replace("*", "~*").replace("?", "~?").replace('"', '""')
    return f'"={texto}"'


class Libro:
    def __init__(self, ruta: Path, titulo: str, corte: str, asunto: str):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta = ruta
        self.wb = xlsxwriter.Workbook(str(ruta), {"strings_to_urls": False, "strings_to_formulas": False,
                                                  "strings_to_numbers": False, "nan_inf_to_errors": False})
        self.wb.set_properties({"title": titulo, "subject": asunto, "author": AUTOR, "company": AUTOR,
                                "comments": f"Corte de los datos: {corte}. Generado por el pipeline del tablero.",
                                "keywords": "Congreso, Perú, propuestas legislativas, mociones, datos abiertos"})
        self.diccionario: list[dict] = []
        self.formulas: list[dict] = []
        b = {"font_name": "Calibri", "font_size": 10, "valign": "top"}
        f = self.wb.add_format
        self.f = {
            "titulo": f({**b, "bold": True, "font_size": 15, "font_color": "#1F3B5C"}),
            "subtitulo": f({**b, "bold": True, "font_size": 11, "font_color": "#1F3B5C"}),
            "texto": f({**b, "text_wrap": True}),
            "nota": f({**b, "italic": True, "font_color": "#555555", "text_wrap": True}),
            "etiqueta": f({**b, "bold": True, "text_wrap": True}),
            "seccion": f({**b, "bold": True, "bg_color": "#DCE6F1", "bottom": 1, "text_wrap": True}),
            "seccion_num": f({**b, "bold": True, "bg_color": "#DCE6F1", "bottom": 1, "align": "right"}),
            "celda": f({**b}),
            "largo": f({**b}),
            "entero": f({**b, "num_format": "#,##0"}),
            "decimal": f({**b, "num_format": "#,##0.00"}),
            "pct": f({**b, "num_format": "0.0%"}),
            "fecha": f({**b, "num_format": "dd/mm/yyyy", "align": "left"}),
            "fechahora": f({**b, "num_format": "dd/mm/yyyy hh:mm", "align": "left"}),
            "url": f({**b, "font_color": "#0B5CAD", "underline": 1}),
            "total": f({**b, "bold": True, "num_format": "#,##0", "top": 1}),
            "total_pct": f({**b, "bold": True, "num_format": "0.0%", "top": 1}),
        }

    # ------------------------------------------------------------------ hojas
    def hoja(self, nombre: str):
        ws = self.wb.add_worksheet(nombre)
        ws.hide_gridlines(2)
        return ws

    def tabla(self, ws, df: pd.DataFrame, cols: list[Col], *, nombre: str, titulo: str | None = None,
              nota: str | None = None, congelar: int = 1, fila0: int = 0) -> Tabla:
        """Escribe `df` como tabla de Excel en `ws` y registra sus columnas en el Diccionario."""
        fila = fila0
        if titulo:
            ws.write(fila, 0, titulo, self.f["titulo"])
            fila += 1
            if nota:
                ws.merge_range(fila, 0, fila, min(len(cols) - 1, 8), nota, self.f["nota"])
                ws.set_row(fila, 15 * max(1, math.ceil(len(nota) / 160)))
                fila += 1
            fila += 1
        encabezado = fila
        n = len(df)
        ultima = encabezado + max(n, 1)
        ws.add_table(encabezado, 0, ultima, len(cols) - 1, {
            "name": nombre, "style": "Table Style Medium 2", "autofilter": True,
            "columns": [{"header": c.titulo} for c in cols],
        })
        visibles: dict[str, list] = {c.titulo: [] for c in cols}
        for j, c in enumerate(cols):
            ws.set_column(j, j, c.ancho or ANCHOS.get(c.tipo, 18))
            serie = df[c.campo] if c.campo in df.columns else pd.Series([None] * n, index=df.index)
            for i, v in enumerate(serie.tolist()):
                r = encabezado + 1 + i
                visibles[c.titulo].append(self._celda(ws, r, j, v, c))
            self.diccionario.append({"hoja": ws.get_name(), "columna": c.titulo, "tipo": _TIPO_VISIBLE[c.tipo],
                                     "definicion": c.definicion})
        ws.freeze_panes(encabezado + 1, congelar)
        letras = {c.titulo: xl_col_to_name(j) for j, c in enumerate(cols)}
        return Tabla(ws.get_name(), letras, encabezado + 2, encabezado + 1 + n, pd.DataFrame(visibles))

    def _celda(self, ws, r: int, c: int, v: Any, col: Col) -> Any:
        t = col.tipo
        if t in ("fecha", "fechahora"):
            x = _fecha(v)
            if x is None:
                return None
            ws.write_datetime(r, c, x, self.f[t])
            return x
        if t == "url":
            if isinstance(v, str) and v.startswith(("http://", "https://")):
                ws.write_url(r, c, v, self.f["url"], string=col.texto_url, tip=v[:255])
                return v
            return None
        if t == "lista":
            if not isinstance(v, str) and v is not None and hasattr(v, "__iter__"):
                v = ", ".join(str(x) for x in v)
            if _vacio(v):
                return None
            ws.write_string(r, c, str(v), self.f["celda"])
            return str(v)
        if _vacio(v):
            return None
        if t == "sino":
            texto = "Sí" if bool(v) else "No"
            ws.write_string(r, c, texto, self.f["celda"])
            return texto
        if t in ("entero", "decimal", "pct"):
            x = int(v) if t == "entero" else float(v)
            ws.write_number(r, c, x, self.f[t])
            return x
        texto = str(v)
        if len(texto) > LIMITE_TEXTO:
            texto = texto[:LIMITE_TEXTO] + " […texto recortado: ver el registro oficial]"
        ws.write_string(r, c, texto, self.f["largo" if t == "largo" else "celda"])
        return texto

    # ------------------------------------------------------------------ fórmulas
    def conteo(self, ws, fila: int, col: int, tabla: Tabla, criterios: list[tuple[str, Any]], fmt: str = "entero") -> int:
        """COUNTIFS sobre `tabla` con criterios de igualdad; guarda la fórmula y su valor."""
        partes, mascara = [], pd.Series(True, index=tabla.visibles.index)
        for titulo, valor in criterios:
            partes.append(f"{tabla.rango(titulo)},{_criterio(valor)}")
            mascara &= tabla.visibles[titulo] == valor
        valor = int(mascara.sum())
        formula = f"=COUNTIFS({','.join(partes)})"
        ws.write_formula(fila, col, formula, self.f[fmt], valor)
        self.formulas.append({"hoja": ws.get_name(), "celda": xl_rowcol_to_cell(fila, col), "tipo": "conteo",
                              "formula": formula, "valor": valor, "tabla": tabla.hoja,
                              "criterios": [(t, v) for t, v in criterios]})
        return valor

    def conteo_menos(self, ws, fila: int, col: int, tabla: Tabla, criterios: list[tuple[str, Any]],
                     resta: list[tuple[str, Any]], fmt: str = "entero") -> int:
        """COUNTIFS(criterios) - COUNTIFS(resta) sobre `tabla`; guarda la fórmula y su valor."""
        def parte(crits):
            partes, mascara = [], pd.Series(True, index=tabla.visibles.index)
            for titulo, valor in crits:
                partes.append(f"{tabla.rango(titulo)},{_criterio(valor)}")
                mascara &= tabla.visibles[titulo] == valor
            return f"COUNTIFS({','.join(partes)})", int(mascara.sum())
        (fa, va), (fb, vb) = parte(criterios), parte(resta)
        formula, valor = f"={fa}-{fb}", va - vb
        ws.write_formula(fila, col, formula, self.f[fmt], valor)
        self.formulas.append({"hoja": ws.get_name(), "celda": xl_rowcol_to_cell(fila, col), "tipo": "conteo_menos",
                              "formula": formula, "valor": valor, "tabla": tabla.hoja,
                              "criterios": [(t, v) for t, v in criterios], "resta": [(t, v) for t, v in resta]})
        return valor

    def razon(self, ws, fila: int, col: int, num: tuple[int, int, float], den: tuple[int, int, float], fmt: str = "pct") -> float | None:
        """=SI(denominador=0;"";numerador/denominador), con su valor."""
        celda_n, celda_d = xl_rowcol_to_cell(*num[:2]), xl_rowcol_to_cell(*den[:2])
        valor = (num[2] / den[2]) if den[2] else ""
        formula = f'=IF({celda_d}=0,"",{celda_n}/{celda_d})'
        ws.write_formula(fila, col, formula, self.f[fmt], valor)
        self.formulas.append({"hoja": ws.get_name(), "celda": xl_rowcol_to_cell(fila, col), "tipo": "razon",
                              "formula": formula, "valor": valor, "num": celda_n, "den": celda_d})
        return valor if valor != "" else None

    def suma(self, ws, fila: int, col: int, desde: tuple[int, int], hasta: tuple[int, int], valor: float, fmt: str = "entero") -> None:
        rango = f"{xl_rowcol_to_cell(*desde)}:{xl_rowcol_to_cell(*hasta)}"
        formula = f"=SUM({rango})"
        ws.write_formula(fila, col, formula, self.f[fmt], valor)
        self.formulas.append({"hoja": ws.get_name(), "celda": xl_rowcol_to_cell(fila, col), "tipo": "suma",
                              "formula": formula, "valor": valor, "rango": rango})

    def sumar(self, ws, fila: int, col: int, celdas: list[tuple[int, int]], valor: float, fmt: str = "entero") -> None:
        refs = [xl_rowcol_to_cell(*c) for c in celdas]
        formula = "=" + "+".join(refs)
        ws.write_formula(fila, col, formula, self.f[fmt], valor)
        self.formulas.append({"hoja": ws.get_name(), "celda": xl_rowcol_to_cell(fila, col), "tipo": "suma_celdas",
                              "formula": formula, "valor": valor, "celdas": refs})

    # ------------------------------------------------------------------ Léeme y Diccionario
    def leeme(self, ws, titulo: str, bloques: list[tuple[str, Any]]) -> None:
        ws.set_column(0, 0, 30)
        ws.set_column(1, 1, 115)
        ws.write(0, 0, titulo, self.f["titulo"])
        fila = 2
        for encabezado, contenido in bloques:
            ws.write(fila, 0, encabezado, self.f["subtitulo"])
            fila += 1
            filas = contenido if isinstance(contenido, list) else [("", contenido)]
            for item in filas:
                etiqueta, texto, *url = item
                ws.write(fila, 0, etiqueta, self.f["etiqueta"])
                if url and url[0]:
                    ws.write_url(fila, 1, url[0], self.f["url"], string=texto, tip=url[0][:255])
                else:
                    ws.write(fila, 1, texto, self.f["texto"])
                ws.set_row(fila, 14 * max(1, math.ceil(len(str(texto)) / 140)))
                fila += 1
            fila += 1
        ws.activate()
        ws.set_first_sheet()

    def cerrar(self) -> Path:
        ws = self.hoja("Diccionario")
        df = pd.DataFrame(self.diccionario)
        self.tabla(ws, df, [Col("hoja", "Hoja", ancho=22), Col("columna", "Columna", ancho=40),
                            Col("tipo", "Tipo de dato", ancho=16), Col("definicion", "Definición", "largo", ancho=110)],
                   nombre="tDiccionario", titulo="Diccionario de datos",
                   nota="Definición de cada columna de cada hoja de datos de este libro.")
        self.wb.close()
        return self.ruta


_TIPO_VISIBLE = {"texto": "Texto", "largo": "Texto", "codigo": "Texto (código)", "entero": "Número entero",
                 "decimal": "Número", "pct": "Porcentaje", "fecha": "Fecha", "fechahora": "Fecha y hora",
                 "sino": "Sí / No", "url": "Enlace", "lista": "Lista separada por comas"}
