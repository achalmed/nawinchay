"""nawinchay_app/aplicacion.py — arma Ñawinchay: la aplicación (gui_comun.nucleo), los controladores (biblioteca y lector),
el registro de acciones (menú, barra, paleta y atajos: la barra de menú es la única que los registra) y carga
`qml/Main.qml` sobre `GuiComun.VentanaBase`.

Dos vistas en la misma ventana: **Biblioteca** (lo que se está leyendo en cualquier lector, según la base de lectura, y
lo abierto aquí) y **Lectura** (el índice, la hoja o el capítulo, las glosas al margen y la cinta de la lectura). Toda
operación existe una sola vez, aquí, en `Acciones`. Anotar escribe en el diario del libro; F5 simula el volcado a la
base de lectura y Ctrl+Intro lo aplica tras confirmar (además corre solo, simulado antes, 15 s después del último
cambio y al cerrar el libro; se apaga en Ajustes). Python no construye interfaz; QML no escribe nada por su cuenta.
"""

from __future__ import annotations

from pathlib import Path

from gui_comun.acciones import Acciones, StandardKey
from gui_comun.consola import Consola
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import Property, QObject, Signal, Slot
from gui_comun.tareas import Tareas

from nawinchay_app.anotaciones import INTENCIONES
from nawinchay_app.controladores.biblioteca import Biblioteca
from nawinchay_app.controladores.diccionario import Definidor
from nawinchay_app.controladores.estadisticas import Estadisticas
from nawinchay_app.controladores.estudio import Estudio
from nawinchay_app.controladores.fichador import Fichador
from nawinchay_app.controladores.cuaderno import Cuaderno
from nawinchay_app.controladores.guia import Guia
from nawinchay_app.controladores.lector import Lector
from nawinchay_app.controladores.voz import Voz

APP_DIR = Path(__file__).resolve().parent
QML_DIR = APP_DIR / "qml"
RECURSOS_DIR = APP_DIR / "recursos"
APP_ID = "nawinchay"
NOMBRE = "Ñawinchay"
APP_VERSION = "0.1.0"
ORG_NAME = "EdisonAchalma"
APP_NAME = "Nawinchay"
DESCRIPCION = ("El lector del ecosistema: PDF y EPUB con las anotaciones de todos los lectores (KOReader, Zotero, Okular, "
               "Yachay y lo anotado aquí) en un solo margen. Lo que se anota va a la base de lectura de Biblioteca Studio, "
               "la fuente única de subrayados, notas, progreso y horas, y desde ella vuelve a los demás lectores.")
ACENTO = "teal"                            # el icono del lanzador: la única marca del studio
VISTAS = (("biblioteca", "Biblioteca", "folder-library"), ("lectura", "Lectura", "document-preview"))
PANELES = (("glosas", "Glosas"), ("pasadas", "Pasadas"), ("obra", "Obra"), ("repaso", "Repaso"), ("lectura", "Horas"), ("guia", "Guía"), ("plan", "Plan"))


def datos_lanzador() -> dict:
    return dict(app_id=APP_ID, nombre=NOMBRE, comentario="Leer PDF y EPUB y anotar en la base de lectura del ecosistema",
                orden=["/usr/bin/python3", str(APP_DIR.parent / "main.py")],
                logo_svg=(RECURSOS_DIR / "marca.svg").read_text(encoding="utf-8"), acento=ACENTO,
                categorias="Office;Viewer;Education;", palabras="leer;pdf;epub;subrayar;anotar;fichas;lectura;",
                archivos=True, mimetypes="application/pdf;application/epub+zip;text/markdown;")


