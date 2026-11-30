#!/usr/bin/python3
"""tests/pilotar_paralelo.py — pilota la ventana de verdad y comprueba dos cosas que solo se ven con ella en pie:

    /usr/bin/python3 tests/pilotar_paralelo.py <libro.pdf>

1. **Leyendo en paralelo, desplazar el papel lleva el texto** (decisiones §2.15). Lo encontró el autor con el Manual
   de técnica legislativa: el papel iba por el índice y el texto seguía clavado en la hoja 1, que está vacía. Aquí se
   desplaza la pila de hojas como lo haría la rueda y se mira si el texto le sigue, de hoja y de renglón.
2. **La ventana no arma lo que no se mira**: de los siete paneles del margen solo nace el que se está viendo, y los
   demás nacen al elegirlos. Es lo que la hacía tardar en abrir.

No es un módulo de pytest: lo lanza `test_inmersivo.py` en un proceso aparte con /usr/bin/python3 (el Qt con Kirigami),
sobre los LIBROS DE MUESTRA. Imprime una línea `clave=valor` por comprobación y `RESULTADO ok` o `RESULTADO fallo: …`.

Las trampas son las de `pilotar_banda.py`, y una más: los vigías de las dos vistas esperan un respiro (50 ms el texto,
250 ms la hoja) antes de avisar, así que no basta con bombear eventos: hay que dejar pasar el tiempo de verdad.
"""

import sys
import time
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))

from nawinchay_app import aplicacion                                       # noqa: E402
from gui_comun.nucleo import Aplicacion                                    # noqa: E402
from gui_comun.qt import QObject                                           # noqa: E402

ANCHO, ALTO = 1440, 900
faltas: list[str] = []


def exigir(condicion: bool, queja: str) -> None:
    if not condicion:
        faltas.append(queja)


def main() -> int:
    libro = sys.argv[1]
    app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
    piezas = aplicacion.construir(app)
    lector, biblioteca, espacio = piezas["lector"], piezas["biblioteca"], piezas["espacio"]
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

    def esperar(ms: int) -> None:
        """Deja pasar el tiempo de verdad sin dormir la ventana: los vigías son Timers y no corren con processEvents."""
        fin = time.monotonic() + ms / 1000
        while time.monotonic() < fin:
            app.app.processEvents()
            time.sleep(0.005)
        bombear()

    def por_nombre(nombre: str):
        return next((o for o in raiz.findChildren(QObject) if o.property("objectName") == nombre), None)

    def hay_panel(clase: str) -> bool:
        """¿Está armado ese panel? Los tipos de QML llevan el nombre de su archivo en la clase (`PanelObra_QMLTYPE_7`)."""
        return any(o.metaObject().className().startswith(clase) for o in raiz.findChildren(QObject))

    # ------------------------------------------------------- la ventana no arma lo que no se mira
    exigir(not hay_panel("PanelObra"), "«Obra» nació sin que nadie lo mirara")
    exigir(not hay_panel("PanelGuia"), "«Guía» nació sin que nadie lo mirara")
    print(f"paneles_dormidos_al_abrir={not hay_panel('PanelObra') and not hay_panel('PanelGuia')}")

    biblioteca.abrirRuta.emit(libro)     # como un clic en la Biblioteca: el QML navega al lector
    bombear(60)
    exigir(lector.abierto, "el libro no se abrió")
    exigir(hay_panel("PanelGlosas"), "con el libro abierto no nació el panel que se está viendo")
    espacio.fijarPanel("obra")
    bombear(40)
    exigir(hay_panel("PanelObra"), "«Obra» no nació al elegirlo")
    print(f"panel_nace_al_elegirlo={hay_panel('PanelObra')}")
    espacio.fijarPanel("glosas")
    bombear(20)

    # ------------------------------------------------------- desplazar el papel lleva el texto
    lector.fijarVistaPdf("paralelo")
    bombear(60)
    esperar(500)
    hojas, flujo = por_nombre("hojasPdf"), por_nombre("flujoTexto")
    if hojas is None or flujo is None:
        print(f"RESULTADO fallo: no hallé las dos vistas (hojas={hojas is not None}, texto={flujo is not None})")
        return 1
    alto_hojas = hojas.property("contentHeight") or 0
    exigir(alto_hojas > 0, "la pila de hojas no se dispuso (mide 0)")
    print(f"pila_dispuesta={alto_hojas > 0}")

    lector.irAHoja(1)
    esperar(600)
    hoja_antes, texto_antes = lector.unidad, lector.textoCapitulo
    # desplazarse como con la rueda: media pila abajo, que en la muestra son varias hojas
    hojas.setProperty("contentY", (hojas.property("contentY") or 0) + alto_hojas / 2)
    esperar(900)                      # el vigía de la hoja avisa a los 250 ms; el texto se recarga después
    print(f"hoja_antes={hoja_antes} hoja_despues={lector.unidad}")
    exigir(lector.unidad > hoja_antes, f"desplazar el papel no llevó el texto a otra hoja (sigue en la {lector.unidad})")
    exigir(lector.textoCapitulo != texto_antes, "la hoja cambió pero el texto de la vista es el mismo")

    # Y **dentro** de la misma hoja: bajar un poco por el papel lleva el texto a ese renglón. Se mira el aviso que
    # sale de la hoja (`seguirEnTexto`) y no el desplazamiento del texto: una hoja de la muestra cabe entera en la
    # vista, así que ahí no hay adónde desplazarse y mirar `contentY` no comprobaría nada.
    renglones = []
    lector.seguirEnTexto.connect(lambda pos, _altura: renglones.append(pos))
    alto_hoja = alto_hojas / max(1, lector.unidades)
    for parte in (0.15, 0.45):
        hojas.setProperty("contentY", (hojas.property("contentY") or 0) + alto_hoja * parte)
        esperar(700)
    print(f"renglones_avisados={renglones}")
    exigir(bool(renglones), "bajar por el papel no avisó al texto por dónde iba")
    exigir(all(0 <= p < len(lector.textoCapitulo) for p in renglones), f"un renglón cae fuera del texto ({renglones})")
    # que el renglón **cambie** con la altura se fija en `test_vista.py`, sobre el motor: una hoja de la muestra tiene
    # tres renglones y cabe entera en la vista, así que aquí dos alturas distintas dan a menudo el mismo renglón.

    print("RESULTADO " + ("ok" if not faltas else "fallo: " + " · ".join(faltas)))
    app.cerrar()          # la ventana y el motor antes que lo expuesto; si no, cada ligadura viva grita al salir
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
