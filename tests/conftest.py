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
                       ("XDG_CACHE_HOME", "cache"), ("XDG_CONFIG_HOME", "config"), ("XDG_STATE_HOME", "estado"),
                       ("REPASO_DB", "repaso/repaso.sqlite"), ("WRITING_DIR", "escritura"), ("BIBLIOTECA", "biblioteca"),
                       ("MESAS_DIR", "mesas"),
                       ("CALIBRE_DB", "biblioteca/metadata.db"), ("NOTES_DIR", "notas"),
                       ("CLASS_DIR", "docencia"), ("DATAFW_DIR", "datafw")):
        destino = tmp_path / sub
        (destino.parent if clave in ("LECTURA_DB", "REPASO_DB", "CALIBRE_DB") else destino).mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv(clave, str(destino))
    monkeypatch.setenv("QIR_BIBLIOTECA", str(tmp_path / "biblioteca"))
    yield tmp_path


@pytest.fixture(scope="session")
def libros(tmp_path_factory, app):
    from nawinchay_app import muestra
    return muestra.crear(tmp_path_factory.mktemp("muestra"))


@pytest.fixture
def escrito(aislado):
    """Un informe de muestra en el WRITING_DIR temporal que ya declara el libro 9001 (clave muestra2026capital)."""
    d = aislado / "escritura" / "reports" / "2026-11-19-informe-de-muestra"
    (d / "fuentes" / "fichas").mkdir(parents=True)
    (d / "proyecto.yaml").write_text("titulo: Informe de muestra sobre capital humano\ntipo: informe\n", encoding="utf-8")
    (d / "informe.tex").write_text("\\documentclass{article}\n\\begin{document}\nTexto.\n\\end{document}\n", encoding="utf-8")
    (d / "fuentes" / "fuentes.yml").write_text("proyecto: 2026-11-19-informe-de-muestra\nfuentes:\n- calibre_id: 9001\n"
                                               "  zotero_key: ABCD1234\n  clave_bibtex: muestra2026capital\n  titulo: Capital humano\n"
                                               "  uso: marco\n", encoding="utf-8")
    (d / "references.bib").write_text("% calibre_id: 9001\n@book{muestra2026capital,\n  title = {Capital humano},\n}\n", encoding="utf-8")
    return d


@pytest.fixture
def libro_en_calibre(libros, tmp_path):
    """El PDF de muestra en una carpeta con forma de Calibre: `(9001)` le da su calibre_id."""
    carpeta = tmp_path / "biblioteca" / "Muestra" / "Capital humano (9001)"
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / "Capital humano - Muestra.pdf"
    destino.write_bytes(libros["pdf"].read_bytes())
    return destino
