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
    fichador.aviso.connect(lambda t, n: avisos.append((t, n)))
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
    # un PDF sin páginas impresas: la ficha no toma la hoja por página; la deja vacía y avisa (decisiones §2.13)
    lector._pdf.tiene_etiquetas = lambda: False
    c.fichar(id_, 0)
    assert fichador.datos["pagina"] == "" and "no trae sus páginas impresas" in avisos[-1][0] and "la IA dijo p. 45" in avisos[-1][0]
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


def test_el_tramo_a_seleccionar_con_el_guion_de_corte_y_entre_hojas():
    """QtPdf da el guion de corte de palabra como U+FFFE y `Pdf.buscar` no lo deshace; un pasaje puede seguir en la hoja
    siguiente (cuaderno real, 2026-11-22: 5 de 19 pasajes exactos no se dejaban seleccionar)."""
    hoja = "Another way is a cumulative exam. Administer\ufffe\ning a cumulative exam that forces students to re-\nview the most"
    ini, fin = cu.tramo(hoja, "Administering a cumulative exam that forces students to review the most")
    assert hoja[ini:fin].startswith("Administer") and hoja[ini:fin].endswith("most")
    ini, fin = cu.tramo(hoja, "forces students to review the most important information is another way")   # sigue en la otra hoja
    assert hoja[ini:fin] == "forces students to re-\nview the most"
    assert cu.tramo(hoja, "nada de esto aparece en la hoja") is None
    assert cu.normal("Administer\ufffe\ning  “la ﬁcha”") == 'administering "la ficha"'


def test_la_afirmacion_de_cada_pasaje_en_respuestas_largas():
    """Como responde un cuaderno real (2026-11-22): partes de una línea separadas por «·», listas de citas entre paréntesis,
    tablas y dos citas en una oración. Cada pasaje lleva la frase que va antes de él, no la línea entera."""
    texto = (
        "SU IDEA PRINCIPAL: captó que estudiar rinde después «Se llama inversión en capital humano a todo gasto que eleva la "
        "capacidad productiva futura» (p. 45) · falta el costo de lo que se deja de ganar «El costo de estudiar incluye los "
        "ingresos que se dejan de percibir» (p. 46).\n"
        "ORGANIZACIÓN: Causa · señales: conectores de definición («y queda incorporado en quien lo recibe») y "
        "conectores de causa («Por eso el capital humano no se vende ni se hipoteca»).\n"
        "| Párrafos 1-2 | Definir | La inversión se define por su rendimiento futuro. | «Su rasgo común es que el rendimiento "
        "llega después del gasto» (p. 45) |\n"
        "Asimismo, el costo incluye ingresos perdidos «durante la formación. Por eso el capital humano no se vende» (p. 46), "
        "y el crédito escasea «el crédito para financiarlo es escaso» (p. 46).")
    ctx = {p["texto"][:20]: p["contexto"] for p in cu.leer(texto)["pasajes"]}
    assert ctx["Se llama inversión e"] == "captó que estudiar rinde después"
    assert ctx["El costo de estudiar"] == "falta el costo de lo que se deja de ganar"
    assert ctx["Por eso el capital h"] == "conectores de causa"
    assert ctx["y queda incorporado "] == "señales: conectores de definición"
    assert ctx["Su rasgo común es qu"] == "La inversión se define por su rendimiento futuro"
    assert ctx["durante la formación"] == "Asimismo, el costo incluye ingresos perdidos"
    assert ctx["el crédito para fina"] == "el crédito escasea"


def test_sin_paginas_impresas_no_hay_falsa_alarma():
    """Un PDF sin /PageLabels se rotula «hoja N»; la página que dice la IA no se compara con la hoja (cuaderno real,
    2026-11-22: el aviso saltaba en los 16 pasajes)."""
    from nawinchay_app.controladores.cuaderno import _estado
    partes = [(h, f"hoja {h}", "\n".join(l)) for h, l in enumerate(muestra.PARRAFOS_PDF, start=1)]
    (p,) = cu.ubicar(cu.leer(RESPUESTA)["pasajes"][:1], partes)
    assert p["lugar"] == "hoja 3" and p["pagina_dicha"] == "45" and not p["discrepa"]
    assert _estado(p) == "hoja 3 (la IA dijo p. 45)"


def test_las_instrucciones_caben_en_la_configuracion_del_chat():
    tecnica = "# Técnica\n\n" + "x" * 6000
    perfil = "## 1 Rol\n" + "r" * 800 + "\n## 3 Objetivo\n" + "o" * 500 + "\n## 5 Flujo\n" + "\n".join("f" * 90 for _ in range(40)) \
        + "\n## 6 Restricciones\n" + "s" * 700 + "\n## 7 Formato de salida\n" + "t" * 900
    texto, recortado = gu.encajar(tecnica, "Norma jurídica", perfil)
    assert len(texto) <= gu.LIMITE_INSTRUCCIONES and recortado and texto.startswith(tecnica)
    assert "## 7 Formato" not in texto and "## 5 Flujo" in texto and "recortado" in texto
    corto, recorte = gu.encajar("# Técnica\n\nbreve", "Artículo", "## 5 Flujo\nlee")
    assert not recorte and "Perfil del documento que se lee (Artículo)" in corto and corto.endswith("lee")


