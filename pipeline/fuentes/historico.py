"""Fase 4: línea base del Congreso 2021-2026 para el comparativo (indicador D).

Fuentes (verificadas el 11/12/2026, ver docs/fuentes.md):
- SMOCIONES  POST /mocion/lista-con-filtros  {codTipoParl: "C", perParId: 2021, perLegId: L}
  El portal actual conserva las 22,957 mociones del periodo 2021-2026 (cámara "C").
  La aplicación anterior (wb2server…/vll/mociones) responde 500 para 2021 y la de www4 da 404.
- SPLEY      POST /proyecto-ley/lista-con-filtro, /dictamen/…, /autografa/…  {perParId: 2021, codTipoParl: "C", perLegId: L}
  El filtro perLegId limita cada lista al periodo anual de sesiones L (27/07/L a 26/07/L+1).
- ADLP       GET /ley/leyes (por rango de números) y GET /expediente/ley?numley=N
  Fecha de publicación de cada ley y, cuando existe, el enlace a su propuesta en SPLEY.

Solo se descargan los periodos anuales que el comparativo necesita: el 2021-2022 siempre
(es el que valida contra "Funcionamiento del Congreso 2021-2022") y los siguientes cuando
el periodo 2026-2031 llegue al mismo día de su periodo. Son datos de un periodo cerrado:
un periodo anual ya descargado completo no se vuelve a pedir.
"""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path

from .. import config, raw
from ..http import Cliente, ErrorFuente, en_paralelo
from . import adlp

log = logging.getLogger("pipeline.historico")

FUENTE = "historico"
PERIODO = config.PERIODO_ANTERIOR
BASE = config.RAW / FUENTE
TAM_MOCIONES = 100
TAM_SPLEY = 200
TAM_ADLP = 100
PRIMERA_LEY = 31300  # publicada el 22/07/2021, antes de la instalación del 27/07/2021
BLOQUE_LEYES = 500


def dia_equivalente(hoy: date | None = None) -> date:
    """Fecha de 2021-2026 que está a los mismos días de su instalación que `hoy` de la de 2026."""
    hoy = hoy or config.ahora().date()
    transcurridos = (hoy - date.fromisoformat(config.INSTALACION[config.PERIODO_ACTUAL])).days
    return date.fromisoformat(config.INSTALACION[PERIODO]) + timedelta(days=max(transcurridos, 0))


def periodos_anuales(hoy: date | None = None) -> list[int]:
    """Periodos anuales de sesiones de 2021-2026 que cubren hasta el día equivalente."""
    fin = dia_equivalente(hoy)
    return [a for a in range(PERIODO, PERIODO + 5) if a == PERIODO or date(a, 7, 27) <= fin]


def _completo(prefijo: str) -> bool:
    """¿Hay algún corte con todas las páginas de este listado?"""
    if not BASE.exists():
        return False
    for d in sorted((x for x in BASE.iterdir() if x.is_dir() and x.name[:2] == "20"), reverse=True):
        paginas = sorted(d.glob(f"{prefijo}_p[0-9][0-9][0-9].json.gz"))
        if not paginas:
            continue
        items, total = [], None
        for p in paginas:
            data = (raw.leer_json(p) or {}).get("data")
            if isinstance(data, dict):
                lote = data.get("mociones") or data.get("proyectos") or []
                total = data.get("rowsTotal", total)
            else:
                lote = data or []
                total = lote[0].get("rowsTotal", total) if lote else total
            items += lote
        if total is not None and len(items) >= total:
            return True
    return False


def _paginar(cli: Cliente, corte: str, url: str, cuerpo_base: dict, prefijo: str, tam: int, clave: str | None) -> int:
    pagina, leidos = 0, 0
    while True:
        cuerpo = {**cuerpo_base, "pageSize": tam, "rowStart": pagina * tam}
        resp = cli.post_json(url, cuerpo)
        if resp is None:
            raise ErrorFuente(f"404 en {url}")
        data = resp.get("data")
        if clave:
            lote, total = (data or {}).get(clave) or [], (data or {}).get("rowsTotal", 0)
        else:
            lote = data or []
            total = lote[0]["rowsTotal"] if lote else leidos
        raw.guardar_json(f"{FUENTE}/{corte}/{prefijo}_p{pagina:03d}", resp, corte=corte, fuente=FUENTE,
                         url=f"{url} {json.dumps(cuerpo)}")
        leidos += len(lote)
        pagina += 1
        if not lote or leidos >= total:
            break
    if leidos != total:
        raise ErrorFuente(f"{prefijo}: {leidos} filas leídas, el API declara {total}")
    return leidos


def _mociones(cli: Cliente, corte: str, anual: int) -> int | None:
    prefijo = f"mociones_C_L{anual}"
    if _completo(prefijo):
        return None
    url = f"{config.API_SMOCIONES}/mocion/lista-con-filtros"
    return _paginar(cli, corte, url, {"codTipoParl": "C", "perParId": PERIODO, "perLegId": anual},
                    prefijo, TAM_MOCIONES, "mociones")


