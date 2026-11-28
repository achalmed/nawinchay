"""nawinchay_app/voz.py — la voz de la lectura, sin Qt: trocear un capítulo en pasajes que se dicen de corrido y llevar
la cuenta de por dónde va la lectura en voz alta.

Por qué por frases y no por palabras (decisiones §2.14): el único motor de esta máquina es `speechd` sobre espeak-ng, y
**no declara `WordByWordProgress`** (se midió: `engineCapabilities()` da `Speak|PauseResume`, y `sayingWord` no se emite
ni una vez en una lectura real). Sin esa señal no hay posición de la palabra que suena, así que se resalta la frase. Dos
cosas lo hacen barato: encadenar `say()` frase a frase no deja hueco audible (~0,00 s medido), y la pausa de speechd está
rota (corta la locución y el estado nunca llega a `Paused`), de modo que el troceado da la pausa de verdad: se detiene y
se recuerda el tramo.

Cada `Tramo` lleva **dos** textos y esa es la clave del anclaje:

- `texto`: el del libro, tal cual. Sus posiciones (`inicio`, `fin`) son las del `QTextDocument`, así que el resaltado cae
  en su lugar sin buscar nada.
- `dicho`: lo que se le pasa al motor, con las abreviaturas en palabras. espeak-ng lee «art. 14» como «artkatorce» y
  «pp. 45» como «pepe cuarenta y cinco», justo lo que abunda en un libro académico; expandirlas **en el sitio** correría
  todas las posiciones y rompería el resaltado, de ahí los dos campos.

La misma tabla de abreviaturas sirve dos veces: son también los puntos donde no hay que cortar la frase.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Las abreviaturas del español académico, con lo que se dice en su lugar. El punto de una abreviatura no termina la
# frase, así que esta tabla es a la vez el diccionario del motor y la lista de cortes falsos del troceado.
ABREVIATURAS: dict[str, str] = {
    "art.": "artículo", "arts.": "artículos", "cap.": "capítulo", "caps.": "capítulos",
    "p.": "página", "pp.": "páginas", "pág.": "página", "págs.": "páginas",
    "núm.": "número", "nro.": "número", "núms.": "números", "vol.": "volumen", "vols.": "volúmenes",
    "fig.": "figura", "figs.": "figuras", "tab.": "tabla", "cuad.": "cuadro", "graf.": "gráfico",
    "ed.": "edición", "eds.": "editores", "coord.": "coordinador", "comp.": "compilador",
    "trad.": "traducción", "rev.": "revista", "inc.": "inciso", "lit.": "literal",
    "ss.": "siguientes", "sig.": "siguiente", "cfr.": "confróntese", "vid.": "véase", "ib.": "ibídem",
    "ibíd.": "ibídem", "op.": "obra", "cit.": "citada", "etc.": "etcétera",
    "aprox.": "aproximadamente", "máx.": "máximo", "mín.": "mínimo", "prom.": "promedio",
    "Dr.": "doctor", "Dra.": "doctora", "Sr.": "señor", "Sra.": "señora", "Srta.": "señorita",
    "Lic.": "licenciado", "Mg.": "magíster", "Ph.": "pe hache", "Univ.": "universidad",
    "Ed.": "editorial", "Vols.": "volúmenes", "Art.": "artículo", "Cap.": "capítulo",
    "D.": "decreto", "S.": "supremo", "Ley": "Ley", "Res.": "resolución", "Exp.": "expediente",
    "s.": "siglo", "a.": "antes", "d.": "después", "n.": "nota",
    # las segundas mitades de las locuciones: su punto tampoco cierra la frase («p. ej.», «et al.», «op. cit.»)
    "ej.": "ejemplo", "gr.": "gracia", "al.": "otros", "ca.": "hacia",
}
# Dos palabras que se dicen juntas («p. ej.» → «por ejemplo»): se prueban antes que las de una sola.
LOCUCIONES: dict[str, str] = {
    "p. ej.": "por ejemplo", "v. gr.": "verbigracia", "e. g.": "por ejemplo", "i. e.": "esto es",
    "op. cit.": "obra citada", "loc. cit.": "lugar citado", "et al.": "y otros",
    "EE. UU.": "Estados Unidos", "a. C.": "antes de Cristo", "d. C.": "después de Cristo",
}
# Los signos que no se dicen o que el motor lee mal: el guion blando, la marca de corte de línea del repo (U+FFFE) y los
# marcadores que espeak suelta al topar con una letra griega suelta.
INVISIBLES = "­￾​‌‍﻿"
# Los superíndices y subíndices se dicen como su cifra («R²» → «R 2»): espeak los lee a medias o los pierde.
VOLADITAS = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
             "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9"}
GRIEGAS = {"α": "alfa", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "épsilon", "θ": "theta", "λ": "lambda",
           "μ": "mu", "π": "pi", "ρ": "rho", "σ": "sigma", "τ": "tau", "φ": "fi", "χ": "ji", "ω": "omega",
           "Δ": "delta", "Σ": "suma", "Ω": "omega", "Γ": "gamma", "Π": "producto", "Φ": "fi"}

MAXIMO = 280               # un tramo más largo que esto se parte: resaltar media hoja no dice dónde va la voz
# el rótulo de una lista o de un apartado: se dice con el ítem que encabeza, no como una frase suelta
MARCADOR = re.compile(r"(?:\d{1,3}(?:\.\d{1,3})*|[ivxlcIVXLC]{1,6}|[a-zA-Z])[.)\]]?|[•·—–*\-]")
FIN_DE_FRASE = ".?!…"
CIERRES = "»\"')]}”’"      # lo que puede venir después del punto sin que la frase siga


@dataclass(frozen=True)
class Tramo:
    """Un pasaje que se dice de corrido. `inicio` y `fin` son posiciones del capítulo (y del `QTextDocument`)."""

    inicio: int
    fin: int
    texto: str
    dicho: str

    def __len__(self) -> int:
        return self.fin - self.inicio


def decible(texto: str) -> str:
    """Lo que se le pasa al motor: sin los signos invisibles, con las abreviaturas, las voladitas y las griegas en
    palabras, y los espacios colapsados. No se usa nunca para ubicar nada (para eso está `Tramo.texto`)."""
    t = texto
    for c in INVISIBLES:
        t = t.replace(c, "")
    for locucion, dicho in LOCUCIONES.items():
        t = re.sub(re.escape(locucion), dicho, t, flags=re.IGNORECASE)
    def _abreviatura(m: re.Match) -> str:
        palabra = m.group(0)
        return ABREVIATURAS.get(palabra) or ABREVIATURAS.get(palabra.lower()) or palabra
    # solo las que van seguidas de espacio o de cifra: «art. 14», nunca el «p.» de una palabra partida
    t = re.sub(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{1,6}\.(?=\s|\d)", _abreviatura, t)
    for signo, dicho in VOLADITAS.items():
        t = t.replace(signo, f" {dicho}")
    for signo, dicho in GRIEGAS.items():
        t = t.replace(signo, f" {dicho} ")
    t = re.sub(r"(\d)\s*[–—-]\s*(\d)", r"\1 a \2", t)        # «pp. 45-47» → «páginas 45 a 47»
    t = re.sub(r"(?:^|(?<=\s))[•·▪◦‣*]+(?=\s|$)", " ", t)    # la viñeta de una lista no se dice
    t = "".join(c for c in t if unicodedata.category(c) not in ("Cc", "Cf") or c in "\n\t")
    return re.sub(r"\s+", " ", t).strip()


def _es_abreviatura(texto: str, punto: int) -> bool:
    """¿El punto en `punto` cierra una abreviatura, una inicial o un decimal, y no la frase?"""
    if punto > 0 and texto[punto - 1].isdigit():
        # solo **entre** cifras es un decimal («1.96», «14.2»); «pp. 45-47.» o «el año 1964.» sí cierran la frase
        return punto + 1 < len(texto) and texto[punto + 1].isdigit()
    if punto == 0 or not texto[punto - 1].isalpha():
        return False                                          # «al 5 %.», «(1936).», «…».»: la frase termina
    i = punto - 1
    while i >= 0 and (texto[i].isalpha() or texto[i] in ".ÁÉÍÓÚÜÑáéíóúüñ"):
        i -= 1
    palabra = texto[i + 1:punto + 1]
    if len(palabra) <= 2:
        return True                                           # una inicial («J. M. Keynes») o «p.», «s.»
    return palabra in ABREVIATURAS or palabra.lower() in ABREVIATURAS


def _cortes(texto: str) -> list[int]:
    """Las posiciones donde termina una frase (el índice del primer carácter de la siguiente)."""
    cortes: list[int] = []
    n = len(texto)
    i = 0
    while i < n:
        c = texto[i]
        if c == "\n":                                          # un párrafo o un título siempre cierra
            j = i
            while j < n and texto[j] in " \t\n":
                j += 1
            if j > i:
                cortes.append(j)
            i = j
            continue
        if c in FIN_DE_FRASE:
            if c == "." and _es_abreviatura(texto, i):
                i += 1
                continue
            j = i + 1
            while j < n and texto[j] in CIERRES:               # «…fin.»» sigue siendo el fin
                j += 1
            if j >= n:
                break
            if texto[j] in " \t\n":
                while j < n and texto[j] in " \t\n":
                    j += 1
                cortes.append(j)
                i = j
                continue
        i += 1
    return cortes


def _partir_largo(inicio: int, texto: str, maximo: int) -> list[tuple[int, int]]:
    """Parte un tramo demasiado largo en los puntos donde se respira: punto y coma, dos puntos, coma; si no hay, al
    corte más cercano entre palabras."""
    if len(texto) <= maximo:
        return [(inicio, inicio + len(texto))]
    for signos in (";:", ","):
        pedazos, desde = [], 0
        for m in re.finditer(f"[{signos}]\\s+", texto):
            if m.end() - desde >= maximo // 2:
                pedazos.append((inicio + desde, inicio + m.end()))
                desde = m.end()
        if pedazos and len(texto) - desde <= maximo:
            pedazos.append((inicio + desde, inicio + len(texto)))
            if all(p[1] - p[0] <= maximo for p in pedazos):
                return pedazos
    pedazos, desde = [], 0
    while len(texto) - desde > maximo:
        corte = texto.rfind(" ", desde, desde + maximo)
        corte = corte + 1 if corte > desde else desde + maximo
        pedazos.append((inicio + desde, inicio + corte))
        desde = corte
    pedazos.append((inicio + desde, inicio + len(texto)))
    return pedazos


def trocear(texto: str, maximo: int = MAXIMO) -> list[Tramo]:
    """El capítulo en pasajes que se dicen de corrido, en orden y sin solaparse. Las posiciones son las del texto que
    entra (las mismas del `QTextDocument`), así que el resaltado no busca nada."""
    if not texto:
        return []
    limites = [0] + _cortes(texto) + [len(texto)]
    limites = sorted(set(l for l in limites if 0 <= l <= len(texto)))
    bruto: list[tuple[int, int]] = []
    for a, b in zip(limites, limites[1:]):
        bruto.extend(_partir_largo(a, texto[a:b], maximo))
    # los límites, ya recortados y sin lo que no se dice
    trozos: list[tuple[int, int]] = []
    for a, b in bruto:
        crudo = texto[a:b]
        a2 = a + len(crudo) - len(crudo.lstrip())
        b2 = b - (len(crudo) - len(crudo.rstrip()))
        if b2 <= a2:
            continue                                           # solo espacios: no se dice
        if not re.search(r"[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", texto[a2:b2]):
            continue                                           # solo signos (una línea de guiones, un «* * *»)
        trozos.append((a2, b2))
    # el número de una lista («1.», «a)», «III.») se dice **con el ítem que encabeza**, no solo: se pega al siguiente.
    # Una frase corta pero completa («¿Y si no lo fuera?») no se pega a nada: es una frase.
    tramos: list[Tramo] = []
    pendiente: int | None = None
    for a2, b2 in trozos:
        inicio = pendiente if pendiente is not None else a2
        pendiente = None
        if MARCADOR.fullmatch(texto[a2:b2]) and (a2, b2) != trozos[-1] and b2 - inicio < maximo:
            pendiente = inicio                                 # es un rótulo: espera a su ítem
            continue
        tramos.append(Tramo(inicio, b2, texto[inicio:b2], decible(texto[inicio:b2])))
    if pendiente is not None and trozos:                       # un rótulo al final, sin ítem que encabezar
        tramos.append(Tramo(pendiente, trozos[-1][1], texto[pendiente:trozos[-1][1]], decible(texto[pendiente:trozos[-1][1]])))
    return tramos


class Reproduccion:
    """Por dónde va la lectura en voz alta: los tramos, el que suena y si está detenida o en pausa. No conoce el motor
    (lo mueve el controlador), así que se prueba sin audio y sin pantalla."""

    DETENIDA = "detenida"
    HABLANDO = "hablando"
    PAUSADA = "pausada"

    def __init__(self) -> None:
        self.tramos: list[Tramo] = []
        self.indice = -1
        self.estado = self.DETENIDA

    # ------------------------------------------------------------------------------------------------- el material
    def cargar(self, texto: str, maximo: int = MAXIMO) -> None:
        """El capítulo que se va a leer. No arranca la voz ni mueve el índice más de lo necesario."""
        self.tramos = trocear(texto, maximo)
        self.indice = min(self.indice, len(self.tramos) - 1)

    def tramo(self) -> Tramo | None:
        return self.tramos[self.indice] if 0 <= self.indice < len(self.tramos) else None

    def en(self, posicion: int) -> int:
        """El tramo que cubre esa posición del capítulo, o el primero que empieza después (−1 si no hay ninguno)."""
        for i, t in enumerate(self.tramos):
            if t.inicio <= posicion < t.fin or t.inicio >= posicion:
                return i
        return len(self.tramos) - 1 if self.tramos else -1

    # -------------------------------------------------------------------------------------------------- el gobierno
    def arrancar(self, posicion: int = 0) -> Tramo | None:
        """«Leer desde aquí»: deja listo el tramo de esa posición y lo devuelve."""
        i = self.en(posicion)
        if i < 0:
            self.estado = self.DETENIDA
            return None
        self.indice = i
        self.estado = self.HABLANDO
        return self.tramo()

    def avanzar(self) -> Tramo | None:
        """El tramo siguiente, o None si el capítulo se acabó (entonces queda detenida)."""
        if self.estado != self.HABLANDO:
            return None
        if self.indice + 1 >= len(self.tramos):
            self.estado = self.DETENIDA
            return None
        self.indice += 1
        return self.tramo()

    def saltar(self, paso: int) -> Tramo | None:
        """Una frase atrás o adelante, sin salir del capítulo."""
        if not self.tramos:
            return None
        self.indice = max(0, min(self.indice + paso, len(self.tramos) - 1))
        return self.tramo()

    def pausar(self) -> None:
        """La pausa de verdad: el motor se detiene y el tramo queda recordado (speechd no sabe pausar)."""
        if self.estado == self.HABLANDO:
            self.estado = self.PAUSADA

    def seguir(self) -> Tramo | None:
        """Vuelve a decir el tramo donde se pausó (se cortó a media frase: se repite entera)."""
        if self.estado != self.PAUSADA:
            return None
        self.estado = self.HABLANDO
        return self.tramo()

    def detener(self) -> None:
        self.estado = self.DETENIDA
        self.indice = -1

    # ---------------------------------------------------------------------------------------------------- la cuenta
    @property
    def activa(self) -> bool:
        return self.estado in (self.HABLANDO, self.PAUSADA)

    @property
    def progreso(self) -> float:
        """Qué parte del capítulo se lleva dicha (0 a 1)."""
        if not self.tramos or self.indice < 0:
            return 0.0
        return round((self.indice + 1) / len(self.tramos), 4)
