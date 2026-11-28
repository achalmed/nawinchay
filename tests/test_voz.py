"""tests/test_voz.py — la lectura en voz alta (decisiones §2.14): el troceado del capítulo en frases con las posiciones
del `QTextDocument`, lo que se le dice al motor (abreviaturas, voladitas, griegas) y la máquina de reproducción, con un
**motor falso** (como `test_estudio.py` hace con Yachay): nunca audio, nunca pantalla.

Por qué frase y no palabra: se midió que `speechd` no declara `WordByWordProgress` y no emite `sayingWord` ni una vez,
y que su `pause()` corta la locución en vez de pausarla. De ahí que la pausa la haga `Reproduccion` y que el resaltado
sea del pasaje. `test_la_pausa_rehabla_la_frase` fija justamente eso.
"""

from gui_comun.qt import QObject, Signal

from nawinchay_app import voz as nv
from nawinchay_app.controladores.voz import MotorQt, Voz

ACADEMICO = ("Se llama inversión en capital humano a todo gasto que eleva la capacidad productiva futura de una persona. "
             "Véase el art. 14 de la Ley 26889 y p. ej. las pp. 45-47. "
             "El coeficiente β₁ = 0,07 es significativo al 5 %. ¿Y si no lo fuera? ¡Habría que revisar! "
             "Según J. M. Keynes (1936, cap. III), la demanda manda. El R² fue 0,87.")


class MotorFalso(QObject):
    """Habla en una lista en vez de en los altavoces. `acabar()` hace lo que hace el motor cuando la frase termina sola."""

    terminado = Signal()

    def __init__(self, disponible=True):
        super().__init__()
        self.dicho: list[str] = []
        self.callado = 0
        self.velocidad = None
        self.voz_puesta = None
        self._disponible = disponible
        self.motivo = "" if disponible else "no hay motor"

    @property
    def disponible(self):
        return self._disponible

    def voces(self):
        return ["Spanish (Spain)", "Spanish (Spain)+Andrea"] if self._disponible else []

    def fijar_voz(self, nombre):
        self.voz_puesta = nombre

    def fijar_velocidad(self, v):
        self.velocidad = v

    def decir(self, texto):
        self.dicho.append(texto)

    def callar(self):
        self.callado += 1

    def acabar(self):
        """La locución terminó sola (lo que dispara el encadenado de la frase siguiente)."""
        self.terminado.emit()


# ------------------------------------------------------------------------------------------------------- el troceado
def test_las_posiciones_del_tramo_son_las_del_texto():
    """Lo que ancla el resaltado: `texto[inicio:fin]` es exactamente el pasaje, en orden y sin solaparse."""
    tramos = nv.trocear(ACADEMICO)
    assert tramos
    for t in tramos:
        assert ACADEMICO[t.inicio:t.fin] == t.texto
    assert all(a.fin <= b.inicio for a, b in zip(tramos, tramos[1:]))
    assert all(len(t) <= nv.MAXIMO for t in tramos)


def test_no_corta_la_frase_en_una_abreviatura_ni_en_una_inicial():
    tramos = nv.trocear(ACADEMICO)
    dichos = [t.dicho for t in tramos]
    assert any("artículo 14" in d and "por ejemplo" in d and "páginas 45 a 47" in d for d in dichos), dichos
    assert any("J. M. Keynes" in d and "capítulo III" in d for d in dichos), dichos


def test_un_punto_tras_una_cifra_o_un_signo_si_cierra_la_frase():
    """«al 5 %.» y «las pp. 45-47.» terminan la frase; «1,96» y «14.2» no (son decimales)."""
    tramos = nv.trocear("Subió al 5 %. Bajó a 1,96 en el art. 14.2 del año 1964. Fin.")
    assert len(tramos) == 3, [t.texto for t in tramos]
    assert tramos[0].texto == "Subió al 5 %."
    assert "1,96" in tramos[1].texto and "14.2" in tramos[1].texto


def test_los_signos_mudos_y_las_preguntas_cortas():
    tramos = nv.trocear("Largo párrafo que sirve de contexto para la prueba. ¿Y si no? ¡Claro!\n* * *\n")
    dichos = [t.dicho for t in tramos]
    assert "¿Y si no?" in dichos and "¡Claro!" in dichos, dichos      # una frase corta es una frase
    assert all("*" not in d for d in dichos), dichos                   # un «* * *» no se dice


