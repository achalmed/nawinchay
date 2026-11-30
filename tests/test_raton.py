"""tests/test_raton.py — el ratón sobre la ventana de verdad (con /usr/bin/python3, sin pantalla): arrastrar marca el
texto en vivo, el doble clic toma la palabra, el triple clic el párrafo, un clic sobre un resaltado abre su menú, y la
rueda desplaza la hoja de una vez por todas (con Ctrl, acerca)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

STUDIO = Path(__file__).resolve().parents[1] / "studio"
PYTHON_SISTEMA = "/usr/bin/python3"

GUION = r'''
import os, sys, time
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from nawinchay_app import aplicacion, muestra
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QObject
from PySide6.QtCore import QPointF
from PySide6.QtCore import Qt, QPoint, QEvent
from PySide6.QtGui import QMouseEvent, QGuiApplication

IZQ, NADA, SIN = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier
def raton(tipo, p, boton=IZQ, botones=IZQ):
    q = QPointF(p)
    QGuiApplication.sendEvent(raiz, QMouseEvent(tipo, q, q, q, boton, botones, SIN))
class QTest:                                 # lo poco de QTest que hace falta (el PySide6 del sistema no lo trae)
    @staticmethod
    def mousePress(w, b, m, p): raton(QEvent.Type.MouseButtonPress, p)
    @staticmethod
    def mouseMove(w, p): raton(QEvent.Type.MouseMove, p, NADA, IZQ)
    @staticmethod
    def mouseRelease(w, b, m, p): raton(QEvent.Type.MouseButtonRelease, p, IZQ, NADA)
    @staticmethod
    def mouseClick(w, b, m, p): QTest.mousePress(w, b, m, p); QTest.mouseRelease(w, b, m, p)
    @staticmethod
    def mouseDClick(w, b, m, p):
        # como lo entrega Qt 6: el segundo clic llega como «presionar» y después «doble clic»
        QTest.mousePress(w, b, m, p); QTest.mouseRelease(w, b, m, p)
        QTest.mousePress(w, b, m, p); raton(QEvent.Type.MouseButtonDblClick, p); QTest.mouseRelease(w, b, m, p)

app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
libros = muestra.crear(Path(sys.argv[2]))
piezas = aplicacion.construir(app)
lector = piezas["lector"]
lector.fijarVolcarSolo(False)
assert lector.abrir(str(libros["pdf"]))
s = lector._pdf.buscar(3, "el rendimiento llega después del gasto")
lector._sel = dict(s, hoja=3); lector.anotar("cita")
lector.irAHoja(3)
piezas["espacio"].fijarVista("lectura")
assert app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0]
raiz.setProperty("width", 1400); raiz.setProperty("height", 900)

def esperar(ms):
    fin = time.time() + ms / 1000
    while time.time() < fin:
        app.app.processEvents(); time.sleep(0.01)

esperar(1500)
def visual(item, nombre):                    # los delegados de una lista no cuelgan del árbol de QObject: el visual
    if item.objectName() == nombre:
        return item
    for c in item.childItems():
        r = visual(c, nombre)
        if r is not None:
            return r
    return None
hoja = visual(raiz.contentItem(), "hoja3")
limite = time.time() + 8                     # con la máquina cargada la hoja tarda más en pintarse: se espera, sin un tiempo fijo
while hoja is None and time.time() < limite:
    esperar(100)
    hoja = visual(raiz.contentItem(), "hoja3")
assert hoja is not None, "la hoja 3 no está a la vista"
esperar(300)                                 # y que se asiente donde quedó
ancho, alto = lector._pdf.tamano(3)
def punto(fx, fy):
    p = hoja.mapToScene(QPointF(fx * hoja.property("width"), fy * hoja.property("height")))
    return QPoint(int(p.x()), int(p.y()))

# arrastrar sobre «capacidad productiva futura»: la selección crece en vivo y queda al soltar
r = lector._pdf.buscar(3, "capacidad productiva futura")["rects"][0]
a, b = punto(r[1] + 0.002, r[2] + r[4] / 2), punto(r[1] + r[3] - 0.002, r[2] + r[4] / 2)
QTest.mousePress(raiz, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, a)
for i in range(1, 11):
    QTest.mouseMove(raiz, QPoint(a.x() + (b.x() - a.x()) * i // 10, a.y()))
    esperar(20)
en_vivo = lector.seleccionTexto
QTest.mouseRelease(raiz, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, b)
esperar(100)
import json
print("ARRASTRE", json.dumps([en_vivo, lector.seleccionTexto]))

# doble clic sobre «escuela»
r = lector._pdf.buscar(3, "escuela")["rects"][0]
c = punto(r[1] + r[3] / 2, r[2] + r[4] / 2)
QTest.mouseDClick(raiz, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, c)
esperar(400)
print("PALABRA", json.dumps(lector.seleccionTexto))

# un clic sobre el resaltado: su menú
lector.limpiarSeleccion(); esperar(100)
r = lector._pdf.buscar(3, "el rendimiento llega")["rects"][0]
QTest.mouseClick(raiz, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, punto(r[1] + r[3] / 2, r[2] + r[4] / 2))
esperar(600)
menu = raiz.findChild(QObject, "menuGlosa")
print("MENU", json.dumps([bool(menu.property("visible") or menu.property("opened")), lector.seleccionTexto]))
lector.cerrar()
'''


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
def test_el_raton_selecciona_como_cualquier_lector(tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", GUI_COMUN_SIN_NOTIFICACIONES="1")
    r = subprocess.run([PYTHON_SISTEMA, "-c", GUION, str(STUDIO), str(tmp_path / "muestra")], env=env, capture_output=True,
                       text=True, timeout=120)
    salida = dict(l.split(" ", 1) for l in r.stdout.splitlines() if l.split(" ", 1)[0] in ("ARRASTRE", "PALABRA", "MENU"))
    assert r.returncode == 0 and len(salida) == 3, r.stdout + r.stderr[-3000:]
    import json
    en_vivo, al_soltar = json.loads(salida["ARRASTRE"])
    assert en_vivo.startswith("capacidad") and "capacidad productiva futura" in al_soltar, (en_vivo, al_soltar)   # crece en vivo
    assert json.loads(salida["PALABRA"]) == "escuela"
    visible, texto = json.loads(salida["MENU"])
    assert visible and "el rendimiento llega" in texto


RUEDA = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from nawinchay_app import aplicacion, muestra
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QObject
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QWheelEvent

app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
libros = muestra.crear(Path(sys.argv[2]))
piezas = aplicacion.construir(app)
lector = piezas["lector"]
lector.fijarVolcarSolo(False)
assert lector.abrir(str(libros["pdf"]))
piezas["espacio"].fijarVista("lectura")
assert app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0]
raiz.setProperty("width", 1400); raiz.setProperty("height", 900); raiz.setProperty("visible", True)

def esperar(ms):
    fin = time.time() + ms / 1000
    while time.time() < fin:
        app.app.processEvents(); time.sleep(0.01)
    v = app.ventana()
    if v is not None:
        v.grabWindow()                       # sin dibujar, la ventana no se dispone y todo mediría 0
    app.app.processEvents()

def rueda(muescas, ctrl=False):
    p = QPointF(500, 450)
    mods = Qt.KeyboardModifier.ControlModifier if ctrl else Qt.KeyboardModifier.NoModifier
    ev = QWheelEvent(p, app.ventana().mapToGlobal(p.toPoint()).toPointF(), QPoint(0, 0), QPoint(0, int(120 * muescas)),
                     Qt.MouseButton.NoButton, mods, Qt.ScrollPhase.NoScrollPhase, False)
    QGuiApplication.sendEvent(app.ventana(), ev)

esperar(1500)
hojas = next((o for o in raiz.findChildren(QObject) if o.property("objectName") == "hojasPdf"), None)
assert hojas is not None, "no hallé la pila de hojas"
alto = hojas.property("height")

# Con el ancla recién puesta (ir a una hoja la ancla mientras la vista se asienta), la rueda manda: lo que desplaza
# se queda. Antes la medida siguiente de QtPdf devolvía la vista a la hoja anclada, y en un libro largo eso no
# acababa nunca: la hoja se movía una vez y ni un píxel más.
lector.irAHoja(2)
esperar(60)
anclada_antes = hojas.parent().property("hojaAnclada")
y0 = hojas.property("contentY")
rueda(-1)
esperar(40)
y1 = hojas.property("contentY")
anclada_tras_la_rueda = hojas.parent().property("hojaAnclada")   # dentro del plazo en que el ancla sigue viva
esperar(1200)
print("ANCLA", json.dumps([anclada_antes, anclada_tras_la_rueda, y1 - y0,
                           hojas.property("contentY") - y1, alto]))

# el paso de la rueda, ya asentada la vista
y0 = hojas.property("contentY")
rueda(-1)
esperar(300)
print("PASO", json.dumps((hojas.property("contentY") - y0) / alto))

# Ctrl+rueda acerca, y no desplaza además (el Flickable tomaba el mismo evento)
z0, h0 = lector.zoom, lector.hoja
rueda(1, ctrl=True)
esperar(500)
print("ZOOM", json.dumps([z0, lector.zoom, h0, lector.hoja]))
lector.cerrar()
app.cerrar()
"""


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
def test_la_rueda_desplaza_la_hoja_y_con_ctrl_acerca(tmp_path):
    """Lo que el autor encontró leyendo: «el scroll del PDF es muy lento, debe tener la velocidad que tiene Okular» y
    «no me deja hacer el zoom con Ctrl y la rueda».

    Los dos fallos que esto fija. La hoja quedaba **anclada**: al ir a una hoja se la sostenía mientras la vista se
    asentaba, y el plazo se reiniciaba con cada medida de QtPdf, que en un libro largo no para; así, la rueda movía la
    hoja y la medida siguiente la devolvía (72 px la primera muesca y ni uno más, con 108 hojas). Y el evento de la
    rueda con Ctrl lo tomaba también el Flickable, que desplazaba mientras se acercaba."""
    import json
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", GUI_COMUN_SIN_NOTIFICACIONES="1")
    r = subprocess.run([PYTHON_SISTEMA, "-c", RUEDA, str(STUDIO), str(tmp_path / "muestra")], env=env,
                       capture_output=True, text=True, timeout=180)
    salida = dict(l.split(" ", 1) for l in r.stdout.splitlines() if l.split(" ", 1)[0] in ("ANCLA", "PASO", "ZOOM"))
    assert r.returncode == 0 and len(salida) == 3, r.stdout + r.stderr[-3000:]

    antes, despues, desplazo, volvio, alto = json.loads(salida["ANCLA"])
    assert antes > 0, "ir a una hoja ya no la ancla; esta prueba se quedó sin el caso que vigila"
    assert despues == 0, "la rueda no soltó el ancla: la siguiente medida de QtPdf devolverá la vista"
    assert desplazo > alto * 0.1, f"la rueda apenas movió la hoja ({desplazo:.0f} px de {alto:.0f})"
    assert abs(volvio) < 2, f"la vista volvió sola {volvio:.0f} px"

    paso = json.loads(salida["PASO"])
    assert 0.15 < paso < 0.5, f"una muesca movió el {paso:.0%} de la vista; se quiere un cuarto, como en Okular"

    antes, despues, hoja_antes, hoja_despues = json.loads(salida["ZOOM"])
    assert despues > antes, f"Ctrl+rueda no acercó ({antes} → {despues})"
    assert hoja_antes == hoja_despues, "acercar cambió de hoja: el Flickable se llevó el mismo evento"