def test_la_pregunta_cabe_en_la_caja_del_chat():
    entrada = "Técnica: X\nLo que quien lee ya marcó en esta parte (intención, pasaje, lugar, nota):\n" + "\n".join(
        f"- [cita] «{'pasaje largo ' * 30}» (p. {n})" for n in range(30)) + "\n\nEl texto de la unidad no va aquí."
    texto, recortado = gu.pregunta_para_cuaderno("Sección", entrada)
    assert len(texto) <= gu.LIMITE_PREGUNTA and recortado
    assert texto.startswith("Técnica: Sección.") and "<entrada>" in texto and "El texto de la unidad no va aquí." in texto
    assert texto.count("- [cita]") < 30


def test_la_guia_copia_instrucciones_y_pregunta_para_un_cuaderno(app, libros, tmp_path, monkeypatch):
    """Con «Para un cuaderno», dos piezas (cuaderno real, 2026-11-22: la caja del chat no pasa de unos 3 750 caracteres y
    «Configure Chat › Custom» admite 10 000): las instrucciones, condensadas por el destino «cuaderno» del repo de prompts
    hermano, y la pregunta, sin el texto de la hoja. El panel recuerda de qué técnica son las instrucciones del chat."""
    import shutil
    import textwrap
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication
    traductor = Path(__file__).resolve().parents[2] / "prompts" / "scripts" / "para_ia_externa.py"
    if not traductor.is_file() or "SECCIONES_FUERA_DEL_CUADERNO" not in traductor.read_text(encoding="utf-8"):
        pytest.skip("sin el repo de prompts con el destino «cuaderno» condensado")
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

        ## 2 Contexto

        Marcos y obras que no caben en el chat del cuaderno.

        ## 5 Flujo

        1. Pide el intento.
        """), encoding="utf-8")
    monkeypatch.setenv("PROMPTS_DIR", str(r))
    monkeypatch.delitem(__import__("sys").modules, "para_ia_externa", raising=False)
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.guia import Guia
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    g = Guia(lector, Estudio(lector))
    avisos = []
    g.aviso.connect(lambda t, n: avisos.append((t, n)))
    assert lector.abrir(str(libros["pdf"]))
    lector.irAHoja(3)
    g.elegirTecnica("explicar")
    g.fijarParaCuaderno(False)
    g.copiarPrompt()
    chat = QGuiApplication.clipboard().text()
    assert "Se llama inversión" in chat and "Todo lo que necesitas va en este mensaje" in chat
    g.fijarParaCuaderno(True)
    assert g.paraCuaderno and g.instruccionesCuaderno == "ninguna"
    g.copiarPrompt()
    pregunta = QGuiApplication.clipboard().text()
    assert "Se llama inversión" not in pregunta and "<entrada>" in pregunta and len(pregunta) <= gu.LIMITE_PREGUNTA
    assert "Eres un tutor" not in pregunta and "Instrucciones del chat" in avisos[-1][0]
    g.copiarInstrucciones()
    instrucciones = QGuiApplication.clipboard().text()
    assert "Eres un tutor" in instrucciones and "Cada mensaje trae la entrada" in instrucciones
    assert "Marcos y obras" not in instrucciones and "<entrada>" not in instrucciones
    assert len(instrucciones) <= gu.LIMITE_INSTRUCCIONES and g.instruccionesCuaderno == "al_dia"
    g.elegirTecnica("parrafo")
    assert g.instruccionesCuaderno == "otras" and g.instruccionesCuadernoDe == gu.tecnica("explicar")["titulo"]
    g.fijarParaCuaderno(False)
    lector._diario.pendiente = False
    lector.cerrar()


def test_el_aviso_de_datos_sensibles_al_copiar(tmp_path, monkeypatch):
    """C12.3 (2026-11-23): al copiar un prompt que declara `datos_sensibles`, Ñawinchay lo avisa, con el traductor del
    repo de prompts cargado por el módulo común de `core` (`core/py-common/ia_externa.py`)."""
    import shutil
    from pathlib import Path

    from nawinchay_app import entorno
    traductor = Path(__file__).resolve().parents[2] / "prompts" / "scripts" / "para_ia_externa.py"
    if entorno.ia_externa() is None or not traductor.is_file():
        pytest.skip("sin core/py-common/ia_externa.py o sin el repo de prompts hermano")
    r = tmp_path / "prompts"
    (r / "scripts").mkdir(parents=True)
    shutil.copy(traductor, r / "scripts" / "para_ia_externa.py")
    sensible = r / "p.md"
    sensible.write_text("---\ntipo: prompt\ndatos_sensibles: [estudiantes]\n---\n# P\n\nHaz algo.\n", encoding="utf-8")
    comun = r / "q.md"
    comun.write_text("---\ntipo: prompt\ndatos_sensibles: ninguno\n---\n# Q\n\nHaz algo.\n", encoding="utf-8")
    monkeypatch.setenv("PROMPTS_DIR", str(r))
    assert "estudiantes" in gu.aviso_de(sensible)
    assert gu.aviso_de(comun) == ""
    o = entorno.origen_llm("Gemini Notebook")
    assert set(o) == {"autor", "herramienta", "fecha", "verificacion"} and o["autor"] == "llm"
