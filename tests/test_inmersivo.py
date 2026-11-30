"""tests/test_inmersivo.py — las otras dos piezas del Lector inmersivo (decisiones §2.14), sin pantalla: el pasaje de la
voz pintado sobre el `QTextDocument` (y las glosas que tapaba, devueltas a su color), el enfoque de línea y el espaciado
de letras y de palabras de «Aa», más el reloj de la lectura mientras se escucha.

Lo que estas pruebas fijan y cuesta redescubrir: `pintarVoz` toca **solo** los dos tramos (el que se va y el que llega),
no el capítulo entero, porque `pintarFlujo` lo recorre todo y hacerlo cada frase se notaría; y al despintar devuelve el
color de la glosa que el pasaje tapaba, así que un resaltado propio reaparece intacto cuando la voz pasa de largo.
"""

import os
import subprocess
from pathlib import Path

import pytest
from gui_comun.qt import QObject

from nawinchay_app.controladores import lector as cl

PYTHON_SISTEMA = "/usr/bin/python3"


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


# ------------------------------------------------------- la hoja del PDF leída como texto (decisiones §2.15)
def _lector_con_pdf(libros, texto=True):
    lector = cl.Lector()
    lector.fijarVolcarSolo(False)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("texto" if texto else "hoja")
    return lector


def test_la_hoja_fluye_y_cada_frase_vuelve_a_sus_rectangulos(app, libros):
    """Lo que hace posible no convertir el PDF: el texto corrido lleva un mapa a los índices crudos, y de ahí
    `seleccion_por_indice` da los rectángulos. Si esto falla, una glosa hecha leyendo el texto no se podría anclar."""
    from nawinchay_app import motor_pdf, voz

    pdf = motor_pdf.Pdf(libros["pdf"])
    total = 0
    for hoja in range(1, pdf.hojas + 1):
        texto, mapa = pdf.fluida(hoja)
        assert len(texto) == len(mapa)
        for t in voz.trocear(texto):
            total += 1
            s = pdf.seleccion_fluida(hoja, t.inicio, t.fin)
            assert s["rects"], (hoja, t.texto)
            dicho = " ".join(s["texto"].replace(motor_pdf.GUION_CORTE, "").split())
            assert dicho == " ".join(t.texto.split()), (hoja, dicho, t.texto)
    assert total >= 10


def test_los_renglones_se_unen_y_las_palabras_partidas_se_reparan(app, libros):
    """Un PDF corta línea en cada renglón; leído así la voz se pararía en cada uno."""
    from nawinchay_app import motor_pdf

    pdf = motor_pdf.Pdf(libros["pdf"])
    crudo, (texto, _m) = pdf.texto(3), pdf.fluida(3)
    assert crudo.count("\n") > texto.count("\n")          # se unieron renglones
    assert "Se llama inversión en capital humano a todo gasto que eleva la capacidad productiva futura" in texto
    assert motor_pdf.GUION_CORTE not in texto


def test_el_encabezado_y_el_folio_no_se_leen():
    from nawinchay_app import motor_pdf

    assert motor_pdf._es_folio("47") and motor_pdf._es_folio("xiv") and motor_pdf._es_folio(" 128 ")
    assert not motor_pdf._es_folio("La decisión de estudiar") and not motor_pdf._es_folio("")
    # un encabezado se reconoce sin sus cifras, que cambian con la hoja
    assert motor_pdf._sin_cifras("AMERICAN EDUCATOR | FALL 2013 13") == motor_pdf._sin_cifras("AMERICAN EDUCATOR | FALL 2013 14")


