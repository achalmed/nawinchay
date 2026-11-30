"""tests/test_vista.py — lo que el autor encontró al usarlo (2026-11-19): el índice de un PDF largo sin recorrerlo en cada
movimiento, una sola glosa por pasaje aunque se haga «mía» dos veces, la palabra y el párrafo bajo el cursor, el clic
sobre un resaltado, la página impresa de lo de otro lector, y la vista (zoom, una o dos hojas, anchos, paneles) que se
recuerda."""

import pytest

from nawinchay_app import anotaciones as an


def _sembrar(libros):
    """Una glosa de KOReader en la base temporal: el pasaje de la hoja 3, sin rectángulos (se ubica por su texto)."""
    from nawinchay_app import entorno
    base, _c, _b = entorno.lectura_base()
    lb = an.identificar(libros["pdf"])
    base.importar([base.Lectura(origen="koreader", alcance=None, anotaciones=[
        {"origen_id": "k:1", "md5": lb.md5, "hoja": 3, "texto": "el rendimiento llega después del gasto"}])], aplicar=True)


def _lector(app):
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    return lector


# ------------------------------------------------------------------------------------------------------ el índice
def test_el_indice_se_arma_una_vez_y_sabe_donde_se_esta(app, libros):
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    primero = lector.indice
    assert lector.indice is primero                                    # no se vuelve a armar en cada lectura
    titulos = [e for e in primero if e["seccion"] == "Índice"]
    assert primero[0]["primera"] and primero[len(titulos)]["primera"] and not primero[len(titulos) + 1]["primera"]
    lector.irAHoja(3)
    assert primero[lector.indiceActual]["seccion"] == "Hojas" and primero[lector.indiceActual]["capitulo"] == 3
    lector.cerrar()
    assert lector.abrir(str(libros["epub"]))
    assert lector.indice is not primero and lector.indice[lector.indiceActual]["capitulo"] == lector.capitulo
    lector.cerrar()


# ---------------------------------------------------------------------------------------------- una sola glosa
def test_juntar_repetidas_en_el_margen():
    base = {"clave": "u1", "uid": "u1", "id": "", "propia": False, "texto": "La ciencia no es más que el refinamiento.",
            "nota": "", "intencion": "", "color": "", "hoja": 46, "pagina": "", "capitulo": "", "rects": [[46, .1, .1, .5, .02]],
            "posicion": {}, "vive_en": ["koreader", "zotero"], "origen": "koreader", "creada": "1", "pendiente": False, "fichas": []}
    mia = dict(base, clave="nw-1", uid="", id="nw-1", propia=True, texto="La ciencia no es más que el refinamiento", nota="Mía",
               intencion="cita", rects=[], vive_en=["nawinchay"], pendiente=True)
    otra = dict(base, clave="nw-2", uid="u2", id="nw-2", propia=True, vive_en=["nawinchay"], pendiente=False)
    juntas = an._juntar_repetidas([base, mia, otra])
    assert len(juntas) == 1
    g = juntas[0]
    assert g["clave"] == "u1" and g["propia"] and g["id"] == "nw-1" and g["nota"] == "Mía" and g["pendiente"]
    assert g["vive_en"] == ["koreader", "zotero", "nawinchay"] and g["rects"]
    distinta = dict(base, clave="u3", hoja=47)
    assert len(an._juntar_repetidas([base, distinta])) == 2            # el mismo texto en otra hoja es otra glosa


def test_hacer_mia_dos_veces_no_duplica_y_el_diario_se_limpia(app, libros):
    _sembrar(libros)
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    ajena = next(g for g in lector._glosas if not g["propia"])
    avisos = []
    lector.aviso.connect(lambda t, n: avisos.append(t))
    lector.hacerMia(ajena["clave"])
    lector.hacerMia(ajena["clave"])                                   # el segundo clic (la ventana estaba ocupada)
    iguales = [a for a in lector._diario.anotaciones if an.clave_texto(a["texto"]) == an.clave_texto(ajena["texto"])]
    assert len(iguales) == 1                                           # el margen ya la muestra suya: no hay segunda copia
    lector._glosas = [dict(g, propia=False) for g in lector._glosas]   # y aunque la ventana creyera que no, el diario no repite
    lector.hacerMia(ajena["clave"])
    assert len([a for a in lector._diario.anotaciones if an.clave_texto(a["texto"]) == an.clave_texto(ajena["texto"])]) == 1
    assert "ya es suyo" in avisos[-1]
    juntas = [g for g in lector._glosas if an.clave_texto(g["texto"]) == an.clave_texto(ajena["texto"])]
    assert len(juntas) == 1 and juntas[0]["propia"] and "nawinchay" in juntas[0]["vive_en"]
    # un diario con la repetición de antes se limpia al abrir
    lector._diario.anotaciones.append(dict(iguales[0], id="nw-repetida"))
    lector._diario.guardar()
    lector.cerrar()
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    assert d.deduplicar() == 1 and d.pendiente
    assert d.deduplicar() == 0


