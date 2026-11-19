"""controladores/lector.py — el libro abierto: leerlo (PDF por hojas, EPUB por capítulos), seleccionar, anotar con una
de las cinco intenciones, ver las glosas de todos los lectores y llevar lo propio a la base de lectura.

QML pide y pinta; aquí se calcula. Una selección en el PDF llega como dos puntos de una hoja (en puntos) y se vuelve
texto y rectángulos con QtPdf; en el EPUB, como dos posiciones del `QTextDocument` del capítulo, que el `Mapa` vuelve
xpointers y un selector por cita. Anotar escribe al instante en el diario del libro; el volcado a la base (simulado
antes, con el respaldo de la puerta) corre solo unos segundos después del último cambio y al cerrar el libro, o a pedido.
"""

from __future__ import annotations

import re
from pathlib import Path

from gui_comun.qt import Property, QObject, QSettings, QTimer, QUrl, Signal, Slot

from nawinchay_app import anotaciones as an
from nawinchay_app import entorno, motor_epub, motor_markdown, motor_pdf
from nawinchay_app.controladores import biblioteca as bib

ESPERA_VOLCADO_MS = 15000


class Lector(QObject):
    cambiado = Signal()              # se abrió o se cerró un libro
    posicionCambiada = Signal()
    capituloCambiado = Signal()
    glosasCambiadas = Signal()
    seleccionCambiada = Signal()
    baseCambiada = Signal()
    ajustesCambiados = Signal()
    irA = Signal(int, float)         # hoja (PDF) o capítulo (EPUB), y la fracción vertical a la que ir
    aviso = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._libro: an.Libro | None = None
        self._diario: an.Diario | None = None
        self._pdf: motor_pdf.Pdf | None = None
        self._epub: motor_epub.LibroEpub | None = None
        self._mapa: motor_epub.Mapa | None = None
        self._hoja = 1
        self._capitulo = 1
        self._fraccion_cap = 0.0
        self._glosas: list[dict] = []
        self._rects_calculados: dict[str, list] = {}
        self._rangos: dict[str, tuple[int, int]] = {}
        self._mapas: dict[int, motor_epub.Mapa] = {}
        self._capitulos_hallados: dict[str, int | None] = {}
        self._sel: dict | None = None
        self._revision = 0
        self._estado_base = ""
        self._otros: list[dict] = []
        self._solo_hoja = False
        self._volcar_auto = True
        self._ajustes = QSettings()
        self._tamano = float(self._ajustes.value("lectura/tamano", 13) or 13)
        self._columna = int(self._ajustes.value("lectura/columna", 38) or 38)
        self._volcar_auto = str(self._ajustes.value("lectura/volcarSolo", "true")).lower() != "false"
        self._temporizador = QTimer(self)
        self._temporizador.setSingleShot(True)
        self._temporizador.setInterval(ESPERA_VOLCADO_MS)
        self._temporizador.timeout.connect(lambda: self.volcar(True))

    # ------------------------------------------------------------------------------------------------ propiedades
    @Property(bool, notify=cambiado)
    def abierto(self):
        return self._libro is not None

    @Property(str, notify=cambiado)
    def formato(self):
        return self._libro.formato if self._libro else ""

    @Property(str, notify=cambiado)
    def titulo(self):
        return self._libro.titulo if self._libro else ""

    @Property(str, notify=cambiado)
    def autores(self):
        return self._libro.autores if self._libro else ""

    @Property(str, notify=cambiado)
    def ruta(self):
        return str(self._libro.ruta) if self._libro else ""

    @Property(QUrl, notify=cambiado)
    def rutaUrl(self):
        return QUrl.fromLocalFile(str(self._libro.ruta)) if self._libro else QUrl()

    @Property(str, notify=cambiado)
    def claveLibro(self):
        if not self._libro:
            return ""
        return f"Calibre {self._libro.calibre_id}" if self._libro.calibre_id is not None else "fuera de Calibre"

    @Property(int, notify=cambiado)
    def hojas(self):
        return self._pdf.hojas if self._pdf else 0

    @Property(int, notify=posicionCambiada)
    def hoja(self):
        return self._hoja

    @Property(str, notify=posicionCambiada)
    def etiqueta(self):
        return self._pdf.etiqueta(self._hoja) if self._pdf else ""

    @Property(str, notify=posicionCambiada)
    def lugar(self):
        """Dónde se está, como se citaría: «p. 47 (hoja 59 de 412)» o «cap. 2 de 3 · 40 %»."""
        if self._pdf:
            e = self._pdf.etiqueta(self._hoja)
            return f"p. {e} · hoja {self._hoja} de {self._pdf.hojas}" if e != str(self._hoja) else f"Hoja {self._hoja} de {self._pdf.hojas}"
        if self._epub and self.formato == "md":
            return f"{int(round(self.fraccion * 100))} % del archivo"
        if self._epub:
            return f"Cap. {self._capitulo} de {len(self._epub.capitulos)} · {int(round(self.fraccion * 100))} %"
        return ""

    @Property("QVariantList", notify=cambiado)
    def indice(self):
        if self._epub:
            return [dict(e) for e in self._epub.indice]
        if self._pdf:
            return [{"titulo": f"p. {self._pdf.etiqueta(h)}" if self._pdf.etiqueta(h) != str(h) else f"Hoja {h}", "capitulo": h, "nivel": 1}
                    for h in range(1, self._pdf.hojas + 1)]
        return []

    @Property(int, notify=capituloCambiado)
    def capitulo(self):
        return self._capitulo

    @Property(int, notify=cambiado)
    def capitulos(self):
        return len(self._epub.capitulos) if self._epub else 0

    @Property(str, notify=capituloCambiado)
    def tituloCapitulo(self):
        return self._epub.capitulo(self._capitulo).titulo if self._epub else ""

    @Property(str, notify=capituloCambiado)
    def htmlCapitulo(self):
        return self._epub.capitulo(self._capitulo).html if self._epub else ""

    @Property(float, notify=posicionCambiada)
    def fraccion(self):
        if self._pdf:
            return round(self._hoja / max(1, self._pdf.hojas), 4)
        if self._epub:
            return self._epub.fraccion(self._capitulo, self._fraccion_cap)
        return 0.0

    @Property(int, notify=glosasCambiadas)
    def revision(self):
        return self._revision

    @Property("QVariantList", notify=glosasCambiadas)
    def glosas(self):
        return self._visibles()

    @Property(int, notify=glosasCambiadas)
    def totalGlosas(self):
        return len(self._glosas)

    @Property(bool, notify=glosasCambiadas)
    def soloHoja(self):
        return self._solo_hoja

    @Property("QVariantList", constant=True)
    def intenciones(self):
        return [{"clave": k, "texto": t, "color": c, "atajo": f"Alt+{i}"} for i, (k, t, c) in enumerate(an.INTENCIONES, start=1)]

    @Property("QVariantList", notify=glosasCambiadas)
    def marcas(self):
        """Las marcas de la cinta: dónde cae cada glosa en el libro entero (0–1) y su color."""
        salida = []
        for g in self._glosas:
            f = self._fraccion_de(g)
            if f is not None:
                salida.append({"fraccion": f, "color": g["color"] or an.COLOR.get(g["intencion"], ""), "clave": g["clave"]})
        return salida

    @Property("QVariantList", notify=baseCambiada)
    def otrosLectores(self):
        return self._otros

    @Property(str, notify=seleccionCambiada)
    def seleccionTexto(self):
        return self._sel["texto"] if self._sel else ""

    @Property("QVariantList", notify=seleccionCambiada)
    def seleccionRects(self):
        return self._sel.get("rects", []) if self._sel else []

    @Property(int, notify=seleccionCambiada)
    def seleccionHoja(self):
        return int(self._sel.get("hoja") or 0) if self._sel else 0

    @Property(bool, notify=seleccionCambiada)
    def haySeleccion(self):
        return bool(self._sel and self._sel.get("texto", "").strip())

    @Property(bool, notify=baseCambiada)
    def pendiente(self):
        return bool(self._diario and self._diario.pendiente)

    @Property(str, notify=baseCambiada)
    def estadoBase(self):
        return self._estado_base

    @Property(float, notify=ajustesCambiados)
    def tamanoLetra(self):
        return self._tamano

    @Property(int, notify=ajustesCambiados)
    def columna(self):
        return self._columna

    @Property(bool, notify=ajustesCambiados)
    def volcarSolo(self):
        return self._volcar_auto

    # ---------------------------------------------------------------------------------------------------- abrir
    @Slot(str, result=bool)
    def abrir(self, ruta: str) -> bool:
        ruta_p = Path(str(ruta).removeprefix("file://"))
        if ruta_p.suffix.lower() not in bib.FORMATOS:
            self.aviso.emit(f"Ñawinchay lee PDF, EPUB y Markdown; {ruta_p.suffix or 'ese archivo'} todavía no.", "aviso")
            return False
        if not ruta_p.is_file():
            self.aviso.emit(f"No existe {ruta_p.name}.", "aviso")
            return False
        if self._libro is not None:
            self.cerrar()
        try:
            if ruta_p.suffix.lower() == ".pdf":
                self._pdf = motor_pdf.Pdf(ruta_p)
                titulo, autores = self._pdf.titulo(), ""
            elif ruta_p.suffix.lower() in motor_markdown.EXTENSIONES:
                self._epub = motor_markdown.abrir(ruta_p)
                titulo, autores = self._epub.titulo, ""
            else:
                self._epub = motor_epub.abrir(ruta_p, _cache_imagenes())
                titulo, autores = self._epub.titulo, ", ".join(self._epub.autores)
            self._libro = an.identificar(ruta_p, titulo, autores)
            self._diario = an.Diario.abrir(self._libro)
        except (motor_pdf.ErrorPdf, motor_epub.ErrorEpub, entorno.SinBaseDeLectura) as e:
            self._pdf = self._epub = self._libro = self._diario = None
            self.aviso.emit(str(e), "error")
            return False
        p = self._diario.progreso
        self._hoja, self._capitulo, self._fraccion_cap = 1, 1, 0.0
        if self._pdf and p.get("hoja"):
            self._hoja = max(1, min(int(p["hoja"]), self._pdf.hojas))
        elif self._epub and p.get("capitulo"):
            self._capitulo = max(1, min(int(p["capitulo"]), len(self._epub.capitulos)))
            self._fraccion_cap = float(p.get("fraccion_capitulo") or 0)
        self._mapas.clear()
        self._capitulos_hallados.clear()
        self._mapa = self._mapa_de(self._capitulo) if self._epub else None
        self._sel = None
        self._releer_base()
        bib.apuntar_reciente(str(ruta_p), self._libro.titulo, self._libro.autores, self._libro.formato, self.fraccion)
        self.cambiado.emit()
        self.capituloCambiado.emit()
        self.posicionCambiada.emit()
        self.seleccionCambiada.emit()
        self.irA.emit(self._hoja if self._pdf else self._capitulo, self._fraccion_cap)
        return True

    @Slot()
    def cerrar(self) -> None:
        if self._libro is None:
            return
        self._temporizador.stop()
        self._avanzar()
        if self._diario.pendiente:
            self.volcar(True)
        bib.apuntar_reciente(str(self._libro.ruta), self._libro.titulo, self._libro.autores, self._libro.formato, self.fraccion)
        self._libro = self._diario = self._pdf = self._epub = self._mapa = None
        self._glosas, self._sel, self._otros = [], None, []
        self._rects_calculados.clear()
        self._rangos.clear()
        self._estado_base = ""
        self.cambiado.emit()
        self.glosasCambiadas.emit()
        self.seleccionCambiada.emit()
        self.baseCambiada.emit()

    # ------------------------------------------------------------------------------------------------- moverse
    @Slot(int)
    def fijarHoja(self, hoja: int) -> None:
        """La hoja que se está viendo (la informa la vista al desplazarse)."""
        if not self._pdf or hoja == self._hoja or not 1 <= hoja <= self._pdf.hojas:
            return
        self._hoja = hoja
        self._avanzar()
        self.posicionCambiada.emit()
        if self._solo_hoja:
            self.glosasCambiadas.emit()

    @Slot(int)
    def irAHoja(self, hoja: int) -> None:
        if self._pdf:
            self.fijarHoja(max(1, min(hoja, self._pdf.hojas)))
            self.irA.emit(self._hoja, 0.0)

    @Slot(int)
    def irACapitulo(self, n: int) -> None:
        if self._pdf:
            self.irAHoja(n)
            return
        if not self._epub or not 1 <= n <= len(self._epub.capitulos):
            return
        if n != self._capitulo:
            self._capitulo, self._fraccion_cap = n, 0.0
            self._mapa = self._mapa_de(n)
            self._rangos.clear()
            self._sel = None
            self.capituloCambiado.emit()
            self.seleccionCambiada.emit()
            self._avanzar()
            self.posicionCambiada.emit()
            self.glosasCambiadas.emit()
        self.irA.emit(n, 0.0)

    @Slot(int)
    def irAEntrada(self, i: int) -> None:
        """Una entrada del índice: el capítulo (EPUB), la hoja (PDF) o, en un Markdown, su título dentro del texto."""
        entradas = self.indice
        if not 0 <= i < len(entradas):
            return
        e = entradas[i]
        if e.get("buscar") and self._mapa is not None:
            r = self._mapa.buscar(e["buscar"])
            if r:
                self.irA.emit(self._capitulo, r[0] / max(1, len(self._mapa.texto)))
                return
        self.irACapitulo(int(e["capitulo"]))

    @Slot(int)
    def paso(self, delta: int) -> None:
        """Hoja o capítulo siguiente (1) o anterior (-1)."""
        if self._pdf:
            self.irAHoja(self._hoja + delta)
        elif self._epub:
            self.irACapitulo(self._capitulo + delta)

    @Slot(float)
    def irAFraccion(self, f: float) -> None:
        """Un clic en la cinta: la hoja (PDF) o el capítulo (EPUB) que cae en esa fracción del libro."""
        f = max(0.0, min(1.0, float(f)))
        if self._pdf:
            self.irAHoja(max(1, int(round(f * self._pdf.hojas + 0.5))))
        elif self._epub:
            acumulado, total = 0, self._epub.total_caracteres()
            for c in self._epub.capitulos:
                if (acumulado + c.caracteres) / total >= f:
                    self.irACapitulo(c.indice)
                    return
                acumulado += c.caracteres
            self.irACapitulo(len(self._epub.capitulos))

    @Slot(result=str)
    def pasajeConPagina(self) -> str:
        """La selección como se cita en una ficha: «pasaje» (p. 47), o con el capítulo en un EPUB."""
        if not self.haySeleccion:
            return ""
        texto = " ".join(self._sel["texto"].split())
        if self._pdf:
            return f"«{texto}» (p. {self._pdf.etiqueta(int(self._sel['hoja']))})"
        return f"«{texto}» ({self.tituloCapitulo})"

    @Slot(float)
    def fijarFraccionCapitulo(self, f: float) -> None:
        if not self._epub:
            return
        f = max(0.0, min(1.0, float(f)))
        if abs(f - self._fraccion_cap) < 0.01:
            return
        self._fraccion_cap = f
        self._avanzar()
        self.posicionCambiada.emit()

    def _avanzar(self) -> None:
        if not self._diario:
            return
        if self._pdf:
            self._diario.avanzar(hoja=self._hoja, hojas=self._pdf.hojas, fraccion=self.fraccion)
        else:
            self._diario.avanzar(hoja=None, hojas=None, fraccion=self.fraccion)
            self._diario.progreso.update(capitulo=self._capitulo, fraccion_capitulo=round(self._fraccion_cap, 4))
        self._diario.guardar()
        self._programar()

    # ---------------------------------------------------------------------------------------------- seleccionar
    @Slot(int, float, float, float, float, result=str)
    def seleccionarPdf(self, hoja: int, x0: float, y0: float, x1: float, y1: float) -> str:
        if not self._pdf:
            return ""
        s = self._pdf.seleccion(hoja, x0, y0, x1, y1)
        self._sel = dict(s, hoja=hoja) if s["texto"].strip() else None
        self.seleccionCambiada.emit()
        return self.seleccionTexto

    @Slot(int, int, result=str)
    def seleccionarFlujo(self, inicio: int, fin: int) -> str:
        if not self._mapa or fin <= inicio:
            self._sel = None
            self.seleccionCambiada.emit()
            return ""
        texto = self._mapa.texto[inicio:fin]
        self._sel = {"texto": texto, "inicio": inicio, "fin": fin, "rects": []} if texto.strip() else None
        self.seleccionCambiada.emit()
        return self.seleccionTexto

    @Slot()
    def limpiarSeleccion(self) -> None:
        if self._sel is not None:
            self._sel = None
            self.seleccionCambiada.emit()

    # --------------------------------------------------------------------------------------------------- anotar
    @Slot(str, result=str)
    def anotar(self, intencion: str) -> str:
        return self.anotarConNota(intencion, "")

    @Slot(str, str, result=str)
    def anotarConNota(self, intencion: str, nota: str) -> str:
        """Anota la selección con una intención (y una nota). Devuelve la clave de la glosa nueva ("" si no se pudo)."""
        if not self._diario or not self.haySeleccion:
            self.aviso.emit("Primero seleccione el pasaje.", "pista")
            return ""
        s = self._sel
        try:
            if self._pdf:
                a = self._diario.anotar(texto=s["texto"], intencion=intencion, nota=nota, hoja=s["hoja"],
                                        pagina=self._pdf.etiqueta(s["hoja"]), rects=s["rects"],
                                        posicion={"formato": "pdf", "indices": [s.get("inicio"), s.get("fin")]})
            else:
                i, f = s["inicio"], s["fin"]
                pos0, pos1 = self._mapa.xpointers(i, f)
                a = self._diario.anotar(texto=s["texto"], intencion=intencion, nota=nota, capitulo=self.tituloCapitulo,
                                        posicion={"formato": self.formato, "capitulo": self._capitulo, "inicio": i, "fin": f,
                                                  "pos0": pos0, "pos1": pos1, "cita": self._mapa.cita(i, f)})
        except ValueError as e:
            self.aviso.emit(str(e), "aviso")
            return ""
        self._sel = None
        self.seleccionCambiada.emit()
        self._refrescar_glosas()
        self._programar()
        self.aviso.emit(f"{an.NOMBRE_INTENCION[intencion]} anotada.", "pista")
        return a["id"]

    def _propia(self, clave: str) -> dict | None:
        g = next((x for x in self._glosas if x["clave"] == clave), None)
        return g if g and g["propia"] and g["id"] else None

    @Slot(str, str)
    def cambiarNota(self, clave: str, nota: str) -> None:
        g = self._propia(clave)
        if g is None:
            self.aviso.emit("Esa glosa es de otro lector: «Hacerla mía» para anotarla aquí.", "pista")
            return
        self._diario.cambiar(g["id"], nota=nota)
        self._refrescar_glosas()
        self._programar()

    @Slot(str, str)
    def cambiarIntencion(self, clave: str, intencion: str) -> None:
        g = self._propia(clave)
        if g is None:
            return
        self._diario.cambiar(g["id"], intencion=intencion)
        self._refrescar_glosas()
        self._programar()

    @Slot(str)
    def quitar(self, clave: str) -> None:
        g = self._propia(clave)
        if g is None:
            self.aviso.emit("Solo se quita aquí lo anotado aquí; lo de otro lector se quita en ese lector.", "pista")
            return
        self._diario.quitar(g["id"])
        self._refrescar_glosas()
        self._programar()
        self.aviso.emit("Glosa quitada.", "pista")

    @Slot(str)
    def hacerMia(self, clave: str) -> None:
        """Copia una glosa de otro lector a lo propio (como «Hacerlo mío» de Yachay): la misma cita, ahora anotable aquí.
        La base la reconoce como el mismo pasaje y le suma la presencia de Ñawinchay."""
        g = next((x for x in self._glosas if x["clave"] == clave), None)
        if g is None or g["propia"] or not self._diario:
            return
        rects = g["rects"] or self._rects_calculados.get(clave, [])
        self._diario.anotar(texto=g["texto"], intencion=g["intencion"] or "cita", nota=g["nota"], hoja=g["hoja"],
                            pagina=g["pagina"], capitulo=g["capitulo"], rects=rects)
        self._refrescar_glosas()
        self._programar()

    def enlazarFicha(self, clave: str, ficha: dict) -> None:
        """La ficha que salió de una glosa queda apuntada en ella (si la glosa era de otro lector, antes se hace propia)."""
        g = next((x for x in self._glosas if x["clave"] == clave), None)
        if g is None or not self._diario:
            return
        if not (g["propia"] and g["id"]):
            self.hacerMia(clave)
            g = next((x for x in self._glosas if x["propia"] and x["texto"] == g["texto"]), None)
            if g is None:
                return
        self._diario.enlazar_ficha(g["id"], ficha)
        self._refrescar_glosas()

    @Slot(str)
    def irAGlosa(self, clave: str) -> None:
        g = next((x for x in self._glosas if x["clave"] == clave), None)
        if g is None:
            return
        if self._pdf and g["hoja"]:
            rects = g["rects"] or self._rects_calculados.get(clave) or []
            self.fijarHoja(int(g["hoja"]))
            self.irA.emit(int(g["hoja"]), float(rects[0][2]) if rects else 0.0)
        elif self._epub:
            cap = (g["posicion"] or {}).get("capitulo") or self._capitulo_de(g)
            if cap and cap != self._capitulo:
                self.irACapitulo(int(cap))
            r = self._rango(g)
            if r and self._mapa:
                self.irA.emit(self._capitulo, r[0] / max(1, len(self._mapa.texto)))

    # ---------------------------------------------------------------------------------- lo que se dibuja en el PDF
    @Slot(int, result="QVariantList")
    def rectsDeHoja(self, hoja: int) -> list:
        """Las marcas de una hoja: [{x, y, ancho, alto, color, clave, propia}] en fracciones de la hoja. Lo que llegó de
        otro lector sin rectángulos (Yachay con otra hoja, KOReader sin cajas) se vuelve a encontrar por su texto."""
        if not self._pdf:
            return []
        salida = []
        for g in self._glosas:
            if g["hoja"] != hoja:
                continue
            rects = g["rects"]
            if not rects:
                if g["clave"] not in self._rects_calculados:
                    s = self._pdf.buscar(hoja, g["texto"])
                    self._rects_calculados[g["clave"]] = s["rects"] if s else []
                rects = self._rects_calculados[g["clave"]]
            for r in rects:
                if int(r[0]) == hoja:
                    salida.append({"x": r[1], "y": r[2], "ancho": r[3], "alto": r[4], "clave": g["clave"], "propia": g["propia"],
                                   "color": g["color"] or an.COLOR.get(g["intencion"], "")})
        return salida

    # ---------------------------------------------------------------------------------- lo que se pinta en el EPUB
    @Slot(QObject)
    def pintarFlujo(self, documento_quick) -> None:
        """Pinta las glosas del capítulo sobre el `QTextDocument` del TextEdit de QML (sin recargar su texto: el
        desplazamiento se conserva). Lo ajeno se ubica por su texto."""
        if not self._mapa or documento_quick is None:
            return
        from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor

        doc = documento_quick.textDocument()
        doc.setUndoRedoEnabled(False)
        _quitar_fondos(doc)
        for g in self._glosas:
            r = self._rango(g)
            if not r:
                continue
            color = QColor(g["color"] or an.COLOR.get(g["intencion"], "#ffd400"))
            color.setAlpha(110 if g["propia"] else 70)
            f = QTextCharFormat()
            f.setBackground(color)
            c = QTextCursor(doc)
            c.setPosition(r[0])
            c.setPosition(min(r[1], doc.characterCount() - 1), QTextCursor.MoveMode.KeepAnchor)
            c.mergeCharFormat(f)

    @Slot(int, result=str)
    def glosaEn(self, posicion: int) -> str:
        """La glosa que cubre una posición del capítulo (para el clic sobre un resaltado), o ""."""
        for g in self._glosas:
            r = self._rango(g)
            if r and r[0] <= posicion < r[1]:
                return g["clave"]
        return ""

    def _capitulo_de(self, g: dict) -> int | None:
        if not self._epub:
            return None
        if (g["posicion"] or {}).get("capitulo"):
            return int(g["posicion"]["capitulo"])
        n = _fragmento((g["posicion"] or {}).get("pos0"))      # lo de KOReader (o lo de aquí, vuelto de la base)
        if n is not None and any(c.indice == n for c in self._epub.capitulos):
            return n
        nombre = (g["capitulo"] or "").strip().lower()
        for c in self._epub.capitulos:
            if nombre and c.titulo.strip().lower() == nombre:
                return c.indice
        for e in self._epub.indice:
            if nombre and e["titulo"].strip().lower() == nombre:
                return e["capitulo"]
        # el nombre no calza (KOReader nombra el capítulo por su propio índice): se busca el pasaje en el texto
        if g["clave"] not in self._capitulos_hallados:
            self._capitulos_hallados[g["clave"]] = next(
                (c.indice for c in self._epub.capitulos if self._mapa_de(c.indice).buscar(g["texto"]) is not None), None)
        return self._capitulos_hallados[g["clave"]]

    def _mapa_de(self, n: int) -> motor_epub.Mapa:
        if n not in self._mapas:
            self._mapas[n] = motor_epub.Mapa(self._epub.capitulo(n))
        return self._mapas[n]

    def _rango(self, g: dict) -> tuple[int, int] | None:
        """Dónde está una glosa en el capítulo abierto (o None si es de otro capítulo o no se encuentra)."""
        if not self._mapa:
            return None
        if g["clave"] in self._rangos:
            return self._rangos[g["clave"]]
        pos = g["posicion"] or {}
        rango = None
        if pos.get("formato") in ("epub", "md"):
            if int(pos.get("capitulo") or 0) != self._capitulo:
                return None
            i, f = int(pos["inicio"]), int(pos["fin"])
            if self._mapa.texto[i:f].split() == (pos.get("cita") or {}).get("exacto", "").split():
                rango = (i, f)
            else:
                rango = self._mapa.buscar((pos.get("cita") or {}).get("exacto") or g["texto"], (pos.get("cita") or {}).get("prefijo", ""))
        else:
            cap = self._capitulo_de(g)
            if cap not in (None, self._capitulo):
                return None
            if pos.get("pos0") and pos.get("pos1"):
                # los xpointers de KOReader: se confía en ellos si el texto que abarcan es el de la glosa
                i, f = self._mapa.posicion(pos["pos0"]), self._mapa.posicion(pos["pos1"])
                if i is not None and f is not None and f > i and \
                        self._mapa.texto[i:f].split() == " ".join((g["texto"] or "").split()).split():
                    rango = (i, f)
            if rango is None:
                rango = self._mapa.buscar((pos.get("cita") or {}).get("exacto") or g["texto"], (pos.get("cita") or {}).get("prefijo", ""))
        self._rangos[g["clave"]] = rango
        return rango

    def _fraccion_de(self, g: dict) -> float | None:
        if self._pdf and g["hoja"]:
            return round((int(g["hoja"]) - 0.5) / max(1, self._pdf.hojas), 4)
        if self._epub:
            cap = self._capitulo_de(g)
            if cap:
                return self._epub.fraccion(cap, 0.5)
        return None

    def _visibles(self) -> list[dict]:
        salida = []
        for g in self._glosas:
            if self._solo_hoja:
                if self._pdf and g["hoja"] != self._hoja:
                    continue
                if self._epub and self._capitulo_de(g) != self._capitulo:
                    continue
            nombres = [an.NOMBRES_ORIGEN.get(o, o) for o in g["vive_en"]]
            fichas = g.get("fichas") or []
            ficha_texto = " · ".join(
                ("Ficha textual" if f.get("tipo") == "textual" else "Ficha de paráfrasis")
                + {"verificada_script": " cotejada", "verificada_autor": " cotejada por usted", "observada": " observada",
                   "pendiente": " por cotejar"}.get(f.get("estado", ""), "") + (" (de la IA)" if f.get("ia") else "")
                for f in fichas)
            salida.append(dict(g, fichaTexto=ficha_texto, fichaOk=bool(fichas) and all(f.get("estado", "").startswith("verificada") for f in fichas),
                               intencionTexto=an.NOMBRE_INTENCION.get(g["intencion"], "Resaltado"),
                               dondeVive=" · ".join(nombres), lugar=(f"p. {g['pagina']}" if g["pagina"] else
                                                                     (f"hoja {g['hoja']}" if g["hoja"] else g["capitulo"]))))
        return salida

    @Slot(bool)
    def fijarSoloHoja(self, valor: bool) -> None:
        self._solo_hoja = bool(valor)
        self.glosasCambiadas.emit()

    # ------------------------------------------------------------------------------------------ la base de lectura
    def _refrescar_glosas(self) -> None:
        if not self._diario:
            return
        try:
            self._glosas = an.glosas(self._diario)
        except Exception as e:                 # la base ocupada o ilegible: se muestra lo propio
            self._glosas = [dict(clave=a["id"], uid="", id=a["id"], propia=True, texto=a["texto"], nota=a["nota"], intencion=a["intencion"],
                                 color=a["color"], hoja=a.get("hoja"), pagina=a.get("pagina") or "", capitulo=a.get("capitulo") or "",
                                 rects=a.get("rects") or [], posicion=a.get("posicion") or {}, vive_en=[an.ORIGEN], origen=an.ORIGEN,
                                 creada=a["creada"], pendiente=True) for a in self._diario.anotaciones]
            self._estado_base = f"La base de lectura no se pudo leer ({e}); se ve solo lo anotado aquí."
        self._rangos.clear()
        self._revision += 1
        self.glosasCambiadas.emit()
        self.baseCambiada.emit()

    def _releer_base(self) -> None:
        self._rects_calculados.clear()
        self._refrescar_glosas()
        self._otros = []
        if self._libro is None:
            return
        try:
            base, _c, _b = entorno.lectura_base()
            with base.lector() as c:
                filas = []
                if c is not None:
                    if self._libro.calibre_id is not None:
                        filas = c.execute("SELECT origen, fraccion, hoja, ultima FROM progreso WHERE calibre_id = ?", (self._libro.calibre_id,)).fetchall()
                    else:
                        filas = c.execute("SELECT origen, fraccion, hoja, ultima FROM progreso WHERE calibre_id IS NULL AND md5 = ?", (self._libro.md5,)).fetchall()
            self._otros = [{"origen": f["origen"], "nombre": an.NOMBRES_ORIGEN.get(f["origen"], f["origen"]), "fraccion": float(f["fraccion"] or 0),
                            "texto": f"{an.NOMBRES_ORIGEN.get(f['origen'], f['origen'])} {int(round((f['fraccion'] or 0) * 100))} %"
                                     + (f", hoja {f['hoja']}" if f["hoja"] else "")}
                           for f in filas if f["origen"] != an.ORIGEN and f["fraccion"] is not None]
        except Exception:
            self._otros = []
        if not self._estado_base.startswith("La base de lectura no"):
            n = len(self._glosas)
            propias = sum(1 for g in self._glosas if g["propia"])
            self._estado_base = (f"{n} glosa{'s' if n != 1 else ''} en la base de lectura ({propias} de aquí)"
                                 + (" · falta volcar lo último" if self._diario and self._diario.pendiente else ""))
        self.baseCambiada.emit()

    @Slot()
    def releerBase(self) -> None:
        self._estado_base = ""
        self._releer_base()

    def _programar(self) -> None:
        self.baseCambiada.emit()
        if self._volcar_auto:
            self._temporizador.start()

    @Slot(result=str)
    def simularVolcado(self) -> str:
        """Lo que haría el volcado a la base, sin escribir (una copia en memoria de la base)."""
        if not self._diario:
            return ""
        try:
            plan = self._diario.volcar(aplicar=False)
        except Exception as e:
            self.aviso.emit(f"No se pudo simular el volcado: {e}", "error")
            return ""
        texto = _texto_plan(plan)
        self.aviso.emit(f"Simulación del volcado: {texto}.", "pista")
        return texto

    def consecuencias_volcado(self) -> str:
        texto = self.simularVolcado() or "nada que volcar"
        return (f"Se escribirá en la base de lectura de biblioteca-studio, como origen «nawinchay»: {texto}. Antes se hace "
                "el respaldo verificado de la base (el de la puerta). Lo quitado aquí queda ausente; solo se borra si ya no "
                "vive en ningún otro lector.")

    @Slot(bool)
    def volcar(self, automatico: bool = False) -> None:
        """Vuelca el diario a la base: primero lo simula y, si la simulación sale, lo aplica (con el respaldo de la puerta)."""
        if not self._diario or not self._diario.pendiente:
            return
        try:
            self._diario.volcar(aplicar=False)
            plan = self._diario.volcar(aplicar=True)
        except Exception as e:
            self._estado_base = f"Falta volcar lo último: {e}. Se reintenta en el próximo cambio."
            self.baseCambiada.emit()
            if not automatico:
                self.aviso.emit(f"No se pudo volcar a la base de lectura: {e}", "error")
            return
        self._releer_base()
        if not automatico:
            self.aviso.emit(f"Volcado a la base de lectura: {_texto_plan(plan)}.", "positivo")

    # -------------------------------------------------------------------------------------------------- ajustes
    @Slot(float)
    def fijarTamanoLetra(self, t: float) -> None:
        self._tamano = max(8.0, min(32.0, float(t)))
        self._ajustes.setValue("lectura/tamano", self._tamano)
        self.ajustesCambiados.emit()

    @Slot(int)
    def fijarColumna(self, c: int) -> None:
        self._columna = max(24, min(80, int(c)))
        self._ajustes.setValue("lectura/columna", self._columna)
        self.ajustesCambiados.emit()

    @Slot(bool)
    def fijarVolcarSolo(self, v: bool) -> None:
        self._volcar_auto = bool(v)
        self._ajustes.setValue("lectura/volcarSolo", "true" if v else "false")
        self.ajustesCambiados.emit()


