"""Descarga de mociones desde el API público de SMOCIONES (solo lectura).

Endpoints usados (verificados el 11/12/2026, ver docs/fuentes.md):
- GET  /general/info-filtros-lista-mociones/{camara}/{periodo}  catálogos y padrón de congresistas
- POST /mocion/lista-con-filtros                                listado paginado
- GET  /mocion/lista-con-filtros/exporta/{base64(filtro)}       reporte Excel oficial "Listado de mociones"
- GET  /mocion/{camara}/{periodo}/{numero}                      detalle con firmantes y seguimientos

Descarga incremental: el detalle solo se pide para mociones nuevas, con estado distinto
al de la última copia, o cuya última copia tiene más de DIAS_REVISION días.
"""
from __future__ import annotations

import base64
import json
import logging
from datetime import datetime
from pathlib import Path

from .. import config, contratos, raw
from ..http import Cliente, ErrorFuente, en_paralelo

log = logging.getLogger("pipeline.smociones")

FUENTE = "smociones"
CAMARAS = ("D", "S")
TAM_PAGINA = 100  # el API rechaza pageSize > 100
DIAS_REVISION = 7


def _filtro_b64(filtro: dict) -> str:
    return base64.b64encode(json.dumps(filtro, separators=(",", ":")).encode()).decode()


def descargar_filtros(cli: Cliente, corte: str, periodo: int) -> dict:
    salida = {}
    for c in CAMARAS:
        url = f"{config.API_SMOCIONES}/general/info-filtros-lista-mociones/{c}/{periodo}"
        resp = cli.get_json(url)
        data = resp["data"]
        for x in data["congresistas"]:
            contratos.verificar("smociones.congresista", x, url)
        for x in data["gruposParlamentarios"]:
            contratos.verificar("smociones.grupo", x, url)
        for x in data["tiposMociones"]:
            contratos.verificar("smociones.tipo", x, url)
        for x in data["estadosMociones"]:
            contratos.verificar("smociones.estado", x, url)
        raw.guardar_json(f"{FUENTE}/{periodo}/filtros/{corte}/filtros_{c}", resp, corte=corte, fuente=FUENTE, url=url)
        salida[c] = data
    return salida


def descargar_lista(cli: Cliente, corte: str, camara: str, periodo: int) -> list[dict]:
    url = f"{config.API_SMOCIONES}/mocion/lista-con-filtros"
    items: list[dict] = []
    pagina = 0
    while True:
        cuerpo = {"codTipoParl": camara, "perParId": periodo, "pageSize": TAM_PAGINA, "rowStart": pagina * TAM_PAGINA}
        resp = cli.post_json(url, cuerpo)
        data = resp["data"]
        lote = data["mociones"]
        for x in lote:
            contratos.verificar("smociones.lista", x, url)
        raw.guardar_json(f"{FUENTE}/{periodo}/listas/{corte}/lista_{camara}_p{pagina:03d}", resp, corte=corte,
                         fuente=FUENTE, url=f"{url} {json.dumps(cuerpo)}")
        items.extend(lote)
        total = data["rowsTotal"]
        pagina += 1
        if not lote or len(items) >= total:
            break
    if len(items) != total:
        raise ErrorFuente(f"Listado de mociones {camara}: {len(items)} filas leídas, el API declara {total}")
    log.info("Mociones %s %s: %s en el listado", camara, periodo, total)
    return items


def descargar_reporte_excel(cli: Cliente, corte: str, camara: str, periodo: int) -> Path | None:
    filtro = {"codTipoParl": camara, "perParId": periodo, "exportType": 2}
    url = f"{config.API_SMOCIONES}/mocion/lista-con-filtros/exporta/{_filtro_b64(filtro)}"
    datos, tipo = cli.get_bytes(url)
    if not datos.startswith(b"PK"):
        log.warning("El reporte Excel de mociones %s no llegó como .xlsx (%s): %s", camara, tipo, datos[:200])
        return None
    return raw.guardar_bytes(f"{FUENTE}/{periodo}/reportes/{corte}/listado_mociones_{camara}.xlsx", datos,
                             corte=corte, fuente=FUENTE, url=url)


