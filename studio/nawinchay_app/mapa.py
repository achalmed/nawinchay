"""nawinchay_app/mapa.py — la respuesta de la IA como dato y el mapa de lo leído (pedido del autor, 2026-11-19).

1. `CIERRE` es lo que la Guía añade a cada prompt: que la IA cierre su respuesta con un bloque ```yaml `nawinchay:` con
   lo estructurado (lo captado, lo omitido, lo entendido distinto, conceptos, preguntas, etiquetas y relaciones), cada
   cosa con su lugar [hoja N ¶M] cuando lo tenga.
2. `separar(texto)` saca ese bloque de la respuesta: devuelve el cuerpo para leer y la estructura validada (listas de
   textos o de diccionarios con las claves esperadas; lo demás se descarta). Lo de la IA queda `origen: llm`. El bloque lo
   saca el lector común de los contratos de pegado (`prompts/scripts/pegado.py`, por `core/py-common/ia_externa.py`,
   2026-11-23), que además repara los valores con dos puntos sin comillas; qué claves valen lo decide este módulo.
3. `mapa(sesiones)` junta las estructuras de todas las sesiones de un libro: cada concepto (por su término, sin
   distinguir mayúsculas ni tildes al agrupar) con sus definiciones, lugares y etiquetas, y las relaciones entre ellos.
   El mapa no se ve aquí sino en Biblioteca Studio (decisión del autor): este módulo es el contrato que carga por ruta,
   en solo lectura, sobre las sesiones del diario de cada libro (`diario.estudio["guia"]["sesiones"][*]["estructura"]`).
   Nada se exporta a Obsidian.
"""

from __future__ import annotations

import re
import unicodedata


TIPOS = ("causa", "contrasta", "ejemplifica", "define", "parte_de", "depende_de", "se_relaciona")
NOMBRE_TIPO = {"causa": "causa", "contrasta": "contrasta con", "ejemplifica": "ejemplifica", "define": "define",
               "parte_de": "es parte de", "depende_de": "depende de", "se_relaciona": "se relaciona con"}
LISTAS = ("captado", "omitido", "distinto")
MAXIMO = 40                      # elementos por lista: lo demás se descarta

CIERRE = """

---

Cierre obligatorio para Ñawinchay (el lector donde se estudia este texto): después de tu respuesta, en el idioma de
la persona, añade AL FINAL un solo bloque de código ```yaml con esta forma exacta (omite las claves que no apliquen;
usa solo lo que está en el texto de la entrada; `lugar` como en la entrada, p. ej. «hoja 1 ¶1»):

```yaml
nawinchay:
  tareas:       # lo que quien lee hará ahora, en orden (el plan, los pasos, los ejercicios): breve y accionable
    - titulo: "…"
      detalle: "…"
      minutos: 5
      momento: antes   # antes | durante | despues
      accion: escribir # escribir (quien lee escribe algo) | leer (ir a un lugar) | glosar | fichar | repasar | obra
      lugar: "…"       # para leer: dónde, como en la entrada
  captado:      # lo que la persona entendió bien
    - texto: "…"
      lugar: "hoja 1 ¶1"
  omitido:      # lo esencial que no mencionó
    - texto: "…"
      lugar: "…"
  distinto:     # lo que entendió de otro modo, o su duda, aclarada
    - texto: "…"
      lugar: "…"
  conceptos:
    - termino: "…"
      definicion: "… (en una o dos frases, según el texto)"
      lugar: "…"
  preguntas:    # para seguir pensando o para el repaso
    - "…"
  citas:        # lo que conviene fichar de este pasaje, copiado TAL CUAL del texto (sin cambiar una letra)
    - texto: "…"
      lugar: "…"
      tipo: textual    # textual (se cita entre comillas) | parafrasis (se dice con palabras propias)
      por_que: "…"     # para qué sirve en un escrito, en una frase
  etiquetas: ["…", "…"]          # 3 a 6 temas del pasaje, en minúsculas
  relaciones:   # entre conceptos de arriba
    - de: "…"
      tipo: causa      # causa | contrasta | ejemplifica | define | parte_de | depende_de | se_relaciona
      a: "…"
```
"""


