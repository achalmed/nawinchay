"""tests/test_barra.py — arrastrar la barra de desplazamiento de la hoja desplaza el libro y no cambia el ancho del margen
(2026-11-22, lo encontró el autor: la barra caía dentro de la franja con que el borde del margen recoge el ratón)."""

import json
import os
import subprocess
from pathlib import Path

import pytest

STUDIO = Path(__file__).resolve().parents[1] / "studio"
PYTHON_SISTEMA = "/usr/bin/python3"

GUION = r'''
import sys, time, json
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from nawinchay_app import aplicacion, muestra
from gui_comun.nucleo import Aplicacion
from PySide6.QtCore import QPointF, Qt, QEvent
from PySide6.QtGui import QMouseEvent, QGuiApplication

app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
libros = muestra.crear(Path(sys.argv[2]))
piezas = aplicacion.construir(app)
lector = piezas["lector"]
lector.fijarVolcarSolo(False)
assert lector.abrir(str(libros["pdf"]))
piezas["espacio"].fijarVista("lectura")
lector.fijarZoom(0)
assert app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0]
raiz.setProperty("width", 1400); raiz.setProperty("height", 900)

def esperar(ms):
    fin = time.time() + ms / 1000
    while time.time() < fin:
        app.app.processEvents(); time.sleep(0.01)
def items(i):
    yield i
    for h in i.childItems():
        yield from items(h)
def buscar(condicion, plazo=8000):                # espera a que la vista exista (sin un tiempo fijo)
    fin = time.time() + plazo / 1000
    while time.time() < fin:
        for o in items(raiz.contentItem()):
            if condicion(o):
                return o
        esperar(50)
    return None

hojas = buscar(lambda o: o.metaObject().className().startswith("QQuickListView") and o.property("contentHeight") > 2000 and o.property("visible"))
assert hojas is not None, "no está la lista de hojas"
division = buscar(lambda o: "SplitView" in o.metaObject().className() and o.property("visible"))
barra = buscar(lambda o: "ScrollBar" in o.metaObject().className() and o.property("orientation") == Qt.Orientation.Vertical
               and o.parentItem() in (hojas, hojas.parentItem()) and o.property("visible"))
assert barra is not None and division is not None
hojas.setProperty("contentY", 0.0); esperar(200)
anchos = lambda: [round(h.property("width")) for h in division.childItems()[0].childItems() if h.property("visible")]
antes, y0 = anchos(), hojas.property("contentY")
# el lado derecho de la barra (con el tema del autor la barra es fina: toda ella queda en ese lado)
p = barra.mapToScene(QPointF(barra.property("width") - 3, barra.property("height") * 0.05))
borde = hojas.mapToScene(QPointF(hojas.property("width") + 3, 0)).x()
def raton(tipo, q, boton, botones):
    QGuiApplication.sendEvent(raiz, QMouseEvent(tipo, q, q, q, boton, botones, Qt.KeyboardModifier.NoModifier))
IZQ, NADA = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
# llegar desde el margen, como se llega con el ratón: pasar sobre el borde (su franja crece a 12 px) y entrar a la barra
for x in (borde + 20, borde + 8, borde, (borde + p.x()) / 2, p.x()):
    raton(QEvent.Type.MouseMove, QPointF(x, p.y()), NADA, NADA); esperar(60)
raton(QEvent.Type.MouseButtonPress, p, IZQ, IZQ); esperar(50)
for i in range(1, 11):
    raton(QEvent.Type.MouseMove, QPointF(p.x() - 2 * i, p.y() + 30 * i), NADA, IZQ); esperar(20)
raton(QEvent.Type.MouseButtonRelease, QPointF(p.x() - 20, p.y() + 300), IZQ, NADA); esperar(200)
print("BARRA", json.dumps({"antes": antes, "despues": anchos(), "y0": y0, "y1": hojas.property("contentY")}))
lector.cerrar()
'''


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
def test_arrastrar_la_barra_desplaza_y_no_cambia_el_ancho(tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", GUI_COMUN_SIN_NOTIFICACIONES="1")
    r = subprocess.run([PYTHON_SISTEMA, "-c", GUION, str(STUDIO), str(tmp_path / "muestra")], env=env, capture_output=True,
                       text=True, timeout=120)
    linea = next((l for l in r.stdout.splitlines() if l.startswith("BARRA ")), "")
    assert r.returncode == 0 and linea, r.stdout + r.stderr[-3000:]
    d = json.loads(linea[6:])
    assert d["despues"] == d["antes"], d                 # el margen no cambió de ancho
    assert d["y1"] > d["y0"] + 100, d                    # y el libro sí se desplazó
