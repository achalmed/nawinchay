"""test_mapa.py — la respuesta de la IA como dato (2026-11-19): el bloque yaml `nawinchay:` que pide el prompt se
separa del cuerpo y se valida; sin bloque o con uno roto, la respuesta se conserva; el mapa junta conceptos y relaciones
de varias sesiones sin distinguir mayúsculas ni tildes."""

from nawinchay_app import guia as gu
from nawinchay_app.mapa import CIERRE, mapa, separar

RESPUESTA = """**Su versión**

Captó la idea central.

```yaml
nawinchay:
  captado:
    - texto: "El capital humano es inversión"
      lugar: "hoja 1 ¶1"
  omitido:
    - "el costo de oportunidad"
  conceptos:
    - termino: "Capital humano"
      definicion: "Gasto que eleva la capacidad productiva futura."
      lugar: "hoja 1 ¶1"
  preguntas: ["¿Cómo se mide el retorno?"]
  etiquetas: [Educación, inversión]
  relaciones:
    - {de: "Capital humano", tipo: causa, a: "Ingreso futuro"}
    - {de: "Educación", tipo: inventado, a: "Capital humano"}
```
"""


def test_separa_el_bloque_y_lo_valida():
    cuerpo, e, problema = separar(RESPUESTA)
    assert problema == "" and "```" not in cuerpo and cuerpo.startswith("**Su versión**")
    assert e["captado"] == [{"texto": "El capital humano es inversión", "lugar": "hoja 1 ¶1"}]
    assert e["omitido"] == [{"texto": "el costo de oportunidad", "lugar": ""}]
    assert e["conceptos"][0]["termino"] == "Capital humano" and e["etiquetas"] == ["educación", "inversión"]
    assert e["relaciones"][1]["tipo"] == "se_relaciona"          # un tipo desconocido no pasa tal cual


def test_sin_bloque_o_roto_conserva_la_respuesta():
    assert separar("Solo texto.") == ("Solo texto.", None, "")
    cuerpo, e, problema = separar("Texto\n```yaml\nnawinchay: [rota\n```")
    assert e is None and problema and cuerpo.startswith("Texto")


def test_el_mapa_junta_sesiones_sin_tildes_ni_mayusculas():
    _c, e1, _p = separar(RESPUESTA)
    e2 = {"conceptos": [{"termino": "capital humano", "definicion": "Otra definición.", "lugar": "hoja 2 ¶1"}],
          "relaciones": [{"de": "capital humano", "tipo": "contrasta", "a": "Capital físico"}], "etiquetas": ["inversión"]}
    m = mapa([{"estructura": e1}, {"estructura": e2}, {"sin": "estructura"}])
    ch = next(c for c in m["conceptos"] if c["termino"].lower() == "capital humano")
    assert ch["veces"] == 2 and len(ch["definiciones"]) == 2 and ch["lugares"] == ["hoja 1 ¶1", "hoja 2 ¶1"]
    assert len(m["relaciones"]) == 3 and ["inversión", 2] in m["etiquetas"]


def test_el_prompt_pide_el_bloque():
    r = gu.prompt("parrafo", "", "texto de muestra")
    assert "nawinchay:" in r["prompt"] and r["prompt"].index(CIERRE.strip()[:40]) < r["prompt"].index("<entrada>")


def test_citas_y_respuestas_de_quien_lee():
    texto = RESPUESTA.replace("  etiquetas:", "  citas:\n    - {texto: \"Es inversión\", lugar: \"hoja 1 ¶1\", tipo: Paráfrasis, por_que: \"marco\"}\n  etiquetas:")
    _c, e, _p = separar(texto)
    assert e["citas"] == [{"texto": "Es inversión", "lugar": "hoja 1 ¶1", "tipo": "parafrasis", "por_que": "marco"}]
    assert e["respuestas"] == []
    r = gu.anotar_respuesta([], "omitido", "el costo", "Dos horas")
    r = gu.anotar_respuesta(r, "omitido", "el costo", "Tres horas")          # cambiar: una sola
    assert [x["texto"] for x in r] == ["Tres horas"]
    assert gu.anotar_respuesta(r, "omitido", "el costo", "  ") == []         # vacía: se quita
    entrada = gu.paquete(tecnica_clave="parrafo", perfil_clave="", obra={"titulo": "T"}, unidad={"nombre": "hoja 1"},
                         texto="x", glosas=[], escrito_por_quien_lee="", sesiones_previas=[
                             {"tecnica": "parrafo", "lugar": "hoja 1", "fecha": "2026-11-19", "estructura": {"respuestas": r}}])
    assert "«el costo» → Tres horas" in entrada


def test_las_tareas_y_el_cuerpo_sin_el_bloque():
    texto = RESPUESTA.replace("nawinchay:\n", "nawinchay:\n  tareas:\n    - {titulo: \"Lea\", detalle: \"Despacio\", minutos: \"25 min\", momento: Durante}\n", 1)
    cuerpo, e, _p = separar(texto)
    assert "nawinchay:" not in cuerpo and "```" not in cuerpo           # el cuerpo sale sin el bloque
    assert e["tareas"] == [{"titulo": "Lea", "detalle": "Despacio", "minutos": 25, "momento": "durante", "accion": "leer",
                            "lugar": ""}] and e["hechas"] == []
    from nawinchay_app.mapa import accion_de
    assert [accion_de(t) for t in ("Formular la pregunta previa", "Evocación sin mirar", "Ficha de obra", "Glosa de duda",
                                   "Autoevaluación", "Vistazo al propósito")] == ["escribir", "escribir", "obra", "glosar", "repasar", "leer"]
    assert gu.marcar_tarea(gu.marcar_tarea([], "Lea", True), "Lea", False) == []
    from nawinchay_app.mapa import accion_de_tarea
    assert accion_de_tarea("Lea párrafo a párrafo y prediga", "anote qué cree") == "leer"      # el título manda


