"""La mesa de trabajo de un escrito (biblioteca-studio, decisiones §9.24) como estante `escrito:<proyecto>`: sus fuentes
en el orden del manifiesto —no alfabético ni por última lectura—, con el porqué de cada una, y lo que le falta a la vista.

`lib/consulta.py fuentes` de biblioteca-studio se sustituye por su contrato (las claves que declara su
`docs/consumidores.md`): quién lo produce bien es asunto de ese repo y de sus pruebas; aquí se prueba que Ñawinchay lo
consume bien. Así ninguna prueba abre la biblioteca de Calibre real ni escribe en ninguna base.
"""
from pathlib import Path
from types import SimpleNamespace

from nawinchay_app import aplicacion, estantes

PROYECTO = "reports/2026-11-19-informe-de-muestra"


def _fuente(orden, **cambios) -> dict:
    """Una fila del contrato de `fuentes`, con todas sus claves."""
    return dict({"orden": orden, "calibre_id": None, "clave": "", "clave_zotero": "", "discrepa_clave": False,
                 "titulo": "", "autores": [], "anio": "", "archivo": "", "portada": "", "uso": "", "nota": "",
                 "anexo": "", "fichas": 0, "insertar": "", "falta": False}, **cambios)


def _mesa(pdf: Path, zip_: Path) -> list[dict]:
    """Las cinco situaciones de una mesa, en el orden en que el autor la armó: una obra con archivo y fichas; una
    declarada que el índice ya no tiene; una todavía sin catalogar; una en un formato que aquí no se lee; y la obra que
    se está leyendo, puesta al final a propósito (por última lectura saltaría al principio)."""
    return [
        _fuente(1, calibre_id=9001, clave="muestra2026capital", clave_zotero="muestra2026capital", titulo="Capital humano",
                autores=["Muestra"], anio="2026", archivo=str(pdf), uso="marco teórico de la inversión", fichas=2),
        _fuente(2, calibre_id=9777, titulo="Un informe que ya no está en el índice", falta=True),
        _fuente(3, titulo="Una obra por adquirir (paso 02)", uso="dato de contexto", falta=True),
        _fuente(4, calibre_id=9002, titulo="Nota de prensa guardada", autores=["Congreso de la República"], anio="2025",
                archivo=str(zip_), uso="fecha de la aprobación"),
        _fuente(5, calibre_id=9003, clave="muestra2026curso", clave_zotero="muestraCursoDeMuestra2026", discrepa_clave=True,
                titulo="El curso de la muestra", autores=["Muestra"], anio="2026", archivo=str(pdf),
                uso="la obra que se está leyendo", fichas=1),
    ]


def _catalogo(carpeta: Path, titulos: dict[int, str]) -> dict[int, dict]:
    """El catálogo como lo da `catalogo()`: solo los libros con PDF o EPUB."""
    return {cid: {"calibre_id": cid, "titulo": t, "autores": ["Muestra"], "anio": "2026", "serie": "", "formatos": ["PDF"],
                  "carpeta": Path(carpeta).name, "portada": False, "clave": f"muestra2026{cid}", "zotero": ""}
            for cid, t in titulos.items()}


def _datos(aislado, libros, monkeypatch, fuentes=None, escritos=None, lec=None) -> estantes.Datos:
    escritos = escritos if escritos is not None else [{"proyecto": PROYECTO, "carpeta": str(_carpeta(aislado, PROYECTO)),
                                                       "titulo": "Informe de muestra sobre capital humano"}]
    mesas = {}
    if fuentes is not None:
        monkeypatch.setattr(estantes, "mesas_de_escritos", estantes.mesas_de_escritos)
        from nawinchay_app import estudio
        monkeypatch.setattr(estudio, "_consulta", lambda: SimpleNamespace(fuentes=lambda carpeta: fuentes.get(str(carpeta), [])))
        mesas = estantes.mesas_de_escritos(escritos)
    cat = _catalogo(aislado / "biblioteca", {9001: "Capital humano", 9003: "El curso de la muestra"})
    return estantes.Datos(cat=cat, carpeta=aislado / "biblioteca", lec=lec, escritos=escritos, mesas=mesas)


