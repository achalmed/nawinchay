"""nawinchay_app/guia.py — la lectura guiada por prompt, sin Qt: el catálogo de técnicas, el perfil del documento, el
paquete de la parte que se lee y las sesiones guardadas en el diario del libro.

Los prompts viven en el repo de prompts (`15 lectura guiada/`, uno por técnica y uno por tipo de documento), como el de
la paráfrasis (`fichado.prompt_parafrasis`): aquí solo se elige cuál, se arma la entrada y se copia limpio para una IA
externa (`scripts/para_ia_externa.py`, el mismo limpiador de Yachay y Qillqa). Ñawinchay no llama a ningún modelo
(decisiones §1.5); lo que la persona pega de vuelta queda en el diario con `origen: llm` y no entra a la base de lectura
ni a una ficha por su cuenta (C3.3, C12.1).

- **Técnicas** (`TECNICAS`): antes, durante y después de leer, y el cierre de la obra. Cada una dice qué unidades admite
  (el pasaje seleccionado, la hoja, la sección o el capítulo, la obra por su estructura), qué pide a quien lee antes de
  pedirle nada a la IA (la recuperación va antes que la explicación: Roediger y Karpicke, 2006; principio 7 del flujo) y
  adónde lleva en el flujo (glosas, fichas, pasadas, ficha de obra, repaso).
- **Perfiles** (`PERFILES`): cómo cambia la lectura según el documento (artículo, manual, libro académico, norma,
  sentencia, informe, texto formal). El del libro se recuerda en su diario; `sugerir_perfil` propone uno por el título.
- **El paquete** (`paquete`): la obra, el perfil, la unidad con sus localizadores («[p. 45]», «[¶3]») para que toda
  afirmación de la IA tenga su lugar, lo que la persona ya marcó en esa parte y lo que escribió ella.
- **Sesiones** (`Sesiones`): técnica, unidad, lugar, lo escrito por la persona y lo que devolvió la IA, en
  `diario.estudio["guia"]`.
"""

from __future__ import annotations

import shutil

import os
import re
from datetime import datetime
from pathlib import Path

from nawinchay_app import entorno

CARPETA = "15 lectura guiada"
LIMITE = 40_000                 # caracteres de la unidad que viajan (≈ 10 000 palabras); lo demás se pide por partes
# Un cuaderno de Gemini Notebook, medido el 2026-11-22: «Configure Chat › Custom» admite 10 000 caracteres y la caja del chat
# deja de aceptar entre 3 750 y 3 998. Las instrucciones van a la configuración y la entrada, en cada pregunta.
LIMITE_INSTRUCCIONES = 10_000
LIMITE_PREGUNTA = 3_700
MAX_SESIONES = 200
RAPIDAS = ("explicar", "vocabulario", "otra_lengua", "parrafo")      # las que se piden desde la selección
EN = frozenset("the and of to in is that for are with as this be by on not or which from it an at was were these their".split())
ES = frozenset("el la de que y en los las del se por con para una es su al lo como más pero sus le ya o fue este".split())
ARTICULO = re.compile(r"^\s*(?:Art[íi]culo|ART[ÍI]CULO|Art\.)\s+\d")   # el comienzo de un artículo de una norma

MOMENTOS = (("antes", "Antes de leer"), ("durante", "Mientras lee"), ("despues", "Después de leer"), ("cierre", "Al cerrar la obra"))
UNIDADES = (("seleccion", "El pasaje seleccionado"), ("hoja", "Esta hoja"), ("seccion", "Esta sección o capítulo"),
            ("obra", "La obra por su estructura"))

