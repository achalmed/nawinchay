"""La mesa de trabajo de un escrito (biblioteca-studio, decisiones §9.24) como estante `escrito:<proyecto>`: sus fuentes
en el orden del manifiesto —no alfabético ni por última lectura—, con el porqué de cada una, y lo que le falta a la vista.

También las mesas que el autor guarda él mismo (§9.25): una guardada que repite obra por obra a su escrito no se
lista aparte —sería la misma lista con dos nombres—, y una que dice algo distinto sí, diciendo en qué se distingue.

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


def _guardada(nombre, obras, titulo="", origen="mano", escrito="") -> tuple[dict, list[dict]]:
    """(ficha de `mesas()`, obras de `mesa()`) de una mesa guardada."""
    return ({"mesa": nombre, "titulo": titulo or nombre, "obras": len(obras), "origen": origen, "nota": "",
             "escrito": escrito, "creada": "2026-12-01", "actualizada": "2026-12-01"}, obras)


def _consulta(fuentes: dict, guardadas: list, con_mesas: bool = True) -> SimpleNamespace:
    """El contrato de `lib/consulta.py` que Ñawinchay consume, y nada más. `con_mesas=False` es un biblioteca-studio
    anterior a §9.25, que no tiene esas dos órdenes."""
    obras = {f["mesa"]: o for f, o in guardadas}

    def mesa(nombre):
        if nombre not in obras:
            raise LookupError(f"no hay ninguna mesa «{nombre}»")      # lo que hace la de verdad
        return obras[nombre]

    c = SimpleNamespace(fuentes=lambda carpeta: fuentes.get(str(carpeta), []))
    if con_mesas:
        c.mesas, c.mesa = (lambda: [f for f, _o in guardadas]), mesa
    return c


def _datos(aislado, libros, monkeypatch, fuentes=None, escritos=None, lec=None, guardadas=None,
           con_mesas=True) -> estantes.Datos:
    escritos = escritos if escritos is not None else [{"proyecto": PROYECTO, "carpeta": str(_carpeta(aislado, PROYECTO)),
                                                       "titulo": "Informe de muestra sobre capital humano"}]
    mesas, guardas = {}, {}
    if fuentes is not None or guardadas is not None:
        from nawinchay_app import estudio
        monkeypatch.setattr(estudio, "_consulta", lambda: _consulta(fuentes or {}, guardadas or [], con_mesas))
        mesas = estantes.mesas_de_escritos(escritos)
        guardas = estantes.mesas_guardadas(escritos, mesas)
    cat = _catalogo(aislado / "biblioteca", {9001: "Capital humano", 9003: "El curso de la muestra"})
    return estantes.Datos(cat=cat, carpeta=aislado / "biblioteca", lec=lec, escritos=escritos, mesas=mesas,
                          guardadas=guardas)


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
    assert filas[5]["estado"] == "la clave con que cita esta mesa no es la de Zotero · 1 ficha de este escrito"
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
    assert datos.estante_de_mesa(PROYECTO) == f"escrito:{PROYECTO}"        # el proyecto exacto
    assert datos.estante_de_mesa("capital humano") == f"escrito:{PROYECTO}"   # lo que la distingue, sin tildes
    assert datos.estante_de_mesa("informe de muestra") is None      # dos mesas lo dicen: no se adivina
    assert datos.estante_de_mesa("nada de esto") is None and datos.estante_de_mesa("") is None


def test_el_controlador_fija_la_mesa_cuando_la_biblioteca_termina_de_leerse(aislado, libros, monkeypatch, app):
    """La biblioteca se lee en un hilo: la mesa pedida al arrancar se fija al terminar la lectura, no antes."""
    from nawinchay_app.controladores import biblioteca as cb
    carpeta = str(_carpeta(aislado, PROYECTO))
    datos = _datos(aislado, libros, monkeypatch, fuentes={carpeta: [_fuente(1, titulo="Una", falta=True)]})
    avisos, puestos = [], []
    falso = SimpleNamespace(_leido=False, _mesa_pedida="", _datos=datos, _otra_vez=False, _cargando=False,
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


# ------------------------------------------------------------------- las mesas que el autor guarda él mismo (§9.25)
def _dos_escritos(aislado) -> list[dict]:
    return [{"proyecto": PROYECTO, "carpeta": str(_carpeta(aislado, PROYECTO)), "titulo": "Informe de muestra"},
            {"proyecto": "monographs/2026-11-20-la-raya", "carpeta": str(_carpeta(aislado, "monographs/2026-11-20-la-raya")),
             "titulo": "La raya: usos y errores"}]


def test_una_mesa_guardada_que_repite_a_su_escrito_no_se_lista_dos_veces(aislado, libros, monkeypatch):
    """La decisión del solapamiento: si la guardada dice obra por obra lo mismo que el escrito, la columna la nombraría
    dos veces con dos nombres. Se lista una sola y el escrito dice que la mesa guardada existe."""
    escritos = _dos_escritos(aislado)
    declaradas = [_fuente(1, calibre_id=9001, titulo="Capital humano", uso="marco", archivo=str(libros["pdf"])),
                  _fuente(2, calibre_id=9003, titulo="El curso", uso="método", archivo=str(libros["pdf"]))]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={escritos[0]["carpeta"]: declaradas},
                   guardadas=[_guardada("informe-de-muestra", list(declaradas), titulo="Informe de muestra",
                                        origen="escrito", escrito=f"escritura/{PROYECTO}")])
    assert datos.guardadas["informe-de-muestra"]["igual"] is True
    escritos_col = [e for e in datos.estantes() if e["clave"].startswith("escrito:")]
    assert [e for e in datos.estantes() if e["clave"].startswith("mesa:")] == []
    assert len(escritos_col) == 1 and escritos_col[0]["detalle"].endswith("con mesa guardada")
    # y se llega a ella: su nombre exacto lleva al estante del escrito, que es el que está en la columna
    assert datos.estante_de_mesa("informe-de-muestra") == f"escrito:{PROYECTO}"


def test_una_mesa_guardada_que_dice_algo_distinto_se_lista_y_dice_en_que(aislado, libros, monkeypatch):
    """La guardada es una copia congelada y editable: en cuanto el autor le quita (o le cambia el porqué a) una obra,
    deja de ser la misma lista y tiene su entrada, que dice en qué se distingue de su escrito."""
    escritos = _dos_escritos(aislado)
    declaradas = [_fuente(1, calibre_id=9001, titulo="Capital humano", uso="marco", archivo=str(libros["pdf"])),
                  _fuente(2, titulo="Una que falta", falta=True),
                  _fuente(3, calibre_id=9003, titulo="El curso", uso="método", archivo=str(libros["pdf"]))]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={escritos[0]["carpeta"]: declaradas},
                   guardadas=[_guardada("informe-de-muestra", [declaradas[0], declaradas[2]], titulo="Informe de muestra",
                                        origen="escrito", escrito=f"escritura/{PROYECTO}")])
    assert datos.guardadas["informe-de-muestra"]["igual"] is False
    guardadas = [e for e in datos.estantes() if e["clave"].startswith("mesa:")]
    assert [e["clave"] for e in guardadas] == ["mesa:informe-de-muestra"] and guardadas[0]["n"] == 2
    assert guardadas[0]["detalle"] == "2 obras · 2 de las 3 fuentes de su escrito · 2 sin fichar"
    escrito = [e for e in datos.estantes() if e["clave"].startswith("escrito:")][0]
    assert "con mesa guardada" not in escrito["detalle"]          # no hace falta: la guardada tiene su propia entrada
    filas = datos.filas("mesa:informe-de-muestra")
    # el título de una obra catalogada lo pone Calibre, que es quien manda en metadatos, no el manifiesto
    assert [f["titulo"] for f in filas] == ["Capital humano", "El curso de la muestra"]
    assert filas[0]["detalle"].startswith("marco · ")


def test_una_mesa_guardada_sin_escrito_no_habla_de_fichas(aislado, libros, monkeypatch):
    """Sin escrito no hay dónde contar fichas: `fichas` vale 0 siempre, y pintarlo como «2 sin fichar» se leería como
    «no has fichado nada». El origen da el detalle, como la modalidad de un curso."""
    escritos = _dos_escritos(aislado)
    obras = [_fuente(1, calibre_id=9001, titulo="Ley de muestra", uso="artículo 4", archivo=str(libros["pdf"])),
             _fuente(2, titulo="Una norma sin catalogar", falta=True)]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos, fuentes={},
                   guardadas=[_guardada("normas-del-pl", obras, titulo="Normas del PL de muestra", origen="manifiesto")])
    guardada = [e for e in datos.estantes() if e["clave"].startswith("mesa:")][0]
    assert guardada["detalle"] == "2 obras · de un manifiesto de normas · 1 falta"
    assert "sin fichar" not in guardada["detalle"] and datos.guardadas["normas-del-pl"]["escrito"] is None
    filas = datos.filas("mesa:normas-del-pl")
    assert [f["orden"] for f in filas] == [1, 2] and all("ficha" not in f["estado"] for f in filas)
    assert filas[1]["existe"] is False and filas[1]["clave"] == "fuente:normas-del-pl:2"


def test_mesa_nombra_una_sola_cosa_y_no_adivina(aislado, libros, monkeypatch):
    """`--mesa` significa «la mesa que se llama así», sea de un escrito o guardada. Si dos se llaman igual, ninguna."""
    escritos = _dos_escritos(aislado)
    declaradas = [_fuente(1, calibre_id=9001, titulo="Capital humano", uso="marco", archivo=str(libros["pdf"]))]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={escritos[0]["carpeta"]: declaradas, escritos[1]["carpeta"]: declaradas},
                   guardadas=[_guardada("normas-del-pl", declaradas, titulo="Normas del PL", origen="manifiesto"),
                              _guardada("la-raya-congelada", [], titulo="La raya: usos y errores", origen="escrito",
                                        escrito="escritura/monographs/2026-11-20-la-raya")])
    assert datos.estante_de_mesa("normas-del-pl") == "mesa:normas-del-pl"          # el nombre exacto de una guardada
    assert datos.estante_de_mesa(PROYECTO) == f"escrito:{PROYECTO}"                # el proyecto exacto de un escrito
    assert datos.estante_de_mesa("normas") == "mesa:normas-del-pl"                 # lo que la distingue
    assert datos.estante_de_mesa("raya") is None     # el escrito y su mesa congelada (que le quitó la única obra)
    assert datos.estante_de_mesa("la-raya-congelada") == "mesa:la-raya-congelada"  # por el nombre exacto, sin duda


def test_sin_las_ordenes_nuevas_no_hay_mesas_guardadas_y_la_ventana_sigue(aislado, libros, monkeypatch):
    """Degradación: un biblioteca-studio anterior a §9.25 no tiene `mesas`; y una mesa rota ni se lleva las demás ni se
    esconde: sale en la columna con su error y sin obras, como la obra que le falta a una mesa."""
    escritos = _dos_escritos(aislado)
    obras = [_fuente(1, calibre_id=9001, titulo="Ley", archivo=str(libros["pdf"]))]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos, fuentes={},
                   guardadas=[_guardada("normas-del-pl", obras)], con_mesas=False)
    assert datos.guardadas == {} and [e for e in datos.estantes() if e["clave"].startswith("mesa:")] == []
    assert datos.filas("mesa:normas-del-pl") == [] and datos.estante_de_mesa("normas-del-pl") is None

    from nawinchay_app import estudio
    buena = _guardada("la-buena", obras, titulo="La buena")
    monkeypatch.setattr(estudio, "_consulta", lambda: SimpleNamespace(
        mesas=lambda: [{"mesa": "la-rota", "titulo": "Rota", "obras": 1, "origen": "mano", "nota": "", "escrito": "",
                        "creada": "", "actualizada": ""}, buena[0]],
        mesa=lambda n: buena[1] if n == "la-buena" else (_ for _ in ()).throw(LookupError("rota"))))
    mesas = estantes.mesas_guardadas(escritos, {})
    assert sorted(mesas) == ["la-buena", "la-rota"]       # ni se lleva las demás ni desaparece: sale rota (§9.27)
    assert mesas["la-rota"]["error"] and mesas["la-rota"]["obras"] == [] and mesas["la-rota"]["igual"] is False
    assert not mesas["la-buena"]["error"] and mesas["la-buena"]["obras"]
    rota = [e for e in estantes.Datos(guardadas=mesas).estantes() if e["clave"] == "mesa:la-rota"]
    assert rota and rota[0]["n"] == 0 and rota[0]["detalle"].startswith("no se pudo leer: ")


def test_las_pruebas_leen_el_almacen_temporal_y_nunca_el_del_autor(aislado):
    """`MESAS_DIR` es la costura: el entorno aislado lo apunta a un temporal. Se comprueba con el lector de verdad de
    biblioteca-studio (`consulta.mesas`), que es el que lee ese YAML."""
    import importlib.util
    import os

    bs = Path(os.path.expanduser("~/Documents/biblioteca-studio/lib/consulta.py"))
    if not bs.is_file():
        import pytest
        pytest.skip("sin biblioteca-studio")
    assert os.environ["MESAS_DIR"].startswith(str(aislado))
    (aislado / "mesas" / "de-juguete.yml").write_text(
        "mesa: de-juguete\ntitulo: Mesa de juguete\ncreada: '2026-12-01'\nactualizada: '2026-12-01'\norigen: manifiesto\n"
        "escrito: ''\nobras:\n- calibre_id: 9001\n  clave_bibtex: muestra2026capital\n  titulo: Capital humano\n"
        "  uso: la de la prueba\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location("bs_consulta_mesas", bs)
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    assert [m["mesa"] for m in c.mesas()] == ["de-juguete"]        # solo la de juguete: el almacén real no se toca
    assert c.mesas()[0]["obras"] == 1 and c.mesas()[0]["origen"] == "manifiesto"


def test_la_mesa_pedida_sobrevive_a_una_lectura_que_no_la_tiene(aislado, libros, monkeypatch, app):
    """Si la biblioteca se releyó mientras se leía, la primera lectura puede ser vieja y no tener todavía la mesa. Lo
    pedido no se descarta con ella —ni se avisa de que no existe— mientras quede otra lectura en camino."""
    from nawinchay_app.controladores import biblioteca as cb
    carpeta = str(_carpeta(aislado, PROYECTO))
    vieja = _datos(aislado, libros, monkeypatch, fuentes={}, guardadas=[])
    nueva = _datos(aislado, libros, monkeypatch, fuentes={carpeta: [_fuente(1, titulo="Una", falta=True)]},
                   guardadas=[_guardada("normas-del-pl", [_fuente(1, titulo="Ley", falta=True)], origen="manifiesto")])
    avisos, puestos = [], []
    falso = SimpleNamespace(_leido=True, _mesa_pedida="", _datos=vieja, _cargando=False, _otra_vez=True,
                            aviso=SimpleNamespace(emit=lambda t, n: avisos.append((t, n))),
                            fijarEstante=lambda c: puestos.append(c))
    falso._abrir_mesa = lambda: cb.Biblioteca._abrir_mesa(falso)

    cb.Biblioteca.fijarMesa(falso, "normas-del-pl")          # la lectura vieja no la tiene, pero viene otra
    assert puestos == [] and avisos == [] and falso._mesa_pedida == "normas-del-pl"
    falso._datos, falso._otra_vez = nueva, False             # llega la lectura buena
    cb.Biblioteca._abrir_mesa(falso)
    assert puestos == ["mesa:normas-del-pl"] and avisos == [] and falso._mesa_pedida == ""

    falso._datos = vieja                                     # y una mesa que de veras no existe sí avisa
    cb.Biblioteca.fijarMesa(falso, "no-existe")
    assert avisos and avisos[0][1] == "aviso" and "«no-existe»" in avisos[0][0]


# ------------------------------------------------------------------- agrupadas por tipo (§9.26; pedido del autor)
def test_las_mesas_se_agrupan_por_el_tipo_que_declaran(aislado, libros, monkeypatch):
    """«Esta sección de mesa de trabajo quiero poder agrupar por tipo, monografías, leyes, tesis». El tipo lo declara el
    escrito o la mesa; aquí solo se le pone el nombre con que el autor lo llama («Leyes» para `normas`)."""
    una = [_fuente(1, calibre_id=9001, titulo="Capital humano", archivo=str(libros["pdf"]))]
    escritos = [{"proyecto": "monographs/a", "carpeta": str(_carpeta(aislado, "monographs/a")), "titulo": "Una monografía",
                 "tipo": "monografia"},
                {"proyecto": "theses/b", "carpeta": str(_carpeta(aislado, "theses/b")), "titulo": "Una tesis", "tipo": "tesis"},
                {"proyecto": "reports/c", "carpeta": str(_carpeta(aislado, "reports/c")), "titulo": "Un informe", "tipo": "informe"}]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={e["carpeta"]: list(una) for e in escritos},
                   guardadas=[_guardada("marco-legal", list(una), titulo="Marco legal", origen="manifiesto"),
                              _guardada("del-catalogo", list(una), titulo="Lo que leo suelto", origen="catalogo")])
    for n, ficha in (("marco-legal", "normas"), ("del-catalogo", "lectura")):
        datos.guardadas[n]["ficha"]["tipo"] = ficha
    mesas = [e for e in datos.estantes() if e["clave"].startswith(("escrito:", "mesa:"))]
    grupos = [e["grupo"] for e in mesas]
    assert set(grupos) == {"Monografías", "Tesis", "Informes", "Leyes", "Lecturas"}
    assert grupos == sorted(grupos, key=grupos.index)        # cada grupo, de corrido: el ListView los separa por él
    assert dict(zip([e["texto"] for e in mesas], grupos))["Marco legal"] == "Leyes"
    assert dict(zip([e["texto"] for e in mesas], grupos))["Lo que leo suelto"] == "Lecturas"
    # y el tipo no sale de la carpeta: un escrito que vive en monographs/ pero se declara informe es un informe
    escritos[0]["tipo"] = "informe"
    datos2 = _datos(aislado, libros, monkeypatch, escritos=escritos, fuentes={e["carpeta"]: list(una) for e in escritos},
                    guardadas=[])
    por_clave = {e["clave"]: e["grupo"] for e in datos2.estantes() if e["clave"].startswith("escrito:")}
    assert por_clave["escrito:monographs/a"] == "Informes"


def test_sin_tipo_declarado_las_mesas_siguen_en_un_solo_grupo(aislado, libros, monkeypatch):
    """Degradación: un biblioteca-studio anterior a §9.26 no publica `tipo`. No se inventa ninguno (ni se deduce de la
    carpeta): todas quedan en «Mesas de trabajo», como antes."""
    una = [_fuente(1, calibre_id=9001, titulo="Capital humano", archivo=str(libros["pdf"]))]
    escritos = [{"proyecto": "monographs/a", "carpeta": str(_carpeta(aislado, "monographs/a")), "titulo": "Una monografía"},
                {"proyecto": "theses/b", "carpeta": str(_carpeta(aislado, "theses/b")), "titulo": "Una tesis"}]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={e["carpeta"]: list(una) for e in escritos})
    grupos = {e["grupo"] for e in datos.estantes() if e["clave"].startswith("escrito:")}
    assert grupos == {"Mesas de trabajo"}


def test_dos_grupos_con_la_misma_fecha_no_se_intercalan(aislado, libros, monkeypatch):
    """Lo destapó la columna de verdad: todas las mesas guardadas llevan la fecha del día en que se tocaron, así que
    dos grupos empatan, y con la fecha de primera clave sus entradas se intercalaban («Leyes, Monografías, Leyes,
    Monografías»). El ListView separa por grupo: el rótulo habría salido dos veces."""
    una = [_fuente(1, calibre_id=9001, titulo="Capital humano", archivo=str(libros["pdf"]))]
    guardadas = [_guardada("delegacion", list(una), titulo="Delegación de facultades", origen="manifiesto"),
                 _guardada("marco-legal", list(una), titulo="Marco legal", origen="manifiesto"),
                 _guardada("una-lectura", list(una), titulo="Algo que leo", origen="catalogo"),
                 _guardada("otra-lectura", list(una), titulo="Zutano, lo último", origen="bib")]
    datos = _datos(aislado, libros, monkeypatch, escritos=[], fuentes={}, guardadas=guardadas)
    for n in ("delegacion", "marco-legal"):
        datos.guardadas[n]["ficha"]["tipo"] = "normas"
    for n in ("una-lectura", "otra-lectura"):
        datos.guardadas[n]["ficha"]["tipo"] = "lectura"
    grupos = [e["grupo"] for e in datos.estantes() if e["clave"].startswith("mesa:")]
    assert len(grupos) == 4 and len(set(grupos)) == 2
    assert grupos == sorted(grupos, key=grupos.index)        # cada rótulo, una sola vez
    assert grupos in ([["Leyes"] * 2 + ["Lecturas"] * 2][0], ["Lecturas"] * 2 + ["Leyes"] * 2)


def test_el_grupo_en_que_se_trabaja_queda_arriba(aislado, libros, monkeypatch):
    """Los grupos van por su mesa más reciente, y dentro de cada uno la más reciente primero: el tipo que se está
    tocando sube solo, sin una lista de preferencias escrita a mano."""
    import os
    una = [_fuente(1, calibre_id=9001, titulo="Capital humano", archivo=str(libros["pdf"]))]
    vieja = _carpeta(aislado, "monographs/vieja")
    nueva = _carpeta(aislado, "theses/nueva")
    os.utime(vieja / "fuentes" / "fuentes.yml", (1_700_000_000, 1_700_000_000))
    os.utime(nueva / "fuentes" / "fuentes.yml", (1_800_000_000, 1_800_000_000))
    escritos = [{"proyecto": "monographs/vieja", "carpeta": str(vieja), "titulo": "La vieja", "tipo": "monografia"},
                {"proyecto": "theses/nueva", "carpeta": str(nueva), "titulo": "La nueva", "tipo": "tesis"}]
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos,
                   fuentes={str(vieja): list(una), str(nueva): list(una)})
    assert [e["grupo"] for e in datos.estantes() if e["clave"].startswith("escrito:")] == ["Tesis", "Monografías"]


# ------------------------------------------------------- crear y editar una mesa desde la ventana (pedido del autor)
def _indice_de_muestra(aislado, libros) -> None:
    """El Calibre de muestra y el índice compartido que `lib/mesas.py` lee para resolver un `calibre_id` (ambos en
    carpetas temporales: nunca la biblioteca real)."""
    import json

    from nawinchay_app import muestra
    muestra.calibre(aislado / "biblioteca" / "metadata.db")
    carpeta = aislado / "biblioteca" / "Muestra" / "Capital humano (9001)"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "Capital humano - Muestra.pdf").write_bytes(libros["pdf"].read_bytes())
    indice = aislado / "estado" / "biblioteca" / "indice.json"
    indice.parent.mkdir(parents=True, exist_ok=True)
    indice.write_text(json.dumps({"biblioteca": str(aislado / "biblioteca"), "libros": {
        "9001": {"clave": "muestra2026capital", "titulo": "Capital humano", "autores": ["Muestra"],
                 "carpeta": "Muestra/Capital humano (9001)",
                 "formatos": ["Muestra/Capital humano (9001)/Capital humano - Muestra.pdf"]}}}), encoding="utf-8")


def test_la_ventana_crea_y_edita_una_mesa_por_la_puerta_de_mesas_py(aislado, libros, app):
    """«Sí, agrégalo» (2026-12-02): crear una mesa, poner una obra, quitarla y borrar la mesa, desde la Biblioteca.
    Con la puerta de verdad (`lib/mesas.py`), no con una copia: se comprueba el YAML que ella escribe en MESAS_DIR."""
    import yaml

    from nawinchay_app.controladores.biblioteca import Biblioteca
    _indice_de_muestra(aislado, libros)
    b = Biblioteca()                                   # sin tareas: lee en el acto
    b.recargar()
    avisos = []
    b.aviso.connect(lambda t, n: avisos.append((t, n)))

    b.crearMesaCon("Normas del PL de muestra", "normas", "")          # vacía: sin fila
    mesa = aislado / "mesas" / "normas-del-pl-de-muestra.yml"
    assert mesa.is_file() and b.mesaAbierta == "normas-del-pl-de-muestra"
    d = yaml.safe_load(mesa.read_text(encoding="utf-8"))
    assert d["titulo"] == "Normas del PL de muestra" and d["tipo"] == "normas" and d["origen"] == "catalogo"
    assert not d.get("obras") and [m["nombre"] for m in b.mesasGuardadas] == ["normas-del-pl-de-muestra"]

    b.fijarEstante("todos")                                            # la obra sale de una fila de la biblioteca
    clave = next((f["clave"] for f in b.filas if f["calibre_id"] == 9001), "")
    assert clave, f"la muestra no trajo el libro 9001: {[f['calibre_id'] for f in b.filas]}"
    b.anadirAMesa(clave, "normas-del-pl-de-muestra")
    d = yaml.safe_load(mesa.read_text(encoding="utf-8"))
    assert [o["calibre_id"] for o in d["obras"]] == [9001]
    assert d["obras"][0]["clave_bibtex"] == "muestra2026capital"       # la clave la pone el índice, no la ventana
    assert "ninguna ruta" or "archivo" not in d["obras"][0]            # una mesa guarda referencias, no rutas

    b.anadirAMesa(clave, "normas-del-pl-de-muestra")                   # dos veces: ni se duplica ni se avisa de error
    assert [o["calibre_id"] for o in yaml.safe_load(mesa.read_text(encoding="utf-8"))["obras"]] == [9001]
    assert avisos[-1] == ("Esa obra ya estaba en la mesa.", "pista")

    b.fijarEstante("mesa:normas-del-pl-de-muestra")                    # quitar, desde la mesa que se está mirando
    assert [f["calibre_id"] for f in b.filas] == [9001]
    b.quitarDeMesa(b.filas[0]["clave"])
    assert yaml.safe_load(mesa.read_text(encoding="utf-8")).get("obras") in (None, [])

    b.borrarMesa("normas-del-pl-de-muestra")
    assert not mesa.exists() and b.estante == "leyendo" and b.mesasGuardadas == []


def test_lo_que_no_se_puede_poner_en_una_mesa_se_dice_y_no_escribe_nada(aislado, libros, app):
    """Nada se inventa: un archivo suelto no es una obra de la biblioteca, una mesa sin nombre no se crea y una que ya
    existe no se pisa (`crear` manda a «anadir»). En ninguno de los tres casos se escribe."""
    from nawinchay_app.controladores.biblioteca import apuntar_reciente
    from nawinchay_app.controladores.biblioteca import Biblioteca
    _indice_de_muestra(aislado, libros)
    suelto = aislado / "apuntes" / "Un apunte suelto.pdf"
    suelto.parent.mkdir(parents=True, exist_ok=True)
    suelto.write_bytes(libros["pdf"].read_bytes())
    apuntar_reciente(str(suelto), suelto.stem, "", "pdf", 0.1)
    b = Biblioteca()
    b.recargar()
    avisos = []
    b.aviso.connect(lambda t, n: avisos.append((t, n)))

    b.crearMesaCon("   ", "lectura", "")
    assert not list((aislado / "mesas").glob("*.yml")) and "necesita un nombre" in avisos[-1][0]

    b.crearMesaCon("La mía", "lectura", "")
    assert (aislado / "mesas" / "la-mia.yml").is_file()
    antes = (aislado / "mesas" / "la-mia.yml").read_text(encoding="utf-8")
    b.crearMesaCon("La mía", "lectura", "")                            # ya existe: no se pisa
    assert (aislado / "mesas" / "la-mia.yml").read_text(encoding="utf-8") == antes
    assert "ya existe" in avisos[-1][0] and avisos[-1][1] == "aviso"

    b.fijarEstante("sueltos")
    b.anadirAMesa(next(f["clave"] for f in b.filas), "la-mia")
    assert (aislado / "mesas" / "la-mia.yml").read_text(encoding="utf-8") == antes
    assert "archivo suelto no se puede poner" in avisos[-1][0]


def test_un_porque_heredado_de_otro_trabajo_se_dice_en_la_fila(aislado, libros, monkeypatch):
    """§9.27 hereda el porqué ya escrito, y con él `heredado`. Hay que decirlo: en los datos del autor, la Constitución
    llegó a su mesa de derechos de estudiantes con «Art. 79» —el porqué de un informe de presupuesto— y la Ley 29973
    con «apartados 8», escrito en una monografía de genética. En la fila se leerían como el porqué de esta mesa."""
    escritos = [{"proyecto": "reports/pae", "carpeta": str(_carpeta(aislado, "reports/pae")),
                 "titulo": "Análisis normativo del PAE", "tipo": "informe"},
                {"proyecto": "monographs/genetica", "carpeta": str(_carpeta(aislado, "monographs/genetica")),
                 "titulo": "Anomalías genéticas", "tipo": "monografia"}]
    obras = [_fuente(1, calibre_id=9001, titulo="Constitución", uso="Art. 79", archivo=str(libros["pdf"])),
             _fuente(2, calibre_id=9003, titulo="Ley 29973", uso="apartados 8", archivo=str(libros["pdf"])),
             _fuente(3, calibre_id=9002, titulo="Lo propio", uso="lo que escribí aquí", archivo=str(libros["pdf"]))]
    obras[0]["heredado"] = "reports/pae"
    obras[1]["heredado"] = "monographs/genetica"
    obras[2]["heredado"] = ""
    datos = _datos(aislado, libros, monkeypatch, escritos=escritos, fuentes={},
                   guardadas=[_guardada("estudiantes", obras, titulo="Derechos de los estudiantes", origen="catalogo")])
    filas = {f["orden"]: f for f in datos.filas("mesa:estudiantes")}
    assert "el porqué es de «Análisis normativo del PAE»" in filas[1]["estado"]
    assert "el porqué es de «Anomalías genéticas»" in filas[2]["estado"]      # por el título, no por la ruta
    assert "el porqué es de" not in filas[3]["estado"]                        # lo escribió quien armó la mesa
    assert filas[1]["detalle"].startswith("Art. 79 · ")                       # el porqué se sigue mostrando
    # lo que compara es el escrito al que la mesa sirve, NO la procedencia mayoritaria: esta mesa se armó del catálogo
    # y no sirve a ninguno, así que lleva marca TODO porqué heredado, venga de donde venga
    heredados = [f for f in filas.values() if f["uso"] and f["orden"] != 3]
    assert len(heredados) == 2 and all("el porqué es de" in f["estado"] for f in heredados)

    # si la mesa sirve a ese mismo escrito, el porqué es suyo y decirlo sería ruido
    datos2 = _datos(aislado, libros, monkeypatch, escritos=escritos, fuentes={},
                    guardadas=[_guardada("del-pae", obras, titulo="La del PAE", origen="escrito",
                                         escrito="escritura/reports/pae")])
    filas2 = {f["orden"]: f for f in datos2.filas("mesa:del-pae")}
    assert "el porqué es de" not in filas2[1]["estado"]                        # heredado de su propio escrito
    assert "el porqué es de «Anomalías genéticas»" in filas2[2]["estado"]      # de otro, sí


def test_el_porque_se_escribe_a_mano_y_deja_de_ser_prestado(aislado, libros, app):
    """§9.28 dio la última puerta que faltaba (`editar`). Con ella, el autor escribe el porqué de una obra desde la
    ventana; y como `editar --uso` borra `heredado`, la marca «el porqué es de …» se va sola de esa fila: sería falso
    decirle que es de otro escrito una frase que acaba de escribir él."""
    import yaml

    from nawinchay_app.controladores.biblioteca import Biblioteca
    _indice_de_muestra(aislado, libros)
    (aislado / "mesas").mkdir(parents=True, exist_ok=True)
    mesa = aislado / "mesas" / "la-mesa.yml"
    mesa.write_text("mesa: la-mesa\ntitulo: La mesa\ncreada: '2026-12-02'\nactualizada: '2026-12-02'\norigen: catalogo\n"
                    "tipo: normas\nescrito: ''\nobras:\n- calibre_id: 9001\n  clave_bibtex: muestra2026capital\n"
                    "  titulo: Capital humano\n  uso: apartados 8\n  heredado: monographs/otra-cosa\n", encoding="utf-8")
    b = Biblioteca()
    b.recargar()
    avisos = []
    b.aviso.connect(lambda t, n: avisos.append((t, n)))
    b.fijarEstante("mesa:la-mesa")
    fila = b.filas[0]
    assert fila["uso"] == "apartados 8" and fila["prestado"] == "monographs/otra-cosa"
    assert "el porqué es de «monographs/otra-cosa»" in fila["estado"]     # sin escrito conocido, la ruta

    b.escribirPorque(fila["clave"], "Arts. 13 a 17: derecho a la educación")
    d = yaml.safe_load(mesa.read_text(encoding="utf-8"))
    assert d["obras"][0]["uso"] == "Arts. 13 a 17: derecho a la educación"
    assert not d["obras"][0].get("heredado")                   # escrito a mano: deja de ser prestado
    assert b.filas[0]["prestado"] == "" and "el porqué es de" not in b.filas[0]["estado"]
    assert b.filas[0]["detalle"].startswith("Arts. 13 a 17: derecho a la educación · ")

    antes = mesa.read_text(encoding="utf-8")
    b.escribirPorque(b.filas[0]["clave"], "Arts. 13 a 17: derecho a la educación")   # lo mismo: no es un cambio
    assert mesa.read_text(encoding="utf-8") == antes

    b.escribirPorque(b.filas[0]["clave"], "")                  # vacío: se queda sin porqué
    assert not yaml.safe_load(mesa.read_text(encoding="utf-8"))["obras"][0].get("uso")
    assert avisos[-1][0].endswith("se quedó sin porqué.") and avisos[-1][1] == "pista"

    b.fijarEstante("todos")                                    # fuera de una mesa guardada no se escribe nada
    antes = mesa.read_text(encoding="utf-8")
    b.escribirPorque(next(f["clave"] for f in b.filas if f["calibre_id"] == 9001), "desde otro estante")
    assert mesa.read_text(encoding="utf-8") == antes and b.mesaAbierta == ""