# ----------------------------------------------------------------------------------------- seleccionar y el clic
def test_palabra_parrafo_y_glosa_bajo_el_cursor(app, libros):
    _sembrar(libros)
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    pdf = lector._pdf
    hoja = 3
    s = pdf.buscar(hoja, "capital humano")
    r = s["rects"][0]
    ancho, alto = pdf.tamano(hoja)
    x, y = (r[1] + r[3] * 0.1) * ancho, (r[2] + r[4] / 2) * alto       # dentro de «capital»
    assert lector.seleccionarPalabraPdf(hoja, x, y) == "capital"
    parrafo = lector.seleccionarParrafoPdf(hoja, x, y)
    assert "capital humano" in parrafo and len(parrafo) > len("capital humano")
    assert lector.seleccionarPalabraPdf(hoja, 2, 2) == ""              # fuera del texto: nada
    g = next(g for g in lector.rectsDeHoja(hoja))
    clave = lector.glosaEnPdf(hoja, g["x"] + g["ancho"] / 2, g["y"] + g["alto"] / 2)
    assert clave == g["clave"] and lector.glosaEnPdf(hoja, 0.01, 0.99) == ""
    datos = lector.glosa(clave)
    assert datos["clave"] == clave and datos["lugar"].startswith("p. ")
    lector.seleccionarGlosa(clave)
    assert lector.haySeleccion and lector.seleccionHoja == hoja
    lector.cerrar()


def test_lo_ajeno_lleva_su_pagina_impresa(app, libros):
    _sembrar(libros)
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    sin_pagina = dict(lector._glosas[0], pagina="", hoja=3)
    assert lector._lugar_glosa(sin_pagina) == f"p. {lector._pdf.etiqueta(3)}"
    lector.cerrar()


# ------------------------------------------------------------------------------------------------------ la vista
def test_la_vista_se_recuerda(app, libros):
    lector = _lector(app)
    lector.fijarZoom(1.5)
    lector.fijarDobleHoja(True)
    lector.fijarAnchos(300, 420)
    lector.fijarVerIndice(False)
    lector.fijarModoIndice("miniaturas")
    otro = _lector(app)                                                # otra ventana: lo mismo desde los ajustes
    assert otro.zoom == 1.5 and otro.dobleHoja and otro.anchoIndice == 300 and otro.anchoMargen == 420
    assert not otro.verIndice and otro.modoIndice == "miniaturas"
    otro.fijarZoom(-3)
    assert otro.zoom == -1                                             # cualquier negativo: la hoja entera
    otro.fijarZoom(99)
    assert otro.zoom == 5
    otro.fijarModoIndice("rarezas")
    assert otro.modoIndice == "miniaturas"
    for l in (lector, otro):                                           # que no quede para las demás pruebas
        l.fijarZoom(0); l.fijarDobleHoja(False); l.fijarVerIndice(True); l.fijarModoIndice("indice")


# ------------------------------------------------------------------------------- la hoja y su texto, a la vez (§2.15)
def test_en_paralelo_la_hoja_y_su_texto_ensenan_la_misma_hoja(app, libros):
    """Lo pidió el autor leyendo su macroeconomía: ver la hoja impresa y su texto corrido a la vez. No hay sincronía
    que escribir, y esta prueba lo fija: las dos vistas se alimentan de `unidad`, que en un PDF **es** la hoja, así que
    mover la hoja cambia el texto sin que nadie avise a nadie."""
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    assert lector.enParalelo and lector.enHoja and lector.enTexto, "en paralelo tienen que estar las dos"

    lector.fijarHoja(1)
    primera = lector.textoCapitulo
    lector.fijarHoja(3)
    assert lector.unidad == 3
    assert lector.textoCapitulo and lector.textoCapitulo != primera, "el texto no siguió a la hoja"

    # y cada vista sola sigue siendo una sola
    lector.fijarVistaPdf("hoja")
    assert lector.enHoja and not lector.enTexto
    lector.fijarVistaPdf("texto")
    assert lector.enTexto and not lector.enHoja


def test_como_se_lee_un_pdf_se_recuerda_y_hereda_del_ajuste_anterior(app, libros):
    """Las tres vistas se recuerdan entre sesiones, y quien ya tenía encendido el modo texto (un booleano) lo
    encuentra encendido: el ajuste viejo se lee una vez y se traduce."""
    from gui_comun.qt import QSettings

    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    assert _lector(app).vistaPdf == "paralelo", "no se recordó cómo se lee"

    ajustes = QSettings()
    ajustes.remove("vista/modoPdf")
    ajustes.setValue("vista/modoTexto", "true")     # lo que dejó la versión anterior
    ajustes.sync()
    assert _lector(app).vistaPdf == "texto"

    ajustes.remove("vista/modoPdf")
    ajustes.setValue("vista/modoTexto", "false")
    ajustes.sync()
    assert _lector(app).vistaPdf == "hoja"


