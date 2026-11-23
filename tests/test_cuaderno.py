"""tests/test_cuaderno.py — lo que vuelve de un cuaderno de Gemini Notebook (antes NotebookLM; 2026-11-22): leer lo pegado
(el pasaje entre «…» que pide el prompt «Para un cuaderno», el fragmento de las extensiones, los números de cita sin texto,
las tarjetas en CSV), ubicar cada pasaje en el PDF de muestra (exacto, aproximado, no hallado, la página que dijo la IA),
guardarlo en el diario como de la IA, el prompt con destino «cuaderno» sin el texto de la unidad, y el panel: ir al pasaje
seleccionado y ficharlo con su origen."""

import pytest

from nawinchay_app import anotaciones as an
from nawinchay_app import cuaderno as cu
from nawinchay_app import guia as gu
from nawinchay_app import muestra

PARTES = [(i, f"p. {e}", "\n".join(lineas)) for i, (lineas, e) in enumerate(zip(muestra.PARRAFOS_PDF, muestra.ETIQUETAS), start=1)]

RESPUESTA = """## Lo central

El capital humano se define por lo que rinde después: «Se llama inversión en capital humano a todo gasto que eleva la
capacidad productiva futura de una persona» (p. 45). Además, el crédito para financiarlo escasea [1, 2].

- Estudiar cuesta también lo que se deja de ganar: «El costo de estudiar incluye los ingresos que se dejan de percibir
  durante la formación» (p. 99)
- Algo que la obra no dice: «el capital humano se compra en la bolsa de valores como cualquier acción»
- Y dicho con otras tildes: «el capital humano no se vende ni se hipoteca como una maquina, y el credito para financiarlo es muy escaso»
"""


def test_lee_los_pasajes_entre_comillas_angulares_y_cuenta_las_citas_sin_texto():
    r = cu.leer(RESPUESTA)
    assert r["tipo"] == "respuesta" and len(r["pasajes"]) == 4 and r["sin_pasaje"] == 2
    primero = r["pasajes"][0]
    assert primero["texto"].startswith("Se llama inversión") and primero["pagina_dicha"] == "45"
    assert primero["contexto"] == "El capital humano se define por lo que rinde después"
    assert r["pasajes"][1]["contexto"] == "Estudiar cuesta también lo que se deja de ganar"


def test_ubica_cada_pasaje_en_su_pagina_impresa():
    exacto, otra_pagina, inventado, aproximado = cu.ubicar(cu.leer(RESPUESTA)["pasajes"], PARTES)
    assert (exacto["estado"], exacto["posicion"], exacto["lugar"], exacto["discrepa"]) == ("exacto", 3, "p. 45", False)
    assert (otra_pagina["estado"], otra_pagina["lugar"], otra_pagina["discrepa"]) == ("exacto", "p. 46", True)   # la IA dijo p. 99
    assert inventado["estado"] == "no_hallado" and not inventado["lugar"]
    assert aproximado["estado"] == "aproximado" and aproximado["lugar"] == "p. 46" and aproximado["confianza"] >= cu.UMBRAL
    assert aproximado["ancla"]                                    # un tramo que sí está tal cual, para seleccionarlo


def test_un_pasaje_que_cruza_de_una_hoja_a_la_siguiente():
    partes = [(1, "p. 1", "Texto de la primera hoja que termina con el capital"), (2, "p. 2", "humano de una persona y sigue aquí.")]
    (p,) = cu.ubicar([{"texto": "que termina con el capital humano de una persona", "pagina_dicha": ""}], partes)
    assert p["estado"] == "exacto" and p["posicion"] == 1


def test_el_fragmento_de_las_extensiones_en_linea_y_al_pie():
    en_linea = 'Lo dice así [1: "durante la formación. Por eso el capital humano no se vende ni se"] y más [2].'
    r = cu.leer(en_linea)
    assert [(p["n"], p["como"]) for p in r["pasajes"]] == [(1, "extension")] and r["sin_pasaje"] == 1
    al_pie = ("Se invierte mientras convenga [1]. Y algo más [2].\n\n**Fuentes:**\n"
              "[1] libro.pdf: supere el costo. En la muestra, la diferencia de ingresos entre niveles\n[2] → libro.pdf")
    r = cu.leer(al_pie)
    assert len(r["pasajes"]) == 1 and r["pasajes"][0]["archivo"] == "libro.pdf" and r["sin_pasaje"] == 1
    assert r["pasajes"][0]["contexto"] == "Se invierte mientras convenga"
    assert "Fuentes" not in r["cuerpo"]
    (u,) = cu.ubicar(r["pasajes"], PARTES)
    assert u["estado"] == "exacto" and u["lugar"] == "p. 47"


