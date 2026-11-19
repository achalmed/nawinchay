"""tests/conftest.py — el entorno aislado de todas las pruebas: base de lectura, datos de Ñawinchay, respaldos de la
puerta y caché en carpetas temporales; una QGuiApplication sin pantalla; los libros de la muestra."""

import os
import sys
from pathlib import Path

import pytest

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))


@pytest.fixture(scope="session")
def app():
    from PySide6.QtGui import QGuiApplication
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture(autouse=True)
def aislado(tmp_path, monkeypatch):
    for clave, sub in (("LECTURA_DB", "base/lectura.sqlite"), ("NAWINCHAY_DATOS", "datos"), ("PUERTA_RESPALDOS", "respaldos"),
                       ("XDG_CACHE_HOME", "cache"), ("XDG_CONFIG_HOME", "config"), ("XDG_STATE_HOME", "estado")):
        destino = tmp_path / sub
        (destino.parent if clave == "LECTURA_DB" else destino).mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv(clave, str(destino))
    yield tmp_path


@pytest.fixture(scope="session")
def libros(tmp_path_factory, app):
    from nawinchay_app import muestra
    return muestra.crear(tmp_path_factory.mktemp("muestra"))
