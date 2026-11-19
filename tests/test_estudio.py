"""tests/test_estudio.py — pasadas con cronómetro (C3.4), la ficha de obra con sus palabras propias y su viaje a Yachay
(C3.1; con un cliente falso: nunca el Yachay real) y el repaso Leitner de las fichas del libro (C3.2)."""

import json
import textwrap

import pytest

from nawinchay_app import anotaciones as an
from nawinchay_app import estudio as es


def _diario(libros):
    return an.Diario.abrir(an.identificar(libros["pdf"]))


def _obra_comprobada(est):
    """Deja correr los ratos libres en que se extrae el texto del libro y devuelve la obra ya comprobada."""
    from PySide6.QtCore import QCoreApplication
    for _ in range(500):
        obra = {o["clave"]: o for o in est.obra}
        if all(o["estado"] != "comprobando" for o in obra.values()):
            return obra
        QCoreApplication.processEvents()
    raise AssertionError("el texto del libro no terminó de extraerse")


def test_pasadas_un_cronometro_a_la_vez_con_tope(libros):
    d = _diario(libros)
    p = es.Pasadas(d)
    p.empezar(1, ahora=1000)
    assert p.segundos(1, ahora=1300) == 300
    p.empezar(2, ahora=1600)                       # empezar otra pausa la primera
    assert p.datos["1"]["segundos"] == 600 and p.curso["pasada"] == 2
    assert p.pausar(ahora=1600 + 5 * 3600) == 240 * 60        # el tope de 240 min por tramo
    p.terminar(1)
    assert p.datos["1"]["terminada"]
    p.corregir(2, 90)
    assert p.segundos(2) == 5400
    p.nota(2, "El costo incluye lo que se deja de ganar.")
    otra = es.Pasadas(an.Diario.abrir(d.libro))    # todo queda en el diario
    assert otra.datos["2"]["nota"].startswith("El costo") and otra.datos["2"]["corregida"]
    with pytest.raises(ValueError):
        p.corregir(1, 900)


def test_palabras_propias():
    hojas = ["Se llama inversión en capital humano a todo gasto que eleva la capacidad productiva futura de una persona"]
    assert es.palabras_propias("", hojas)["estado"] == "vacía"
    assert es.palabras_propias("La escuela, en corto.", hojas)["estado"] == "corta"
    r = es.palabras_propias("Dice que todo gasto que eleva la capacidad productiva futura de una persona es inversión", hojas)
    assert r["estado"] == "copiada" and r["pasajes"]
    assert es.palabras_propias("Gastar hoy en formarse rinde mañana y queda en quien se forma, como un activo", hojas)["estado"] == "propia"


CLIENTE_FALSO = '''
import json, os
class Conflicto(Exception):
    estado = 409
    def __init__(self):
        super().__init__("lectura_modificada")
        self.codigo, self.version, self.mensaje = "lectura_modificada", 7, "cambió"
        self.actual = {"ficha": {"pregunta": "La de Yachay"}, "version": 7}
class Cliente:
    @classmethod
    def del_llavero(cls):
        return cls()
    def guardar_ficha_obra(self, obra):
        with open(os.environ["REGISTRO_FALSO"], "a") as f:
            f.write(json.dumps(obra) + "\\n")
        if os.environ.get("CONFLICTO_FALSO") and obra["version"] != 7:
            raise Conflicto()
        return {"ficha": obra["ficha"], "version": obra["version"] + 1, "leida_en": ""}
    def dar_por_leida(self, cid):
        return {"leida_en": "2026-11-19T10:00:00Z"}
'''


@pytest.fixture
def yachay_falso(tmp_path, monkeypatch):
    c = tmp_path / "cliente_falso.py"
    c.write_text(textwrap.dedent(CLIENTE_FALSO), encoding="utf-8")
    monkeypatch.setenv("YACHAY_CLIENTE", str(c))
    monkeypatch.setenv("YACHAY_DIR", str(tmp_path / "sin-yachay"))
    monkeypatch.setenv("REGISTRO_FALSO", str(tmp_path / "enviado.jsonl"))
    return tmp_path / "enviado.jsonl"


