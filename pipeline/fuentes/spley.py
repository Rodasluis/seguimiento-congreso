"""Descarga de propuestas legislativas desde el API público de SPLEY (solo lectura).

Endpoints usados (verificados el 11/12/2026, ver docs/fuentes.md):
- GET  /periodo-parlamentario                                   periodos y fechas de inicio
- GET  /periodo-parlamentario/{periodo}/filtros?codTipoParl=X   catálogos: estados, autores, bancadas, proponentes
- POST /proyecto-ley/lista-con-filtro                           listado paginado (acepta filtros)
- POST /dictamen/lista-con-filtro                               dictámenes con fecha y propuestas vinculadas
- POST /autografa/lista-con-filtro                              autógrafas con fecha de aprobación

No se usan (ver docs/decisiones/0002-controles-de-acceso.md):
- /expediente/{token}: exige un token cifrado con hora, generado en el navegador.
- /proyecto-ley/lista-con-filtro/exporta/...: exige un token de reCAPTCHA.

La bancada, el tipo de proponente y el autor principal no vienen en el listado: se obtienen
consultando el mismo listado filtrado por grupo parlamentario, por proponente y por
congresista con rol "Autor principal" (tipoFirmanteId = 1).
"""
from __future__ import annotations

import json
import logging

from .. import config, contratos, raw
from ..http import Cliente, ErrorFuente, en_paralelo

log = logging.getLogger("pipeline.spley")

FUENTE = "spley"
TAM_PAGINA = 200


def _camaras(periodo: int) -> tuple[str, ...]:
    return ("D", "S", "C") if periodo >= 2026 else ("C",)


def descargar_periodos(cli: Cliente, corte: str) -> list[dict]:
    url = f"{config.API_SPLEY}/periodo-parlamentario"
    resp = cli.get_json(url)
    for p in resp["data"]:
        contratos.verificar("spley.periodo", p, url)
    raw.guardar_json(f"{FUENTE}/periodos/{corte}", resp, corte=corte, fuente=FUENTE, url=url)
    return resp["data"]


def descargar_filtros(cli: Cliente, corte: str, periodo: int, camara: str) -> dict:
    url = f"{config.API_SPLEY}/periodo-parlamentario/{periodo}/filtros?codTipoParl={camara}"
    resp = cli.get_json(url)
    contratos.verificar("spley.filtros", resp["data"], url)
    raw.guardar_json(f"{FUENTE}/{periodo}/{corte}/filtros_{camara}", resp, corte=corte, fuente=FUENTE, url=url)
    return resp["data"]


def _paginar_proyectos(cli: Cliente, corte: str, periodo: int, nombre: str, filtro: dict) -> list[dict]:
    url = f"{config.API_SPLEY}/proyecto-ley/lista-con-filtro"
    items: list[dict] = []
    pagina = 0
    while True:
        cuerpo = {"perParId": periodo, **filtro, "pageSize": TAM_PAGINA, "rowStart": pagina * TAM_PAGINA}
        resp = cli.post_json(url, cuerpo)
        data = resp["data"] or {"proyectos": [], "rowsTotal": 0}
        lote = data["proyectos"]
        for x in lote:
            contratos.verificar("spley.lista", x, url)
        raw.guardar_json(f"{FUENTE}/{periodo}/{corte}/{nombre}_p{pagina:03d}", resp, corte=corte, fuente=FUENTE,
                         url=f"{url} {json.dumps(cuerpo)}")
        items.extend(lote)
        total = data["rowsTotal"]
        pagina += 1
        if not lote or len(items) >= total:
            break
    if len(items) != total:
        raise ErrorFuente(f"SPLEY {nombre}: {len(items)} filas leídas, el API declara {total}")
    return items


def _paginar_lista_simple(cli: Cliente, corte: str, periodo: int, recurso: str, camara: str, contrato: str) -> list[dict]:
    """Dictámenes y autógrafas: `data` es una lista y cada elemento trae `rowsTotal`."""
    url = f"{config.API_SPLEY}/{recurso}/lista-con-filtro"
    items: list[dict] = []
    pagina = 0
    while True:
        cuerpo = {"perParId": periodo, "codTipoParl": camara, "pageSize": TAM_PAGINA, "rowStart": pagina * TAM_PAGINA}
        resp = cli.post_json(url, cuerpo)
        lote = resp.get("data") or []
        for x in lote:
            contratos.verificar(contrato, x, url)
        raw.guardar_json(f"{FUENTE}/{periodo}/{corte}/{recurso}_{camara}_p{pagina:03d}", resp, corte=corte,
                         fuente=FUENTE, url=f"{url} {json.dumps(cuerpo)}")
        items.extend(lote)
        total = lote[0]["rowsTotal"] if lote else len(items)
        pagina += 1
        if not lote or len(items) >= total:
            break
    return items


def descargar(corte: str, periodo: int = config.PERIODO_ACTUAL, autores: bool = True) -> dict:
    resumen: dict = {"corte": corte, "periodo": periodo}
    with Cliente() as cli:
        descargar_periodos(cli, corte)
        for c in _camaras(periodo):
            filtros = descargar_filtros(cli, corte, periodo, c)
            lista = _paginar_proyectos(cli, corte, periodo, f"lista_{c}", {"codTipoParl": c})
            r = {"listado": len(lista)}

            def por_grupo(g, c=c):
                return len(_paginar_proyectos(cli, corte, periodo, f"grupo_{c}_{g['id']}",
                                              {"codTipoParl": c, "grupoParlamentarioId": g["id"]}))

            def por_proponente(p, c=c):
                return len(_paginar_proyectos(cli, corte, periodo, f"proponente_{c}_{p['id']}",
                                              {"codTipoParl": c, "proponenteId": p["id"]}))

            def por_autor(a, c=c):
                return len(_paginar_proyectos(cli, corte, periodo, f"autor_{c}_{a['id']}_t1",
                                              {"codTipoParl": c, "congresistaId": a["id"], "tipoFirmanteId": 1}))

            r["con_bancada"] = sum(en_paralelo(por_grupo, filtros["gruposParlamentarios"]))
            r["con_proponente"] = sum(en_paralelo(por_proponente, filtros["proponentes"]))
            if autores:
                r["con_autor_principal"] = sum(en_paralelo(por_autor, filtros["autores"]))
            r["dictamenes"] = len(_paginar_lista_simple(cli, corte, periodo, "dictamen", c, "spley.dictamen"))
            r["autografas"] = len(_paginar_lista_simple(cli, corte, periodo, "autografa", c, "spley.autografa"))
            log.info("SPLEY %s %s: %s", periodo, c, r)
            resumen[c] = r
        resumen["solicitudes"] = cli.solicitudes
    return resumen
