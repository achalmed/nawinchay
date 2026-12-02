"""tests/test_fase5.py — la fase 5, la maqueta aprobada por el autor (2026-11-19): la Biblioteca (estantes con su cifra,
colecciones de Calibre, filas con el avance aquí y en el lector que va delante, «Para hoy», buscar en la biblioteca, en lo
subrayado y en las fichas), el índice del PDF por títulos, buscar en el libro, la intención elegida y «Aa». Todo sobre la
muestra, con un Calibre de muestra y la base de lectura temporal."""

import os
import time
from pathlib import Path

import pytest

from nawinchay_app import entorno, estantes, muestra
from nawinchay_app.anotaciones import Diario, identificar


@pytest.fixture
def mundo(app, libro_en_calibre, libros):
    """Calibre de muestra (cinco libros, tres series), el libro 9001 leído en KOReader hasta el 80 % (más adelante y más
    tarde que aquí) con dos subrayados, una ficha de obra de Yachay a medias y un escrito con una muestra C14.3 abierta."""
    muestra.calibre(Path(os.environ["CALIBRE_DB"]))
    base, _c, bib = entorno.lectura_base()
    md5 = bib.md5_parcial(libro_en_calibre)
    base.importar([base.Lectura(origen="koreader", alcance=None, libros={9001: {"md5": md5, "titulo": "Capital humano", "autores": "Muestra"}},
                                anotaciones=[{"origen_id": "k:1", "calibre_id": 9001, "hoja": 4, "pagina": "46", "intencion": "cita",
                                              "texto": "el crédito para financiarlo es escaso para la mayoría"},
                                             {"origen_id": "k:2", "calibre_id": 9001, "hoja": 5, "pagina": "47", "intencion": "dato",
                                              "texto": "la diferencia de ingresos ronda el sesenta por ciento"}],
                                progreso=[{"calibre_id": 9001, "hoja": 4, "hojas": 5, "fraccion": 0.8, "estado": "reading",
                                           "ultima": "2099-01-01T00:00:00Z", "segundos": 7200}]),
                   base.Lectura(origen="yachay", alcance=None, fichas_obra=[
                       {"origen_id": "y1", "calibre_id": 9001, "version": 3,
                        "ficha": {"pregunta": "¿Por qué se invierte en formarse?", "metodo": "Valor presente", "datos": "Censos"}}])],
                  aplicar=True)
    d = Diario.abrir(identificar(libro_en_calibre))
    d.avanzar(hoja=3, hojas=5, fraccion=0.5)
    d.progreso["pagina"] = "45"
    d.guardar()
    escrito = Path(os.environ["WRITING_DIR"]) / "reports" / "2026-11-19-informe-de-muestra"
    (escrito / "registro").mkdir(parents=True, exist_ok=True)
    (escrito / "proyecto.yaml").write_text("titulo: Informe de muestra\n", encoding="utf-8")
    (escrito / "registro" / "muestra-parafrasis-2026-11-19.yml").write_text(
        "tipo: muestra_parafrasis\nsemilla: 20261118\nfichas:\n- ficha: a.md\n  resultado: ''\n- ficha: b.md\n  resultado: coincide\n",
        encoding="utf-8")
    return {"pdf": libro_en_calibre}


def test_estantes_con_su_cifra_y_las_colecciones(mundo):
    datos = estantes.Datos.leer()
    e = {x["clave"]: x for x in datos.estantes()}
    assert e["leyendo"]["n"] == 1 and e["fichar"]["n"] == 2 and e["todos"]["n"] == 5 and e["leidos"]["n"] == 0
    assert e["serie:Tesis de retornos"]["n"] == 2 and e["serie:Tesis de retornos"]["grupo"] == "Colecciones de Calibre"
    assert [f["calibre_id"] for f in datos.filas("serie:Métodos de datafw")] == [9002, 9005] or \
        sorted(f["calibre_id"] for f in datos.filas("serie:Métodos de datafw")) == [9002, 9005]
    assert len(datos.filas("todos")) == 5