def _carpeta(aislado: Path, proyecto: str) -> Path:
    """Un escrito con su manifiesto en el WRITING_DIR temporal (el archivo de verdad: su fecha ordena las mesas)."""
    d = aislado / "escritura" / proyecto
    (d / "fuentes").mkdir(parents=True, exist_ok=True)
    (d / "fuentes" / "fuentes.yml").write_text("proyecto: muestra\nfuentes: []\n", encoding="utf-8")
    return d


def test_el_estante_de_una_mesa_con_sus_fuentes_en_el_orden_del_manifiesto(aislado, libros, monkeypatch):
    zip_ = aislado / "biblioteca" / "Nota (9002)" / "nota.zip"
    zip_.parent.mkdir(parents=True)
    zip_.write_bytes(b"PK")
    carpeta = str(_carpeta(aislado, PROYECTO))
    leido = {9003: [{"origen": "koreader", "fraccion": 0.5, "estado": "", "ultima": "2026-11-30T10:00:00Z", "hoja": 3,
                     "segundos": 600}]}
    datos = _datos(aislado, libros, monkeypatch, fuentes={carpeta: _mesa(libros["pdf"], zip_)},
                   lec={"progreso": leido, "subrayados": {}, "obra": {}, "sincronia": "", "libros": {}})

    grupo = [e for e in datos.estantes() if e["grupo"] == "Mesas de trabajo"]
    assert [e["clave"] for e in grupo] == [f"escrito:{PROYECTO}"] and grupo[0]["n"] == 5
    assert grupo[0]["texto"] == "Informe de muestra sobre capital humano"
    assert grupo[0]["detalle"] == "5 fuentes · 2 faltan · 3 sin fichar · 1 con otra clave que Zotero"

    filas = datos.filas(f"escrito:{PROYECTO}")                      # el orden del manifiesto, aunque la 5 sea la última leída
    assert [f["orden"] for f in filas] == [1, 2, 3, 4, 5]
    assert [f["titulo"] for f in filas] == ["Capital humano", "Un informe que ya no está en el índice",
                                            "Una obra por adquirir (paso 02)", "Nota de prensa guardada",
                                            "El curso de la muestra"]
    assert filas[4]["ultima"] == "2026-11-30T10:00:00Z"             # habría saltado al principio por última lectura
    assert datos.filas(f"escrito:{PROYECTO}", "titulo")[0]["titulo"] == "Capital humano"   # si se pide otro orden, se obedece


def test_el_porque_de_cada_fuente_y_sus_fichas_llegan_a_la_fila(aislado, libros, monkeypatch):
    zip_ = aislado / "biblioteca" / "Nota (9002)" / "nota.zip"
    zip_.parent.mkdir(parents=True)
    zip_.write_bytes(b"PK")
    carpeta = str(_carpeta(aislado, PROYECTO))
    datos = _datos(aislado, libros, monkeypatch, fuentes={carpeta: _mesa(libros["pdf"], zip_)})
    filas = {f["orden"]: f for f in datos.filas(f"escrito:{PROYECTO}")}

    assert filas[1]["detalle"].startswith("marco teórico de la inversión · ")     # el uso va delante
    assert filas[1]["uso"] == "marco teórico de la inversión" and filas[1]["estado"] == "2 fichas de este escrito"
    assert filas[4]["detalle"] == "fecha de la aprobación · Congreso de la República · 2025 · ZIP"
    assert filas[5]["estado"] == "la clave con que cita este escrito no es la de Zotero · 1 ficha de este escrito"
    assert "muestra2026curso" not in filas[5]["estado"]              # la fila no lleva la clave (2026-11-22)
    assert filas[2]["estado"] == "Declarada en el manifiesto y ya no está en el índice"   # sin «sin fichas»: lo dice el estante
    assert filas[1]["clave"] == "c9001" and filas[1]["ruta"] == str(libros["pdf"])      # se abre en el lector con un clic
    assert filas[4]["fuera"] and not filas[1].get("fuera")          # un .zip se abre con su aplicación; el PDF, aquí


