"""controladores/voz.py — leer en voz alta el libro de flujo, con el pasaje que suena resaltado en su sitio.

Lo que hay debajo (decisiones §2.14): `QTextToSpeech` sobre `speechd`, el único motor de esta máquina, **no da la
posición de la palabra** (no declara `WordByWordProgress` y nunca emite `sayingWord`), así que se dice y se resalta
**frase a frase** (`nawinchay_app.voz.trocear`). Encadenar frases no deja hueco audible, y la pausa de speechd está
rota, de modo que la pausa se hace aquí: se calla el motor y se recuerda el tramo.

El resaltado no busca nada: las posiciones de un `Tramo` son las del `QTextDocument` del capítulo, y las pinta
`Lector.pintarVoz` con el mismo mecanismo que las glosas (cambia el formato en su lugar, sin recargar el texto).

El motor vive detrás de `MotorQt`, un adaptador que deja una sola señal, `terminado` («la locución acabó sola»), y se
come el enum de estados y la cuenta de quién la cortó. Así la máquina de reproducción se prueba con un motor falso, sin
audio y sin pantalla (`tests/test_voz.py`).

Escuchar es leer: mientras la voz suena, el reloj de la lectura cuenta y el avance sigue a la frase que se dice (no al
vaivén del desplazamiento, que el `Flickable` deja de vigilar), y con la ventana en segundo plano el reloj **no** se
detiene, porque se puede escuchar un libro sin mirarlo.
"""

from __future__ import annotations

from gui_comun.qt import Property, QObject, QSettings, Signal, Slot

from nawinchay_app import voz as nv

VELOCIDADES = ((-0.6, "Muy lenta"), (-0.3, "Lenta"), (0.0, "Normal"), (0.3, "Rápida"), (0.6, "Muy rápida"))
IDIOMAS = ("es_ES", "es_419", "es")        # lo que speechd ofrece en español, por orden de preferencia
FALTA = ("Falta el motor de voz. Instale:  sudo apt install qt6-speech-speechd-plugin python3-pyside6.qttexttospeech\n"
         "(el plugin no viene con libqt6texttospeech6; sin él no hay ningún motor)")


class MotorQt(QObject):
    """`QTextToSpeech` con una sola señal útil: `terminado`, que es «la locución acabó sola» (no «la cortamos»)."""

    terminado = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tts = None
        self._listo = None
        self._sonando = None
        self._hablo = False          # ¿sonó algo desde el último `decir`? Solo entonces un Ready es «acabó sola»
        self.motivo = ""
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
        except ImportError:
            self.motivo = FALTA
            return
        motores = QTextToSpeech.availableEngines()
        if not motores:
            self.motivo = FALTA
            return
        self._tts = QTextToSpeech(motores[0], self)
        self._listo = QTextToSpeech.State.Ready
        self._sonando = QTextToSpeech.State.Speaking
        for nombre in IDIOMAS:                                 # el español que haya; si no, el que venga de fábrica
            calza = [l for l in self._tts.availableLocales() if l.name() == nombre]
            if calza:
                self._tts.setLocale(calza[0])
                break
        else:
            hispanas = [l for l in self._tts.availableLocales() if l.name().startswith("es")]
            if hispanas:
                self._tts.setLocale(hispanas[0])
        self._tts.stateChanged.connect(self._al_cambiar)

    def _al_cambiar(self, estado) -> None:
        """Un `Ready` solo es «acabó sola» si antes hubo locución de verdad.

        speechd avisa **tarde**: el `stop` implícito de un `decir` que corta una frase en curso llega como `Ready`
        cuando ya se está diciendo la siguiente. Un indicador que se baja a mano justo después del `stop` no lo
        atrapa, y ese `Ready` tardío se tomaba por el fin de la frase: se avanzaba a la siguiente, el `decir`
        cortaba otra vez y el corte fabricaba el siguiente aviso. Cada frase sonaba un instante y la voz se iba
        sola libro adelante (el autor: «empezó a hablar como disco rayado y a leer todo sin parar»). Por eso no se
        mira un indicador sino el camino recorrido: sin `Speaking` por medio no hubo frase que terminar."""
        if estado == self._sonando:
            self._hablo = True
        elif estado == self._listo and self._hablo:
            self._hablo = False
            self.terminado.emit()

    @property
    def disponible(self) -> bool:
        return self._tts is not None

    def voces(self) -> list[str]:
        return [v.name() for v in self._tts.availableVoices()] if self._tts else []

    def fijar_voz(self, nombre: str) -> None:
        if not self._tts:
            return
        for v in self._tts.availableVoices():
            if v.name() == nombre:
                self._tts.setVoice(v)
                return

    def fijar_velocidad(self, v: float) -> None:
        if self._tts:
            self._tts.setRate(max(-1.0, min(1.0, float(v))))

    def decir(self, texto: str) -> None:
        if not self._tts:
            return
        self._hablo = False            # lo que suene desde aquí es esta frase, no la que acabamos de cortar
        self._tts.stop()
        self._tts.say(texto)

    def callar(self) -> None:
        if not self._tts:
            return
        self._hablo = False
        self._tts.stop()


