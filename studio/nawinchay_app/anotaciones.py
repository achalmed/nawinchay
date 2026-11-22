"""nawinchay_app/anotaciones.py — lo que se anota en Ñawinchay y cómo llega a la base de lectura de biblioteca-studio.

La base de lectura es la fuente única de verdad de subrayados, notas, progreso y horas: Ñawinchay es un origen más
(`nawinchay`), como KOReader, Zotero, Okular y Yachay, y escribe en ella solo por `base.importar` (biblioteca-studio
sigue siendo el único que escribe la base, con su respaldo verificado antes de aplicar). Lo que se muestra al leer sale
de la base: lo de todos los orígenes, cada uno con su marca.

El **diario** de cada libro (`<datos>/diario/<clave>.json`) es a Ñawinchay lo que el sidecar `.sdr` es a KOReader: guarda
lo propio con su posición exacta (rectángulos en el PDF; capítulo, xpointers y el pasaje con su contexto en el EPUB) y
lo que todavía no se volcó. Se escribe al instante (archivo temporal y reemplazo); el volcado a la base va en lote, al
cerrar el libro, unos segundos después del último cambio o a pedido, y **simula por omisión** (`aplicar=False`: la base
se concilia en una copia en memoria y se devuelve el plan). El alcance del volcado es el libro entero: lo que se quitó
aquí queda «ausente» en la base, y solo se borra si ya no vive en ningún otro lector (la regla de §9.6).
"""

from __future__ import annotations

import json
import os
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from nawinchay_app import entorno

ORIGEN = "nawinchay"
# las cinco intenciones de Yachay (yachay/lector.py) y su color en la base: los de las anotaciones de Zotero, para que la
# vuelta a Zotero, KOReader y Okular las muestre igual (son datos de la anotación, no estilo de la ventana)
INTENCIONES = (
    ("cita", "Cita", "#2ea8e5"),
    ("parafrasis", "Paráfrasis", "#5fb236"),
    ("dato", "Dato", "#ffd400"),
    ("concepto", "Concepto", "#a28ae5"),
    ("duda", "Duda", "#ff6666"),
)
COLOR = {k: c for k, _t, c in INTENCIONES}
NOMBRE_INTENCION = {k: t for k, t, _c in INTENCIONES}
NOMBRES_ORIGEN = {"koreader": "KOReader", "zotero": "Zotero", "okular": "Okular", "yachay": "Yachay", ORIGEN: "aquí"}
PAUSA_SESION = 600          # como la base con KOReader: más de 10 min sin pasar de hoja cierra la sesión
TOPE_TRAMO = 120            # un tramo sin señales de lectura cuenta a lo sumo 2 min (KOReader: 120 s por página); antes,
                            # cualquier pausa de hasta 10 min contaba entera (pruebas, la IA, otra ventana: 2026-11-22)


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------------------------------------------------- el libro
@dataclass
class Libro:
    ruta: Path
    formato: str                 # pdf · epub
    calibre_id: int | None
    md5: str
    titulo: str = ""
    autores: str = ""

    @property
    def clave(self) -> str:
        return f"c{int(self.calibre_id)}" if self.calibre_id is not None else f"m{self.md5}"


def identificar(ruta: str | Path, titulo: str = "", autores: str = "") -> Libro:
    """El libro de un archivo, con la regla de la base: el `(<id>)` de la carpeta de Calibre o el MD5 parcial de KOReader
    (y, si la base ya conoce ese MD5, su `calibre_id`)."""
    ruta = Path(ruta)
    formato = ruta.suffix.lower().lstrip(".")
    _base, _consulta, bib = entorno.lectura_base()
    if formato in ("md", "markdown"):
        # un Markdown cambia al editarlo: se identifica por su ruta (no está en Calibre), no por su contenido
        import hashlib
        md5 = hashlib.md5(("nawinchay:md:" + str(ruta.resolve())).encode("utf-8")).hexdigest()
        return Libro(ruta, "md", None, md5, titulo or ruta.stem, autores)
    calibre_id = bib.id_de_ruta(str(ruta))
    md5 = bib.md5_parcial(ruta)
    datos = _libro_en_base(calibre_id, md5)
    if datos:
        calibre_id = calibre_id if calibre_id is not None else datos["calibre_id"]
        titulo = datos["titulo"] or titulo
        autores = datos["autores"] or autores
    return Libro(ruta, formato, calibre_id, md5, titulo or ruta.stem, autores)


