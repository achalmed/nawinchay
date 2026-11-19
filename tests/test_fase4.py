"""tests/test_fase4.py — Markdown con el motor de flujo (anotar y reubicar tras editar el archivo), el diccionario
StarDict (con uno generado aquí; sin diccionarios, la consulta en la web) y las horas de todos los lectores."""

import gzip
import struct

from nawinchay_app import anotaciones as an
from nawinchay_app import diccionario, entorno, motor_markdown


def _lector(app):
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    return lector


def test_markdown_se_lee_con_su_indice_y_sin_frontmatter(libros):
    lb = motor_markdown.abrir(libros["md"])
    assert lb.titulo == "Notas de método"
    assert [e["titulo"] for e in lb.indice] == ["Notas de método", "Estrategia de identificación", "Datos"]
    html = lb.capitulos[0].html
    assert "tipo: nota" not in html and '<table border="1"' in html and "<code>" in html


def test_markdown_se_identifica_por_su_ruta(libros):
    a = an.identificar(libros["md"])
    assert a.formato == "md" and a.calibre_id is None and len(a.md5) == 32
    assert an.identificar(libros["md"]).md5 == a.md5


def test_anotar_un_markdown_y_reubicar_tras_editarlo(app, libros, tmp_path):
    copia = tmp_path / "notas.md"
    copia.write_text(libros["md"].read_text(encoding="utf-8"), encoding="utf-8")
    lector = _lector(app)
    assert lector.abrir(str(copia)) and lector.formato == "md"
    i, f = lector._mapa.buscar("la habilidad omitida está controlada")
    lector.seleccionarFlujo(i, f)
    lector.anotar("duda")
    lector.volcar(False)
    assert lector.glosas[0]["vive_en"] == ["nawinchay"]
    lector.cerrar()
    copia.write_text(copia.read_text(encoding="utf-8").replace("# Notas de método", "# Notas de método\n\nUna línea nueva al comienzo."),
                     encoding="utf-8")
    otro = _lector(app)
    otro.abrir(str(copia))
    g = otro._glosas[0]
    r = otro._rango(g)
    assert r and otro._mapa.texto[r[0]:r[1]] == "la habilidad omitida está controlada"
    otro.irAEntrada(2)                            # «Datos», dentro del mismo archivo
    otro._diario.pendiente = False
    otro.cerrar()


def _stardict(carpeta, entradas, tipo="m"):
    carpeta.mkdir(parents=True, exist_ok=True)
    datos, idx = b"", b""
    for palabra, definicion in sorted(entradas.items(), key=lambda x: x[0].lower()):
        d = definicion.encode("utf-8")
        idx += palabra.encode("utf-8") + b"\0" + struct.pack(">II", len(datos), len(d))
        datos += d
    (carpeta / "prueba.ifo").write_text(f"StarDict's dict ifo file\nversion=2.4.2\nbookname=Diccionario de prueba\n"
                                        f"wordcount={len(entradas)}\nidxfilesize={len(idx)}\nsametypesequence={tipo}\n", encoding="utf-8")
    (carpeta / "prueba.idx").write_bytes(idx)
    (carpeta / "prueba.dict.dz").write_bytes(gzip.compress(datos))


def test_diccionario_stardict(tmp_path, monkeypatch):
    _stardict(tmp_path / "dict", {"elasticidad": "Variación porcentual de una variable ante la de otra.",
                                  "Capital": "Factor de producción <b>acumulado</b>."}, tipo="h")
    monkeypatch.setenv("NAWINCHAY_DICCIONARIOS", str(tmp_path / "dict"))
    r = diccionario.definir("«Elasticidad»,")
    assert r["palabra"] == "Elasticidad" and r["resultados"][0]["definicion"].startswith("Variación porcentual")
    assert diccionario.definir("capital")["resultados"][0]["definicion"] == "Factor de producción acumulado."
    assert r["web"][0]["url"] == "https://dle.rae.es/Elasticidad"


def test_sin_diccionarios_se_ofrece_la_web(tmp_path, monkeypatch):
    monkeypatch.setenv("NAWINCHAY_DICCIONARIOS", str(tmp_path / "ninguno"))
    r = diccionario.definir("retorno")
    assert not r["hayDiccionarios"] and not r["resultados"] and r["web"][1]["url"].endswith("/wiki/retorno")


def test_horas_de_todos_los_lectores(app, libro_en_calibre):
    from nawinchay_app.controladores.estadisticas import Estadisticas
    base, _c, _b = entorno.lectura_base()
    base.importar([base.Lectura(origen="koreader", alcance=None, libros={9001: {"titulo": "Capital humano"}},
                                sesiones=[{"origen_id": "k:s1", "calibre_id": 9001, "inicio": 1_763_000_000, "fin": 1_763_003_600,
                                           "segundos": 3600, "paginas": 20}],
                                progreso=[{"calibre_id": 9001, "fraccion": 0.4, "segundos": 3600, "ultima": "2026-11-18T10:00:00Z"}])],
                  aplicar=True)
    lector = _lector(app)
    est = Estadisticas(lector)
    lector.abrir(str(libro_en_calibre))
    assert est.libro["sesiones"] == 1 and "1 h" in est.libro["tiempo"]
    assert [o["nombre"] for o in est.libro["origenes"]] == ["KOReader"]
    assert len(est.semanas) == 12 and est.total["libros"] >= 1
    lector._diario.pendiente = False
    lector.cerrar()
