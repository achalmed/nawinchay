#!/usr/bin/python3
"""tests/pilotar_banda.py — pilota la ventana de verdad con teclas de verdad y comprueba el enfoque de línea
(decisiones §2.14): la banda empieza arriba, ↑↓ la mueven, al llegar al borde corre la hoja, ←→ pasan de hoja y, sin
enfoque, las flechas vuelven a ser las del texto. No es un módulo de pytest: lo lanza `test_inmersivo.py` en un proceso
aparte con /usr/bin/python3 (el Qt con Kirigami), como las demás pruebas de ventana, sobre los LIBROS DE MUESTRA.

    /usr/bin/python3 tests/pilotar_banda.py <libro> [--texto]

Imprime una línea `clave=valor` por comprobación y `RESULTADO ok` o `RESULTADO fallo: …`.

Dos trampas que cuestan una tarde: `Keys.onPressed` solo salta en quien tiene el **foco activo**, así que sin dárselo a
nadie las flechas no llegan a ninguna parte; y una ventana sin pantalla no se dispone hasta que algo la dibuja, así que
sin `grabWindow()` el Flickable mide 0×0 y toda comprobación pasa sin comprobar nada.
"""

import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))

from nawinchay_app import aplicacion                                       # noqa: E402
from gui_comun.nucleo import Aplicacion                                    # noqa: E402
from gui_comun.qt import QMetaObject, QObject, QTimer                      # noqa: E402
from PySide6.QtCore import Q_ARG, QEvent, Qt                              # noqa: E402
from PySide6.QtGui import QGuiApplication, QKeyEvent                      # noqa: E402

ANCHO, ALTO = 1440, 900
faltas: list[str] = []


def exigir(condicion: bool, queja: str) -> None:
    if not condicion:
        faltas.append(queja)


