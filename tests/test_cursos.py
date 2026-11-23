"""Los cursos que se toman (plan «aprender y enseñar», fase 2.1): el estante «Cursos que tomo» con sus módulos en el
orden del curso y su avance, los documentos de un curso presencial y, en la Guía, el perfil 27 con el curso en el
paquete. El registro es el `curso-tomado.yml` de core (`core/py-common/curso_tomado.py`), en un NOTES_DIR temporal."""
from pathlib import Path

from nawinchay_app import cursos, estantes
from nawinchay_app import guia as gu


def _registrar(notas: Path, pdf: Path) -> None:
    base = notas / "40-cursos-y-formacion"
    (base / "caf_13").mkdir(parents=True)
    (base / "caf_13" / "curso-tomado.yml").write_text(
        "tipo: curso-tomado\nversion: 1\ntitulo: Econometría I\ninstitucion: CAF\ndocente: Javier Hualde\nmodalidad: en_linea\n"
        "estado: en_curso\nmodulos:\n  - {id: m00, titulo: Syllabus 13, calibre_id: 9000}\n"
        "  - {id: m01, titulo: Capital humano, calibre_id: 9001}\n"
        "evaluaciones:\n  - {id: c01, titulo: Cuestionario 1, tipo: cuestionario, modulo: m01}\n"
        "bases:\n  - {clave: inei/enaho/2019/sumaria, modulo: m01, uso: regresión}\n", encoding="utf-8")
    sesion = base / "inei_peu" / "03_SESIONES" / "S01"
    sesion.mkdir(parents=True)
    (sesion / "clase-1.pdf").write_bytes(pdf.read_bytes())
    (sesion / "metadata.yml").write_text("x: 1\n", encoding="utf-8")                   # no es material
    resuelta = base / "inei_peu" / "03_SESIONES" / "S01_solucion"
    resuelta.mkdir(parents=True)
    (resuelta / "ejercicios r.xlsx").write_bytes(b"PK")
    (base / "inei_peu" / "curso-tomado.yml").write_text(
        "tipo: curso-tomado\nversion: 1\ntitulo: Python\ninstitucion: INEI\nmodalidad: presencial\nestado: por_empezar\n"
        "modulos:\n  - {id: s01, titulo: Primera clase, ruta: 03_SESIONES/S01, solucion: 03_SESIONES/S01_solucion}\n",
        encoding="utf-8")


def test_el_estante_de_cursos_con_sus_modulos_en_orden_y_su_avance(aislado, libros):
    _registrar(aislado / "notas", libros["pdf"])
    progreso = {9001: [{"origen": "koreader", "fraccion": 0.5, "estado": "", "ultima": "2026-11-23T10:00:00Z"}]}
    lista = cursos.cargar(progreso)
    assert [c["id"] for c in lista] == ["caf_13", "inei_peu"]          # en curso antes que por empezar
    assert lista[0]["resumen"]["fraccion"] == 0.25 and lista[0]["resumen"]["nombreModalidad"] == "En línea"
    datos = estantes.Datos(cursos=lista)
    grupo = [e for e in datos.estantes() if e["grupo"] == "Cursos que tomo"]
    assert [e["clave"] for e in grupo] == ["curso:caf_13", "curso:inei_peu"] and "0 de 2 módulos" in grupo[0]["detalle"]
    filas = datos.filas("curso:caf_13")
    assert [f["modulo"] for f in filas] == ["m00", "m01"] and [f["calibre_id"] for f in filas] == [9000, 9001]
    presencial = datos.filas("curso:inei_peu")
    assert [Path(f["ruta"]).name for f in presencial] == ["clase-1.pdf", "ejercicios r.xlsx"]
    assert presencial[1]["fuera"] and presencial[1]["detalle"] == "s01 · solución · XLSX · se abre con su aplicación"
    assert not presencial[0].get("fuera")


