"""tests/test_inmersivo.py — las otras dos piezas del Lector inmersivo (decisiones §2.14), sin pantalla: el pasaje de la
voz pintado sobre el `QTextDocument` (y las glosas que tapaba, devueltas a su color), el enfoque de línea y el espaciado
de letras y de palabras de «Aa», más el reloj de la lectura mientras se escucha.

Lo que estas pruebas fijan y cuesta redescubrir: `pintarVoz` toca **solo** los dos tramos (el que se va y el que llega),
no el capítulo entero, porque `pintarFlujo` lo recorre todo y hacerlo cada frase se notaría; y al despintar devuelve el
color de la glosa que el pasaje tapaba, así que un resaltado propio reaparece intacto cuando la voz pasa de largo.
"""

from gui_comun.qt import QObject

from nawinchay_app.controladores import lector as cl


class DocumentoFalso(QObject):
    """Lo que `pintarVoz` y `pintarFlujo` esperan del TextEdit de QML: un objeto con `textDocument()`."""

    def __init__(self, doc):
        super().__init__()
        self._doc = doc

    def textDocument(self):
        return self._doc


def _lector_con_epub(libros):
    lector = cl.Lector()
    lector.fijarVolcarSolo(False)
    assert lector.abrir(str(libros["epub"]))
    return lector


def _documento_del_capitulo(lector):
    """Un `QTextDocument` con el mismo HTML que el TextEdit: sus posiciones son las del capítulo."""
    from PySide6.QtGui import QTextDocument

    doc = QTextDocument()
    doc.setHtml(lector.htmlCapitulo)
    return DocumentoFalso(doc)


def _fondos(doc):
    """Los tramos con fondo del documento: [(inicio, fin, color)]."""
    from PySide6.QtCore import Qt

    salida = []
    bloque = doc.begin()
    while bloque.isValid():
        it = bloque.begin()
        while not it.atEnd():
            fr = it.fragment()
            if fr.isValid() and fr.charFormat().background().style() != Qt.BrushStyle.NoBrush:
                salida.append((fr.position(), fr.position() + fr.length(),
                               fr.charFormat().background().color().name()))
            it += 1
        bloque = bloque.next()
    return salida


# ----------------------------------------------------------------------------------------- el pasaje que suena, pintado
def test_pintar_la_voz_tine_el_pasaje_y_despinta_el_anterior(app, libros):
    lector = _lector_con_epub(libros)
    quick = _documento_del_capitulo(lector)
    doc = quick.textDocument()
    lector.pintarVoz(quick, 10, 40)
    pintado = _fondos(doc)
    assert pintado and pintado[0][0] >= 10 and pintado[-1][1] <= 40
    assert all(c == cl.COLOR_VOZ for _a, _b, c in pintado), pintado
    lector.pintarVoz(quick, 60, 90)                      # la frase siguiente: la anterior queda limpia
    pintado = _fondos(doc)
    assert pintado and all(a >= 60 and b <= 90 for a, b, _c in pintado), pintado
    lector.pintarVoz(quick, -1, -1)                      # la voz calló: nada pintado
    assert _fondos(doc) == []
    lector.cerrar()


def test_la_voz_no_se_come_el_color_de_la_glosa_que_tapa(app, libros):
    """Una glosa propia bajo el pasaje que suena vuelve a su color cuando la voz pasa de largo."""
    lector = _lector_con_epub(libros)
    texto = lector.textoCapitulo
    pasaje = texto[30:70]
    lector.seleccionarFlujo(30, 70)
    assert lector.haySeleccion and pasaje
    clave = lector.anotar("concepto")
    assert clave
    quick = _documento_del_capitulo(lector)
    doc = quick.textDocument()
    lector.pintarFlujo(quick)
    glosa = _fondos(doc)
    assert glosa and all(c != cl.COLOR_VOZ for _a, _b, c in glosa)
    color_glosa = glosa[0][2]
    lector.pintarVoz(quick, 30, 70)                      # la voz pasa justo por encima de la glosa
    assert any(c == cl.COLOR_VOZ for _a, _b, c in _fondos(doc))
    lector.pintarVoz(quick, 120, 150)                    # y sigue: la glosa reaparece con su color
    vuelta = [(a, b, c) for a, b, c in _fondos(doc) if c == color_glosa]
    assert vuelta, _fondos(doc)
    assert min(a for a, _b, _c in vuelta) >= 30 and max(b for _a, b, _c in vuelta) <= 70
    lector.cerrar()


def test_pintar_el_capitulo_entero_devuelve_el_pasaje_de_la_voz(app, libros):
    """`pintarFlujo` despinta todo (cambia el interlineado, por ejemplo): el pasaje que suena no se pierde."""
    lector = _lector_con_epub(libros)
    quick = _documento_del_capitulo(lector)
    doc = quick.textDocument()
    lector.pintarVoz(quick, 10, 40)
    lector.fijarInterlineado(1.8)
    lector.pintarFlujo(quick)
    assert any(c == cl.COLOR_VOZ for _a, _b, c in _fondos(doc)), _fondos(doc)
    lector.cerrar()