def test_anotar_leyendo_el_texto_ancla_en_la_hoja(app, libros):
    """La prueba que sostiene toda la fase: lo anotado sobre el texto corrido se guarda con su hoja y sus rectángulos,
    igual que si se hubiera arrastrado sobre la hoja. Así se sigue citando por página impresa."""
    lector = _lector_con_pdf(libros)
    texto = lector.textoCapitulo
    assert lector.enTexto and texto
    lector.irAHoja(3)
    texto = lector.textoCapitulo
    i = texto.index("Se llama inversión")
    assert lector.seleccionarFlujo(i, i + 40).startswith("Se llama inversión")
    assert lector.haySeleccion and lector.seleccionHoja == 3
    assert lector.pasajeConPagina().endswith("(p. 45)")     # la página impresa, que un EPUB no tendría
    clave = lector.anotar("concepto")
    assert clave
    g = lector.glosas[0]
    assert g["propia"] and g["lugar"] == "p. 45" and g["rects"]
    assert all(int(r[0]) == 3 for r in g["rects"])
    lector.cerrar()


def test_lo_anotado_en_la_hoja_se_ve_leyendo_el_texto(app, libros):
    """Y al revés: una glosa hecha sobre la hoja se ubica en el texto corrido, así que las dos vistas muestran lo mismo."""
    lector = _lector_con_pdf(libros, texto=False)
    lector.irAHoja(3)
    s = lector._pdf.buscar(3, "el rendimiento llega después del gasto")
    lector._sel = dict(s, hoja=3)
    clave = lector.anotar("cita")
    assert clave
    lector.fijarVistaPdf("texto")                              # la misma glosa, ahora leyendo el texto
    glosa = next(g for g in lector.glosas if g["clave"] == clave)
    rango = lector._rango(glosa)
    assert rango, "la glosa de la hoja no se encontró en el texto"
    assert "el rendimiento llega después del gasto" in lector.textoCapitulo[rango[0]:rango[1]]
    lector.cerrar()


def test_la_voz_lee_un_pdf_solo_en_modo_texto(app, libros):
    from nawinchay_app.controladores.voz import Voz
    from tests.test_voz import MotorFalso

    lector = _lector_con_pdf(libros, texto=False)
    v = Voz(lector, motor=MotorFalso())
    assert not v.utilizable                                  # la hoja tal cual no es texto que fluya
    lector.fijarVistaPdf("texto")
    assert v.utilizable
    lector.cerrar()


def test_la_voz_encadena_las_hojas_del_pdf(app, libros):
    """`unidad` y `unidades` son la hoja en un PDF y el capítulo en un EPUB: la voz no sabe de formatos."""
    from nawinchay_app.controladores.voz import Voz
    from tests.test_voz import MotorFalso

    lector = _lector_con_pdf(libros)
    lector.irAHoja(3)
    assert lector.unidad == 3 and lector.unidades == 5
    motor = MotorFalso()
    v = Voz(lector, motor=motor)
    v.fijarSeguirCapitulos(True)
    v.leerDesde(0)
    assert motor.dicho and v.hablando
    for _ in range(40):                                      # se acaba la hoja 3 y sigue sola en la 4
        if lector.unidad > 3:
            break
        motor.acabar()
    assert lector.unidad > 3 and v.hablando
    lector.cerrar()


def test_el_encabezado_que_lleva_su_propia_pagina_no_se_lee(app, libros, monkeypatch):
    """El caso que encontró el autor en una macroeconomía de 864 hojas: el encabezado alterna entre pares e impares
    («14 / Macroeconomía», «Prólogo / 15») y cambia con cada capítulo, así que contar repeticiones no lo pillaba —y
    menos mirando solo las primeras hojas, que en un libro largo son portada, créditos e índice—. La señal buena es
    que **un encabezado lleva el número impreso de su propia página** y un separador."""
    from nawinchay_app import motor_pdf

    pdf = motor_pdf.Pdf(libros["pdf"])
    monkeypatch.setattr(pdf, "_corrernos", lambda: set())      # sin la red de los repetidos: solo la señal fuerte
    monkeypatch.setattr(pdf, "etiqueta", lambda h: {3: "45"}.get(h, ""))
    assert pdf._es_corriente(3, "45 / Macroeconomía")
    assert pdf._es_corriente(3, "Prólogo / 45")
    assert pdf._es_corriente(3, "AMERICAN EDUCATOR | FALL 2013 45")
    assert not pdf._es_corriente(3, "La inversión en capital humano")
    assert not pdf._es_corriente(3, "Se llama inversión en capital humano a todo gasto que eleva la capacidad")
    assert not pdf._es_corriente(3, "45 por ciento de la renta")     # sin separador, no es encabezado