class Espacio(QObject):
    """La vista visible (Biblioteca o Lectura), el resumen de la barra de estado y los avisos hacia la ventana."""

    vistaCambiada = Signal()
    panelCambiado = Signal()
    resumenCambiado = Signal()
    aviso = Signal(str, str)
    pedir = Signal(str, "QVariantMap")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._vista = "biblioteca"
        self._panel = "glosas"
        self._resumen = ""

    @Property(str, notify=vistaCambiada)
    def vista(self):
        return self._vista

    @Property(int, notify=vistaCambiada)
    def indiceVista(self):
        return [n for n, *_r in VISTAS].index(self._vista)

    @Property("QVariantList", constant=True)
    def vistas(self):
        return [{"nombre": n, "texto": t, "icono": i} for n, t, i in VISTAS]

    @Slot(str)
    def fijarVista(self, nombre: str) -> None:
        if nombre != self._vista and nombre in [n for n, *_r in VISTAS]:
            self._vista = nombre
            self.vistaCambiada.emit()

    @Slot(int)
    def fijarVistaPorIndice(self, i: int) -> None:
        if 0 <= i < len(VISTAS):
            self.fijarVista(VISTAS[i][0])

    @Property(str, notify=panelCambiado)
    def panel(self):
        return self._panel

    @Property(int, notify=panelCambiado)
    def indicePanel(self):
        return [n for n, _t in PANELES].index(self._panel)

    @Property("QVariantList", constant=True)
    def paneles(self):
        return [{"nombre": n, "texto": t} for n, t in PANELES]

    @Slot(str)
    def fijarPanel(self, nombre: str) -> None:
        if nombre != self._panel and nombre in [n for n, _t in PANELES]:
            self._panel = nombre
            self.panelCambiado.emit()

    @Slot(int)
    def fijarPanelPorIndice(self, i: int) -> None:
        if 0 <= i < len(PANELES):
            self.fijarPanel(PANELES[i][0])

    @Property(str, notify=resumenCambiado)
    def resumen(self):
        return self._resumen

    def fijarResumen(self, texto: str) -> None:
        if texto != self._resumen:
            self._resumen = texto
            self.resumenCambiado.emit()


