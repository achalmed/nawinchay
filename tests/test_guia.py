"""tests/test_guia.py — la lectura guiada por prompt: el catálogo de técnicas y perfiles, las unidades con sus lugares
(«[p. 45 ¶2]»), el paquete que acompaña al prompt (lo escrito por quien lee va primero), el prompt limpio de un repo de
prompts de muestra, las sesiones en el diario (lo de la IA marcado y por cotejar) y el panel sobre los libros de muestra."""

import textwrap

import pytest

from nawinchay_app import anotaciones as an
from nawinchay_app import guia as gu


# ------------------------------------------------------------------------------------------------------ el catálogo
def test_catalogo_ordenado_por_momento_y_sin_claves_repetidas():
    cat = gu.catalogo()
    claves = [t["clave"] for t in cat]
    assert len(claves) == len(set(claves)) == 16       # con «evaluaciones» (las del curso que se toma, 2026-11-23)
    orden = [m for m, _t in gu.MOMENTOS]
    assert [orden.index(t["momento"]) for t in cat] == sorted(orden.index(t["momento"]) for t in cat)
    for t in cat:
        assert t["archivo"].startswith("prompt_") and t["pide"] and t["sigue"] and t["unidades"]
    assert len({a for _c, _t, a, _p in gu.PERFILES if a}) == len(gu.PERFILES) - 1


def test_unidades_segun_el_libro():
    assert [u["clave"] for u in gu.unidades_de("parrafo", "pdf", False)] == ["hoja", "seccion"]
    assert [u["clave"] for u in gu.unidades_de("parrafo", "pdf", True)] == ["seleccion", "hoja", "seccion"]
    epub = gu.unidades_de("parrafo", "epub", False)
    assert [u["clave"] for u in epub] == ["seccion"] and epub[0]["texto"] == "Este capítulo"
    assert [u["clave"] for u in gu.unidades_de("cierre", "epub", True)] == ["obra"]


def test_sugerir_perfil():
    assert gu.sugerir_perfil("Ley N.° 27806, Ley de Transparencia") == "norma"
    assert gu.sugerir_perfil("Sentencia del Tribunal Constitucional, Exp. 0001-2020") == "sentencia"
    assert gu.sugerir_perfil("Introducción a la econometría") == "texto"
    assert gu.sugerir_perfil("Capital humano", "pdf", 18) == "articulo"
    assert gu.sugerir_perfil("Capital humano", "epub", 0) == ""


# ------------------------------------------------------------------------------------------------------ las unidades
def test_seccion_del_indice_del_pdf():
    esquema = [{"titulo": "1 Introducción", "hoja": 1, "nivel": 1}, {"titulo": "2 Teoría", "hoja": 5, "nivel": 1},
               {"titulo": "2.1 Supuestos", "hoja": 6, "nivel": 2}, {"titulo": "3 Datos", "hoja": 10, "nivel": 1}]
    assert gu.seccion_de_pdf(esquema, 3, 20) == (1, 4, "1 Introducción")
    assert gu.seccion_de_pdf(esquema, 7, 20) == (6, 9, "2.1 Supuestos")         # la entrada más honda que la contiene
    assert gu.seccion_de_pdf(esquema, 5, 20) == (5, 9, "2 Teoría")
    assert gu.seccion_de_pdf(esquema, 12, 20) == (10, 20, "3 Datos")
    assert gu.seccion_de_pdf([], 7, 20) == (7, 7, "")


def test_parrafos_numerados_con_su_lugar():
    texto = "Primer párrafo con una idea.\n\nSegundo párrafo, con su ejem-\nplo partido.\n"
    assert gu.con_parrafos(texto, "p. 45") == "[p. 45 ¶1] Primer párrafo con una idea.\n[p. 45 ¶2] Segundo párrafo, con su ejemplo partido."
    assert gu.parrafos("Un estudiante dem￾\nostró que el apren­\ndizaje rinde.") == ["Un estudiante demostró que el aprendizaje rinde."]
    ley = "Artículo 1.- OBJETO La ley regula\nla publicación.\nArtículo 2.- ÁMBITO Se aplica a todas\nlas entidades.\n"
    assert [p[:11] for p in gu.parrafos(ley)] == ["Artículo 1.", "Artículo 2."]         # cada artículo abre párrafo
    largo = ("Una línea larga que sigue " * 10).strip() + ".\nOtra línea que empieza y termina.\n"
    assert len(gu.parrafos(largo)) == 2 or len(gu.parrafos(largo)) == 1
    texto, nota = gu.recortar(["a" * 30, "b" * 30, "c" * 30], limite=70)
    assert texto.count("\n\n") == 1 and "faltan 1 de 3" in nota