def test_la_fila_dice_donde_va_cada_lector_y_ofrece_seguir_ahi(mundo):
    f = estantes.Datos.leer().filas("leyendo")[0]
    assert f["titulo"] == "Capital humano: muestra de Ñawinchay" and f["detalle"] == "Muestra · 1964 · PDF"
    assert f["estado"].startswith("KOReader va delante: hoja 4") and "Aquí, p. 45 (hoja 3)" in f["estado"]
    assert f["seguir"] == {"origen": "KOReader", "fraccion": 0.8, "hoja": 4}
    assert f["fraccion"] == 0.5 and f["fraccionOtro"] == 0.8 and f["tiempo"] == "2 h 00 min"
    assert f["metricas"] == ["2 subrayados", "2 sin ficha", "ficha de obra 3/6"]
    assert f["sinClave"] is True                      # el Calibre de muestra no tiene índice con clave


def test_la_fila_no_muestra_la_clave_de_cita_pero_se_busca_por_ella(mundo):
    # 2026-11-22, pedido del autor: «autores · año · formato», sin la clave de Better BibTeX (no le dice nada al leer)
    datos = estantes.Datos.leer()
    cid = datos.filas("leyendo")[0]["calibre_id"]
    datos.cat[cid]["clave"] = "bakerEvaluacionImpactoProyectos2000"
    f = datos.fila(cid)
    assert f["detalle"] == "Muestra · 1964 · PDF" and "baker" not in f["detalle"]
    assert [l["calibre_id"] for l in datos.buscar("bakerEvaluacionImpacto")["libros"]] == [cid]


def test_para_hoy(mundo):
    hoy = estantes.Datos.leer().para_hoy()
    por = {p["accion"]: p for p in hoy}
    assert por["fichar"]["n"] == "2 subrayados" and por["fichar"]["detalle"] == "1 cita y 1 dato; la página ya está"
    assert por["muestra"]["n"] == "1 paráfrasis" and "20261118" in por["muestra"]["detalle"]
    assert por["obra"]["n"] == "3 de 6" and por["obra"]["detalle"] == "faltan Hallazgo, Límites y Uso que le daré"
    assert any(p["tipo"] == "mensaje" and "no tiene clave de Zotero" in p["titulo"] for p in hoy)


def test_buscar_en_la_biblioteca_en_lo_subrayado_y_sin_tildes(mundo):
    datos = estantes.Datos.leer()
    r = datos.buscar("econometria")
    assert [f["calibre_id"] for f in r["libros"]] == [9004]
    r = datos.buscar("CREDITO financiarlo")
    assert [s["uid"] != "" and s["libro"] for s in r["subrayados"]] == ["Muestra (1964)"] and r["subrayados"][0]["lugar"] == "p. 46"
    assert datos.buscar("   ") == {"libros": [], "subrayados": [], "fichas": []}


def test_la_biblioteca_en_la_ventana(mundo):
    from nawinchay_app.controladores.biblioteca import Biblioteca
    b = Biblioteca()                                  # sin tareas: lee en el acto
    b.recargar()
    assert b.leida and b.estante == "leyendo" and len(b.filas) == 1 and b.tituloLista == "Leyendo ahora"
    abiertos = []
    b.abrirCon.connect(lambda ruta, que: abiertos.append((ruta, que)))
    b.seguirAhi(b.filas[0]["clave"])
    assert abiertos and abiertos[0][0].endswith(".pdf") and abiertos[0][1]["hoja"] == 4
    b.fijarEstante("serie:Tesis de retornos")
    assert len(b.filas) == 2 and b.tituloLista == "Tesis de retornos"
    b.fijarOrden("titulo")
    assert [f["titulo"][:7] for f in b.filas] == ["Capital", "Escolar"]
    b.buscar("sesenta por ciento")
    assert b.filas == [] and len(b.subrayados) == 1 and b.tituloLista == "Lo que dice «sesenta por ciento»"
    b.abrirSubrayado(9001, b.subrayados[0]["uid"])
    assert abiertos[-1][1] == {"panel": "glosas", "glosa": b.subrayados[0]["uid"]}
    hoy = [p["accion"] for p in b.paraHoy]
    b.accionHoy(hoy.index("obra"))
    assert abiertos[-1][1] == {"panel": "obra"}
    assert "1 leyendo · 2 por fichar" in b.resumen