# (clave, momento, título, archivo del prompt, unidades, qué escribe la persona antes, lo que sigue en el flujo, panel)
TECNICAS = (
    ("sesion", "antes", "Plan de la sesión guiada", "prompt_00_sesion_de_lectura_guiada", ("obra", "seccion"),
     "Para qué lee esto y cuánto tiempo tiene", "Empiece la pasada 1 (Pasadas) y siga la técnica que propone el plan.", "pasadas"),
    ("antes", "antes", "Vistazo, lo que ya sé y preguntas previas", "prompt_01_antes_de_leer", ("obra", "seccion"),
     "Lo que ya sabe del tema y lo que espera encontrar", "Lea con sus preguntas a la vista y anote las respuestas como glosas.", "pasadas"),
    ("mapa_previo", "antes", "Mapa conceptual previo (esqueleto)", "prompt_02_mapa_conceptual_previo", ("obra", "seccion"),
     "Los conceptos que cree que aparecerán", "Complete el mapa mientras lee; al terminar, «Mapa: del previo al final».", ""),
    ("parrafo", "durante", "Párrafo a párrafo: predecir, preguntar, aclarar, resumir", "prompt_03_parrafo_a_parrafo",
     ("seleccion", "hoja", "seccion"), "Con sus palabras, qué dice el párrafo y qué no entiende",
     "Marque la idea principal (concepto o cita) y lo que siga oscuro (duda).", "glosas"),
    ("seccion", "durante", "Sección o capítulo: estructura, argumento e idea principal", "prompt_04_seccion_o_capitulo",
     ("seccion", "hoja"), "La idea principal de la sección, sin mirar", "Anote la tesis de la sección y vuelva a lo que no cuadró.", "glosas"),
    ("conceptos", "durante", "Conceptos, términos y etiquetas", "prompt_05_conceptos_y_etiquetas", ("seleccion", "hoja", "seccion"),
     "Los términos que le parecen clave", "Anote cada concepto en su pasaje (Alt+4) y cada dato (Alt+3).", "glosas"),
    ("explicar", "durante", "Explicación por niveles (después de intentarlo)", "prompt_06_explicacion_por_niveles",
     ("seleccion", "hoja"), "Su intento de explicación: qué cree que significa", "Vuelva a explicarlo sin mirar; si aún cojea, márquelo como duda.", "glosas"),
    ("subrayado", "durante", "Revisar lo que subrayé: qué sí, qué no y qué faltó", "prompt_12_revisar_lo_subrayado",
     ("hoja", "seccion", "seleccion"), "Para qué lee; y subraye antes (Alt+1 a Alt+5): la IA revisa lo suyo",
     "Quite lo que sobra, cambie la intención que convenga y marque lo que faltó, con su porqué en la nota.", "glosas"),
    ("vocabulario", "durante", "Palabras desconocidas: inferir, definir y aprender", "prompt_13_palabras_desconocidas",
     ("seleccion", "hoja", "seccion"), "Las palabras que no conoce y lo que cree que significan por el contexto",
     "Cada término clave, como glosa «concepto» con su definición en sus palabras; los que quiera aprender, al repaso.", "glosas"),
    ("otra_lengua", "durante", "Leer en inglés u otra lengua: comprender, glosar y traducir", "prompt_14_leer_en_otra_lengua",
     ("seleccion", "hoja", "seccion"), "Lo que entendió del pasaje, en español, aunque sea poco",
     "Cite siempre el original; su versión en español va como paráfrasis o «traducción propia».", "glosas"),
    ("recuperar", "despues", "Recordar sin mirar y autoevaluarse", "prompt_07_recuperacion_y_autoevaluacion",
     ("seccion", "hoja", "obra"), "Todo lo que recuerda, sin mirar el texto", "Lo que no recordó, vuelva a leerlo; lo esencial, a una ficha para el repaso.", "repaso"),
    ("evaluaciones", "despues", "Estudiar con las evaluaciones del curso", "prompt_15_estudiar_con_las_evaluaciones_del_curso",
     ("obra", "seccion", "hoja"), "Sus respuestas a la evaluación, sin mirar el material ni la clave",
     "Lo que falló, vuelva a estudiarlo en su módulo; las versiones propias, a fichas para el repaso.", "repaso"),
    ("resumen", "despues", "Resumen propio y explicar a otro", "prompt_08_resumen_y_explicar_a_otro", ("seccion", "hoja", "obra"),
     "Su resumen o su explicación para alguien que no leyó", "Corrija su resumen con las páginas que le dio la IA; no copie el suyo.", ""),
    ("mapa", "despues", "Mapa conceptual: del previo al final", "prompt_09_mapa_conceptual_final", ("seccion", "obra"),
     "Su mapa (conceptos y enlaces) o lo que cambió del previo", "El mapa de la obra, en Yachay (C3.6); sus enlaces, a las fichas.", ""),
    ("fichar", "despues", "Qué fichar: citas textuales y paráfrasis", "prompt_10_que_fichar", ("seleccion", "hoja", "seccion"),
     "Para qué escrito o pregunta ficha", "Seleccione cada pasaje propuesto y «Fichar…» (Ctrl+Alt+F): la página se coteja.", "glosas"),
    ("cierre", "cierre", "Cierre: ficha de obra, el escrito y el repaso", "prompt_11_cierre_de_la_obra", ("obra",),
     "Sus respuestas a las seis preguntas de la ficha de obra", "Llévelas a la pestaña Obra con sus palabras y repase en Repaso.", "obra"),
)

# (clave, título, archivo del perfil, palabras del título que lo sugieren)
PERFILES = (
    ("", "Que la IA reconozca el tipo", "", ()),
    ("articulo", "Artículo científico", "prompt_20_perfil_articulo_cientifico", ("article", "artículo", "journal", "revista", "paper")),
    ("texto", "Libro de texto o manual", "prompt_21_perfil_libro_de_texto", ("manual", "introducción a", "introduction to", "fundamentos", "principles of", "principios de", "curso de")),
    ("academico", "Libro académico, tratado o ensayo", "prompt_22_perfil_libro_academico_y_ensayo", ("ensayo", "teoría", "theory", "tratado")),
    ("norma", "Norma jurídica", "prompt_23_perfil_norma_juridica", ("ley ", "ley n", "decreto", "reglamento", "código", "constitución", "ordenanza", "tuo ")),
    ("sentencia", "Sentencia, resolución o dictamen", "prompt_24_perfil_sentencia_y_resolucion", ("sentencia", "resolución", "casación", "exp.", "expediente", "dictamen", "stc ")),
    ("informe", "Informe técnico o de política pública", "prompt_25_perfil_informe_tecnico_y_de_politica", ("informe", "reporte", "report", "memoria anual", "policy", "documento de trabajo", "working paper")),
    ("curso", "Material de un curso tomado", "prompt_27_perfil_curso_tomado", ("syllabus", "sílabo", "silabo")),
    ("formal", "Texto matemático o formal", "prompt_26_perfil_texto_matematico_y_formal", ("matemática", "mathemat", "álgebra", "algebra", "cálculo", "calculus", "análisis real", "topolog", "probabilid", "teorema")),
)