def _libro_en_base(calibre_id, md5) -> dict | None:
    base, _c, _b = entorno.lectura_base()
    with base.lector() as c:
        if c is None:
            return None
        if calibre_id is not None:
            f = c.execute("SELECT * FROM libros WHERE calibre_id = ?", (int(calibre_id),)).fetchone()
        else:
            f = c.execute("SELECT * FROM libros WHERE md5 = ? AND md5 != ''", (md5,)).fetchone()
        return dict(f) if f else None


# ------------------------------------------------------------------------------------------------------------ el diario
@dataclass
class Diario:
    """Lo propio de un libro: anotaciones con su posición, progreso y sesiones; y si falta volcarlo a la base."""
    libro: Libro
    anotaciones: list[dict] = field(default_factory=list)
    progreso: dict = field(default_factory=dict)
    sesiones: list[dict] = field(default_factory=list)
    volcado: str = ""
    pendiente: bool = False
    estudio: dict = field(default_factory=dict)      # pasadas, el cronómetro en curso y el borrador de la ficha de obra

    @staticmethod
    def ruta_de(libro: Libro) -> Path:
        return entorno.datos_dir() / "diario" / f"{libro.clave}.json"

    @classmethod
    def abrir(cls, libro: Libro) -> "Diario":
        ruta = cls.ruta_de(libro)
        if not ruta.is_file():
            return cls(libro)
        d = json.loads(ruta.read_text(encoding="utf-8"))
        return cls(libro, d.get("anotaciones", []), d.get("progreso", {}), d.get("sesiones", []), d.get("volcado", ""),
                   d.get("pendiente", False), d.get("estudio", {}))

    def guardar(self) -> Path:
        ruta = self.ruta_de(self.libro)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        datos = {"libro": {"ruta": str(self.libro.ruta), "formato": self.libro.formato, "calibre_id": self.libro.calibre_id,
                           "md5": self.libro.md5, "titulo": self.libro.titulo},
                 "anotaciones": self.anotaciones, "progreso": self.progreso, "sesiones": self.sesiones,
                 "volcado": self.volcado, "pendiente": self.pendiente, "estudio": self.estudio}
        tmp = ruta.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, ruta)
        return ruta

    # -------------------------------------------------------------------------------------------------------- anotar
    def anotar(self, *, texto: str, intencion: str = "cita", nota: str = "", hoja: int | None = None, pagina: str = "",
               capitulo: str = "", rects: list | None = None, posicion: dict | None = None) -> dict:
        if intencion not in COLOR:
            raise ValueError(f"intención desconocida: {intencion}")
        if not texto.strip():
            raise ValueError("no hay texto seleccionado")
        momento = ahora()
        a = {"id": f"nw-{secrets.token_hex(6)}", "texto": " ".join(texto.split()), "intencion": intencion, "color": COLOR[intencion],
             "nota": nota.strip(), "hoja": hoja, "pagina": pagina, "capitulo": capitulo, "rects": rects or [],
             "posicion": posicion or {}, "tipo": "resaltado", "creada": momento, "modificada": momento}
        self.anotaciones.append(a)
        self.pendiente = True
        self.guardar()
        return a

    def ya_es_mia(self, texto: str, hoja=None, capitulo: str = "") -> bool:
        """¿Hay ya una anotación propia de ese mismo pasaje (y en la misma hoja o capítulo, si se sabe)?"""
        k = clave_texto(texto)
        return any(clave_texto(a["texto"]) == k and _mismo_lugar(a, hoja, capitulo) for a in self.anotaciones)

    def deduplicar(self) -> int:
        """Quita las anotaciones propias repetidas (el mismo pasaje en el mismo lugar, p. ej. «hacer mía» dos veces):
        se queda la que tiene nota, ficha o la primera. Lo quitado se borra de la base en el próximo volcado."""
        vistas: dict[tuple, dict] = {}
        quitar = []
        for a in self.anotaciones:
            k = (clave_texto(a["texto"]), a.get("hoja") or "", (a.get("capitulo") or "").strip().lower())
            if k not in vistas:
                vistas[k] = a
                continue
            primera = vistas[k]
            peso = lambda x: (bool(x.get("fichas")), bool(x.get("nota")))      # noqa: E731
            if peso(a) > peso(primera):
                quitar.append(primera)
                vistas[k] = a
            else:
                quitar.append(a)
        if quitar:
            ids = {id(x) for x in quitar}
            self.anotaciones = [a for a in self.anotaciones if id(a) not in ids]
            self.pendiente = True
            self.guardar()
        return len(quitar)

    def buscar(self, id_: str) -> dict | None:
        return next((a for a in self.anotaciones if a["id"] == id_), None)

    def cambiar(self, id_: str, *, intencion: str | None = None, nota: str | None = None) -> dict:
        a = self.buscar(id_)
        if a is None:
            raise KeyError(id_)
        if intencion is not None:
            if intencion not in COLOR:
                raise ValueError(f"intención desconocida: {intencion}")
            a["intencion"], a["color"] = intencion, COLOR[intencion]
        if nota is not None:
            a["nota"] = nota.strip()
        a["modificada"] = ahora()
        self.pendiente = True
        self.guardar()
        return a

    def enlazar_ficha(self, id_: str, ficha: dict) -> dict:
        """Apunta en la anotación la ficha que salió de ella (archivo, escrito, tipo y estado del cotejo). No cambia la
        anotación en la base: es un dato del diario."""
        a = self.buscar(id_)
        if a is None:
            raise KeyError(id_)
        fichas = [f for f in a.get("fichas") or [] if f.get("archivo") != ficha.get("archivo")]
        a["fichas"] = fichas + [ficha]
        self.guardar()
        return a

    def quitar(self, id_: str) -> bool:
        antes = len(self.anotaciones)
        self.anotaciones = [a for a in self.anotaciones if a["id"] != id_]
        if len(self.anotaciones) != antes:
            self.pendiente = True
            self.guardar()
            return True
        return False

    # ------------------------------------------------------------------------------------------- progreso y sesiones
    def avanzar(self, *, hoja: int | None, hojas: int | None, fraccion: float, momento: float | None = None) -> None:
        """Dónde quedó y cuánto tiempo se leyó: una sesión sigue mientras no pasen más de 10 min sin moverse, y cada tramo
        entre dos señales de lectura cuenta a lo sumo `TOPE_TRAMO`."""
        t = int(momento if momento is not None else time.time())
        s = self._tramo(t, hoja)
        if hoja is not None:
            vistas = set(s.get("_hojas", []))
            vistas.add(int(hoja))
            s["_hojas"] = sorted(vistas)
            s["paginas"] = len(vistas)
            s["hasta"] = hoja
        primera = self.progreso.get("primera") or ahora()
        segundos = sum(x["segundos"] for x in self.sesiones)
        self.progreso = {"hoja": hoja, "hojas": hojas, "fraccion": round(float(fraccion), 4), "estado": "leyendo",
                         "segundos": segundos, "primera": primera, "ultima": ahora()}
        self.pendiente = True

    def _tramo(self, t: int, hoja: int | None = None) -> dict:
        """La sesión en curso con el tramo desde la última señal sumado (con su tope), o una nueva tras una pausa larga."""
        s = self.sesiones[-1] if self.sesiones else None
        if s is None or t - s["fin"] > PAUSA_SESION:
            s = {"origen_id": f"nw-s{t}", "inicio": t, "fin": t, "segundos": 0, "paginas": 0, "desde": hoja, "hasta": hoja, "_hojas": []}
            self.sesiones.append(s)
        s["segundos"] += min(max(0, t - s["fin"]), TOPE_TRAMO)
        s["fin"] = max(s["fin"], t)
        return s

    def latido(self, momento: float | None = None) -> None:
        """Una señal de que se está leyendo sin cambiar de lugar (desplazarse dentro de la hoja, mover el ratón sobre el
        libro, anotar): suma el tramo a la sesión. El progreso no cambia; el total se pone al día en el próximo `avanzar`."""
        if self.sesiones:
            self._tramo(int(momento if momento is not None else time.time()))

    def pausar(self, momento: float | None = None) -> None:
        """La ventana dejó de estar activa: lo leído hasta ahora cuenta y el reloj se detiene (al volver, `reanudar`)."""
        self.latido(momento)

    def reanudar(self, momento: float | None = None) -> None:
        """La ventana vuelve a estar activa: el tiempo fuera no cuenta (la sesión sigue si la pausa fue corta)."""
        t = int(momento if momento is not None else time.time())
        if self.sesiones and t - self.sesiones[-1]["fin"] <= PAUSA_SESION:
            self.sesiones[-1]["fin"] = t

    # ---------------------------------------------------------------------------------------------------- a la base
    def lectura(self):
        """Lo del diario en la forma de la base (`lectura_base.lib.base.Lectura`), con el libro entero como alcance."""
        base, _c, _b = entorno.lectura_base()
        lb = self.libro
        anotaciones = [{"origen_id": a["id"], "calibre_id": lb.calibre_id, "md5": lb.md5, "hoja": a.get("hoja"),
                        "pagina": a.get("pagina") or "", "capitulo": a.get("capitulo") or "", "texto": a["texto"],
                        "rects": a.get("rects") or [], "color": a.get("color") or "", "tipo": a.get("tipo") or "resaltado",
                        "intencion": a.get("intencion") or "", "nota": a.get("nota") or "", "creada": a["creada"],
                        "modificada": a["modificada"], "posicion": posicion_base(a)} for a in self.anotaciones]
        sesiones = [{"origen_id": s["origen_id"], "calibre_id": lb.calibre_id, "md5": lb.md5, "inicio": s["inicio"], "fin": s["fin"],
                     "segundos": s["segundos"], "paginas": s.get("paginas", 0), "desde": s.get("desde"), "hasta": s.get("hasta")}
                    for s in self.sesiones if s["segundos"] > 0]
        progreso = [dict(self.progreso, calibre_id=lb.calibre_id, md5=lb.md5)] if self.progreso else []
        libros = {int(lb.calibre_id): {"md5": lb.md5, "titulo": lb.titulo, "autores": lb.autores}} if lb.calibre_id is not None else {}
        return base.Lectura(origen=ORIGEN, anotaciones=anotaciones, sesiones=sesiones, progreso=progreso, libros=libros,
                            alcance={base.clave_libro(lb.calibre_id, lb.md5)})

    def volcar(self, aplicar: bool = False) -> dict:
        """Concilia el diario con la base. Sin `aplicar`, sobre una copia en memoria: devuelve el plan y no escribe nada."""
        base, _c, _b = entorno.lectura_base()
        plan = base.importar([self.lectura()], aplicar=aplicar)[0]
        resumen = plan.resumen()
        if aplicar:
            self.volcado = ahora()
            self.pendiente = False
            self.guardar()
        return resumen


