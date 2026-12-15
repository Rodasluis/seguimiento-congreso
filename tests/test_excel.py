"""Bases en Excel: estructura, totales y fórmulas recalculadas de forma independiente.

Cada fórmula del libro se vuelve a evaluar leyendo el archivo generado (no el código que lo
escribió): COUNTIFS con la misma semántica que Excel (igualdad sin distinguir mayúsculas,
"~" como escape), cocientes y sumas. El resultado debe ser igual al valor guardado.
"""
import datetime as dt
import re

import openpyxl
import pandas as pd
import pytest
from openpyxl.utils import column_index_from_string, range_boundaries

from pipeline import config

pytestmark = pytest.mark.filterwarnings("ignore")


@pytest.fixture(scope="session")
def libros(tmp_path_factory):
    for t in ("propuestas", "mociones", "autores", "firmantes", "seguimientos", "congresistas"):
        if not (config.SILVER / f"{t}.parquet").exists():
            pytest.skip("Faltan tablas silver")
    from pipeline.exportar import excel
    destino = tmp_path_factory.mktemp("exportes")
    excel.todo(destino)
    salida = {}
    for clave, nombre in excel.ARCHIVOS.items():
        ruta = destino / nombre
        if ruta.exists():
            salida[clave] = (openpyxl.load_workbook(ruta, data_only=False), openpyxl.load_workbook(ruta, data_only=True))
    return salida


def _tabla(wb, hoja):
    """DataFrame de la tabla de Excel de una hoja (encabezado incluido en la definición de la tabla)."""
    ws = wb[hoja]
    (nombre, ref), = [(t.name, t.ref) for t in ws.tables.values()]
    c1, r1, c2, r2 = range_boundaries(ref)
    filas = list(ws.iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2, values_only=True))
    df = pd.DataFrame(filas[1:], columns=filas[0])
    return df.dropna(how="all")


# --------------------------------------------------------------------- evaluador mínimo
_RANGO = re.compile(r"'([^']+)'!\$([A-Z]+)\$(\d+):\$([A-Z]+)\$(\d+)")


def _args(texto):
    """Separa argumentos de nivel superior respetando comillas."""
    partes, actual, en_comillas = [], "", False
    i = 0
    while i < len(texto):
        ch = texto[i]
        if ch == '"':
            if en_comillas and texto[i + 1:i + 2] == '"':
                actual += '""'
                i += 2
                continue
            en_comillas = not en_comillas
        if ch == "," and not en_comillas:
            partes.append(actual)
            actual = ""
        else:
            actual += ch
        i += 1
    partes.append(actual)
    return partes


def _coincide(celda, criterio):
    if criterio.startswith('"'):
        texto = criterio[1:-1].replace('""', '"')
        assert texto.startswith("="), criterio
        esperado = re.sub(r"~(.)", r"\1", texto[1:])
        if celda is None:
            return esperado == ""
        if isinstance(celda, (int, float)):
            return str(celda) == esperado
        return str(celda).lower() == esperado.lower()
    numero = float(criterio)
    return isinstance(celda, (int, float)) and not isinstance(celda, bool) and float(celda) == numero


def _countifs(wb_valores, formula):
    cuerpo = formula[len("=COUNTIFS("):-1]
    args = _args(cuerpo)
    assert len(args) % 2 == 0
    mascara = None
    for rango, criterio in zip(args[::2], args[1::2]):
        hoja, ca, ra, cb, rb = _RANGO.fullmatch(rango).groups()
        assert ca == cb
        ws = wb_valores[hoja]
        col = column_index_from_string(ca)
        valores = [ws.cell(row=r, column=col).value for r in range(int(ra), int(rb) + 1)]
        m = [_coincide(v, criterio) for v in valores]
        mascara = m if mascara is None else [x and y for x, y in zip(mascara, m)]
    return sum(mascara)


def _valor(ws_valores, ref):
    return ws_valores[ref].value


def _evaluar(wb_valores, hoja, formula):
    ws = wb_valores[hoja]
    if formula.startswith("=COUNTIFS(") and ")-COUNTIFS(" in formula:
        a, b = formula.split(")-COUNTIFS(")
        return _countifs(wb_valores, a + ")") - _countifs(wb_valores, "=COUNTIFS(" + b)
    if formula.startswith("=COUNTIFS("):
        return _countifs(wb_valores, formula)
    m = re.fullmatch(r'=IF\(([A-Z]+\d+)=0,"",([A-Z]+\d+)/([A-Z]+\d+)\)', formula)
    if m:
        den, num, den2 = m.groups()
        assert den == den2
        d = _valor(ws, den)
        return None if not d else _valor(ws, num) / d
    m = re.fullmatch(r"=SUM\(([A-Z]+\d+):([A-Z]+\d+)\)", formula)
    if m:
        c1, r1, c2, r2 = range_boundaries(f"{m.group(1)}:{m.group(2)}")
        return sum(ws.cell(row=r, column=c).value or 0 for r in range(r1, r2 + 1) for c in range(c1, c2 + 1))
    m = re.fullmatch(r"=([A-Z]+\d+(?:\+[A-Z]+\d+)+)", formula)
    if m:
        return sum(_valor(ws, ref) or 0 for ref in m.group(1).split("+"))
    raise AssertionError(f"Fórmula no prevista: {formula}")


