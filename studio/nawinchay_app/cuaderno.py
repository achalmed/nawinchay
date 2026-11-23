"""nawinchay_app/cuaderno.py — lo que vuelve de un cuaderno de Gemini Notebook (antes NotebookLM): leer lo pegado, ubicar
en el libro cada pasaje que cita y guardarlo en el diario, marcado como de la IA y por cotejar.

Objetivo (2026-11-22, Edison: «importamos los resultados de google notebook»; el PDF va «sí o sí» al cuaderno): que una
  respuesta del chat, una nota, una guía de estudio, un informe o las tarjetas de un cuaderno entren a Ñawinchay con el
  lugar de cada cita en el mismo PDF de Calibre que quien lee subió al cuaderno, para ir a él, glosarlo o ficharlo con las
  herramientas de siempre.
Método: lo pegado no trae el texto de las citas. Copiar del cuaderno deja solo sus números («…capital humano1,2» o «[1]»),
  la nota y la exportación a Docs tampoco lo conservan, y los números vuelven a empezar en cada respuesta. Por eso el
  pasaje se toma de lo que sí viaja: (1) el literal entre comillas angulares «…» que pide el prompt con destino
  «cuaderno» (`para_ia_externa.NOTA_CUADERNO` del repo de prompts), a veces seguido de su página («(p. 47)»); (2) el
  fragmento que dejan las extensiones que abren cada cita: en línea, `[1: "fragmento"]`, o al pie, «Fuentes:» con
  `[1] archivo.pdf: fragmento`; (3) un pasaje entre comillas rectas o tipográficas de ocho palabras o más. Cada pasaje se
  busca en el texto de cada hoja (o capítulo), con los espacios colapsados, sin guiones de corte y sin distinguir
  mayúsculas, como `Pdf.buscar`: si aparece tal cual es «exacto»; si no, se compara por tramos de cinco palabras y la
  hoja con más tramos en común (tres de cada cinco, al menos) lo da por «aproximado»; si no, «no hallado». Las tarjetas
  llegan como el CSV que descarga el cuaderno (frente y dorso) y el bloque `nawinchay:`, si vino, se lee con `mapa.separar`.
Fundamento: el control C3.3 del flujo de conocimiento (marcar el origen de lo que propone una IA y cotejarlo con la
  página); la Guía de Ñawinchay (decisiones §2.6: lo de la IA no entra solo a ningún lado).
Límite: no escribe en la base de lectura ni en Calibre ni en Zotero; guarda en el diario del libro
  (`diario.estudio["cuaderno"]`), aparte de las sesiones de la Guía (el mapa de Biblioteca Studio no lo lee todavía). Los
  números de cita sin pasaje se cuentan pero no se ubican. Un pasaje ubicado dice dónde está el texto, no que la
  afirmación de la IA sea cierta: eso lo coteja quien lee.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from datetime import datetime

HERRAMIENTA = "Gemini Notebook"
TIPOS = (("respuesta", "Respuesta del chat"), ("nota", "Nota del cuaderno"), ("guia", "Guía de estudio o informe"),
         ("tarjetas", "Tarjetas (CSV)"))
NOMBRE_TIPO = dict(TIPOS)
MIN_PALABRAS = 5                # un pasaje más corto que esto es un término, no una cita
MIN_RECTAS = 8                  # entre comillas rectas o tipográficas, solo si es largo (la obra también cita entre comillas)
TRAMO = 5                       # palabras por tramo al comparar un pasaje que no aparece tal cual
UMBRAL = 0.6                    # parte de los tramos que debe tener una hoja para dar el pasaje por aproximado
MAX_IMPORTACIONES = 200
MAX_PASAJE = 1200

_ANGULARES = re.compile(r"«([^«»]{8,%d})»" % MAX_PASAJE)
_RECTAS = re.compile(r"[\"“]([^\"“”\n]{30,%d})[\"”]" % MAX_PASAJE)
_EN_LINEA = re.compile(r"\[(\d{1,3})\s*:\s*[\"“«]([^\"”»]{8,%d})[\"”»]\s*\]" % MAX_PASAJE)
_PIE_TITULO = re.compile(r"^\s*(?:#+\s*)?\**\s*(?:fuentes|sources|quellen|referencias)\s*:?\s*\**\s*$", re.I)
_PIE_LINEA = re.compile(r"^\s*\[(\d{1,3})\]\s*(?:→\s*)?(?:(?P<archivo>[^:\n]*?\.(?:pdf|epub|md|txt|docx))\s*:?)?\s*(?P<frag>.*)$", re.I)
_NUMEROS = re.compile(r"\[(\d{1,3}(?:\s*[,–-]\s*\d{1,3})*)\]")
_PAGINA_DICHA = re.compile(r"^\s*[,;]?\s*\(?\s*(?:p\.|pág\.|página|pp\.)\s*~?\s*([0-9ivxlcdm]+)", re.I)


# ---------------------------------------------------------------------------------------------------- normalizar
def _sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


_PAREJOS = str.maketrans({"“": '"', "”": '"', "„": '"', "’": "'", "‘": "'", "–": "-", "—": "-"})


def normal_con_mapa(texto: str) -> tuple[str, list[int]]:
    """El texto como se compara y, para cada carácter, su índice en el original (para seleccionar lo hallado en la hoja):
    ligaduras deshechas (NFKC), sin el guion blando (QtPdf da el de corte de palabra como U+FFFE) ni el guion de corte de
    línea, comillas y guiones parejos, en minúsculas y con los espacios colapsados."""
    texto = texto or ""
    salida: list[str] = []
    mapa: list[int] = []
    i, n = 0, len(texto)
    while i < n:
        ch = texto[i]
        if ch in "\u00ad\ufffe":                                   # guion blando: la palabra sigue sin él
            i += 1
            while i < n and texto[i].isspace():
                i += 1
            continue
        if ch == "-" and salida and salida[-1].isalnum():          # «estu-\ndiar»: el guion de corte de línea
            j = i + 1
            while j < n and texto[j] in " \t":
                j += 1
            if j < n and texto[j] in "\r\n":
                while j < n and texto[j].isspace():
                    j += 1
                if j < n and texto[j].isalnum():
                    i = j
                    continue
        if ch.isspace():
            if salida and salida[-1] != " ":
                salida.append(" ")
                mapa.append(i)
            i += 1
            continue
        for c in unicodedata.normalize("NFKC", ch).translate(_PAREJOS).lower():
            salida.append(c)
            mapa.append(i)
        i += 1
    while salida and salida[-1] == " ":
        salida.pop()
        mapa.pop()
    return "".join(salida), mapa


def normal(texto: str) -> str:
    """El texto como se compara (`normal_con_mapa` sin el mapa)."""
    return normal_con_mapa(texto)[0]


def tramo(texto: str, pasaje: str) -> tuple[int, int] | None:
    """(inicio, fin) del pasaje en el texto de una hoja, en índices del original, para seleccionarlo; si el pasaje sigue en
    la hoja siguiente, el tramo que está en esta (al menos cinco palabras). None si no está."""
    hoja, mapa = normal_con_mapa(texto)
    ps = pasaje.split()
    for k in range(len(ps), min(MIN_PALABRAS, len(ps)) - 1, -1):
        aguja = normal(" ".join(ps[:k])).strip(" «»\"'.,;:")
        if len(aguja) < 3:
            break
        i = hoja.find(aguja)
        if i >= 0:
            return mapa[i], mapa[i + len(aguja) - 1] + 1
    return None


def palabras(texto: str) -> list[str]:
    """Las palabras de un texto, sin tildes ni signos: lo que queda de un pasaje aunque la IA cambie la puntuación."""
    return re.findall(r"\w+", _sin_tildes(normal(texto)))


def _tramos(ps: list[str], n: int = TRAMO) -> list[tuple[str, ...]]:
    if len(ps) < n:
        return [tuple(ps)] if ps else []
    return [tuple(ps[i:i + n]) for i in range(len(ps) - n + 1)]


# --------------------------------------------------------------------------------------------------------- leer
# Dónde termina una afirmación: un salto de línea, el fin de una oración (un punto seguido de mayúscula: «p. 16» y
# «e.g., …» no lo son), el «·» con que la IA separa las partes de una línea y la raya de una celda de tabla.
_FRONTERA = re.compile(r"\n|(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])|\s·\s|\|")
_PAGINA = re.compile(r"\(\s*(?:p\.|pág\.|pp\.)\s*[0-9ivxlcdm\-–]+\s*\)", re.I)
_ROTULO = re.compile(r"^(?:[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ]{2,}|Lo captado|Lo que falta|Lo entendido distinto|Función|Sentido del autor)"
                     r"(?:\s*\[[HI]\])?\s*:\s*")


def _limpia(t: str) -> str:
    t = re.sub(r"«[^«»]*»|“[^“”]*”", " ", t)                 # las citas (esta y las demás de la misma línea)
    t = _PAGINA.sub(" ", t)
    t = re.sub(r"\[\d{1,3}(?:\s*[,:–-][^\]]*)?\]", " ", t)
    t = re.sub(r"[*`]", "", t)
    t = re.sub(r"^\s*(?:[-•]|\d+\.)\s+", "", t.strip())
    t = " ".join(t.split()).strip(" :;,-—.·(")
    t = _ROTULO.sub("", t)
    t = re.sub(r"^\[[HI]\]\s*:?\s*", "", t)
    return re.sub(r"\(\s*[,;\s]*\)", "", t).strip(" :;,-—.")


def _contexto(texto: str, inicio: int, fin: int) -> str:
    """La afirmación que acompaña a un pasaje: el tramo de la línea donde está (la oración, la parte entre «·» o la celda de
    la tabla), sin las citas ni las páginas. Si el pasaje va en una lista entre paréntesis («señales: («…», «…»)»), lo de
    antes del paréntesis; si va solo en su celda, la celda anterior de la fila con algo que decir (cuaderno real,
    2026-11-22: la línea entera se repetía para cada cita)."""
    a = 0
    for m in _FRONTERA.finditer(texto, 0, inicio):
        a = m.end()
    pg = re.match(r"\s*\(?\s*(?:p\.|pág\.|pp\.)\s*[0-9ivxlcdm\-–]+\s*\)?", texto[fin:fin + 30], re.I)
    m = _FRONTERA.search(texto, fin + (pg.end() if pg else 0))
    b = m.start() if m else len(texto)
    abre = texto.rfind("(", a, inicio)
    lista = abre >= 0 and texto.find(")", abre, inicio) < 0
    if not lista:                                                # la frase que va justo antes de la cita (o de la anterior)
        previa = max(texto.rfind("»", a, inicio), texto.rfind("”", a, inicio))
        desde = a
        if previa >= 0:
            pg_previa = re.match(r"\s*\(?\s*(?:p\.|pág\.|pp\.)\s*[0-9ivxlcdm\-–]+\s*\)?", texto[previa + 1:previa + 31], re.I)
            desde = previa + 1 + (pg_previa.end() if pg_previa else 0)
        frase = re.sub(r"^(?:y|e|o|u)\s+", "", _limpia(texto[desde:inicio]))
        if len(frase.split()) >= 3:
            return frase[:400]
    if lista:                                                    # dentro de una lista entre paréntesis
        b = abre
        cierra = texto.rfind(")", a, abre)                         # una lista anterior en la misma línea: lo de entre las dos
        if cierra >= 0 and len(_limpia(texto[cierra + 1:abre]).split()) >= 2:
            a = cierra + 1
    linea = re.sub(r"^(?:y|e|o|u)\s+", "", _limpia(texto[a:b]))
    if len(linea.split()) < 3 and a > 0 and texto[a - 1] == "|":  # la cita sola en su celda: la celda anterior
        ini_fila = texto.rfind("\n", 0, inicio) + 1
        celdas = texto[ini_fila:a - 1].split("|")
        for celda in reversed(celdas):
            c = _limpia(celda)
            if len(c.split()) >= 3:
                return c[:400]
    return linea[:400]


def es_csv(texto: str) -> bool:
    """¿Lo pegado son las tarjetas descargadas del cuaderno (un CSV de dos o más columnas)?"""
    lineas = [l for l in (texto or "").strip().splitlines() if l.strip()]
    if len(lineas) < 2 or any(l.lstrip().startswith(("#", "- ", "* ")) for l in lineas[:3]):
        return False
    try:
        dialecto = csv.Sniffer().sniff("\n".join(lineas[:10]), delimiters=",;\t")
    except csv.Error:
        return False
    filas = list(csv.reader(io.StringIO("\n".join(lineas)), dialecto))
    con_dos = [f for f in filas if len([c for c in f if c.strip()]) >= 2]
    return len(con_dos) >= max(2, int(len(filas) * 0.8))


def tarjetas(texto: str) -> list[dict]:
    """Las tarjetas del CSV: {frente, dorso}; la fila de títulos (frente/dorso, front/back, pregunta/respuesta) se salta."""
    lineas = [l for l in (texto or "").strip().splitlines() if l.strip()]
    try:
        dialecto = csv.Sniffer().sniff("\n".join(lineas[:10]), delimiters=",;\t")
    except csv.Error:
        dialecto = csv.excel
    salida = []
    for f in csv.reader(io.StringIO("\n".join(lineas)), dialecto):
        celdas = [" ".join(c.split()) for c in f if c.strip()]
        if len(celdas) < 2:
            continue
        if not salida and _sin_tildes(celdas[0].lower()) in ("front", "frente", "pregunta", "question", "anverso", "term", "termino"):
            continue
        salida.append({"frente": celdas[0][:600], "dorso": " · ".join(celdas[1:])[:1200]})
    return salida


def _pie(texto: str) -> tuple[str, dict[int, dict]]:
    """Separa el pie de fuentes que dejan las extensiones («Fuentes:» y una línea por cita): (cuerpo, {n: {archivo, frag}})."""
    lineas = texto.split("\n")
    for i, l in enumerate(lineas):
        if _PIE_TITULO.match(l) or (re.match(r"^\s*[─—_-]{5,}\s*$", l) and i + 1 < len(lineas) and _PIE_TITULO.match(lineas[i + 1])):
            pie = {}
            for x in lineas[i + 1:]:
                m = _PIE_LINEA.match(x)
                if m:
                    pie[int(m.group(1))] = {"archivo": (m.group("archivo") or "").strip(),
                                            "frag": m.group("frag").strip().strip("\"“”«»").strip()}
            if pie:
                return "\n".join(lineas[:i]).rstrip(" \n─—_-"), pie
    return texto, {}


def leer(texto: str, tipo: str = "") -> dict:
    """Lo pegado de un cuaderno: {tipo, cuerpo, pasajes [{n, texto, contexto, como, pagina_dicha, archivo}], sin_pasaje,
    tarjetas, estructura, problema}. `tipo` vacío: CSV → tarjetas; lo demás, respuesta."""
    texto = (texto or "").replace("\r\n", "\n").strip()
    if not texto:
        raise ValueError("No hay nada que importar: pegue lo que copió del cuaderno.")
    if "<entrada>" in texto:
        raise ValueError("Eso es el prompt, no lo que devolvió el cuaderno: péguelo en el chat del cuaderno y traiga su respuesta.")
    if tipo == "tarjetas" or (not tipo and es_csv(texto)):
        ts = tarjetas(texto)
        if not ts:
            raise ValueError("No se reconocieron tarjetas: el CSV del cuaderno trae una tarjeta por fila (frente y dorso).")
        return {"tipo": "tarjetas", "cuerpo": "", "pasajes": [], "sin_pasaje": 0, "tarjetas": ts, "estructura": None, "problema": ""}
    from nawinchay_app.mapa import separar
    cuerpo, estructura, problema = separar(texto)
    cuerpo, pie = _pie(cuerpo)
    pasajes, vistos = [], set()

    def sumar(n, frag, contexto, como, pagina="", archivo=""):
        frag = " ".join((frag or "").split()).strip(" .,;:")
        if len(palabras(frag)) < MIN_PALABRAS:
            return False
        llave = " ".join(palabras(frag))
        if llave in vistos:
            return True
        vistos.add(llave)
        pasajes.append({"n": n, "texto": frag, "contexto": contexto, "como": como, "pagina_dicha": pagina, "archivo": archivo})
        return True

    usados = set()
    for m in _EN_LINEA.finditer(cuerpo):
        if sumar(int(m.group(1)), m.group(2), _contexto(cuerpo, m.start(), m.end()), "extension"):
            usados.add(int(m.group(1)))
    for m in _ANGULARES.finditer(cuerpo):
        pg = _PAGINA_DICHA.match(cuerpo[m.end():m.end() + 24])
        sumar(None, m.group(1), _contexto(cuerpo, m.start(), m.end()), "comillas", pg.group(1) if pg else "")
    for m in _RECTAS.finditer(cuerpo):
        if len(palabras(m.group(1))) >= MIN_RECTAS:
            pg = _PAGINA_DICHA.match(cuerpo[m.end():m.end() + 24])
            sumar(None, m.group(1), _contexto(cuerpo, m.start(), m.end()), "comillas", pg.group(1) if pg else "")
    for n, p in pie.items():
        k = next((mm for mm in re.finditer(r"\[%d\]" % n, cuerpo)), None)
        contexto = _contexto(cuerpo, k.start(), k.end()) if k else ""
        if sumar(n, p["frag"], contexto, "extension", archivo=p["archivo"]):
            usados.add(n)
    citados = set()
    for m in _NUMEROS.finditer(_EN_LINEA.sub("", cuerpo)):
        for parte in re.split(r"\s*,\s*", m.group(1)):
            if re.fullmatch(r"\d+\s*[–-]\s*\d+", parte):
                a, b = (int(x) for x in re.split(r"\s*[–-]\s*", parte))
                citados.update(range(a, min(b, a + 50) + 1))
            elif parte.strip().isdigit():
                citados.add(int(parte))
    sin_pasaje = len((citados | set(pie)) - usados)
    return {"tipo": tipo or "respuesta", "cuerpo": cuerpo.strip(), "pasajes": pasajes, "sin_pasaje": sin_pasaje,
            "tarjetas": [], "estructura": estructura, "problema": problema or ""}


# ------------------------------------------------------------------------------------------------------- ubicar
def ubicar(pasajes: list[dict], partes: list[tuple[int, str, str]]) -> list[dict]:
    """Cada pasaje con su lugar en el libro. `partes`: [(posición, lugar, texto)], una por hoja del PDF (o capítulo del
    EPUB). Agrega {posicion, lugar, estado (exacto, aproximado, no_hallado), confianza, ancla, discrepa}: `ancla` es el
    tramo del pasaje que sí está tal cual en esa parte (para seleccionarlo); `discrepa`, si la página impresa que dijo la IA
    no es la que se halló (solo si el libro trae páginas impresas: con «hoja N» no hay con qué comparar)."""
    normales = [(pos, lugar, normal(t)) for pos, lugar, t in partes]
    tramos_de = [set(_tramos(palabras(t))) for _p, _l, t in partes]
    salida = []
    for p in pasajes:
        aguja = normal(p["texto"])
        r = dict(p, posicion=0, lugar="", estado="no_hallado", confianza=0.0, ancla="", discrepa=False)
        hallado = next(((pos, lugar) for pos, lugar, t in normales if aguja and aguja in t), None)
        if hallado is None:                       # un pasaje que cruza de una hoja a la siguiente
            for k in range(len(normales) - 1):
                if aguja and aguja in normales[k][2] + " " + normales[k + 1][2][:len(aguja) + 40]:
                    hallado = normales[k][:2]
                    break
        if hallado:
            r.update(posicion=hallado[0], lugar=hallado[1], estado="exacto", confianza=1.0, ancla=p["texto"])
        else:
            mios = _tramos(palabras(p["texto"]))
            mejor, puntos = -1, 0.0
            for k, ts in enumerate(tramos_de):
                if mios:
                    s = sum(1 for t in mios if t in ts) / len(mios)
                    if s > puntos:
                        mejor, puntos = k, s
            if mejor >= 0 and puntos >= UMBRAL:
                r.update(posicion=normales[mejor][0], lugar=normales[mejor][1], estado="aproximado", confianza=round(puntos, 2),
                         ancla=_ancla(p["texto"], tramos_de[mejor]))
        # solo se compara con la página impresa: un PDF sin páginas impresas se rotula «hoja N», y la hoja no es la página
        # que ve la IA (probado el 2026-11-22: el aviso saltaba en todos los pasajes)
        if r["estado"] != "no_hallado" and p.get("pagina_dicha") and r["lugar"].lower().startswith(("p.", "pp.")):
            dicha = p["pagina_dicha"].lower()
            r["discrepa"] = not re.search(r"\b%s\b" % re.escape(dicha), r["lugar"].lower())
        salida.append(r)
    return salida


def _ancla(texto: str, tramos: set) -> str:
    """El tramo más largo del pasaje cuyas palabras seguidas están todas en la parte: lo que se puede seleccionar."""
    ps = texto.split()
    llaves = [palabras(w) for w in ps]
    mejor, actual, inicio_mejor, inicio = 0, 0, 0, 0
    for i in range(len(ps) - TRAMO + 1):
        tramo = tuple(w for ll in llaves[i:i + TRAMO] for w in ll)[:TRAMO]
        if len(tramo) == TRAMO and tramo in tramos:
            if actual == 0:
                inicio = i
            actual += 1
            if actual > mejor:
                mejor, inicio_mejor = actual, inicio
        else:
            actual = 0
    if not mejor:
        return ""
    return " ".join(ps[inicio_mejor:inicio_mejor + mejor + TRAMO - 1]).strip(" «»\"“”.,;:")


def resumen(imp: dict) -> str:
    """«3 pasajes ubicados · 1 sin ubicar · 2 citas sin pasaje» o «12 tarjetas»."""
    if imp.get("tipo") == "tarjetas":
        n = len(imp.get("tarjetas") or [])
        return f"{n} tarjeta" + ("" if n == 1 else "s")
    ps = imp.get("pasajes") or []
    ubicados = sum(1 for p in ps if p.get("estado") != "no_hallado")
    partes = [f"{ubicados} pasaje{'' if ubicados == 1 else 's'} ubicado{'' if ubicados == 1 else 's'}"]
    if len(ps) - ubicados:
        partes.append(f"{len(ps) - ubicados} sin ubicar")
    if imp.get("sin_pasaje"):
        n = imp["sin_pasaje"]
        partes.append(f"{n} cita{'' if n == 1 else 's'} sin pasaje")
    return " · ".join(partes)


# ------------------------------------------------------------------------------------------------- el diario
def ahora() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _origen() -> dict:
    """El bloque `origen` de lo importado (C3.3), en la forma única de `core`: {autor: llm, herramienta, fecha, verificacion}."""
    from nawinchay_app import entorno
    return entorno.origen_llm(HERRAMIENTA)


class Importaciones:
    """Lo importado de los cuadernos para un libro, en su diario (`diario.estudio["cuaderno"]["importaciones"]`)."""

    def __init__(self, diario):
        self.diario = diario
        diario.estudio.setdefault("cuaderno", {}).setdefault("importaciones", [])

    @property
    def lista(self) -> list[dict]:
        return list(self.diario.estudio["cuaderno"]["importaciones"])

    def guardar(self, leido: dict, ubicados: list[dict] | None = None, titulo: str = "", lugar: str = "") -> dict:
        """Una importación: lo leído (`leer`) con sus pasajes ya ubicados, marcada como de la IA y por cotejar."""
        tipo = leido.get("tipo") or "respuesta"
        if tipo not in NOMBRE_TIPO:
            raise ValueError(f"tipo desconocido: {tipo}")
        lista = self.diario.estudio["cuaderno"]["importaciones"]
        imp = {"id": f"c{len(lista) + 1}-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:17]}", "fecha": ahora(), "tipo": tipo,
               "titulo": " ".join((titulo or "").split())[:120] or NOMBRE_TIPO[tipo], "lugar": lugar,
               "cuerpo": leido.get("cuerpo", ""), "pasajes": ubicados if ubicados is not None else leido.get("pasajes", []),
               "sin_pasaje": int(leido.get("sin_pasaje") or 0), "tarjetas": leido.get("tarjetas") or [],
               "origen": _origen()}
        if leido.get("estructura"):
            imp["estructura"] = leido["estructura"]
        lista.append(imp)
        del lista[:-MAX_IMPORTACIONES]
        self.diario.guardar()
        return imp

    def buscar(self, id_: str) -> dict | None:
        return next((i for i in self.diario.estudio["cuaderno"]["importaciones"] if i["id"] == id_), None)

    def quitar(self, id_: str) -> bool:
        lista = self.diario.estudio["cuaderno"]["importaciones"]
        antes = len(lista)
        lista[:] = [i for i in lista if i["id"] != id_]
        if len(lista) != antes:
            self.diario.guardar()
            return True
        return False
