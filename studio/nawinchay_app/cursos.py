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

DOCUMENTOS = (".pdf", ".epub", ".md", ".markdown")       # los que se leen aquí; los demás (Excel, cuadernos…), fuera
OCULTOS = ("metadata.yml", ".directory", "README.md")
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


def _documentos(carpeta: str | None) -> list[Path]:
    """Los archivos de una sesión de la carpeta del curso: los que se leen aquí y los que abre otra aplicación (un libro
    de Excel, un cuaderno), sin los ocultos ni los metadatos."""
    if not carpeta:
        return []
    p = Path(carpeta)
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(x for x in p.rglob("*") if x.is_file() and not x.name.startswith(".") and x.name not in OCULTOS)
    return []


def se_lee_aqui(ruta: str) -> bool:
    return Path(ruta).suffix.lower() in DOCUMENTOS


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
                m["documentos"] = [str(x) for x in _documentos(m.get("ruta"))]
                m["soluciones"] = [str(x) for x in _documentos(m.get("solucion"))]
                if m.get("calibre_id") is not None:
                    indice[int(m["calibre_id"])] = (curso, m)
                for e in m.get("evaluaciones") or []:
                    for doc in _documentos(e.get("enunciado")):
                        por_ruta[str(doc.resolve())] = (curso, m, e)
            en_modulo = {e.get("id") for m in mods for e in m.get("evaluaciones") or []}
            sueltas = [e for e in ct.evaluaciones(curso) if e.get("id") not in en_modulo]   # un curso sin módulos en Calibre
            for e in sueltas:
                for doc in _documentos(e.get("enunciado")):
                    por_ruta[str(doc.resolve())] = (curso, {}, e)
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


def solucion_de(ruta: str | None) -> str:
    """La solución (la clave del curso) de la evaluación abierta, si el expediente la trae; "" si no."""
    ev = de_evaluacion(ruta)
    return str(ev[2].get("solucion") or "") if ev else ""


def _sesiones_de(doc: Path) -> list[dict]:
    """Las sesiones guiadas guardadas en el diario de un documento (solo lee; sin diario, ninguna)."""
    from nawinchay_app import anotaciones
    try:
        d = anotaciones.Diario.abrir(anotaciones.identificar(doc))
    except Exception:          # noqa: BLE001 — un documento que no se puede identificar no tiene sesiones
        return []
    return list(((d.estudio or {}).get("guia") or {}).get("sesiones") or [])


def errores_anteriores(ruta: str | None, evaluaciones: int = 3, maximo: int = 8) -> list[str]:
    """Lo que falló quien lee en las evaluaciones anteriores del mismo curso (técnica 15: lo omitido y lo entendido
    distinto que guardó cada sesión), de las `evaluaciones` más recientes antes de la abierta: la ronda intercalada de la
    técnica 15 los mezcla sin decir de qué módulo son. Solo lee los diarios."""
    ev = de_evaluacion(ruta)
    if ev is None:
        return []
    curso, _modulo, actual = ev
    anteriores = sorted({id(e): e for _c, _m, e in _POR_RUTA.values() if _c["id"] == curso["id"] and e.get("modulo")
                         and e["modulo"] < (actual.get("modulo") or "")}.values(), key=lambda e: e["modulo"], reverse=True)
    salida: list[str] = []
    for e in anteriores[:evaluaciones]:
        for doc in _documentos(e.get("enunciado"))[:1]:
            for sesion in _sesiones_de(doc):
                if sesion.get("tecnica") != "evaluaciones":
                    continue
                estructura = sesion.get("estructura") or {}
                for x in (estructura.get("distinto") or []) + (estructura.get("omitido") or []):
                    texto = " ".join(str(x.get("texto") if isinstance(x, dict) else x).split())
                    if texto and texto not in salida:
                        salida.append(texto)
    return salida[:maximo]


def contexto(calibre_id: int | None, ruta: str | None = None) -> list[str]:
    """Las líneas del paquete de la Guía para un módulo o una evaluación de un curso tomado (el perfil 27 y la técnica 15
    las esperan); [] si no lo es."""
    ev = de_evaluacion(ruta)
    if ev is not None and de_obra(calibre_id) is None:
        curso, modulo, e = ev
        d = curso["datos"]
        ct = entorno.curso_tomado()
        lineas = [f"Curso tomado: {d.get('titulo')} — {d.get('institucion')}" + (f", {d['docente']}" if d.get("docente") else "")
                  + f" · {ct.NOMBRE_MODALIDAD.get(d.get('modalidad'), d.get('modalidad') or '')}",
                  f"Evaluación del curso: {e.get('titulo') or e['id']} ({e.get('tipo')})"
                  + (f", del módulo {modulo['id']}, {modulo['titulo']}" if modulo else (f", sesión {e['modulo'][1:]}" if e.get("modulo") else ""))]
        lineas.append("Clave del curso: " + ("la solución está aparte, en el expediente de docencia; quien lee la pegará después de "
                                             "responder sin mirar" if e.get("solucion") else "el curso no trae solución registrada"))
        lineas.append("El material del módulo no viene en este paquete: para «volver a», di el módulo y el tema; la página la "
                      "ubica quien lee.")
        previos = errores_anteriores(ruta)
        if previos:
            lineas.append("Errores de quien lee en evaluaciones anteriores del curso (para la ronda intercalada; no digas de qué "
                          "módulo son): " + " | ".join(previos))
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
    # solo las que están: una base que falta en el acervo no le sirve a la IA (la ventana la muestra)
    bases = [f"{b.get('clave') or b.get('ruta')}" + (f" ({b['uso']})" if b.get("uso") else "")
             for b in modulo.get("bases") or [] if b.get("presente", True)]
    lineas.append("Bases de datos del módulo: " + ("; ".join(bases) if bases else "ninguna disponible"))
    lineas.append("El material es del curso: se estudia y se cita; no se publica ni se copia a un banco propio.")
    return lineas
