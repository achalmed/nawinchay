"""nawinchay_app/motor_pdf.py — el PDF por QtPdf (el `QPdfDocument` del PySide6 del sistema): número de hojas, su tamaño
en puntos, la página impresa (`/PageLabels`), el texto de una selección y sus rectángulos, y volver a encontrar un pasaje
en su hoja (para dibujar lo que llegó de otro lector sin rectángulos).

Los rectángulos salen en la forma de la base de lectura: `[hoja, x, y, ancho, alto]` en fracciones de la hoja, con el
origen arriba a la izquierda y la hoja 1-based. QML pinta las hojas con `PdfPageImage` sobre el mismo documento; aquí
solo se calcula. Necesita una QGuiApplication viva (la ventana o el conftest de las pruebas).
"""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QPointF
from PySide6.QtPdf import QPdfDocument

ESPACIOS = re.compile(r"\s+")
GUION_CORTE = "￾"                       # lo que QtPdf pone donde una palabra se parte al final del renglón
FIN_RENGLON = re.compile(r"""[.?!:;»"')\]]\s*$""")   # así acaba un párrafo; si no, el renglón de abajo lo continúa


def _es_folio(renglon: str) -> bool:
    """¿El renglón es solo el número de la página (en cifras o en romanos)? Entonces no se lee ni se dice."""
    r = renglon.strip()
    return bool(r) and len(r) <= 12 and bool(re.fullmatch(r"[ivxlcdmIVXLCDM\d\s.\-–—]+", r)) and any(c.isalnum() for c in r)


def _sin_cifras(renglon: str) -> str:
    """El renglón sin cifras ni espacios: así «AMERICAN EDUCATOR | FALL 2013 13» y el de la hoja siguiente se ven
    iguales, que es como se reconoce un encabezado o un pie que corre por todo el documento."""
    return re.sub(r"[\d\s]+", "", renglon).strip().lower()


class ErrorPdf(RuntimeError):
    pass


def _normalizar_con_mapa(texto: str) -> tuple[str, list[int]]:
    """El texto con los espacios colapsados (y sin guiones de corte de línea) y, para cada carácter, su índice en el
    original: así un pasaje copiado de otro lector se encuentra aunque los saltos de línea no coincidan."""
    salida, mapa = [], []
    i, n = 0, len(texto)
    while i < n:
        ch = texto[i]
        if ch == GUION_CORTE:        # la marca de QtPdf para una palabra partida: se une, como el guion de abajo
            i += 1
            continue
        if ch == "-" and i + 1 < n and texto[i + 1] in "\r\n":          # palabra cortada al final de la línea
            i += 1
            while i < n and texto[i].isspace():
                i += 1
            continue
        if ch.isspace():
            if salida and salida[-1] != " ":
                salida.append(" ")
                mapa.append(i)
            i += 1
            continue
        salida.append(ch.lower())
        mapa.append(i)
        i += 1
    return "".join(salida), mapa


