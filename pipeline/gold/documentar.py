"""Genera docs/indicadores.md desde el registro único de definiciones.

Se ejecuta en cada corrida de gold para que la documentación no se aparte del
código. No editar docs/indicadores.md a mano.
"""
from __future__ import annotations

from .. import config
from .definiciones import AVISO_BICAMERAL, INDICADORES


def escribir() -> int:
    lineas = [
        "# Indicadores",
        "",
        "<!-- Archivo generado por pipeline/gold/documentar.py desde pipeline/gold/definiciones.py. No editar a mano. -->",
        "",
        "Cada indicador del tablero tiene una definición exacta, una fuente y un enlace al registro oficial. "
        "Cambiar la definición de un indicador ya publicado requiere consultarlo antes y subir su versión.",
        "",
        f"> {AVISO_BICAMERAL}",
        "",
        "| Id | Indicador | Unidad | Versión |",
        "|---|---|---|---|",
    ]
    for i, d in INDICADORES.items():
        lineas.append(f"| [{i}](#{i.lower()}) | {d['titulo']} | {d['unidad']} | {d['version']} |")
    for i, d in INDICADORES.items():
        lineas += ["", f"## {i}", "", f"**{d['titulo']}**", "", f"- **Definición:** {d['definicion']}",
                   f"- **Unidad:** {d['unidad']}", f"- **Fuente:** {d['fuente']} ({d['url']})",
                   f"- **Desagregaciones:** {'; '.join(d['desagregaciones'])}"]
        if d.get("medidas"):
            lineas.append("- **Medidas:**")
            for k, v in d["medidas"].items():
                fuente = d.get("fuentes_medida", {}).get(k)
                lineas.append(f"  - **{k}:** {v}" + (f" Fuente: {fuente[0]} ({fuente[1]})." if fuente else ""))
        if d["notas"]:
            lineas.append("- **Notas:**")
            lineas += [f"  - {n}" for n in d["notas"]]
        lineas.append(f"- **Versión:** {d['version']}")
    ruta = config.ROOT / "docs" / "indicadores.md"
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
    return len(INDICADORES)