# --------------------------------------------------------------------------- el enfoque de línea y el espaciado de «Aa»
def test_el_enfoque_de_linea_solo_admite_sus_valores(app):
    lector = cl.Lector()
    assert lector.enfoqueLineas == 0
    assert [e["lineas"] for e in lector.enfoques] == [0, 1, 3, 5]
    lector.fijarEnfoqueLineas(3)
    assert lector.enfoqueLineas == 3
    lector.fijarEnfoqueLineas(4)                         # no está en la lista: no cambia nada
    assert lector.enfoqueLineas == 3
    lector.fijarEnfoqueLineas(0)
    assert lector.enfoqueLineas == 0


def test_el_espaciado_se_recorta_y_se_guarda(app):
    lector = cl.Lector()
    lector.fijarEspaciadoLetras(0.1)
    lector.fijarEspaciadoPalabras(0.2)
    assert lector.espaciadoLetras == 0.1 and lector.espaciadoPalabras == 0.2
    lector.fijarEspaciadoLetras(-5)
    lector.fijarEspaciadoPalabras(9)
    assert lector.espaciadoLetras == 0.0 and lector.espaciadoPalabras == max(cl.ESPACIADOS)
    otro = cl.Lector()                                   # queda en los ajustes, como el resto de «Aa»
    assert otro.espaciadoPalabras == max(cl.ESPACIADOS)


def test_el_espaciado_no_corre_las_posiciones_del_texto(app, libros):
    """Es formato del documento, no texto insertado: las glosas y la voz siguen cayendo donde caían."""
    lector = _lector_con_epub(libros)
    quick = _documento_del_capitulo(lector)
    doc = quick.textDocument()
    antes = doc.toPlainText()
    lector.fijarEspaciadoLetras(0.2)
    lector.fijarEspaciadoPalabras(0.3)
    lector.pintarFlujo(quick)
    assert doc.toPlainText() == antes
    lector.pintarVoz(quick, 10, 40)
    assert all(a >= 10 and b <= 40 for a, b, _c in _fondos(doc))
    lector.cerrar()


def test_la_fuente_de_legibilidad_se_ofrece_si_esta_instalada(app):
    """Andika (de SIL, para alfabetización) está en esta máquina; las demás aparecen el día que se instalen."""
    lector = cl.Lector()
    assert "Andika" in cl.FUENTES_LECTURA and "OpenDyslexic" in cl.FUENTES_LECTURA
    ofrecidas = [f["familia"] for f in lector.fuentes]
    assert ofrecidas[0] == ""                            # «Del tema», siempre primero
    from PySide6.QtGui import QFontDatabase
    instaladas = set(QFontDatabase.families())
    assert set(ofrecidas[1:]) <= instaladas              # nunca se ofrece una que no está
    assert all(f in ofrecidas[1:] for f in cl.FUENTES_LECTURA if f in instaladas)


# ------------------------------------------------------------------------------------- el reloj mientras se escucha
def _espiar_el_reloj(lector, monkeypatch):
    """El diario no guarda un «pausado»: `pausar` suma el tramo y `reanudar` corre el fin. Lo observable es a cuál se
    llamó, así que se anotan las llamadas."""
    llamadas = []
    diario = lector._diario
    monkeypatch.setattr(diario, "pausar", lambda *a, **k: llamadas.append("pausar"))
    monkeypatch.setattr(diario, "reanudar", lambda *a, **k: llamadas.append("reanudar"))
    return llamadas


def test_escuchar_con_la_ventana_detras_no_para_el_reloj(app, libros, monkeypatch):
    """Un libro en voz alta se sigue leyendo sin mirarlo: el reloj no se detiene al perder el foco mientras habla."""
    lector = _lector_con_epub(libros)
    llamadas = _espiar_el_reloj(lector, monkeypatch)
    lector.fijarEscuchando(True)
    assert llamadas == ["reanudar"] and lector.escuchando
    lector.fijarVentanaActiva(False)
    assert "pausar" not in llamadas, llamadas              # la ventana se fue atrás, pero la voz sigue leyendo
    lector.fijarEscuchando(False)                          # al callarse, con la ventana atrás, el reloj sí se para
    assert llamadas[-1] == "pausar"
    lector.cerrar()


def test_sin_escuchar_la_ventana_detras_para_el_reloj_como_siempre(app, libros, monkeypatch):
    lector = _lector_con_epub(libros)
    llamadas = _espiar_el_reloj(lector, monkeypatch)
    lector.fijarVentanaActiva(False)
    assert llamadas == ["pausar"]
    lector.fijarVentanaActiva(True)
    assert llamadas == ["pausar", "reanudar"]
    lector.cerrar()