def test_paquete_pide_primero_lo_de_quien_lee():
    e = gu.paquete(tecnica_clave="explicar", perfil_clave="norma", obra={"titulo": "Ley 1", "clave": "ley1"},
                   unidad={"clave": "seleccion", "nombre": "el pasaje", "lugar": "p. 3"}, texto="[p. 3 ¶1] Artículo 1.",
                   glosas=[{"texto": "Artículo 1", "intencion": "duda", "pagina": "3", "nota": "¿a quién obliga?"}])
    assert "Tipo de documento: Norma jurídica" in e and "(aún nada: pídeselo" in e
    assert "[duda] «Artículo 1» (p. 3) — nota: ¿a quién obliga?" in e and e.endswith("[p. 3 ¶1] Artículo 1.")
    e2 = gu.paquete(tecnica_clave="explicar", perfil_clave="", obra={}, unidad={"clave": "hoja"}, texto="x",
                    escrito_por_quien_lee="Creo que define el ámbito.")
    assert "Creo que define el ámbito." in e2 and "por reconocer" in e2


# ------------------------------------------------------------------------------------------------------ el prompt
@pytest.fixture
def repo(tmp_path, monkeypatch):
    r = tmp_path / "prompts"
    (r / gu.CARPETA).mkdir(parents=True)
    (r / gu.CARPETA / "prompt_06_explicacion_por_niveles.md").write_text(textwrap.dedent("""\
        ---
        tipo: prompt
        id: prompt_06_explicacion_por_niveles
        ---
        # Prompt 06 — Explicación por niveles

        ## 1 Rol

        Eres un tutor que explica después del intento.
        """), encoding="utf-8")
    (r / gu.CARPETA / "prompt_23_perfil_norma_juridica.md").write_text("---\ntipo: prompt\n---\n# Perfil norma\n\nLee artículo por artículo.\n",
                                                                     encoding="utf-8")
    monkeypatch.setenv("PROMPTS_DIR", str(r))
    return r


def test_prompt_con_su_perfil_y_su_entrada(repo):
    r = gu.prompt("explicar", "norma", "Unidad: x")
    assert r["fuente"] == f"{gu.CARPETA}/prompt_06_explicacion_por_niveles.md" and r["perfil"].endswith("norma_juridica.md")
    p = r["prompt"]
    assert "tipo: prompt" not in p and "Eres un tutor" in p and "Lee artículo por artículo." in p
    assert p.index("Eres un tutor") < p.index("Perfil del documento") < p.index("<entrada>")
    assert gu.prompt("explicar", "", "x")["perfil"] == ""


def test_prompt_sin_el_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("PROMPTS_DIR", str(tmp_path / "no-existe"))
    r = gu.prompt("recuperar", "articulo", "x")
    assert r["fuente"] == "" and "No leas por quien lee" in r["prompt"] and "<entrada>\nx\n</entrada>" in r["prompt"]


def test_el_repo_real_tiene_cada_tecnica_y_cada_perfil():
    repo = gu._repo_prompts()
    if not repo or not (repo / gu.CARPETA).is_dir():
        pytest.skip("sin el repo de prompts con la carpeta de la lectura guiada")
    faltan = [a for _c, _m, _t, a, *_r in gu.TECNICAS if not (repo / gu.CARPETA / f"{a}.md").is_file()]
    faltan += [a for _c, _t, a, _p in gu.PERFILES if a and not (repo / gu.CARPETA / f"{a}.md").is_file()]
    assert not faltan, faltan


