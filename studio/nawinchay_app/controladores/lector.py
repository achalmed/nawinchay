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
MAX_HALLAZGOS = 300
# lo que elige quien lee en «Aa» (maqueta): las fuentes que se ofrecen si están instaladas y el fondo de la hoja de un libro
# de flujo. Los colores del papel y del sepia son del documento (como el blanco del PDF), no de la ventana: vienen como dato.
# Al final, las de legibilidad (dislexia y baja visión): se ofrecen solo las instaladas, así que listar una que no está
# no molesta y aparece sola el día que se instale (`sudo apt install fonts-opendyslexic fonts-atkinson-hyperlegible`).
# Andika es de SIL, hecha para alfabetización, y ya está en esta máquina.
FUENTES_LECTURA = ("Literata", "Source Serif 4", "Noto Serif", "DejaVu Serif", "Liberation Serif", "Inter", "Noto Sans",
                   "Andika", "Atkinson Hyperlegible", "Atkinson Hyperlegible Next", "OpenDyslexic", "Lexend", "Comic Neue")
FONDOS = (("papel", "Papel", "#ffffff", "#1d1d1b"), ("tema", "Tema", "", ""), ("sepia", "Sepia", "#f4ecd8", "#5b4636"))
# El pasaje que suena en voz alta. Las cinco intenciones (`anotaciones.INTENCIONES`) son cinco **tonos saturados** (azul,
# verde, amarillo, morado, rojo), así que la voz va de gris pizarra: lo que la distingue no es el tono —ya no quedan
# libres— sino que está apagada, y eso es justo lo que dice que es una marca de paso y no un resaltado propio. Como el
# color del papel, es un dato del documento que QML recibe.
COLOR_VOZ = "#64748b"
# El velo del enfoque de línea (Lector inmersivo): oscurece lo que no se está leyendo. Del documento, no del tema.
COLOR_VELO = "#0e0e12"
ENFOQUES = ((0, "Sin enfoque"), (1, "Una línea"), (3, "Tres líneas"), (5, "Cinco líneas"))
VISTAS_PDF = ("hoja", "texto", "paralelo")     # cómo se lee un PDF: impresa, corrida, o las dos a la vez
VENTANA_SEGUIMIENTO = motor_pdf.MIRA_RENGLON   # caracteres que se miran para hallar el renglón que se lee (leyendo en paralelo)
# Leyendo en paralelo manda la vista que recibe el gesto, y durante este rato la otra calla (§2.15): mientras se
# desplaza el texto, la hoja lo sigue sin contestar, y al revés. Ha de durar más que el respiro con que cada vista
# avisa (50 ms en el texto, 250 ms en la hoja), o el ajuste de la que sigue se tomaría por un gesto y las dos se
# empujarían.
ESPERA_MANDO_MS = 400
ESPACIADOS = (0.0, 0.05, 0.1, 0.2, 0.3)        # em: lo que suma «Espaciado» a letras y palabras