class Voz(QObject):
    """Leer en voz alta: qué se dice, a qué velocidad, con qué voz y dónde va. Vale para un libro de flujo (EPUB y
    Markdown) y, desde §2.15, para un PDF leído como texto: la voz no sabe de formatos, pide `textoCapitulo` y encadena
    `unidad` con `unidades`, que son el capítulo o la hoja según el libro."""

    estadoCambiado = Signal()
    tramoCambiado = Signal()                   # el pasaje que suena: QML repinta y lo trae a la vista
    ajustesCambiados = Signal()
    aviso = Signal(str, str)

    def __init__(self, lector, motor=None, parent=None):
        super().__init__(parent)
        self._lector = lector
        self._rep = nv.Reproduccion()
        self._ajustes = QSettings()
        self._velocidad = float(self._ajustes.value("voz/velocidad", 0.0) or 0.0)
        self._voz = str(self._ajustes.value("voz/voz", "") or "")
        self._seguir_capitulos = str(self._ajustes.value("voz/seguirCapitulos", "true")).lower() != "false"
        self._motor = motor if motor is not None else MotorQt(self)
        self._texto = ""
        self._donde = -1                           # dónde está la banda del enfoque, si el QML lo ha dicho
        self._cadena_capitulo = False              # ¿la voz pidió el cambio de capítulo (para seguir sola)?
        self._motor.terminado.connect(self._al_terminar)
        lector.unidadCambiada.connect(self._al_cambiar_unidad)
        lector.cambiado.connect(self._al_cambiar_libro)
        if self._motor.disponible:
            self._motor.fijar_velocidad(self._velocidad)
            if self._voz:
                self._motor.fijar_voz(self._voz)

    # ------------------------------------------------------------------------------------------------ el material
    def _cargar(self) -> None:
        """El texto del capítulo en curso, troceado. Las posiciones son las del `QTextDocument`."""
        self._texto = self._lector.textoCapitulo
        self._rep.cargar(self._texto)

    def _al_cambiar_unidad(self) -> None:
        self._cargar()
        self._donde = -1                           # la banda vuelve arriba con el capítulo; lo dirá el QML al moverla
        if self._cadena_capitulo:                  # veníamos leyendo: se sigue sin que nadie toque nada
            self._cadena_capitulo = False
            self._arrancar(0)
        elif self._rep.activa:                     # lo movió quien lee mientras sonaba: se calla
            self.detener()

    def _al_cambiar_libro(self) -> None:
        self.detener()
        self._donde = -1
        self._cargar()

    # ---------------------------------------------------------------------------------------------- propiedades
    @Property(bool, constant=True)
    def disponible(self):
        return self._motor.disponible

    @Property(str, constant=True)
    def motivo(self):
        return "" if self._motor.disponible else getattr(self._motor, "motivo", FALTA)

    @Property(bool, notify=estadoCambiado)
    def utilizable(self):
        """Hay motor y algo que leer de corrido: un libro de flujo, o un PDF leído como texto (decisiones §2.15)."""
        return self._motor.disponible and self._lector.abierto and (self._lector.formato != "pdf" or self._lector.modoTexto)

    @Property(str, notify=estadoCambiado)
    def estado(self):
        return self._rep.estado

    @Property(bool, notify=estadoCambiado)
    def hablando(self):
        return self._rep.estado == nv.Reproduccion.HABLANDO

    @Property(bool, notify=estadoCambiado)
    def pausada(self):
        return self._rep.estado == nv.Reproduccion.PAUSADA

    @Property(bool, notify=estadoCambiado)
    def activa(self):
        return self._rep.activa

    @Property(int, notify=tramoCambiado)
    def tramoInicio(self):
        t = self._rep.tramo()
        return t.inicio if t else -1

    @Property(int, notify=tramoCambiado)
    def tramoFin(self):
        t = self._rep.tramo()
        return t.fin if t else -1

    @Property(str, notify=tramoCambiado)
    def tramoTexto(self):
        t = self._rep.tramo()
        return t.texto if t else ""

    @Property(float, notify=tramoCambiado)
    def progreso(self):
        return self._rep.progreso

    @Property(str, notify=tramoCambiado)
    def cuenta(self):
        """«frase 12 de 84», para la barra."""
        if not self._rep.tramos or self._rep.indice < 0:
            return ""
        return f"frase {self._rep.indice + 1} de {len(self._rep.tramos)}"

    @Property("QVariantList", notify=ajustesCambiados)
    def voces(self):
        return [{"nombre": n, "texto": n} for n in self._motor.voces()]

    @Property(str, notify=ajustesCambiados)
    def voz(self):
        return self._voz

    @Property(float, notify=ajustesCambiados)
    def velocidad(self):
        return self._velocidad

    @Property("QVariantList", constant=True)
    def velocidades(self):
        return [{"valor": v, "texto": t} for v, t in VELOCIDADES]

    @Property(bool, notify=ajustesCambiados)
    def seguirCapitulos(self):
        return self._seguir_capitulos

    # --------------------------------------------------------------------------------------------------- gobierno
    def _arrancar(self, posicion: int) -> None:
        if not self._rep.tramos:
            self._cargar()
        tramo = self._rep.arrancar(posicion)
        if tramo is None:
            self.estadoCambiado.emit()
            return
        self._decir(tramo)

    def _decir(self, tramo: nv.Tramo) -> None:
        self._motor.decir(tramo.dicho)
        self._lector.fijarEscuchando(True)
        # escuchar es leer: el reloj cuenta y el avance sigue a la frase que suena, no al desplazamiento
        self._lector.actividad()
        if self._texto:
            self._lector.fijarFraccionCapitulo(tramo.inicio / max(1, len(self._texto)))
        self.estadoCambiado.emit()
        self.tramoCambiado.emit()

    def _al_terminar(self) -> None:
        """La frase acabó sola: la siguiente, o el capítulo siguiente, o se detiene."""
        if self._rep.estado != nv.Reproduccion.HABLANDO:
            return
        tramo = self._rep.avanzar()
        if tramo is not None:
            self._decir(tramo)
            return
        if self._seguir_capitulos and self._lector.unidad < self._lector.unidades:
            self._cadena_capitulo = True           # `paso` cambia de capítulo o de hoja y `_al_cambiar_unidad` sigue
            self._lector.paso(1)
            return
        self.detener()
        self.aviso.emit("Se acabó el libro en voz alta.", "")

    @Slot(int)
    def leerDesde(self, posicion: int) -> None:
        """«Leer desde aquí»: desde esa posición del capítulo."""
        if not self._aviso_si_falta():
            return
        self._cargar()
        self._arrancar(max(0, int(posicion)))

    @Slot(int)
    def fijarDondeLeo(self, posicion: int) -> None:
        """Dónde está la banda del enfoque, en posiciones del capítulo. Lo dice el QML cada vez que la mueve, porque es
        el único que sabe qué renglón tiene debajo; `posicionCapitulo` no sirve (va por fracción y es del EPUB, así que
        en un PDF leído como texto vale siempre 0)."""
        self._donde = max(-1, int(posicion))

    @Slot()
    def leerSeleccion(self) -> None:
        """Desde el pasaje seleccionado; sin selección, desde donde está el enfoque, y si no lo hay, desde donde se
        estaba leyendo."""
        if not self._aviso_si_falta():
            return
        self._cargar()
        if self._lector.haySeleccion:
            desde = self._lector.inicioSeleccionFlujo
        elif self._donde >= 0:
            desde = self._donde
        else:
            desde = self._lector.posicionCapitulo
        self._arrancar(desde)

    @Slot()
    def alternar(self) -> None:
        """El botón y el atajo: empieza, pausa o sigue, según dónde esté."""
        if self._rep.estado == nv.Reproduccion.HABLANDO:
            self.pausar()
        elif self._rep.estado == nv.Reproduccion.PAUSADA:
            self.seguir()
        else:
            self.leerSeleccion()

    @Slot()
    def pausar(self) -> None:
        """La pausa de verdad: speechd no sabe pausar, así que se calla y se recuerda la frase."""
        if self._rep.estado != nv.Reproduccion.HABLANDO:
            return
        self._motor.callar()
        self._rep.pausar()
        self.estadoCambiado.emit()

    @Slot()
    def seguir(self) -> None:
        tramo = self._rep.seguir()
        if tramo is not None:
            self._decir(tramo)

    @Slot()
    def detener(self) -> None:
        self._motor.callar()
        self._rep.detener()
        self._lector.fijarEscuchando(False)
        self.estadoCambiado.emit()
        self.tramoCambiado.emit()

    @Slot(int)
    def saltar(self, paso: int) -> None:
        """Una frase atrás o adelante; si estaba callada, deja lista esa frase."""
        if not self._rep.tramos:
            self._cargar()
        tramo = self._rep.saltar(int(paso))
        if tramo is None:
            return
        if self._rep.estado == nv.Reproduccion.HABLANDO:
            self._decir(tramo)
        else:
            self.tramoCambiado.emit()

    @Slot(str)
    def fijarVoz(self, nombre: str) -> None:
        self._voz = nombre or ""
        self._ajustes.setValue("voz/voz", self._voz)
        self._motor.fijar_voz(self._voz)
        self.ajustesCambiados.emit()

    @Slot(float)
    def fijarVelocidad(self, v: float) -> None:
        self._velocidad = round(max(-1.0, min(1.0, float(v))), 2)
        self._ajustes.setValue("voz/velocidad", self._velocidad)
        self._motor.fijar_velocidad(self._velocidad)
        self.ajustesCambiados.emit()

    @Slot(bool)
    def fijarSeguirCapitulos(self, v: bool) -> None:
        self._seguir_capitulos = bool(v)
        self._ajustes.setValue("voz/seguirCapitulos", "true" if v else "false")
        self.ajustesCambiados.emit()

    def _aviso_si_falta(self) -> bool:
        if self._motor.disponible:
            return True
        self.aviso.emit("No hay motor de voz instalado.", self.motivo)
        return False
