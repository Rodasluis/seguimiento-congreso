"""Cliente HTTP cortés para los servidores del Congreso.

- Máximo MAX_CONEXIONES solicitudes simultáneas (semáforo compartido).
- Reintentos con espera creciente ante 429, 5xx y errores de red.
- 401 y 403 no se reintentan ni se eluden: se registran en data/logs/bloqueos.jsonl
  y se lanza `Bloqueado` para que el llamador siga con otra fuente.
"""
from __future__ import annotations

import json
import logging
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Iterable

import httpx

from . import config

log = logging.getLogger("pipeline.http")

_semaforo = threading.BoundedSemaphore(config.MAX_CONEXIONES)
_lock_log = threading.Lock()


class Bloqueado(Exception):
    """El servidor negó el acceso (401/403/rechazo del cortafuegos). No se elude."""


class ErrorFuente(Exception):
    """La fuente respondió algo inesperado tras agotar los reintentos."""


def _registrar_bloqueo(url: str, codigo: int, cuerpo: str) -> None:
    linea = {
        "fecha_hora": config.ahora().isoformat(timespec="seconds"),
        "url": url,
        "http": codigo,
        "respuesta": cuerpo[:300],
    }
    with _lock_log:
        with open(config.LOGS / "bloqueos.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(linea, ensure_ascii=False) + "\n")
    log.warning("Bloqueo registrado (%s) en %s", codigo, url)


class Cliente:
    def __init__(self) -> None:
        self._http = httpx.Client(
            headers={"User-Agent": config.USER_AGENT, "Accept": "application/json, */*"},
            timeout=config.TIEMPO_ESPERA,
            limits=httpx.Limits(max_connections=config.MAX_CONEXIONES, max_keepalive_connections=config.MAX_CONEXIONES),
            follow_redirects=True,
        )
        self.solicitudes = 0

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "Cliente":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def solicitar(self, metodo: str, url: str, **kw: Any) -> httpx.Response:
        ultimo_error: Exception | None = None
        for intento in range(config.REINTENTOS + 1):
            with _semaforo:
                try:
                    r = self._http.request(metodo, url, **kw)
                    self.solicitudes += 1
                except (httpx.TransportError, httpx.TimeoutException) as e:  # red
                    ultimo_error = e
                    r = None
                finally:
                    time.sleep(config.PAUSA_ENTRE_SOLICITUDES)
            if r is not None:
                if r.status_code in (401, 403) or "requested URL was rejected" in r.text[:500]:
                    _registrar_bloqueo(url, r.status_code, r.text)
                    raise Bloqueado(f"{r.status_code} en {url}")
                if r.status_code == 429 or r.status_code >= 500:
                    ultimo_error = ErrorFuente(f"HTTP {r.status_code} en {url}")
                else:
                    return r
            espera = min(2 ** intento, 30) + random.uniform(0, 0.5)
            log.info("Reintento %s para %s en %.1f s (%s)", intento + 1, url, espera, ultimo_error)
            time.sleep(espera)
        raise ErrorFuente(f"Sin respuesta válida tras {config.REINTENTOS} reintentos: {url} ({ultimo_error})")

    def get_json(self, url: str, **kw: Any) -> Any:
        r = self.solicitar("GET", url, **kw)
        return self._json(r, url)

    def post_json(self, url: str, cuerpo: dict, **kw: Any) -> Any:
        r = self.solicitar("POST", url, json=cuerpo, **kw)
        return self._json(r, url)

    def get_bytes(self, url: str, **kw: Any) -> tuple[bytes, str]:
        r = self.solicitar("GET", url, **kw)
        if r.status_code != 200:
            raise ErrorFuente(f"HTTP {r.status_code} en {url}")
        return r.content, r.headers.get("content-type", "")

    @staticmethod
    def _json(r: httpx.Response, url: str) -> Any:
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            raise ErrorFuente(f"HTTP {r.status_code} en {url}: {r.text[:200]}")
        try:
            return r.json()
        except ValueError as e:
            raise ErrorFuente(f"Respuesta no JSON en {url}: {r.text[:200]}") from e


def en_paralelo(funcion: Callable[[Any], Any], elementos: Iterable[Any]) -> list[Any]:
    """Ejecuta `funcion` sobre los elementos con a lo sumo MAX_CONEXIONES hilos."""
    with ThreadPoolExecutor(max_workers=config.MAX_CONEXIONES) as ex:
        return list(ex.map(funcion, elementos))