def test_una_seleccion_no_se_traga_lo_descartado_en_medio(app, libros):
    """Entre dos caracteres vecinos del texto corrido puede haber mucho descartado en el crudo. La selección va por
    tramos seguidos, así que el texto guardado es el que se leyó (salió con el eje de un gráfico de Mankiw)."""
    from nawinchay_app import motor_pdf, voz

    pdf = motor_pdf.Pdf(libros["pdf"])
    for hoja in range(1, pdf.hojas + 1):
        texto, _m = pdf.fluida(hoja)
        for t in voz.trocear(texto):
            s = pdf.seleccion_fluida(hoja, t.inicio, t.fin)
            assert s["texto"] == t.texto, (hoja, s["texto"], t.texto)


# ------------------------------------- la banda del enfoque, en la ventana de verdad: con teclas y con la voz

@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
@pytest.mark.parametrize("libro,texto", [("epub", False), ("pdf", True)])
def test_las_flechas_mueven_la_banda_sin_un_solo_clic(libros, libro, texto):
    """Lo que no se puede comprobar sin la ventana puesta: con el enfoque encendido, ↑↓ mueven la banda, al llegar al
    borde corre la hoja, ←→ pasan de hoja y sin enfoque las flechas vuelven a ser las del texto. Se pilota la ventana
    de verdad en otro proceso (`pilotar_banda.py`) con /usr/bin/python3, el Qt que trae Kirigami.

    El fallo que esto fija: `Keys.onPressed` solo salta en quien tiene el foco activo y nadie lo pedía, así que las
    flechas no hacían nada hasta que se hacía clic en el texto."""
    _pilotar(libros[libro], ["--texto"] if texto else [])


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
def test_la_banda_del_enfoque_va_a_la_frase_que_suena(libros):
    """Con la voz andando (un motor falso, sin ruido), la banda deja de ser de quien lee y va a la frase: no la tapa
    nunca y se queda en el centro de la vista mientras haya dónde desplazarse.

    El fallo que esto fija: `traerLaVoz` movía **solo la vista** y dejaba la banda quieta, de modo que en cuanto no
    quedaba desplazamiento —el final de un capítulo, o cualquier capítulo más corto que la ventana— la banda se
    quedaba arriba y la voz seguía leyendo debajo del velo (el autor lo vio en la hoja 15 de su macroeconomía)."""
    _pilotar(libros["epub"], ["--voz"])


@pytest.mark.skipif(not os.path.exists(PYTHON_SISTEMA), reason="sin el Python del sistema")
def test_desplazar_el_papel_lleva_el_texto_y_los_paneles_duermen(libros):
    """Leyendo en paralelo, desplazar la pila de hojas lleva el texto a lo que se está mirando; y la ventana no arma
    los paneles del margen que nadie mira (nacen al elegirlos).

    Los dos fallos que esto fija, los encontró el autor con el Manual de técnica legislativa: el papel iba por el
    índice y el texto seguía clavado en la hoja 1 (mandaba el texto y solo el texto), y abrir un libro tardaba más de
    un minuto porque la ventana armaba de golpe las dos vistas y los siete paneles."""
    _pilotar(libros["pdf"], [], piloto="pilotar_paralelo.py")


def _pilotar(libro, extra, piloto="pilotar_banda.py"):
    """La ventana de verdad en otro proceso, con /usr/bin/python3, el Qt que trae Kirigami."""
    orden = [PYTHON_SISTEMA, str(Path(__file__).parent / piloto), str(libro)] + extra
    r = subprocess.run(orden, env=dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QPA_PLATFORMTHEME="",
                                       GUI_COMUN_SIN_NOTIFICACIONES="1"), capture_output=True, text=True, timeout=300)
    resultado = next((l for l in r.stdout.splitlines() if l.startswith("RESULTADO")), "RESULTADO sin respuesta")
    assert resultado == "RESULTADO ok", resultado + "\n" + r.stdout + r.stderr
