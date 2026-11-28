#!/usr/bin/python3
"""tests/pilotar_banda.py — pilota la ventana de verdad y comprueba el enfoque de línea (decisiones §2.14) con teclas
de verdad y con la voz andando. Dos escenarios:

    /usr/bin/python3 tests/pilotar_banda.py <libro> [--texto]          las flechas: la banda empieza arriba, ↑↓ la
        mueven, al llegar al borde corre la hoja, ←→ pasan de hoja y, sin enfoque, son las flechas del texto.
    /usr/bin/python3 tests/pilotar_banda.py <libro> --voz              la voz: la banda va a la frase que suena, no la
        tapa nunca y se queda en el centro de la vista mientras haya dónde desplazarse.

No es un módulo de pytest: lo lanza `test_inmersivo.py` en un proceso aparte con /usr/bin/python3 (el Qt con Kirigami),
como las demás pruebas de ventana, sobre los LIBROS DE MUESTRA. Imprime una línea `clave=valor` por comprobación y
`RESULTADO ok` o `RESULTADO fallo: …`.

Tres trampas que cuestan una tarde: `Keys.onPressed` solo salta en quien tiene el **foco activo**, así que sin dárselo a
nadie las flechas no llegan a ninguna parte; una ventana sin pantalla no se dispone hasta que algo la dibuja, así que
sin `grabWindow()` el Flickable mide 0×0 y toda comprobación pasa sin comprobar nada; y las animaciones tampoco avanzan
solas, así que para leer dónde está pintada la banda hay que apagar antes su `Behavior`.
"""

import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))

from nawinchay_app import aplicacion                                       # noqa: E402
from gui_comun.nucleo import Aplicacion                                    # noqa: E402
from gui_comun.qt import QMetaObject, QObject, QTimer, Signal              # noqa: E402
from PySide6.QtCore import Q_ARG, QEvent, Qt                              # noqa: E402
from PySide6.QtGui import QGuiApplication, QKeyEvent                      # noqa: E402

ANCHO, ALTO, ALTO_VOZ = 1440, 900, 420
faltas: list[str] = []


def exigir(condicion: bool, queja: str) -> None:
    if not condicion:
        faltas.append(queja)


class MotorFalso(QObject):
    """La voz sin motor y sin ruido: apunta lo que «dice» y la prueba la hace avanzar emitiendo `terminado`, que es lo
    que emite el motor de verdad cuando una frase acaba sola."""

    terminado = Signal()

    def __init__(self):
        super().__init__()
        self.dicho = []
        self.motivo = ""

    @property
    def disponible(self):
        return True

    def voces(self):
        return ["Spanish (Spain)"]

    def fijar_voz(self, nombre):
        pass

    def fijar_velocidad(self, v):
        pass

    def decir(self, texto):
        self.dicho.append(texto)

    def callar(self):
        pass