def main() -> int:
    libro = sys.argv[1]
    texto_corrido = "--texto" in sys.argv[2:]

    app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
    piezas = aplicacion.construir(app)
    lector, biblioteca = piezas["lector"], piezas["biblioteca"]
    if not app.cargar(aplicacion.QML_DIR / "Main.qml"):
        print("RESULTADO fallo: el QML no cargó")
        return 1
    raiz = app.motor.rootObjects()[0]
    raiz.setProperty("width", ANCHO)
    raiz.setProperty("height", ALTO)
    raiz.setProperty("visible", True)

    def bombear(veces: int = 30) -> None:
        """Bombea eventos y fuerza un dibujado: sin render, Qt no dispone la ventana y todo mediría 0."""
        for _ in range(veces):
            app.app.processEvents()
        ventana = app.ventana()
        if ventana is not None:
            ventana.grabWindow()
        for _ in range(5):
            app.app.processEvents()

    def tecla(key) -> None:
        for ev in (QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier),
                   QKeyEvent(QEvent.Type.KeyRelease, key, Qt.KeyboardModifier.NoModifier)):
            QGuiApplication.sendEvent(raiz, ev)
        bombear()

    def correr() -> None:
        try:
            biblioteca.abrirRuta.emit(libro)          # como un clic en la Biblioteca: el QML navega al lector
            bombear(80)
            if texto_corrido:
                lector.fijarModoTexto(True)
                bombear(60)
            lector.fijarEnfoqueLineas(3)
            bombear(60)

            # el lector de flujo que de verdad se ve (el QML instancia también el del otro formato, con 0×0)
            flujos = [h for h in raiz.findChildren(QObject) if h.metaObject().className().startswith("LectorFlujo")]
            flujo = max(flujos, key=lambda f: f.property("height") or 0)
            edits = [h for h in flujo.findChildren(QObject) if h.metaObject().className().startswith("QQuickTextEdit")]
            edit = max(edits, key=lambda e: len(e.property("text") or ""))
            alto, contenido = flujo.property("height"), flujo.property("contentHeight")
            print(f"vista={alto:.0f}x{flujo.property('width'):.0f} contenido={contenido:.0f}")
            exigir(alto > 100, f"la ventana no se dispuso (la vista mide {alto})")

            # el teclado sin pedir un clic, y la banda arriba
            print(f"foco_del_texto={edit.property('activeFocus')}")
            exigir(bool(edit.property("activeFocus")), "al encender el enfoque, el texto no se quedó con el teclado: "
                                                       "las flechas no llegarían hasta que se hiciera clic")
            print(f"banda_al_empezar={flujo.property('bandaManual'):.0f}")
            exigir(flujo.property("bandaManual") == 0, "la banda no empieza arriba")

            # ↓ baja la banda sin mover la hoja
            paso = None
            for i in range(3):
                antes, antes_y = flujo.property("bandaManual"), flujo.property("contentY")
                tecla(Qt.Key.Key_Down)
                avance = flujo.property("bandaManual") - antes
                print(f"abajo_{i + 1}={avance:.1f} contentY={flujo.property('contentY'):.1f}")
                exigir(avance > 10, f"↓ #{i + 1} no bajó la banda ({avance:.1f} px)")
                exigir(abs(flujo.property("contentY") - antes_y) < 1, f"↓ #{i + 1} movió la hoja antes del borde")
                paso = avance if paso is None else paso
                exigir(abs(avance - paso) < 1, "los pasos de la banda no son iguales")

            # al llegar al borde, es la hoja la que corre y la banda se queda pegada abajo
            for _ in range(25):
                tecla(Qt.Key.Key_Down)
            banda, y = flujo.property("bandaManual"), flujo.property("contentY")
            tope = max(0.0, contenido - alto)
            print(f"banda_abajo={banda:.1f} contentY={y:.1f} tope={tope:.1f}")
            exigir(banda + paso <= alto + 1, f"la banda se salió de la vista ({banda:.1f} + {paso:.1f} > {alto:.0f})")
            if tope > paso:
                exigir(y > 1, "con la banda al fondo, la hoja no corrió")
            exigir(y <= tope + 1, f"la hoja corrió más allá del tope ({y:.1f} > {tope:.1f})")

            # ↑ vuelve
            antes = flujo.property("bandaManual")
            tecla(Qt.Key.Key_Up)
            print(f"arriba={antes - flujo.property('bandaManual'):.1f}")
            exigir(flujo.property("bandaManual") < antes or flujo.property("contentY") < y, "↑ no subió nada")

            # ←→ pasan de hoja (o de capítulo) y la banda vuelve arriba
            unidad = lector.unidad
            tecla(Qt.Key.Key_Right)
            bombear(60)
            print(f"derecha={unidad}->{lector.unidad} banda={flujo.property('bandaManual'):.0f}")
            exigir(lector.unidad == unidad + 1, f"→ no pasó de hoja ({unidad} → {lector.unidad})")
            exigir(flujo.property("bandaManual") == 0, "al pasar de hoja la banda no volvió arriba")
            tecla(Qt.Key.Key_Left)
            bombear(60)
            print(f"izquierda=->{lector.unidad}")
            exigir(lector.unidad == unidad, f"← no volvió ({lector.unidad} ≠ {unidad})")

            # el clic pone la banda donde se pincha
            flujo.setProperty("contentY", 0.0)
            flujo.setProperty("bandaManual", 0.0)
            bombear(20)
            QMetaObject.invokeMethod(flujo, "ponerBandaEn", Q_ARG("QVariant", 400.0))
            bombear()
            puesta = flujo.property("bandaManual")
            print(f"clic_en_400={puesta:.1f}")
            exigir(300 < puesta < 400, f"el clic no llevó la banda a su renglón ({puesta:.1f})")

            # sin enfoque, las flechas son las del texto de siempre
            lector.fijarEnfoqueLineas(0)
            bombear(40)
            unidad = lector.unidad
            tecla(Qt.Key.Key_Right)
            bombear(40)
            print(f"sin_enfoque_derecha={unidad}->{lector.unidad}")
            exigir(lector.unidad == unidad, "sin enfoque, → se llevó la hoja")
        except Exception as e:                               # una excepción aquí es un fallo de la prueba, no un cuelgue
            faltas.append(f"{type(e).__name__}: {e}")
        finally:
            print("RESULTADO " + ("ok" if not faltas else "fallo: " + " · ".join(faltas)))
            app.app.quit()

    QTimer.singleShot(900, correr)
    app.app.exec()
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
