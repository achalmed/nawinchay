"""nawinchay_app/entorno.py — dónde está cada cosa: core/env.py (las rutas del espacio de trabajo), la base de lectura de
biblioteca-studio (`lectura_base`, la fuente única de verdad de subrayados, notas, progreso y horas) y la carpeta de
datos propia de Ñawinchay (el diario de cada libro: las posiciones exactas y lo que aún no se volcó a la base).

Nada de rutas de la máquina escritas aquí: `core/env.py` se encuentra subiendo carpetas (o por `CORE_DIR`) y de él
salen DOCS_ROOT y SCRIPTS_BIBLIOTECA; la base de lectura la resuelve su propio módulo (`LECTURA_DB` o el estado de
usuario). Las pruebas fijan `LECTURA_DB`, `NAWINCHAY_DATOS` y `SCRIPTS_BIBLIOTECA` a carpetas temporales.
"""

from __future__ import annotations

import importlib
import os
import sys
from functools import lru_cache
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
REPO = APP_DIR.parents[1]


@lru_cache(maxsize=1)
def core_env():
    """El módulo `core/env.py` del espacio de trabajo, o None si este repo vive fuera de él."""
    candidatos = [Path(os.environ["CORE_DIR"])] if os.environ.get("CORE_DIR") else []
    d = REPO
    while d != d.parent:
        candidatos.append(d / "core")
        d = d.parent
    for c in candidatos:
        if (c / "env.py").is_file():
            if str(c) not in sys.path:
                sys.path.insert(0, str(c))
            return importlib.import_module("env")
    return None


def scripts_biblioteca() -> Path | None:
    """La carpeta de biblioteca-studio (donde vive `lectura_base/`)."""
    if os.environ.get("SCRIPTS_BIBLIOTECA"):
        return Path(os.environ["SCRIPTS_BIBLIOTECA"])
    env = core_env()
    ruta = getattr(env, "SCRIPTS_BIBLIOTECA", None) if env else None
    return Path(ruta) if ruta else None


class SinBaseDeLectura(RuntimeError):
    """No se encontró `lectura_base` de biblioteca-studio: se puede leer, pero no anotar."""


@lru_cache(maxsize=1)
def lectura_base():
    """Los módulos de la base de lectura: (base, consulta, biblioteca). Se cargan desde biblioteca-studio, que sigue
    siendo el único que escribe la base (`base.importar`)."""
    bs = scripts_biblioteca()
    if bs is None or not (bs / "lectura_base" / "lib" / "base.py").is_file():
        raise SinBaseDeLectura("no se encontró biblioteca-studio/lectura_base (SCRIPTS_BIBLIOTECA en core/env)")
    if str(bs) not in sys.path:
        sys.path.insert(0, str(bs))
    core_env()                                     # base.py resuelve CALIBRE_DB y compañía por core/env.py
    base = importlib.import_module("lectura_base.lib.base")
    consulta = importlib.import_module("lectura_base.lib.consulta")
    biblioteca = importlib.import_module("lectura_base.lib.biblioteca")
    return base, consulta, biblioteca


def datos_dir() -> Path:
    """La carpeta de datos de Ñawinchay: `NAWINCHAY_DATOS` o `$XDG_DATA_HOME/nawinchay` (fuera de los repos, de Calibre y
    de Zotero). Guarda el diario de cada libro (`diario/<clave>.json`)."""
    if os.environ.get("NAWINCHAY_DATOS"):
        return Path(os.environ["NAWINCHAY_DATOS"])
    xdg = os.environ.get("XDG_DATA_HOME") or str(Path(os.path.expanduser("~")) / ".local" / "share")
    return Path(xdg) / "nawinchay"