def test_un_modulo_lleva_el_perfil_27_y_el_curso_en_el_paquete(aislado, libros):
    _registrar(aislado / "notas", libros["pdf"])
    cursos.cargar()
    assert cursos.de_obra(9001)[1]["id"] == "m01" and cursos.de_obra(12345) is None
    lineas = cursos.contexto(9001)
    assert lineas[0].startswith("Curso tomado: Econometría I — CAF, Javier Hualde · En línea")
    assert any("Sílabo del curso: «Syllabus 13»" in x for x in lineas)
    assert any("Cuestionario 1 (cuestionario)" in x for x in lineas) and any("inei/enaho/2019/sumaria" in x for x in lineas)
    entrada = gu.paquete(tecnica_clave="evaluaciones", perfil_clave="curso", obra={"titulo": "Capital humano"},
                         unidad={"clave": "obra", "nombre": "la obra"}, texto="Texto.", curso=lineas)
    assert "Tipo de documento: Material de un curso tomado" in entrada and "Módulo: m01, Capital humano" in entrada
    assert gu.tecnica("evaluaciones")["archivo"] == "prompt_15_estudiar_con_las_evaluaciones_del_curso"
    assert gu.perfil("curso")["archivo"] == "prompt_27_perfil_curso_tomado"
    assert gu.sugerir_perfil("Syllabus 13 econometría i") == "curso"


def test_la_guia_abre_las_bases_del_modulo_en_datafw(aislado, libros, monkeypatch):
    """Plan, fase 2.3: con un módulo de un curso abierto, la Guía cuenta sus bases y lanza Datafw Studio con
    `--curso ID --modulo mNN` (sin arrancar nada de verdad)."""
    _registrar(aislado / "notas", libros["pdf"])
    cursos.cargar()
    from types import SimpleNamespace

    from nawinchay_app.controladores import guia as cg
    lanzados = []
    falso = SimpleNamespace(lector=SimpleNamespace(_libro=SimpleNamespace(calibre_id=9001)), aviso=SimpleNamespace(emit=lambda *a: None),
                            _lanzar=lambda argv: lanzados.append(argv) or True)
    main = aislado / "datafw" / "studio" / "main.py"
    main.parent.mkdir(parents=True)
    main.write_text("", encoding="utf-8")
    monkeypatch.setenv("DATAFW_DIR", str(aislado / "datafw"))
    assert cg.Guia.basesDelModulo.fget(falso) == 1
    cg.Guia.abrirBasesEnDatafw(falso)
    assert lanzados and lanzados[0][-4:] == ["--curso", "caf_13", "--modulo", "m01"]


def test_las_practicas_del_curso_salen_de_docencia_bajo_su_modulo(aislado, libros):
    """Las evaluaciones viven en la sección de evaluaciones de docencia: su ficha guarda la serie del curso, y aquí salen
    bajo su módulo como un archivo que se abre para estudiar con él; abierto, la Guía sabe de qué curso es."""
    _registrar(aislado / "notas", libros["pdf"])
    yml = aislado / "notas" / "40-cursos-y-formacion" / "caf_13" / "curso-tomado.yml"
    yml.write_text(yml.read_text(encoding="utf-8") + "coleccion: {serie: CAF 13 - Econometria I}\n", encoding="utf-8")
    exp = aislado / "docencia" / "contenido" / "cursos" / "econometria-i" / "04-evaluaciones" / "practicas" / "2022_pr_01"
    exp.mkdir(parents=True)
    (exp / "2022_pr_01_fuente_enunciado.pdf").write_bytes(libros["pdf"].read_bytes())
    (exp / "2022_pr_01.md").write_text(
        "---\nserie: CAF 13 - Econometria I\nserie_indice:\n- 1.1\nfuentes:\n- archivo: 2022_pr_01_fuente_enunciado.pdf\n"
        "  rol: enunciado\n  titulo_calibre: Ejercicios sesion 01\n- archivo: 2022_pr_01_fuente_solucion.pdf\n  rol: solucion\n---\n",
        encoding="utf-8")
    lista = cursos.cargar()
    filas = estantes.Datos(cursos=lista).filas("curso:caf_13")
    assert [(f["modulo"], f.get("evaluacion", "")) for f in filas] == [("m00", ""), ("m01", ""), ("m01", "2022_pr_01")]
    assert filas[2]["detalle"] == "m01 · práctica · con solución"
    enunciado = str(exp / "2022_pr_01_fuente_enunciado.pdf")
    assert cursos.es_del_curso(None, enunciado) and not cursos.es_del_curso(None, str(libros["pdf"]))
    lineas = cursos.contexto(None, enunciado)
    assert "Evaluación del curso: Ejercicios sesion 01 (practica), del módulo m01, Capital humano" in lineas
    assert any(x.startswith("Clave del curso: la solución está aparte") for x in lineas)
    assert lineas[0].endswith("· En línea") and any("di el módulo y el tema" in x for x in lineas)   # la prueba con una IA (fase 6)