FALLA_PROMPT = ("Eres un acompañante de lectura. No leas por quien lee: primero pídele lo que pide la entrada («Lo que escribe quien "
                "lee»), después corrige, completa o discrepa. Toda afirmación sobre el texto lleva su lugar entre corchetes "
                "(«[p. 45]», «[¶3]»); lo que no está en el texto se marca como tuyo. Técnica pedida: {titulo}.")


# ------------------------------------------------------------------------------------------------------ el catálogo
def tecnica(clave: str) -> dict:
    for c, momento, titulo, archivo, unidades, pide, sigue, panel in TECNICAS:
        if c == clave:
            return {"clave": c, "momento": momento, "titulo": titulo, "archivo": archivo, "unidades": list(unidades), "pide": pide,
                    "sigue": sigue, "panel": panel}
    raise KeyError(clave)


def catalogo() -> list[dict]:
    """Las técnicas en su orden, con el nombre de su momento (para agrupar la lista)."""
    nombres = dict(MOMENTOS)
    return [dict(tecnica(c), momentoTexto=nombres[m]) for c, m, *_r in TECNICAS]


def perfil(clave: str) -> dict:
    for c, titulo, archivo, _p in PERFILES:
        if c == clave:
            return {"clave": c, "titulo": titulo, "archivo": archivo}
    return {"clave": "", "titulo": PERFILES[0][1], "archivo": ""}


def sugerir_perfil(titulo: str, formato: str = "", hojas: int = 0) -> str:
    """Un perfil propuesto por el título (la persona lo cambia; el del libro se recuerda en su diario)."""
    t = f" {titulo.lower()} "
    for c, _t, _a, palabras in PERFILES[1:]:
        if any(p in t for p in palabras):
            return c
    if formato == "pdf" and 0 < hojas <= 45:
        return "articulo"
    return ""


def lengua(texto: str) -> str:
    """«inglés», «español» u «otra» por las palabras más frecuentes de cada lengua; «» si el texto es muy corto."""
    palabras = re.findall(r"[a-záéíóúñü]+", texto.lower())[:3000]
    if len(palabras) < 12:
        return ""
    en, es = sum(w in EN for w in palabras), sum(w in ES for w in palabras)
    if en >= 3 * max(es, 1) and en / len(palabras) > 0.08:
        return "inglés"
    if es >= 2 * max(en, 1) and es / len(palabras) > 0.08:
        return "español"
    return "otra"


def unidades_de(clave: str, formato: str, hay_seleccion: bool) -> list[dict]:
    """Las unidades que admite la técnica y que este libro tiene ahora (un EPUB no tiene hojas; sin selección no hay pasaje)."""
    admite = tecnica(clave)["unidades"]
    salida = []
    for c, texto in UNIDADES:
        if c not in admite or (c == "seleccion" and not hay_seleccion) or (c == "hoja" and formato != "pdf"):
            continue
        salida.append({"clave": c, "texto": "Este capítulo" if (c == "seccion" and formato in ("epub", "md")) else texto})
    return salida


# --------------------------------------------------------------------------------------------------- las unidades
def seccion_de_pdf(esquema: list[dict], hoja: int, hojas: int) -> tuple[int, int, str]:
    """La sección del índice del PDF que contiene la hoja: (desde, hasta, título). Se toma la entrada más honda que la
    contiene; sin índice, la hoja sola."""
    mejor = None
    for i, e in enumerate(esquema):
        if e["hoja"] > hoja:
            continue
        siguiente = next((x["hoja"] for x in esquema[i + 1:] if x["nivel"] <= e["nivel"]), hojas + 1)
        if hoja < siguiente and (mejor is None or e["nivel"] >= mejor[3]):
            mejor = (e["hoja"], max(e["hoja"], siguiente - 1), e["titulo"], e["nivel"])
    if not mejor:
        return hoja, hoja, ""
    return mejor[0], min(mejor[1], hojas), mejor[2]


# los PDF por partes que Ñawinchay dejó en Descargas en esta sesión: los únicos que borra (nunca vacía Descargas)
CREADOS_PARA_IA: list[Path] = []


def carpeta_para_ia() -> Path:
    """Descargas (2026-11-20, pedido del autor): `DESCARGAS_DIR` de core/env (la carpeta de descargas del escritorio,
    `xdg-user-dir DOWNLOAD`); fuera del espacio de trabajo, ~/Downloads."""
    if os.environ.get("DESCARGAS_DIR"):
        return Path(os.environ["DESCARGAS_DIR"])
    try:
        from nawinchay_app import entorno
        env = entorno.core_env()
        if env is not None and getattr(env, "DESCARGAS_DIR", None):
            return Path(env.DESCARGAS_DIR)
    except Exception:
        pass
    return Path(os.path.expanduser("~")) / "Downloads"


def preparacion_para_ia() -> Path:
    """Donde Raphi deja la extracción antes de llevarla a Descargas con su nombre: en la caché, y se vacía al instante."""
    cache = os.environ.get("XDG_CACHE_HOME") or str(Path(os.path.expanduser("~")) / ".cache")
    return Path(cache) / "nawinchay" / "para-la-ia"


def vaciar_para_ia() -> None:
    """Borra los PDF por partes que Ñawinchay dejó en Descargas en esta sesión (y la preparación): nada más."""
    for f in list(CREADOS_PARA_IA) + list(preparacion_para_ia().glob("*.pdf")):
        try:
            f.unlink()
        except OSError:
            pass
    CREADOS_PARA_IA.clear()