def test_lo_pedido_mientras_se_lee_no_se_pierde(mundo):
    from nawinchay_app.controladores.biblioteca import Biblioteca
    b = Biblioteca()
    b._cargando = True
    b.recargar()                                      # se pidió releer en medio de una lectura
    assert b._otra_vez
    b._cargando = False
    b._listo(estantes.Datos())                        # al terminar la primera, se vuelve a leer
    assert b.leida and len(b.filas) == 1 and not b._otra_vez


def _lector(app):
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    return lector


def test_el_indice_del_pdf_por_titulos_y_sus_hojas(app, libros):
    lector = _lector(app)
    lector.abrir(str(libros["pdf"]))
    indice = lector.indice
    titulos = [e for e in indice if e["seccion"] == "Índice"]
    assert [(e["titulo"], e["capitulo"], e["pagina"]) for e in titulos] == [
        ("La inversión en capital humano", 3, "45"), ("Costos y retornos", 4, "46"), ("La decisión de estudiar", 5, "47")]
    assert [e["titulo"] for e in indice if e["seccion"] == "Hojas"] == ["p. i", "p. ii", "p. 45", "p. 46", "p. 47"]
    lector.irAEntrada(1)
    assert lector.hoja == 4
    lector._diario.pendiente = False
    lector.cerrar()


def test_buscar_en_el_libro_y_resaltar_con_la_intencion_elegida(app, libros):
    lector = _lector(app)
    lector.abrir(str(libros["pdf"]))
    lector.buscarEnLibro("capital humano")
    assert len(lector.hallazgos) == 4 and [h["lugar"] for h in lector.hallazgos] == ["p. ii", "p. 45", "p. 45", "p. 46"]
    assert lector.haySeleccion and lector.seleccionTexto.lower() == "capital humano" and lector.hoja == 2   # el índice impreso
    primero = lector.hallazgo
    lector.siguienteHallazgo(-1)
    assert lector.hallazgo == (primero - 1) % len(lector.hallazgos)        # da la vuelta
    lector.fijarIntencion("concepto")
    clave = lector.anotarActual()
    assert clave and lector._diario.anotaciones[-1]["intencion"] == "concepto"
    lector.buscarEnLibro("no aparece en ninguna parte")
    assert lector.hallazgos == [] and lector.hallazgo == -1
    lector._diario.pendiente = False
    lector.cerrar()
    assert lector.buscado == ""

    lector.abrir(str(libros["epub"]))
    marcas = []
    lector.marcarFlujo.connect(lambda i, f: marcas.append((i, f)))
    lector.buscarEnLibro("relevancia")
    assert len(lector.hallazgos) == 2 and lector.capitulo == 2 and marcas
    assert lector._mapa.texto[marcas[-1][0]:marcas[-1][1]].lower() == "relevancia"
    lector._diario.pendiente = False
    lector.cerrar()


def test_aa_fuente_interlineado_columna_y_fondo(app, libros):
    from PySide6.QtGui import QTextDocument
    lector = _lector(app)
    lector.abrir(str(libros["epub"]))
    assert lector.fuentes[0] == {"familia": "", "texto": "Del tema"}
    lector.fijarInterlineado(9)
    assert lector.interlineado == 2.4
    lector.fijarInterlineado(1.7)
    lector.fijarFondo("sepia")
    assert lector.fondo == "sepia" and lector.colorFondo == "#f4ecd8" and lector.colorTexto
    lector.fijarFondo("tema")
    assert lector.colorFondo == "" and lector.colorTexto == ""
    lector.fijarFondo("rojo")                          # lo desconocido no cambia nada
    assert lector.fondo == "tema"
    doc = QTextDocument()
    doc.setHtml(lector.htmlCapitulo)

    class Envoltura:
        def textDocument(self):
            return doc

    lector.fijarFuente("Una Fuente Inventada")
    lector.pintarFlujo(Envoltura())
    assert doc.begin().blockFormat().lineHeight() == pytest.approx(170)
    assert "Una Fuente Inventada" in doc.begin().begin().fragment().charFormat().fontFamilies()
    lector._diario.pendiente = False
    lector.cerrar()


