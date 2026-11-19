"""tests/test_ventana.py — la ventana (con /usr/bin/python3, el Qt con Kirigami, sin pantalla) arranca vacía y con cada
libro de muestra; el QML no trae colores, fuentes ni radios propios (los de las intenciones llegan como datos) y cada
botón sin texto se nombra para el lector de pantalla."""

import os
import re
import subprocess
from pathlib import Path

import pytest

STUDIO = Path(__file__).resolve().parents[1] / "studio"
QML = STUDIO / "nawinchay_app" / "qml"
PYTHON_SISTEMA = "/usr/bin/python3"


def _humo(*args):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", GUI_COMUN_SIN_NOTIFICACIONES="1")
    r = subprocess.run([PYTHON_SISTEMA, str(STUDIO / "main.py"), *map(str, args), "--smoke"], env=env, capture_output=True,
                       text=True, timeout=120)
    errores = [l for l in (r.stdout + r.stderr).splitlines() if re.search(r"\.qml:\d+|TypeError|ReferenceError|Traceback", l)]
    return r.returncode, errores


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
@pytest.mark.parametrize("libro", [None, "pdf", "epub", "md"])
def test_la_ventana_arranca(libros, libro):
    codigo, errores = _humo(*([libros[libro]] if libro else []))
    assert codigo == 0 and not errores, errores


def test_qml_sin_colores_ni_fuentes_propios():
    for qml in QML.rglob("*.qml"):
        texto = qml.read_text(encoding="utf-8")
        assert not re.search(r'"#[0-9a-fA-F]{3,8}"|Qt\.rgba|Qt\.hsla|font\.family', texto), qml.name


def test_botones_sin_texto_con_nombre_accesible():
    for qml in QML.rglob("*.qml"):
        texto = qml.read_text(encoding="utf-8")
        for bloque in re.findall(r"(?:ToolButton|RoundButton)\s*\{(.*?)\n\s{0,16}\}", texto, flags=re.S):
            if "text:" not in bloque.split("contentItem")[0]:
                assert "Accessible.name" in bloque, f"{qml.name}: botón sin texto ni Accessible.name"


def test_tipos_qml_no_tapan_los_de_gui_comun():
    base = Path(__file__).resolve().parents[2] / "gui-comun" / "gui_comun" / "qml" / "GuiComun"
    if not base.is_dir():
        pytest.skip("gui-comun no está junto a este repo")
    propios = {q.stem for q in (QML / "componentes").glob("*.qml")}
    assert not propios & {q.stem for q in base.glob("*.qml")}