def destino_libre(carpeta: Path, nombre: str) -> Path:
    """`carpeta/nombre` o, si ya hay uno así (de quien lee), «nombre (2).pdf», «(3)»…: nunca se pisa un archivo."""
    destino = carpeta / nombre
    n = 2
    while destino.exists() and destino not in CREADOS_PARA_IA:
        destino = carpeta / f"{Path(nombre).stem} ({n}){Path(nombre).suffix}"
        n += 1
    return destino


def nombre_para_ia(obra: str, parte: str, desde: int, hasta: int) -> str:
    """«Macroeconomía — Primera parte (hojas 43-100).pdf»: lo que se ve al adjuntarlo en el chat."""
    limpio = lambda t: " ".join(re.sub(r'[\\/:*?"<>|]', " ", t or "").split())[:80]
    trozos = [x for x in (limpio(obra), limpio(parte)) if x]
    return f"{' — '.join(trozos) or 'Parte'} (hojas {desde}-{hasta}).pdf"


def raphi_ejecutable() -> str | None:
    """Raphi, aunque el escritorio no tenga ~/.local/bin en el PATH (lanzado desde el menú): el del PATH, el de
    ~/.local/bin o el lanzador del repo hermano `raphi/` del espacio de trabajo."""
    encontrado = shutil.which("raphi")
    if encontrado:
        return encontrado
    candidatos = [Path(os.path.expanduser("~")) / ".local" / "bin" / "raphi"]
    d = Path(__file__).resolve().parent
    while d != d.parent:
        candidatos.append(d / "raphi" / "run.sh")
        d = d.parent
    return next((str(c) for c in candidatos if c.is_file() and os.access(c, os.X_OK)), None)


def orden_para_ia(ruta: str, desde: int, hasta: int, carpeta: Path) -> list[str] | None:
    """La orden que saca las hojas [desde, hasta] del PDF a `carpeta` con Raphi (`raphi extraer`, la herramienta de PDF
    del ecosistema), o None si no se encuentra (entonces `extraer_para_ia`, con pikepdf, en el proceso). qpdf no: su
    perfil de AppArmor no le deja escribir en la caché."""
    raphi = raphi_ejecutable()
    return [raphi, "extraer", ruta, "--paginas", f"{desde}-{hasta}", "-o", str(carpeta)] if raphi else None


def extraer_para_ia(ruta: str, desde: int, hasta: int, destino: Path) -> None:
    """Sin Raphi: las hojas [desde, hasta] a `destino` con pikepdf (la misma biblioteca que usa Raphi)."""
    import pikepdf
    with pikepdf.open(ruta) as origen, pikepdf.new() as nuevo:
        for i in range(max(1, desde), min(hasta, len(origen.pages)) + 1):
            nuevo.pages.append(origen.pages[i - 1])
        nuevo.save(destino)


def ruta_de_lectura(indice: list[dict], total: int, actual: int, sesiones: list[dict] | None = None) -> dict:
    """La hoja de ruta de la obra (2026-11-20, pedido del autor): sus unidades (los capítulos: las entradas menos hondas
    del índice; si son menos de dos, las del nivel siguiente) con su tramo [desde, hasta] en hojas (PDF) o capítulos
    (EPUB), su estado según dónde se lee (`actual`: leída antes, en curso, pendiente después) y las sesiones guiadas
    hechas en ella (por su `posicion`). `indice`: [{titulo, nivel, posicion}]. Sin índice, ninguna unidad."""
    entradas = [e for e in indice if e.get("posicion")]
    if not entradas or not total:
        return {"hay": False, "unidades": []}
    niveles = sorted({e.get("nivel", 0) for e in entradas})
    nivel = niveles[0]
    if len([e for e in entradas if e.get("nivel", 0) == nivel]) < 2 and len(niveles) > 1:
        nivel = niveles[1]
    tope = [e for e in entradas if e.get("nivel", 0) <= nivel]
    tope.sort(key=lambda e: e["posicion"])
    unidades = []
    for i, e in enumerate(tope):
        desde = int(e["posicion"])
        hasta = int(tope[i + 1]["posicion"]) - 1 if i + 1 < len(tope) else int(total)
        hasta = max(desde, hasta)
        estado = "leida" if actual > hasta else "en_curso" if desde <= actual <= hasta else "pendiente"
        hechas = [s for s in (sesiones or []) if s.get("posicion") and desde <= int(s["posicion"]) <= hasta]
        unidades.append({"titulo": e.get("titulo") or f"Unidad {i + 1}", "desde": desde, "hasta": hasta, "estado": estado,
                         "pagina": e.get("pagina", ""), "sesiones": len(hechas),
                         "plan": any(s.get("tecnica") == "sesion" for s in hechas)})
    leidas = sum(u["estado"] == "leida" for u in unidades)
    return {"hay": True, "unidades": unidades, "leidas": leidas, "total": len(unidades), "actual": actual, "hojas": int(total),
            "enCurso": next((i for i, u in enumerate(unidades) if u["estado"] == "en_curso"), -1)}


