"""nawinchay_app/motor_markdown.py — un Markdown (notas, escritos, fichas) leído con el mismo motor de flujo que el EPUB:
`markdown_it` lo vuelve HTML (sin el HTML crudo del archivo) y `motor_epub.normalizar` lo deja para `QTextDocument`. Un
solo «capítulo»; el índice son sus títulos. Las anotaciones se ubican por su cita (pasaje, prefijo y sufijo), así que
sobreviven a una edición del archivo. Sin `markdown_it`, `QTextDocument.setMarkdown` hace lo mismo.
"""

from __future__ import annotations

import re
from pathlib import Path

from nawinchay_app import motor_epub

EXTENSIONES = (".md", ".markdown")


def a_html(texto: str) -> str:
    try:
        from markdown_it import MarkdownIt

        return MarkdownIt("commonmark", {"html": False}).enable("table").render(texto)
    except ImportError:
        from PySide6.QtGui import QTextDocument

        d = QTextDocument()
        d.setMarkdown(texto)
        return d.toHtml()


def titulos(texto: str) -> list[dict]:
    """Los títulos ATX (`#` a `###`) fuera de los bloques de código: el índice."""
    salida, en_codigo = [], False
    for linea in texto.splitlines():
        if linea.lstrip().startswith(("```", "~~~")):
            en_codigo = not en_codigo
            continue
        m = None if en_codigo else re.match(r"^(#{1,3})\s+(.+?)\s*#*\s*$", linea)
        if m:
            limpio = re.sub(r"[*_`]", "", m.group(2)).strip()
            salida.append({"titulo": limpio, "capitulo": 1, "nivel": len(m.group(1)), "buscar": limpio})
    return salida


def abrir(ruta: str | Path) -> motor_epub.LibroEpub:
    ruta = Path(ruta)
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    texto = re.sub(r"\A---\n.*?\n---\n", "", texto, flags=re.S)          # el frontmatter no se lee
    doc = motor_epub.arbol(f"<html><body>{a_html(texto)}</body></html>")
    html, nodos, largo, primer = motor_epub.normalizar(doc, 1, ruta.name)
    titulo = primer or ruta.stem
    cap = motor_epub.Capitulo(1, ruta.name, titulo, html, nodos, largo)
    return motor_epub.LibroEpub(ruta, titulo, [], "", [cap], titulos(texto) or [{"titulo": titulo, "capitulo": 1, "nivel": 1}])