def main() -> int:
    libro = sys.argv[1]
    texto_corrido = "--texto" in sys.argv[2:]
    con_voz = "--voz" in sys.argv[2:]

    motor = MotorFalso() if con_voz else None
    app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
    piezas = aplicacion.construir(app, motor_voz=motor)
    lector, biblioteca, voz = piezas["lector"], piezas["biblioteca"], piezas["voz"]
    if not app.cargar(aplicacion.QML_DIR / "Main.qml"):
        print("RESULTADO fallo: el QML no cargó")
        return 1
    raiz = app.motor.rootObjects()[0]
    raiz.setProperty("width", ANCHO)
    # con la voz, una ventana **más baja que el capítulo**: así hay dónde desplazarse y se ve si la banda se centra
    raiz.setProperty("height", ALTO_VOZ if con_voz else ALTO)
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

    def sitio_del_tramo(flujo, edit, columna):
        """Dónde se ve la frase que suena, en coordenadas de la vista. Se mide **aquí**, con el cursor del TextEdit, y
        no se le pregunta al QML: preguntárselo sería repetir su propia cuenta y no comprobaría nada."""
        ini, fin = voz.tramoInicio, voz.tramoFin
        if ini < 0 or fin <= ini:
            return None
        edit.setProperty("cursorPosition", ini)
        primera = edit.property("cursorRectangle")
        edit.setProperty("cursorPosition", fin - 1)
        ultima = edit.property("cursorRectangle")
        desvio = (columna.property("y") or 0) + (edit.property("y") or 0) - flujo.property("contentY")
        return primera.y() + desvio, ultima.y() + ultima.height() + desvio

    def botones_de_la_banda(flujo):
        """Los dos botones ↑↓, en coordenadas de la **vista** (por su sitio en pantalla, no por su `y`: así se ve
        dónde se pintan de verdad). Hay que bajar por el árbol de Items: cuelgan de un contenedor propio dentro del
        Flickable, y los delegados de un Repeater no salen en `findChildren`. Se baja solo por ese contenedor: el
        árbol entero trae Items de Kirigami que ni siquiera responden a `metaObject`."""
        caja = next((c for c in flujo.childItems() if c.property("objectName") == "botonesBanda"), None)
        if caja is None:
            return []
        return sorted((b.mapToItem(flujo, 0, 0).y(), b.property("height")) for b in caja.childItems()
                      if b.metaObject().className().startswith("RoundButton"))   # el Repeater también es un Item

    def banda_pintada(flujo, velos):
        """La banda tal como se ve: lo que dejan libre los dos velos. El de arriba está siempre en `contentY`; el de
        abajo, más allá, porque la banda nunca mide cero."""
        cy = flujo.property("contentY")
        encima = min(velos, key=lambda r: r.property("y") or 0)
        debajo = max(velos, key=lambda r: r.property("y") or 0)
        return (encima.property("height") or 0), (debajo.property("y") or 0) - cy

    def revisar_la_voz(flujo, edit, alto) -> None:
        """La banda va a la frase que suena: no la tapa nunca, se queda en el centro mientras haya dónde desplazarse y
        baja con la voz cuando ya no lo hay (que es donde el autor la vio quedarse arriba, en su macroeconomía)."""
        velos = [r for r in flujo.findChildren(QObject)
                 if r.metaObject().className().startswith("QQuickRectangle") and (r.property("z") or 0) == 5]
        exigir(len(velos) == 2, f"no hallé los dos velos del enfoque (hallé {len(velos)})")
        if len(velos) != 2:
            return
        for b in flujo.findChildren(QObject):      # sin pantalla las animaciones no avanzan: la banda saldría a medias
            if b.metaObject().className().startswith("QQuickBehavior"):
                b.setProperty("enabled", False)
        columna = edit.parent()
        while lector.unidad > 1:            # desde el principio del libro: así hay capítulos que encadenar
            lector.paso(-1)
        bombear(40)
        voz.leerDesde(0)
        bombear(40)
        exigir(voz.activa, "la voz no arrancó")
        frases = centradas = al_final = 0
        for i in range(10):
            sitio = sitio_del_tramo(flujo, edit, columna)
            if sitio is None:
                break
            frases += 1
            arr, aba = sitio
            b1, b2 = banda_pintada(flujo, velos)
            centro = (alto - (b2 - b1)) / 2
            cy = flujo.property("contentY")
            # el tope se recalcula en cada vuelta: cada capítulo tiene su largo, y la voz los encadena
            tope = max(0.0, (flujo.property("contentHeight") or 0) - alto)
            print(f"frase_{i}=[{arr:.0f},{aba:.0f}] banda=[{b1:.0f},{b2:.0f}] contentY={cy:.0f}/{tope:.0f} centro={centro:.0f}")
            exigir(arr >= b1 - 1 and aba <= b2 + 1,
                   f"la frase {i} suena debajo del velo: [{arr:.0f},{aba:.0f}] fuera de la banda [{b1:.0f},{b2:.0f}]")
            if 1 < cy < tope - 1:                  # con sitio para desplazarse, la banda se queda en el centro
                centradas += 1
                exigir(abs(b1 - centro) < 2, f"la frase {i} no dejó la banda en el centro ({b1:.0f} ≠ {centro:.0f})")
            elif tope > 0 and cy >= tope - 1 and b1 > centro + 1:
                al_final += 1                      # al final del capítulo ya no hay desplazamiento: baja la banda
            motor.terminado.emit()
            bombear(40)
        # Los dos botones de la banda, con la hoja bajada. El fallo que esto fija: llevaban `contentY` sumado —como
        # los velos, que sí van en el contenido— y en cuanto se bajaba por la hoja se iban de la pantalla. Va en este
        # escenario y no en el de las flechas porque aquí la ventana es más baja que el capítulo y hay hoja que bajar.
        cy0 = flujo.property("contentY")
        antes_b = botones_de_la_banda(flujo)
        flujo.setProperty("contentY", cy0 + 60)
        bombear(20)
        corrio = abs(flujo.property("contentY") - cy0) > 1
        despues_b = botones_de_la_banda(flujo)
        flujo.setProperty("contentY", cy0)
        bombear(20)
        print(f"botones={[(round(y), round(h)) for y, h in antes_b]} tras_bajar={[round(y) for y, _h in despues_b]}")
        exigir(corrio, "la hoja no se pudo bajar: la comprobación de los botones no comprobó nada")
        exigir(len(antes_b) == 2, f"no hallé los dos botones de la banda (hallé {len(antes_b)})")
        exigir(antes_b == despues_b, "los botones de la banda se mueven con el desplazamiento: al bajar por la hoja "
                                     "se van fuera de la vista")
        exigir(all(0 <= y and y + h <= alto for y, h in antes_b),
               f"los botones de la banda caen fuera de la vista ({antes_b}, vista 0..{alto:.0f})")

        # «Leer» arranca donde está la banda, y moverla mientras habla mueve la lectura (lo pidió el autor: la voz se
        # le quedaba leyendo arriba mientras él bajaba el enfoque).
        voz.detener()
        while lector.unidad > 1:                    # el capítulo más largo de la muestra, que da sitio para bajar
            lector.paso(-1)
        lector.paso(1)
        bombear(40)
        flujo.setProperty("contentY", 0.0)
        QMetaObject.invokeMethod(flujo, "ponerBandaEn", Q_ARG("QVariant", 0.0))     # la banda arriba, como un clic
        bombear(30)
        for _ in range(2):                          # y dos bandas más abajo, con la voz callada
            QMetaObject.invokeMethod(flujo, "pasarBanda", Q_ARG("QVariant", 1))
            bombear(20)
        voz.leerSeleccion()
        bombear(30)
        primera = voz.tramoInicio
        exigir(primera > 0, "«Leer» no arrancó donde estaba la banda, dos bandas más abajo: arrancó en el "
                            "principio del capítulo")
        QMetaObject.invokeMethod(flujo, "pasarBanda", Q_ARG("QVariant", 1))
        bombear(40)
        print(f"leer_desde_la_banda={primera} tras_bajar={voz.tramoInicio} hablando={voz.hablando}")
        exigir(voz.hablando, "al mover la banda la voz se calló")
        exigir(voz.tramoInicio > primera, "bajar la banda mientras la voz habla no movió la lectura: la voz se queda "
                                          "leyendo arriba mientras el enfoque está abajo")
        print(f"frases={frases} centradas={centradas} al_final={al_final}")
        exigir(frases >= 6, f"la voz no avanzó lo bastante ({frases} frases)")
        exigir(centradas >= 1, "ninguna frase cayó con sitio para centrar: la prueba no comprobó el centro")
        exigir(al_final >= 1, "al acabarse el desplazamiento la banda no bajó a la frase: se queda arriba y la voz "
                              "sigue leyendo debajo del velo")

    def correr() -> None:
        try:
            biblioteca.abrirRuta.emit(libro)          # como un clic en la Biblioteca: el QML navega al lector
            bombear(80)
            if texto_corrido:
                lector.fijarVistaPdf("texto")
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
            if con_voz:
                revisar_la_voz(flujo, edit, alto)
                return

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
    app.cerrar()          # la ventana y el motor antes que lo expuesto; si no, cada ligadura viva grita al salir
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