def test_las_tarjetas_en_csv():
    csv = 'front,back\n"¿Qué es el capital humano?","Lo que eleva la capacidad productiva futura"\n¿Qué incluye el costo?,"Lo que se deja de ganar, también"'
    r = cu.leer(csv)
    assert r["tipo"] == "tarjetas" and len(r["tarjetas"]) == 2 and r["tarjetas"][1]["dorso"] == "Lo que se deja de ganar, también"
    assert not cu.es_csv(RESPUESTA)
    with pytest.raises(ValueError):
        cu.leer("solo una línea sin comas ni tarjetas", "tarjetas")


def test_lo_que_no_se_importa():
    with pytest.raises(ValueError):
        cu.leer("   ")
    with pytest.raises(ValueError):
        cu.leer("Haz esto.\n<entrada>\nla obra\n</entrada>")
    r = cu.leer("«capital humano» es un término; «la obra»")       # términos cortos: no son citas
    assert r["pasajes"] == []


def test_se_guarda_en_el_diario_como_de_la_ia(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    imps = cu.Importaciones(d)
    leido = cu.leer(RESPUESTA)
    imp = imps.guardar(leido, cu.ubicar(leido["pasajes"], PARTES), titulo="¿Qué es el capital humano?", lugar="p. 45")
    assert imp["origen"] == {"autor": "llm", "herramienta": "Gemini Notebook", "verificacion": "pendiente", "fecha": imp["origen"]["fecha"]}
    assert cu.resumen(imp) == "3 pasajes ubicados · 1 sin ubicar · 2 citas sin pasaje"
    otra = cu.Importaciones(an.Diario.abrir(d.libro))
    assert [i["titulo"] for i in otra.lista] == ["¿Qué es el capital humano?"]
    assert "guia" not in d.estudio or not d.estudio["guia"].get("sesiones")       # aparte de las sesiones de la Guía
    assert otra.quitar(imp["id"]) and cu.Importaciones(an.Diario.abrir(d.libro)).lista == []


def test_el_paquete_para_un_cuaderno_no_lleva_el_texto():
    obra = {"titulo": "Capital humano", "autores": "Muestra", "clave": "muestra2026capital"}
    unidad = {"clave": "seccion", "nombre": "La inversión en capital humano", "lugar": "p. 45"}
    chat = gu.paquete(tecnica_clave="parrafo", perfil_clave="", obra=obra, unidad=unidad, texto="[p. 45 ¶1] Se llama inversión…")
    cuaderno = gu.paquete(tecnica_clave="parrafo", perfil_clave="", obra=obra, unidad=unidad, texto="[p. 45 ¶1] Se llama inversión…",
                          destino="cuaderno")
    assert "Se llama inversión" in chat and "Se llama inversión" not in cuaderno
    assert "entre las fuentes de este cuaderno" in cuaderno and "(p. 45)" in cuaderno and "«…»" in cuaderno


# ------------------------------------------------------------------------------------------------------ el panel
def _piezas(app):
    from nawinchay_app.controladores.cuaderno import Cuaderno
    from nawinchay_app.controladores.fichador import Fichador
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    fichador = Fichador(lector)
    return lector, fichador, Cuaderno(lector, fichador)


def test_panel_importa_va_al_pasaje_y_lo_ficha_con_su_origen(app, escrito, libro_en_calibre):
    lector, fichador, c = _piezas(app)
    avisos = []
    c.aviso.connect(lambda t, n: avisos.append((t, n)))
    assert c.importar(RESPUESTA, "respuesta", "") == ""                 # sin libro abierto no se importa
    assert lector.abrir(str(libro_en_calibre))
    id_ = c.importar(RESPUESTA, "respuesta", "La definición")
    assert id_ and avisos[-1][1] == "aviso"
    imp = c.importaciones[0]
    assert imp["titulo"] == "La definición" and [p["estadoTexto"] for p in imp["pasajes"]][:3] == [
        "p. 45", "p. 46 · la IA dijo p. 99", "no está en este libro"]
    c.ir(id_, 0)
    assert lector.haySeleccion and lector._sel["hoja"] == 3 and lector.hoja == 3
    assert " ".join(lector._sel["texto"].split()).startswith("Se llama inversión en capital humano")
    c.ir(id_, 2)
    assert avisos[-1][1] == "aviso"                                     # el inventado no lleva a ningún lado
    c.fichar(id_, 1)
    d = fichador.datos
    assert d["ia"] and d["herramienta"] == "Gemini Notebook" and d["tipo"] == "parafrasis" and d["pagina"] == "46"
    assert d["parafrasis"] == "Estudiar cuesta también lo que se deja de ganar"
    assert d["literal"].startswith("El costo de estudiar incluye")
    fichador.simular()
    fichador.guardar()
    ficha = next((escrito / "fuentes" / "fichas").glob("*-parafrasis-*.md")).read_text(encoding="utf-8")
    assert "autor: llm" in ficha and "Gemini Notebook" in ficha and "pagina: 46" in ficha
    c.quitar(id_)
    assert c.importaciones == []
    lector._diario.pendiente = False
    lector.cerrar()


def test_panel_tarjetas_y_lo_que_vuelve_sin_pasajes(app, libros):
    lector, _f, c = _piezas(app)
    avisos = []
    c.aviso.connect(lambda t, n: avisos.append((t, n)))
    assert lector.abrir(str(libros["pdf"]))
    assert c.importar("front,back\n¿Qué es?,Algo\n¿Y esto?,Otro", "", "")
    assert c.importaciones[0]["tipo"] == "tarjetas" and "no entran al repaso" in avisos[-1][0]
    assert c.importar("El capital humano rinde después [1][2].", "nota", "")
    assert c.importaciones[0]["tipo"] == "nota" and "Para un cuaderno" in avisos[-1][0]
    lector._diario.pendiente = False
    lector.cerrar()


def test_la_guia_copia_el_prompt_para_un_cuaderno(app, libros, tmp_path, monkeypatch):
    """Con «Para un cuaderno», el prompt (traducido por el `para_ia_externa` del repo de prompts hermano) no lleva el texto
    de la hoja y pide el pasaje literal de cada afirmación; sin marcarlo, como siempre."""
    import shutil
    import textwrap
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication
    traductor = Path(__file__).resolve().parents[2] / "prompts" / "scripts" / "para_ia_externa.py"
    if not traductor.is_file() or "NOTA_CUADERNO" not in traductor.read_text(encoding="utf-8"):
        pytest.skip("sin el repo de prompts con el destino «cuaderno»")
    r = tmp_path / "prompts"
    (r / gu.CARPETA).mkdir(parents=True)
    (r / "scripts").mkdir()
    shutil.copy(traductor, r / "scripts" / "para_ia_externa.py")
    (r / gu.CARPETA / "prompt_06_explicacion_por_niveles.md").write_text(textwrap.dedent("""\
        ---
        tipo: prompt
        ---
        # Prompt 06 — Explicación por niveles

        ## 1 Rol

        Eres un tutor que explica después del intento.
        """), encoding="utf-8")
    monkeypatch.setenv("PROMPTS_DIR", str(r))
    monkeypatch.delitem(__import__("sys").modules, "para_ia_externa", raising=False)
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.guia import Guia
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    g = Guia(lector, Estudio(lector))
    assert lector.abrir(str(libros["pdf"]))
    lector.irAHoja(3)
    g.elegirTecnica("explicar")
    g.fijarParaCuaderno(False)
    g.copiarPrompt()
    chat = QGuiApplication.clipboard().text()
    assert "Se llama inversión" in chat and "Todo lo que necesitas va en este mensaje" in chat
    g.fijarParaCuaderno(True)
    assert g.paraCuaderno
    g.copiarPrompt()
    para_cuaderno = QGuiApplication.clipboard().text()
    assert "Se llama inversión" not in para_cuaderno and "ya está entre las fuentes del cuaderno" in para_cuaderno
    assert "Todo lo que necesitas va en este mensaje" not in para_cuaderno and "entre las fuentes de este cuaderno" in para_cuaderno
    g.fijarParaCuaderno(False)
    lector._diario.pendiente = False
    lector.cerrar()