def posicion_base(a: dict) -> dict:
    """La posición de una anotación propia como la guarda la base (su esquema 3): en un EPUB, `pos0` y `pos1` (xpointers
    de crengine, fin exclusivo, como KOReader: así vuelve a KOReader en su lugar) y la cita; en Markdown, solo la cita (el
    archivo se edita); en un PDF, nada (van la hoja y los rectángulos)."""
    p = a.get("posicion") or {}
    formato = p.get("formato")
    if formato not in ("epub", "md"):
        return {}
    salida = {"cita": p["cita"]} if (p.get("cita") or {}).get("exacto") else {}
    if formato == "epub":
        p0, p1 = p.get("pos0"), p.get("pos1")
        x = p.get("xpointer") or []
        if not (p0 and p1) and len(x) == 2:          # diarios de la fase 1: el último carácter, no el fin exclusivo
            camino, _, n = str(x[1]).rpartition(".")
            p0, p1 = x[0], (f"{camino}.{int(n) + 1}" if n.isdigit() else "")
        if p0 and p1:
            salida.update(pos0=p0, pos1=p1)
    return salida


# ------------------------------------------------------------------------------------------------- lo que se muestra
def _sin_volcar(a: dict, diario: Diario) -> bool:
    """Lo propio cambiado después del último volcado (o nunca volcado)."""
    return diario.pendiente and (not diario.volcado or (a.get("modificada") or "") >= diario.volcado)


