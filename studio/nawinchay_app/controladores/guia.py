"""controladores/guia.py — el panel «Guía» del libro abierto: la lectura guiada por prompt (la lógica, en `guia.py`).

Se elige la técnica (antes, mientras y después de leer, y el cierre), el tipo de documento y la unidad (el pasaje
seleccionado, la hoja, la sección o el capítulo, la obra por su estructura); quien lee escribe primero lo suyo (lo que
sabe, su intento, su resumen: la recuperación antes que la explicación) y «Copiar el prompt» deja en el portapapeles
el prompt del repo de prompts con su perfil y la unidad con sus lugares. «Pegar lo de la IA» trae la respuesta, que se
guarda con lo suyo en el diario como sesión, marcada `origen: llm` y por cotejar. «Lo que sigue» lleva al paso del
flujo que la técnica alimenta (glosas, pasadas, obra, repaso). Nada de esto escribe en la base de lectura.
"""

from __future__ import annotations

import os
from pathlib import Path

from gui_comun.qt import Property, QObject, QSettings, Signal, Slot
from PySide6.QtGui import QGuiApplication

from nawinchay_app import cursos, entorno, fichado
from nawinchay_app import guia as gu

COMIENZO_OBRA = 12_000            # caracteres del comienzo de la obra que acompañan al índice