def test_el_rotulo_de_una_lista_se_dice_con_su_item():
    tramos = nv.trocear("Los pasos son tres.\n1. Reunir los datos.\n2. Estimar el modelo.\nEso es todo.")
    dichos = [t.dicho for t in tramos]
    assert "1. Reunir los datos." in dichos and "2. Estimar el modelo." in dichos, dichos
    assert "1." not in dichos and "2." not in dichos, dichos


def test_lo_que_se_le_dice_al_motor_no_es_lo_que_se_resalta():
    """espeak lee «art. 14» como «artkatorce» y «β₁» como «(el) vita (es)»: `dicho` lo arregla y `texto` queda intacto
    para que el resaltado caiga en su sitio."""
    t = nv.trocear("Véase el art. 14 y el β₁ del R² en las pp. 45-47.")[0]
    assert t.texto == "Véase el art. 14 y el β₁ del R² en las pp. 45-47."
    assert "artículo 14" in t.dicho and "beta 1" in t.dicho and "R 2" in t.dicho and "páginas 45 a 47" in t.dicho
    assert "art." not in t.dicho and "β" not in t.dicho


def test_una_frase_muy_larga_se_parte_donde_se_respira():
    larga = ("El modelo supone que los agentes maximizan su utilidad intertemporal sujeta a una restricción "
             "presupuestaria que incorpora el valor presente de los ingresos laborales futuros; descontados a una tasa "
             "que refleja la preferencia temporal, y por tanto la decisión de invertir en educación depende de "
             "parámetros que el investigador no observa directamente en los datos disponibles.")
    tramos = nv.trocear(larga)
    assert len(tramos) > 1 and all(len(t) <= nv.MAXIMO for t in tramos)
    assert "".join(t.texto for t in tramos).replace(" ", "") == larga.replace(" ", "")


def test_el_texto_vacio_y_el_de_solo_signos_no_dan_tramos():
    assert nv.trocear("") == []
    assert nv.trocear("* * *\n---\n   \n") == []


def test_los_capitulos_de_la_muestra_se_trocean_limpios(app, libros):
    """Sobre el texto de verdad del `QTextDocument` (no sobre cadenas inventadas): ningún tramo arrastra espacios ni
    saltos de línea en los bordes, porque lo que se resalta es exactamente lo que se dice."""
    from nawinchay_app import motor_epub

    libro = motor_epub.abrir(libros["epub"])
    total = 0
    for n in range(1, len(libro.capitulos) + 1):
        texto = motor_epub.Mapa(libro.capitulo(n)).texto
        tramos = nv.trocear(texto)
        assert tramos, f"el capítulo {n} no dio tramos"
        total += len(tramos)
        for t in tramos:
            assert texto[t.inicio:t.fin] == t.texto
            assert t.texto == t.texto.strip(), (n, repr(t.texto))
            assert t.dicho.strip()
        assert all(a.fin <= b.inicio for a, b in zip(tramos, tramos[1:]))
    assert total >= 9


# ------------------------------------------------------------------------------------------- la máquina de reproducción
def test_arrancar_desde_una_posicion_toma_su_frase():
    r = nv.Reproduccion()
    r.cargar(ACADEMICO)
    medio = r.tramos[2]
    t = r.arrancar(medio.inicio + 3)
    assert t == medio and r.estado == r.HABLANDO


def test_avanzar_recorre_el_capitulo_y_se_detiene_al_final():
    r = nv.Reproduccion()
    r.cargar("Una. Dos. Tres.")
    r.arrancar(0)
    vistos = [r.tramo().dicho]
    while (t := r.avanzar()) is not None:
        vistos.append(t.dicho)
    assert vistos == ["Una.", "Dos.", "Tres."]
    assert r.estado == r.DETENIDA and r.avanzar() is None


def test_la_pausa_rehabla_la_frase_entera():
    """speechd no sabe pausar: se calla y, al seguir, la frase se dice de nuevo desde el principio."""
    r = nv.Reproduccion()
    r.cargar("Una. Dos. Tres.")
    r.arrancar(0)
    r.avanzar()
    r.pausar()
    assert r.estado == r.PAUSADA and r.avanzar() is None       # en pausa no se encadena
    assert r.seguir().dicho == "Dos." and r.estado == r.HABLANDO


def test_saltar_no_se_sale_del_capitulo():
    r = nv.Reproduccion()
    r.cargar("Una. Dos. Tres.")
    r.arrancar(0)
    assert r.saltar(-1).dicho == "Una."
    assert r.saltar(5).dicho == "Tres."
    assert r.progreso == 1.0


