"""nawinchay_app/estudio.py — lo que la etapa 2 del flujo pide además de anotar, sobre el libro abierto, sin Qt:

- **Pasadas** (C3.4; Keshav, Adler y van Doren): «1. Vistazo» (5 a 10 min), «2. Comprensión» (hasta 1 h) y «3. Crítica»
  (de 1 a 5 h), cada una con su cronómetro (uno a la vez, con tope de 240 min por tramo), «Corregir el tiempo» y la nota
  «Lo que saqué de esta pasada». Viven en el diario del libro: la API de Yachay no expone las suyas (decisiones §2.2).
- **Ficha de obra** (C3.1): las seis preguntas, temas y signo; se lee de la base de lectura (la que trae de Yachay) y se
  lleva a Yachay por la CLI de la base (`lectura_base/main.py ficha-a-yachay`: simula; `--aplicar` envía con
  `version_base`; un 409 no pisa). La regla de las palabras propias es la de biblioteca-studio (`lib/fichar.copiado`):
  8 palabras seguidas del libro, «copiada»; menos de 8 palabras, «corta».
- **Repaso** (C3.2; Leitner, `lib/repaso.py` de biblioteca-studio, su único escritor): las fichas del libro en los
  escritos que lo usan; las respuestas se simulan hasta «Guardar el repaso».
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from nawinchay_app import entorno

PASADAS = (
    (1, "1. Vistazo", "5 a 10 min: títulos, introducción, conclusiones, figuras"),
    (2, "2. Comprensión", "hasta 1 h: el argumento entero, sin detenerse en las pruebas"),
    (3, "3. Crítica", "de 1 a 5 h: rehacer el razonamiento y buscar sus límites"),
)
TOPE_TRAMO = 240 * 60
CAMPOS_OBRA = ("pregunta", "metodo", "datos", "hallazgo", "limites", "uso")
TITULOS_OBRA = {"pregunta": "Pregunta", "metodo": "Método", "datos": "Datos", "hallazgo": "Hallazgo", "limites": "Límites",
                "uso": "Uso que le daré"}
GUIAS_OBRA = {"pregunta": "¿Qué pregunta responde la obra?", "metodo": "¿Cómo la responde: diseño, técnica, enfoque?",
              "datos": "¿Con qué datos o evidencia?", "hallazgo": "¿Qué encuentra?", "limites": "¿Qué no puede afirmar?",
              "uso": "¿Para qué le sirve en su escrito?"}
SIGNOS = ("", "positivo", "negativo", "nulo", "mixto", "no_aplica")
COPIA_PALABRAS = 8
PYTHON = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable


_MODULOS: dict[str, object] = {}


def _modulo(nombre: str, ruta: Path):
    """Un módulo de biblioteca-studio cargado por su ruta, una vez."""
    clave = f"{nombre}:{ruta}"
    if clave not in _MODULOS:
        s = importlib.util.spec_from_file_location(nombre, ruta)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _MODULOS[clave] = m
    return _MODULOS[clave]


def _bs() -> Path:
    bs = entorno.scripts_biblioteca()
    if bs is None:
        raise entorno.SinBaseDeLectura("no se encontró biblioteca-studio (SCRIPTS_BIBLIOTECA)")
    if str(bs) not in sys.path:
        sys.path.insert(0, str(bs))
    if str(bs / "lib") not in sys.path:
        sys.path.append(str(bs / "lib"))
    return bs


# --------------------------------------------------------------------------------------------------------- pasadas
class Pasadas:
    """Las tres pasadas de un libro, guardadas en el diario (`diario.estudio["pasadas"]`)."""

    def __init__(self, diario):
        self.diario = diario
        e = diario.estudio.setdefault("pasadas", {})
        for n, _t, _g in PASADAS:
            e.setdefault(str(n), {"segundos": 0, "tramos": [], "nota": "", "terminada": ""})
        diario.estudio.setdefault("curso", None)

    @property
    def datos(self) -> dict:
        return self.diario.estudio["pasadas"]

    @property
    def curso(self) -> dict | None:
        return self.diario.estudio.get("curso")

    def segundos(self, n: int, ahora: float | None = None) -> int:
        base = int(self.datos[str(n)]["segundos"])
        c = self.curso
        if c and int(c["pasada"]) == n:
            base += min(TOPE_TRAMO, int((ahora if ahora is not None else time.time()) - c["inicio"]))
        return base

    def empezar(self, n: int, ahora: float | None = None) -> None:
        if str(n) not in self.datos:
            raise ValueError(f"no hay pasada {n}")
        if self.curso:
            self.pausar(ahora)
        self.diario.estudio["curso"] = {"pasada": int(n), "inicio": float(ahora if ahora is not None else time.time())}
        self.datos[str(n)]["terminada"] = ""
        self.diario.guardar()

    def pausar(self, ahora: float | None = None) -> int:
        """Cierra el tramo en curso (con el tope de 240 min) y devuelve sus segundos."""
        c = self.curso
        if not c:
            return 0
        fin = float(ahora if ahora is not None else time.time())
        seg = int(max(0, min(TOPE_TRAMO, fin - c["inicio"])))
        d = self.datos[str(c["pasada"])]
        d["segundos"] = int(d["segundos"]) + seg
        d["tramos"].append({"inicio": int(c["inicio"]), "fin": int(c["inicio"] + seg), "segundos": seg})
        self.diario.estudio["curso"] = None
        self.diario.guardar()
        return seg

    def terminar(self, n: int, ahora: float | None = None) -> None:
        if self.curso and int(self.curso["pasada"]) == n:
            self.pausar(ahora)
        from nawinchay_app.anotaciones import ahora as iso
        self.datos[str(n)]["terminada"] = iso()
        self.diario.guardar()

    def corregir(self, n: int, minutos: float) -> None:
        """«Corregir el tiempo»: fija el total de la pasada (por un olvido del cronómetro)."""
        if minutos < 0 or minutos > 10 * 60:
            raise ValueError("El tiempo de una pasada va de 0 a 600 minutos.")
        if self.curso and int(self.curso["pasada"]) == n:
            self.pausar()
        self.datos[str(n)]["segundos"] = int(round(minutos * 60))
        self.datos[str(n)]["corregida"] = True
        self.diario.guardar()

    def nota(self, n: int, texto: str) -> None:
        self.datos[str(n)]["nota"] = (texto or "").strip()
        self.diario.guardar()


def duracion(segundos: int) -> str:
    s = int(segundos)
    h, m = divmod(s // 60, 60)
    return f"{h}:{m:02d}:{s % 60:02d}" if h else f"{m:02d}:{s % 60:02d}"


# ------------------------------------------------------------------------------------------------ ficha de obra
def palabras_propias(texto: str, hojas: list[str]) -> dict:
    """{estado, pasajes}: «vacía», «corta» (menos de 8 palabras), «copiada» (repite 8 seguidas del libro) o «propia»."""
    palabras = (texto or "").split()
    if not palabras:
        return {"estado": "vacía", "pasajes": []}
    if len(palabras) < COPIA_PALABRAS:
        return {"estado": "corta", "pasajes": []}
    try:
        fichar = _modulo("nawinchay_bs_fichar", _bs() / "lib" / "fichar.py")
        pasajes = fichar.copiado(texto, hojas, COPIA_PALABRAS)
    except Exception:          # sin biblioteca-studio, la misma regla en corto
        pasajes = _copiado(texto, hojas)
    return {"estado": "copiada" if pasajes else "propia", "pasajes": pasajes}


def _copiado(texto: str, hojas: list[str], n: int = COPIA_PALABRAS) -> list[str]:
    import re
    import unicodedata

    def llano(t):
        t = unicodedata.normalize("NFKD", t.lower())
        return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in t if not unicodedata.combining(c))).split()

    p = llano(texto)
    obra = " " + " ".join(llano(" ".join(hojas))) + " "
    return [" ".join(p[i:i + n]) for i in range(len(p) - n + 1) if f" {' '.join(p[i:i + n])} " in obra][:3]


def ficha_obra_de_la_base(calibre_id: int) -> dict | None:
    base, _c, _b = entorno.lectura_base()
    return base.ficha_obra(int(calibre_id))


def llevar_a_yachay(calibre_id: int, respuestas: dict, aplicar: bool = False, leida: bool = False, sobre: int | None = None) -> dict:
    """La CLI de la base (`ficha-a-yachay`): simula sin `aplicar`. Devuelve su JSON con `salida` (código de la CLI):
    0 bien · 4 conflicto (409) · 3 sin canal (sin token) · 2 datos inválidos · 1 Yachay no responde."""
    bs = _bs()
    args = [PYTHON, str(bs / "lectura_base" / "main.py"), "ficha-a-yachay", str(int(calibre_id)), "-", "--json"]
    if leida:
        args.append("--leida")
    if sobre is not None:
        args += ["--sobre", str(int(sobre))]
    if aplicar:
        args.append("--aplicar")
    r = subprocess.run(args, input=json.dumps(respuestas, ensure_ascii=False), capture_output=True, text=True, timeout=120,
                       env=os.environ.copy())
    try:
        datos = json.loads(r.stdout) if r.stdout.strip() else {}
    except ValueError:
        datos = {}
    if not datos:
        motivo = [l for l in (r.stderr or "").splitlines() if l.strip()]
        datos = {"error": (motivo[-1] if motivo else "sin respuesta de la base de lectura")}
    datos["salida"] = r.returncode
    return datos


# --------------------------------------------------------------------------------------------------------- repaso
def repaso():
    return _modulo("nawinchay_bs_repaso", _bs() / "lib" / "repaso.py")


def mesas():
    """`lib/mesas.py` de biblioteca-studio: la ÚNICA puerta de escritura de las mesas guardadas (su §9.25). Aquí no se
    escribe un YAML de mesa a mano, igual que lo anotado solo entra a la base de lectura por `base.importar`."""
    return _modulo("nawinchay_bs_mesas", _bs() / "lib" / "mesas.py")


def _consulta():
    return _modulo("nawinchay_bs_consulta", _bs() / "lib" / "consulta.py")


_FICHAS: dict[str, tuple[tuple, list[dict]]] = {}
_CANDADO_FICHAS = threading.Lock()


def fichas_de(carpeta: Path) -> list[dict]:
    """Las fichas de un escrito (`consulta.fichas`), guardadas mientras su carpeta no cambie: la Biblioteca y el repaso
    las piden al abrir y cerrar cada libro, y releer cientos de YAML cada vez se comía la ventana (2026-11-19)."""
    carpeta = Path(carpeta)
    dir_fichas = carpeta / "fuentes" / "fichas"
    try:
        firma = tuple(sorted((e.name, e.stat().st_mtime_ns, e.stat().st_size) for e in os.scandir(dir_fichas) if e.name.endswith(".md")))
    except OSError:
        firma = ()
    clave = str(carpeta.resolve())
    with _CANDADO_FICHAS:
        guardada = _FICHAS.get(clave)
    if guardada and guardada[0] == firma:
        return guardada[1]
    lista = _consulta().fichas(carpeta)
    with _CANDADO_FICHAS:
        _FICHAS[clave] = (firma, lista)
    return lista


def fichas_del_libro(calibre_id: int) -> list[dict]:
    """Las fichas textuales y de paráfrasis del libro en los escritos que lo usan (solo lee), como tarjetas:
    {clave, tipo, pregunta, cita, pagina, escrito, citable}. Lo de la IA sin cotejar no se repasa (se repasaría un error)."""
    c = _consulta()
    salida = []
    for e in c.usos(int(calibre_id)):
        carpeta = Path(e.get("carpeta") or Path(os.environ.get("WRITING_DIR") or entorno.core_env().WRITING_DIR) / e["proyecto"])
        try:
            lista = fichas_de(carpeta)
        except (SystemExit, OSError, ValueError):
            continue
        for f in lista:
            if f.get("tipo") not in ("textual", "parafrasis") or str(f.get("calibre_id") or "") != str(int(calibre_id)):
                continue
            if f.get("citable") is False:
                continue
            cita = (f.get("parafrasis") or f.get("texto")) if f["tipo"] == "parafrasis" else f.get("texto")
            if not cita:
                continue
            tema = (f.get("tema") or "").strip() or _tema_de_nombre(f.get("nombre") or "", f["tipo"])
            textual = f["tipo"] == "textual"
            pregunta = (f"¿Qué dice la obra, con sus palabras, sobre «{tema}»?" if textual else f"¿Qué sostiene la obra sobre «{tema}»?") \
                if tema else f"{f.get('categoria') or 'Esta ficha'}: ¿qué sostiene la obra en la p. {f.get('pagina')}?"
            salida.append({"clave": f"{e['proyecto']}/{f['nombre']}", "tipo": f["tipo"], "pregunta": pregunta, "cita": cita,
                           "pagina": str(f.get("pagina") or ""), "escrito": e.get("titulo") or e["proyecto"]})
    return salida


def _tema_de_nombre(nombre: str, tipo: str) -> str:
    """El tema del nombre normativo (`<clave>-pNNN-<tipo>-<tema>`), como lo lee Biblioteca Studio."""
    marca = f"-{tipo}-"
    return nombre.split(marca, 1)[1].replace("-", " ").strip() if marca in nombre else ""
