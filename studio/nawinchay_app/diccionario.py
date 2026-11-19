"""nawinchay_app/diccionario.py — definir una palabra sin red con los diccionarios StarDict de KOReader (los mismos que
usa en el lector físico: `~/.config/koreader/data/dict`) o de las carpetas habituales de StarDict; sin diccionarios, el
DLE de la RAE y Wikipedia en el navegador. Solo lee: nunca copia ni escribe un diccionario.

StarDict: `.ifo` (metadatos), `.idx` (palabra\\0, desplazamiento y largo en 32 bits big-endian; `idxoffsetbits=64` los
hace de 64) y `.dict` o `.dict.dz` (dictzip, que `gzip` lee entero). El índice de cada diccionario se carga una vez.
"""

from __future__ import annotations

import gzip
import html
import os
import re
import struct
import unicodedata
from pathlib import Path
from urllib.parse import quote


def carpetas() -> list[Path]:
    if os.environ.get("NAWINCHAY_DICCIONARIOS"):
        return [Path(p) for p in os.environ["NAWINCHAY_DICCIONARIOS"].split(os.pathsep) if p]
    casa = Path(os.path.expanduser("~"))
    xdg = Path(os.environ.get("XDG_DATA_HOME") or casa / ".local" / "share")
    return [casa / ".config" / "koreader" / "data" / "dict", xdg / "stardict" / "dic", casa / ".stardict" / "dic",
            Path("/usr/share/stardict/dic")]


def _llano(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


class Diccionario:
    def __init__(self, ifo: Path):
        self.ifo = ifo
        meta = {}
        for linea in ifo.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
            if "=" in linea:
                k, v = linea.split("=", 1)
                meta[k.strip()] = v.strip()
        self.nombre = meta.get("bookname") or ifo.stem
        self.tipo = meta.get("sametypesequence", "")
        self.bits64 = meta.get("idxoffsetbits") == "64"
        self._indice: dict[str, list[tuple[str, int, int]]] | None = None
        self._datos: bytes | None = None

    def _base(self, sufijo: str) -> Path | None:
        for s in (sufijo, sufijo + ".dz", sufijo + ".gz"):
            p = self.ifo.with_suffix(s)
            if p.exists():
                return p
        return None

    def _cargar(self) -> None:
        if self._indice is not None:
            return
        self._indice = {}
        idx = self._base(".idx")
        if idx is None:
            return
        datos = gzip.decompress(idx.read_bytes()) if idx.suffix in (".gz", ".dz") else idx.read_bytes()
        i, ancho = 0, (12 if self.bits64 else 8)
        while i < len(datos):
            fin = datos.index(b"\0", i)
            palabra = datos[i:fin].decode("utf-8", errors="replace")
            if self.bits64:
                off, largo = struct.unpack(">QI", datos[fin + 1:fin + 13])
            else:
                off, largo = struct.unpack(">II", datos[fin + 1:fin + 9])
            self._indice.setdefault(_llano(palabra), []).append((palabra, off, largo))
            i = fin + 1 + ancho

    def _texto(self, off: int, largo: int) -> str:
        if self._datos is None:
            d = self._base(".dict")
            self._datos = (gzip.decompress(d.read_bytes()) if d and d.suffix in (".dz", ".gz") else d.read_bytes()) if d else b""
        crudo = self._datos[off:off + largo]
        # con `sametypesequence`, el dato va solo; sin ella, cada dato empieza por su tipo (una letra)
        texto = (crudo if self.tipo else crudo[1:]).decode("utf-8", errors="replace").strip("\0")
        if "h" in self.tipo or "<" in texto:
            texto = html.unescape(re.sub(r"<br\s*/?>", "\n", texto))
            texto = re.sub(r"<[^>]+>", "", texto)
        return texto.strip()

    def buscar(self, palabra: str) -> list[dict]:
        self._cargar()
        return [{"diccionario": self.nombre, "palabra": p, "definicion": self._texto(o, l)} for p, o, l in (self._indice or {}).get(_llano(palabra), [])]


_CARGADOS: dict[Path, Diccionario] = {}


def diccionarios() -> list[Diccionario]:
    salida = []
    for c in carpetas():
        if c.is_dir():
            for ifo in sorted(c.rglob("*.ifo")):
                if ifo not in _CARGADOS:
                    _CARGADOS[ifo] = Diccionario(ifo)
                salida.append(_CARGADOS[ifo])
    return salida


def palabra_de(seleccion: str) -> str:
    """La palabra a definir: la selección sin signos; si es más de una, las primeras tres."""
    t = re.sub(r"[«»“”\"'¿?¡!.,;:()\[\]]", " ", seleccion or "")
    return " ".join(t.split()[:3])


def definir(seleccion: str) -> dict:
    palabra = palabra_de(seleccion)
    resultados = []
    for d in diccionarios():
        resultados += d.buscar(palabra)
        if not resultados and " " not in palabra and palabra.endswith("s"):
            resultados += d.buscar(palabra[:-1])          # el plural más simple
    return {"palabra": palabra, "resultados": resultados, "hayDiccionarios": bool(diccionarios()),
            "web": [{"nombre": "DLE (RAE)", "url": "https://dle.rae.es/" + quote(palabra)},
                    {"nombre": "Wikipedia", "url": "https://es.wikipedia.org/wiki/" + quote(palabra.replace(" ", "_"))}]}