def _spley(cli: Cliente, corte: str, anual: int) -> dict:
    r = {}
    for recurso, prefijo, clave in (("proyecto-ley", f"propuestas_C_L{anual}", "proyectos"),
                                    ("dictamen", f"dictamenes_C_L{anual}", None),
                                    ("autografa", f"autografas_C_L{anual}", None)):
        if _completo(prefijo):
            continue
        url = f"{config.API_SPLEY}/{recurso}/lista-con-filtro"
        r[prefijo] = _paginar(cli, corte, url, {"perParId": PERIODO, "codTipoParl": "C", "perLegId": anual},
                              prefijo, TAM_SPLEY, clave)
    return r


def _filtros(cli: Cliente, corte: str) -> None:
    for nombre, url in (("filtros_smociones_C", f"{config.API_SMOCIONES}/general/info-filtros-lista-mociones/C/{PERIODO}"),
                        ("filtros_spley_C", f"{config.API_SPLEY}/periodo-parlamentario/{PERIODO}/filtros?codTipoParl=C")):
        if any(BASE.glob(f"20*/{nombre}.json.gz")):
            continue
        raw.guardar_json(f"{FUENTE}/{corte}/{nombre}", cli.get_json(url), corte=corte, fuente=FUENTE, url=url)


def _leyes(cli: Cliente, corte: str, hasta: date) -> list[dict]:
    """Leyes (tipo 1) publicadas desde la instalación de 2021 hasta `hasta`, por bloques de números."""
    inicio = config.INSTALACION[PERIODO]
    desde, leyes = PRIMERA_LEY, []
    while True:
        prefijo = f"leyes_{desde}_{desde + BLOQUE_LEYES - 1}"
        paginas = sorted(BASE.glob(f"20*/{prefijo}_p[0-9][0-9][0-9].json.gz"))
        if paginas:  # bloque ya descargado: los números de ley no cambian de fecha
            bloque = [f for p in paginas for f in (raw.leer_json(p) or {}).get("data") or []]
        else:
            bloque, pagina = [], 1
            while True:
                params = {"pagina": pagina, "tam_pagina": TAM_ADLP, "tiponorma": 1, "nroley1": desde,
                          "nroley2": desde + BLOQUE_LEYES - 1, "fecha1": "", "fecha2": "", "titulo": ""}
                url = f"{adlp.API}/ley/leyes"
                datos = cli.get_json(url, params=params)
                raw.guardar_json(f"{FUENTE}/{corte}/{prefijo}_p{pagina:03d}", datos, corte=corte, fuente=FUENTE,
                                 url=f"{url}?{'&'.join(f'{k}={v}' for k, v in params.items())}")
                filas = (datos or {}).get("data") or []
                bloque += filas
                total = ((datos or {}).get("pageable") or {}).get("totalElements", 0)
                if not filas or len(bloque) >= total:
                    break
                pagina += 1
        leyes += [f for f in bloque if inicio <= (f.get("fpublicacion") or "")[:10] <= hasta.isoformat()]
        fechas = [(f.get("fpublicacion") or "")[:10] for f in bloque if f.get("fpublicacion")]
        if not bloque or (fechas and max(fechas) > hasta.isoformat()):
            break
        desde += BLOQUE_LEYES
    return leyes


def _expedientes(cli: Cliente, corte: str, leyes: list[dict]) -> int:
    def uno(ley: dict) -> bool:
        numero = ley["numLey"]
        if (BASE / "expedientes" / f"{numero}.json.gz").exists():
            return False
        url = f"{adlp.API}/expediente/ley"
        datos = cli.get_json(url, params={"numley": numero})
        raw.guardar_json(f"{FUENTE}/expedientes/{numero}", datos, corte=corte, fuente=FUENTE, url=f"{url}?numley={numero}")
        return True

    return sum(en_paralelo(uno, leyes))


def descargar(corte: str) -> dict:
    anuales = periodos_anuales()
    hasta = date(max(anuales) + 1, 7, 26)
    resumen: dict = {"periodos_anuales": anuales, "dia_equivalente": dia_equivalente().isoformat()}
    with Cliente() as cli:
        _filtros(cli, corte)
        for a in anuales:
            resumen[f"mociones_L{a}"] = _mociones(cli, corte, a)
            resumen[f"spley_L{a}"] = _spley(cli, corte, a)
        leyes = _leyes(cli, corte, hasta)
        resumen["leyes"] = len(leyes)
        resumen["expedientes_nuevos"] = _expedientes(cli, corte, leyes)
        resumen["solicitudes"] = cli.solicitudes
    log.info("Histórico 2021-2026: %s", resumen)
    return resumen


def directorios() -> list[Path]:
    return sorted(x for x in BASE.iterdir() if x.is_dir() and x.name[:2] == "20") if BASE.exists() else []