def reporte_del_mes(camara: str, periodo: int, corte: str) -> bool:
    """¿Ya hay un reporte Excel de esta cámara descargado en el mismo mes del corte?

    El reporte repite el listado (que sí se baja en cada corte) y solo sirve para validar el total
    contra la exportación oficial; como ya viene comprimido (.xlsx), es casi la mitad de lo que crece
    la rama `datos` en cada corte. Se baja una vez al mes (docs/decisiones/0003-almacenamiento-y-frecuencia.md).
    """
    if config.REPORTE_EXCEL != "mensual":
        return False
    sufijo = f"/{periodo}/reportes/"
    nombre = f"listado_mociones_{camara}.xlsx"
    return any(r["corte_id"][:7] == corte[:7] and sufijo in r["archivo"] and r["archivo"].endswith(nombre)
               for r in raw.manifiesto() if r["fuente"] == FUENTE)


def _dir_detalle(camara: str, periodo: int, numero: int) -> Path:
    return config.RAW / FUENTE / str(periodo) / "detalle" / camara / f"{numero:05d}"


def ultima_copia_detalle(camara: str, periodo: int, numero: int) -> Path | None:
    d = _dir_detalle(camara, periodo, numero)
    if not d.exists():
        return None
    copias = sorted(d.glob("*.json.gz"))
    return copias[-1] if copias else None


def _necesita_detalle(item: dict, camara: str, periodo: int, completo: bool, ahora: datetime) -> bool:
    if completo:
        return True
    copia = ultima_copia_detalle(camara, periodo, item["mocionNum"])
    if copia is None:
        return True
    corte_copia = copia.name.split(".")[0]
    fecha = datetime.strptime(corte_copia, "%Y-%m-%dT%H%M").replace(tzinfo=config.TZ)
    if (ahora - fecha).days >= DIAS_REVISION:
        return True
    previo = raw.leer_json(copia)["data"]
    return previo.get("desEstadoMocion") != item.get("desEstadoMocion")


def descargar_detalle(cli: Cliente, corte: str, camara: str, periodo: int, numero: int) -> bool:
    url = f"{config.API_SMOCIONES}/mocion/{camara}/{periodo}/{numero}"
    resp = cli.get_json(url)
    if resp is None or not resp.get("data"):
        log.warning("Moción %s/%s/%s sin detalle (404 o vacía)", camara, periodo, numero)
        return False
    d = resp["data"]
    contratos.verificar("smociones.detalle", d, url)
    for f in d["firmantes"] or []:
        contratos.verificar("smociones.firmante", f, url)
    for s in d["seguimientos"] or []:
        contratos.verificar("smociones.seguimiento", s, url)
        for a in s.get("adjuntos") or []:
            contratos.verificar("smociones.adjunto", a, url)
    destino = _dir_detalle(camara, periodo, numero).relative_to(config.RAW).as_posix()
    raw.guardar_json(f"{destino}/{corte}", resp, corte=corte, fuente=FUENTE, url=url)
    return True


def descargar(corte: str, periodo: int = config.PERIODO_ACTUAL, completo: bool = False) -> dict:
    """Descarga filtros, listado, reporte Excel y detalles incrementales. Devuelve un resumen."""
    resumen: dict = {"corte": corte, "periodo": periodo}
    ahora = config.ahora()
    with Cliente() as cli:
        descargar_filtros(cli, corte, periodo)
        for c in CAMARAS:
            lista = descargar_lista(cli, corte, c, periodo)
            if reporte_del_mes(c, periodo, corte):
                log.info("Reporte Excel de %s: ya hay uno de este mes; no se vuelve a bajar", c)
            else:
                try:
                    descargar_reporte_excel(cli, corte, c, periodo)
                except ErrorFuente as e:
                    log.warning("No se pudo bajar el reporte Excel de %s: %s", c, e)
            pendientes = [x["mocionNum"] for x in lista if _necesita_detalle(x, c, periodo, completo, ahora)]
            log.info("Mociones %s: %s de %s requieren detalle", c, len(pendientes), len(lista))
            ok = en_paralelo(lambda n, c=c: descargar_detalle(cli, corte, c, periodo, n), pendientes)
            resumen[c] = {"listado": len(lista), "detalles_descargados": sum(ok), "detalles_fallidos": len(ok) - sum(ok)}
        resumen["solicitudes"] = cli.solicitudes
    return resumen