class Pdf:
    """Un PDF abierto con QtPdf."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        self.doc = QPdfDocument()
        error = self.doc.load(str(self.ruta))
        if error != QPdfDocument.Error.None_ or self.doc.pageCount() <= 0:
            raise ErrorPdf(f"no se pudo abrir el PDF ({getattr(error, 'name', error)}): {self.ruta.name}")
        self._textos: dict[int, str] = {}
        self._fluidas: dict[int, tuple[str, list[int]]] = {}
        self._correr: set[str] | None = None

    # ------------------------------------------------------------------------------------------- lo que se sabe del PDF
    @property
    def hojas(self) -> int:
        return self.doc.pageCount()

    def tamano(self, hoja: int) -> tuple[float, float]:
        s = self.doc.pagePointSize(hoja - 1)
        return float(s.width()), float(s.height())

    def etiqueta(self, hoja: int) -> str:
        """La página impresa de una hoja (`/PageLabels`); sin etiquetas, el número de la hoja."""
        try:
            e = self.doc.pageLabel(hoja - 1)
        except (AttributeError, RuntimeError):
            e = ""
        return e or str(hoja)

    def esquema(self) -> list[dict]:
        """El índice del PDF por títulos (sus marcadores, `/Outlines`): [{titulo, hoja, nivel}] en orden; [] si no tiene."""
        from PySide6.QtCore import QModelIndex
        from PySide6.QtPdf import QPdfBookmarkModel

        m = QPdfBookmarkModel()
        m.setDocument(self.doc)
        R = QPdfBookmarkModel.Role
        salida: list[dict] = []

        def recorrer(padre: QModelIndex, nivel: int) -> None:
            for i in range(m.rowCount(padre)):
                ix = m.index(i, 0, padre)
                titulo = " ".join(str(m.data(ix, int(R.Title)) or "").split())
                pagina = m.data(ix, int(R.Page))
                if titulo and isinstance(pagina, int) and 0 <= pagina < self.hojas:
                    salida.append({"titulo": titulo, "hoja": pagina + 1, "nivel": nivel})
                recorrer(ix, nivel + 1)

        recorrer(QModelIndex(), 1)
        return salida

    def tiene_etiquetas(self) -> bool:
        return any(self.etiqueta(h) != str(h) for h in range(1, min(self.hojas, 40) + 1))

    def titulo(self) -> str:
        try:
            return str(self.doc.metaData(QPdfDocument.MetaDataField.Title) or "")
        except (AttributeError, RuntimeError):
            return ""

    def texto(self, hoja: int) -> str:
        if hoja not in self._textos:
            self._textos[hoja] = self.doc.getAllText(hoja - 1).text()
        return self._textos[hoja]

    # --------------------------------------------- la hoja como texto corrido (decisiones §2.15: no se convierte nada)
    def fluida(self, hoja: int) -> tuple[str, list[int]]:
        """La hoja en texto que fluye y, para cada carácter, su índice en el texto crudo de la hoja.

        Un PDF no guarda párrafos: guarda renglones colocados por coordenadas, y `getAllText` devuelve un salto en cada
        renglón **visual**. Leído así, la voz se pararía en cada renglón. Aquí se unen los renglones que no cierran
        frase, se reparan las palabras partidas (el guion de corte es U+FFFE) y se quitan los encabezados y pies que se
        repiten hoja tras hoja.

        El mapa es lo que permite no convertir nada: una posición de este texto vuelve a su índice crudo y de ahí, con
        `seleccion_por_indice`, a sus rectángulos en la hoja. Así una glosa hecha leyendo el texto se ancla igual que
        una hecha sobre la hoja, y las dos se ven en las dos vistas."""
        if hoja in self._fluidas:
            return self._fluidas[hoja]
        crudo = self.texto(hoja)
        correr = self._corrernos()
        salida: list[str] = []
        mapa: list[int] = []
        n = len(crudo)
        # El encabezado, el pie y el folio viven en el primer y el último renglón de la hoja, y el primero no viene
        # precedido de un salto, así que no lo vería el bucle: se marcan aquí los tramos que no se leen.
        omitir: list[tuple[int, int]] = []
        corte = crudo.find("\n")
        primero = crudo[:corte if corte >= 0 else n]
        if primero.strip() and (_sin_cifras(primero) in correr or _es_folio(primero)):
            omitir.append((0, len(primero)))
        ultimo_i = crudo.rstrip().rfind("\n") + 1
        ultimo = crudo[ultimo_i:].strip()
        if ultimo_i > 0 and ultimo and (_sin_cifras(ultimo) in correr or _es_folio(ultimo)):
            omitir.append((ultimo_i, n))
        i = omitir[0][1] if omitir and omitir[0][0] == 0 else 0
        sangria = True
        while i < n:
            if any(a <= i < b for a, b in omitir):
                i = next(b for a, b in omitir if a <= i < b)
                continue
            c = crudo[i]
            if c == GUION_CORTE:                        # palabra partida al final del renglón: se une
                i += 1
                continue
            if c in "\r\n":
                j = i
                while j < n and crudo[j] in " \r\n":
                    j += 1
                corte = crudo.find("\n", j)
                renglon = crudo[j:corte if corte > 0 else n].strip()
                if renglon and _sin_cifras(renglon) in correr:    # un encabezado o un pie: ni se lee ni se dice
                    i = j + len(crudo[j:corte if corte > 0 else n])
                    sangria = True
                    continue
                cierra = bool(FIN_RENGLON.search("".join(salida[-2:]))) or not (j < n and crudo[j].islower())
                if salida and salida[-1] not in " \n":
                    salida.append("\n" if cierra else " ")
                    mapa.append(i)
                i = j
                sangria = True
                continue
            if sangria and c == " ":                    # la sangría del renglón no es texto
                i += 1
                continue
            sangria = False
            salida.append(c)
            mapa.append(i)
            i += 1
        while salida and salida[-1] in " \n":
            salida.pop()
            mapa.pop()
        self._fluidas[hoja] = ("".join(salida), mapa)
        return self._fluidas[hoja]

    def rango_crudo(self, hoja: int, inicio: int, fin: int) -> tuple[int, int]:
        """Un tramo del texto fluido, en índices del texto crudo de la hoja (lo que toma `seleccion_por_indice`)."""
        _t, mapa = self.fluida(hoja)
        if not mapa or inicio < 0 or inicio >= len(mapa) or fin <= inicio:
            return (-1, -1)
        return (mapa[inicio], mapa[min(fin, len(mapa)) - 1] + 1)

    def seleccion_fluida(self, hoja: int, inicio: int, fin: int) -> dict:
        """Una selección hecha sobre el texto corrido, con sus rectángulos en la hoja: lo que ancla una glosa."""
        a, b = self.rango_crudo(hoja, inicio, fin)
        return self._tramo(hoja, a, b) if a >= 0 else {"texto": "", "rects": [], "inicio": -1, "fin": -1}

    def tramo_fluido(self, hoja: int, inicio_crudo: int, fin_crudo: int) -> tuple[int, int]:
        """El camino de vuelta: un tramo del texto crudo, en posiciones del texto fluido (para pintar una glosa que se
        guardó sobre la hoja). (-1, -1) si ese tramo no quedó en el texto (un encabezado, por ejemplo)."""
        _t, mapa = self.fluida(hoja)
        dentro = [i for i, crudo in enumerate(mapa) if inicio_crudo <= crudo < fin_crudo]
        return (dentro[0], dentro[-1] + 1) if dentro else (-1, -1)

    def _corrernos(self) -> set[str]:
        """Los encabezados y pies que se repiten: el primer y el último renglón de cada hoja que salen en al menos un
        tercio de las hojas (comparados sin cifras, que cambian con el número de página). Se miran hasta 30 hojas."""
        if self._correr is None:
            from collections import Counter

            cuenta: Counter[str] = Counter()
            hojas = min(self.hojas, 30)
            for h in range(1, hojas + 1):
                renglones = [r.strip() for r in self.texto(h).replace("\r", "").split("\n") if r.strip()]
                for r in renglones[:1] + renglones[-1:]:
                    cuenta[_sin_cifras(r)] += 1
            minimo = max(2, hojas // 3)
            self._correr = {k for k, v in cuenta.items() if v >= minimo and len(k) >= 4}
        return self._correr

    # ------------------------------------------------------------------------------------------------- las selecciones
    def _rects(self, hoja: int, seleccion) -> list[list[float]]:
        ancho, alto = self.tamano(hoja)
        salida = []
        for poligono in seleccion.bounds():
            r = poligono.boundingRect()
            if r.width() <= 0 or r.height() <= 0:
                continue
            salida.append([hoja, round(r.x() / ancho, 5), round(r.y() / alto, 5), round(r.width() / ancho, 5), round(r.height() / alto, 5)])
        return salida

    def seleccion(self, hoja: int, x0: float, y0: float, x1: float, y1: float) -> dict:
        """El texto y los rectángulos entre dos puntos de una hoja (en puntos, origen arriba a la izquierda)."""
        s = self.doc.getSelection(hoja - 1, QPointF(x0, y0), QPointF(x1, y1))
        if not s.isValid() or not s.text().strip():
            return {"texto": "", "rects": [], "inicio": -1, "fin": -1}
        return {"texto": s.text(), "rects": self._rects(hoja, s), "inicio": s.startIndex(), "fin": s.endIndex()}

    def seleccion_por_indice(self, hoja: int, inicio: int, largo: int) -> dict:
        s = self.doc.getSelectionAtIndex(hoja - 1, inicio, largo)
        return {"texto": s.text(), "rects": self._rects(hoja, s), "inicio": inicio, "fin": inicio + largo}

    def indice_en(self, hoja: int, x: float, y: float) -> int:
        """El índice del carácter bajo un punto (en puntos de la hoja), o -1 si no cae sobre texto."""
        for d in (1.5, 4.0):
            sel = self.doc.getSelection(hoja - 1, QPointF(x - d, y), QPointF(x + d, y))
            if sel.isValid() and sel.text().strip():
                return sel.startIndex() + (len(sel.text()) - len(sel.text().lstrip()))
        return -1

    def _tramo(self, hoja: int, inicio: int, fin: int) -> dict:
        texto = self.texto(hoja)
        while inicio < fin and texto[inicio].isspace():
            inicio += 1
        while fin > inicio and texto[fin - 1].isspace():
            fin -= 1
        if fin <= inicio:
            return {"texto": "", "rects": [], "inicio": -1, "fin": -1}
        return self.seleccion_por_indice(hoja, inicio, fin - inicio)

    def palabra(self, hoja: int, x: float, y: float) -> dict:
        """La palabra bajo el punto (doble clic): letras, cifras y los guiones o apóstrofos de dentro."""
        i, texto = self.indice_en(hoja, x, y), self.texto(hoja)
        if i < 0 or i >= len(texto):
            return {"texto": "", "rects": [], "inicio": -1, "fin": -1}
        dentro = lambda c: c.isalnum() or c in "-'’\u00ad"            # noqa: E731
        a = i
        while a > 0 and dentro(texto[a - 1]):
            a -= 1
        b = i
        while b < len(texto) and dentro(texto[b]):
            b += 1
        return self._tramo(hoja, a, b)

    def parrafo(self, hoja: int, x: float, y: float) -> dict:
        """El párrafo bajo el punto (triple clic): hasta una línea que acaba en punto (o una línea en blanco)."""
        i, texto = self.indice_en(hoja, x, y), self.texto(hoja)
        if i < 0 or i >= len(texto):
            return {"texto": "", "rects": [], "inicio": -1, "fin": -1}
        cierre = ".?!:»”"
        a = i
        while a > 0:
            if texto[a - 1] == "\n":
                previo = texto[:a - 1].rstrip(" \t")
                if not previo or previo.endswith("\n") or previo[-1] in cierre:
                    break
            a -= 1
        b = i
        while b < len(texto):
            if texto[b] == "\n":
                linea = texto[:b].rstrip(" \t")
                if linea and linea[-1] in cierre:
                    break
                if texto[b + 1:b + 2] == "\n":
                    break
            b += 1
        return self._tramo(hoja, a, b)

    def todas(self, hoja: int, pasaje: str, limite: int = 50) -> list[dict]:
        """Cada aparición de `pasaje` en la hoja (sin mayúsculas, con los espacios colapsados): [{texto, rects, inicio, fin}]."""
        import re
        aguja, _ = _normalizar_con_mapa(pasaje.strip())
        if len(aguja) < 2:
            return []
        normal, mapa = _normalizar_con_mapa(self.texto(hoja))
        salida = []
        for m in re.finditer(re.escape(aguja), normal):
            i, f = mapa[m.start()], mapa[m.end() - 1] + 1
            salida.append(self.seleccion_por_indice(hoja, i, f - i))
            if len(salida) >= limite:
                break
        return salida

    def buscar(self, hoja: int, pasaje: str) -> dict | None:
        """Vuelve a encontrar un pasaje en su hoja (o None): con los espacios colapsados, sin distinguir mayúsculas."""
        aguja, _ = _normalizar_con_mapa(pasaje.strip())
        if len(aguja) < 3:
            return None
        texto = self.texto(hoja)
        normal, mapa = _normalizar_con_mapa(texto)
        i = normal.find(aguja)
        if i < 0:
            return None
        inicio, fin = mapa[i], mapa[i + len(aguja) - 1] + 1
        return self.seleccion_por_indice(hoja, inicio, fin - inicio)
