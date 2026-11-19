"""controladores/diccionario.py — «Definir» (Ctrl+Alt+D): la palabra seleccionada en los diccionarios StarDict de KOReader
o, sin ellos, en el DLE de la RAE y en Wikipedia (en el navegador; solo https)."""

from __future__ import annotations

from gui_comun.qt import Property, QDesktopServices, QObject, QUrl, Signal, Slot

from nawinchay_app import diccionario


class Definidor(QObject):
    cambiado = Signal()
    pedirDialogo = Signal()
    consultada = Signal(str)            # la palabra buscada: la Guía la recuerda para la técnica de vocabulario

    def __init__(self, lector, parent=None):
        super().__init__(parent)
        self.lector = lector
        self._r: dict = {}

    @Property("QVariantMap", notify=cambiado)
    def resultado(self):
        return self._r

    @Slot()
    def definir(self) -> None:
        if not self.lector.haySeleccion:
            return
        self._r = diccionario.definir(self.lector.seleccionTexto)
        self.consultada.emit(self.lector.seleccionTexto)
        self.cambiado.emit()
        self.pedirDialogo.emit()

    @Slot(str)
    def abrirWeb(self, url: str) -> None:
        if url.startswith("https://"):
            QDesktopServices.openUrl(QUrl(url))