def clave_texto(texto: str) -> str:
    """El pasaje para compararlo: sin mayúsculas, sin signos ni guiones de corte, los espacios colapsados."""
    import unicodedata
    t = unicodedata.normalize("NFKC", texto or "").replace("\u00ad", "").lower()
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


def _mismo_lugar(a: dict, hoja, capitulo: str) -> bool:
    if hoja and a.get("hoja"):
        return int(a["hoja"]) == int(hoja)
    return True


def _juntar_repetidas(salida: list[dict]) -> list[dict]:
    """Una sola glosa por pasaje: la de otro lector y la propia del mismo pasaje (hecha mía, aún sin volcar, o volcada
    dos veces) se muestran como una, con todos los lectores donde vive y lo propio (nota, intención, fichas) encima."""
    grupos: dict[tuple, list[dict]] = {}
    orden = []
    for g in salida:
        k = (clave_texto(g["texto"]), g["hoja"] if g["hoja"] is not None else "")
        if k not in grupos:
            grupos[k] = []
            orden.append(k)
        grupos[k].append(g)
    juntas = []
    for k in orden:
        grupo = grupos[k]
        if len(grupo) == 1:
            juntas.append(grupo[0])
            continue
        base = max(grupo, key=lambda g: (len(g["vive_en"]), bool(g["uid"])))
        propia = next((g for g in grupo if g["propia"] and g["pendiente"]), None) or next((g for g in grupo if g["propia"]), None)
        g = dict(base)
        g["vive_en"] = list(dict.fromkeys(o for x in grupo for o in x["vive_en"]))
        g["pendiente"] = any(x["pendiente"] for x in grupo)
        g["fichas"] = [f for x in grupo for f in (x.get("fichas") or [])]
        g["rects"] = base["rects"] or next((x["rects"] for x in grupo if x["rects"]), [])
        if propia:
            g.update(propia=True, id=propia["id"], nota=propia["nota"] or base["nota"], intencion=propia["intencion"] or base["intencion"],
                     color=propia["color"] or base["color"], posicion=propia["posicion"] or base["posicion"])
        juntas.append(g)
    return juntas


