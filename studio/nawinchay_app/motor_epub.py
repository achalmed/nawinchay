"""nawinchay_app/motor_epub.py — el motor de flujo: un EPUB leído sin convertirlo a PDF, con la biblioteca estándar
(`zipfile` y `html.parser`), y cada capítulo pasado al HTML que entiende `QTextDocument` (el de un `TextEdit` de QML).

Por qué así: el texto se puede volver a fluir (fuente, tamaño, interlineado, ancho de columna) y cada posición del
`QTextDocument` se traduce al nodo del XHTML original. Al normalizar, cada nodo de texto va dentro de `<a name="nK">`
(un ancla sin destino: no cambia el aspecto ni agrega caracteres) y `Capitulo.nodos[K]` guarda su camino en la forma de
los xpointers de KOReader (`/body/DocFragment[n]/body/div/p[5]/text().38`). Así un resaltado hecho aquí podrá volver al
sidecar de KOReader (fase 4) y uno de KOReader se puede ubicar aquí.

Límite conocido: el desplazamiento dentro de un nodo se cuenta sobre el texto ya colapsado (los espacios seguidos del
XHTML cuentan uno); cada anotación guarda además el pasaje exacto con su prefijo y su sufijo (el selector por cita de la
W3C), que es lo que se usa para reubicarla si el desplazamiento no calza.
"""

from __future__ import annotations

import hashlib
import html
import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

VACIOS = {"br", "img", "hr", "meta", "link", "input", "col", "area", "base", "wbr", "source", "image"}
OMITIR = {"head", "script", "style", "title", "svg", "math", "nav"}
BLOQUES = {"p", "div", "section", "article", "aside", "header", "footer", "figure", "figcaption", "blockquote", "li", "ul", "ol",
           "dl", "dt", "dd", "table", "tr", "td", "th", "thead", "tbody", "tfoot", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "hr",
           "caption", "body"}
# lo que QTextDocument entiende y se conserva; lo demás se desenvuelve (sus hijos quedan) con su papel de bloque o línea
CONSERVAR = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "ul", "ol", "li", "em", "i", "strong", "b", "sup", "sub", "u",
             "s", "code", "pre", "table", "tr", "td", "th", "thead", "tbody", "tfoot", "caption", "dl", "dt", "dd", "br", "hr",
             "small", "big", "q", "cite", "var", "kbd", "samp", "tt"}
NS = {"c": "urn:oasis:names:tc:opendocument:xmlns:container", "opf": "http://www.idpf.org/2007/opf",
      "dc": "http://purl.org/dc/elements/1.1/", "ncx": "http://www.daisy.org/z3986/2005/ncx/"}


class ErrorEpub(RuntimeError):
    pass


# ---------------------------------------------------------------------------------------------------- el árbol del XHTML
@dataclass(eq=False)          # identidad, no campos: padre e hijos forman ciclos
class Nodo:
    nombre: str                       # "" para un nodo de texto
    attrs: dict = field(default_factory=dict)
    hijos: list = field(default_factory=list)
    texto: str = ""
    padre: "Nodo | None" = None