def test_leyendo_ahora_sin_lo_de_paso_y_lo_retirado_vuelve_al_leerlo(mundo, tmp_path, monkeypatch):
    """2026-11-22, pedido del autor: un PDF de Descargas o de una carpeta temporal y uno que ya no está en su ruta no
    ensucian «Leyendo ahora» (van a «Archivos sueltos»); retirar un libro lo saca hasta que se lo lee de nuevo."""
    from nawinchay_app.controladores import biblioteca as cb
    descargas, mios = tmp_path / "Descargas", tmp_path / "apuntes"
    descargas.mkdir()
    mios.mkdir()
    (tmp_path / "config").mkdir(exist_ok=True)        # Descargas, la del escritorio (user-dirs.dirs)
    (tmp_path / "config" / "user-dirs.dirs").write_text(f'XDG_DOWNLOAD_DIR="{descargas}"\n', encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("NAWINCHAY_DE_PASO", raising=False)
    for ruta in (descargas / "Criterios-2025.pdf", mios / "Pedro CF.pdf", mios / "borrado.pdf"):
        ruta.write_bytes(mundo["pdf"].read_bytes())
        cb.apuntar_reciente(str(ruta), ruta.stem, "", "pdf", 0.2)
    (mios / "borrado.pdf").unlink()

    datos = estantes.Datos.leer()
    leyendo = [f["titulo"] for f in datos.filas("leyendo")]
    assert "Pedro CF" in leyendo and "Criterios-2025" not in leyendo and "borrado" not in leyendo
    sueltos = {f["titulo"]: f for f in datos.filas("sueltos")}
    assert set(sueltos) == {"Criterios-2025", "Pedro CF", "borrado"}
    assert sueltos["Criterios-2025"]["dePaso"] and "Descargas" in sueltos["Criterios-2025"]["detalle"]
    assert not sueltos["borrado"]["existe"] and sueltos["borrado"]["estado"].startswith("Ya no está en apuntes")
    assert {e["clave"]: e["n"] for e in datos.estantes()}["sueltos"] == 3

    b = cb.Biblioteca()
    b.recargar()
    capital = next(f for f in b.filas if f["calibre_id"] == 9001)
    assert capital["enLeyendo"]
    b.retirarDeLeyendo(capital["clave"])
    assert all(f["calibre_id"] != 9001 for f in b.filas)
    b.recargar()                                      # se recuerda (<datos>/leyendo.json)
    assert all(f["calibre_id"] != 9001 for f in b.filas)
    retirados = cb.leer_retirados()
    retirados[capital["clave"]] = "2000-01-01T00:00:00Z"   # leído (2099 en KOReader) después de retirarlo: vuelve
    cb.guardar_retirados(retirados)
    b.recargar()
    assert any(f["calibre_id"] == 9001 for f in b.filas)

    pedro = next(f for f in b.filas if f["titulo"] == "Pedro CF")
    b.olvidarFila(pedro["clave"])                     # olvidar un suelto: fuera de los recientes; el archivo sigue
    assert all(f["titulo"] != "Pedro CF" for f in b.filas) and (mios / "Pedro CF.pdf").is_file()
    fuera = []
    b.abrirFuera.connect(lambda programa, ruta: fuera.append((programa, ruta)))
    b.fijarEstante("sueltos")
    b.mostrarEnCarpeta(next(f["clave"] for f in b.filas if f["titulo"] == "Criterios-2025"))
    assert fuera == [("dolphin", str(descargas / "Criterios-2025.pdf"))]


def test_el_ancho_de_las_dos_columnas_se_arrastra_y_se_recuerda(mundo):
    """Pedido del autor sobre una captura (2026-12-02): «quiero poder ajustar estas dos columnas» —la de los estantes y
    la de «Para hoy»—. Lo que se arrastra se guarda en los ajustes y la ventana siguiente lo encuentra, como los
    paneles de la lectura. Un 0 es «esa columna no estaba a la vista»: no se guarda."""
    from nawinchay_app.controladores.biblioteca import Biblioteca
    b = Biblioteca()
    assert b.anchoEstantes == 0 and b.anchoHoy == 0          # sin arrastrar: el ancho de siempre lo pone el QML
    b.fijarAnchos(330.4, 230.0)
    assert b.anchoEstantes == 330 and b.anchoHoy == 230
    b.fijarAnchos(0, 260)                                    # «Para hoy» escondido: solo cambia la otra
    assert b.anchoEstantes == 330 and b.anchoHoy == 260
    assert Biblioteca().anchoEstantes == 330 and Biblioteca().anchoHoy == 260   # la sesión siguiente lo encuentra