def parrafos(texto: str) -> list[str]:
    """Los párrafos de un texto: los bloques del motor de flujo o las líneas en blanco del PDF; si el PDF no deja
    líneas en blanco, se cortan donde una línea termina en punto y la siguiente empieza en mayúscula."""
    texto = texto.replace(" ", "\n").replace("\r", "")
    texto = re.sub(r"[­￾]\s*", "", texto)          # el guion blando de corte de línea (QtPdf lo da como U+FFFE)
    if "\n\n" in texto.strip():
        bloques = re.split(r"\n\s*\n", texto)
    else:
        bloques, actual = [], []
        for linea in texto.split("\n"):
            if ARTICULO.match(linea) and "".join(actual).strip():      # en una norma, cada artículo abre párrafo
                bloques.append(" ".join(actual))
                actual = []
            actual.append(linea)
            if re.search(r"[.:?!»”)]\s*$", linea) and len(" ".join(actual)) > 200:
                bloques.append(" ".join(actual))
                actual = []
        if actual:
            bloques.append(" ".join(actual))
    salida = []
    for b in bloques:
        b = re.sub(r"-\n(?=\w)", "", b)
        b = " ".join(b.split())
        if b:
            salida.append(b)
    return salida


def con_parrafos(texto: str, lugar: str = "") -> str:
    """El texto con cada párrafo numerado («[p. 45 ¶2] …»), para que la IA y quien lee se refieran a lo mismo."""
    pref = f"{lugar} " if lugar else ""
    return "\n".join(f"[{pref}¶{i}] {p}" for i, p in enumerate(parrafos(texto), start=1))


def recortar(partes: list[str], limite: int = LIMITE) -> tuple[str, str]:
    """Las partes (una por hoja o por bloque) hasta el límite; (texto, nota de lo que quedó fuera)."""
    dentro, total = [], 0
    for i, p in enumerate(partes):
        if total + len(p) > limite and dentro:
            return "\n\n".join(dentro), f"[Recortado: faltan {len(partes) - i} de {len(partes)} partes. Pida la siguiente parte cuando termine esta.]"
        dentro.append(p)
        total += len(p)
    return "\n\n".join(dentro), ""


# ------------------------------------------------------------------------------------------------------ el paquete
def paquete(*, tecnica_clave: str, perfil_clave: str, obra: dict, unidad: dict, texto: str, glosas: list[dict] | None = None,
            escrito_por_quien_lee: str = "", pasada: str = "", sesiones_previas: list[dict] | None = None,
            idioma: str = "", consultadas: list[dict] | None = None, destino: str = "chat",
            curso: list[str] | None = None) -> str:
    """La entrada que acompaña al prompt. `obra`: titulo, autores, clave, formato, calibre_id. `unidad`: clave, nombre
    (p. ej. «cap. 3, El mercado») y lugar (p. ej. «pp. 45-60»). `destino` «cuaderno» (2026-11-22): la obra ya es una fuente
    del cuaderno de Gemini Notebook, en su PDF; el texto de la unidad no viaja, solo dónde está. `curso`: las líneas del
    curso tomado al que pertenece la obra (`cursos.contexto`; 2026-11-23), que el perfil 27 espera."""
    t, pf = tecnica(tecnica_clave), perfil(perfil_clave)
    lineas = [f"Técnica: {t['titulo']} ({dict(MOMENTOS)[t['momento']].lower()})",
              f"Obra: {obra.get('titulo') or 'sin título'}" + (f" — {obra['autores']}" if obra.get("autores") else ""),
              f"Clave para citar: {obra.get('clave') or 'sin clave'}",
              f"Tipo de documento: {pf['titulo'] if pf['clave'] else 'por reconocer'}",
              f"Unidad: {unidad.get('nombre') or unidad.get('clave')}" + (f" ({unidad['lugar']})" if unidad.get("lugar") else "")]
    lineas += list(curso or [])
    if idioma and idioma != "español":
        lineas.append(f"Lengua del texto: {idioma} (quien lee es hispanohablante: responde en español y cita el original)")
    if pasada:
        lineas.append(f"Pasada en curso: {pasada}")
    previas = [s for s in (sesiones_previas or []) if s.get("tecnica")][-5:]
    if previas:
        lineas.append("Sesiones guiadas anteriores de esta obra: "
                      + "; ".join(f"{tecnica(s['tecnica'])['titulo']} ({s.get('lugar') or s.get('unidad')}, {s.get('fecha', '')[:10]})"
                                  for s in previas if any(s["tecnica"] == c for c, *_r in TECNICAS)))
    respondidas = [r for s in previas for r in ((s.get("estructura") or {}).get("respuestas") or [])][-8:]
    if respondidas:
        lineas.append("Lo que quien lee respondió a lo que le planteaste antes (tenlo en cuenta): "
                      + " | ".join(f"«{r['pregunta']}» → {r['texto']}" for r in respondidas))
    lineas.append(f"Lo que pide la técnica a quien lee: {t['pide']}.")
    lineas += ["", "Lo que escribe quien lee (sin mirar el texto, antes de pedir nada):",
               escrito_por_quien_lee.strip() or "(aún nada: pídeselo antes de explicar o corregir)"]
    marcas = [g for g in (glosas or []) if g.get("texto")]
    if marcas:
        lineas += ["", "Lo que quien lee ya marcó en esta parte (intención, pasaje, lugar, nota):"]
        for g in marcas[:60]:
            lugar = f"p. {g['pagina']}" if g.get("pagina") else (g.get("capitulo") or "")
            nota = f" — nota: {g['nota']}" if g.get("nota") else ""
            lineas.append(f"- [{g.get('intencion') or 'marca'}] «{' '.join(g['texto'].split())[:400]}» ({lugar}){nota}")
    vistas = [c for c in (consultadas or []) if c.get("palabra")][-40:]
    if vistas:
        lineas += ["", "Palabras que quien lee buscó en el diccionario mientras leía (palabra, lugar): "
                   + "; ".join(f"{c['palabra']} ({c.get('lugar') or 's/l'})" for c in vistas)]
    if destino == "cuaderno":
        donde = unidad.get("lugar") or unidad.get("nombre") or "la obra"
        lineas += ["", f"El texto de la unidad no va aquí: está entre las fuentes de este cuaderno, en el PDF de la obra. Lee "
                       f"solo {unidad.get('nombre') or 'esa parte'} ({donde}). Para citar, copia entre «…» el pasaje literal y "
                       "su página impresa: los rótulos «¶» no existen en esta fuente."]
        return "\n".join(lineas)
    lineas += ["", "El texto de la unidad (cada parte con su lugar; cita siempre ese lugar):", texto.strip() or "(sin texto: un PDF escaneado sin capa de texto)"]
    return "\n".join(lineas)