class Lector(QObject):
    cambiado = Signal()              # se abrió o se cerró un libro
    posicionCambiada = Signal()
    capituloCambiado = Signal()
    glosasCambiadas = Signal()
    seleccionCambiada = Signal()
    baseCambiada = Signal()
    ajustesCambiados = Signal()
    irA = Signal(int, float)         # hoja (PDF) o capítulo (EPUB), y la fracción vertical a la que ir
    marcarFlujo = Signal(int, int)   # que el TextEdit seleccione ese tramo (un hallazgo de «Buscar»)
    busquedaCambiada = Signal()
    vistaCambiada = Signal()         # el zoom del PDF, una o dos hojas, los anchos y lo visible de los paneles
    ubicacionCambiada = Signal()     # dónde se está en el índice (hoja o capítulo)
    vozCambiada = Signal()           # la voz empezó o dejó de leer (el reloj y el enfoque de línea la siguen)
    unidadCambiada = Signal()        # cambió la unidad que se lee de corrido: el capítulo del EPUB o la hoja del PDF
    seguirEnHoja = Signal(float, float)   # leyendo en paralelo: lleva la hoja a esta fracción, a esta altura de la vista
    seguirEnTexto = Signal(int, float)    # y al revés: lleva el texto a esta posición, a esta altura de la vista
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
        self._esquema: list[dict] | None = None
        self._indice: list[dict] | None = None            # el índice armado una vez por libro (el de 864 hojas costaba)
        self._n_titulos = 0
        self._otros: list[dict] = []
        self._solo_hoja = False
        self._volcar_auto = True
        self._ajustes = QSettings()
        self._fuente = str(self._ajustes.value("lectura/fuente", "") or "")
        self._interlineado = float(self._ajustes.value("lectura/interlineado", 1.5) or 1.5)
        self._fondo = str(self._ajustes.value("lectura/fondo", "tema") or "tema")
        self._intencion = str(self._ajustes.value("lectura/intencion", "cita") or "cita")
        self._buscado = ""
        self._hallazgos: list[dict] = []
        self._hallazgo = -1
        self._tamano = float(self._ajustes.value("lectura/tamano", 13) or 13)
        self._columna = int(self._ajustes.value("lectura/columna", 38) or 38)
        # el Lector inmersivo: el espaciado de letras y de palabras (en em) y el enfoque de línea (0, 1, 3 o 5 líneas)
        self._esp_letras = float(self._ajustes.value("lectura/espaciadoLetras", 0.0) or 0.0)
        self._esp_palabras = float(self._ajustes.value("lectura/espaciadoPalabras", 0.0) or 0.0)
        self._enfoque = int(self._ajustes.value("lectura/enfoqueLineas", 0) or 0)
        # cómo se lee un PDF: la hoja impresa, su texto corrido, o las dos a la vez (decisiones §2.15). Un solo estado
        # de tres valores, no dos banderas que puedan contradecirse; se migra el ajuste booleano anterior
        self._vista_pdf = str(self._ajustes.value("vista/modoPdf", "") or "")
        if self._vista_pdf not in VISTAS_PDF:
            self._vista_pdf = "texto" if str(self._ajustes.value("vista/modoTexto", "false")).lower() == "true" else "hoja"
        self._escuchando = False                   # la voz está leyendo: el reloj cuenta aunque la ventana no esté al frente
        self._voz_rango: tuple[int, int] | None = None     # el pasaje que suena, ya pintado (para despintarlo)
        self._volcar_auto = str(self._ajustes.value("lectura/volcarSolo", "true")).lower() != "false"
        self._zoom = float(self._ajustes.value("vista/zoom", 0) or 0)            # 0 al ancho · -1 la hoja entera · >0 factor
        self._doble = str(self._ajustes.value("vista/doble", "false")).lower() == "true"
        self._ancho_indice = float(self._ajustes.value("vista/anchoIndice", 0) or 0)
        self._ancho_margen = float(self._ajustes.value("vista/anchoMargen", 0) or 0)
        self._ancho_hoja = float(self._ajustes.value("vista/anchoHoja", 0) or 0)   # el reparto de la vista en paralelo
        self._ver_indice = str(self._ajustes.value("vista/verIndice", "true")).lower() != "false"
        self._ver_margen = str(self._ajustes.value("vista/verMargen", "true")).lower() != "false"
        self._modo_indice = str(self._ajustes.value("vista/modoIndice", "indice") or "indice")
        for senal in (self.posicionCambiada, self.capituloCambiado, self.cambiado):
            senal.connect(self.ubicacionCambiada)
        self._temporizador = QTimer(self)
        self._temporizador.setSingleShot(True)
        self._temporizador.setInterval(ESPERA_VOLCADO_MS)
        self._temporizador.timeout.connect(lambda: self.volcar(True))
        # quién manda ahora mismo en la vista en paralelo («texto», «hoja» o nadie): el que recibió el último gesto
        self._manda = ""
        self._reloj_manda = QTimer(self)
        self._reloj_manda.setSingleShot(True)
        self._reloj_manda.setInterval(ESPERA_MANDO_MS)
        self._reloj_manda.timeout.connect(self._soltar_mando)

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
        if self._indice is None:
            self._indice = self._armar_indice()
            for i, e in enumerate(self._indice):
                e["primera"] = i == 0 or self._indice[i - 1].get("seccion") != e.get("seccion")
            self._n_titulos = sum(1 for e in self._indice if e.get("seccion") == "Índice")
        return self._indice

    @Property(int, notify=ubicacionCambiada)
    def indiceActual(self):
        """La fila del índice donde se está: en un PDF, la de su hoja; en un EPUB, la primera de su capítulo."""
        if not self._libro:
            return -1
        entradas = self.indice
        if self._pdf:
            return min(len(entradas) - 1, self._n_titulos + self._hoja - 1)
        return next((i for i, e in enumerate(entradas) if e.get("capitulo") == self._capitulo), -1)

    def _armar_indice(self) -> list[dict]:
        if self._epub:
            return [dict(e) for e in self._epub.indice]
        if self._pdf:
            # como la maqueta: el índice por títulos (si el PDF lo trae), con su página impresa, y después las hojas
            if self._esquema is None:
                try:
                    self._esquema = self._pdf.esquema()
                except Exception:          # un índice roto no impide leer
                    self._esquema = []
            titulos = [{"titulo": e["titulo"], "capitulo": e["hoja"], "nivel": e["nivel"], "pagina": self._pdf.etiqueta(e["hoja"]),
                        "seccion": "Índice"} for e in self._esquema]
            hojas = [{"titulo": f"p. {self._pdf.etiqueta(h)}" if self._pdf.etiqueta(h) != str(h) else f"Hoja {h}", "capitulo": h,
                      "nivel": 1, "pagina": "", "seccion": "Hojas"} for h in range(1, self._pdf.hojas + 1)]
            return titulos + hojas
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

    @Property(str, notify=vistaCambiada)
    def vistaPdf(self):
        """Cómo se lee un PDF: `hoja` (como está impresa), `texto` (corrido, con «Aa», voz y enfoque) o `paralelo` (las
        dos a la vez, decisiones §2.15). No convierte nada ni toca el archivo, y lo que se anota en una vista se ve en
        la otra porque el anclaje es el mismo. Para un libro de flujo no significa nada: siempre se lee de corrido."""
        return self._vista_pdf

    @Property(bool, notify=vistaCambiada)
    def enTexto(self):
        """¿Hay texto corrido de un PDF a la vista? De aquí salen `textoCapitulo`, lo que pinta `pintarFlujo` y el
        anclaje de `seleccionarFlujo`; en paralelo vale igual, porque el texto está en juego."""
        return self._pdf is not None and self._vista_pdf != "hoja"

    @Property(bool, notify=vistaCambiada)
    def enHoja(self):
        """¿Hay hoja impresa a la vista? Manda en el zoom, las dos hojas y las miniaturas, que son suyos."""
        return self._pdf is not None and self._vista_pdf != "texto"

    @Property(bool, notify=vistaCambiada)
    def enParalelo(self):
        return self._pdf is not None and self._vista_pdf == "paralelo"

    @Slot(str)
    def fijarVistaPdf(self, clave: str) -> None:
        """La hoja, el texto o las dos. Las dos vistas enseñan la misma `unidad` (en un PDF, la hoja), y dentro de
        ella se siguen a la altura del renglón: manda la que recibe el gesto (`seguirTexto`, `seguirHoja`) y la otra
        calla mientras tanto."""
        v = str(clave)
        if v not in VISTAS_PDF or v == self._vista_pdf:
            return
        self._vista_pdf = v
        self._ajustes.setValue("vista/modoPdf", v)
        self._rangos.clear()
        self._sel = None
        self.vistaCambiada.emit()
        self.seleccionCambiada.emit()
        self.unidadCambiada.emit()
        self.capituloCambiado.emit()

    def _tomar_mando(self, quien: str) -> bool:
        """¿Puede mandar esta vista? Leyendo en paralelo manda la que recibe el gesto, y la otra calla mientras tanto
        (§2.15). Sin esto las dos se empujarían: cada una avisa al cambiar su desplazamiento, también cuando el que lo
        cambió fue el aviso de la otra, y el menor desajuste se realimentaría hasta irse libro adelante."""
        if self._manda and self._manda != quien:
            return False
        self._manda = quien
        self._reloj_manda.start()
        return True

    def _soltar_mando(self) -> None:
        self._manda = ""

    @Slot(int, float)
    def seguirTexto(self, posicion: int, altura: float) -> None:
        """El texto corrido avisa por dónde va y la hoja lo sigue, **dentro** de la misma hoja (vista en paralelo).

        `posicion` es del texto de la hoja; `altura`, a qué altura de la vista cae ese renglón (0 arriba, 1 abajo),
        para dejarlo a la misma altura en la hoja. No se estima por porcentajes, que es lo que parecería barato y
        saldría torcido: el texto corrido no mide lo mismo que la hoja (se le quitaron encabezados, pies y folios, y
        el PDF guarda renglones y no párrafos). Se usa el anclaje de siempre (§2.15): la posición vuelve a su
        rectángulo impreso, y de ahí sale su altura."""
        if not self.enParalelo or not self._pdf or not self._tomar_mando("texto"):
            return
        pos = max(0, min(int(posicion), len(self.textoCapitulo) - 1))
        rects = self._pdf.seleccion_fluida(self._hoja, pos, pos + VENTANA_SEGUIMIENTO)["rects"]
        if not rects:
            return
        self.seguirEnHoja.emit(min(r[2] for r in rects), max(0.0, min(1.0, float(altura))))

    @Slot(int, float, float)
    def seguirHoja(self, hoja: int, dentro: float, altura: float) -> None:
        """Y al revés: se desplaza la pila de hojas y el texto va a lo que se está mirando (vista en paralelo).

        `hoja` es la que queda a la altura de referencia; `dentro`, a qué fracción de **su alto** cae esa altura;
        `altura`, a qué altura de la vista está (para dejar el renglón a la misma altura en el texto). Pasar de hoja
        recarga el texto, y dentro de la hoja la posición sale del renglón impreso que hay ahí
        (`posicion_fluida_en`), con el mismo anclaje con que el texto manda a la hoja.

        Hasta el 2026-11-30 mandaba el texto y solo el texto, así que desplazar el papel dejaba el texto clavado en su
        hoja: el autor lo encontró con el Manual de técnica legislativa (la hoja iba por el índice y el texto seguía
        en la 1, vacía). Las dos vistas enseñan la misma hoja; lo que decide quién manda es de quién fue el gesto."""
        if not self.enParalelo or not self._pdf or not self._tomar_mando("hoja"):
            return
        hoja = max(1, min(int(hoja), self._pdf.hojas))
        self.fijarHoja(hoja)                      # si ya era esa, no hace nada
        pos = self._pdf.posicion_fluida_en(hoja, max(0.0, min(1.0, float(dentro))))
        if pos < 0:
            return
        self.seguirEnTexto.emit(pos, max(0.0, min(1.0, float(altura))))

    @Property(str, notify=unidadCambiada)
    def textoCapitulo(self):
        """Lo que se lee de corrido, en texto llano: el capítulo de un libro de flujo o, leyendo un PDF como texto, la
        hoja. Sus posiciones son las del `QTextDocument` del TextEdit, así que la voz trocea sobre esto y lo que
        resalta cae en su sitio sin buscar nada."""
        if self.enTexto:
            return self._pdf.fluida(self._hoja)[0]
        return self._mapa.texto if self._mapa else ""

    @Property(int, notify=unidadCambiada)
    def unidad(self):
        """Por dónde va, en unidades que se leen de corrido: la hoja de un PDF o el capítulo de un libro de flujo."""
        return self._hoja if self._pdf else self._capitulo

    @Property(int, notify=cambiado)
    def unidades(self):
        if self._pdf:
            return self._pdf.hojas
        return len(self._epub.capitulos) if self._epub else 0

    @Property(int, notify=posicionCambiada)
    def posicionCapitulo(self):
        """Dónde se está leyendo, en posiciones del capítulo (para «leer desde aquí» sin selección)."""
        if not self._mapa:
            return 0
        return int(self._fraccion_cap * len(self._mapa.texto))

    @Property(int, notify=seleccionCambiada)
    def inicioSeleccionFlujo(self):
        return int(self._sel.get("inicio") or 0) if self._sel else 0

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
            repetidas = self._diario.deduplicar()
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
        self._esquema = None
        self._indice = None
        self._mapa = self._mapa_de(self._capitulo) if self._epub else None
        self._sel = None
        self._releer_base()
        if repetidas:
            self.aviso.emit(f"Había {repetidas} {'glosa repetida' if repetidas == 1 else 'glosas repetidas'} de lo suyo: quedó una; "
                            "la base se corrige en el próximo volcado.", "pista")
            self._programar()
        bib.apuntar_reciente(str(ruta_p), self._libro.titulo, self._libro.autores, self._libro.formato, self.fraccion)
        self.cambiado.emit()
        self.capituloCambiado.emit()
        self.unidadCambiada.emit()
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
        self._buscado, self._hallazgos, self._hallazgo = "", [], -1
        self.busquedaCambiada.emit()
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
        self._rangos.clear()                       # el texto de la hoja cambió: las glosas se vuelven a ubicar
        self.unidadCambiada.emit()                 # leyendo el texto, la hoja es la unidad: la voz sigue en la siguiente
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
            self.unidadCambiada.emit()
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

    # --------------------------------------------------------------- el reloj de la lectura (2026-11-22)
    @Slot()
    def actividad(self) -> None:
        """Una señal de que se lee sin cambiar de hoja (desplazarse, mover el ratón sobre el libro, anotar): el tramo cuenta,
        con su tope (`anotaciones.TOPE_TRAMO`)."""
        if self._diario and getattr(self, "_activa", True):
            self._diario.latido()

    @Slot(bool)
    def fijarVentanaActiva(self, activa: bool) -> None:
        """Con la ventana en segundo plano el reloj de la lectura se detiene; al volver, el tiempo fuera no cuenta.
        **Salvo escuchando**: un libro en voz alta se sigue leyendo con la ventana detrás, así que el reloj no se para."""
        activa = bool(activa)
        if activa == getattr(self, "_activa", True):
            return
        self._activa = activa
        if self._diario and not self._escuchando:
            (self._diario.reanudar if activa else self._diario.pausar)()

    @Property(bool, notify=vozCambiada)
    def escuchando(self):
        return self._escuchando

    @Slot(bool)
    def fijarEscuchando(self, valor: bool) -> None:
        """La voz dice que está leyendo (o que dejó de leer). Escuchar cuenta como leer: mientras suena, el reloj corre
        aunque la ventana no esté al frente; al callarse, si la ventana quedó atrás, el reloj se detiene."""
        valor = bool(valor)
        if valor == self._escuchando:
            return
        self._escuchando = valor
        if self._diario:
            if valor:
                self._diario.reanudar()
            elif not getattr(self, "_activa", True):
                self._diario.pausar()
        self.vozCambiada.emit()

    def _avanzar(self) -> None:
        if not self._diario:
            return
        if self._pdf:
            self._diario.avanzar(hoja=self._hoja, hojas=self._pdf.hojas, fraccion=self.fraccion)
            self._diario.progreso["pagina"] = self._pdf.etiqueta(self._hoja)     # «Aquí, p. 47 (hoja 59)» en la Biblioteca
        else:
            self._diario.avanzar(hoja=None, hojas=None, fraccion=self.fraccion)
            self._diario.progreso.update(capitulo=self._capitulo, fraccion_capitulo=round(self._fraccion_cap, 4),
                                         titulo_capitulo=self.tituloCapitulo)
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
        if self.enTexto:
            # leyendo un PDF como texto: la selección vuelve a sus rectángulos de la hoja, así que se anota, se ficha y
            # se cita exactamente igual que si se hubiera hecho arrastrando sobre la hoja (decisiones §2.15)
            s = self._pdf.seleccion_fluida(self._hoja, inicio, fin) if fin > inicio else None
            self._sel = dict(s, hoja=self._hoja) if s and s["texto"].strip() else None
            self.seleccionCambiada.emit()
            return self.seleccionTexto
        if not self._mapa or fin <= inicio:
            self._sel = None
            self.seleccionCambiada.emit()
            return ""
        texto = self._mapa.texto[inicio:fin]
        self._sel = {"texto": texto, "inicio": inicio, "fin": fin, "rects": []} if texto.strip() else None
        self.seleccionCambiada.emit()
        return self.seleccionTexto

    @Slot(int, float, float, result=str)
    def seleccionarPalabraPdf(self, hoja: int, x: float, y: float) -> str:
        """Doble clic: la palabra bajo el cursor (en puntos de la hoja)."""
        return self._elegir_pdf(hoja, self._pdf.palabra(hoja, x, y) if self._pdf else None)

    @Slot(int, float, float, result=str)
    def seleccionarParrafoPdf(self, hoja: int, x: float, y: float) -> str:
        """Triple clic: el párrafo bajo el cursor."""
        return self._elegir_pdf(hoja, self._pdf.parrafo(hoja, x, y) if self._pdf else None)

    def _elegir_pdf(self, hoja: int, s: dict | None) -> str:
        if not s or not s.get("texto", "").strip():
            return ""
        self._sel = dict(s, hoja=hoja)
        self.seleccionCambiada.emit()
        return self._sel["texto"]

    @Slot(int, float, float, result=str)
    def glosaEnPdf(self, hoja: int, fx: float, fy: float) -> str:
        """La glosa bajo un punto de la hoja (en fracciones de la hoja), o "": el clic sobre un resaltado."""
        holgura = 0.004
        for r in self.rectsDeHoja(hoja):
            if r["x"] - holgura <= fx <= r["x"] + r["ancho"] + holgura and r["y"] - holgura <= fy <= r["y"] + r["alto"] + holgura:
                return r["clave"]
        return ""

    @Slot(str, result="QVariantMap")
    def glosa(self, clave: str) -> dict:
        """Lo que el menú de un resaltado necesita saber de su glosa."""
        g = next((x for x in self._visibles_todas() if x["clave"] == clave), None)
        return g or {}

    @Slot(str)
    def seleccionarGlosa(self, clave: str) -> None:
        """La glosa como selección: la barra de anotar aparece con todo (fichar, definir, la Guía) sobre ese pasaje."""
        g = next((x for x in self._glosas if x["clave"] == clave), None)
        if g is None:
            return
        if self._pdf and g["hoja"]:
            rects = g["rects"] or self._rects_calculados.get(clave) or []
            self._sel = {"texto": g["texto"], "rects": rects, "hoja": int(g["hoja"]), "inicio": -1, "fin": -1}
            self.seleccionCambiada.emit()
        elif self._epub:
            r = self._rango(g)
            if r:
                self.marcarFlujo.emit(r[0], r[1])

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
        self.actividad()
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
        if self._diario.ya_es_mia(g["texto"], g["hoja"], g["capitulo"]):
            self.aviso.emit("Ese pasaje ya es suyo: está en el margen como glosa propia.", "pista")
            self._refrescar_glosas()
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
        if documento_quick is None or (not self._mapa and not self.enTexto):
            return
        from PySide6.QtGui import QColor, QFont, QTextBlockFormat, QTextCharFormat, QTextCursor

        doc = documento_quick.textDocument()
        doc.setUndoRedoEnabled(False)
        _quitar_fondos(doc)
        rango_voz, self._voz_rango = self._voz_rango, None     # se despintó todo; al final se devuelve el de la voz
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
        # la fuente de «Aa» (la del tema es la que el TextEdit dio al documento) y el interlineado, sobre el capítulo entero:
        # no cambian las posiciones del texto; QML no fija fuentes (regla de la familia de los studios)
        letra = QTextCharFormat()
        letra.setFontFamilies([self._fuente or doc.defaultFont().family()])
        # el espaciado del Lector inmersivo: en porcentaje de la letra (100 % = sin separación añadida) y en píxeles para
        # las palabras, que es lo que Qt admite; al ser formato del documento, no corre las posiciones del texto
        if self._esp_letras:
            letra.setFontLetterSpacingType(QFont.SpacingType.PercentageSpacing)
            letra.setFontLetterSpacing(100.0 + self._esp_letras * 100.0)
        if self._esp_palabras:
            letra.setFontWordSpacing(self._esp_palabras * self._tamano)
        todo = QTextCursor(doc)
        todo.select(QTextCursor.SelectionType.Document)
        todo.mergeCharFormat(letra)
        bloque = QTextBlockFormat()
        bloque.setLineHeight(self._interlineado * 100, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        c = QTextCursor(doc)
        c.select(QTextCursor.SelectionType.Document)
        c.mergeBlockFormat(bloque)
        if rango_voz:                                          # la voz seguía hablando: su pasaje vuelve a su color
            self.pintarVoz(documento_quick, rango_voz[0], rango_voz[1])

    @Slot(QObject, int, int)
    def pintarVoz(self, documento_quick, inicio: int, fin: int) -> None:
        """Pinta el pasaje que suena en voz alta sobre el mismo `QTextDocument` que las glosas, y despinta el anterior.

        Toca solo los dos tramos (el que se va y el que llega), no el capítulo entero: `pintarFlujo` recorre todo el
        documento y hacerlo cada frase (cada dos segundos) se notaría. Al despintar se devuelven los colores de las
        glosas que ese tramo tapaba, así que un resaltado propio reaparece intacto cuando la voz pasa de largo."""
        if documento_quick is None:
            return
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QBrush, QColor, QTextCharFormat, QTextCursor

        doc = documento_quick.textDocument()
        if doc is None:
            return
        tope = max(0, doc.characterCount() - 1)
        nuevo = (max(0, int(inicio)), min(int(fin), tope)) if 0 <= inicio < fin else None
        for rango in (self._voz_rango, nuevo):               # primero el que se va, después el que llega
            if rango is None:
                continue
            a, b = max(0, rango[0]), min(rango[1], tope)
            if b <= a:
                continue
            # un pincel vacío, **no** `clearBackground()`: `mergeCharFormat` solo aplica lo que el formato trae puesto, y
            # `clearBackground` justamente lo quita, así que fusionarlo no haría nada (lo fijó `test_inmersivo.py`)
            limpio = QTextCharFormat()
            limpio.setBackground(QBrush(Qt.BrushStyle.NoBrush))
            c = QTextCursor(doc)
            c.setPosition(a)
            c.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
            c.mergeCharFormat(limpio)
            for g in self._glosas:                           # lo que la glosa tapaba vuelve a su color
                r = self._rango(g)
                if not r or r[1] <= a or r[0] >= b:
                    continue
                color = QColor(g["color"] or an.COLOR.get(g["intencion"], "#ffd400"))
                color.setAlpha(110 if g["propia"] else 70)
                f = QTextCharFormat()
                f.setBackground(color)
                c = QTextCursor(doc)
                c.setPosition(max(a, r[0]))
                c.setPosition(min(b, r[1]), QTextCursor.MoveMode.KeepAnchor)
                c.mergeCharFormat(f)
        if nuevo is not None and nuevo[1] > nuevo[0]:
            voz = QColor(COLOR_VOZ)
            voz.setAlpha(90)                                 # translúcido: debajo se sigue viendo la glosa
            f = QTextCharFormat()
            f.setBackground(voz)
            c = QTextCursor(doc)
            c.setPosition(nuevo[0])
            c.setPosition(nuevo[1], QTextCursor.MoveMode.KeepAnchor)
            c.mergeCharFormat(f)
        self._voz_rango = nuevo

    @Slot(int, result=str)
    def glosaEn(self, posicion: int) -> str:
        """La glosa que cubre una posición del capítulo (para el clic sobre un resaltado), o ""."""
        for g in self._glosas:
            r = self._rango(g)
            if r and r[0] <= posicion < r[1]:
                return g["clave"]
        return ""

    def _rango_en_texto(self, g: dict) -> tuple[int, int] | None:
        """Dónde cae una glosa de la hoja dentro del texto corrido de esa hoja. Una glosa se guarda con sus rectángulos
        y su texto, nunca con posiciones del texto corrido, así que se la ubica por su texto (`Pdf.buscar`) y se traduce
        con el mapa: lo anotado leyendo la hoja se ve leyendo el texto, y al revés."""
        if not self._pdf:
            return None
        if g["clave"] in self._rangos:
            return self._rangos[g["clave"]]
        hojas = {int(r[0]) for r in (g["rects"] or []) if r} or {int((g["posicion"] or {}).get("hoja") or 0)}
        if self._hoja not in hojas:
            return None
        hallado = self._pdf.buscar(self._hoja, g["texto"])
        rango = self._pdf.tramo_fluido(self._hoja, hallado["inicio"], hallado["fin"]) if hallado else None
        rango = rango if rango and rango[0] >= 0 else None
        self._rangos[g["clave"]] = rango
        return rango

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
        """Dónde está una glosa en lo que se lee (o None si es de otra hoja o capítulo, o no se encuentra)."""
        if self.enTexto:
            return self._rango_en_texto(g)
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

    def _visibles_todas(self) -> list[dict]:
        solo, self._solo_hoja = self._solo_hoja, False
        try:
            return self._visibles()
        finally:
            self._solo_hoja = solo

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
                               dondeVive=" · ".join(nombres), lugar=self._lugar_glosa(g)))
        return salida

    def _lugar_glosa(self, g: dict) -> str:
        if g["pagina"]:
            return f"p. {g['pagina']}"
        if g["hoja"] and self._pdf and 1 <= int(g["hoja"]) <= self._pdf.hojas:
            e = self._pdf.etiqueta(int(g["hoja"]))
            return f"p. {e}" if e != str(g["hoja"]) else f"hoja {g['hoja']}"
        return f"hoja {g['hoja']}" if g["hoja"] else (g["capitulo"] or "")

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
            # como la maqueta: «Base de lectura: 48 subrayados de este libro · KOReader 21 · Zotero 9 · aquí 15 · sincronizada a las 10:00»
            n = len(self._glosas)
            por: dict[str, int] = {}
            for g in self._glosas:
                for o in g.get("vive_en") or []:
                    por[o] = por.get(o, 0) + 1
            orden = ["koreader", "zotero", "okular", "yachay", an.ORIGEN]
            partes = [f"Base de lectura: {n} {'subrayado' if n == 1 else 'subrayados'} de este libro"]
            partes += [f"{an.NOMBRES_ORIGEN.get(o, o)} {por[o]}" for o in sorted(por, key=lambda o: orden.index(o) if o in orden else 99)]
            sincronia = _ultima_sincronia()
            if sincronia:
                partes.append(f"sincronizada a las {sincronia}")
            if self._diario and self._diario.pendiente:
                partes.append("falta volcar lo último")
            self._estado_base = " · ".join(partes)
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

    # ------------------------------------------------------------------------------------------ buscar en el libro
    @Property(str, notify=busquedaCambiada)
    def buscado(self):
        return self._buscado

    @Property("QVariantList", notify=busquedaCambiada)
    def hallazgos(self):
        return self._hallazgos

    @Property(int, notify=busquedaCambiada)
    def hallazgo(self):
        return self._hallazgo

    @Slot(str)
    def buscarEnLibro(self, texto: str) -> None:
        """«Buscar» (Ctrl+F): cada aparición en el libro entero, con su lugar y su contexto; va a la primera desde donde se
        está leyendo. El hallazgo queda seleccionado: se puede anotar o fichar en el acto."""
        texto = " ".join((texto or "").split())
        self._buscado, self._hallazgos, self._hallazgo = texto, [], -1
        if len(texto) >= 2 and (self._pdf or self._epub):
            if self._pdf:
                for h in range(1, self._pdf.hojas + 1):
                    for s in self._pdf.todas(h, texto):
                        t = self._pdf.texto(h)
                        self._hallazgos.append({"hoja": h, "capitulo": h, "inicio": s["inicio"], "fin": s["fin"], "rects": s["rects"],
                                                "lugar": f"p. {self._pdf.etiqueta(h)}", "contexto": _contexto(t, s["inicio"], s["fin"])})
                    if len(self._hallazgos) >= MAX_HALLAZGOS:
                        break
            else:
                for c in self._epub.capitulos:
                    mapa = self._mapa_de(c.indice)
                    for i, f in mapa.todas(texto):
                        self._hallazgos.append({"hoja": 0, "capitulo": c.indice, "inicio": i, "fin": f, "rects": [],
                                                "lugar": c.titulo or f"Cap. {c.indice}", "contexto": _contexto(mapa.texto, i, f)})
                    if len(self._hallazgos) >= MAX_HALLAZGOS:
                        break
        self.busquedaCambiada.emit()
        if self._hallazgos:
            aqui = self._hoja if self._pdf else self._capitulo
            self.irAHallazgo(next((k for k, x in enumerate(self._hallazgos) if x["capitulo"] >= aqui), 0))
        elif texto:
            self.aviso.emit(f"«{texto}» no aparece en el libro.", "pista")

    def partes_de_texto(self) -> list[tuple[int, str, str]]:
        """El libro abierto por partes para ubicar un pasaje (lo que vuelve de un cuaderno de Gemini Notebook): [(hoja, «p. 47»
        o «hoja 3», texto)] del PDF o [(capítulo, título, texto)] del EPUB y del Markdown."""
        if self._pdf:
            con = self._pdf.tiene_etiquetas()
            return [(h, f"p. {self._pdf.etiqueta(h)}" if con else f"hoja {h}", self._pdf.texto(h)) for h in range(1, self._pdf.hojas + 1)]
        if self._epub:
            return [(c.indice, c.titulo or f"cap. {c.indice}", self._mapa_de(c.indice).texto) for c in self._epub.capitulos]
        return []

    @Slot(int, str, result=bool)
    def irAPasaje(self, posicion: int, texto: str) -> bool:
        """Va a un pasaje en su hoja (PDF) o capítulo (EPUB) y lo deja seleccionado, para glosarlo o ficharlo en el acto; si
        el texto no se deja seleccionar tal cual, al menos va a su lugar. Devuelve si quedó seleccionado."""
        texto = " ".join((texto or "").split())
        if not posicion or not (self._pdf or self._epub):
            return False
        if self._pdf:
            self.irAHoja(int(posicion))
            s = self._pdf.buscar(int(posicion), texto) if texto else None
            if not s and texto:                # con el guion de corte U+FFFE, o si sigue en la hoja siguiente (2026-11-22)
                from nawinchay_app.cuaderno import tramo
                t = tramo(self._pdf.texto(int(posicion)), texto)
                s = self._pdf.seleccion_por_indice(int(posicion), t[0], t[1] - t[0]) if t else None
            if not s:
                self.irA.emit(int(posicion), 0.0)
                return False
            self._sel = {"texto": self._pdf.texto(int(posicion))[s["inicio"]:s["fin"]], "rects": s["rects"], "inicio": s["inicio"],
                         "fin": s["fin"], "hoja": int(posicion)}
            self.irA.emit(int(posicion), float(s["rects"][0][2]) if s["rects"] else 0.0)
        else:
            self.irACapitulo(int(posicion))
            r = self._mapa_de(int(posicion)).buscar(texto) if texto else None
            if not r:
                return False
            self.seleccionarFlujo(r[0], r[1])
            self.irA.emit(self._capitulo, r[0] / max(1, len(self._mapa.texto)))
            self.marcarFlujo.emit(r[0], r[1])
        self.seleccionCambiada.emit()
        return True

    @Slot(int)
    def irAHallazgo(self, k: int) -> None:
        if not self._hallazgos:
            return
        k %= len(self._hallazgos)
        x = self._hallazgos[k]
        self._hallazgo = k
        if self._pdf:
            self.irAHoja(x["hoja"])
            self._sel = {"texto": self._pdf.texto(x["hoja"])[x["inicio"]:x["fin"]], "rects": x["rects"], "inicio": x["inicio"],
                         "fin": x["fin"], "hoja": x["hoja"]}
            self.irA.emit(x["hoja"], float(x["rects"][0][2]) if x["rects"] else 0.0)
        else:
            self.irACapitulo(x["capitulo"])
            self.seleccionarFlujo(x["inicio"], x["fin"])
            self.irA.emit(self._capitulo, x["inicio"] / max(1, len(self._mapa.texto)))
            self.marcarFlujo.emit(x["inicio"], x["fin"])
        self.seleccionCambiada.emit()
        self.busquedaCambiada.emit()

    @Slot(int)
    def siguienteHallazgo(self, paso: int) -> None:
        if self._hallazgos:
            self.irAHallazgo(self._hallazgo + (1 if paso >= 0 else -1))

    @Slot()
    def dejarDeBuscar(self) -> None:
        if self._buscado or self._hallazgos:
            self._buscado, self._hallazgos, self._hallazgo = "", [], -1
            self.busquedaCambiada.emit()

    # ------------------------------------------------------------------------------------- la intención elegida
    @Property(str, notify=ajustesCambiados)
    def intencion(self):
        return self._intencion

    @Slot(str)
    def fijarIntencion(self, clave: str) -> None:
        if clave in an.COLOR:
            self._intencion = clave
            self._ajustes.setValue("lectura/intencion", clave)
            self.ajustesCambiados.emit()

    @Slot(result=str)
    def anotarActual(self) -> str:
        """«Resaltar» (Ctrl+H): la selección con la intención elegida en la barra de lectura."""
        return self.anotar(self._intencion)

    # -------------------------------------------------------------------------------------------- «Aa» (flujo)
    @Property(str, notify=ajustesCambiados)
    def fuente(self):
        return self._fuente

    @Property("QVariantList", constant=True)
    def fuentes(self):
        """«Del tema» y las fuentes de lectura instaladas (de `FUENTES_LECTURA`)."""
        try:
            from PySide6.QtGui import QFontDatabase
            instaladas = set(QFontDatabase.families())
        except Exception:
            instaladas = set()
        return [{"familia": "", "texto": "Del tema"}] + [{"familia": f, "texto": f} for f in FUENTES_LECTURA if f in instaladas]

    @Property(float, notify=ajustesCambiados)
    def interlineado(self):
        return self._interlineado

    @Property(str, notify=ajustesCambiados)
    def fondo(self):
        return self._fondo

    @Property("QVariantList", constant=True)
    def fondos(self):
        return [{"clave": k, "texto": t, "color": f} for k, t, f, _c in FONDOS]   # el color: la muestra de cada fondo

    @Property(str, notify=ajustesCambiados)
    def colorFondo(self):
        return next((f for k, _t, f, _c in FONDOS if k == self._fondo), "")

    @Property(str, notify=ajustesCambiados)
    def colorTexto(self):
        return next((c for k, _t, _f, c in FONDOS if k == self._fondo), "")

    @Slot(str)
    def fijarFuente(self, familia: str) -> None:
        self._fuente = familia or ""
        self._ajustes.setValue("lectura/fuente", self._fuente)
        self.ajustesCambiados.emit()

    @Slot(float)
    def fijarInterlineado(self, v: float) -> None:
        self._interlineado = round(max(1.0, min(2.4, float(v))), 2)
        self._ajustes.setValue("lectura/interlineado", self._interlineado)
        self.ajustesCambiados.emit()

    @Slot(str)
    def fijarFondo(self, clave: str) -> None:
        if clave in [k for k, *_r in FONDOS]:
            self._fondo = clave
            self._ajustes.setValue("lectura/fondo", clave)
            self.ajustesCambiados.emit()

    # ------------------------------------------------------- el Lector inmersivo: espaciado, enfoque y color de la voz
    @Property(float, notify=ajustesCambiados)
    def espaciadoLetras(self):
        return self._esp_letras

    @Property(float, notify=ajustesCambiados)
    def espaciadoPalabras(self):
        return self._esp_palabras

    @Slot(float)
    def fijarEspaciadoLetras(self, v: float) -> None:
        self._esp_letras = round(max(0.0, min(max(ESPACIADOS), float(v))), 3)
        self._ajustes.setValue("lectura/espaciadoLetras", self._esp_letras)
        self.ajustesCambiados.emit()

    @Slot(float)
    def fijarEspaciadoPalabras(self, v: float) -> None:
        self._esp_palabras = round(max(0.0, min(max(ESPACIADOS), float(v))), 3)
        self._ajustes.setValue("lectura/espaciadoPalabras", self._esp_palabras)
        self.ajustesCambiados.emit()

    @Property(int, notify=ajustesCambiados)
    def enfoqueLineas(self):
        """Cuántas líneas deja ver el enfoque de línea: 0 (apagado), 1, 3 o 5, como el Lector inmersivo."""
        return self._enfoque

    @Property("QVariantList", constant=True)
    def enfoques(self):
        return [{"lineas": n, "texto": t} for n, t in ENFOQUES]

    @Slot(int)
    def fijarEnfoqueLineas(self, n: int) -> None:
        if int(n) in [k for k, _t in ENFOQUES]:
            self._enfoque = int(n)
            self._ajustes.setValue("lectura/enfoqueLineas", self._enfoque)
            self.ajustesCambiados.emit()

    @Property(str, constant=True)
    def colorVoz(self):
        """El color del pasaje que suena (dato del documento: QML no inventa colores)."""
        return COLOR_VOZ

    @Property(str, constant=True)
    def colorVelo(self):
        """El color con que el enfoque de línea tapa lo que no se está leyendo."""
        return COLOR_VELO

    # -------------------------------------------------------------------------------------------------- ajustes
    @Property(float, notify=vistaCambiada)
    def zoom(self):
        return self._zoom

    @Slot(float)
    def fijarZoom(self, z: float) -> None:
        z = 0.0 if z == 0 else (-1.0 if z < 0 else max(0.25, min(5.0, float(z))))
        if z != self._zoom:
            self._zoom = z
            self._ajustes.setValue("vista/zoom", z)
            self.vistaCambiada.emit()

    @Property(bool, notify=vistaCambiada)
    def dobleHoja(self):
        return self._doble

    @Slot(bool)
    def fijarDobleHoja(self, v: bool) -> None:
        if bool(v) != self._doble:
            self._doble = bool(v)
            self._ajustes.setValue("vista/doble", "true" if v else "false")
            self.vistaCambiada.emit()
            self.irA.emit(self._hoja, 0.0)

    @Property(float, notify=vistaCambiada)
    def anchoIndice(self):
        return self._ancho_indice

    @Property(float, notify=vistaCambiada)
    def anchoMargen(self):
        return self._ancho_margen

    @Property(float, notify=vistaCambiada)
    def anchoHoja(self):
        """Lo que ocupa la hoja cuando se lee en paralelo; 0 es a medias."""
        return self._ancho_hoja

    @Slot(float, float)
    def fijarAnchos(self, indice: float, margen: float) -> None:
        """Lo que quien lee arrastró en los bordes de los paneles; se recuerda."""
        if indice > 0:
            self._ancho_indice = round(indice)
            self._ajustes.setValue("vista/anchoIndice", self._ancho_indice)
        if margen > 0:
            self._ancho_margen = round(margen)
            self._ajustes.setValue("vista/anchoMargen", self._ancho_margen)

    @Slot(float)
    def fijarAnchoHoja(self, ancho: float) -> None:
        """El reparto entre la hoja y su texto en la vista en paralelo; se recuerda."""
        if ancho <= 0 or round(ancho) == self._ancho_hoja:
            return
        self._ancho_hoja = round(ancho)
        self._ajustes.setValue("vista/anchoHoja", self._ancho_hoja)

    @Property(bool, notify=vistaCambiada)
    def verIndice(self):
        return self._ver_indice

    @Property(bool, notify=vistaCambiada)
    def verMargen(self):
        return self._ver_margen

    @Slot(bool)
    def fijarVerIndice(self, v: bool) -> None:
        self._ver_indice = bool(v)
        self._ajustes.setValue("vista/verIndice", "true" if v else "false")
        self.vistaCambiada.emit()

    @Slot(bool)
    def fijarVerMargen(self, v: bool) -> None:
        self._ver_margen = bool(v)
        self._ajustes.setValue("vista/verMargen", "true" if v else "false")
        self.vistaCambiada.emit()

    @Property(str, notify=vistaCambiada)
    def modoIndice(self):
        return self._modo_indice if self._modo_indice in ("indice", "miniaturas") else "indice"

    @Slot(str)
    def fijarModoIndice(self, modo: str) -> None:
        if modo in ("indice", "miniaturas") and modo != self._modo_indice:
            self._modo_indice = modo
            self._ajustes.setValue("vista/modoIndice", modo)
            self.vistaCambiada.emit()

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