def construir(app: Aplicacion, libro_inicial: str = "", motor_voz=None, mesa_inicial: str = "") -> dict:
    """Crea controladores y acciones y los expone al QML. Devuelve lo creado (para las pruebas y las capturas).

    `motor_voz` sustituye el motor de la voz: lo usan las capturas, que necesitan la voz «andando» sin motor
    instalado y sin que suene nada (`capturar.py --voz`). `mesa_inicial` abre la Biblioteca en una mesa de trabajo —la de un
    escrito o una guardada (`--mesa`)—, que se fija cuando la biblioteca termine de leerse."""
    consola = Consola()
    tareas = Tareas(consola)
    espacio = Espacio()
    biblioteca = Biblioteca(tareas)
    lector = Lector()
    fichador = Fichador(lector, tareas)
    estudio = Estudio(lector)
    estadisticas = Estadisticas(lector)
    guia = Guia(lector, estudio)
    cuaderno = Cuaderno(lector, fichador)
    definidor = Definidor(lector)
    voz = Voz(lector, motor=motor_voz)
    acciones = Acciones()
    acciones.estandar(NOMBRE, paneles=False)
    pedir = lambda que, **datos: (lambda *_: espacio.pedir.emit(que, datos))       # noqa: E731

    def abrir(ruta: str) -> None:
        if lector.abrir(ruta):
            espacio.fijarVista("lectura")
            biblioteca.recargar()

    def abrir_con(ruta: str, que: dict) -> None:
        """Abrir desde la Biblioteca con algo que hacer: un panel (repaso, glosas, obra), una glosa, o donde va otro lector."""
        if not lector.abrir(ruta):
            return
        espacio.fijarVista("lectura")
        if que.get("panel"):
            espacio.fijarPanel(que["panel"])
            espacio.pedir.emit("panel", {})
        if que.get("glosa"):
            lector.irAGlosa(que["glosa"])
        elif que.get("hoja") and lector.formato == "pdf":
            lector.irAHoja(int(que["hoja"]))
        elif que.get("fraccion"):
            lector.irAFraccion(float(que["fraccion"]))
        biblioteca.recargar()

    biblioteca.abrirRuta.connect(abrir)
    biblioteca.abrirCon.connect(abrir_con)
    biblioteca.abrirFuera.connect(lambda programa, ruta: _abrir_con("dolphin", "--select", ruta) if programa == "dolphin"
                                  else _abrir_con(programa, ruta))

    # --- Archivo
    acciones.registrar("archivo.abrir", "&Abrir…", "document-open", StandardKey.Open, "Archivo", al_disparar=pedir("abrir"),
                       descripcion="Un PDF, un EPUB o un Markdown, con el diálogo de archivos del escritorio")
    acciones.registrar("archivo.mesa_nueva", "&Nueva mesa de trabajo…", "folder-new", None, "Archivo",
                       al_disparar=pedir("mesa"),
                       descripcion="Una mesa de trabajo nueva: el puñado de obras que un trabajo tiene sobre el escritorio")
    acciones.registrar("archivo.mesa_borrar", "&Borrar esta mesa de trabajo…", "edit-delete", None, "Archivo",
                       habilitada=False, operacion="eliminacion", confirmar=True,
                       consecuencias=biblioteca.consecuencias_borrar_mesa,
                       al_disparar=lambda *_: biblioteca.borrarMesa(biblioteca.mesaAbierta),
                       descripcion="Borra la mesa de trabajo que se está mirando; los libros no se tocan")
    acciones.registrar("archivo.cerrar", "&Cerrar el libro", "document-close", StandardKey.Close, "Archivo", habilitada=False,
                       al_disparar=lambda *_: (lector.cerrar(), espacio.fijarVista("biblioteca"), biblioteca.recargar()),
                       descripcion="Guarda dónde quedó y vuelca lo pendiente a la base de lectura")
    acciones.registrar("archivo.okular", "Abrir en &Okular", "okular", None, "Archivo", habilitada=False,
                       al_disparar=lambda *_: _abrir_con("okular", lector.ruta),
                       descripcion="Formularios, firmas digitales y sellos siguen en Okular; sus anotaciones vuelven a la base")
    acciones.registrar("archivo.koreader", "Abrir en &KOReader", "koreader", None, "Archivo", habilitada=False,
                       al_disparar=lambda *_: _abrir_con("koreader", lector.ruta),
                       descripcion="Leer en KOReader (PDF o EPUB); sus subrayados y su avance vuelven a la base de lectura")
    acciones.registrar("archivo.carpeta", "Mostrar en &Dolphin", "system-file-manager", None, "Archivo", habilitada=False,
                       al_disparar=lambda *_: _abrir_con("dolphin", "--select", lector.ruta))
    # --- Ver
    for i, (nombre, texto, icono) in enumerate(VISTAS, start=1):
        acciones.registrar(f"ver.{nombre}", f"&{i} {texto}", icono, f"Ctrl+{i}", "Ver", marcable=True,
                           al_disparar=lambda *_, n=nombre: espacio.fijarVista(n))
    acciones.registrar("ver.solo_hoja", "Glosas de esta &hoja", "view-filter", "Ctrl+Shift+H", "Ver", marcable=True,
                       al_disparar=lambda *_: lector.fijarSoloHoja(not lector.soloHoja),
                       descripcion="El margen muestra solo las glosas de la hoja (o el capítulo) que se está leyendo")
    for i, (nombre, texto) in enumerate(PANELES, start=1):
        acciones.registrar(f"ver.panel.{nombre}", f"Panel: &{texto}", "view-split-left-right", f"Ctrl+Alt+{i}", "Ver", marcable=True,
                           al_disparar=lambda *_, n=nombre: (espacio.fijarPanel(n), espacio.fijarVista("lectura") if lector.abierto else None))
    acciones.registrar("ver.indice", "&Índice o miniaturas", "view-sidetree", "F9", "Ver", marcable=True, marcada=lector.verIndice,
                       al_disparar=lambda *_: lector.fijarVerIndice(not lector.verIndice),
                       descripcion="El panel de la izquierda: el índice, las hojas o las miniaturas (su borde se arrastra)")
    acciones.registrar("ver.margen", "&Margen", "view-right-new", "F8", "Ver", marcable=True, marcada=lector.verMargen,
                       al_disparar=lambda *_: lector.fijarVerMargen(not lector.verMargen),
                       descripcion="El margen: glosas, pasadas, obra, repaso, lectura y guía (su borde se arrastra)")
    acciones.registrar("ver.texto", "Leer la hoja como &texto", "view-list-text", "Ctrl+T", "Ver", marcable=True,
                       marcada=lector.vistaPdf == "texto",
                       al_disparar=lambda *_: lector.fijarVistaPdf("hoja" if lector.vistaPdf == "texto" else "texto"),
                       descripcion="La hoja del PDF como texto que fluye, para usar «Aa», la voz y el enfoque de línea; no "
                                   "convierte el archivo y lo que se anota se ancla en sus rectángulos de siempre")
    acciones.registrar("ver.paralelo", "La hoja y su texto en &paralelo", "view-split-left-right", "Ctrl+Shift+T", "Ver",
                       marcable=True, marcada=lector.vistaPdf == "paralelo",
                       al_disparar=lambda *_: lector.fijarVistaPdf("hoja" if lector.vistaPdf == "paralelo" else "paralelo"),
                       descripcion="Las dos a la vez, lado a lado: se lee por el texto y se mira la hoja impresa, que es "
                                   "por donde se cita; van juntas porque las dos enseñan la misma hoja")
    acciones.registrar("ver.doble", "&Dos hojas lado a lado", "view-dual-symbolic", None, "Ver", marcable=True, marcada=lector.dobleHoja,
                       al_disparar=lambda *_: lector.fijarDobleHoja(not lector.dobleHoja), descripcion="En un PDF, una hoja o dos")
    acciones.registrar("ver.ajustar_ancho", "Ajustar al &ancho", "zoom-fit-width", "Ctrl+0", "Ver", al_disparar=lambda *_: lector.fijarZoom(0))
    acciones.registrar("ver.ajustar_hoja", "Ver la &hoja entera", "zoom-fit-page", "Ctrl+Shift+0", "Ver", al_disparar=lambda *_: lector.fijarZoom(-1))
    acciones.registrar("ver.letra_mas", "Letra más &grande", "zoom-in", StandardKey.ZoomIn, "Ver",
                       al_disparar=lambda *_: (lector.fijarTamanoLetra(lector.tamanoLetra + 1), espacio.pedir.emit("zoom", {"paso": 1})))
    acciones.registrar("ver.letra_menos", "Letra más &pequeña", "zoom-out", StandardKey.ZoomOut, "Ver",
                       al_disparar=lambda *_: (lector.fijarTamanoLetra(lector.tamanoLetra - 1), espacio.pedir.emit("zoom", {"paso": -1})))
    # --- Ir
    acciones.registrar("ir.siguiente", "&Siguiente hoja o capítulo", "go-next", "Ctrl+PgDown", "Ir", habilitada=False,
                       al_disparar=lambda *_: lector.paso(1))
    acciones.registrar("ir.anterior", "&Anterior hoja o capítulo", "go-previous", "Ctrl+PgUp", "Ir", habilitada=False,
                       al_disparar=lambda *_: lector.paso(-1))
    acciones.registrar("ir.hoja", "&Ir a la hoja o al capítulo…", "go-jump", "Ctrl+G", "Ir", habilitada=False,
                       al_disparar=pedir("ir"))
    acciones.registrar("ir.buscar", "&Buscar en el libro…", "edit-find", StandardKey.Find, "Ir", habilitada=False,
                       al_disparar=pedir("buscar"),
                       descripcion="Cada aparición en el libro entero; el hallazgo queda seleccionado para anotarlo o ficharlo")
    # --- Anotar
    for i, (clave, texto, _color) in enumerate(INTENCIONES, start=1):
        acciones.registrar(f"anotar.{clave}", f"Anotar como &{texto.lower()}", "draw-highlight", f"Alt+{i}", "Anotar", habilitada=False,
                           al_disparar=lambda *_, c=clave: lector.anotar(c),
                           descripcion=f"La selección, como {texto.lower()}; queda en el diario del libro y va a la base de lectura")
    acciones.registrar("anotar.resaltar", "&Resaltar con la intención elegida", "draw-highlight", "Ctrl+H", "Anotar",
                       habilitada=False, al_disparar=lambda *_: lector.anotarActual(),
                       descripcion="La selección, con la intención de la barra de lectura")
    acciones.registrar("anotar.nota", "Anotar con &nota…", "document-edit", "Ctrl+Alt+N", "Anotar", habilitada=False,
                       al_disparar=pedir("nota"), descripcion="La selección con una nota propia (la intención se elige en el diálogo)")
    acciones.registrar("anotar.fichar", "&Fichar…", "document-new", "Ctrl+Alt+F", "Anotar", habilitada=False,
                       al_disparar=lambda *_: fichador.preparar("textual"),
                       descripcion="Una ficha textual o de paráfrasis del pasaje, con su página impresa, en un escrito (simula y luego guarda)")
    acciones.registrar("anotar.definir", "&Definir la palabra", "accessories-dictionary", "Ctrl+Alt+D", "Anotar", habilitada=False,
                       al_disparar=lambda *_: definidor.definir(),
                       descripcion="En los diccionarios StarDict de KOReader; sin ellos, en el DLE de la RAE o en Wikipedia")
    for clave, texto, icono, atajo in (("explicar", "Guía: e&xplicar el pasaje", "help-hint", "Ctrl+Alt+E"),
                                       ("vocabulario", "Guía: las &palabras desconocidas", "accessories-dictionary", None),
                                       ("otra_lengua", "Guía: leer en &inglés u otra lengua", "preferences-desktop-locale", None),
                                       ("parrafo", "Guía: este pá&rrafo (predecir, preguntar, aclarar)", "view-list-text", None)):
        acciones.registrar(f"guia.{clave}", texto, icono, atajo, "Anotar", habilitada=False,
                           al_disparar=lambda *_, c=clave: guia.rapida(c),
                           descripcion="Copia el prompt de esa técnica sobre el pasaje seleccionado; la Guía queda a la vista para pegar la respuesta")
    acciones.registrar("anotar.copiar", "&Copiar el pasaje con su página", "edit-copy", "Ctrl+Shift+C", "Anotar", habilitada=False,
                       al_disparar=pedir("copiar"))
    # --- Voz (el Lector inmersivo): leer en voz alta el libro de flujo, frase a frase
    acciones.registrar("voz.alternar", "&Leer en voz alta", "media-playback-start", "F7", "Voz", habilitada=False,
                       al_disparar=lambda *_: voz.alternar(),
                       descripcion="Lee el capítulo desde el pasaje seleccionado (o desde donde va), resaltando la frase que suena; "
                                   "con la voz andando, la pausa")
    acciones.registrar("voz.desde", "Leer desde &aquí", "media-playback-start", None, "Voz", habilitada=False,
                       al_disparar=lambda *_: voz.leerSeleccion(),
                       descripcion="Empieza a leer en voz alta en el pasaje seleccionado")
    acciones.registrar("voz.detener", "&Callar la voz", "media-playback-stop", "Shift+F7", "Voz", habilitada=False,
                       al_disparar=lambda *_: voz.detener())
    acciones.registrar("voz.anterior", "Frase a&nterior", "media-skip-backward", "Ctrl+Shift+PgUp", "Voz", habilitada=False,
                       al_disparar=lambda *_: voz.saltar(-1))
    acciones.registrar("voz.siguiente", "Frase si&guiente", "media-skip-forward", "Ctrl+Shift+PgDown", "Voz", habilitada=False,
                       al_disparar=lambda *_: voz.saltar(1))
    acciones.registrar("voz.capitulos", "Seguir en el capítulo si&guiente", "media-playlist-repeat", None, "Voz", marcable=True,
                       marcada=voz.seguirCapitulos, al_disparar=lambda *_: voz.fijarSeguirCapitulos(not voz.seguirCapitulos),
                       descripcion="Al acabar el capítulo, la voz sigue en el siguiente sin que nadie toque nada")
    # --- Lectura (la base)
    acciones.registrar("base.simular", "&Simular el volcado", "system-run", StandardKey.Refresh, "Lectura", habilitada=False,
                       al_disparar=lambda *_: lector.simularVolcado(),
                       descripcion="Qué se escribiría en la base de lectura (en una copia en memoria: no escribe nada)")
    acciones.registrar("base.volcar", "&Volcar a la base de lectura…", "document-save", "Ctrl+Return", "Lectura", habilitada=False,
                       al_disparar=lambda *_: lector.volcar(False), operacion="escritura", confirmar=True,
                       consecuencias=lector.consecuencias_volcado,
                       descripcion="Escribe lo anotado aquí en la base de lectura, tras el respaldo verificado de la puerta")
    acciones.registrar("base.releer", "&Releer la base", "view-refresh", "F6", "Lectura", habilitada=False, al_disparar=lambda *_: lector.releerBase(),
                       descripcion="Vuelve a leer las glosas y el progreso de todos los lectores")
    acciones.registrar("guia.copiar", "Copiar el prompt de la &guía", "edit-copy", "Ctrl+Alt+G", "Lectura", habilitada=False,
                       al_disparar=lambda *_: guia.copiarPrompt(),
                       descripcion="La técnica de lectura guiada elegida en el panel Guía, con la unidad y lo escrito por usted")
    acciones.registrar("guia.pegar", "&Pegar la respuesta de la IA en la guía", "edit-paste", None, "Lectura", habilitada=False,
                       al_disparar=lambda *_: guia.pegarDeLaIa(),
                       descripcion="Queda con su sesión en el diario del libro, marcada como de la IA y por cotejar")
    acciones.registrar("base.auto", "Volcar &solo (15 s después de anotar)", "chronometer", None, "Lectura", marcable=True,
                       marcada=lector.volcarSolo, al_disparar=lambda *_: lector.fijarVolcarSolo(not lector.volcarSolo))

    acciones.definir_menus([
        ("&Archivo", ["archivo.abrir", "archivo.cerrar", "|", "archivo.okular", "archivo.koreader", "archivo.carpeta", "|", "app.salir"]),
        ("&Ver", [f"ver.{n}" for n, *_r in VISTAS] + ["|"] + [f"ver.panel.{n}" for n, _t in PANELES] + ["ver.solo_hoja", "|", "ver.indice", "ver.margen", "|", "ver.texto", "ver.letra_mas", "ver.letra_menos", "ver.ajustar_ancho", "ver.ajustar_hoja", "ver.doble", "|", "ventana.pantalla_completa"]),
        ("&Ir", ["ir.siguiente", "ir.anterior", "ir.hoja", "|", "ir.buscar"]),
        ("A&notar", ["anotar.resaltar", "|"] + [f"anotar.{c}" for c, *_r in INTENCIONES] + ["|", "anotar.nota", "anotar.fichar", "anotar.definir", "anotar.copiar", "|"] + [f"guia.{c}" for c in ("explicar", "vocabulario", "otra_lengua", "parrafo")]),
        ("&Lectura", ["base.simular", "base.volcar", "base.releer", "|", "base.auto", "|", "guia.copiar", "guia.pegar"]),
        ("&Voz", ["voz.alternar", "voz.desde", "voz.detener", "|", "voz.anterior", "voz.siguiente", "|", "voz.capitulos"]),
        ("&Herramientas", ["ventana.paleta"]),
        ("A&justes", ["app.ajustes"]),
        ("Ay&uda", ["app.acerca"]),
    ])
    acciones.definir_barra(["archivo.abrir", "|", "base.simular", "base.volcar"])

    def entradas_paleta(texto: str) -> list[dict]:
        salida = [{"nombre": f"rec.{i}", "texto": f"Abrir: {r['titulo']}", "grupo": "Recientes", "icono": "document-open-recent",
                   "ejecutar": lambda r=r: abrir(r["ruta"])} for i, r in enumerate(biblioteca.recientes) if r.get("existe")]
        salida += [{"nombre": f"cap.{e['capitulo']}.{i}", "texto": f"Ir a: {e['titulo']}", "grupo": "Índice", "icono": "go-jump",
                    "ejecutar": lambda n=e["capitulo"]: lector.irACapitulo(n)} for i, e in enumerate(lector.indice[:400])]
        return salida
    acciones.anadir_fuente(entradas_paleta)

    def disponibilidad():
        abierto = lector.abierto
        for nombre in ("archivo.cerrar", "archivo.carpeta", "ir.siguiente", "ir.anterior", "ir.hoja", "ir.buscar", "base.simular", "base.releer"):
            acciones.habilitar(nombre, abierto)
        acciones.habilitar("archivo.okular", abierto and lector.formato == "pdf")
        acciones.habilitar("archivo.koreader", abierto and lector.formato in ("pdf", "epub"))
        acciones.habilitar("guia.copiar", abierto)
        acciones.habilitar("guia.pegar", abierto)
        acciones.habilitar("base.volcar", abierto and lector.pendiente)
        acciones.habilitar("archivo.mesa_borrar", bool(biblioteca.mesaAbierta))
        for nombre in ("voz.alternar", "voz.detener", "voz.anterior", "voz.siguiente"):
            acciones.habilitar(nombre, voz.utilizable)      # solo con motor y un libro de flujo abierto
        acciones.habilitar("voz.desde", voz.utilizable and lector.haySeleccion)
        acciones.marcar("voz.capitulos", voz.seguirCapitulos)
        for c, *_r in INTENCIONES:
            acciones.habilitar(f"anotar.{c}", lector.haySeleccion)
        acciones.habilitar("anotar.nota", lector.haySeleccion)
        acciones.habilitar("anotar.resaltar", lector.haySeleccion)
        acciones.habilitar("anotar.fichar", lector.haySeleccion)
        acciones.habilitar("anotar.definir", lector.haySeleccion)
        acciones.habilitar("anotar.copiar", lector.haySeleccion)
        for c in ("explicar", "vocabulario", "otra_lengua", "parrafo"):
            acciones.habilitar(f"guia.{c}", lector.haySeleccion)
        acciones.marcar("ver.solo_hoja", lector.soloHoja)
        acciones.marcar("ver.indice", lector.verIndice)
        acciones.marcar("ver.margen", lector.verMargen)
        acciones.marcar("ver.doble", lector.dobleHoja)
        for nombre in ("ver.doble", "ver.ajustar_ancho", "ver.ajustar_hoja"):
            acciones.habilitar(nombre, abierto and lector.enHoja)
        for nombre in ("ver.texto", "ver.paralelo"):
            acciones.habilitar(nombre, abierto and lector.formato == "pdf")
        acciones.marcar("ver.texto", lector.vistaPdf == "texto")
        acciones.marcar("ver.paralelo", lector.vistaPdf == "paralelo")
        acciones.marcar("base.auto", lector.volcarSolo)
        for n, *_r in VISTAS:
            acciones.marcar(f"ver.{n}", n == espacio.vista)
        for n, _t in PANELES:
            acciones.marcar(f"ver.panel.{n}", n == espacio.panel)

    def resumen():
        if lector.abierto:
            espacio.fijarResumen(" · ".join(x for x in (lector.titulo, lector.lugar, lector.estadoBase) if x))
        else:
            espacio.fijarResumen(biblioteca.resumen)

    for senal in (lector.cambiado, lector.seleccionCambiada, lector.glosasCambiadas, lector.baseCambiada, lector.ajustesCambiados, lector.vistaCambiada, espacio.vistaCambiada,
                  espacio.panelCambiado, voz.estadoCambiado, voz.ajustesCambiados, biblioteca.cambiado):
        senal.connect(disponibilidad)
    for senal in (lector.cambiado, lector.posicionCambiada, lector.baseCambiada, biblioteca.cambiado):
        senal.connect(resumen)
    lector.aviso.connect(espacio.aviso)
    biblioteca.aviso.connect(espacio.aviso)
    fichador.aviso.connect(espacio.aviso)
    estudio.aviso.connect(espacio.aviso)
    guia.aviso.connect(espacio.aviso)
    cuaderno.aviso.connect(espacio.aviso)
    voz.aviso.connect(espacio.aviso)
    definidor.consultada.connect(guia.registrarConsulta)
    guia.irAPanel.connect(lambda n: (espacio.fijarPanel(n), espacio.pedir.emit("panel", {})))
    biblioteca.recargar()
    disponibilidad()
    resumen()

    piezas = dict(consola=consola, tareas=tareas, espacio=espacio, biblioteca=biblioteca, lector=lector, fichador=fichador,
                  estudio=estudio, guia=guia, cuaderno=cuaderno, estadisticas=estadisticas, definidor=definidor, voz=voz,
                  acciones=acciones)
    for nombre, objeto in piezas.items():
        app.exponer(nombre, objeto)
    app.exponer("descripcionStudio", DESCRIPCION)
    app.app.aboutToQuit.connect(voz.detener)                 # nada de una voz hablando sola al salir
    app.app.aboutToQuit.connect(lector.cerrar)               # lo pendiente se vuelca al salir
    from nawinchay_app import guia as _gu
    app.app.aboutToQuit.connect(_gu.vaciar_para_ia)           # los PDF por partes para la IA son de usar y tirar
    lector.cambiado.connect(lambda: None if lector.abierto else _gu.vaciar_para_ia())
    app._piezas = piezas
    if mesa_inicial:
        biblioteca.fijarMesa(mesa_inicial)
    if libro_inicial:
        abrir(libro_inicial)
    return piezas


