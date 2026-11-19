"""tests/test_anotaciones.py — el diario de un libro y el volcado a la base de lectura (temporal): simular no escribe,
aplicar escribe como origen `nawinchay`, quitar deja la anotación ausente y la ventana ve lo de todos los orígenes."""

import sqlite3

from nawinchay_app import anotaciones as an
from nawinchay_app import entorno


def _filas(sql, *args):
    import os
    c = sqlite3.connect(os.environ["LECTURA_DB"])
    try:
        return c.execute(sql, args).fetchall()
    finally:
        c.close()


def test_identificar_por_md5_sin_calibre(libros):
    lb = an.identificar(libros["pdf"])
    assert lb.calibre_id is None and len(lb.md5) == 32 and lb.clave == f"m{lb.md5}"


def test_identificar_por_carpeta_de_calibre(libros, tmp_path):
    carpeta = tmp_path / "Autora" / "Capital humano (8812)"
    carpeta.mkdir(parents=True)
    copia = carpeta / "muestra.pdf"
    copia.write_bytes(libros["pdf"].read_bytes())
    assert an.identificar(copia).calibre_id == 8812


def test_anotar_guarda_en_el_diario_al_instante(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    a = d.anotar(texto="el rendimiento llega después del gasto", intencion="cita", hoja=3, pagina="45",
                 rects=[[3, 0.1, 0.2, 0.3, 0.02]], nota="definición")
    assert a["id"].startswith("nw-") and a["color"] == an.COLOR["cita"]
    otra = an.Diario.abrir(d.libro)
    assert otra.buscar(a["id"])["nota"] == "definición" and otra.pendiente


def test_intencion_desconocida_falla(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    import pytest
    with pytest.raises(ValueError):
        d.anotar(texto="algo", intencion="otra")


def test_volcar_simula_por_omision(libros):
    import os
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    d.anotar(texto="el rendimiento llega después del gasto", hoja=3, pagina="45", rects=[[3, 0.1, 0.2, 0.3, 0.02]])
    plan = d.volcar()
    assert plan["altas"] == 1
    assert not os.path.exists(os.environ["LECTURA_DB"])          # simular no crea ni escribe la base
    assert d.pendiente


def test_volcar_aplicar_escribe_como_nawinchay_y_quitar_deja_ausente(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    a = d.anotar(texto="el rendimiento llega después del gasto", hoja=3, pagina="45", rects=[[3, 0.1, 0.2, 0.3, 0.02]])
    assert d.volcar(aplicar=True)["altas"] == 1
    assert not d.pendiente
    assert _filas("SELECT origen, origen_id FROM presencias") == [("nawinchay", a["id"])]
    assert d.volcar(aplicar=True)["altas"] == 0                  # volcar dos veces no duplica
    d.quitar(a["id"])
    plan = d.volcar(aplicar=True)
    assert plan["ausentes"] == 1 and plan["borradas"] == 1   # solo vivía aquí: queda borrada (baja lógica)
    assert _filas("SELECT count(*) FROM anotaciones WHERE borrada IS NULL") == [(0,)]


def test_glosas_juntan_otros_origenes(libros):
    base, _c, _b = entorno.lectura_base()
    lb = an.identificar(libros["pdf"])
    ajena = base.Lectura(origen="koreader", anotaciones=[{"origen_id": "x:1", "md5": lb.md5, "hoja": 4, "pagina": "46",
                                                          "texto": "el crédito para financiarlo es escaso", "nota": "ver cap. 2",
                                                          "creada": "2026-11-10T10:00:00Z"}], alcance=None)
    base.importar([ajena], aplicar=True)
    d = an.Diario.abrir(lb)
    d.anotar(texto="el rendimiento llega después del gasto", hoja=3, pagina="45", rects=[[3, 0.1, 0.2, 0.3, 0.02]])
    g = an.glosas(d)
    assert [x["hoja"] for x in g] == [3, 4]
    assert g[0]["propia"] and g[0]["pendiente"] and g[0]["vive_en"] == ["nawinchay"]
    assert not g[1]["propia"] and g[1]["vive_en"] == ["koreader"] and g[1]["nota"] == "ver cap. 2"
    d.volcar(aplicar=True)
    g = an.glosas(d)
    assert len(g) == 2 and g[0]["propia"] and g[0]["uid"] and not g[0]["pendiente"]


def test_progreso_y_sesiones_van_a_la_base(libros):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    d.avanzar(hoja=3, hojas=5, fraccion=0.6, momento=1_000_000)
    d.avanzar(hoja=4, hojas=5, fraccion=0.8, momento=1_000_120)
    d.avanzar(hoja=5, hojas=5, fraccion=1.0, momento=1_002_000)          # más de 10 min después: otra sesión
    assert len(d.sesiones) == 2 and d.sesiones[0]["segundos"] == 120 and d.sesiones[0]["paginas"] == 2
    plan = d.volcar(aplicar=True)
    assert plan["sesiones"]["altas"] == 1 and plan["progreso"]["altas"] == 1      # la segunda aún no tiene tiempo
    assert _filas("SELECT origen, hoja, fraccion FROM progreso") == [("nawinchay", 5, 1.0)]


def test_respaldo_va_a_la_carpeta_temporal(libros, aislado):
    d = an.Diario.abrir(an.identificar(libros["pdf"]))
    d.anotar(texto="el rendimiento llega después del gasto", hoja=3, rects=[[3, 0.1, 0.2, 0.3, 0.02]])
    d.volcar(aplicar=True)
    d.anotar(texto="el crédito para financiarlo es escaso", hoja=4, rects=[[4, 0.1, 0.2, 0.3, 0.02]])
    d.volcar(aplicar=True)                                               # la base ya existe: se respalda antes
    assert list((aislado / "respaldos").rglob("*")), "el respaldo de la puerta va a PUERTA_RESPALDOS"