def test_al_fichar_un_modulo_el_curso_va_primero_y_queda_propuesto(aislado, libros, monkeypatch, app):
    """Un estudiante ficha un pasaje del módulo m01 de su curso: el destino propuesto es ese curso, primero en la lista."""
    _registrar(aislado / "notas", libros["pdf"])
    cursos.cargar()
    from types import SimpleNamespace

    from nawinchay_app import estudio
    from nawinchay_app.controladores import fichador as cf
    monkeypatch.setattr(estudio, "_consulta", lambda: SimpleNamespace(usos=lambda cid: []))
    carpeta_curso = str(aislado / "notas" / "40-cursos-y-formacion" / "caf_13")
    falso = SimpleNamespace(_escritos=[{"proyecto": "reports/a", "carpeta": "/x/a", "titulo": "Informe A"},
                                       {"proyecto": "cursos/caf_13", "carpeta": carpeta_curso, "titulo": "Curso: Econometría I"}],
                            escritosCambiados=SimpleNamespace(emit=lambda: None))
    propuesto = cf.Fichador._ordenar_escritos(falso, 9001)
    assert propuesto == carpeta_curso and falso._escritos[0]["texto"] == "Curso: Econometría I · el curso de esta obra"
    cf.Fichador._ordenar_escritos(falso, 12345)                         # un libro que no es de un curso: como siempre
    assert not any("el curso de esta obra" in e["texto"] for e in falso._escritos)


def test_la_ronda_intercalada_trae_los_errores_de_evaluaciones_anteriores(aislado, libros, monkeypatch):
    """Técnica 15, paso 6: abierta la práctica de m02, el paquete trae lo que falló quien lee en la de m01 (lo omitido y
    lo entendido distinto de su sesión guardada), sin decir de qué módulo es."""
    _registrar(aislado / "notas", libros["pdf"])
    yml = aislado / "notas" / "40-cursos-y-formacion" / "caf_13" / "curso-tomado.yml"
    yml.write_text(yml.read_text(encoding="utf-8").replace("  - {id: m01, titulo: Capital humano, calibre_id: 9001}\n",
                   "  - {id: m01, titulo: Capital humano, calibre_id: 9001}\n  - {id: m02, titulo: Dos, calibre_id: 9002}\n")
                   + "coleccion: {serie: CAF 13 - Econometria I}\n", encoding="utf-8")
    for n in (1, 2):
        exp = aislado / "docencia" / "contenido" / "cursos" / "econometria-i" / "04-evaluaciones" / "practicas" / f"2022_pr_0{n}"
        exp.mkdir(parents=True)
        (exp / "e.pdf").write_bytes(libros["pdf"].read_bytes())
        (exp / f"2022_pr_0{n}.md").write_text(f"---\nserie: CAF 13 - Econometria I\nfuentes:\n- archivo: e.pdf\n  rol: enunciado\n"
                                              f"  titulo_calibre: Ejercicios sesion 0{n}\n---\n", encoding="utf-8")
    sesiones = {"2022_pr_01": [{"tecnica": "evaluaciones", "estructura": {
        "distinto": [{"texto": "Confundió la covarianza con la correlación", "lugar": "hoja 1"}], "omitido": []}}],
        "2022_pr_02": []}
    monkeypatch.setattr(cursos, "_sesiones_de", lambda doc: sesiones[Path(doc).parent.name])
    cursos.cargar()
    actual = aislado / "docencia" / "contenido" / "cursos" / "econometria-i" / "04-evaluaciones" / "practicas" / "2022_pr_02" / "e.pdf"
    assert cursos.errores_anteriores(str(actual)) == ["Confundió la covarianza con la correlación"]
    assert any(x.startswith("Errores de quien lee en evaluaciones anteriores del curso") for x in cursos.contexto(None, str(actual)))
    primera = actual.parent.parent / "2022_pr_01" / "e.pdf"
    assert cursos.errores_anteriores(str(primera)) == []                  # la primera no tiene anteriores