def _abrir_con(programa: str, *args: str) -> None:
    from gui_comun.qt import QProcess

    QProcess.startDetached(programa, [a for a in args if a])


def argumentos(argv: list[str]) -> tuple[str, str]:
    """(libro, mesa) de la línea de órdenes: el primer argumento posicional y el valor de «--mesa <mesa>» (o
    «--mesa=<mesa>»). El valor de `--mesa` no es el libro, aunque no empiece por «-»."""
    libro, mesa, i = "", "", 0
    while i < len(argv):
        a = argv[i]
        if a == "--mesa":
            mesa, i = (argv[i + 1] if i + 1 < len(argv) else ""), i + 2
            continue
        if a.startswith("--mesa="):
            mesa = a[len("--mesa="):]
        elif not a.startswith("-") and not libro:
            libro = a
        i += 1
    return libro, mesa


def main(argv: list[str]) -> int:
    from gui_comun import lanzador
    atendido = lanzador.desde_main(argv, **datos_lanzador())         # --instalar-lanzador / --quitar-lanzador
    if atendido is not None:
        return atendido
    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    libro, mesa = argumentos(argv)
    construir(app, libro, mesa_inicial=mesa)
    return app.ejecutar(QML_DIR / "Main.qml", humo="--smoke" in argv)