def test_cada_tarea_lleva_a_su_tecnica():
    from nawinchay_app.mapa import tecnica_de
    assert [tecnica_de(t, m) for t, m in (("Vistazo estructural", "antes"), ("Lectura párrafo a párrafo", "durante"),
                                         ("Evocación sin mirar", "despues"), ("Ficha de obra", "despues"),
                                         ("Mapa conceptual", "antes"), ("Mapa conceptual", "despues"),
                                         ("Preguntas de artículo", "durante"))] == \
        ["antes", "parrafo", "recuperar", "cierre", "mapa_previo", "mapa", ""]
    claves = {c for c, *_r in gu.TECNICAS}
    assert {"antes", "parrafo", "recuperar", "cierre", "mapa_previo", "mapa"} <= claves


def test_la_hoja_de_ruta_de_la_obra():
    indice = [{"titulo": "Prólogo", "nivel": 0, "posicion": 3}, {"titulo": "Cap. 1", "nivel": 0, "posicion": 10},
              {"titulo": "1.1", "nivel": 1, "posicion": 12}, {"titulo": "Cap. 2", "nivel": 0, "posicion": 30}]
    r = gu.ruta_de_lectura(indice, 50, 15, [{"posicion": 12, "tecnica": "sesion"}, {"posicion": 40, "tecnica": "parrafo"}])
    assert [(u["titulo"], u["desde"], u["hasta"], u["estado"]) for u in r["unidades"]] == [
        ("Prólogo", 3, 9, "leida"), ("Cap. 1", 10, 29, "en_curso"), ("Cap. 2", 30, 50, "pendiente")]
    assert r["unidades"][1]["plan"] and r["unidades"][2]["sesiones"] == 1 and r["leidas"] == 1 and r["enCurso"] == 1
    # un solo capítulo arriba: se baja al nivel siguiente
    r = gu.ruta_de_lectura([{"titulo": "Libro", "nivel": 0, "posicion": 1}, {"titulo": "A", "nivel": 1, "posicion": 2},
                            {"titulo": "B", "nivel": 1, "posicion": 5}], 9, 1)
    assert [u["titulo"] for u in r["unidades"]] == ["Libro", "A", "B"]
    assert gu.ruta_de_lectura([], 10, 1) == {"hay": False, "unidades": []}


def test_el_pdf_de_una_parte_para_la_ia(tmp_path, monkeypatch):
    """Va a Descargas (DESCARGAS_DIR), no pisa un archivo de quien lee y solo se borra lo que Ñawinchay dejó."""
    monkeypatch.setenv("DESCARGAS_DIR", str(tmp_path / "Descargas"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    descargas = gu.carpeta_para_ia()
    assert descargas == tmp_path / "Descargas" and gu.preparacion_para_ia() == tmp_path / "cache" / "nawinchay" / "para-la-ia"
    assert gu.nombre_para_ia("Macroeconomía", "Primera parte: Introducción", 43, 100) == \
        "Macroeconomía — Primera parte Introducción (hojas 43-100).pdf"
    orden = gu.orden_para_ia("/libros/a.pdf", 43, 100, gu.preparacion_para_ia())
    assert orden is None or (orden[1] == "extraer" and "43-100" in orden and "qpdf" not in orden[0])
    descargas.mkdir(parents=True)
    suyo = descargas / "Parte (hojas 1-2).pdf"
    suyo.write_bytes(b"%PDF de quien lee")
    nuevo = gu.destino_libre(descargas, "Parte (hojas 1-2).pdf")
    assert nuevo.name == "Parte (hojas 1-2) (2).pdf"                  # no se pisa el suyo
    nuevo.write_bytes(b"%PDF")
    gu.CREADOS_PARA_IA.append(nuevo)
    gu.vaciar_para_ia()
    assert [p.name for p in descargas.iterdir()] == ["Parte (hojas 1-2).pdf"]   # Descargas no se vacía: solo lo suyo queda


def test_sin_raphi_saca_las_hojas_con_pikepdf(tmp_path):
    import pytest
    pikepdf = pytest.importorskip("pikepdf")
    origen = tmp_path / "libro.pdf"
    with pikepdf.new() as pdf:
        for _ in range(5):
            pdf.add_blank_page()
        pdf.save(origen)
    gu.extraer_para_ia(str(origen), 2, 4, tmp_path / "parte.pdf")
    with pikepdf.open(tmp_path / "parte.pdf") as parte:
        assert len(parte.pages) == 3


def test_un_valor_con_dos_puntos_sin_comillas_ya_no_pierde_el_bloque():
    # el lector común de lo pegado (prompts/scripts/pegado.py) lo pone entre comillas, como hace Qillqa
    texto = "Respuesta.\n```yaml\nnawinchay:\n  captado:\n    - texto: La tesis: el ahorro precede a la inversión\n      lugar: hoja 3\n```"
    cuerpo, e, problema = separar(texto)
    assert cuerpo == "Respuesta." and problema == ""
    assert e["captado"] == [{"texto": "La tesis: el ahorro precede a la inversión", "lugar": "hoja 3"}]