def _fragmento(xpointer) -> int | None:
    """El capítulo (el índice de `DocFragment`) de un xpointer de crengine, o None."""
    m = re.match(r"^/body/DocFragment\[(\d+)\]", xpointer or "") if isinstance(xpointer, str) else None
    return int(m.group(1)) if m else None


def _quitar_fondos(doc) -> None:
    """Quita los fondos (las glosas pintadas antes) fragmento por fragmento, sin tocar el resto del formato (negritas,
    anclas de los nodos)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextCursor

    bloque = doc.begin()
    while bloque.isValid():
        it = bloque.begin()
        while not it.atEnd():
            fr = it.fragment()
            if fr.isValid() and fr.charFormat().background().style() != Qt.BrushStyle.NoBrush:
                formato = fr.charFormat()
                formato.clearBackground()
                c = QTextCursor(doc)
                c.setPosition(fr.position())
                c.setPosition(fr.position() + fr.length(), QTextCursor.MoveMode.KeepAnchor)
                c.setCharFormat(formato)
            it += 1
        bloque = bloque.next()


def _cache_imagenes() -> Path:
    import os

    xdg = os.environ.get("XDG_CACHE_HOME") or str(Path(os.path.expanduser("~")) / ".cache")
    return Path(xdg) / "nawinchay" / "imagenes"


def _texto_plan(plan: dict) -> str:
    partes = []
    for clave, nombre in (("altas", "nueva"), ("uniones", "unida a otro lector"), ("cambios", "cambiada"), ("ausentes", "quitada")):
        n = plan.get(clave) or 0
        if n:
            partes.append(f"{n} {nombre}" + ("s" if n != 1 and clave in ("altas", "cambios", "ausentes") else ""))
    s = plan.get("sesiones", {})
    if s.get("altas") or s.get("cambios"):
        partes.append("tiempo de lectura")
    if (plan.get("progreso") or {}).get("altas") or (plan.get("progreso") or {}).get("cambios"):
        partes.append("dónde quedó")
    return ", ".join(partes) or "nada nuevo"
