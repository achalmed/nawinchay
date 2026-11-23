"""nawinchay_app/cursos.py — los cursos que la persona toma, en Ñawinchay (plan «aprender y enseñar», fase 2.1), sin Qt.

Objetivo: estudiar un curso tomado, de cualquier modalidad (en línea, presencial, híbrido o de autoestudio), módulo a
  módulo: el estante «Cursos que tomo» de la Biblioteca, cada curso con sus módulos en el orden del curso y su avance, y
  en la Guía el perfil 27 («Material de un curso tomado») con el curso, el módulo, sus evaluaciones y sus bases en el
  paquete.
Método: el registro es el `curso-tomado.yml` de cada curso en `notas/40-cursos-y-formacion/` y lo lee el módulo común
  de core (`core/py-common/curso_tomado.py`, por `entorno.curso_tomado()`). Los módulos de Calibre salen de su serie, en
  su orden; los de la carpeta (un curso presencial), de sus documentos. El avance de cada módulo es el de la base de
  lectura común (el mayor de sus lectores), que no se copia al curso.
Límite: solo lee. Lo del curso tomado es material ajeno: se estudia, no se publica (estándar de docencia §10.2).
"""

from __future__ import annotations

from pathlib import Path

from nawinchay_app import entorno

DOCUMENTOS = (".pdf", ".epub", ".md", ".markdown")
_INDICE: dict[int, tuple[dict, dict]] = {}       # calibre_id → (curso, módulo), de la última carga
_POR_RUTA: dict[str, tuple[dict, dict, dict]] = {}   # enunciado de una evaluación → (curso, módulo o {}, evaluación)
_CARGADO = False


def _avance(progreso: dict | None) -> dict[int, float]:
    """{calibre_id: fracción} de la base de lectura: el mayor avance entre sus lectores (1 si alguno lo terminó)."""
    salida = {}
    for cid, filas in (progreso or {}).items():
        f = [1.0 if g.get("estado") == "complete" else float(g.get("fraccion") or 0) for g in filas]
        if f:
            salida[int(cid)] = max(f)
    return salida


def _documentos(carpeta: str) -> list[Path]:
    p = Path(carpeta)
    if p.is_file():
        return [p] if p.suffix.lower() in DOCUMENTOS else []
    if p.is_dir():
        return sorted(x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in DOCUMENTOS)
    return []


def cargar(progreso: dict | None = None) -> list[dict]:
    """Los cursos tomados con su contrato: [{id, resumen, modulos, error}], en curso primero, luego por empezar,
    terminados y abandonados. Cada módulo lleva sus `documentos` (rutas) si es de la carpeta del curso."""
    global _CARGADO
    ct = entorno.curso_tomado()
    if ct is None:
        return []
    avance = _avance(progreso)
    conexion = None
    try:
        conexion = ct.conectar()
    except Exception:          # noqa: BLE001 — sin Calibre, los cursos de carpeta siguen
        conexion = None
    salida, indice, por_ruta = [], {}, {}
    try:
        for curso in ct.cursos():
            if not curso.get("datos"):
                salida.append({"id": curso["id"], "resumen": {"id": curso["id"], "titulo": curso["id"], "estado": "",
                               "modulos": 0, "terminados": 0}, "modulos": [], "error": curso.get("error", "")})
                continue
            try:
                de_la_serie = curso["datos"].get("coleccion") and not curso["datos"].get("modulos")   # pide Calibre
                mods = ct.modulos(curso, avance=avance, conexion=conexion) if (conexion is not None or not de_la_serie) else []
            except Exception as e:     # noqa: BLE001 — un curso mal escrito no tumba el estante
                salida.append({"id": curso["id"], "resumen": ct.resumen(curso, []), "modulos": [], "error": str(e)})
                continue
            for m in mods:
                m["documentos"] = [str(x) for x in _documentos(m["ruta"])] if m.get("ruta") else []
                if m.get("calibre_id") is not None:
                    indice[int(m["calibre_id"])] = (curso, m)
                for e in m.get("evaluaciones") or []:
                    if e.get("enunciado"):
                        por_ruta[str(Path(e["enunciado"]).resolve())] = (curso, m, e)
            en_modulo = {e.get("id") for m in mods for e in m.get("evaluaciones") or []}
            sueltas = [e for e in ct.evaluaciones(curso) if e.get("id") not in en_modulo]   # un curso sin módulos en Calibre
            for e in sueltas:
                if e.get("enunciado"):
                    por_ruta[str(Path(e["enunciado"]).resolve())] = (curso, {}, e)
            salida.append({"id": curso["id"], "resumen": ct.resumen(curso, mods) | {"sueltas": len(sueltas)}, "modulos": mods,
                           "sueltas": sueltas, "error": ""})
    finally:
        if conexion is not None:
            conexion.close()
    orden = {"en_curso": 0, "por_empezar": 1, "terminado": 2, "abandonado": 3}
    salida.sort(key=lambda c: (orden.get(c["resumen"].get("estado"), 4), c["id"]))
    _INDICE.clear()
    _INDICE.update(indice)
    _POR_RUTA.clear()
    _POR_RUTA.update(por_ruta)
    _CARGADO = True
    return salida