# ------------------------------------------------------------------------------------------------------ sesiones
def test_sesiones_en_el_diario(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    s = gu.Sesiones(d)
    assert s.perfil is None
    s.fijar_perfil("articulo")
    s.fijar_borrador("recuperar", "Lo que recuerdo")
    with pytest.raises(ValueError):
        s.guardar(tecnica_clave="recuperar", perfil_clave="articulo", unidad="hoja", lugar="p. 1", propio="  ")
    sin_ia = s.guardar(tecnica_clave="recuperar", perfil_clave="articulo", unidad="hoja", lugar="p. 1", propio="Lo que recuerdo")
    assert "origen_respuesta" not in sin_ia
    con_ia = s.guardar(tecnica_clave="explicar", perfil_clave="articulo", unidad="seleccion", lugar="p. 2", propio="Mi intento",
                       respuesta="La IA explica [p. 2 ¶1].")
    assert con_ia["origen_respuesta"]["autor"] == "llm" and con_ia["origen_respuesta"]["verificacion"] == "pendiente"
    otra = gu.Sesiones(an.Diario.abrir(d.libro))
    assert otra.perfil == "articulo" and len(otra.lista) == 2 and otra.borrador("recuperar") == ""
    assert otra.quitar(sin_ia["id"]) and len(gu.Sesiones(an.Diario.abrir(d.libro)).lista) == 1
    with pytest.raises(ValueError):
        s.fijar_perfil("novela")


# ------------------------------------------------------------------------------------------------------ el panel
def _guia(app):
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.guia import Guia
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    estudio = Estudio(lector)
    return lector, estudio, Guia(lector, estudio)


def test_panel_copia_pega_y_guarda_sobre_el_pdf(app, libros, repo):
    from PySide6.QtGui import QGuiApplication
    lector, estudio, g = _guia(app)
    avisos = []
    g.aviso.connect(lambda t, n: avisos.append((t, n)))
    assert lector.abrir(str(libros["pdf"]))
    assert g.unidad == "obra" and g.tecnica == "antes"
    g.elegirTecnica("explicar")
    assert [u["clave"] for u in g.unidades] == ["hoja"] and g.unidad == "hoja"
    g.fijarPropio("Creo que habla del capital humano.")
    g.copiarPrompt()
    p = QGuiApplication.clipboard().text()
    assert "Eres un tutor" in p and "<entrada>" in p and "[p. " in p and "Creo que habla del capital humano." in p
    QGuiApplication.clipboard().setText(p)
    g.pegarDeLaIa()
    assert g.respuesta == "" and avisos[-1][1] == "aviso"              # pegó el prompt, no la respuesta
    QGuiApplication.clipboard().setText("Su intento va bien; falta el costo de oportunidad [p. 1 ¶2].")
    g.pegarDeLaIa()
    assert g.respuesta.startswith("Su intento")
    g.guardarSesion("Creo que habla del capital humano.")
    assert g.respuesta == "" and len(g.sesiones) == 1 and g.sesiones[0]["ia"] and g.propio == ""
    paneles = []
    g.irAPanel.connect(paneles.append)
    g.elegirTecnica("antes")
    g.seguir()
    assert paneles == ["pasadas"] and estudio.hayCurso
    estudio.pausar()
    lector.cerrar()


def test_panel_capitulo_del_epub_con_parrafos(app, libros, repo):
    lector, _e, g = _guia(app)
    assert lector.abrir(str(libros["epub"]))
    g.elegirTecnica("parrafo")
    assert g.unidad == "seccion"
    unidad, texto, _gl = g.armar_unidad()
    assert unidad["lugar"].startswith("cap. ") and f"[{unidad['lugar']} ¶1]" in texto
    g.elegirTecnica("cierre")
    unidad, texto, _gl = g.armar_unidad()
    assert unidad["clave"] == "obra" and texto.startswith("Índice:")
    lector.cerrar()


# ------------------------------------------------------------------------------------------- lengua, consultas, rápidas
def test_lengua_del_texto():
    en = "The results show that practice testing is one of the most effective strategies for students, and that rereading is not."
    es = "Los resultados muestran que la práctica de evocación es una de las estrategias más eficaces para los estudiantes y que releer no lo es."
    assert gu.lengua(en) == "inglés" and gu.lengua(es) == "español" and gu.lengua("Hola") == ""
    e = gu.paquete(tecnica_clave="otra_lengua", perfil_clave="", obra={}, unidad={"clave": "hoja"}, texto=en, idioma="inglés",
                   consultadas=[{"palabra": "rereading", "lugar": "p. 14"}])
    assert "Lengua del texto: inglés" in e and "rereading (p. 14)" in e


def test_consultas_en_el_diario(libros):
    d = an.Diario.abrir(an.identificar(libros["epub"]))
    s = gu.Sesiones(d)
    s.consultar("  costo de  oportunidad ", "cap. 1")
    s.consultar("costo de oportunidad", "cap. 1")                  # la misma, seguida, no se repite
    assert [c["palabra"] for c in gu.Sesiones(an.Diario.abrir(d.libro)).consultadas] == ["costo de oportunidad"]


def test_rapida_desde_la_seleccion(app, libros, repo):
    from PySide6.QtGui import QGuiApplication
    lector, _e, g = _guia(app)
    paneles = []
    g.irAPanel.connect(paneles.append)
    assert lector.abrir(str(libros["pdf"]))
    s = lector._pdf.buscar(3, "el rendimiento llega después del gasto")
    lector._sel = dict(s, hoja=3)
    lector.seleccionCambiada.emit()
    g.registrarConsulta("rendimiento")
    g.rapida("vocabulario")
    p = QGuiApplication.clipboard().text()
    assert g.tecnica == "vocabulario" and g.unidad == "seleccion" and paneles == ["guia"]
    assert "el rendimiento llega después del gasto" in p and "rendimiento (p. 45)" in p
    g.rapida("cierre")                                             # no es de las rápidas: no hace nada
    assert g.tecnica == "vocabulario"
    lector.cerrar()