def glosas(diario: Diario) -> list[dict]:
    """Las anotaciones del libro de todos los orígenes (de la base, solo lectura) más lo propio aún sin volcar. Cada una:
    {clave, propia, uid, id, texto, nota, intencion, color, hoja, pagina, capitulo, rects, posicion, vive_en, origen, pendiente}."""
    base, _c, _b = entorno.lectura_base()
    lb = diario.libro
    propias = {a["id"]: a for a in diario.anotaciones}
    salida, vistas = [], set()
    with base.lector() as c:
        filas = []
        if c is not None:
            if lb.calibre_id is not None:
                filas = c.execute("SELECT * FROM anotaciones WHERE calibre_id = ? AND borrada IS NULL", (int(lb.calibre_id),)).fetchall()
            else:
                filas = c.execute("SELECT * FROM anotaciones WHERE calibre_id IS NULL AND md5 = ? AND borrada IS NULL", (lb.md5,)).fetchall()
        for f in filas:
            d = base.anotacion_publica(c, f)
            vivas = [o for o in d["origenes"] if not o["ausente"]]
            mia = next((o["origen_id"] for o in d["origenes"] if o["origen"] == ORIGEN), None)
            if mia is not None and mia not in propias:
                continue                     # la quité aquí y el volcado aún no llegó: no se muestra
            propia = propias.get(mia) if mia else None
            if mia:
                vistas.add(mia)
            # lo propio cambiado aquí y aún sin volcar manda sobre lo que la base sabe; si no, manda la base (una nota
            # corregida en Yachay llega por la base)
            fuente = propia if (propia and _sin_volcar(propia, diario)) else d
            salida.append({"clave": d["uid"], "uid": d["uid"], "id": mia or "", "propia": propia is not None,
                           "texto": d["texto"], "nota": fuente.get("nota") or "",
                           "intencion": fuente.get("intencion") or "", "color": fuente.get("color") or "", "hoja": d.get("hoja"),
                           "pagina": d.get("pagina") or "", "capitulo": d.get("capitulo") or "", "rects": d["rects"],
                           "posicion": (propia or {}).get("posicion") or d.get("posicion") or {},
                           "vive_en": [o["origen"] for o in vivas],
                           "origen": (vivas[0]["origen"] if vivas else ""), "creada": d.get("creada") or "",
                           "pendiente": bool(propia and _sin_volcar(propia, diario)), "fichas": (propia or {}).get("fichas") or []})
    for a in diario.anotaciones:
        if a["id"] in vistas:
            continue
        salida.append({"clave": a["id"], "uid": "", "id": a["id"], "propia": True, "texto": a["texto"], "nota": a["nota"],
                       "intencion": a["intencion"], "color": a["color"], "hoja": a.get("hoja"), "pagina": a.get("pagina") or "",
                       "capitulo": a.get("capitulo") or "", "rects": a.get("rects") or [], "posicion": a.get("posicion") or {},
                       "vive_en": [ORIGEN], "origen": ORIGEN, "creada": a["creada"], "pendiente": True,
                       "fichas": a.get("fichas") or []})
    salida = _juntar_repetidas(salida)
    salida.sort(key=lambda g: (g["hoja"] if g["hoja"] is not None else 10 ** 6, (g["rects"][0][2] if g["rects"] else 0), g["creada"]))
    return salida