def test_ficha_de_obra_simula_y_luego_va_a_yachay(app, libro_en_calibre, yachay_falso):
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    est = Estudio(lector)
    lector.abrir(str(libro_en_calibre))
    est.fijarObra("pregunta", "¿Por qué la gente invierte en formarse y qué decide cuánto invierte?")
    est.fijarObra("hallazgo", "Se llama inversión en capital humano a todo gasto que eleva la capacidad productiva futura")
    obra = {o["clave"]: o for o in est.obra}
    assert obra["pregunta"]["estado"] == "comprobando"              # el texto del libro se extrae a ratos, sin congelar
    obra = _obra_comprobada(est)
    assert obra["pregunta"]["estado"] == "propia" and obra["hallazgo"]["estado"] == "copiada"
    est.simularObra()
    assert "Simulación" in est.estadoObra and not yachay_falso.exists(), "simular no envía"
    est.llevarObra(False)
    enviado = json.loads(yachay_falso.read_text().splitlines()[0])
    assert enviado["calibre_id"] == 9001 and enviado["version"] == 0 and enviado["ficha"]["pregunta"].startswith("¿Por qué")
    assert "Llevada a Yachay (versión 1)" in est.estadoObra
    assert lector._diario.estudio.get("obra") is None         # lo llevado ya es la ficha de la base
    lector._diario.pendiente = False
    lector.cerrar()


def test_ficha_de_obra_409_no_pisa(app, libro_en_calibre, yachay_falso, monkeypatch):
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.lector import Lector
    monkeypatch.setenv("CONFLICTO_FALSO", "1")
    lector = Lector()
    lector.fijarVolcarSolo(False)
    est = Estudio(lector)
    lector.abrir(str(libro_en_calibre))
    est.fijarObra("pregunta", "¿Por qué la gente invierte en formarse?")
    est.llevarObra(False)
    assert est.conflictoObra and "versión 7" in est.estadoObra
    assert lector._diario.estudio.get("obra"), "el borrador sigue aquí"
    est.llevarSobreYachay()
    assert "Llevada a Yachay (versión 8)" in est.estadoObra
    lector._diario.pendiente = False
    lector.cerrar()


def test_repaso_de_las_fichas_del_libro(app, escrito, libro_en_calibre, monkeypatch):
    from nawinchay_app.controladores.estudio import Estudio
    from nawinchay_app.controladores.fichador import Fichador
    from nawinchay_app.controladores.lector import Lector
    lector = Lector()
    lector.fijarVolcarSolo(False)
    est = Estudio(lector)
    fichador = Fichador(lector)
    lector.abrir(str(libro_en_calibre))
    lector.seleccionarPdf(3, 52, 108, 250, 112)
    fichador.preparar("textual")
    fichador.fijar("tema", "capital humano")
    fichador.simular()
    fichador.guardar()
    est.recargarRepaso()
    from PySide6.QtCore import QCoreApplication
    for _ in range(2000):                              # las fichas se leen en un hilo aparte (congelaban al abrir)
        if not est.cargandoRepaso:
            break
        QCoreApplication.processEvents()
        import time; time.sleep(0.005)
    assert not est.cargandoRepaso
    t = est.tarjeta
    assert t["hay"] and t["nueva"] and "capital humano" in t["pregunta"] and t["cita"].startswith("Se llama")
    est.mostrar()
    est.responder(True)
    assert est.respondidas == 1 and not est.tarjeta["hay"]
    assert es.repaso().estado([t["clave"]]) == {}, "responder se simula"
    est.guardarRepaso()
    assert es.repaso().estado([t["clave"]])[t["clave"]]["caja"] == 2
    lector._diario.pendiente = False
    lector.cerrar()
