"""controladores/biblioteca.py — la portada: lo que se está leyendo (en cualquier lector, según la base de lectura) y lo
abierto aquí hace poco. Solo lee: la base, por `consulta.en_curso`; la ruta de un libro de Calibre, por el resolutor
único `core/py-common/biblioteca.py` (de solo lectura); los recientes, de `<datos>/recientes.json`.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

from gui_comun.qt import Property, QObject, Signal, Slot

from nawinchay_app import entorno
from nawinchay_app.anotaciones import NOMBRES_ORIGEN, ahora

MAX_RECIENTES = 30
FORMATOS = (".pdf", ".epub", ".md", ".markdown")


def _resolutor_calibre():
    env = entorno.core_env()
    ruta = Path(getattr(env, "PY_COMMON", "") or "") / "biblioteca.py" if env else None
    if ruta is None or not ruta.is_file():
        return None
    s = importlib.util.spec_from_file_location("nawinchay_biblioteca_calibre", ruta)
    m = importlib.util.module_from_spec(s)
    try:
        s.loader.exec_module(m)
    except Exception:              # sin core/env o sin metadata.db: la portada sigue con los recientes
        return None
    return m


def ruta_de_calibre(calibre_id: int) -> Path | None:
    """El archivo de lectura de un libro de Calibre (PDF antes que EPUB), o None."""
    m = _resolutor_calibre()
    if m is None:
        return None
    for formato in ("PDF", "EPUB"):
        try:
            p = m.ruta(int(calibre_id), formato)
        except Exception:
            p = None
        if p:
            return Path(p)
    return None


def _ruta_recientes() -> Path:
    return entorno.datos_dir() / "recientes.json"


def leer_recientes() -> list[dict]:
    try:
        return json.loads(_ruta_recientes().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def apuntar_reciente(ruta: str, titulo: str, autores: str, formato: str, fraccion: float) -> None:
    lista = [r for r in leer_recientes() if r.get("ruta") != str(ruta)]
    lista.insert(0, {"ruta": str(ruta), "titulo": titulo, "autores": autores, "formato": formato,
                     "fraccion": round(float(fraccion or 0), 4), "ultima": ahora()})
    destino = _ruta_recientes()
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(lista[:MAX_RECIENTES], ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, destino)


class Biblioteca(QObject):
    cambiado = Signal()
    abrirRuta = Signal(str)
    aviso = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._en_curso: list[dict] = []
        self._recientes: list[dict] = []
        self._resumen = ""

    @Property("QVariantList", notify=cambiado)
    def enCurso(self):
        return self._en_curso

    @Property("QVariantList", notify=cambiado)
    def recientes(self):
        return self._recientes

    @Property(str, notify=cambiado)
    def resumen(self):
        return self._resumen

    @Slot()
    def recargar(self) -> None:
        recientes = []
        for r in leer_recientes():
            existe = Path(r.get("ruta", "")).is_file()
            icono = {"epub": "application-epub+zip", "md": "text-markdown", "markdown": "text-markdown"}.get(r.get("formato"), "application-pdf")
            recientes.append(dict(r, existe=existe, icono=icono, porcentaje=int(round((r.get("fraccion") or 0) * 100)),
                                  detalle=" · ".join(x for x in (r.get("autores", ""), (r.get("formato") or "").upper(),
                                                                 "" if existe else "el archivo ya no está") if x)))
        self._recientes = recientes
        en_curso = []
        try:
            _base, consulta, _b = entorno.lectura_base()
            for f in consulta.en_curso(limite=8):
                nombre = "Ñawinchay" if f["origen"] == "nawinchay" else NOMBRES_ORIGEN.get(f["origen"], f["origen"])
                en_curso.append(dict(f, detalle=" · ".join(x for x in (f.get("autores", ""), f"{f['porcentaje']} % en {nombre}") if x)))
        except Exception as e:          # sin base de lectura: la portada sigue con los recientes
            self._resumen = f"La base de lectura no se pudo leer: {e}"
        else:
            self._resumen = f"{len(en_curso)} en curso · {len(recientes)} recientes"
        self._en_curso = en_curso
        self.cambiado.emit()

    @Slot(str)
    def abrirReciente(self, ruta: str) -> None:
        if Path(ruta).is_file():
            self.abrirRuta.emit(ruta)
        else:
            self.aviso.emit("El archivo ya no está en esa ruta; ábralo de nuevo con «Abrir…».", "pista")

    @Slot(int)
    def abrirDeCalibre(self, calibre_id: int) -> None:
        ruta = ruta_de_calibre(calibre_id)
        if ruta is None:
            self.aviso.emit(f"El libro {calibre_id} no tiene PDF ni EPUB en Calibre.", "aviso")
            return
        self.abrirRuta.emit(str(ruta))

    @Slot(str)
    def olvidarReciente(self, ruta: str) -> None:
        lista = [r for r in leer_recientes() if r.get("ruta") != ruta]
        destino = _ruta_recientes()
        if destino.exists():
            destino.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
        self.recargar()