class Guia(QObject):
    cambiado = Signal()
    sesionesCambiadas = Signal()
    tareasCambiadas = Signal()             # la respuesta en curso o las sesiones cambiaron: las tareas a la vista también
    aviso = Signal(str, str)
    irAPanel = Signal(str)
    pdfListo = Signal(str)                 # el PDF de una parte para la IA, ya extraído (su ruta)
    extrayendoCambiado = Signal()

    def __init__(self, lector, estudio=None, parent=None):
        super().__init__(parent)
        self.lector = lector
        self.estudio = estudio
        self._sesiones: gu.Sesiones | None = None
        self._tecnica = "antes"
        self._unidad = "obra"
        self._respuesta = ""
        self._estructura = None
        self._ultima_fuente = ""
        self._con_etiquetas: bool | None = None
        self._cuaderno = str(QSettings().value("guia/cuaderno", "false")).lower() == "true"
        lector.cambiado.connect(self._libro_cambiado)
        self.cambiado.connect(self.tareasCambiadas)
        lector.posicionCambiada.connect(self.tareasCambiadas)
        lector.capituloCambiado.connect(self.tareasCambiadas)
        self.sesionesCambiadas.connect(self.tareasCambiadas)
        lector.seleccionCambiada.connect(self._ajustar_unidad)

    # ------------------------------------------------------------------------------------------------ el libro
    def _libro_cambiado(self) -> None:
        d = self.lector._diario
        self._sesiones = gu.Sesiones(d) if d else None
        self._con_etiquetas = None
        self._respuesta = ""
        self._estructura = None
        self._ajustar_unidad()
        self.cambiado.emit()
        self.sesionesCambiadas.emit()

    def _ajustar_unidad(self) -> None:
        disponibles = [u["clave"] for u in self.unidades]
        antes = self._unidad
        if self.lector.haySeleccion and "seleccion" in disponibles and self._tecnica in ("parrafo", "conceptos", "explicar", "fichar"):
            self._unidad = "seleccion"
        elif self._unidad not in disponibles:
            self._unidad = disponibles[0] if disponibles else ""
        if antes != self._unidad:
            self.cambiado.emit()

    # ---------------------------------------------------------------------------------------------- propiedades
    @Property("QVariantList", constant=True)
    def tecnicas(self):
        return gu.catalogo()

    @Property("QVariantList", constant=True)
    def perfiles(self):
        return [{"clave": c, "titulo": t} for c, t, *_r in gu.PERFILES]

    @Property(str, notify=cambiado)
    def tecnica(self):
        return self._tecnica

    @Property("QVariantMap", notify=cambiado)
    def tecnicaDatos(self):
        return gu.tecnica(self._tecnica)

    @Property(str, notify=cambiado)
    def perfil(self):
        if not self._sesiones:
            return ""
        if self._sesiones.perfil is None:
            lb = self.lector._libro
            if lb is not None and cursos.es_del_curso(lb.calibre_id, self.lector.ruta):   # un módulo o una evaluación de un curso
                return "curso"
            return gu.sugerir_perfil(lb.titulo if lb else "", self.lector.formato, self.lector.hojas)
        return self._sesiones.perfil

    @Property(int, notify=cambiado)
    def indicePerfil(self):
        return [c for c, *_r in gu.PERFILES].index(self.perfil) if self.perfil in [c for c, *_r in gu.PERFILES] else 0

    @Property(bool, notify=cambiado)
    def perfilSugerido(self):
        return bool(self._sesiones and self._sesiones.perfil is None and self.perfil)

    @Property(bool, notify=cambiado)
    def perfilPorCurso(self):
        """¿El perfil sugerido sale de que la obra es de un curso que se toma (y no del título)?"""
        lb = self.lector._libro
        return bool(self.perfilSugerido and lb is not None and cursos.es_del_curso(lb.calibre_id, self.lector.ruta))

    @Property(bool, notify=cambiado)
    def hayClaveDelCurso(self):
        return bool(cursos.solucion_de(self.lector.ruta)) if self.lector.abierto else False

    @Slot()
    def copiarClaveDelCurso(self) -> None:
        """La solución de la evaluación abierta (la clave del curso), para pegarla en el chat DESPUÉS de responder sin
        mirar (técnica 15). Un PDF se copia como texto; lo demás se abre con su aplicación."""
        sol = cursos.solucion_de(self.lector.ruta)
        if not sol:
            return
        if Path(sol).suffix.lower() == ".pdf":
            import subprocess
            r = subprocess.run(["pdftotext", "-layout", sol, "-"], capture_output=True, text=True, timeout=60)
            texto = (r.stdout or "").strip()
            if r.returncode == 0 and texto:
                QGuiApplication.clipboard().setText("Clave del curso (la solución del curso, para comparar con mis respuestas):\n\n" + texto)
                self.aviso.emit("Clave del curso copiada. Péguela en el chat solo después de haber respondido sin mirar.", "pista")
                return
        self._lanzar(["xdg-open", sol])
        self.aviso.emit("La clave del curso se abre aparte: compárela después de responder sin mirar.", "pista")

    @Property("QVariantList", notify=cambiado)
    def unidades(self):
        if not self.lector.abierto:
            return []
        return gu.unidades_de(self._tecnica, self.lector.formato, self.lector.haySeleccion)

    @Property(str, notify=cambiado)
    def unidad(self):
        return self._unidad

    @Property(int, notify=cambiado)
    def indiceUnidad(self):
        claves = [u["clave"] for u in self.unidades]
        return claves.index(self._unidad) if self._unidad in claves else 0

    @Property(bool, notify=cambiado)
    def paraCuaderno(self) -> bool:
        """¿El prompt va al chat de un cuaderno de Gemini Notebook que ya tiene el PDF de la obra (2026-11-22)? Entonces no
        lleva el texto de la unidad y pide el pasaje literal de cada afirmación, para ubicarla al importar."""
        return self._cuaderno

    @Slot(bool)
    def fijarParaCuaderno(self, si: bool) -> None:
        if bool(si) != self._cuaderno:
            self._cuaderno = bool(si)
            QSettings().setValue("guia/cuaderno", "true" if si else "false")
            self.cambiado.emit()

    @Property(str, notify=cambiado)
    def propio(self):
        return self._sesiones.borrador(self._tecnica) if self._sesiones else ""

    @Property(str, notify=cambiado)
    def respuesta(self):
        return self._respuesta

    @Property("QVariantMap", notify=cambiado)
    def estructura(self):
        """Lo estructurado de la respuesta (el bloque yaml que pide el prompt): captado, omitido, distinto, conceptos,
        preguntas, etiquetas y relaciones; vacío si la IA no lo trajo."""
        return self._estructura or {}

    @Property("QVariantList", notify=sesionesCambiadas)
    def sesiones(self):
        if not self._sesiones:
            return []
        nombres = {c: t for c, _m, t, *_r in gu.TECNICAS}
        salida = []
        for s in reversed(self._sesiones.lista):
            salida.append({"id": s["id"], "titulo": nombres.get(s["tecnica"], s["tecnica"]), "lugar": s.get("lugar") or "",
                           "fecha": s.get("fecha", "")[:16].replace("T", " "), "propio": s.get("propio", ""),
                           "respuesta": s.get("respuesta", ""), "ia": bool(s.get("respuesta")),
                           "estructura": s.get("estructura") or {}})
        return salida

    # ---------------------------------------------------------------------------------------------- elegir
    @Slot(str)
    def elegirTecnica(self, clave: str) -> None:
        if clave != self._tecnica and clave in [c for c, *_r in gu.TECNICAS]:
            self._tecnica = clave
            self._respuesta = ""
            self._estructura = None
            self._unidad = ""
            if clave == "evaluaciones" and "obra" in [u["clave"] for u in self.unidades]:
                self._unidad = "obra"                  # la evaluación entera, no una hoja
            self._ajustar_unidad()
            self.cambiado.emit()

    @Slot(str)
    def elegirPerfil(self, clave: str) -> None:
        if self._sesiones and clave != self._sesiones.perfil:
            self._sesiones.fijar_perfil(clave)
            self.cambiado.emit()

    @Slot(str)
    def elegirUnidad(self, clave: str) -> None:
        if clave != self._unidad and clave in [u["clave"] for u in self.unidades]:
            self._unidad = clave
            self.cambiado.emit()

    @Slot(str)
    def fijarPropio(self, texto: str) -> None:
        if self._sesiones:
            self._sesiones.fijar_borrador(self._tecnica, texto)

    # ---------------------------------------------------------------------------------------------- la unidad
    def _obra(self) -> dict:
        lb = self.lector._libro
        clave = fichado.clave_bibtex(lb.calibre_id) if lb and lb.calibre_id is not None else ""
        if not clave and lb is not None and cursos.de_evaluacion(self.lector.ruta) is not None:
            clave = "no hace falta: es una evaluación del curso, que no se cita"
        return {"titulo": lb.titulo if lb else "", "autores": lb.autores if lb else "", "clave": clave,
                "formato": self.lector.formato, "calibre_id": lb.calibre_id if lb else None}

    def _etiqueta(self, hoja: int) -> str:
        return self.lector._pdf.etiqueta(hoja)

    def _lugar(self, hoja: int) -> str:
        """El lugar de una hoja como se cita: su página impresa («p. 47») o, si el PDF no las trae, «hoja 3» (para que
        nadie cite como página lo que es el número de hoja del archivo)."""
        if self._con_etiquetas is None:
            self._con_etiquetas = self.lector._pdf.tiene_etiquetas()
        return f"p. {self._etiqueta(hoja)}" if self._con_etiquetas else f"hoja {hoja}"

    def _rango(self, desde: int, hasta: int) -> str:
        if desde == hasta:
            return self._lugar(desde)
        if self._con_etiquetas:
            return f"pp. {self._etiqueta(desde)}-{self._etiqueta(hasta)}"
        return f"hojas {desde}-{hasta}"

    def armar_unidad(self) -> tuple[dict, str, list[dict]]:
        """(unidad, texto con sus lugares, glosas de esa parte) para la unidad elegida."""
        lr = self.lector
        todas = lr._glosas
        u = self._unidad
        if u == "seleccion" and lr.haySeleccion:
            sel = lr._sel
            if lr._pdf:
                lugar = self._lugar(int(sel["hoja"]))
                glosas = [g for g in todas if g.get("hoja") == int(sel["hoja"])]
            else:
                lugar = lr.tituloCapitulo or f"cap. {lr.capitulo}"
                glosas = [g for g in todas if lr._capitulo_de(g) == lr.capitulo]
            return {"clave": u, "nombre": "el pasaje seleccionado", "lugar": lugar}, gu.con_parrafos(sel["texto"], lugar), glosas
        if u == "hoja" and lr._pdf:
            lugar = self._lugar(lr.hoja)
            return ({"clave": u, "nombre": f"la hoja {lr.hoja}", "lugar": lugar}, gu.con_parrafos(lr._pdf.texto(lr.hoja), lugar),
                    [g for g in todas if g.get("hoja") == lr.hoja])
        if u == "seccion":
            if lr._pdf:
                lr.indice                                            # carga el esquema si aún no
                desde, hasta, titulo = gu.seccion_de_pdf(lr._esquema or [], lr.hoja, lr.hojas)
                partes = [gu.con_parrafos(lr._pdf.texto(h), self._lugar(h)) for h in range(desde, hasta + 1)]
                texto, nota = gu.recortar(partes)
                lugar = self._rango(desde, hasta)
                glosas = [g for g in todas if g.get("hoja") is not None and desde <= g["hoja"] <= hasta]
                return {"clave": u, "nombre": titulo or "la sección", "lugar": lugar}, (texto + ("\n\n" + nota if nota else "")), glosas
            n = lr.capitulo
            lugar = f"cap. {n}"
            lineas = gu.con_parrafos(lr._mapa_de(n).texto, lugar).split("\n")
            texto, nota = gu.recortar(lineas)
            return ({"clave": u, "nombre": lr.tituloCapitulo or f"capítulo {n}", "lugar": lugar}, texto + ("\n\n" + nota if nota else ""),
                    [g for g in todas if lr._capitulo_de(g) == n])
        # la obra: su índice y su comienzo
        indice = [f"{'  ' * (e.get('nivel', 1) - 1)}- {e['titulo']}" + (f" (p. {e['pagina']})" if e.get("pagina") else "")
                  for e in lr.indice if e.get("seccion") != "Hojas"][:300]
        comienzo, total, entera = [], 0, False
        if lr._pdf:
            for h in range(1, lr.hojas + 1):
                t = lr._pdf.texto(h)
                if t.strip():
                    comienzo.append(gu.con_parrafos(t, self._lugar(h)))
                    total += len(t)
                if total > COMIENZO_OBRA and h < lr.hojas:
                    break
            else:
                entera = True                  # una obra breve (una práctica, un artículo corto) cabe entera
        elif lr._epub:
            for c in lr._epub.capitulos:
                t = lr._mapa_de(c.indice).texto
                if t.strip():
                    comienzo.append(gu.con_parrafos(t[:COMIENZO_OBRA - total], f"cap. {c.indice}"))
                    total += len(t)
                if total > COMIENZO_OBRA:
                    break
        if entera:
            texto = "La obra entera, hoja por hoja:\n" + "\n\n".join(comienzo)
            return {"clave": "obra", "nombre": "la obra entera", "lugar": f"hojas 1-{lr.hojas}"}, texto, todas
        texto = ("Índice:\n" + ("\n".join(indice) if indice else "(la obra no trae índice)")
                 + "\n\nEl comienzo de la obra (para el vistazo: no es la obra entera):\n" + "\n\n".join(comienzo))
        return {"clave": "obra", "nombre": "la obra por su estructura", "lugar": "índice y comienzo"}, texto, todas

    # ------------------------------------------------------------------------------------------- copiar y pegar
    def texto_prompt(self) -> dict:
        unidad, texto, glosas = self.armar_unidad()
        pasada = self.estudio.textoCurso if self.estudio else ""
        idioma = gu.lengua(texto)
        entrada = gu.paquete(tecnica_clave=self._tecnica, perfil_clave=self.perfil, obra=self._obra(), unidad=unidad, texto=texto,
                             glosas=glosas, escrito_por_quien_lee=self.propio, pasada=pasada,
                             sesiones_previas=self._sesiones.lista if self._sesiones else [], idioma=idioma,
                             consultadas=self._sesiones.consultadas if self._sesiones else [],
                             destino="cuaderno" if self._cuaderno else "chat",
                             curso=cursos.contexto(self._obra()["calibre_id"], self.lector.ruta))
        if self._cuaderno:                           # dos piezas: las instrucciones del chat y la pregunta (2026-11-22)
            r = gu.para_cuaderno(self._tecnica, self.perfil, entrada)
            r["prompt"] = r["pregunta"]
        else:
            r = gu.prompt(self._tecnica, self.perfil, entrada)
        r["unidad"], r["idioma"] = unidad, idioma
        return r

    # ----------------------------------------------------------------------------------- el chat de un cuaderno
    def _clave_instrucciones(self) -> dict:
        return {"tecnica": self._tecnica, "perfil": self.perfil or ""}

    @Property(str, notify=cambiado)
    def instruccionesCuaderno(self) -> str:
        """Qué instrucciones tiene el chat del cuaderno de este libro, según lo último copiado aquí: «al_dia», «otras» (las
        de otra técnica o perfil: hay que copiarlas de nuevo) o «ninguna»."""
        if not self._sesiones:
            return "ninguna"
        hechas = self._sesiones.datos.get("cuaderno_instrucciones") or {}
        if not hechas:
            return "ninguna"
        return "al_dia" if {k: hechas.get(k) for k in ("tecnica", "perfil")} == self._clave_instrucciones() else "otras"

    @Property(str, notify=cambiado)
    def instruccionesCuadernoDe(self) -> str:
        hechas = (self._sesiones.datos.get("cuaderno_instrucciones") or {}) if self._sesiones else {}
        return gu.tecnica(hechas["tecnica"])["titulo"] if hechas.get("tecnica") in [c for c, *_r in gu.TECNICAS] else ""

    @Slot()
    def copiarInstrucciones(self) -> None:
        """Las instrucciones del chat del cuaderno (la técnica y el perfil, condensados): se pegan una vez en «⋮ › Configure
        Chat › Custom» del cuaderno y valen para cada pregunta de esa técnica."""
        if not self.lector.abierto or not self._unidad:
            self.aviso.emit("Abra un libro y elija la técnica que va a usar.", "pista")
            return
        r = self.texto_prompt() if self._cuaderno else None
        if r is None:
            self.fijarParaCuaderno(True)
            r = self.texto_prompt()
        QGuiApplication.clipboard().setText(r["instrucciones"])
        if r.get("aviso"):                               # C12.3: el prompt puede llevar datos sensibles
            self.aviso.emit(r["aviso"], "aviso")
        if self._sesiones:
            self._sesiones.datos["cuaderno_instrucciones"] = dict(self._clave_instrucciones(), fecha=gu.ahora())
            self._sesiones.diario.guardar()
        self.cambiado.emit()
        t = gu.tecnica(self._tecnica)
        recorte = " El perfil va recortado para caber." if r["recortado"]["instrucciones"] else ""
        cifra = lambda n: f"{n:,}".replace(",", " ")      # noqa: E731
        self.aviso.emit(f"Instrucciones del chat copiadas («{t['titulo']}», {cifra(len(r['instrucciones']))} de "
                        f"{cifra(gu.LIMITE_INSTRUCCIONES)} caracteres).{recorte} En el cuaderno: ⋮ › Configure Chat › Custom, "
                        "péguelas y guarde (Save). Después copie la pregunta.", "pista")

    @Slot()
    def copiarPrompt(self) -> None:
        if not self.lector.abierto or not self._unidad:
            self.aviso.emit("Abra un libro y elija la unidad que va a leer.", "pista")
            return
        r = self.texto_prompt()
        self._ultima_fuente = r["fuente"]
        QGuiApplication.clipboard().setText(r["prompt"])
        if r.get("aviso"):                               # C12.3: el prompt puede llevar datos sensibles
            self.aviso.emit(r["aviso"], "aviso")
        t = gu.tecnica(self._tecnica)
        falta = "" if self.propio.strip() or self._tecnica in ("sesion", "fichar") else " Escriba antes lo suyo: la IA se lo pedirá primero."
        sin_repo = "" if r["fuente"] else " (sin el repo de prompts: va la versión breve)"
        if r["idioma"] not in ("", "español") and self._tecnica not in ("otra_lengua", "vocabulario"):
            falta += f" El texto está en {r['idioma'] if r['idioma'] != 'otra' else 'otra lengua'}: «Leer en inglés u otra lengua» lo acompaña mejor."
        if self._cuaderno:
            antes = {"al_dia": "", "otras": f" Ojo: el chat del cuaderno tiene las instrucciones de «{self.instruccionesCuadernoDe}»; "
                                            "copie antes las de esta técnica («Instrucciones del chat»).",
                     "ninguna": " Si el chat del cuaderno aún no tiene sus instrucciones, cópielas antes con «Instrucciones del chat»."}
            recorte = " Se quitó parte de lo marcado para que quepa." if r["recortado"]["pregunta"] else ""
            self.aviso.emit(f"Pregunta para el cuaderno copiada: «{t['titulo']}» sobre {r['unidad']['nombre']}{sin_repo}. Péguela en el "
                            f"chat del cuaderno que tiene el PDF y traiga la respuesta con «Importar…».{recorte}"
                            f"{antes[self.instruccionesCuaderno]}{falta}", "pista")
            return
        self.aviso.emit(f"Prompt copiado: «{t['titulo']}» sobre {r['unidad']['nombre']}{sin_repo}. Péguelo en la IA.{falta}", "pista")

    @Slot(str)
    def rapida(self, clave: str) -> None:
        """Desde la selección: la técnica sobre el pasaje seleccionado, copiada de una vez, y el panel Guía a la vista."""
        if clave not in gu.RAPIDAS:
            return
        self.elegirTecnica(clave)
        if self.lector.haySeleccion:
            self.elegirUnidad("seleccion")
        self.copiarPrompt()
        self.irAPanel.emit("guia")

    @Slot(str)
    def registrarConsulta(self, palabra: str) -> None:
        if not self._sesiones or not self.lector.abierto:
            return
        lugar = self._lugar(int(self.lector._sel["hoja"])) if (self.lector._pdf and self.lector._sel) else (self.lector.tituloCapitulo or "")
        self._sesiones.consultar(palabra, lugar)

    @Slot()
    def pegarDeLaIa(self) -> None:
        """La respuesta de la IA desde el portapapeles (el botón «Pegar la respuesta»)."""
        texto = (QGuiApplication.clipboard().text() or "").strip()
        if not texto:
            self.aviso.emit("El portapapeles está vacío: copie en el chat lo que respondió la IA y vuelva a pegarlo.", "pista")
            return
        self.fijarRespuesta(texto)

    @Slot(str)
    def fijarRespuesta(self, texto: str) -> None:
        """La respuesta de la IA, pegada o escrita en su caja (2026-11-19: el autor no sabía dónde pegarla)."""
        texto = (texto or "").strip()
        if texto == self._respuesta:
            return
        if "<entrada>" in texto:
            self.aviso.emit("Eso es el prompt, no la respuesta: péguelo en su chat de IA y traiga aquí lo que ella devuelva.", "aviso")
            return
        from nawinchay_app.mapa import separar
        nueva = not self._respuesta
        cuerpo, self._estructura, problema = separar(texto)
        self._respuesta = cuerpo
        self.cambiado.emit()
        if problema:
            self.aviso.emit(f"La respuesta se guarda, pero sin sus tarjetas: {problema}.", "aviso")
        elif texto and nueva:
            self.aviso.emit("Lo propuso la IA: cotéjelo con las páginas que cita antes de usarlo; no reemplaza su lectura.", "aviso")

    def _posicion(self) -> int:
        return int(self.lector.hoja if self.lector.formato == "pdf" else self.lector.capitulo or 0)

    @Property("QVariantMap", notify=tareasCambiadas)
    def ruta(self) -> dict:
        """La hoja de ruta de la obra: sus capítulos con su estado, sus sesiones y el avance (guia.ruta_de_lectura)."""
        if not self.lector.abierto:
            return {"hay": False, "unidades": []}
        if self.lector.formato == "pdf":
            indice = [{"titulo": e["titulo"], "nivel": e["nivel"], "posicion": e["capitulo"], "pagina": e.get("pagina", "")}
                      for e in self.lector.indice if e.get("seccion") == "Índice"]
            total = self.lector.hojas
        else:
            indice = [{"titulo": e["titulo"], "nivel": e.get("nivel", 0), "posicion": e.get("capitulo")} for e in self.lector.indice]
            total = self.lector.capitulos
        return gu.ruta_de_lectura(indice, total, self._posicion(), self._sesiones.lista if self._sesiones else [])

    @Slot(int)
    def planificarUnidad(self, desde: int) -> None:
        """«Planificar con la IA» una unidad de la hoja de ruta: va a su comienzo y deja elegidos el plan de la sesión y la
        sección como unidad; quien lee escribe lo suyo y copia el prompt."""
        if self.lector.formato == "pdf":
            self.lector.irAHoja(int(desde))
        else:
            self.lector.irACapitulo(int(desde))
        self.elegirTecnica("sesion")
        if any(u["clave"] == "seccion" for u in self.unidades):
            self.elegirUnidad("seccion")
        self.aviso.emit("Escriba para qué lee esta parte y copie el prompt: la IA le arma su plan.", "pista")

    # ------------------------------------------------------------------------------- un módulo de un curso que se toma
    @Property(int, notify=cambiado)
    def basesDelModulo(self) -> int:
        """Cuántas bases de datos registra el `curso-tomado.yml` para el módulo abierto (0 si no es un módulo de un curso)."""
        lb = self.lector._libro
        par = cursos.de_obra(lb.calibre_id) if lb is not None else None
        return sum(1 for b in par[1].get("bases") or [] if b.get("presente", True)) if par else 0   # solo las que están

    @Slot()
    def abrirBasesEnDatafw(self) -> None:
        """Abre Datafw Studio con las bases del módulo como ejercicio (`main.py --curso ID --modulo mNN`; fase 2.3)."""
        lb = self.lector._libro
        par = cursos.de_obra(lb.calibre_id) if lb is not None else None
        if not par:
            return
        env = entorno.core_env()
        main = Path(os.environ.get("DATAFW_DIR") or getattr(env, "DATAFW_DIR", "")) / "studio" / "main.py"
        if not main.is_file():
            self.aviso.emit("No se encontró Datafw Studio (datafw/studio/main.py).", "aviso")
            return
        argv = ["/usr/bin/python3", str(main), "--curso", par[0]["id"], "--modulo", par[1]["id"]]
        if self._lanzar(argv):
            self.aviso.emit(f"Datafw Studio abre las bases de {par[1]['id']} como ejercicio.", "positivo")
        else:
            self.aviso.emit("No arrancó Datafw Studio.", "aviso")

    def _lanzar(self, argv: list[str]) -> bool:
        from PySide6.QtCore import QProcess
        r = QProcess.startDetached(argv[0], argv[1:])
        return bool(r[0] if isinstance(r, tuple) else r)

    @Property(bool, notify=extrayendoCambiado)
    def extrayendo(self) -> bool:
        return getattr(self, "_proceso", None) is not None

    @Slot(int, int, str)
    def pdfParaIa(self, desde: int, hasta: int, titulo: str) -> None:
        """«PDF para la IA» (2026-11-20, pedido del autor): solo las hojas de una parte, con Raphi, a una carpeta de usar
        y tirar, para adjuntarlas al chat en lugar del libro entero; se lee siempre en el PDF único. Al terminar,
        `pdfListo(ruta)` (la ventana la muestra en Dolphin) y la ruta queda en el portapapeles."""
        from gui_comun.qt import QProcess
        if self.lector.formato != "pdf" or not self.lector.ruta or self.extrayendo:
            return
        carpeta = gu.preparacion_para_ia()             # Raphi deja aquí su extracción; luego va a Descargas con su nombre
        carpeta.mkdir(parents=True, exist_ok=True)
        gu.vaciar_para_ia()                            # la anterior de esta sesión, fuera (en Descargas solo queda una)
        descargas = gu.carpeta_para_ia()
        descargas.mkdir(parents=True, exist_ok=True)
        orden = gu.orden_para_ia(self.lector.ruta, int(desde), int(hasta), carpeta)
        lb = self.lector._libro
        destino = gu.destino_libre(descargas, gu.nombre_para_ia(lb.titulo if lb else "", titulo, int(desde), int(hasta)))
        if not orden:                                  # sin Raphi: pikepdf, aquí mismo
            try:
                gu.extraer_para_ia(self.lector.ruta, int(desde), int(hasta), destino)
            except Exception as e:                     # sin pikepdf o un PDF que no se deja abrir
                self.aviso.emit(f"No se pudieron sacar las hojas de esta parte: {e}", "aviso")
                return
            gu.CREADOS_PARA_IA.append(destino)
            QGuiApplication.clipboard().setText(str(destino))
            self.aviso.emit(f"Listo: {destino.name} ({int(hasta) - int(desde) + 1} hojas). Está en Descargas: arrástrelo al chat; se borra al salir.", "pista")
            self.pdfListo.emit(str(destino))
            return
        proceso = QProcess(self)
        self._proceso = proceso
        self.extrayendoCambiado.emit()

        def terminado(codigo, _estado=None):
            self._proceso = None
            self.extrayendoCambiado.emit()
            salida = next(iter(carpeta.glob("*_extracto.pdf")), None)
            if codigo != 0 or salida is None:
                self.aviso.emit("No se pudieron sacar las hojas de esta parte: " + bytes(proceso.readAllStandardError()).decode(errors="replace")[-200:], "aviso")
                return
            import shutil
            shutil.move(str(salida), str(destino))     # de la caché a Descargas (pueden estar en discos distintos)
            gu.CREADOS_PARA_IA.append(destino)
            QGuiApplication.clipboard().setText(str(destino))
            self.aviso.emit(f"Listo: {destino.name} ({int(hasta) - int(desde) + 1} hojas). Está en Descargas: arrástrelo al chat; se borra al salir.", "pista")
            self.pdfListo.emit(str(destino))

        proceso.finished.connect(terminado)
        proceso.start(orden[0], orden[1:])

    @Slot()
    def pdfDeLaSeccion(self) -> None:
        """El PDF para la IA de la sección del índice donde se lee."""
        if self.lector.formato == "pdf" and self.lector._pdf:
            desde, hasta, titulo = gu.seccion_de_pdf(self.lector._esquema or [], self.lector.hoja, self.lector.hojas)
            self.pdfParaIa(desde, hasta, titulo or f"hojas {desde}-{hasta}")

    @Slot(int)
    def irAUnidad(self, desde: int) -> None:
        if self.lector.formato == "pdf":
            self.lector.irAHoja(int(desde))
        else:
            self.lector.irACapitulo(int(desde))

    @Slot(str, str, result=str)
    def usarRespuesta(self, texto: str, propio: str) -> str:
        """«Usar esta respuesta»: la fija y la guarda ya como sesión del libro (con lo que escribió quien lee), para que no
        se pierda al elegir otra técnica (2026-11-20, lo vio el autor). Devuelve el id de la sesión, o "" si no se pudo."""
        self.fijarRespuesta(texto)
        if not self._respuesta or not self._sesiones:
            return ""
        self.guardarSesion(propio)
        guardada = not self._respuesta and self._sesiones.lista          # guardarSesion la vacía al guardar
        return self._sesiones.lista[-1]["id"] if guardada else ""

    @Slot("QVariantMap", result="QVariantList")
    def tareasDe(self, estructura: dict) -> list:
        """Las tareas de una estructura listas para la lista: con `hecha`, lo `escrito` y su `accion` (inferida si la
        sesión es anterior a las acciones)."""
        from nawinchay_app.mapa import accion_de_tarea, tecnica_de
        nombres = {c: t for c, _m, t, *_r in gu.TECNICAS}
        estructura = estructura or {}
        hechas = set(estructura.get("hechas") or [])
        escritas = {r["pregunta"]: r["texto"] for r in (estructura.get("respuestas") or []) if r.get("clave") == "tarea"}
        salida = []
        for t in estructura.get("tareas") or []:
            tec = tecnica_de(t["titulo"], t.get("momento", ""))
            salida.append(dict(t, hecha=t["titulo"] in hechas, escrito=escritas.get(t["titulo"], ""), lugar=t.get("lugar", ""),
                               accion=t.get("accion") or accion_de_tarea(t["titulo"], t.get("detalle", "")),
                               tecnica=tec, tecnicaTitulo=nombres.get(tec, ""), tecnicaActual=tec == self._tecnica))
        return salida

    @Slot(str, str, str)
    def cumplirEscribiendo(self, id_sesion: str, titulo: str, texto: str) -> None:
        """Una tarea de escribir, cumplida aquí: lo escrito queda con la sesión (y va en el prompt siguiente) y la tarea se
        marca; vacío, se desmarca."""
        self.responder(id_sesion, "tarea", titulo, texto)
        self.marcarTarea(id_sesion, titulo, bool(texto.strip()))

    @Slot(str)
    def irALugar(self, lugar: str) -> None:
        """Lleva al lugar de una tarea («hoja 2, párr. 4» o «hoja 2 ¶4»): a su hoja, si el libro es un PDF."""
        import re
        if self.lector.formato == "pdf":
            m = re.search(r"hoja\s*(\d+)", lugar or "", re.I)
            if m:
                self.lector.irAHoja(int(m.group(1)))
                return
            # «p. 45»: la página impresa; la hoja que la lleva (la etiqueta de cada hoja, como en el índice)
            m = re.search(r"p(?:ág)?\.?\s*(\d+)", lugar or "", re.I)
            if m:
                for hoja in range(1, int(self.lector.hojas or 0) + 1):
                    if self._etiqueta(hoja) == m.group(1):
                        self.lector.irAHoja(hoja)
                        return
        self.aviso.emit("Ese lugar no se pudo abrir solo: búsquelo en el índice.", "pista")

    @Slot(str)
    def abrirPanel(self, nombre: str) -> None:
        """Lleva al panel que cumple una tarea (obra, repaso, glosas…)."""
        self.irAPanel.emit(nombre)

    @Slot(str, str, bool)
    def marcarTarea(self, id_sesion: str, titulo: str, hecha: bool) -> None:
        """Una tarea del plan que dio la IA, cumplida o no (en la respuesta en curso o en una sesión guardada)."""
        if not id_sesion:
            if not self._estructura:
                return
            self._estructura["hechas"] = gu.marcar_tarea(self._estructura.get("hechas") or [], titulo, hecha)
            self.cambiado.emit()
        elif self._sesiones and self._sesiones.marcar(id_sesion, titulo, hecha):
            self.sesionesCambiadas.emit()

    @Property("QVariantMap", notify=tareasCambiadas)
    def tareasEnCurso(self) -> dict:
        """Las tareas del plan para tenerlas a la vista mientras se lee: las de la respuesta en curso o, si no, las de la
        sesión guardada más reciente que las trae. {id (vacío: en curso), de, tareas: [{…, hecha}], hechas, minutos}."""
        fuente, id_, de = None, "", ""
        con_tareas = [s for s in (self._sesiones.lista if self._sesiones else []) if (s.get("estructura") or {}).get("tareas")]
        planes = [s for s in con_tareas if s.get("tecnica") == "sesion"]
        unidad = next((u for u in self.ruta.get("unidades", []) if u["estado"] == "en_curso"), None)
        aqui = [s for s in planes if unidad and s.get("posicion") and unidad["desde"] <= s["posicion"] <= unidad["hasta"]]
        elegida = (aqui or planes or con_tareas or [None])[-1]
        if elegida:
            fuente, id_, de = elegida["estructura"], elegida["id"], gu.tecnica(elegida["tecnica"])["titulo"] if elegida.get("tecnica") else ""
        elif self._estructura and self._estructura.get("tareas"):
            fuente, de = self._estructura, gu.tecnica(self._tecnica)["titulo"]
        if not fuente:
            return {"hay": False}
        tareas = self.tareasDe(fuente)
        return {"hay": True, "id": id_, "de": de, "tareas": tareas, "hechas": sum(t["hecha"] for t in tareas),
                "minutos": sum(t["minutos"] for t in tareas), "minutosHechos": sum(t["minutos"] for t in tareas if t["hecha"])}

    @Slot(str, str, str, str)
    def responder(self, id_sesion: str, clave: str, pregunta: str, texto: str) -> None:
        """Lo que quien lee responde en una tarjeta de la respuesta (en curso o de una sesión guardada): queda con la
        sesión y va en el prompt siguiente."""
        if not id_sesion:
            if not self._estructura:
                return
            self._estructura["respuestas"] = gu.anotar_respuesta(self._estructura.get("respuestas") or [], clave, pregunta, texto)
            self.cambiado.emit()
        elif self._sesiones and self._sesiones.responder(id_sesion, clave, pregunta, texto):
            self.sesionesCambiadas.emit()
        if texto.strip():
            self.aviso.emit("Respuesta guardada: la IA la verá en el próximo prompt.", "pista")

    @Slot()
    def descartarRespuesta(self) -> None:
        self._respuesta = ""
        self._estructura = None
        self.cambiado.emit()

    @Slot(str)
    def guardarSesion(self, propio: str) -> None:
        if not self._sesiones:
            return
        unidad = next((u["texto"] for u in self.unidades if u["clave"] == self._unidad), self._unidad)
        lugar = self.lector.lugar if self._unidad in ("hoja", "seleccion") else unidad
        if self._unidad == "seccion" and self.lector._pdf:
            desde, hasta, titulo = gu.seccion_de_pdf(self.lector._esquema or [], self.lector.hoja, self.lector.hojas)
            lugar = f"{titulo + ', ' if titulo else ''}{self._rango(desde, hasta)}"
        elif self._unidad == "seccion":
            lugar = self.lector.tituloCapitulo or f"cap. {self.lector.capitulo}"
        try:
            self._sesiones.guardar(tecnica_clave=self._tecnica, perfil_clave=self.perfil, unidad=self._unidad, lugar=lugar,
                                   propio=propio, respuesta=self._respuesta, fuente=self._ultima_fuente,
                                   estructura=self._estructura, posicion=self._posicion())
        except ValueError as e:
            self.aviso.emit(str(e), "pista")
            return
        self._respuesta = ""
        self._estructura = None
        self.cambiado.emit()
        self.sesionesCambiadas.emit()
        self.aviso.emit("Sesión guardada en el diario del libro. " + gu.tecnica(self._tecnica)["sigue"], "positivo")

    @Slot(str)
    def quitarSesion(self, id_: str) -> None:
        if self._sesiones and self._sesiones.quitar(id_):
            self.sesionesCambiadas.emit()

    @Slot()
    def seguir(self) -> None:
        panel = gu.tecnica(self._tecnica)["panel"]
        if panel == "pasadas" and self.estudio and not self.estudio.hayCurso:
            self.estudio.empezar(1)
        if panel:
            self.irAPanel.emit(panel)