class _Arbol(HTMLParser):
    """Un árbol tolerante (el XHTML de los EPUB no siempre es XML bien formado: entidades de HTML, etiquetas sin cerrar)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = Nodo("#documento")
        self.actual = self.raiz

    def handle_starttag(self, tag, attrs):
        tag = tag.lower().split(":")[-1]
        n = Nodo(tag, dict(attrs), padre=self.actual)
        self.actual.hijos.append(n)
        if tag not in VACIOS:
            self.actual = n

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower().split(":")[-1]
        self.actual.hijos.append(Nodo(tag, dict(attrs), padre=self.actual))

    def handle_endtag(self, tag):
        tag = tag.lower().split(":")[-1]
        n = self.actual
        while n is not None and n.nombre != tag:
            n = n.padre
        if n is not None and n.padre is not None:
            self.actual = n.padre

    def handle_data(self, data):
        if data:
            self.actual.hijos.append(Nodo("", texto=data, padre=self.actual))


def arbol(xhtml: str) -> Nodo:
    p = _Arbol()
    p.feed(xhtml)
    p.close()
    return p.raiz


def _buscar(n: Nodo, nombre: str) -> Nodo | None:
    if n.nombre == nombre:
        return n
    for h in n.hijos:
        if h.nombre:
            r = _buscar(h, nombre)
            if r is not None:
                return r
    return None


def _paso(n: Nodo) -> str:
    """El paso de un nodo en el xpointer, como lo escribe crengine: el índice entre corchetes solo si hay más de un
    hermano del mismo tipo."""
    if n.padre is None:
        return n.nombre
    if n.nombre:
        iguales = [h for h in n.padre.hijos if h.nombre == n.nombre]
        base = n.nombre
    else:
        iguales = [h for h in n.padre.hijos if h.nombre == "" and h.texto.strip()]      # crengine no guarda los nodos de solo espacios
        base = "text()"
    return base if len(iguales) == 1 else f"{base}[{iguales.index(n) + 1}]"


def texto_plano(n: Nodo) -> str:
    if not n.nombre:
        return n.texto
    if n.nombre in OMITIR:
        return ""
    return "".join(texto_plano(h) for h in n.hijos)


# ------------------------------------------------------------------------------------------------------------ el libro
@dataclass
class Capitulo:
    indice: int                       # 1-based: el DocFragment de KOReader
    href: str
    titulo: str
    html: str                         # el HTML para QTextDocument
    nodos: list[str]                  # nodos[K]: el xpointer (sin desplazamiento) del texto del ancla nK
    caracteres: int = 0               # largo aproximado del texto (para el progreso del libro)


@dataclass
class LibroEpub:
    ruta: Path
    titulo: str
    autores: list[str]
    idioma: str
    capitulos: list[Capitulo]
    indice: list[dict]                # [{titulo, capitulo (1-based), nivel}]

    def capitulo(self, n: int) -> Capitulo:
        return self.capitulos[max(1, min(n, len(self.capitulos))) - 1]

    def total_caracteres(self) -> int:
        return sum(c.caracteres for c in self.capitulos) or 1

    def fraccion(self, capitulo: int, fraccion_capitulo: float) -> float:
        """El avance en el libro entero, pesado por el largo de cada capítulo."""
        antes = sum(c.caracteres for c in self.capitulos[: capitulo - 1])
        actual = self.capitulos[capitulo - 1].caracteres if 0 < capitulo <= len(self.capitulos) else 0
        return round(min(1.0, (antes + actual * max(0.0, min(1.0, fraccion_capitulo))) / self.total_caracteres()), 4)


def _leer_zip(z: zipfile.ZipFile, nombre: str) -> bytes:
    try:
        return z.read(nombre)
    except KeyError:
        raise ErrorEpub(f"el EPUB no trae {nombre}") from None


def _decodificar(datos: bytes) -> str:
    m = re.search(rb'encoding=["\']([A-Za-z0-9_-]+)', datos[:200])
    for cod in ([m.group(1).decode()] if m else []) + ["utf-8", "latin-1"]:
        try:
            return datos.decode(cod)
        except (LookupError, UnicodeDecodeError):
            continue
    return datos.decode("utf-8", "replace")


def _indice_ncx(z, ruta_ncx: str, por_href: dict[str, int]) -> list[dict]:
    raiz = ET.fromstring(_leer_zip(z, ruta_ncx))
    salida = []

    def recorrer(punto, nivel):
        etiqueta = punto.find("ncx:navLabel/ncx:text", NS)
        contenido = punto.find("ncx:content", NS)
        if contenido is not None:
            href = posixpath.normpath(posixpath.join(posixpath.dirname(ruta_ncx), contenido.get("src", ""))).split("#")[0]
            if href in por_href:
                salida.append({"titulo": (etiqueta.text or "").strip() if etiqueta is not None else "", "capitulo": por_href[href], "nivel": nivel})
        for hijo in punto.findall("ncx:navPoint", NS):
            recorrer(hijo, nivel + 1)

    mapa = raiz.find("ncx:navMap", NS)
    for p in (mapa.findall("ncx:navPoint", NS) if mapa is not None else []):
        recorrer(p, 1)
    return salida


def _indice_nav(z, ruta_nav: str, por_href: dict[str, int]) -> list[dict]:
    raiz = arbol(_decodificar(_leer_zip(z, ruta_nav)))
    nav = None

    def hallar(n):
        nonlocal nav
        if nav is None and n.nombre == "nav" and "toc" in (n.attrs.get("epub:type", "") + n.attrs.get("type", "")):
            nav = n
        for h in n.hijos:
            if h.nombre:
                hallar(h)
    hallar(raiz)
    salida = []

    def recorrer(n, nivel):
        for h in n.hijos:
            if h.nombre == "a" and h.attrs.get("href"):
                href = posixpath.normpath(posixpath.join(posixpath.dirname(ruta_nav), h.attrs["href"])).split("#")[0]
                if href in por_href:
                    salida.append({"titulo": " ".join(texto_plano(h).split()), "capitulo": por_href[href], "nivel": nivel})
            elif h.nombre in ("ol", "ul"):
                recorrer(h, nivel + 1)
            elif h.nombre:
                recorrer(h, nivel)
    if nav is not None:
        recorrer(nav, 0)
    return salida


def abrir(ruta: str | Path, imagenes: Path | None = None) -> LibroEpub:
    """Lee el EPUB entero: metadatos, el orden de lectura (spine), el índice y cada capítulo ya normalizado. Las imágenes
    se copian una vez a `imagenes` (la caché) para que QTextDocument las cargue por su ruta."""
    ruta = Path(ruta)
    try:
        z = zipfile.ZipFile(ruta)
    except (zipfile.BadZipFile, OSError) as e:
        raise ErrorEpub(f"no es un EPUB legible: {ruta.name} ({e})") from None
    with z:
        cont = ET.fromstring(_leer_zip(z, "META-INF/container.xml"))
        rf = cont.find(".//c:rootfile", NS)
        if rf is None:
            raise ErrorEpub("container.xml sin rootfile")
        ruta_opf = rf.get("full-path", "")
        opf = ET.fromstring(_leer_zip(z, ruta_opf))
        base_opf = posixpath.dirname(ruta_opf)
        meta = opf.find("opf:metadata", NS)
        titulo = (meta.findtext("dc:title", "", NS) if meta is not None else "").strip()
        autores = [a.text.strip() for a in (meta.findall("dc:creator", NS) if meta is not None else []) if a.text]
        idioma = (meta.findtext("dc:language", "", NS) if meta is not None else "").strip()
        manifiesto = {}
        nav_href = ""
        for it in opf.findall("opf:manifest/opf:item", NS):
            href = posixpath.normpath(posixpath.join(base_opf, it.get("href", "")))
            manifiesto[it.get("id")] = (href, it.get("media-type", ""))
            if "nav" in (it.get("properties") or "").split():
                nav_href = href
        spine = opf.find("opf:spine", NS)
        orden = [manifiesto[i.get("idref")][0] for i in (spine.findall("opf:itemref", NS) if spine is not None else [])
                 if i.get("idref") in manifiesto and i.get("linear", "yes") != "no"]
        if not orden:
            raise ErrorEpub("el EPUB no tiene orden de lectura (spine)")
        por_href = {h: n for n, h in enumerate(orden, start=1)}
        indice = []
        try:
            if nav_href:
                indice = _indice_nav(z, nav_href, por_href)
            elif spine is not None and spine.get("toc") in manifiesto:
                indice = _indice_ncx(z, manifiesto[spine.get("toc")][0], por_href)
        except (ErrorEpub, ET.ParseError):
            indice = []
        titulos = {}
        for e in indice:
            titulos.setdefault(e["capitulo"], e["titulo"])
        destino = None
        if imagenes is not None:
            destino = Path(imagenes) / hashlib.sha1(str(ruta.resolve()).encode()).hexdigest()[:16]
        capitulos = []
        anterior = ""
        for n, href in enumerate(orden, start=1):
            doc = arbol(_decodificar(_leer_zip(z, href)))
            html_cap, nodos, largo, primer_titulo = normalizar(doc, n, href, z, destino)
            # sin entrada propia en el índice ni título: la parte sigue a la anterior (un capítulo partido en archivos)
            nombre = titulos.get(n) or primer_titulo or (f"{anterior} (sigue)" if anterior else f"Sección {n}")
            anterior = titulos.get(n) or primer_titulo or anterior
            capitulos.append(Capitulo(n, href, nombre, html_cap, nodos, largo))
        if not indice:
            indice = [{"titulo": c.titulo, "capitulo": c.indice, "nivel": 1} for c in capitulos]
    return LibroEpub(ruta, titulo or ruta.stem, autores, idioma, capitulos, indice)


# ------------------------------------------------------------------------------------------------------------ normalizar
def normalizar(doc: Nodo, indice: int, href: str = "", z: zipfile.ZipFile | None = None, imagenes: Path | None = None):
    """El HTML de un capítulo para QTextDocument, la lista de xpointers de sus nodos de texto, su largo y su primer título."""
    cuerpo = _buscar(doc, "body") or doc
    nodos: list[str] = []
    partes: list[str] = []
    largo = 0
    primer_titulo = ""
    prefijo = f"/body/DocFragment[{indice}]"

    def camino(n: Nodo) -> str:
        pasos = []
        while n is not None and n is not cuerpo:
            pasos.append(_paso(n))
            n = n.padre
        return prefijo + "/body" + ("/" + "/".join(reversed(pasos)) if pasos else "")

    def imagen(n: Nodo) -> str:
        src = n.attrs.get("src") or n.attrs.get("xlink:href") or n.attrs.get("href") or ""
        if not src or z is None or imagenes is None:
            return ""
        dentro = posixpath.normpath(posixpath.join(posixpath.dirname(href), src))
        try:
            datos = z.read(dentro)
        except KeyError:
            return ""
        archivo = imagenes / dentro.replace("/", "_")
        if not archivo.exists():
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_bytes(datos)
        alt = html.escape(n.attrs.get("alt", ""), quote=True)
        return f'<img src="{html.escape(archivo.as_uri(), quote=True)}" alt="{alt}" />'

    def recorrer(n: Nodo):
        nonlocal largo, primer_titulo
        for h in n.hijos:
            if not h.nombre:
                if h.texto.strip():
                    k = len(nodos)
                    nodos.append(camino(h))
                    partes.append(f'<a name="n{k}">{html.escape(h.texto, quote=False)}</a>')
                    largo += len(h.texto.strip())
                elif h.texto:
                    partes.append(" ")
                continue
            if h.nombre in OMITIR:
                continue
            if h.nombre in ("img", "image"):
                partes.append(imagen(h))
                continue
            if h.nombre in ("h1", "h2", "h3") and not primer_titulo:
                primer_titulo = " ".join(texto_plano(h).split())
            if h.nombre in VACIOS:
                if h.nombre in ("br", "hr"):
                    partes.append(f"<{h.nombre} />")
                continue
            if h.nombre in CONSERVAR:
                attrs = ""
                if h.nombre == "table":                 # sin bordes, una tabla de datos no se lee en QTextDocument
                    attrs = ' border="1" cellspacing="0" cellpadding="6" style="border-collapse: collapse"'   # un filete, no el doble de HTML
                if h.nombre in ("td", "th") and h.attrs.get("colspan"):
                    attrs = f' colspan="{html.escape(h.attrs["colspan"], quote=True)}"'
                partes.append(f"<{h.nombre}{attrs}>")
                recorrer(h)
                partes.append(f"</{h.nombre}>")
            elif h.nombre in BLOQUES:
                partes.append("<div>")
                recorrer(h)
                partes.append("</div>")
            else:                                       # span, a, font…: se desenvuelve
                recorrer(h)

    recorrer(cuerpo)
    return "".join(partes), nodos, largo, primer_titulo


# ------------------------------------------------------------------------------------------- posiciones ⇄ xpointers
class Mapa:
    """Las posiciones de un capítulo en su QTextDocument y el nodo de texto que les corresponde. Se arma con el mismo HTML
    que muestra el TextEdit de QML (mismo motor de HTML de Qt: mismas posiciones)."""

    def __init__(self, capitulo: Capitulo):
        from PySide6.QtGui import QTextDocument

        self.capitulo = capitulo
        self.doc = QTextDocument()
        self.doc.setHtml(capitulo.html)
        self.tramos: list[tuple[int, int, int]] = []      # (posición, largo, K)
        # Qt pone el nombre del ancla solo en su primer carácter: cada nodo empieza donde está su ancla y llega hasta la
        # siguiente o hasta el fin de su bloque
        inicios: list[tuple[int, int, int]] = []           # (posición, K, fin del bloque)
        bloque = self.doc.begin()
        while bloque.isValid():
            fin_bloque = bloque.position() + bloque.length() - 1
            it = bloque.begin()
            while not it.atEnd():
                f = it.fragment()
                if f.isValid():
                    for nombre in f.charFormat().anchorNames():
                        if nombre.startswith("n") and nombre[1:].isdigit():
                            inicios.append((f.position(), int(nombre[1:]), fin_bloque))
                            break
                it += 1
            bloque = bloque.next()
        for i, (pos, k, fin_bloque) in enumerate(inicios):
            siguiente = inicios[i + 1][0] if i + 1 < len(inicios) else fin_bloque
            self.tramos.append((pos, max(1, min(siguiente, fin_bloque) - pos), k))
        self.texto = self.doc.toPlainText()

    def xpointer(self, posicion: int) -> str:
        """El xpointer de una posición: el nodo de texto que la contiene y el desplazamiento dentro de él."""
        previo = None
        for pos, largo, k in self.tramos:
            if pos <= posicion < pos + largo:
                desde = sum(l for p, l, kk in self.tramos if kk == k and p < pos)
                return f"{self.capitulo.nodos[k]}.{desde + posicion - pos}"
            if pos <= posicion:
                previo = (pos, largo, k)
        if previo is not None:
            pos, largo, k = previo
            return f"{self.capitulo.nodos[k]}.{largo}"
        return f"/body/DocFragment[{self.capitulo.indice}]/body.0"

    def xpointers(self, inicio: int, fin: int) -> tuple[str, str]:
        """`pos0` y `pos1` de un pasaje como los guarda KOReader: el comienzo y el fin EXCLUSIVO (el nodo del último
        carácter, con su desplazamiento más uno). Cotejado con resaltados reales de KOReader (decisiones §2.4)."""
        ultimo = self.xpointer(max(inicio, fin - 1))
        camino, _, n = ultimo.rpartition(".")
        return self.xpointer(inicio), f"{camino}.{int(n) + 1}"

    def posicion(self, xpointer: str) -> int | None:
        """La posición de un xpointer de este capítulo (la inversa de `xpointer`), o None."""
        m = re.match(r"^(.*)\.(\d+)$", xpointer or "")
        if not m:
            return None
        camino, desp = m.group(1), int(m.group(2))
        if camino not in self.capitulo.nodos:
            return None
        k = self.capitulo.nodos.index(camino)
        resto = desp
        for pos, largo, kk in self.tramos:
            if kk != k:
                continue
            if resto <= largo:
                return pos + resto
            resto -= largo
        return None

    def cita(self, inicio: int, fin: int, contexto: int = 32) -> dict:
        """El selector por cita (W3C TextQuoteSelector): el pasaje exacto, lo de antes y lo de después."""
        t = self.texto
        return {"exacto": t[inicio:fin], "prefijo": t[max(0, inicio - contexto):inicio], "sufijo": t[fin:fin + contexto]}

    def todas(self, pasaje: str, limite: int = 200) -> list[tuple[int, int]]:
        """Cada aparición de `pasaje` en el capítulo (sin mayúsculas, con los espacios colapsados), como (inicio, fin)."""
        from nawinchay_app.motor_pdf import _normalizar_con_mapa

        aguja, _ = _normalizar_con_mapa(pasaje.strip())
        if len(aguja) < 2:
            return []
        normal, mapa = _normalizar_con_mapa(self.texto)
        return [(mapa[m.start()], mapa[m.end() - 1] + 1) for m in re.finditer(re.escape(aguja), normal)][:limite]

    def buscar(self, pasaje: str, prefijo: str = "") -> tuple[int, int] | None:
        """Vuelve a encontrar un pasaje en el capítulo (con los espacios colapsados); con varias apariciones, la que mejor
        calza con el prefijo."""
        from nawinchay_app.motor_pdf import _normalizar_con_mapa

        aguja, _ = _normalizar_con_mapa(pasaje.strip())
        if len(aguja) < 3:
            return None
        normal, mapa = _normalizar_con_mapa(self.texto)
        candidatos = [m.start() for m in re.finditer(re.escape(aguja), normal)]
        if not candidatos:
            return None
        elegido = candidatos[0]
        if prefijo and len(candidatos) > 1:
            pre, _ = _normalizar_con_mapa(prefijo)
            elegido = max(candidatos, key=lambda i: _comun_al_final(normal[max(0, i - len(pre)):i], pre))
        return mapa[elegido], mapa[elegido + len(aguja) - 1] + 1


def _comun_al_final(a: str, b: str) -> int:
    n = 0
    while n < len(a) and n < len(b) and a[-1 - n] == b[-1 - n]:
        n += 1
    return n
