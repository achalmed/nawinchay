"""tests/test_fichar.py — fichar desde lo leído por la puerta de biblioteca-studio (`lib/consulta.py`), sobre un escrito
de muestra: simular no escribe, guardar escribe la ficha con su página impresa y la enlaza a su glosa; la cita para
LaTeX Studio; la paráfrasis de la IA queda marcada (C3.3)."""

import json

import pytest

from nawinchay_app import fichado


def _fichador(app):
    from nawinchay_app.controladores.fichador import Fichador
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    return lector, Fichador(lector)


def test_la_puerta_lista_el_escrito_de_muestra(escrito):
    p = fichado.Puerta()
    assert p.disponible()
    assert [e["titulo"] for e in p.escritos()] == ["Informe de muestra sobre capital humano"]
    assert "Cita clave" in p.formulario()["categorias"]


def test_cita_latex_y_lugar():
    assert fichado.cita_latex("becker1964", "47") == "\\parencite[p.~47]{becker1964}"
    assert fichado.cita_latex("becker1964", "xii") == "\\parencite[p.~xii]{becker1964}"
    assert fichado.cita_latex("becker1964", "cap. 3") == "\\parencite[cap. 3]{becker1964}"
    assert fichado.cita_latex("", "47") == ""


def test_clave_del_indice(aislado):
    ruta = fichado.ruta_indice()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"libros": {"9001": {"clave": "muestra2026capital"}}}), encoding="utf-8")
    assert fichado.clave_bibtex(9001) == "muestra2026capital" and fichado.clave_bibtex(1) == ""


def test_fichar_textual_simula_y_guarda_con_la_pagina_impresa(app, escrito, libro_en_calibre):
    lector, fichador = _fichador(app)
    assert lector.abrir(str(libro_en_calibre))
    lector.seleccionarPdf(3, 52, 108, 250, 112)
    fichador.preparar("textual")
    d = fichador.datos
    assert d["pagina"] == "45" and d["literal"].startswith("Se llama") and d["carpeta"] == str(escrito)
    assert lector.glosas and lector.glosas[0]["propia"]                       # la ficha nace de una glosa
    fichador.simular()
    s = fichador.simulacion
    assert s["archivo"].startswith("muestra2026capital-p045-textual-") and not s.get("error"), s
    assert not list((escrito / "fuentes" / "fichas").glob("*-textual-*.md")), "simular no escribe"
    assert fichador.puedeGuardar
    fichador.fijar("uso", "marco teórico")
    assert not fichador.puedeGuardar, "tras un cambio hay que simular de nuevo"
    fichador.simular()
    fichador.guardar()
    fichas = list((escrito / "fuentes" / "fichas").glob("*-textual-*.md"))
    assert len(fichas) == 1
    texto = fichas[0].read_text(encoding="utf-8")
    assert "pagina: 45" in texto and "calibre_id: 9001" in texto and "Se llama inversión" in texto
    g = lector.glosas[0]
    assert g["fichas"][0]["archivo"] == fichas[0].name and g["fichaTexto"].startswith("Ficha textual")
    assert fichador.cita == "\\parencite[p.~45]{muestra2026capital}"
    lector._diario.pendiente = False
    lector.cerrar()


def test_parafrasis_de_la_ia_queda_marcada(app, escrito, libro_en_calibre):
    from gui_comun.qt import QGuiApplication
    lector, fichador = _fichador(app)
    lector.abrir(str(libro_en_calibre))
    lector.seleccionarPdf(3, 52, 108, 250, 112)
    fichador.preparar("parafrasis")
    fichador.copiarPrompt()
    prompt = QGuiApplication.clipboard().text()
    assert "<entrada>" in prompt and "Pasaje literal:" in prompt and "Lugar: 45" in prompt
    QGuiApplication.clipboard().setText("Toda inversión en las personas rinde después de hecha y queda en ellas.")
    fichador.pegarDeLaIa()
    assert fichador.datos["ia"] and fichador.datos["tipo"] == "parafrasis"
    fichador.simular()
    fichador.guardar()
    ficha = next((escrito / "fuentes" / "fichas").glob("*-parafrasis-*.md"))
    texto = ficha.read_text(encoding="utf-8")
    assert "autor: llm" in texto and "Toda inversión en las personas" in texto
    assert "(de la IA)" in lector.glosas[0]["fichaTexto"]
    lector._diario.pendiente = False
    lector.cerrar()


def test_sin_calibre_no_se_ficha(app, libros, escrito):
    lector, fichador = _fichador(app)
    lector.abrir(str(libros["pdf"]))
    avisos = []
    fichador.aviso.connect(lambda t, _k: avisos.append(t))
    lector.seleccionarPdf(3, 52, 108, 250, 112)
    fichador.preparar("textual")
    assert not fichador.datos and "Calibre" in avisos[0]
    lector._diario.pendiente = False
    lector.cerrar()
