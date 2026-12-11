"""Archivo Digital de la Legislación del Perú (ADLP): leyes publicadas y su expediente.

Servicio público del visor del ADLP (verificado el 11/12/2026, sin captcha):
    GET {API_ADLP}/ley/leyes?pagina&tam_pagina&tiponorma&nroley1&nroley2&fecha1&fecha2&titulo
    GET {API_ADLP}/expediente/ley?numley=N        -> título, recursos y enlace al expediente de SPLEY
    GET {API_ADLP}/recurso/obtener-alfresco?nroley=N   -> PDF publicado en El Peruano

Se usa para el número y la fecha de publicación de cada ley del periodo, su enlace con
la propuesta de SPLEY y, en la Fase 2, el texto de la ley.
"""
from __future__ import annotations

import logging

from .. import config, raw
from ..http import Cliente, en_paralelo

log = logging.getLogger("pipeline.adlp")

API = "https://api.congreso.gob.pe/adlp-visor-service"
TIPOS = {1: "Ley", 2: "Resolución Legislativa"}
# Primera ley a revisar: anterior a la instalación del 27/07/2026; se filtra por fecha de publicación.
DESDE_LEY = 32600
TAM_PAGINA = 100


def url_pdf(numero: str) -> str:
    return f"{API}/recurso/obtener-alfresco?nroley={numero}"


def url_visor(numero: str) -> str:
    return f"https://wb2server.congreso.gob.pe/adlp-visor/#/expediente/{numero}"


def descargar_lista(cli: Cliente, corte: str, tipo: int) -> list[dict]:
    leyes: list[dict] = []
    pagina = 1
    while True:
        params = {"pagina": pagina, "tam_pagina": TAM_PAGINA, "tiponorma": tipo, "nroley1": DESDE_LEY if tipo == 1 else "",
                  "nroley2": 99999 if tipo == 1 else "", "fecha1": "", "fecha2": "", "titulo": ""}
        url = f"{API}/ley/leyes"
        datos = cli.get_json(url, params=params)
        raw.guardar_json(f"adlp/{corte}/leyes_t{tipo}_p{pagina:03d}", datos, corte=corte, fuente="adlp", url=url)
        filas = (datos or {}).get("data") or []
        leyes += filas
        total = ((datos or {}).get("pageable") or {}).get("totalElements", 0)
        # Las listas vienen de la más reciente a la más antigua: se corta al pasar la instalación.
        antiguas = [f for f in filas if (f.get("fpublicacion") or "9999") < config.INSTALACION[config.PERIODO_ACTUAL]]
        if not filas or len(leyes) >= total or antiguas:
            break
        pagina += 1
    return leyes


def descargar(corte: str) -> dict:
    inicio = config.INSTALACION[config.PERIODO_ACTUAL]
    with Cliente() as cli:
        todas = []
        for tipo in TIPOS:
            try:
                lista = descargar_lista(cli, corte, tipo)
            except Exception as e:  # una lista que falla no detiene la otra
                log.warning("ADLP: no se pudo descargar la lista de %s: %s", TIPOS[tipo], e)
                continue
            del_periodo = [f for f in lista if (f.get("fpublicacion") or "") >= inicio]
            log.info("ADLP %s: %s en la lista, %s publicadas desde %s", TIPOS[tipo], len(lista), len(del_periodo), inicio)
            todas += del_periodo

        def expediente(ley: dict) -> bool:
            numero = ley["numLey"]
            destino = config.RAW / "adlp" / "expedientes" / f"{numero}.json.gz"
            if destino.exists():  # el expediente de una ley publicada no cambia; se pide una sola vez
                return False
            url = f"{API}/expediente/ley"
            datos = cli.get_json(url, params={"numley": numero})
            raw.guardar_json(f"adlp/expedientes/{numero}", datos, corte=corte, fuente="adlp", url=f"{url}?numley={numero}")
            return True

        nuevos = sum(en_paralelo(expediente, todas))
        return {"leyes_del_periodo": len(todas), "expedientes_nuevos": nuevos, "solicitudes": cli.solicitudes}
