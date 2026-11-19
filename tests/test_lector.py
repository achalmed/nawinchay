"""tests/test_lector.py — el controlador del libro abierto: anotar una selección del PDF y del EPUB, ver lo de otro
lector (y ubicarlo por su texto si el nombre del capítulo no calza), copiar el pasaje con su página, volcar."""

import sqlite3
import os

from nawinchay_app import entorno
from nawinchay_app.anotaciones import identificar


def _lector(app):
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)            # en las pruebas, el volcado se pide a mano
    return lector


def test_anotar_en_el_pdf_y_volcar(app, libros):
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    assert lector.hojas == 5 and lector.formato == "pdf"
    texto = lector.seleccionarPdf(3, 52, 108, 250, 112)
    assert texto.startswith("Se llama") and lector.haySeleccion and lector.seleccionHoja == 3
    assert lector.pasajeConPagina().endswith("(p. 45)")
    clave = lector.anotar("concepto")
    assert clave and not lector.haySeleccion
    g = lector.glosas[0]
    assert g["propia"] and g["pendiente"] and g["lugar"] == "p. 45" and g["intencionTexto"] == "Concepto"
    assert lector.rectsDeHoja(3) and lector.rectsDeHoja(3)[0]["propia"]
    lector.volcar(False)
    c = sqlite3.connect(os.environ["LECTURA_DB"])
    assert c.execute("SELECT origen FROM presencias").fetchall() == [("nawinchay",)]
    assert not lector.pendiente
    lector.cerrar()


def test_quitar_y_cambiar_solo_lo_propio(app, libros):
    base, _c, _b = entorno.lectura_base()
    lb = identificar(libros["pdf"])
    base.importar([base.Lectura(origen="zotero", alcance=None, anotaciones=[
        {"origen_id": "z:1", "md5": lb.md5, "hoja": 4, "pagina": "46", "texto": "el crédito para financiarlo es escaso"}])], aplicar=True)
    lector = _lector(app)
    lector.abrir(str(libros["pdf"]))
    ajena = lector.glosas[0]
    assert not ajena["propia"] and ajena["dondeVive"] == "Zotero"
    assert lector.rectsDeHoja(4), "lo ajeno sin rectángulos se ubica por su texto"
    lector.quitar(ajena["clave"])
    assert len(lector.glosas) == 1                       # lo de otro lector no se quita aquí
    lector.hacerMia(ajena["clave"])
    propias = [g for g in lector.glosas if g["propia"]]
    assert len(propias) == 1
    lector.cambiarNota(propias[0]["clave"], "la hice mía")
    assert [g["nota"] for g in lector.glosas if g["propia"]] == ["la hice mía"]
    lector.volcar(False)
    assert len(lector.glosas) == 1 and lector.glosas[0]["dondeVive"] == "Zotero · aquí"   # el mismo pasaje, dos presencias
    lector.cerrar()


def test_anotar_en_el_epub_guarda_xpointer_y_cita(app, libros):
    lector = _lector(app)
    lector.abrir(str(libros["epub"]))
    assert lector.capitulos == 3
    lector.irACapitulo(2)
    i, f = lector._mapa.buscar("relevancia y exclusión")
    lector.seleccionarFlujo(i, f)
    lector.anotar("concepto")
    propia = lector._diario.anotaciones[0]
    assert propia["capitulo"] == "2. Variables instrumentales"
    assert propia["posicion"]["xpointer"][0].endswith("/strong/text().0")
    assert propia["posicion"]["cita"]["exacto"] == "relevancia y exclusión"
    assert lector._rango(lector._glosas[0]) == (i, f)
    lector._diario.pendiente = False
    lector.cerrar()


def test_epub_ajeno_con_otro_nombre_de_capitulo_se_ubica_por_su_texto(app, libros):
    base, _c, _b = entorno.lectura_base()
    lb = identificar(libros["epub"])
    base.importar([base.Lectura(origen="koreader", alcance=None, anotaciones=[
        {"origen_id": "k:1", "md5": lb.md5, "capitulo": "Capítulo III", "texto": "caminos paralelos"}])], aplicar=True)
    lector = _lector(app)
    lector.abrir(str(libros["epub"]))
    g = lector._glosas[0]
    assert lector._capitulo_de(g) == 3
    lector.irACapitulo(3)
    assert lector._rango(g) is not None
    assert lector.marcas and 0.6 < lector.marcas[0]["fraccion"] <= 1
    lector._diario.pendiente = False
    lector.cerrar()


def test_recordar_donde_quedo(app, libros):
    lector = _lector(app)
    lector.abrir(str(libros["pdf"]))
    lector.irAHoja(4)
    lector._diario.pendiente = False
    lector.cerrar()
    otro = _lector(app)
    otro.abrir(str(libros["pdf"]))
    assert otro.hoja == 4 and otro.lugar.startswith("p. 46")
    otro._diario.pendiente = False
    otro.cerrar()