def _lector():
    """El lector común del bloque pegado, o None si Ñawinchay vive fuera del espacio de trabajo (o se cargó por su ruta,
    como hace Biblioteca Studio para el mapa, que no separa nada)."""
    try:
        from nawinchay_app import entorno
    except ImportError:
        return None
    ia = entorno.ia_externa()
    return ia.pegado() if ia is not None else None


def _texto(v, largo: int = 600) -> str:
    return " ".join(str(v).split())[:largo] if v not in (None, "") else ""


def _items(lista, claves: tuple[str, ...]) -> list[dict]:
    salida = []
    for x in (lista or [])[:MAXIMO] if isinstance(lista, list) else []:
        if isinstance(x, dict):
            d = {c: _texto(x.get(c)) for c in claves}
        else:
            d = {claves[0]: _texto(x)} | {c: "" for c in claves[1:]}
        if d[claves[0]]:
            salida.append(d)
    return salida


def separar(texto: str) -> tuple[str, dict | None, str]:
    """(cuerpo, estructura, problema): el cuerpo sin el último bloque yaml de Ñawinchay, la estructura validada (None si
    no la hay o no se pudo leer) y, si no se pudo, por qué (para avisar sin perder la respuesta)."""
    texto = (texto or "").strip()
    pg = _lector()
    if pg is None:
        return texto, None, "" if "nawinchay:" not in texto else "sin el lector común de lo pegado (prompts/scripts/pegado.py)"
    lec = pg.leer(texto, raiz="nawinchay", ultimo=True)
    if lec.datos is not None:
        d = lec.datos
        estructura = {c: _items(d.get(c), ("texto", "lugar")) for c in LISTAS}
        estructura["conceptos"] = _items(d.get("conceptos"), ("termino", "definicion", "lugar"))
        citas = _items(d.get("citas"), ("texto", "lugar", "tipo", "por_que"))
        for c in citas:
            c["tipo"] = "parafrasis" if clave(c["tipo"]).startswith("paraf") else "textual"
        estructura["citas"] = citas
        estructura["respuestas"] = []          # lo que quien lee responde en las tarjetas (Guia.responder)
        tareas = _items(d.get("tareas"), ("titulo", "detalle", "minutos", "momento", "accion", "lugar"))
        for t in tareas:
            cifra = re.search(r"\d+", t["minutos"])          # (no `m`: es el bloque, que se recorta abajo)
            t["minutos"] = int(cifra.group()) if cifra else 0
            t["momento"] = next((x for x in ("antes", "durante", "despues") if clave(t["momento"]).startswith(x[:4])), "")
            t["accion"] = clave(t["accion"]) if clave(t["accion"]) in ACCIONES else accion_de_tarea(t["titulo"], t["detalle"])
        estructura["tareas"] = tareas
        estructura["hechas"] = []              # los títulos de las tareas cumplidas (Guia.marcarTarea)
        estructura["preguntas"] = [_texto(p) for p in (d.get("preguntas") or [])[:MAXIMO] if _texto(p)] if isinstance(d.get("preguntas"), list) else []
        etq = d.get("etiquetas") or []
        estructura["etiquetas"] = [_texto(e, 60).lower() for e in (etq if isinstance(etq, list) else [etq])[:MAXIMO] if _texto(e)]
        rel = _items(d.get("relaciones"), ("de", "tipo", "a"))
        for r in rel:
            r["tipo"] = r["tipo"].lower().replace(" ", "_") if r["tipo"].lower().replace(" ", "_") in TIPOS else "se_relaciona"
        estructura["relaciones"] = [r for r in rel if r["de"] and r["a"]]
        return lec.resto, estructura, ""
    if not re.search(r"```[ \t]*ya?ml|^\s*nawinchay\s*:", texto, re.I | re.M):
        return texto, None, ""                     # sin bloque (o solo con código): la respuesta se lee entera
    return texto, None, (lec.errores[0][0].lower() + lec.errores[0][1:]).rstrip(".") if lec.errores else ""


ACCIONES = ("escribir", "leer", "glosar", "fichar", "repasar", "obra", "otra")


