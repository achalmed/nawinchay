"""nawinchay_app/estantes.py — la Biblioteca de la maqueta aprobada por el autor (2026-11-19, `docs/maqueta.html`), sin Qt.

Objetivo: abrir Ñawinchay y saber qué leer y qué hacer hoy. Estantes con su cifra (Leyendo ahora, Por fichar, Para
  repasar hoy, Leídos, Toda la biblioteca, los cursos que se toman, las colecciones de Calibre y las carpetas de
  Markdown), cada libro con su
  avance aquí y en el lector que va delante, sus horas, sus subrayados y lo que queda sin ficha, y la columna «Para hoy».
Método: SOLO LEE, de lo que ya existe: el catálogo de Calibre (`lib/indice.py editorial`, `mode=ro`) con la clave de
  `indice.json`; la base de lectura (progreso, anotaciones, fichas de obra, corridas); los escritos y sus fichas
  (`lib/consulta.py` de biblioteca-studio); el repaso (`lib/repaso.py para_hoy`); las muestras C14.3 (`registro/` de cada
  escrito); los diarios y los recientes de Ñawinchay. «Por fichar» es la regla de Biblioteca Studio (`inicio.por_fichar`):
  un subrayado de 12 caracteres o más que ninguna ficha de su libro contiene.
La mesa de trabajo de un escrito (biblioteca-studio, decisiones §9.24) es un estante más, `escrito:<proyecto>`: las obras
  que declara su manifiesto `fuentes.yml`, en el orden en que el autor las puso sobre el escritorio (no alfabético), con
  el porqué de cada una. Lo que falta y lo que está sin archivo se muestra atenuado, no se esconde: saber qué le falta a
  la mesa es parte de la mesa.
Las mesas que el autor guarda él mismo (§9.25, `lib/mesas.py`) son otro estante, `mesa:<nombre>`, con la misma forma de
  fila: salen del mismo resolvedor. Una mesa guardada que repite obra por obra a su escrito **no** se lista aparte (sería
  la misma lista con dos nombres); se lista cuando dice algo distinto, y entonces dice en qué se distingue.
Unas y otras se agrupan en la columna por el **tipo que declaran** (§9.26: `tipo` en `escritos` y en `mesas`), con el
  nombre que el autor les da («Leyes» para `normas`). El tipo no se deduce nunca de la carpeta del escrito.
Límite: lo que no se puede leer se omite con su aviso (sin base no hay horas; sin escritos no hay repaso); nada se inventa.
«Leyendo ahora» no admite lo que está de paso (2026-11-22, pedido del autor): un archivo fuera de la biblioteca que ya no
  está en su ruta o que vive en Descargas o en una carpeta temporal va a «Archivos sueltos», y lo que el autor retiró
  (`<datos>/leyendo.json`) no vuelve hasta que se lo lea de nuevo.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from nawinchay_app import cursos as cursos_tomados
from nawinchay_app import entorno

ESTANTES = (("leyendo", "Leyendo ahora"), ("fichar", "Por fichar"), ("repasar", "Para repasar hoy"), ("leidos", "Leídos"),
            ("todos", "Toda la biblioteca"), ("sueltos", "Archivos sueltos"))
ORDENES = (("ultima", "Última lectura"), ("titulo", "Título"), ("autor", "Autor"), ("avance", "Avance"))
NOMBRES = {"koreader": "KOReader", "zotero": "Zotero", "okular": "Okular", "yachay": "Yachay", "nawinchay": "aquí"}
TITULOS_OBRA = {"pregunta": "Pregunta", "metodo": "Método", "datos": "Datos", "hallazgo": "Hallazgo", "limites": "Límites",
                "uso": "Uso que le daré"}
GRUPO_MESAS = "Mesas de trabajo"          # el grupo de las mesas sin tipo declarado (biblioteca-studio anterior a §9.26)
# El tipo lo declara el escrito (`proyecto.yaml`) o la mesa, con vocabulario cerrado: aquí solo se le pone el nombre con
# que el autor lo llama («leyes», no «normas»). Nunca se deduce de la carpeta en que vive el escrito.
GRUPOS_TIPO = {"tesis": "Tesis", "monografia": "Monografías", "ensayo": "Ensayos", "articulo": "Artículos",
               "informe": "Informes", "libro": "Libros", "normas": "Leyes", "lectura": "Lecturas"}
ORIGENES_MESA = {"catalogo": "del catálogo", "bib": "de un .bib", "manifiesto": "de un manifiesto de normas",
                 "escrito": "de un escrito", "mano": "armada a mano"}
MAX_FILAS = 200
MIN_POR_FICHAR = 12
DIAS_LEYENDO = 30            # «Leyendo ahora»: sin terminar y leído en el último mes, en cualquier lector (o abierto aquí)


def normal(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _y(lista: list[str]) -> str:
    lista = [x for x in lista if x]
    return " y ".join(lista) if len(lista) <= 2 else ", ".join(lista[:-1]) + " y " + lista[-1]


def duracion(segundos) -> str:
    m = int(segundos or 0) // 60
    h, m = divmod(m, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def _carpeta_descargas() -> Path:
    """La carpeta de descargas del escritorio (`XDG_DOWNLOAD_DIR` de `user-dirs.dirs`), o ~/Downloads."""
    casa = Path(os.path.expanduser("~"))
    conf = Path(os.environ.get("XDG_CONFIG_HOME") or casa / ".config") / "user-dirs.dirs"
    try:
        m = re.search(r'^XDG_DOWNLOAD_DIR="([^"]+)"', conf.read_text(encoding="utf-8"), re.M)
    except OSError:
        m = None
    return Path(m.group(1).replace("$HOME", str(casa))) if m else casa / "Downloads"


def carpetas_de_paso() -> list[Path]:
    """Dónde caen los archivos que se abren una vez y se tiran: Descargas y las carpetas temporales. `NAWINCHAY_DE_PASO`
    (rutas separadas por «:») las reemplaza."""
    if os.environ.get("NAWINCHAY_DE_PASO") is not None:
        return [Path(x) for x in os.environ["NAWINCHAY_DE_PASO"].split(os.pathsep) if x]
    salida = [_carpeta_descargas(), Path("/tmp"), Path("/var/tmp"), Path(f"/run/user/{os.getuid()}")]
    if os.environ.get("TMPDIR"):
        salida.append(Path(os.environ["TMPDIR"]))
    return salida


def de_paso(ruta: str) -> bool:
    """¿Un archivo fuera de la biblioteca de Calibre que vive en Descargas o en una carpeta temporal?"""
    if not ruta or _id_de_ruta(ruta) is not None:
        return False
    p = Path(ruta)
    return any(p.is_relative_to(c) for c in carpetas_de_paso())


def _bs():
    from nawinchay_app import estudio
    return estudio._bs(), estudio._modulo


# --------------------------------------------------------------------------------------------------------- el catálogo
def catalogo() -> tuple[dict[int, dict], Path | None]:
    """({calibre_id: libro}, carpeta de la biblioteca): los libros de Calibre con PDF o EPUB, en solo lectura."""
    bs, modulo = _bs()
    indice = modulo("nawinchay_bs_indice", bs / "lib" / "indice.py")
    env = entorno.core_env()
    db = Path(os.environ.get("CALIBRE_DB") or getattr(env, "CALIBRE_DB", "") or "")
    if not db.is_file():
        return {}, None
    ed = indice.editorial(db)["libros"]
    try:
        ind = json.loads(indice.ruta_indice().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ind = {}
    claves = ind.get("libros") or {}
    salida = {}
    for b, d in ed.items():
        formatos = [f["formato"] for f in d["formatos"] if f["formato"] in ("PDF", "EPUB")]
        if not formatos:
            continue
        x = claves.get(str(b)) or {}
        anio = str(d.get("pubdate") or "")[:4]
        salida[int(b)] = {"calibre_id": int(b), "titulo": d["titulo"], "autores": d["autores"],
                          "anio": anio if anio.isdigit() and anio not in ("0101", "0100") and int(anio) > 1000 else "",
                          "serie": d.get("serie") or "", "formatos": formatos, "carpeta": d["carpeta"],
                          "portada": bool(d.get("has_cover")), "clave": x.get("clave") or "", "zotero": x.get("zotero_key") or ""}
    return salida, db.parent


# ----------------------------------------------------------------------------------------------------- lo que se leyó
def _base():
    base, consulta, _b = entorno.lectura_base()
    return base, consulta


def lectura() -> dict:
    """Todo lo de la base que la Biblioteca necesita, en pocas consultas: progreso por libro y origen, subrayados vivos,
    fichas de obra de Yachay y la última sincronía."""
    base, _c = _base()
    salida = {"progreso": {}, "subrayados": {}, "obra": {}, "sincronia": "", "libros": {}}
    with base.lector() as c:
        if c is None:
            return salida
        for g in c.execute("SELECT * FROM progreso WHERE calibre_id IS NOT NULL"):
            salida["progreso"].setdefault(int(g["calibre_id"]), []).append(dict(g))
        for a in c.execute("SELECT a.uid, a.calibre_id, a.texto, a.pagina, a.hoja, a.capitulo, a.intencion, a.creada, "
                           "(SELECT group_concat(origen) FROM presencias p WHERE p.anotacion_id = a.id AND p.ausente IS NULL) AS vive "
                           "FROM anotaciones a WHERE a.borrada IS NULL AND a.calibre_id IS NOT NULL"):
            salida["subrayados"].setdefault(int(a["calibre_id"]), []).append(dict(a))
        for f in c.execute("SELECT * FROM fichas_obra WHERE origen = 'yachay' AND baja IS NULL"):
            salida["obra"][int(f["calibre_id"])] = base.ficha_obra_publica(f)
        for r in c.execute("SELECT calibre_id, titulo, autores FROM libros"):
            salida["libros"][int(r["calibre_id"])] = {"titulo": r["titulo"], "autores": r["autores"]}
        f = c.execute("SELECT max(momento) FROM corridas WHERE origen IN ('koreader', 'zotero', 'okular', 'yachay')").fetchone()
        salida["sincronia"] = f[0] or "" if f else ""
    return salida


def hora_local(iso_utc: str) -> str:
    try:
        d = datetime.fromisoformat(iso_utc.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return ""
    return d.strftime("%H:%M") if d.date() == date.today() else d.strftime("%d/%m %H:%M")


def diarios() -> dict[str, dict]:
    """Los diarios de Ñawinchay por clave de libro («c<id>» o «m<md5>»): ruta, formato, progreso, pasadas y glosas."""
    salida = {}
    for p in sorted((entorno.datos_dir() / "diario").glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        salida[p.stem] = {"libro": d.get("libro") or {}, "progreso": d.get("progreso") or {}, "estudio": d.get("estudio") or {},
                          "glosas": len(d.get("anotaciones") or []), "mtime": p.stat().st_mtime}
    return salida


def recientes() -> list[dict]:
    from nawinchay_app.controladores.biblioteca import leer_recientes
    return leer_recientes()


def retirados() -> dict[str, str]:
    """{clave de fila: cuándo se retiró de «Leyendo ahora»} (`<datos>/leyendo.json`)."""
    from nawinchay_app.controladores.biblioteca import leer_retirados
    return leer_retirados()


# ---------------------------------------------------------------------------------------------- escritos y sus fichas
def fichas_de_escritos() -> tuple[list[dict], list[dict]]:
    """(fichas textuales y de paráfrasis con libro, destinos) de los escritos de escritura y de los cursos que se toman (una
    sola cola de repaso, 2026-11-23); solo lee."""
    try:
        from nawinchay_app import estudio
        c = estudio._consulta()
        escritos = c.destinos() if hasattr(c, "destinos") else c.escritos()
    except Exception:              # sin biblioteca-studio o sin escritura: sin fichas ni repaso
        return [], []
    fichas = []
    for e in escritos:
        try:
            lista = estudio.fichas_de(Path(e["carpeta"]))
        except (SystemExit, OSError, ValueError):
            continue
        for f in lista:
            if f.get("tipo") not in ("textual", "parafrasis") or not str(f.get("calibre_id") or "").isdigit():
                continue
            fichas.append(dict(f, calibre_id=int(f["calibre_id"]), clave=f"{e['proyecto']}/{f['nombre']}",
                               escrito=e.get("titulo") or e["proyecto"], carpeta=e["carpeta"]))
    return fichas, escritos


def mesas_de_escritos(escritos: list[dict]) -> dict[str, dict]:
    """{proyecto: {escrito, fuentes, cuando}}: la mesa de trabajo de cada escrito que declara obras en su
    `fuentes/fuentes.yml` (`lib/consulta.py fuentes` de biblioteca-studio, decisiones §9.24), en el orden del manifiesto;
    `cuando` es cuándo se armó la mesa. Solo lee —el manifiesto, el índice compartido y `metadata.db` en `mode=ro`—, y un
    escrito sin fuentes no es una mesa. Sin biblioteca-studio no hay mesas y la Biblioteca sigue andando."""
    if not escritos:
        return {}
    try:
        from nawinchay_app import estudio
        c = estudio._consulta()
    except Exception:              # noqa: BLE001 — sin biblioteca-studio: sin mesas
        return {}
    salida = {}
    for e in escritos:
        try:
            fuentes = c.fuentes(e["carpeta"])
        except (SystemExit, Exception):            # noqa: BLE001 — un manifiesto roto no se lleva las demás mesas
            continue
        if not fuentes:
            continue
        try:
            cuando = (Path(e["carpeta"]) / "fuentes" / "fuentes.yml").stat().st_mtime
        except OSError:
            cuando = 0.0
        salida[e["proyecto"]] = {"escrito": e, "fuentes": fuentes, "cuando": cuando}
    return salida


def mesas_guardadas(escritos: list[dict], de_escritos: dict[str, dict] | None = None) -> dict[str, dict]:
    """{nombre: {ficha, obras, escrito, igual}}: las mesas que el autor guarda él mismo (§9.25 de biblioteca-studio,
    `lib/mesas.py`, fuera de los repos), resueltas con la misma forma que `fuentes`, la última tocada primero.

    `escrito` es el escrito al que sirve (el de `escritos`, o None) e `igual` dice si repite obra por obra —y con el
    mismo porqué— lo que ese escrito declara: si lo repite, la columna no la lista aparte. Se leen todas aquí, en el
    hilo, y no en el clic, porque `filas()` no vuelve al disco (1,03 s las seis del autor). Solo lee.

    Una mesa que no se pudo leer (`error` de `mesas`, §9.27) entra igual, sin obras y con su error: se muestra rota, que
    es lo mismo que se hace con la obra que le falta a una mesa. Esconderla haría creer que el autor nunca la armó."""
    try:
        from nawinchay_app import estudio
        c = estudio._consulta()
        fichas = c.mesas() if hasattr(c, "mesas") else []     # biblioteca-studio anterior a §9.25: sin mesas guardadas
    except Exception:              # noqa: BLE001 — sin biblioteca-studio: sin mesas guardadas
        return {}
    salida = {}
    for ficha in fichas:
        nombre = str(ficha.get("mesa") or "")
        if not nombre:
            continue
        error = str(ficha.get("error") or "")
        try:
            obras = [] if error else c.mesa(nombre)
        except (SystemExit, Exception) as e:       # noqa: BLE001 — una mesa rota no se lleva las demás
            obras, error = [], str(e)
        rel = str(ficha.get("escrito") or "")
        # `escrito` viene relativo a DOCS_ROOT y la carpeta del escrito es absoluta: basta con el final de la ruta
        escrito = next((e for e in escritos if rel and Path(e["carpeta"]).as_posix().endswith("/" + rel.strip("/"))), None)
        declaradas = ((de_escritos or {}).get((escrito or {}).get("proyecto", "")) or {}).get("fuentes")
        salida[nombre] = {"ficha": ficha, "obras": obras, "escrito": escrito, "error": error,
                          "cuando": _cuando(ficha.get("actualizada")),
                          "igual": not error and declaradas is not None and _mismas_obras(obras, declaradas)}
    return salida


def _cuando(valor) -> float:
    """Cuándo se tocó una mesa, como número comparable: el manifiesto da una marca de tiempo y una mesa guardada, una
    fecha («2026-12-01»)."""
    if isinstance(valor, (int, float)):
        return float(valor)
    try:
        return datetime.fromisoformat(str(valor or "")).timestamp()
    except ValueError:
        return 0.0


def _mismas_obras(unas: list[dict], otras: list[dict]) -> bool:
    """¿Dos mesas dicen lo mismo? Las mismas obras, en el mismo orden y con el mismo porqué."""
    def forma(lista):
        return [(o.get("calibre_id"), o.get("titulo"), o.get("uso")) for o in lista]
    return forma(unas) == forma(otras)


def por_fichar(subrayados: dict[int, list[dict]], fichas: list[dict]) -> dict[int, list[dict]]:
    """{calibre_id: [subrayados sin ficha]} con la regla de Biblioteca Studio."""
    citas: dict[int, list[str]] = {}
    for f in fichas:
        for texto in {f.get("texto") or "", f.get("parafrasis") or ""} - {""}:
            citas.setdefault(f["calibre_id"], []).append(normal(texto))
    salida = {}
    for cid, lista in subrayados.items():
        for s in lista:
            t = normal(s.get("texto") or "")
            if len(t) < MIN_POR_FICHAR:
                continue
            cabeza = t[:60]
            if any(cabeza in c or c[:60] in t for c in citas.get(cid, [])):
                continue
            salida.setdefault(cid, []).append(s)
    return salida


def repaso_de_hoy(fichas: list[dict], leyendo: set | None = None) -> dict[int, int]:
    """{calibre_id: tarjetas que tocan hoy} en el repaso Leitner de biblioteca-studio: las que vencen hoy y ya entraron al
    repaso, y las nuevas de los libros que se están leyendo (`leyendo`). Las nuevas de todo lo demás no son deuda del día:
    con miles de fichas escritas, contarlas todas dejaría la cifra sin sentido."""
    claves = {}
    for f in fichas:
        if f.get("citable") is False or not (f.get("parafrasis") or f.get("texto")):
            continue
        claves[f["clave"]] = f["calibre_id"]
    if not claves:
        return {}
    try:
        from nawinchay_app import estudio
        r = estudio.repaso()
        hoy = r.para_hoy(list(claves))
        vistas = set(r.estado(list(claves)))
    except Exception:
        return {}
    salida: dict[int, int] = {}
    for k in hoy:
        if k in vistas or (leyendo is not None and claves[k] in leyendo):
            salida[claves[k]] = salida.get(claves[k], 0) + 1
    return salida


def muestras_sin_cotejar(escritos: list[dict]) -> list[dict]:
    """Las muestras C14.3 con paráfrasis por cotejar (`registro/muestra-parafrasis-*.yml` de cada escrito)."""
    try:
        import yaml
    except ImportError:
        return []
    salida = []
    for e in escritos:
        for p in sorted((Path(e["carpeta"]) / "registro").glob("muestra-parafrasis-*.yml")):
            try:
                d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            fichas = d.get("fichas") or []
            falta = sum(1 for f in fichas if not f.get("resultado"))
            if d.get("tipo") == "muestra_parafrasis" and falta:
                salida.append({"n": falta, "semilla": d.get("semilla"), "escrito": e.get("titulo") or e["proyecto"],
                               "archivo": str(p)})
    return salida


# ---------------------------------------------------------------------------------------------------------- las filas
def _autor_corto(autores) -> str:
    lista = autores if isinstance(autores, list) else [a.strip() for a in str(autores or "").split(",") if a.strip()]
    if not lista:
        return ""
    def apellido(a):
        a = a.replace("|", ",")
        return a.split(",")[0].strip() if "," in a else a.split()[-1]
    return apellido(lista[0]) + (" y " + apellido(lista[1]) if len(lista) == 2 else (" y otros" if len(lista) > 2 else ""))


def _texto_pasadas(estudio: dict) -> str:
    pasadas = estudio.get("pasadas") or {}
    curso = estudio.get("curso")
    if curso:
        return f"pasada {curso['pasada']} en curso"
    hechas = [int(n) for n, d in pasadas.items() if d.get("terminada")]
    if not hechas:
        return ""
    n = max(hechas)
    texto = f"Pasada {n} terminada ({duracion(pasadas[str(n)].get('segundos'))})"
    return texto + (f" · falta la {n + 1}" if n < 3 else "")


class Datos:
    """Lo leído una vez (en un hilo) y las funciones que arman estantes, filas y «Para hoy» sin volver al disco."""

    def __init__(self, cat: dict[int, dict] | None = None, carpeta: Path | None = None, lec: dict | None = None,
                 dia: dict[str, dict] | None = None, rec: list[dict] | None = None, fichas: list[dict] | None = None,
                 escritos: list[dict] | None = None, avisos: list[str] | None = None, ret: dict[str, str] | None = None,
                 cursos: list[dict] | None = None, mesas: dict[str, dict] | None = None,
                 guardadas: dict[str, dict] | None = None):
        self.cat, self.carpeta = cat or {}, carpeta
        self.cursos = cursos or []          # los cursos que se toman (`cursos.cargar`), cada uno con sus módulos
        self.ret = ret or {}
        self.lec = lec or {"progreso": {}, "subrayados": {}, "obra": {}, "sincronia": "", "libros": {}}
        self.dia, self.rec = dia or {}, rec or []
        self.fichas, self.escritos = fichas or [], escritos or []
        self.mesas = mesas or {}            # las mesas de trabajo: {proyecto: {escrito, fuentes, cuando}}
        self.guardadas = guardadas or {}    # las mesas guardadas: {nombre: {ficha, obras, escrito, igual}}
        self.avisos = avisos or []
        self.pendientes = por_fichar(self.lec["subrayados"], self.fichas)
        self.repaso = repaso_de_hoy(self.fichas, {k for k in self.ids_leyendo() if not isinstance(k, tuple)})
        self.muestras = muestras_sin_cotejar(self.escritos)
        self.fichadas = {}
        for f in self.fichas:
            self.fichadas[f["calibre_id"]] = self.fichadas.get(f["calibre_id"], 0) + 1

    @classmethod
    def leer(cls) -> "Datos":
        avisos = []
        try:
            cat, carpeta = catalogo()
        except Exception as e:     # noqa: BLE001 — sin Calibre la Biblioteca sigue con la base y los recientes
            cat, carpeta = {}, None
            avisos.append(f"El catálogo de Calibre no se pudo leer ({e}).")
        try:
            lec = lectura()
        except Exception as e:     # noqa: BLE001
            lec = None
            avisos.append(f"La base de lectura no se pudo leer ({e}).")
        fichas, escritos = fichas_de_escritos()
        mesas = mesas_de_escritos(escritos)
        guardadas = mesas_guardadas(escritos, mesas)
        try:
            cursos = cursos_tomados.cargar((lec or {}).get("progreso"))
        except Exception as e:     # noqa: BLE001 — sin el registro de cursos, la Biblioteca sigue
            cursos = []
            avisos.append(f"Los cursos que toma no se pudieron leer ({e}).")
        return cls(cat, carpeta, lec, diarios(), recientes(), fichas, escritos, avisos, retirados(), cursos, mesas,
                   guardadas)

    # ------------------------------------------------------------------------------------------- un libro
    def _diario_de(self, cid: int | None, ruta: str = "") -> dict:
        if cid is not None and f"c{cid}" in self.dia:
            return self.dia[f"c{cid}"]
        return next((d for d in self.dia.values() if ruta and d["libro"].get("ruta") == ruta), {})

    def fila(self, cid: int | None = None, reciente: dict | None = None) -> dict:
        """Un libro como lo muestra la Biblioteca: título, «autores · año · formato» (sin la clave de cita), avance aquí y en el lector que va
        delante (con «seguir ahí»), estado (página, pasadas), horas, subrayados y lo que queda sin ficha."""
        cat = self.cat.get(cid, {}) if cid is not None else {}
        base_libro = self.lec["libros"].get(cid, {}) if cid is not None else {}
        rec = reciente or next((r for r in self.rec if cid is not None and f"({cid})" in str(Path(r.get("ruta", "")).parent.name)), {})
        diario = self._diario_de(cid, rec.get("ruta", ""))
        formato = (diario.get("libro", {}).get("formato") or rec.get("formato") or
                   ("pdf" if "PDF" in cat.get("formatos", []) else "epub" if cat.get("formatos") else "")).lower()
        titulo = cat.get("titulo") or base_libro.get("titulo") or rec.get("titulo") or diario.get("libro", {}).get("titulo") or "Sin título"
        autores = cat.get("autores") or [a for a in str(base_libro.get("autores") or rec.get("autores") or "").split(", ") if a]
        ruta = rec.get("ruta") or diario.get("libro", {}).get("ruta") or ""
        md = formato in ("md", "markdown")
        sub = [x for x in ([_y(autores)] if autores else [])]
        if md:
            sub = ["Markdown", str(Path(ruta).parent.name) if ruta else ""]
        elif cid is None and ruta:          # un archivo suelto: dónde está (Descargas, una carpeta temporal…)
            sub += [formato.upper(), _donde(ruta)]
        else:
            # sin la clave de cita (2026-11-22, pedido del autor): en la fila no dice nada; se sigue buscando por ella
            sub += [cat.get("anio", ""), formato.upper()]
        progreso = self.lec["progreso"].get(cid, []) if cid is not None else []
        aqui = next((g for g in progreso if g["origen"] == "nawinchay"), None)
        dp = diario.get("progreso") or {}
        f_aqui = float(dp.get("fraccion") if dp.get("fraccion") is not None else (aqui or {}).get("fraccion") or rec.get("fraccion") or 0)
        u_aqui = dp.get("ultima") or (aqui or {}).get("ultima") or rec.get("ultima") or ""
        otros = sorted((g for g in progreso if g["origen"] != "nawinchay" and g["fraccion"] is not None),
                       key=lambda g: g["ultima"] or "", reverse=True)
        otro = otros[0] if otros else None
        estado, seguir, abrir_en = [], None, None
        leido_aqui = bool(dp or aqui)
        if dp or aqui or rec:
            if formato == "pdf" and dp.get("hoja"):
                estado.append(f"Aquí, p. {dp['pagina']} (hoja {dp['hoja']})" if dp.get("pagina") and dp.get("pagina") != str(dp["hoja"])
                              else f"Aquí, hoja {dp['hoja']}")
            elif dp.get("titulo_capitulo"):
                estado.append(f"Aquí, «{dp['titulo_capitulo']}»")
            elif f_aqui:
                estado.append(f"Aquí, {int(round(f_aqui * 100))} %")
        if otro is not None:
            nombre = NOMBRES.get(otro["origen"], otro["origen"])
            lugar = f"hoja {otro['hoja']}" if otro.get("hoja") and formato == "pdf" else f"{int(round(otro['fraccion'] * 100))} %"
            if leido_aqui and otro["fraccion"] > f_aqui + 0.01 and (otro["ultima"] or "") >= (u_aqui or ""):
                estado.insert(0, f"{nombre} va delante: {lugar}")
                seguir = {"origen": nombre, "fraccion": float(otro["fraccion"]), "hoja": otro.get("hoja")}
            else:
                estado.append(f"{nombre}, {lugar}")
            if not leido_aqui:          # nunca abierto aquí: se abre donde quedó en el otro lector
                abrir_en = {"fraccion": float(otro["fraccion"]), "hoja": otro.get("hoja") or 0}
        pasadas = _texto_pasadas(diario.get("estudio") or {})
        if pasadas:
            estado.append(pasadas)
        if md and ruta and Path(ruta).is_file():
            dias = (date.today() - date.fromtimestamp(Path(ruta).stat().st_mtime)).days
            cuando = "hoy" if dias == 0 else "ayer" if dias == 1 else f"hace {dias} días"
            estado = [f"editado {cuando}" + (": las glosas siguen en su sitio" if diario.get("glosas") else "")]
        existe = (not ruta) or Path(ruta).is_file()
        if cid is None and ruta and not existe:
            estado = [f"Ya no está en {_donde(ruta)}: se movió o se borró"]
        segundos = sum(int(g.get("segundos") or 0) for g in progreso)
        subrayados = len(self.lec["subrayados"].get(cid, [])) if cid is not None else diario.get("glosas", 0)
        metricas = [f"{subrayados} {'glosas' if md else 'subrayados'}"]
        obra = self.lec["obra"].get(cid) if cid is not None else None
        if cid is not None:
            metricas.append(f"{len(self.pendientes.get(cid, []))} sin ficha")
            if obra and obra.get("escritas"):
                metricas.append(f"ficha de obra {obra['escritas']}/{obra.get('total') or 6}")
        portada = ""
        if cat.get("portada") and self.carpeta is not None:
            p = self.carpeta / cat["carpeta"] / "cover.jpg"
            portada = p.as_uri() if p.is_file() else ""
        terminado = any(g["estado"] in ("complete",) or (g["fraccion"] or 0) >= 0.999 for g in progreso)
        return {"clave": f"c{cid}" if cid is not None else f"r:{ruta}", "calibre_id": cid if cid is not None else -1, "ruta": ruta,
                "titulo": titulo, "detalle": " · ".join(x for x in sub if x), "formato": formato, "md": md,
                "icono": {"epub": "application-epub+zip", "md": "text-markdown", "markdown": "text-markdown"}.get(formato, "application-pdf"),
                "portada": portada, "fraccion": round(f_aqui, 4),
                "fraccionOtro": round(float(otro["fraccion"]), 4) if otro is not None else -1.0,
                "estado": " · ".join(estado), "seguir": seguir or {}, "abrirEn": abrir_en or {}, "tiempo": duracion(segundos) if segundos else "",
                "segundos": segundos, "metricas": metricas, "ultima": max(u_aqui or "", (otro or {}).get("ultima") or ""),
                "autor": normal(autores[0] if autores else ""), "existe": existe, "enBiblioteca": cid is not None,
                "dePaso": cid is None and de_paso(ruta), "enLeyendo": False,
                "terminado": terminado, "sinClave": cid is not None and bool(cat) and not cat.get("clave"),
                "corto": f"{_autor_corto(autores) or titulo[:30]}{' (' + cat['anio'] + ')' if cat.get('anio') else ''}"}

    # ------------------------------------------------------------------------------------------- estantes
    def ids_leyendo(self) -> list:
        """Los que se están leyendo en cualquier lector y los abiertos aquí sin terminar, el último leído primero."""
        if getattr(self, "_leyendo", None) is not None:
            return self._leyendo
        vistos, salida = set(), []
        filas = []
        desde = (datetime.now(timezone.utc) - timedelta(days=DIAS_LEYENDO)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for cid, prog in self.lec["progreso"].items():
            f = [g for g in prog if g["fraccion"] is not None]
            if not f or any(g["estado"] in ("complete", "abandoned") or (g["fraccion"] or 0) >= 0.999 for g in prog):
                continue
            ultima = max(g["ultima"] or "" for g in f)
            if max(g["fraccion"] or 0 for g in f) <= 0 or ultima < desde:
                continue
            filas.append((ultima, cid))
        for r in self.rec:
            if (r.get("ultima") or "") < desde or float(r.get("fraccion") or 0) >= 0.999:
                continue
            cid = _id_de_ruta(r.get("ruta", ""))
            if cid is None and not self.suelto_leyendo(r):
                continue
            filas.append((r.get("ultima") or "", cid if cid is not None else ("r", r.get("ruta", ""))))
        filas = [(u, k) for u, k in filas if not self.retirado(k, u)]
        for _u, k in sorted(filas, key=lambda x: x[0], reverse=True):
            if k in vistos:
                continue
            vistos.add(k)
            salida.append(k)
        self._leyendo = salida
        return salida

    def suelto_leyendo(self, r: dict) -> bool:
        """¿Un archivo fuera de la biblioteca cuenta como «Leyendo ahora»? Solo si sigue en su ruta y no está de paso
        (Descargas, una carpeta temporal): lo demás va a «Archivos sueltos»."""
        ruta = r.get("ruta", "")
        return bool(ruta) and Path(ruta).is_file() and not de_paso(ruta)

    def retirado(self, k, ultima: str = "") -> bool:
        """¿El autor lo retiró de «Leyendo ahora» y no lo ha vuelto a leer desde entonces?"""
        momento = self.ret.get(clave_fila(k))
        return bool(momento) and (ultima or "") <= momento

    def sueltos(self) -> list[dict]:
        """Los recientes fuera de la biblioteca de Calibre (salvo los Markdown, que tienen su carpeta), el último primero."""
        vistos, salida = set(), []
        for r in self.rec:
            ruta = r.get("ruta", "")
            if not ruta or ruta in vistos or _id_de_ruta(ruta) is not None or (r.get("formato") or "") in ("md", "markdown"):
                continue
            vistos.add(ruta)
            salida.append(r)
        return salida

    def ids_leidos(self) -> list[int]:
        return [cid for cid, prog in sorted(self.lec["progreso"].items(), key=lambda kv: max((g["ultima"] or "") for g in kv[1]), reverse=True)
                if any(g["estado"] == "complete" or (g["fraccion"] or 0) >= 0.999 for g in prog)]

    def estantes(self) -> list[dict]:
        """La columna de la izquierda: cada estante con su cifra, las mesas de trabajo de los escritos, los cursos que se
        toman, las colecciones (series de Calibre) y las carpetas de Markdown. Cada grupo va de corrido: el ListView los
        separa por `grupo` y una sección partida en dos saldría dos veces."""
        salida = [{"clave": k, "texto": t, "n": n, "grupo": ""} for k, t, n in (
            ("leyendo", "Leyendo ahora", len(self.ids_leyendo())), ("fichar", "Por fichar", sum(len(v) for v in self.pendientes.values())),
            ("repasar", "Para repasar hoy", sum(self.repaso.values())), ("leidos", "Leídos", len(self.ids_leidos())),
            ("todos", "Toda la biblioteca", len(self.cat)))]
        if self.sueltos():
            salida.append({"clave": "sueltos", "texto": "Archivos sueltos", "n": len(self.sueltos()), "grupo": ""})
        salida += self._estantes_de_mesas()
        for c in self.cursos:
            r = c["resumen"]
            if r.get("estado") == "abandonado":
                continue
            texto = r["titulo"] + (f" · {r['institucion']}" if r.get("institucion") and len(r["institucion"]) <= 12 else "")
            n_ev = r.get("evaluaciones", 0) + r.get("sueltas", 0)
            detalle = [r.get("nombreModalidad", "")]
            if r["modulos"]:
                detalle.append(f"{r['terminados']} de {r['modulos']} módulos")
            if n_ev:
                detalle.append(f"{n_ev} evaluaciones")
            if r.get("bases"):
                detalle.append(f"{r.get('basesPresentes', 0)} de {r['bases']} bases en el acervo")
            salida.append({"clave": f"curso:{c['id']}", "texto": texto, "n": r["modulos"] or n_ev, "grupo": "Cursos que tomo",
                           "detalle": " · ".join(x for x in detalle if x)})
        series: dict[str, int] = {}
        for l in self.cat.values():
            if l["serie"]:
                series[l["serie"]] = series.get(l["serie"], 0) + 1
        for s, n in sorted(series.items(), key=lambda kv: (-kv[1], kv[0]))[:8]:
            salida.append({"clave": f"serie:{s}", "texto": s, "n": n, "grupo": "Colecciones de Calibre"})
        carpetas: dict[str, int] = {}
        for r in self.markdown():
            carpetas[Path(r["ruta"]).parent.name] = carpetas.get(Path(r["ruta"]).parent.name, 0) + 1
        for c, n in sorted(carpetas.items()):
            salida.append({"clave": f"md:{c}", "texto": c, "n": n, "grupo": "Markdown"})
        return salida

    def _estantes_de_mesas(self) -> list[dict]:
        """Las mesas de la columna, agrupadas por el tipo que declaran (pedido del autor, 2026-12-02: «quiero poder
        agrupar por tipo, monografías, leyes, tesis»). El tipo lo declara el escrito o la mesa —nunca se deduce de la
        carpeta en que vive—, y los grupos van de corrido, ordenados por su mesa más reciente, igual que las mesas
        dentro de cada grupo: así el tipo en que se está trabajando queda arriba. Una mesa guardada que repite a su
        escrito no entra (§2.19); la que dice algo distinto, sí, y su detalle dice en qué."""
        entradas: list[tuple[str, float, dict]] = []
        for proyecto, m in self.mesas.items():
            fuentes = m["fuentes"]
            detalle = [f"{len(fuentes)} fuente" + ("s" if len(fuentes) != 1 else "")]
            faltan = sum(1 for f in fuentes if f["falta"])
            if faltan:
                detalle.append(f"{faltan} falta" + ("n" if faltan != 1 else ""))
            sin_archivo = sum(1 for f in fuentes if not f["falta"] and not f["archivo"])
            if sin_archivo:
                detalle.append(f"{sin_archivo} sin archivo")
            sin_fichar = sum(1 for f in fuentes if not int(f["fichas"] or 0))
            if sin_fichar:
                detalle.append(f"{sin_fichar} sin fichar")
            discrepan = sum(1 for f in fuentes if f["discrepa_clave"])
            if discrepan:
                detalle.append(f"{discrepan} con otra clave que Zotero")
            if any(g["igual"] for g in self.guardadas.values() if (g["escrito"] or {}).get("proyecto") == proyecto):
                detalle.append("con mesa guardada")       # la guardada repite a esta: no se lista aparte, pero existe
            entradas.append((self._grupo_de(m["escrito"].get("tipo")), m["cuando"],
                             {"clave": f"escrito:{proyecto}", "texto": m["escrito"].get("titulo") or proyecto,
                              "n": len(fuentes), "detalle": " · ".join(detalle)}))
        for nombre, g in self.guardadas.items():
            if g["igual"]:
                continue              # repite obra por obra a su escrito: sería la misma lista con dos nombres
            obras, ficha = g["obras"], g["ficha"]
            if g.get("error"):
                entradas.append((self._grupo_de(ficha.get("tipo")), g["cuando"],
                                 {"clave": f"mesa:{nombre}", "texto": ficha.get("titulo") or nombre, "n": 0,
                                  "detalle": f"no se pudo leer: {g['error']}"}))
                continue
            detalle = [f"{len(obras)} obra" + ("s" if len(obras) != 1 else "")]
            declaradas = (self.mesas.get((g["escrito"] or {}).get("proyecto", "")) or {}).get("fuentes")
            if declaradas is not None:            # sirve a un escrito que ya está en la columna: en qué se distingue
                detalle.append(f"{len(obras)} de las {len(declaradas)} fuentes de su escrito")
            else:
                detalle.append(ORIGENES_MESA.get(str(ficha.get("origen") or ""), ""))
            faltan = sum(1 for o in obras if o["falta"])
            if faltan:
                detalle.append(f"{faltan} falta" + ("n" if faltan != 1 else ""))
            sin_archivo = sum(1 for o in obras if not o["falta"] and not o["archivo"])
            if sin_archivo:
                detalle.append(f"{sin_archivo} sin archivo")
            if g["escrito"] is not None:          # sin escrito no hay dónde contar fichas: un cero aquí engañaría
                sin_fichar = sum(1 for o in obras if not int(o["fichas"] or 0))
                if sin_fichar:
                    detalle.append(f"{sin_fichar} sin fichar")
            entradas.append((self._grupo_de(ficha.get("tipo")), g["cuando"],
                             {"clave": f"mesa:{nombre}", "texto": ficha.get("titulo") or nombre, "n": len(obras),
                              "detalle": " · ".join(x for x in detalle if x)}))
        # Los grupos, por su mesa más reciente. Se ordenan primero y se les da un número, porque dos grupos pueden
        # empatar en fecha (todas las mesas guardadas llevan la del día en que se tocaron): con la fecha de primera
        # clave, un empate deja que la segunda intercale las entradas de un grupo con las del otro, y el ListView,
        # que separa por `grupo`, sacaría el mismo rótulo dos veces.
        cuando_grupo: dict[str, float] = {}
        for grupo, cuando, _e in entradas:
            cuando_grupo[grupo] = max(cuando_grupo.get(grupo, 0.0), cuando)
        puesto = {g: i for i, g in enumerate(sorted(cuando_grupo, key=lambda g: (-cuando_grupo[g], normal(g))))}
        return [dict(entrada, grupo=grupo) for grupo, _c, entrada in
                sorted(entradas, key=lambda x: (puesto[x[0]], -x[1], normal(x[2]["texto"])))]

    def _grupo_de(self, tipo) -> str:
        """El rótulo del grupo de un tipo declarado. Se agrupa por el rótulo y no por el tipo: si dos tipos que no
        conocemos cayeran en el mismo rótulo, agrupar por tipo los dejaría separados y el rótulo saldría dos veces."""
        return GRUPOS_TIPO.get(str(tipo or "")) or GRUPO_MESAS

    def filas_de_curso(self, cid_curso: str) -> list[dict]:
        """Los módulos de un curso que se toma, en el orden del curso: los de Calibre como sus libros; los de la carpeta
        (un curso presencial), cada documento como un archivo. El módulo va delante del detalle."""
        curso = next((c for c in self.cursos if c["id"] == cid_curso), None)
        if curso is None:
            return []
        filas = []
        for m in curso["modulos"]:
            if m.get("calibre_id") is not None:
                docs = [self.fila(int(m["calibre_id"]))]
            else:
                docs = [self._fila_archivo(d) for d in m.get("documentos") or []]
            for f in docs:
                f["modulo"] = m["id"]
                f["detalle"] = f"{m['id']} · " + f["detalle"] if f.get("detalle") else m["id"]
                filas.append(f)
            for d in m.get("soluciones") or []:            # la sesión resuelta de un curso presencial, aparte
                f = self._fila_archivo(d)
                f["modulo"], f["detalle"] = m["id"], " · ".join(x for x in (m["id"], "solución", f.get("detalle")) if x)
                filas.append(f)
            filas += self._filas_de_evaluaciones(m.get("evaluaciones") or [], m["id"])
        filas += self._filas_de_evaluaciones(curso.get("sueltas") or [], "")
        return filas

    def filas_de_escrito(self, proyecto: str) -> list[dict]:
        """La mesa de trabajo de un escrito: sus fuentes en el orden del manifiesto."""
        mesa = self.mesas.get(proyecto)
        return [] if mesa is None else self._filas_de_obras(proyecto, mesa["fuentes"])

    def filas_de_mesa(self, nombre: str) -> list[dict]:
        """Una mesa guardada (§9.25): las mismas filas que la de un escrito, porque las obras salen del mismo
        resolvedor. Si no sirve a ningún escrito, `fichas` vale 0 y la fila no dice nada de fichas."""
        g = self.guardadas.get(nombre)
        return [] if g is None else self._filas_de_obras(nombre, g["obras"])

    def _de_otro_trabajo(self, clave: str, fuente: dict) -> str:
        """El título del escrito del que se heredó el porqué de una obra (§9.27), si no es el escrito al que la mesa
        sirve. Importa: «Art. 79» en la Constitución es el porqué de un informe de presupuesto, y en una mesa de
        derechos de estudiantes se leería como el de esta mesa."""
        heredado = str(fuente.get("heredado") or "")
        if not heredado:
            return ""
        propio = ((self.guardadas.get(clave) or {}).get("escrito") or {}).get("proyecto", "")
        if heredado == propio:
            return ""                      # es el porqué de su propio escrito: decirlo sería ruido
        titulo = next((e.get("titulo") for e in self.escritos if e.get("proyecto") == heredado), "")
        return titulo or heredado

    def _filas_de_obras(self, clave: str, obras: list[dict]) -> list[dict]:
        """Las obras de una mesa como filas, en el orden en que el autor la armó —no alfabético ni por última lectura,
        que es lo que la mesa aporta—. El porqué (`uso`) va delante del detalle; el estado dice primero lo que hay que
        saber antes de citar (lo que falta, lo que no tiene archivo, la clave que no es la de Zotero) y cuántas fichas
        lleva ya la obra en el escrito al que la mesa sirve. Lo que falta se muestra atenuado; no se esconde."""
        filas = []
        for fuente in obras:
            cid = int(fuente["calibre_id"]) if fuente.get("calibre_id") is not None else None
            f = self.fila(cid) if cid is not None and cid in self.cat else self._fila_de_fuente(clave, fuente)
            if fuente["falta"]:
                aviso = ("Declarada en el manifiesto y ya no está en el índice" if cid is not None
                         else "Todavía sin catalogar: la entrada no tiene calibre_id")
            elif not fuente["archivo"]:
                aviso = "En la biblioteca, sin archivo que abrir"
            elif fuente["discrepa_clave"]:
                # sin escribir la clave: la fila no la lleva desde el 2026-11-22 (pedido del autor)
                aviso = "la clave con que cita esta mesa no es la de Zotero"
            else:
                aviso = ""
            n = int(fuente["fichas"] or 0)
            # las fichas, solo cuando hay: en una mesa de 120 obras, «sin fichas» en cada fila es ruido, y cuántas van
            # sin fichar ya lo dice el estante
            fichas = f"{n} ficha{'s' if n != 1 else ''} de este escrito" if n else ""
            otro = self._de_otro_trabajo(clave, fuente)
            prestado = f"el porqué es de «{otro}»" if otro else ""
            # el manifiesto ya resolvió el archivo contra el índice: la fila lo lleva aunque el libro no se haya
            # abierto nunca aquí (así se abre con un clic y se tiñe si es el que está abierto, sin volver a Calibre)
            f["ruta"] = f["ruta"] or fuente["archivo"]
            if fuente["uso"]:
                f["detalle"] = f"{fuente['uso']} · " + f["detalle"] if f["detalle"] else fuente["uso"]
            f["estado"] = " · ".join(x for x in (aviso, prestado, f.get("estado") or "", fichas) if x)
            if fuente["falta"] or not fuente["archivo"]:
                f["existe"] = False            # atenuado (`FilaLibro.qml`): a la mesa le falta esa obra, y eso se ve
            if fuente["archivo"] and not cursos_tomados.se_lee_aqui(fuente["archivo"]):
                f["fuera"] = True              # una nota de prensa guardada, una hoja de cálculo: con su aplicación
            f["orden"], f["uso"], f["nota"] = fuente["orden"], fuente["uso"], fuente["nota"]
            f["prestado"] = otro        # de qué trabajo viene el porqué, para el diálogo que lo reescribe
            filas.append(f)
        return filas

    def _fila_de_fuente(self, proyecto: str, fuente: dict) -> dict:
        """Una fuente que el catálogo de PDF y EPUB no tiene (declarada y ya no está, todavía sin catalogar, o en un
        formato que aquí no se lee) como fila, con lo que el manifiesto y el índice sí saben: nada se inventa."""
        cid = fuente.get("calibre_id")
        archivo = fuente.get("archivo") or ""
        formato = Path(archivo).suffix.lstrip(".").lower()
        if cid is not None:
            f = self.fila(int(cid))
        else:
            f = self.fila(None, {"ruta": archivo, "titulo": fuente.get("titulo") or "", "formato": formato})
            f["clave"] = f"fuente:{proyecto}:{fuente['orden']}"      # sin libro ni ruta, su sitio en la mesa la nombra
        f["titulo"] = fuente.get("titulo") or f["titulo"]
        f["ruta"], f["formato"] = archivo, formato
        f["icono"] = {"pdf": "application-pdf", "epub": "application-epub+zip", "md": "text-markdown",
                      "markdown": "text-markdown"}.get(formato, "application-x-generic")
        f["detalle"] = " · ".join(x for x in (_y(fuente.get("autores") or []), fuente.get("anio") or "", formato.upper()) if x)
        if cid is None or int(cid) not in self.lec["libros"]:
            f["metricas"] = []          # de un libro que nadie conoce no se cuentan subrayados: no se inventan ceros
        portada = Path(fuente.get("portada") or "")
        f["portada"] = portada.as_uri() if fuente.get("portada") and portada.is_file() else ""
        return f

    def _fila_archivo(self, ruta: str) -> dict:
        """Un archivo de la carpeta de un curso como fila: los que no se leen aquí (Excel, un cuaderno) se abren con la
        aplicación del escritorio."""
        formato = Path(ruta).suffix.lstrip(".").lower()
        f = self.fila(None, {"ruta": ruta, "titulo": Path(ruta).stem, "formato": formato})
        if not cursos_tomados.se_lee_aqui(ruta):
            f["fuera"] = True
            f["detalle"] = f"{formato.upper()} · se abre con su aplicación"
        return f

    def _filas_de_evaluaciones(self, evaluaciones: list[dict], modulo: str) -> list[dict]:
        """El enunciado de cada evaluación (de la sección de evaluaciones de docencia), como un archivo: se abre para
        estudiar con él (técnica 15); la solución queda en su expediente."""
        filas = []
        nombres = {"practica": "práctica", "cuestionario": "cuestionario", "examen": "examen", "tarea": "tarea"}
        for e in evaluaciones:
            docs = cursos_tomados._documentos(e.get("enunciado"))
            for d in docs:
                f = self._fila_archivo(str(d))
                if len(docs) == 1:
                    f["titulo"] = e.get("titulo") or e["id"]
                f["modulo"] = modulo or e.get("modulo") or ""
                f["evaluacion"] = e["id"]
                f["detalle"] = " · ".join(x for x in (f["modulo"], nombres.get(e.get("tipo"), e.get("tipo") or ""),
                                                       "con solución" if e.get("solucion") else "sin solución",
                                                       "se abre con su aplicación" if f.get("fuera") else "") if x)
                filas.append(f)
        return filas

    def markdown(self) -> list[dict]:
        vistos, salida = set(), []
        for r in self.rec:
            if (r.get("formato") or "") in ("md", "markdown") and r.get("ruta") not in vistos:
                vistos.add(r["ruta"])
                salida.append(r)
        return salida

    def filas(self, estante: str, orden: str = "ultima") -> list[dict]:
        if estante == "leyendo":
            filas = [self.fila(k) if not isinstance(k, tuple) else self.fila(None, next(r for r in self.rec if r.get("ruta") == k[1]))
                     for k in self.ids_leyendo()]
            for f in filas:
                f["enLeyendo"] = True
        elif estante == "sueltos":
            filas = [self.fila(None, r) for r in self.sueltos()]
        elif estante == "fichar":
            filas = [self.fila(cid) for cid, _l in sorted(self.pendientes.items(), key=lambda kv: -len(kv[1]))]
        elif estante == "repasar":
            filas = [self.fila(cid) for cid, _n in sorted(self.repaso.items(), key=lambda kv: -kv[1])]
        elif estante == "leidos":
            filas = [self.fila(cid) for cid in self.ids_leidos()]
        elif estante == "todos":
            ids = sorted(self.cat, key=lambda c: (c not in self.lec["progreso"], normal(self.cat[c]["titulo"])))
            filas = [self.fila(cid) for cid in ids[:MAX_FILAS]]
        elif estante.startswith("curso:"):
            filas = self.filas_de_curso(estante[6:])
        elif estante.startswith("escrito:"):
            filas = self.filas_de_escrito(estante[8:])
        elif estante.startswith("mesa:"):
            filas = self.filas_de_mesa(estante[5:])
        elif estante.startswith("serie:"):
            s = estante[6:]
            filas = [self.fila(cid) for cid, l in self.cat.items() if l["serie"] == s][:MAX_FILAS]
        elif estante.startswith("md:"):
            filas = [self.fila(None, r) for r in self.markdown() if Path(r["ruta"]).parent.name == estante[3:]]
        else:
            filas = []
        return ordenar(filas, orden, estante)

    def estante_de_mesa(self, texto: str) -> str | None:
        """El estante de la mesa que nombra `texto` (`--mesa`): una sola cosa, «la mesa que se llama así», sea la de un
        escrito o una guardada. Se busca el nombre exacto de una mesa guardada, luego el proyecto exacto de un escrito
        y, si no, la única **de la columna** cuyo nombre o título contiene todas sus palabras. Si no hay una sola,
        None: no se adivina. Se busca en la columna, y no en todas las mesas, para que una mesa guardada que repite a
        su escrito (y que por eso no se lista) no vuelva ambigua la búsqueda por el título que comparten."""
        texto = " ".join((texto or "").split())
        if not texto:
            return None
        g = self.guardadas.get(texto)
        if g is not None:
            return self._estante_guardada(texto, g)
        if texto in self.mesas:
            return f"escrito:{texto}"
        palabras = normal(texto).split()
        calzan = [e["clave"] for e in self.estantes() if e["clave"].startswith(("escrito:", "mesa:"))
                  and all(x in normal(e["clave"] + " " + e["texto"]) for x in palabras)]
        return calzan[0] if len(calzan) == 1 else None

    def _estante_guardada(self, nombre: str, g: dict) -> str:
        """El estante de una mesa guardada: el de su escrito si lo repite obra por obra (es el que está en la columna,
        con la misma lista) y, si no, el suyo."""
        proyecto = (g["escrito"] or {}).get("proyecto", "")
        return f"escrito:{proyecto}" if g["igual"] and proyecto in self.mesas else f"mesa:{nombre}"

    # ------------------------------------------------------------------------------------------- buscar
    def buscar(self, texto: str, limite: int = 40) -> dict:
        """{libros, subrayados, fichas}: lo que contiene todas las palabras de `texto` (sin tildes ni mayúsculas)."""
        palabras = normal(texto).split()
        if not palabras:
            return {"libros": [], "subrayados": [], "fichas": []}

        def calza(*partes):
            heno = normal(" ".join(str(p) for p in partes))
            return all(p in heno for p in palabras)

        libros = [cid for cid, l in self.cat.items() if calza(l["titulo"], " ".join(l["autores"]), l["clave"], cid)]
        libros.sort(key=lambda c: (c not in self.lec["progreso"], normal(self.cat[c]["titulo"])))
        libros_md = [r for r in self.markdown() if calza(r.get("titulo", ""), r.get("ruta", ""))]
        subrayados = []
        for cid, lista in self.lec["subrayados"].items():
            for s in lista:
                if calza(s["texto"]):
                    subrayados.append({"calibre_id": cid, "uid": s["uid"], "texto": s["texto"], "libro": self._corto(cid),
                                       "lugar": f"p. {s['pagina']}" if s["pagina"] else (s["capitulo"] or ""),
                                       "vive": ", ".join(NOMBRES.get(o, o) for o in (s["vive"] or "").split(",") if o),
                                       "color": "", "intencion": s["intencion"] or ""})
        fichas = [{"calibre_id": f["calibre_id"], "texto": f.get("parafrasis") or f.get("texto") or "", "tipo": f["tipo"],
                   "libro": self._corto(f["calibre_id"]), "lugar": f"p. {f.get('pagina')}" if f.get("pagina") else "",
                   "escrito": f["escrito"], "nombre": f["nombre"]}
                  for f in self.fichas if calza(f.get("texto") or "", f.get("parafrasis") or "", f.get("tema") or "", f.get("nombre") or "")]
        return {"libros": [self.fila(c) for c in libros[:limite]] + [self.fila(None, r) for r in libros_md[:limite]],
                "subrayados": subrayados[:limite], "fichas": fichas[:limite]}

    def _corto(self, cid: int) -> str:
        l = self.cat.get(cid) or {}
        if l:
            return f"{_autor_corto(l['autores']) or l['titulo'][:30]}{' (' + l['anio'] + ')' if l.get('anio') else ''}"
        return (self.lec["libros"].get(cid) or {}).get("titulo") or f"Libro {cid}"

    # ------------------------------------------------------------------------------------------- para hoy
    def para_hoy(self) -> list[dict]:
        """La columna de la derecha: el repaso, lo que queda por fichar, las muestras C14.3, la ficha de obra a medias y
        los libros que se leen sin clave para citar. Cada uno con su acción."""
        salida = []
        if self.repaso:
            total = sum(self.repaso.values())
            partes = [f"{n} de {self._corto(cid)}" for cid, n in sorted(self.repaso.items(), key=lambda kv: -kv[1])[:3]]
            primero = max(self.repaso, key=self.repaso.get)
            salida.append({"tipo": "pendiente", "n": f"{total} tarjeta{'s' if total != 1 else ''}", "titulo": "Repaso Leitner",
                           "detalle": _y(partes), "accion": "repaso", "calibre_id": primero})
        leyendo = [k for k in self.ids_leyendo() if not isinstance(k, tuple)]
        candidatos = [c for c in leyendo if self.pendientes.get(c)] or sorted(self.pendientes, key=lambda c: -len(self.pendientes[c]))
        if candidatos:
            cid = candidatos[0]
            lista = self.pendientes[cid]
            tipos = {}
            for s in lista:
                tipos[s.get("intencion") or ""] = tipos.get(s.get("intencion") or "", 0) + 1
            nombres = {"cita": ("cita", "citas"), "parafrasis": ("paráfrasis", "paráfrasis"), "dato": ("dato", "datos"),
                       "concepto": ("concepto", "conceptos"), "duda": ("duda", "dudas"), "": ("sin intención", "sin intención")}
            detalle = _y([f"{n} {nombres.get(k, (k, k))[n != 1]}" for k, n in sorted(tipos.items(), key=lambda kv: -kv[1]) if k])
            if lista and all(s.get("pagina") for s in lista):
                detalle = (detalle + "; " if detalle else "") + "la página ya está"
            salida.append({"tipo": "pendiente", "n": f"{len(lista)} subrayado{'s' if len(lista) != 1 else ''}",
                           "titulo": f"Por fichar en {self._corto(cid)}", "detalle": detalle, "accion": "fichar", "calibre_id": cid})
        for m in self.muestras[:2]:
            salida.append({"tipo": "pendiente", "n": f"{m['n']} paráfrasis", "titulo": "Muestra C14.3 sin cotejar",
                           "detalle": f"semilla {m['semilla']} · {m['escrito']}", "accion": "muestra", "calibre_id": -1,
                           "archivo": m["archivo"]})
        for cid in leyendo:
            o = self.lec["obra"].get(cid)
            if o and 0 < int(o.get("escritas") or 0) < int(o.get("total") or 6):
                faltan = [TITULOS_OBRA[k] for k in TITULOS_OBRA if not (o["ficha"].get(k) or "").strip()]
                salida.append({"tipo": "pendiente", "n": f"{o['escritas']} de {o.get('total') or 6}", "titulo": f"Ficha de obra de {self._corto(cid)}",
                               "detalle": "faltan " + _y(faltan) if faltan else "", "accion": "obra", "calibre_id": cid})
                break
        for cid in leyendo:
            l = self.cat.get(cid)
            if l and not l["clave"]:
                salida.append({"tipo": "mensaje", "n": "", "titulo": f"{l['titulo']} no tiene clave de Zotero. Sin ella no se puede citar.",
                               "detalle": "", "accion": "", "calibre_id": cid})
                break
        return salida

    def resumen(self) -> str:
        e = {x["clave"]: x["n"] for x in self.estantes() if not x["grupo"]}
        partes = [f"{e['leyendo']} leyendo", f"{e['fichar']} por fichar", f"{e['repasar']} para repasar hoy"]
        if self.lec.get("sincronia"):
            partes.append(f"base sincronizada a las {hora_local(self.lec['sincronia'])}")
        return " · ".join(partes)


def clave_fila(k) -> str:
    """La clave de una fila (la misma que `fila()["clave"]`) desde lo que da `ids_leyendo`: un id o («r», ruta)."""
    return f"r:{k[1]}" if isinstance(k, tuple) else f"c{k}"


def _donde(ruta: str) -> str:
    """El nombre de la carpeta de un archivo, como lo diría el autor: «Descargas», «una carpeta temporal» o la suya."""
    p = Path(ruta).parent
    if p == _carpeta_descargas():
        return "Descargas"
    if any(p.is_relative_to(c) for c in carpetas_de_paso() if c != _carpeta_descargas()):
        return "una carpeta temporal"
    return p.name or str(p)


def _id_de_ruta(ruta: str) -> int | None:
    m = re.search(r"\((\d+)\)$", Path(ruta).parent.name) if ruta else None
    return int(m.group(1)) if m else None


def ordenar(filas: list[dict], orden: str, estante: str = "") -> list[dict]:
    if orden == "titulo":
        return sorted(filas, key=lambda f: normal(f["titulo"]))
    if orden == "autor":
        return sorted(filas, key=lambda f: (f["autor"] == "", f["autor"], normal(f["titulo"])))
    if orden == "avance":
        return sorted(filas, key=lambda f: -max(f["fraccion"], f["fraccionOtro"]))
    if estante in ("fichar", "repasar") or estante.startswith(("curso:", "escrito:", "mesa:")):   # por lo que más
        return filas                                   # pide; un curso y una mesa, en su orden (el que las armó)
    return sorted(filas, key=lambda f: f["ultima"] or "", reverse=True)
