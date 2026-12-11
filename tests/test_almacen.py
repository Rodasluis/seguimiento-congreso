"""Empaquetado de la capa raw para la rama `datos`: ida y vuelta sin pérdida."""
import gzip
import hashlib
import json

import pytest

from pipeline import almacen


def _registrar(raw, corte, archivo, datos_planos, comprimir=True):
    ruta = raw / archivo
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(gzip.compress(datos_planos, mtime=0) if comprimir else datos_planos)
    with open(raw / "manifiesto.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"corte_id": corte, "fuente": "prueba", "archivo": archivo, "url": "https://ejemplo",
                            "sha256": hashlib.sha256(datos_planos).hexdigest(), "bytes": ruta.stat().st_size}) + "\n")


@pytest.fixture
def raw(tmp_path):
    r = tmp_path / "raw"
    r.mkdir()
    pagina = json.dumps({"data": [{"id": i, "titulo": "PROPUESTA DE PRUEBA"} for i in range(200)]}).encode()
    _registrar(r, "2026-12-14T0600", "spley/2026/2026-12-14T0600/lista_D_p001.json.gz", pagina)
    _registrar(r, "2026-12-14T0600", "spley/2026/2026-12-14T0600/lista_D_p002.json.gz", pagina.replace(b"PRUEBA", b"OTRA"))
    _registrar(r, "2026-12-14T0600", "smociones/2026/reportes/2026-12-14T0600/listado.xlsx", b"PK\x03\x04binario", comprimir=False)
    return r


def test_ida_y_vuelta(raw, tmp_path):
    paq = tmp_path / "paquetes"
    r = almacen.empaquetar(raw, paq)
    assert r["paquetes_nuevos"] == 1 and r["archivos"] == 3 and not r["faltantes"]
    assert almacen.empaquetar(raw, paq)["paquetes_nuevos"] == 0  # nada nuevo: no reescribe

    destino = tmp_path / "restaurado"
    destino.mkdir()
    (destino / "manifiesto.jsonl").write_bytes((raw / "manifiesto.jsonl").read_bytes())
    assert almacen.restaurar(paq, destino)["restaurados"] == 3
    for linea in (raw / "manifiesto.jsonl").read_text(encoding="utf-8").splitlines():
        a = json.loads(linea)["archivo"]
        x, y = (raw / a).read_bytes(), (destino / a).read_bytes()
        if a.endswith(".gz"):
            x, y = gzip.decompress(x), gzip.decompress(y)
        assert x == y, a
    assert almacen.restaurar(paq, destino)["restaurados"] == 0  # no toca lo que ya existe


def test_paquete_adicional_y_determinismo(raw, tmp_path):
    paq = tmp_path / "paquetes"
    almacen.empaquetar(raw, paq)
    _registrar(raw, "2026-12-14T0600", "spley/2026/2026-12-14T0600/lista_D_p003.json.gz", b'{"data": []}')
    almacen.empaquetar(raw, paq)
    nombres = [p["paquete"] for p in almacen.indice(paq)]
    assert nombres == ["2026-12-14T0600.tar.xz", "2026-12-14T0600_2.tar.xz"]
    # mismo contenido, mismos bytes: volver a empaquetar desde cero da el mismo paquete
    otra = tmp_path / "otra"
    raw2 = tmp_path / "raw2"
    raw2.mkdir()
    lineas = (raw / "manifiesto.jsonl").read_text(encoding="utf-8").splitlines()[:3]
    (raw2 / "manifiesto.jsonl").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    for l in lineas:
        a = json.loads(l)["archivo"]
        (raw2 / a).parent.mkdir(parents=True, exist_ok=True)
        (raw2 / a).write_bytes((raw / a).read_bytes())
    almacen.empaquetar(raw2, otra)
    assert (otra / nombres[0]).read_bytes() == (paq / nombres[0]).read_bytes()


def test_paquete_danado_se_rechaza(raw, tmp_path):
    paq = tmp_path / "paquetes"
    almacen.empaquetar(raw, paq)
    (nombre,) = [p["paquete"] for p in almacen.indice(paq)]
    datos = bytearray((paq / nombre).read_bytes())
    datos[-20] ^= 0xFF
    (paq / nombre).write_bytes(bytes(datos))
    destino = tmp_path / "restaurado"
    destino.mkdir()
    with pytest.raises(ValueError, match="dañado"):
        almacen.restaurar(paq, destino)


def test_contenido_distinto_al_manifiesto_se_rechaza(raw, tmp_path):
    a = "spley/2026/2026-12-14T0600/lista_D_p001.json.gz"
    (raw / a).write_bytes(gzip.compress(b'{"alterado": true}', mtime=0))
    with pytest.raises(ValueError, match="manifiesto"):
        almacen.empaquetar(raw, tmp_path / "paquetes")