def _repo_prompts() -> Path | None:
    """El repo de prompts, por el módulo común de `core` (2026-11-23); sin él, `PROMPTS_DIR` del entorno."""
    ia = entorno.ia_externa()
    if ia is not None:
        return ia.repo_prompts()
    return Path(os.environ["PROMPTS_DIR"]) if os.environ.get("PROMPTS_DIR") else None


def _limpio(archivo: Path, repo: Path, destino: str = "chat", nota: bool = True) -> str:
    """El prompt traducido para una IA externa por el traductor del repo (por el módulo común de `core`); sin él, el
    cuerpo sin su frontmatter."""
    texto = archivo.read_text(encoding="utf-8")
    ia = entorno.ia_externa()
    try:
        if ia is not None:
            extra = {} if destino == "chat" else {"nota": nota}
            return ia.para_ia(texto, repo, destino=destino, anexos=False, **extra)
    except Exception:                             # un traductor roto no impide copiar: el prompt sin su frontmatter
        pass
    return re.sub(r"\A---\n.*?\n---\n?", "", texto, flags=re.S).strip()


def aviso_de(*archivos: Path) -> str:
    """El aviso C12.3 de los prompts que se copian (su `datos_sensibles`), o "" si ninguno lo pide."""
    ia = entorno.ia_externa()
    if ia is None:
        return ""
    for a in archivos:
        if a and a.is_file():
            aviso = ia.aviso_sensible(a.read_text(encoding="utf-8"))
            if aviso:
                return aviso
    return ""


def prompt(tecnica_clave: str, perfil_clave: str, entrada: str) -> dict:
    """{prompt, fuente, perfil}: el prompt de la técnica, el del perfil (si lo hay) y la entrada, listo para pegar."""
    t, pf = tecnica(tecnica_clave), perfil(perfil_clave)
    repo = _repo_prompts()
    cuerpo = fuente = fuente_perfil = ""
    if repo:
        archivo = repo / CARPETA / f"{t['archivo']}.md"
        if archivo.is_file():
            cuerpo, fuente = _limpio(archivo, repo), f"{CARPETA}/{archivo.name}"
    if not cuerpo:
        cuerpo = FALLA_PROMPT.format(titulo=t["titulo"])
    partes = [cuerpo]
    if pf["archivo"] and repo:
        archivo = repo / CARPETA / f"{pf['archivo']}.md"
        if archivo.is_file():
            fuente_perfil = f"{CARPETA}/{archivo.name}"
            partes.append(f"\n\n---\n\nPerfil del documento que se lee ({pf['titulo']}): aplícalo a la técnica de arriba; si discrepan "
                          f"en cómo se lee este tipo de documento, manda el perfil; en qué entregar, manda la técnica.\n\n{_limpio(archivo, repo)}")
    from nawinchay_app.mapa import CIERRE             # 2026-11-19: lo estructurado al final, para leerlo y para el mapa
    partes.append(CIERRE)
    partes.append(f"\n\n<entrada>\n{entrada}\n</entrada>\n")
    aviso = aviso_de(*(repo / f for f in (fuente, fuente_perfil) if f)) if repo else ""
    return {"prompt": "".join(partes), "fuente": fuente, "perfil": fuente_perfil, "aviso": aviso}


# ------------------------------------------------------------------------------------------------- un cuaderno
FALLA_CUADERNO = ("> Instrucciones de este chat de un cuaderno de Gemini Notebook: la obra ya está entre las fuentes, en su PDF; "
                  "cada mensaje trae la entrada (qué parte se lee y lo que escribe quien lee). Tras cada afirmación sobre la obra, "
                  "copia entre «…» el pasaje literal que la respalda (de 8 a 40 palabras, tal cual) y su página impresa.\n\n")
PERFIL_SE_SUMA = ("\n\n---\n\nPerfil del documento que se lee ({titulo}): aplícalo a la técnica de arriba; si discrepan en cómo "
                  "se lee este tipo de documento, manda el perfil; en qué entregar, manda la técnica.\n\n")