def test_en_paralelo_la_hoja_sigue_al_texto_dentro_de_la_hoja(app, libros):
    """Lo pidió el autor viendo las dos vistas: que al avanzar el texto avance la hoja al mismo nivel. La traducción no
    estima por porcentajes —el texto corrido no mide lo que la hoja: se le quitaron encabezados y pies, y el PDF guarda
    renglones y no párrafos— sino que devuelve cada posición a su rectángulo impreso. Esto lo fija: un renglón más
    abajo en el texto tiene que caer más abajo en el papel."""
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    lector.fijarHoja(3)
    alturas = []
    lector.seguirEnHoja.connect(lambda enLaHoja, _enLaVista: alturas.append(enLaHoja))

    texto = lector.textoCapitulo
    assert len(texto) > 200, "la hoja de muestra se quedó corta para esta prueba"
    lector.seguirTexto(0, 0.33)
    lector.seguirTexto(len(texto) - 60, 0.33)
    assert len(alturas) == 2, "la hoja no recibió el aviso del texto"
    assert 0.0 <= alturas[0] < alturas[1] <= 1.0, f"el orden del papel no siguió al del texto: {alturas}"

    # y fuera de la vista en paralelo nadie avisa a nadie
    lector.fijarVistaPdf("texto")
    lector.seguirTexto(0, 0.33)
    assert len(alturas) == 2, "siguió avisando con una sola vista a la vista"


def test_en_paralelo_el_texto_sigue_a_la_hoja_cuando_es_la_hoja_la_que_se_desplaza(app, libros):
    """Lo encontró el autor con el Manual de técnica legislativa: desplazaba el papel y el texto se quedaba clavado en
    la hoja 1 (vacía), porque mandaba el texto y solo el texto. Ahora manda la vista que recibe el gesto: la hoja avisa
    a qué altura de qué hoja se está mirando, y el texto va a ese renglón."""
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    renglones = []
    lector.seguirEnTexto.connect(lambda pos, _enLaVista: renglones.append(pos))

    lector.seguirHoja(3, 0.1, 1 / 3)                       # desplazarse hasta la hoja 3, cerca de su comienzo
    assert lector.unidad == 3, "pasar de hoja en el papel no llevó el texto a esa hoja"
    assert renglones, "la hoja no avisó al texto por dónde iba"
    arriba = renglones[-1]

    lector._soltar_mando()                                 # el gesto siguiente, otra vez de la hoja
    lector.seguirHoja(3, 0.8, 1 / 3)                       # y ahora, más abajo de la misma hoja
    assert len(renglones) == 2 and renglones[1] > arriba, f"el texto no bajó con el papel: {renglones}"
    assert renglones[1] < len(lector.textoCapitulo), "la posición se salió del texto de la hoja"

    # y fuera de la vista en paralelo nadie avisa a nadie
    lector.fijarVistaPdf("hoja")
    lector._soltar_mando()
    lector.seguirHoja(4, 0.5, 1 / 3)
    assert len(renglones) == 2, "siguió avisando con una sola vista a la vista"


def test_en_paralelo_manda_la_vista_que_recibe_el_gesto_y_la_otra_calla(app, libros):
    """Las dos vistas avisan al cambiar su desplazamiento, también cuando lo cambió el aviso de la otra. Sin este
    candado cada ajuste se tomaría por un gesto y las dos se empujarían libro adelante."""
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    lector.fijarHoja(3)
    a_la_hoja, al_texto = [], []
    lector.seguirEnHoja.connect(lambda *_a: a_la_hoja.append(1))
    lector.seguirEnTexto.connect(lambda *_a: al_texto.append(1))

    lector.seguirTexto(0, 0.33)                 # manda el texto
    assert len(a_la_hoja) == 1
    lector.seguirHoja(3, 0.9, 1 / 3)            # el papel se movió porque se lo pidieron: no contesta
    assert al_texto == [], "la hoja contestó a su propio ajuste"

    lector._soltar_mando()                      # pasado el respiro, el gesto puede cambiar de vista
    lector.seguirHoja(3, 0.9, 1 / 3)
    assert len(al_texto) == 1, "la hoja no pudo tomar el mando al soltarlo el texto"
    lector.seguirTexto(0, 0.33)                 # ahora es el texto el que no contesta
    assert len(a_la_hoja) == 1, "el texto contestó a su propio ajuste"


def test_pedir_por_una_posicion_que_ya_no_existe_no_revienta(app, libros):
    """Al pasar a una hoja más corta, la vista todavía puede pedir por una posición de la anterior. El anclaje no
    acotaba el inicio y reventaba con `IndexError` dentro de `seleccion_fluida`, que es el mismo camino por el que se
    guarda una glosa hecha sobre el texto; se vio leyendo en paralelo."""
    lector = _lector(app)
    assert lector.abrir(str(libros["pdf"]))
    lector.fijarVistaPdf("paralelo")
    lector.fijarHoja(3)
    lector.seguirTexto(10_000, 0.33)                       # mucho más allá del final de la hoja
    assert lector.seleccionarFlujo(10_000, 10_040) == ""   # el mismo camino, por la puerta de las glosas