# --------------------------------------------------------------------- pruebas
def test_formulas_recalculadas_igual_al_valor_guardado(libros):
    revisadas = 0
    for clave, (wb_f, wb_v) in libros.items():
        for ws in wb_f.worksheets:
            for fila in ws.iter_rows():
                for celda in fila:
                    if isinstance(celda.value, str) and celda.value.startswith("="):
                        guardado = wb_v[ws.title][celda.coordinate].value
                        calculado = _evaluar(wb_v, ws.title, celda.value)
                        if calculado is None:
                            assert guardado in (None, ""), (clave, ws.title, celda.coordinate)
                        else:
                            assert guardado == pytest.approx(calculado), (clave, ws.title, celda.coordinate, celda.value)
                        revisadas += 1
    assert revisadas > 1000


def test_sin_errores_de_formula(libros):
    errores = ("#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "#N/A", "#NUM!", "#NULL!")
    for clave, (_, wb_v) in libros.items():
        for ws in wb_v.worksheets:
            for fila in ws.iter_rows(values_only=True):
                assert not any(isinstance(v, str) and v in errores for v in fila), (clave, ws.title)


def test_hojas_y_orden(libros):
    wb, _ = libros["propuestas"]
    assert wb.sheetnames[0] == "Léeme" and wb.sheetnames[-1] == "Diccionario"
    assert {"Resumen", "Por bancada", "Por congresista", "Propuestas", "Autores", "Leyes"} <= set(wb.sheetnames)
    wb, _ = libros["mociones"]
    assert {"Resumen", "Control político", "Mociones", "Firmantes", "Seguimientos", "Votaciones", "Votos", "Umbrales"} <= set(wb.sheetnames)


def test_filas_iguales_a_silver(libros, propuestas, mociones, seguimientos, firmantes):
    _, wb = libros["propuestas"]
    assert len(_tabla(wb, "Propuestas")) == len(propuestas)
    assert len(_tabla(wb, "Autores")) == len(pd.read_parquet(config.SILVER / "autores.parquet"))
    _, wb = libros["mociones"]
    assert len(_tabla(wb, "Mociones")) == len(mociones)
    assert len(_tabla(wb, "Seguimientos")) == len(seguimientos)
    assert len(_tabla(wb, "Firmantes")) == len(firmantes)


def test_totales_del_resumen(libros, propuestas, mociones):
    _, wb = libros["propuestas"]
    ws = wb["Resumen"]
    totales = [ws.cell(row=r, column=2).value for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=1).value == "Total de propuestas"]
    esperados = [int((propuestas["camara"] == c).sum()) for c in ("D", "S", "C")] + [int((~propuestas["es_remitida"]).sum())]
    assert totales == esperados
    _, wb = libros["mociones"]
    ws = wb["Resumen"]
    fila_total = next(r for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=1).value == "Total")
    assert ws.cell(row=fila_total, column=2).value == int((mociones["camara"] == "D").sum())
    assert ws.cell(row=fila_total, column=6).value == len(mociones)


def test_fechas_y_enlaces_reales(libros):
    wb_f, wb_v = libros["propuestas"]
    df = _tabla(wb_v, "Propuestas")
    assert df["Fecha de presentación"].map(lambda v: isinstance(v, dt.datetime)).all()
    ws = wb_f["Propuestas"]
    col = list(df.columns).index("Expediente") + 1
    enlaces = [ws.cell(row=r, column=col).hyperlink for r in range(2, 12)]
    assert all(h is not None and h.target.startswith("https://") for h in enlaces)
    assert set(df["Superó la comisión"].dropna()) <= {"Sí", "No"}


def test_diccionario_completo(libros):
    for clave, (_, wb) in libros.items():
        dic = _tabla(wb, "Diccionario")
        assert dic["Definición"].notna().all(), clave
        for ws in wb.worksheets:
            if ws.title in ("Léeme", "Diccionario") or not ws.tables:
                continue
            cols = set(_tabla(wb, ws.title).columns)
            definidas = set(dic.loc[dic["Hoja"] == ws.title, "Columna"])
            assert cols <= definidas, (clave, ws.title, cols - definidas)


def test_umbrales_en_votaciones(libros):
    _, wb = libros["mociones"]
    v = _tabla(wb, "Votaciones")
    con_regla = v[v["Votos requeridos"].notna()]
    assert (con_regla["Alcanzó los votos requeridos"] == con_regla.apply(
        lambda r: "Sí" if r["A favor"] >= r["Votos requeridos"] else "No", axis=1)).all()
    asis = v[v["Tipo"] == "Asistencia"].dropna(subset=["Quórum según el acta"])
    assert (asis["Quórum según el acta"] == asis["Quórum calculado"]).all()