# lo que se deja fuera del perfil si las instrucciones no caben, en este orden (el flujo es lo último que se recorta)
SECCIONES_PRESCINDIBLES = ("## 7 Formato", "## 6 Restricciones", "## 3 Objetivo", "## 1 Rol")
NOTA_RECORTE = "\n\n[El perfil va recortado para caber en la configuración del chat.]"


def _sin_seccion(texto: str, titulo: str) -> str:
    return re.sub(r"(?ms)^%s.*?(?=^## |\Z)" % re.escape(titulo), "", texto).strip()


def encajar(tecnica_texto: str, perfil_titulo: str, perfil_texto: str, limite: int = LIMITE_INSTRUCCIONES) -> tuple[str, bool]:
    """Las instrucciones del chat (la técnica y, si cabe, el perfil) en `limite` caracteres: (texto, recortado). Si no
    caben, el perfil pierde primero su formato, sus restricciones, su objetivo y su rol, y después las últimas líneas de su
    flujo; la técnica no se recorta salvo que sola no quepa."""
    if not perfil_texto:
        return (tecnica_texto, False) if len(tecnica_texto) <= limite else (tecnica_texto[:limite - 80].rstrip() + "\n\n[Recortado.]", True)
    cabeza = tecnica_texto + PERFIL_SE_SUMA.format(titulo=perfil_titulo)
    perfil_txt, recortado = perfil_texto, False
    for titulo in SECCIONES_PRESCINDIBLES:
        if len(cabeza) + len(perfil_txt) <= limite:
            break
        perfil_txt, recortado = _sin_seccion(perfil_txt, titulo), True
    lineas = perfil_txt.split("\n")
    while len(cabeza) + len("\n".join(lineas)) + len(NOTA_RECORTE) > limite and len(lineas) > 1:
        lineas.pop()
        recortado = True
    if len(cabeza) + len("\n".join(lineas)) > limite:           # ni el comienzo del perfil cabe: la técnica sola
        return encajar(tecnica_texto, "", "", limite)[0], True
    return cabeza + "\n".join(lineas).rstrip() + (NOTA_RECORTE if recortado else ""), recortado


def pregunta_para_cuaderno(tecnica_titulo: str, entrada: str, limite: int = LIMITE_PREGUNTA) -> tuple[str, bool]:
    """El mensaje del chat: la técnica y la entrada, en `limite` caracteres: (texto, recortado). Si no cabe, se quitan primero
    las últimas glosas de la lista de lo marcado, después las palabras buscadas y las sesiones anteriores, y al final se corta."""
    def armar(e):
        return f"Técnica: {tecnica_titulo}. Sigue las instrucciones de este chat; esta es la entrada.\n\n<entrada>\n{e.strip()}\n</entrada>"
    lineas, recortado = entrada.split("\n"), False
    prescindibles = (lambda l: l.startswith("- ["), lambda l: l.startswith("Palabras que quien lee buscó"),
                     lambda l: l.startswith("Sesiones guiadas anteriores"), lambda l: l.startswith("Lo que quien lee respondió"))
    for es in prescindibles:
        while len(armar("\n".join(lineas))) > limite and any(es(l) for l in lineas):
            i = max(k for k, l in enumerate(lineas) if es(l))
            del lineas[i]
            recortado = True
    texto = armar("\n".join(lineas))
    if len(texto) > limite:
        texto, recortado = armar("\n".join(lineas)[:limite - 200].rstrip() + " […]"), True
    return texto, recortado


def para_cuaderno(tecnica_clave: str, perfil_clave: str, entrada: str) -> dict:
    """Para un cuaderno de Gemini Notebook (2026-11-22): {instrucciones, pregunta, recortado, fuente, perfil}. Las
    instrucciones (la técnica y el perfil condensados por el destino «cuaderno» del repo de prompts) van una vez a «Configure
    Chat › Custom»; la pregunta (la entrada), a la caja del chat. Sin el cierre en YAML de la Guía: no cabe en la
    configuración y lo importado del cuaderno no alimenta todavía el mapa."""
    t, pf = tecnica(tecnica_clave), perfil(perfil_clave)
    repo = _repo_prompts()
    cuerpo = fuente = fuente_perfil = perfil_txt = ""
    if repo:
        archivo = repo / CARPETA / f"{t['archivo']}.md"
        if archivo.is_file():
            cuerpo, fuente = _limpio(archivo, repo, "cuaderno"), f"{CARPETA}/{archivo.name}"
        if pf["archivo"]:
            archivo = repo / CARPETA / f"{pf['archivo']}.md"
            if archivo.is_file():
                perfil_txt, fuente_perfil = _limpio(archivo, repo, "cuaderno", nota=False), f"{CARPETA}/{archivo.name}"
    if not cuerpo:
        cuerpo = FALLA_CUADERNO + FALLA_PROMPT.format(titulo=t["titulo"])
    instrucciones, recorte_i = encajar(cuerpo, pf["titulo"], perfil_txt)
    pregunta, recorte_p = pregunta_para_cuaderno(t["titulo"], entrada)
    aviso = aviso_de(*(repo / f for f in (fuente, fuente_perfil) if f)) if repo else ""
    return {"instrucciones": instrucciones, "pregunta": pregunta, "recortado": {"instrucciones": recorte_i, "pregunta": recorte_p},
            "fuente": fuente, "perfil": fuente_perfil, "aviso": aviso}