def _asegurar() -> None:
    if not _CARGADO:
        try:
            cargar()
        except Exception:      # noqa: BLE001
            pass


def de_obra(calibre_id: int | None) -> tuple[dict, dict] | None:
    """(curso, módulo) si el libro es un módulo de un curso tomado; None si no. Carga los cursos la primera vez."""
    if calibre_id is None:
        return None
    _asegurar()
    return _INDICE.get(int(calibre_id))


def de_evaluacion(ruta: str | None) -> tuple[dict, dict, dict] | None:
    """(curso, módulo o {}, evaluación) si el archivo es el enunciado de una evaluación de un curso tomado (las de la
    sección de evaluaciones de docencia); None si no."""
    if not ruta:
        return None
    _asegurar()
    return _POR_RUTA.get(str(Path(ruta).resolve()))


def es_del_curso(calibre_id: int | None, ruta: str | None = None) -> bool:
    return de_obra(calibre_id) is not None or de_evaluacion(ruta) is not None


def contexto(calibre_id: int | None, ruta: str | None = None) -> list[str]:
    """Las líneas del paquete de la Guía para un módulo o una evaluación de un curso tomado (el perfil 27 y la técnica 15
    las esperan); [] si no lo es."""
    ev = de_evaluacion(ruta)
    if ev is not None and de_obra(calibre_id) is None:
        curso, modulo, e = ev
        d = curso["datos"]
        lineas = [f"Curso tomado: {d.get('titulo')} — {d.get('institucion')}" + (f", {d['docente']}" if d.get("docente") else ""),
                  f"Evaluación del curso: {e.get('titulo') or e['id']} ({e.get('tipo')})"
                  + (f", del módulo {modulo['id']}, {modulo['titulo']}" if modulo else (f", sesión {e['modulo'][1:]}" if e.get("modulo") else ""))]
        lineas.append("Clave del curso: " + ("la solución está aparte, en el expediente de docencia; quien lee la pegará después de "
                                             "responder sin mirar" if e.get("solucion") else "el curso no trae solución registrada"))
        lineas.append("El material es del curso: se estudia y se practica; no se publica ni se copia a un banco propio.")
        return lineas
    par = de_obra(calibre_id)
    if par is None:
        return []
    curso, modulo = par
    ct = entorno.curso_tomado()
    d = curso["datos"]
    mods = [m for _c, m in _INDICE.values() if _c["id"] == curso["id"]]
    silabo = next((m for m in sorted(mods, key=lambda m: m["id"]) if "syllab" in m["titulo"].lower() or "sílabo" in m["titulo"].lower()
                   or "silabo" in m["titulo"].lower()), None)
    lineas = [f"Curso tomado: {d.get('titulo')} — {d.get('institucion')}" + (f", {d['docente']}" if d.get("docente") else "")
              + f" · {ct.NOMBRE_MODALIDAD.get(d.get('modalidad'), d.get('modalidad') or '')}",
              f"Módulo: {modulo['id']}, {modulo['titulo']} (de {len(mods)} del curso)"]
    if silabo and silabo is not modulo:
        lineas.append(f"Sílabo del curso: «{silabo['titulo']}» (otra obra; pídele a quien lee los objetivos de este módulo si no los dio)")
    ev = [f"{e.get('titulo') or e['id']} ({e.get('tipo')}" + (", con solución" if e.get("solucion") else "") + ")"
          for e in modulo.get("evaluaciones") or []]
    lineas.append("Evaluaciones del módulo: " + ("; ".join(ev) if ev else "no registradas"))
    bases = [f"{b.get('clave') or b.get('ruta')}" + (f" ({b['uso']})" if b.get("uso") else "")
             + ("" if b.get("presente", True) else " [no está hoy en el acervo de datafw]") for b in modulo.get("bases") or []]
    lineas.append("Bases de datos del módulo: " + ("; ".join(bases) if bases else "ninguna registrada"))
    lineas.append("El material es del curso: se estudia y se cita; no se publica ni se copia a un banco propio.")
    return lineas