def accion_de(texto: str) -> str:
    """La acción de una tarea que no la trae, por sus verbos: lo que Ñawinchay ofrece para cumplirla."""
    t = clave(texto)
    if "ficha de obra" in t:
        return "obra"
    for accion, raices in (("escribir", ("escrib", "formul", "anot", "respond", "resum", "redact", "evoca", "explica", "pregunt")),
                           ("fichar", ("fich", "cita textual", "parafras")),
                           ("glosar", ("glos", "subray", "marca", "resalt")),
                           ("repasar", ("repas", "autoevalu", "recuerd", "sin mirar")),
                           ("leer", ("lee", "lea ", "lea", "leer", "lectura", "vistazo", "hojea", "revisa el texto", "vuelve al texto"))):
        if any(r in t for r in raices):
            return accion
    return "otra"


# las palabras que llevan una tarea del plan a la técnica de la Guía que la cumple (claves de guia.TECNICAS)
_TECNICAS = (("cierre", ("ficha de obra", "cierre")), ("fichar", ("fichar", "cita textual", "parafras")),
             ("recuperar", ("sin mirar", "evoca", "autoevalu", "recordar", "recuper")), ("resumen", ("resum", "explicar a otro")),
             ("subrayado", ("subray", "revisar lo")), ("vocabulario", ("palabra", "vocabul", "desconocid")),
             ("otra_lengua", ("ingles", "otra lengua", "traduc")), ("explicar", ("niveles", "explicacion")),
             ("conceptos", ("concepto", "termino", "etiqueta")), ("seccion", ("seccion", "capitulo", "estructura del", "argumento")),
             ("parrafo", ("parrafo", "predec")), ("antes", ("vistazo", "pregunta previa", "lo que ya se", "prelectura", "hojea")))


def tecnica_de(titulo: str, momento: str = "") -> str:
    """La técnica de la Guía que cumple una tarea del plan («Vistazo estructural» → antes; «Evocación sin mirar» →
    recuperar), o "" si no se reconoce. El mapa conceptual depende del momento: previo antes de leer, final después."""
    t = clave(titulo)
    if "mapa" in t:
        return "mapa" if momento == "despues" else "mapa_previo"
    for tecnica, raices in _TECNICAS:
        if any(r in t for r in raices):
            return tecnica
    return ""


def accion_de_tarea(titulo: str, detalle: str = "") -> str:
    """La acción por el título y, si el título no la dice, por el detalle (el título manda: «Lea… y anote» es leer)."""
    a = accion_de(titulo)
    return a if a != "otra" else accion_de(detalle)


def clave(termino: str) -> str:
    """El término para agrupar: sin tildes, en minúsculas y con los espacios colapsados."""
    t = unicodedata.normalize("NFKD", termino or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def mapa(sesiones: list[dict]) -> dict:
    """{conceptos: [{termino, definiciones, lugares, etiquetas, veces}], relaciones: [{de, tipo, a}], etiquetas: [[e, n]]}
    de las estructuras de las sesiones de un libro (las más recientes ganan el nombre del concepto)."""
    conceptos: dict[str, dict] = {}
    relaciones: dict[tuple, dict] = {}
    etiquetas: dict[str, int] = {}

    def concepto(termino: str) -> dict:
        k = clave(termino)
        c = conceptos.setdefault(k, {"termino": termino, "definiciones": [], "lugares": [], "etiquetas": [], "veces": 0})
        c["termino"] = termino
        return c

    for s in sesiones:
        e = s.get("estructura") or {}
        etq = e.get("etiquetas") or []
        for x in etq:
            etiquetas[x] = etiquetas.get(x, 0) + 1
        for c in e.get("conceptos") or []:
            d = concepto(c["termino"])
            d["veces"] += 1
            if c.get("definicion") and c["definicion"] not in d["definiciones"]:
                d["definiciones"].append(c["definicion"])
            if c.get("lugar") and c["lugar"] not in d["lugares"]:
                d["lugares"].append(c["lugar"])
            for x in etq:
                if x not in d["etiquetas"]:
                    d["etiquetas"].append(x)
        for r in e.get("relaciones") or []:
            de, a = concepto(r["de"]), concepto(r["a"])
            relaciones[(clave(r["de"]), r["tipo"], clave(r["a"]))] = {"de": de["termino"], "tipo": r["tipo"], "a": a["termino"]}
    lista = sorted(conceptos.values(), key=lambda c: (-c["veces"], clave(c["termino"])))
    return {"conceptos": lista, "relaciones": list(relaciones.values()),
            "etiquetas": sorted(([e, n] for e, n in etiquetas.items()), key=lambda x: (-x[1], x[0]))}