# ---------------------------------------------------------------------------------------------------- el controlador
class LectorFalso(QObject):
    """Lo poco que `Voz` le pide al lector: el texto de la unidad que se lee de corrido (capítulo o hoja), dónde va y
    el reloj. La voz no sabe de formatos."""

    cambiado = Signal()
    unidadCambiada = Signal()

    def __init__(self, texto, capitulos=2):
        super().__init__()
        self.textoCapitulo = texto
        self.abierto = True
        self.formato = "epub"
        self.modoTexto = False
        self.unidad = 1
        self.unidades = capitulos
        self.haySeleccion = False
        self.inicioSeleccionFlujo = 0
        self.posicionCapitulo = 0
        self.latidos = 0
        self.escuchando = False
        self.fracciones = []

    def actividad(self):
        self.latidos += 1

    def fijarEscuchando(self, v):
        self.escuchando = bool(v)

    def fijarFraccionCapitulo(self, f):
        self.fracciones.append(f)

    def paso(self, n):
        self.unidad += n
        self.textoCapitulo = "Capítulo nuevo. Sigue la voz."
        self.unidadCambiada.emit()


def test_la_voz_encadena_las_frases_sin_que_nadie_la_empuje(app):
    lec = LectorFalso("Una. Dos. Tres.", capitulos=1)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerDesde(0)
    assert motor.dicho == ["Una."] and v.hablando
    motor.acabar()
    motor.acabar()
    assert motor.dicho == ["Una.", "Dos.", "Tres."]
    motor.acabar()                                             # se acabó el capítulo y no hay otro
    assert not v.activa and v.estado == "detenida"


def test_al_acabar_el_capitulo_sigue_en_el_siguiente(app):
    lec = LectorFalso("Sola.", capitulos=2)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.fijarSeguirCapitulos(True)
    v.leerDesde(0)
    motor.acabar()                                             # cambia de capítulo y sigue sola
    assert lec.unidad == 2 and v.hablando
    assert motor.dicho == ["Sola.", "Capítulo nuevo."]


def test_sin_seguir_capitulos_se_calla_al_final(app):
    lec = LectorFalso("Sola.", capitulos=2)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.fijarSeguirCapitulos(False)
    v.leerDesde(0)
    motor.acabar()
    assert lec.unidad == 1 and not v.activa


def test_el_pasaje_que_suena_se_puede_pintar(app):
    """Lo que QML necesita para resaltar: las posiciones del tramo, que son las del `QTextDocument`."""
    texto = "Una frase larga que sirve. Otra frase que sigue."
    lec = LectorFalso(texto, capitulos=1)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerDesde(0)
    assert texto[v.tramoInicio:v.tramoFin] == v.tramoTexto == "Una frase larga que sirve."
    motor.acabar()
    assert texto[v.tramoInicio:v.tramoFin] == "Otra frase que sigue."
    assert v.cuenta == "frase 2 de 2" and v.progreso == 1.0
    v.detener()
    assert v.tramoInicio == -1 and v.tramoFin == -1            # nada que pintar


def test_escuchar_es_leer_el_reloj_cuenta_y_el_avance_sigue_a_la_voz(app):
    lec = LectorFalso("Una. Dos.", capitulos=1)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerDesde(0)
    assert lec.escuchando and lec.latidos == 1 and lec.fracciones == [0.0]
    motor.acabar()
    assert lec.latidos == 2 and lec.fracciones[-1] > 0         # el avance lo marca la frase, no el desplazamiento
    v.detener()
    assert not lec.escuchando


def test_la_pausa_calla_el_motor_y_seguir_rehabla_la_frase(app):
    lec = LectorFalso("Una. Dos.", capitulos=1)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerDesde(0)
    v.pausar()
    assert v.pausada and motor.callado >= 1
    motor.acabar()                                             # un «Ready» de la cola no debe encadenar nada
    assert motor.dicho == ["Una."]
    v.seguir()
    assert motor.dicho == ["Una.", "Una."] and v.hablando


def test_alternar_empieza_pausa_y_sigue(app):
    lec = LectorFalso("Una. Dos.", capitulos=1)
    v = Voz(lec, motor=MotorFalso())
    v.alternar()
    assert v.hablando
    v.alternar()
    assert v.pausada
    v.alternar()
    assert v.hablando