def test_lo_que_falta_a_la_mesa_se_ve_atenuado_y_no_se_esconde(aislado, libros, monkeypatch):
    zip_ = aislado / "biblioteca" / "Nota (9002)" / "nota.zip"
    zip_.parent.mkdir(parents=True)
    zip_.write_bytes(b"PK")
    carpeta = str(_carpeta(aislado, PROYECTO))
    fuentes = _mesa(libros["pdf"], zip_)
    fuentes.append(_fuente(6, calibre_id=9004, titulo="En la biblioteca, sin archivo", autores=["Muestra"], anio="2024"))
    datos = _datos(aislado, libros, monkeypatch, fuentes={carpeta: fuentes})
    filas = {f["orden"]: f for f in datos.filas(f"escrito:{PROYECTO}")}

    assert len(filas) == 6                                          # las seis están: ninguna se esconde
    assert filas[2]["existe"] is False and filas[2]["estado"].startswith("Declarada en el manifiesto y ya no está")
    assert filas[3]["existe"] is False and filas[3]["estado"].startswith("Todavía sin catalogar")
    assert filas[6]["existe"] is False and filas[6]["estado"].startswith("En la biblioteca, sin archivo")
    assert filas[3]["clave"] == f"fuente:{PROYECTO}:3"              # sin libro ni ruta, su sitio en la mesa la nombra
    assert filas[2]["metricas"] == [] and filas[1]["metricas"]      # fuera del catálogo no se inventan ceros
    assert [f["existe"] for f in (filas[1], filas[4])] == [True, True]
    assert datos.estantes()[-1]["detalle"] == "6 fuentes · 2 faltan · 1 sin archivo · 4 sin fichar · 1 con otra clave que Zotero"


def test_las_mesas_van_de_la_mas_reciente_a_la_mas_vieja(aislado, libros, monkeypatch):
    """Las mesas se ordenan por cuándo se armó cada manifiesto, y un escrito sin fuentes no es una mesa."""
    viejo, nuevo, vacio = (_carpeta(aislado, f"reports/{n}") for n in ("2026-01-01-viejo", "2026-12-01-nuevo", "2026-06-06-vacio"))
    import os
    os.utime(viejo / "fuentes" / "fuentes.yml", (1_700_000_000, 1_700_000_000))
    os.utime(nuevo / "fuentes" / "fuentes.yml", (1_800_000_000, 1_800_000_000))
    escritos = [{"proyecto": f"reports/{n}", "carpeta": str(c), "titulo": t} for n, c, t in
                (("2026-01-01-viejo", viejo, "El informe viejo"), ("2026-12-01-nuevo", nuevo, "El informe nuevo"),
                 ("2026-06-06-vacio", vacio, "Un informe sin fuentes"))]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={str(viejo): [_fuente(1, titulo="Una", falta=True)],
                            str(nuevo): [_fuente(1, titulo="Otra", falta=True)]})
    grupo = [e for e in datos.estantes() if e["grupo"] == "Mesas de trabajo"]
    assert [e["texto"] for e in grupo] == ["El informe nuevo", "El informe viejo"]
    assert datos.filas("escrito:reports/2026-06-06-vacio") == []     # un estante que no existe no inventa filas


def test_sin_biblioteca_studio_no_hay_mesas_y_la_ventana_sigue(aislado, libros, monkeypatch):
    from nawinchay_app import estudio
    assert estantes.mesas_de_escritos([]) == {}
    monkeypatch.setattr(estudio, "_consulta", lambda: (_ for _ in ()).throw(FileNotFoundError("no hay biblioteca-studio")))
    assert estantes.mesas_de_escritos([{"proyecto": "x", "carpeta": str(aislado), "titulo": "X"}]) == {}

    def revienta(carpeta):
        raise SystemExit("manifiesto roto")

    carpeta = str(_carpeta(aislado, PROYECTO))
    monkeypatch.setattr(estudio, "_consulta", lambda: SimpleNamespace(
        fuentes=lambda c: [_fuente(1, titulo="Una", falta=True)] if c == carpeta else revienta(c)))
    mesas = estantes.mesas_de_escritos([{"proyecto": "roto", "carpeta": "/no/existe", "titulo": "Roto"},
                                        {"proyecto": PROYECTO, "carpeta": carpeta, "titulo": "El bueno"}])
    assert list(mesas) == [PROYECTO]                                # un manifiesto roto no se lleva las demás mesas
    datos = estantes.Datos()
    assert [e for e in datos.estantes() if e["grupo"] == "Mesas de trabajo"] == [] and datos.filas("escrito:x") == []


