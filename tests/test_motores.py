"""tests/test_motores.py — el PDF por QtPdf y el EPUB por el motor de flujo, sobre la muestra."""

from nawinchay_app import motor_epub, motor_pdf


def test_pdf_hojas_y_pagina_impresa(libros):
    p = motor_pdf.Pdf(libros["pdf"])
    assert p.hojas == 5
    assert [p.etiqueta(h) for h in range(1, 6)] == ["i", "ii", "45", "46", "47"]
    assert p.tiene_etiquetas()
    assert "muestra" in p.titulo()


def test_pdf_buscar_da_rectangulos_en_fracciones(libros):
    p = motor_pdf.Pdf(libros["pdf"])
    s = p.buscar(3, "el rendimiento llega después del gasto")
    assert s and "rendimiento" in s["texto"]
    assert len(s["rects"]) == 2                              # el pasaje cruza un salto de línea
    for hoja, x, y, w, h in s["rects"]:
        assert hoja == 3 and 0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h < 0.1


def test_pdf_seleccion_por_puntos(libros):
    p = motor_pdf.Pdf(libros["pdf"])
    # la primera línea del cuerpo de la hoja 3: base en y = 480 (abajo) → 595 - 480 = 115 desde arriba
    s = p.seleccion(3, 52, 108, 250, 112)
    assert s["texto"].startswith("Se llama")
    assert s["rects"] and s["rects"][0][0] == 3


def test_pdf_no_encuentra_lo_ajeno(libros):
    assert motor_pdf.Pdf(libros["pdf"]).buscar(3, "un pasaje que no está") is None


def test_epub_metadatos_indice_y_capitulos(libros, tmp_path):
    lb = motor_epub.abrir(libros["epub"], tmp_path / "img")
    assert lb.titulo == "Métodos de muestra" and lb.autores == ["Autora de Muestra"]
    assert [c.titulo for c in lb.capitulos] == ["1. Preguntas sobre preguntas", "2. Variables instrumentales", "3. Mundos paralelos"]
    assert [e["capitulo"] for e in lb.indice] == [1, 2, 3]
    assert "<style" not in lb.capitulos[0].html and "text-indent" not in lb.capitulos[0].html
    assert list((tmp_path / "img").rglob("*.png"))            # la imagen, en la caché, para QTextDocument


def test_epub_xpointer_de_ida_y_vuelta(libros, app):
    lb = motor_epub.abrir(libros["epub"])
    m = motor_epub.Mapa(lb.capitulo(2))
    i, f = m.buscar("relevancia y exclusión")
    assert m.texto[i:f] == "relevancia y exclusión"
    x = m.xpointer(i)
    assert x == "/body/DocFragment[2]/body/section/p[2]/strong/text().0"
    assert m.posicion(x) == i
    assert m.xpointer(i + 5) == "/body/DocFragment[2]/body/section/p[2]/strong/text().5"
    cita = m.cita(i, f)
    assert cita["exacto"] == "relevancia y exclusión" and cita["prefijo"].endswith("doble condición, ")


def test_epub_buscar_con_prefijo_elige_la_aparicion(libros, app):
    m = motor_epub.Mapa(motor_epub.abrir(libros["epub"]).capitulo(2))
    primera = m.buscar("La relevancia")
    assert primera is not None
    exclusion = m.buscar("La exclusión", prefijo="se ve en los datos.\n")
    assert m.texto[exclusion[0]:exclusion[1]] == "La exclusión"


def test_epub_fraccion_del_libro(libros):
    lb = motor_epub.abrir(libros["epub"])
    assert lb.fraccion(1, 0) == 0
    assert 0 < lb.fraccion(2, 0.5) < 1
    assert lb.fraccion(3, 1) == 1


def test_epub_hermanos_iguales_no_se_confunden():
    """Dos párrafos con el mismo texto: cada uno su índice (antes, comparar nodos por sus campos recorría el árbol en
    ciclo: padre → hijos → padre)."""
    doc = motor_epub.arbol("<html><body><div><p>igual</p><p>igual</p><p>otro <em>x</em> igual</p></div></body></html>")
    _html, nodos, _l, _t = motor_epub.normalizar(doc, 4)
    assert nodos == ["/body/DocFragment[4]/body/div/p[1]/text()", "/body/DocFragment[4]/body/div/p[2]/text()",
                     "/body/DocFragment[4]/body/div/p[3]/text()[1]", "/body/DocFragment[4]/body/div/p[3]/em/text()",
                     "/body/DocFragment[4]/body/div/p[3]/text()[2]"]


def test_epub_pos0_y_pos1_como_koreader(libros, app):
    """pos1 es el fin exclusivo, como KOReader (cotejado con resaltados reales): el nodo del último carácter, uno más."""
    m = motor_epub.Mapa(motor_epub.abrir(libros["epub"]).capitulo(2))
    i, f = m.buscar("relevancia y exclusión")
    p0, p1 = m.xpointers(i, f)
    assert p0 == "/body/DocFragment[2]/body/section/p[2]/strong/text().0"
    assert p1 == f"/body/DocFragment[2]/body/section/p[2]/strong/text().{f - i}"
    assert (m.posicion(p0), m.posicion(p1)) == (i, f)