def test_lee_desde_la_seleccion_si_hay(app):
    texto = "Primera frase del capítulo. Segunda frase del capítulo."
    lec = LectorFalso(texto, capitulos=1)
    lec.haySeleccion = True
    lec.inicioSeleccionFlujo = texto.index("Segunda")
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerSeleccion()
    assert motor.dicho == ["Segunda frase del capítulo."]


def test_cambiar_de_capitulo_a_mano_calla_la_voz(app):
    lec = LectorFalso("Una. Dos.", capitulos=3)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.leerDesde(0)
    lec.unidadCambiada.emit()                                # lo movió quien lee, no la voz
    assert not v.activa and not lec.escuchando


def test_sin_motor_avisa_y_no_revienta(app):
    lec = LectorFalso("Una.", capitulos=1)
    motor = MotorFalso(disponible=False)
    v = Voz(lec, motor=motor)
    avisos = []
    v.aviso.connect(lambda t, d: avisos.append(t))
    assert not v.disponible and not v.utilizable and v.motivo
    v.leerDesde(0)
    assert motor.dicho == [] and not v.activa and avisos


def test_la_velocidad_y_la_voz_llegan_al_motor(app):
    lec = LectorFalso("Una.", capitulos=1)
    motor = MotorFalso()
    v = Voz(lec, motor=motor)
    v.fijarVelocidad(2.0)                                      # se recorta al rango del motor
    assert v.velocidad == 1.0 and motor.velocidad == 1.0
    v.fijarVoz("Spanish (Spain)+Andrea")
    assert motor.voz_puesta == "Spanish (Spain)+Andrea" and v.voz == "Spanish (Spain)+Andrea"
    assert [x["nombre"] for x in v.voces] == motor.voces()


def test_un_pdf_no_se_lee_en_voz_alta(app):
    """La voz es de los libros de flujo: una hoja de PDF no es texto que fluya (estado.md §Por hacer)."""
    lec = LectorFalso("Una.", capitulos=1)
    lec.formato = "pdf"
    v = Voz(lec, motor=MotorFalso())
    assert v.disponible and not v.utilizable


class TtsFalso:
    """El `QTextToSpeech` de dentro de `MotorQt`: apunta lo que se le pide y no toca ni el daemon ni los altavoces."""

    def __init__(self):
        self.ordenes: list = []

    def stop(self):
        self.ordenes.append("stop")

    def say(self, texto):
        self.ordenes.append(("decir", texto))


def motor_sin_motor():
    """Un `MotorQt` con el `QTextToSpeech` sustituido: así la prueba corre aunque no esté el plugin instalado. Los
    estados son dos marcas cualesquiera, porque el código solo los compara."""
    m = MotorQt.__new__(MotorQt)
    QObject.__init__(m)
    m._tts, m._listo, m._sonando, m._hablo = TtsFalso(), "LISTO", "SONANDO", False
    return m


def test_el_ready_tardio_de_un_corte_no_es_el_fin_de_la_frase():
    """El defecto que esto fija (lo vio el autor en la hoja 334 de su macroeconomía, moviendo el enfoque mientras
    escuchaba): `decir` corta la frase en curso con un `stop`, pero speechd avisa **tarde** y su `Ready` llegaba
    cuando ya sonaba la nueva. Se tomaba por «acabó sola», se avanzaba de frase, el `decir` volvía a cortar y el
    corte fabricaba el siguiente aviso: la voz tartamudeaba y se iba sola libro adelante."""
    m = motor_sin_motor()
    fines = []
    m.terminado.connect(lambda: fines.append(1))

    m.decir("Primera.")                    # una frase normal, de principio a fin
    m._al_cambiar("SONANDO")
    m._al_cambiar("LISTO")
    assert fines == [1]

    m._al_cambiar("SONANDO")               # suena la segunda y la cortamos por la mitad
    m.decir("Tercera, que entra pisando.")
    m._al_cambiar("LISTO")                 # ← el Ready del corte, que llega tarde
    assert fines == [1], "el Ready del corte pasó por fin de frase: la voz se encadena sola"

    m._al_cambiar("SONANDO")               # y la que entró acaba como cualquier otra
    m._al_cambiar("LISTO")
    assert fines == [1, 1]


def test_callar_no_deja_un_fin_de_frase_pendiente():
    """La pausa y el `detener` también cortan; su `Ready` tardío tampoco cuenta."""
    m = motor_sin_motor()
    fines = []
    m.terminado.connect(lambda: fines.append(1))
    m.decir("Una que se corta.")
    m._al_cambiar("SONANDO")
    m.callar()
    m._al_cambiar("LISTO")
    assert fines == []
