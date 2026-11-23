"""nawinchay_app/fichado.py — fichar desde lo leído por la misma puerta que Biblioteca Studio y LaTeX Studio: la CLI de
`biblioteca-studio/lib/consulta.py` (JSON), que crea la ficha en `fuentes/fichas/` del escrito con la norma única de
fichas (`fichas_formato_y_voz.md`: frontmatter, nombre `<clave>-pNNN-<tipo>-<tema>.md`, secciones), la coteja con el
texto del PDF del libro (`fichas/lib/verificar.py`: la página impresa con su tolerancia) y, si el libro aún no es fuente
del escrito, lo cita antes (su `fuentes.yml` y su `references.bib`, con la clave de Better BibTeX). Simula sin `aplicar`.

Aquí no se escribe ninguna ficha: solo se arma lo que la persona revisó y se llama a la puerta. También:

- `clave_bibtex(calibre_id)`: la clave con que se cita, del índice compartido de la biblioteca
  (`$XDG_STATE_HOME/biblioteca/indice.json`, el que lee el complemento de KOReader), en solo lectura.
- `cita_latex(clave, lugar)`: `\\parencite[p.~47]{clave}` para pegar en LaTeX Studio.
- `prompt_parafrasis(...)`: el paso «paráfrasis» del repo de prompts (`skills/fuentes-documentales/references/
  paso-05-parafrasis-de-un-pasaje.md`, el mismo que usa Yachay), limpio para una IA externa, con el pasaje, la obra y el
  lugar en su entrada. Lo que vuelve de la IA se marca `origen: llm` (C3.3) y nace por cotejar.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from nawinchay_app import entorno

PASO_PARAFRASIS = "skills/fuentes-documentales/references/paso-05-parafrasis-de-un-pasaje.md"
HERRAMIENTA_IA = "Un chat de IA externo, con el prompt de paráfrasis de Ñawinchay"
PYTHON = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable


class ErrorFichas(RuntimeError):
    pass


class Puerta:
    """La CLI de `lib/consulta.py` de biblioteca-studio, en JSON."""

    def __init__(self, consulta: Path | None = None):
        bs = entorno.scripts_biblioteca()
        self.consulta = Path(consulta) if consulta else (bs / "lib" / "consulta.py" if bs else None)

    def disponible(self) -> bool:
        return bool(self.consulta and self.consulta.is_file())

    def _correr(self, *args: str, tiempo: int = 180):
        if not self.disponible():
            raise ErrorFichas("No se encontró biblioteca-studio/lib/consulta.py (SCRIPTS_BIBLIOTECA en core/env).")
        r = subprocess.run([PYTHON, str(self.consulta), *args], capture_output=True, text=True, timeout=tiempo, env=os.environ.copy())
        salida = (r.stdout or "").strip()
        try:
            datos = json.loads(salida) if salida else None
        except ValueError:
            datos = None
        if r.returncode != 0 or datos is None:
            motivo = (r.stderr or salida or "sin respuesta").strip().splitlines()
            raise ErrorFichas((motivo[-1] if motivo else "sin respuesta").replace("[ERROR] ", ""))
        if isinstance(datos, dict) and datos.get("error") and not datos.get("archivo"):
            raise ErrorFichas(str(datos["error"]))
        return datos

    def escritos(self) -> list[dict]:
        """Dónde puede ir una ficha: los escritos y los cursos que se toman (`destinos`, 2026-11-23); con un consulta.py
        anterior, solo los escritos."""
        try:
            return self._correr("destinos")
        except ErrorFichas:
            return self._correr("escritos")

    def formulario(self) -> dict:
        return self._correr("formulario")

    def fichas(self, carpeta: str) -> list[dict]:
        return self._correr("fichas", str(carpeta))

    def nueva(self, carpeta: str, datos: dict, aplicar: bool = False) -> dict:
        args = ["nueva_ficha", str(carpeta), json.dumps(datos, ensure_ascii=False)]
        return self._correr(*(args + (["--aplicar"] if aplicar else [])))

    def cotejar(self, carpeta: str, archivo: str, huella: str, aplicar: bool = False) -> dict:
        return self._correr(*(["cotejar_ficha", str(carpeta), archivo, huella] + (["--aplicar"] if aplicar else [])))


# ------------------------------------------------------------------------------------------------------------ citar
def ruta_indice() -> Path:
    estado = os.environ.get("XDG_STATE_HOME") or str(Path(os.path.expanduser("~")) / ".local" / "state")
    return Path(estado) / "biblioteca" / "indice.json"


def libro_del_indice(calibre_id) -> dict:
    try:
        return (json.loads(ruta_indice().read_text(encoding="utf-8")).get("libros") or {}).get(str(int(calibre_id))) or {}
    except (OSError, ValueError, TypeError):
        return {}


def clave_bibtex(calibre_id) -> str:
    return str(libro_del_indice(calibre_id).get("clave") or "") if calibre_id is not None else ""


def lugar_cita(pagina: str) -> str:
    """«47» → «p.~47»; «cap. 3» queda tal cual."""
    t = (pagina or "").strip()
    if re.fullmatch(r"\d+", t):
        return f"p.~{t}"
    if re.fullmatch(r"[ivxlcdm]+", t, re.I):
        return f"p.~{t}"
    return t


def cita_latex(clave: str, pagina: str = "") -> str:
    if not clave:
        return ""
    lugar = lugar_cita(pagina)
    return f"\\parencite[{lugar}]{{{clave}}}" if lugar else f"\\parencite{{{clave}}}"


# ------------------------------------------------------------------------------------------------------- la IA (C3.3)
def _repo_prompts() -> Path | None:
    """El repo de prompts, por el módulo común de `core` (2026-11-23); sin él, `PROMPTS_DIR` del entorno."""
    ia = entorno.ia_externa()
    if ia is not None:
        return ia.repo_prompts()
    return Path(os.environ["PROMPTS_DIR"]) if os.environ.get("PROMPTS_DIR") else None


def prompt_parafrasis(literal: str, referencia: str, lugar: str, uso: str = "", escrito: str = "") -> dict:
    """{prompt, fuente}: lo que se pega en una IA externa para parafrasear el pasaje (la entrada lleva obra y lugar)."""
    lineas = ["Operación: paráfrasis (una ficha)", f"Obra: {referencia}", f"Lugar: {lugar}"]
    if escrito:
        lineas.append(f"Escrito: {escrito}")
    if uso:
        lineas.append(f"Dónde la usa: {uso}")
    contexto = "\n".join(lineas + ["Pasaje literal:", " ".join(literal.split())])
    repo = _repo_prompts()
    archivo = repo / PASO_PARAFRASIS if repo else None
    cuerpo, fuente, aviso = "", "", ""
    if archivo and archivo.is_file():
        texto = archivo.read_text(encoding="utf-8")
        fuente = PASO_PARAFRASIS
        ia = entorno.ia_externa()
        try:                                     # la limpieza única de los prompts, por el módulo común de core
            cuerpo = ia.para_ia(texto, repo, anexos=False) if ia is not None else ""
            aviso = (ia.aviso_sensible(texto) or "") if ia is not None else ""
        except Exception:
            cuerpo = ""
        if not cuerpo:                           # sin el limpiador, el prompt sin su frontmatter
            cuerpo = re.sub(r"\A---\n.*?\n---\n?", "", texto, flags=re.S).strip()
    if not cuerpo:
        cuerpo = ("Parafrasea el pasaje de la entrada para una ficha de paráfrasis: en español, en tercera persona y en "
                  "presente; 120 palabras o menos; con tus palabras y tu estructura, fiel al original, sin agregar ni valorar; "
                  "sin la cita (el sistema le agrega la referencia APA). Responde solo con el párrafo.")
    return {"prompt": f"{cuerpo}\n\n<entrada>\n{contexto}\n</entrada>\n", "fuente": fuente, "aviso": aviso}


def origen_ia(fecha: str = "", herramienta: str = "") -> dict:
    """El bloque `origen` de una ficha que propuso la IA (C3.3), en la forma única de `core` y sin `verificacion` (la
    ficha la lleva aparte); `herramienta`: «Gemini Notebook» si vino de un cuaderno."""
    o = entorno.origen_llm(herramienta or HERRAMIENTA_IA, verificacion=None)
    if fecha:
        o["fecha"] = fecha[:10]
    return o