def test_la_mesa_se_pide_desde_la_linea_de_ordenes(aislado, libros, monkeypatch):
    """`--mesa <proyecto>` no se confunde con el libro, y nombra la mesa por su proyecto o por lo que la distinga."""
    assert aplicacion.argumentos(["--mesa", PROYECTO]) == ("", PROYECTO)
    assert aplicacion.argumentos(["--mesa", PROYECTO, "libro.pdf"]) == ("libro.pdf", PROYECTO)
    assert aplicacion.argumentos(["libro.pdf", f"--mesa={PROYECTO}", "--smoke"]) == ("libro.pdf", PROYECTO)
    assert aplicacion.argumentos(["--smoke"]) == ("", "")

    carpeta = str(_carpeta(aislado, PROYECTO))
    otro = str(_carpeta(aislado, "reports/2026-11-20-otro-informe"))
    datos = _datos(aislado, libros, monkeypatch,
                   escritos=[{"proyecto": PROYECTO, "carpeta": carpeta, "titulo": "Informe de muestra sobre capital humano"},
                             {"proyecto": "reports/2026-11-20-otro-informe", "carpeta": otro, "titulo": "Otro informe de muestra"}],
                   fuentes={carpeta: [_fuente(1, titulo="Una", falta=True)], otro: [_fuente(1, titulo="Otra", falta=True)]})
    assert datos.mesa_que_calza(PROYECTO) == PROYECTO               # el proyecto exacto
    assert datos.mesa_que_calza("capital humano") == PROYECTO       # lo que la distingue, sin tildes ni mayúsculas
    assert datos.mesa_que_calza("informe de muestra") is None       # dos mesas lo dicen: no se adivina
    assert datos.mesa_que_calza("nada de esto") is None and datos.mesa_que_calza("") is None


def test_el_controlador_fija_la_mesa_cuando_la_biblioteca_termina_de_leerse(aislado, libros, monkeypatch, app):
    """La biblioteca se lee en un hilo: la mesa pedida al arrancar se fija al terminar la lectura, no antes."""
    from nawinchay_app.controladores import biblioteca as cb
    carpeta = str(_carpeta(aislado, PROYECTO))
    datos = _datos(aislado, libros, monkeypatch, fuentes={carpeta: [_fuente(1, titulo="Una", falta=True)]})
    avisos, puestos = [], []
    falso = SimpleNamespace(_leido=False, _mesa_pedida="", _datos=datos, _otra_vez=False,
                            aviso=SimpleNamespace(emit=lambda t, n: avisos.append((t, n))),
                            fijarEstante=lambda c: puestos.append(c))
    falso._abrir_mesa = lambda: cb.Biblioteca._abrir_mesa(falso)

    cb.Biblioteca.fijarMesa(falso, "capital humano")
    assert falso._mesa_pedida == "capital humano" and puestos == []        # todavía no se ha leído nada
    falso._leido = True
    cb.Biblioteca._abrir_mesa(falso)
    assert puestos == [f"escrito:{PROYECTO}"] and falso._mesa_pedida == "" and avisos == []

    cb.Biblioteca.fijarMesa(falso, "una mesa que no existe")
    assert puestos == [f"escrito:{PROYECTO}"] and avisos and avisos[0][1] == "aviso"
    assert "Ninguna mesa de trabajo dice «una mesa que no existe»" in avisos[0][0]
