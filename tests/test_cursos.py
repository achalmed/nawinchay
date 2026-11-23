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
    (base / "inei_peu" / "curso-tomado.yml").write_text(
        "tipo: curso-tomado\nversion: 1\ntitulo: Python\ninstitucion: INEI\nmodalidad: presencial\nestado: por_empezar\n"
        "modulos:\n  - {id: s01, titulo: Primera clase, ruta: 03_SESIONES/S01}\n", encoding="utf-8")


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
    assert len(presencial) == 1 and presencial[0]["ruta"].endswith("clase-1.pdf") and presencial[0]["modulo"] == "s01"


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