# ------------------------------------------------------------------------------------------------------- sesiones
def marcar_tarea(hechas: list[str], titulo: str, hecha: bool) -> list[str]:
    return [h for h in hechas if h != titulo] + ([titulo] if hecha else [])


def anotar_respuesta(respuestas: list[dict], clave: str, pregunta: str, texto: str) -> list[dict]:
    """La lista de respuestas con la de (clave, pregunta) puesta, cambiada o, si el texto está vacío, quitada."""
    otras = [r for r in respuestas if not (r.get("clave") == clave and r.get("pregunta") == pregunta)]
    texto = " ".join((texto or "").split())[:2000]
    return otras + ([{"clave": clave, "pregunta": pregunta, "texto": texto, "fecha": ahora()}] if texto else [])


def ahora() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class Sesiones:
    """Las sesiones guiadas de un libro, en su diario (`diario.estudio["guia"]`): el perfil elegido y cada sesión."""

    def __init__(self, diario):
        self.diario = diario
        g = diario.estudio.setdefault("guia", {})
        g.setdefault("perfil", None)
        g.setdefault("sesiones", [])
        g.setdefault("borrador", {})
        g.setdefault("consultadas", [])

    @property
    def datos(self) -> dict:
        return self.diario.estudio["guia"]

    @property
    def perfil(self) -> str | None:
        return self.datos.get("perfil")

    def fijar_perfil(self, clave: str) -> None:
        if clave not in [c for c, *_r in PERFILES]:
            raise ValueError(f"perfil desconocido: {clave}")
        self.datos["perfil"] = clave
        self.diario.guardar()

    def borrador(self, tecnica_clave: str) -> str:
        return self.datos["borrador"].get(tecnica_clave, "")

    def fijar_borrador(self, tecnica_clave: str, texto: str) -> None:
        if self.datos["borrador"].get(tecnica_clave, "") != texto:
            self.datos["borrador"][tecnica_clave] = texto
            self.diario.guardar()

    @property
    def lista(self) -> list[dict]:
        return list(self.datos["sesiones"])

    def guardar(self, *, tecnica_clave: str, perfil_clave: str, unidad: str, lugar: str, propio: str, respuesta: str = "",
                fuente: str = "", estructura: dict | None = None, posicion: int | None = None) -> dict:
        """Una sesión: lo escrito por quien lee (propio) y, si la hubo, la respuesta de la IA (origen llm, sin cotejar)."""
        tecnica(tecnica_clave)
        if not (propio.strip() or respuesta.strip()):
            raise ValueError("No hay nada que guardar: escriba lo suyo o pegue lo de la IA.")
        s = {"id": f"g{len(self.datos['sesiones']) + 1}-{datetime.now().strftime('%Y%m%d%H%M%S')}", "fecha": ahora(),
             "tecnica": tecnica_clave, "perfil": perfil_clave, "unidad": unidad, "lugar": lugar, "propio": propio.strip(),
             "respuesta": respuesta.strip(), "fuente": fuente}
        if posicion:
            s["posicion"] = int(posicion)          # la hoja (PDF) o el capítulo (EPUB) donde se hizo: la hoja de ruta
        if estructura:
            s["estructura"] = estructura          # lo que la IA devolvió en su bloque (mapa.separar); lo lee Biblioteca Studio
        if respuesta.strip():
            s["origen_respuesta"] = entorno.origen_llm("Un chat de IA externo, con el prompt de la lectura guiada de Ñawinchay")
        self.datos["sesiones"].append(s)
        del self.datos["sesiones"][:-MAX_SESIONES]
        self.datos["borrador"].pop(tecnica_clave, None)
        self.diario.guardar()
        return s

    def marcar(self, id_: str, titulo: str, hecha: bool) -> bool:
        """Una tarea del plan de una sesión guardada, cumplida o no."""
        for s in self.datos["sesiones"]:
            if s["id"] == id_ and s.get("estructura"):
                s["estructura"]["hechas"] = marcar_tarea(s["estructura"].get("hechas") or [], titulo, hecha)
                self.diario.guardar()
                return True
        return False

    def responder(self, id_: str, clave: str, pregunta: str, texto: str) -> bool:
        """La respuesta de quien lee a una tarjeta (lo que faltó, lo entendido distinto, una pregunta) de una sesión guardada."""
        for s in self.datos["sesiones"]:
            if s["id"] == id_ and s.get("estructura"):
                s["estructura"]["respuestas"] = anotar_respuesta(s["estructura"].get("respuestas") or [], clave, pregunta, texto)
                self.diario.guardar()
                return True
        return False

    @property
    def consultadas(self) -> list[dict]:
        return list(self.datos.get("consultadas", []))

    def consultar(self, palabra: str, lugar: str = "") -> None:
        """Una palabra buscada con «Definir»: la técnica de vocabulario la recibe para decidir cuáles aprender."""
        palabra = " ".join(palabra.split())[:80]
        if not palabra:
            return
        lista = self.datos.setdefault("consultadas", [])
        if lista and lista[-1].get("palabra") == palabra:
            return
        lista.append({"palabra": palabra, "lugar": lugar, "fecha": ahora()})
        del lista[:-500]
        self.diario.guardar()

    def quitar(self, id_: str) -> bool:
        antes = len(self.datos["sesiones"])
        self.datos["sesiones"] = [s for s in self.datos["sesiones"] if s["id"] != id_]
        if len(self.datos["sesiones"]) != antes:
            self.diario.guardar()
            return True
        return False