def _ultima_sincronia() -> str:
    """La hora de la última sincronía de la base con KOReader, Zotero, Okular o Yachay («10:00»; otro día, «18/11 10:00»)."""
    try:
        from nawinchay_app import estantes
        base, _c, _b = entorno.lectura_base()
        with base.lector() as c:
            if c is None:
                return ""
            f = c.execute("SELECT max(momento) FROM corridas WHERE origen IN ('koreader', 'zotero', 'okular', 'yachay')").fetchone()
        return estantes.hora_local(f[0]) if f and f[0] else ""
    except Exception:
        return ""


def _contexto(texto: str, inicio: int, fin: int, n: int = 40) -> str:
    """El hallazgo con un poco de lo que lo rodea, en una línea («…lo de antes [el hallazgo] lo de después…»)."""
    antes = " ".join(texto[max(0, inicio - n):inicio].split())
    despues = " ".join(texto[fin:fin + n].split())
    return f"…{antes} {' '.join(texto[inicio:fin].split())} {despues}…".strip()


def _fragmento(xpointer) -> int | None:
    """El capítulo (el índice de `DocFragment`) de un xpointer de crengine, o None."""
    m = re.match(r"^/body/DocFragment\[(\d+)\]", xpointer or "") if isinstance(xpointer, str) else None
    return int(m.group(1)) if m else None


def _quitar_fondos(doc) -> None:
    """Quita los fondos (las glosas pintadas antes) fragmento por fragmento, sin tocar el resto del formato (negritas,
    anclas de los nodos).

    **Dos pasadas, y no es por gusto**: escribir en el documento mientras se recorren sus fragmentos invalida el
    recorrido y Qt se cae (se vio al pintar el pasaje de la voz, que parte los fragmentos en cualquier posición y deja
    muchos pequeños: `tests/test_inmersivo.py`). Primero se apunta qué despintar y después se despinta."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextCursor

    porDespintar = []
    bloque = doc.begin()
    while bloque.isValid():
        it = bloque.begin()
        while not it.atEnd():
            fr = it.fragment()
            if fr.isValid() and fr.charFormat().background().style() != Qt.BrushStyle.NoBrush:
                formato = fr.charFormat()
                formato.clearBackground()
                porDespintar.append((fr.position(), fr.length(), formato))
            it += 1
        bloque = bloque.next()
    for posicion, largo, formato in porDespintar:
        c = QTextCursor(doc)
        c.setPosition(posicion)
        c.setPosition(posicion + largo, QTextCursor.MoveMode.KeepAnchor)
        c.setCharFormat(formato)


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
