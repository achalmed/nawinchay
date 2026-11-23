"""controladores/fichador.py — «Fichar…» desde lo leído: una ficha textual o de paráfrasis del pasaje (de la selección o
de una glosa), con su página impresa, en el escrito que se elija, por la puerta de biblioteca-studio (`fichado.Puerta`).

El orden es el de la norma: primero se **simula** (qué archivo, con qué nombre, y el cotejo del literal con la página del
PDF: `verificada_script`, `observada` o `pendiente` si no hay texto que cotejar) y solo después se **guarda**. La ficha
queda enlazada a su glosa en el diario del libro (el margen dice «Ficha textual · cotejada»). «Copiar la cita» deja
`\\parencite[p.~47]{clave}` para LaTeX Studio. Con la IA: «Copiar el prompt» y «Pegar lo de la IA»; lo pegado marca la
ficha `origen: llm` y avisa que hay que cotejarla con la página (C3.3).
"""

from __future__ import annotations

from pathlib import Path

from gui_comun.qt import Property, QGuiApplication, QObject, QSettings, Signal, Slot

from nawinchay_app import cursos, fichado

CATEGORIAS_RESPALDO = ["Cita clave", "Idea principal", "Definición", "Evidencia empírica", "Dato", "Método", "Argumento",
                       "Contraargumento", "Antecedente", "Crítica", "Pregunta abierta"]


class Fichador(QObject):
    cambiado = Signal()
    escritosCambiados = Signal()
    simulacionCambiada = Signal()
    aviso = Signal(str, str)
    pedirDialogo = Signal()

    def __init__(self, lector, tareas=None, puerta: fichado.Puerta | None = None, parent=None):
        super().__init__(parent)
        self.lector = lector
        self.tareas = tareas
        self.puerta = puerta or fichado.Puerta()
        self._escritos: list[dict] = []
        self._categorias: list[str] = []
        self._datos: dict = {}
        self._glosa = ""
        self._simulacion: dict = {}
        self._ocupado = False

    # ------------------------------------------------------------------------------------------------- propiedades
    @Property("QVariantMap", notify=cambiado)
    def datos(self):
        return self._datos

    @Property("QVariantList", notify=escritosCambiados)
    def escritos(self):
        return self._escritos

    @Property("QVariantList", notify=escritosCambiados)
    def categorias(self):
        return self._categorias or CATEGORIAS_RESPALDO

    @Property("QVariantMap", notify=simulacionCambiada)
    def simulacion(self):
        return self._simulacion

    @Property(bool, notify=simulacionCambiada)
    def ocupado(self):
        return self._ocupado

    @Property(bool, notify=simulacionCambiada)
    def puedeGuardar(self):
        s = self._simulacion
        return bool(s.get("archivo")) and not s.get("error") and not s.get("escrito") and s.get("_huella") == self._huella()

    @Property(str, notify=cambiado)
    def cita(self):
        return fichado.cita_latex(self._datos.get("clave", ""), self._datos.get("pagina", ""))

    # ------------------------------------------------------------------------------------------------------ abrir
    def _cargar_escritos(self) -> None:
        if self._escritos:
            return
        try:
            self._escritos = self.puerta.escritos()
            self._categorias = list(self.puerta.formulario().get("categorias") or [])
        except fichado.ErrorFichas as e:
            self._escritos, self._categorias = [], []
            self.aviso.emit(f"No se pudieron leer los escritos: {e}", "aviso")
        self.escritosCambiados.emit()

    @Slot(str)
    @Slot(str, str)
    def preparar(self, tipo: str = "textual", clave_glosa: str = "") -> None:
        """Arma el formulario con el pasaje (de la glosa `clave_glosa` o de la selección) y abre el diálogo."""
        lector = self.lector
        if not lector.abierto:
            return
        if lector._libro.calibre_id is None:
            self.aviso.emit("Este libro no está en Calibre: una ficha necesita su calibre_id (entre por la puerta de "
                            "Biblioteca Studio).", "aviso")
            return
        if clave_glosa:
            g = next((x for x in lector._glosas if x["clave"] == clave_glosa), None)
            if g is None:
                return
            texto, pagina = g["texto"], g["pagina"] or (f"cap. {lector._capitulo_de(g)}" if lector.formato != "pdf" else "")
        elif lector.haySeleccion:
            s = lector._sel
            texto = " ".join(s["texto"].split())
            pagina = lector._pdf.etiqueta(int(s["hoja"])) if lector._pdf else f"cap. {lector.capitulo}"
            if lector._pdf and not lector._pdf.tiene_etiquetas():
                # sin páginas impresas en el PDF, la etiqueta es el número de hoja: no se cita como página (decisiones §2.13)
                pagina = ""
            clave_glosa = lector.anotar("parafrasis" if tipo == "parafrasis" else "cita")   # toda ficha nace de una glosa
        else:
            self.aviso.emit("Seleccione el pasaje o elija una glosa para fichar.", "pista")
            return
        self._cargar_escritos()
        cid = lector._libro.calibre_id
        previo = self._ordenar_escritos(cid)
        self._glosa = clave_glosa
        self._datos = {"tipo": tipo, "literal": texto, "pagina": pagina, "carpeta": previo, "categoria":
                       "Cita clave" if tipo == "textual" else "Idea principal", "uso": "", "tema": "", "parafrasis": "",
                       "analisis": "", "ia": False, "calibre_id": cid, "clave": fichado.clave_bibtex(cid),
                       "obra": lector.titulo}
        self._simulacion = {}
        self.cambiado.emit()
        self.simulacionCambiada.emit()
        self.pedirDialogo.emit()
        if not pagina and lector._pdf and not getattr(self, "_callar_pagina", False):
            hoja = int(lector._sel["hoja"]) if lector._sel else lector.hoja
            self.aviso.emit(f"Este PDF no trae sus páginas impresas: escriba la del ejemplar (el pasaje está en la hoja {hoja} "
                            "del archivo, que no es su página).", "aviso")

    def _ordenar_escritos(self, calibre_id) -> str:
        """Primero los escritos que ya usan el libro (con su número de fichas); propone el último elegido si lo usa, o
        el primero que lo usa, o el último elegido."""
        usan = {}
        try:
            from nawinchay_app import estudio
            usan = {u["proyecto"]: u.get("fichas", 0) for u in estudio._consulta().usos(int(calibre_id))}
        except Exception:          # sin escritos legibles: el orden de siempre
            usan = {}
        par = cursos.de_obra(calibre_id)                 # un módulo de un curso que se toma: ese curso, primero
        del_curso = str(Path(par[0]["carpeta"]).resolve()) if par else ""
        for e in self._escritos:
            e["usa"] = e["proyecto"] in usan
            e["fichas"] = usan.get(e["proyecto"], 0)
            e["esDelCurso"] = bool(del_curso) and str(Path(e["carpeta"]).resolve()) == del_curso
            e["texto"] = e["titulo"] + (" · el curso de esta obra" if e["esDelCurso"] else "") + (
                f" · ya lo usa ({e['fichas']} fichas)" if e["usa"] else "")
        self._escritos.sort(key=lambda e: (not e["esDelCurso"], not e["usa"], e["titulo"].lower()))
        self.escritosCambiados.emit()
        ultimo = str(QSettings().value("fichar/escrito", "") or "")
        carpetas = [e["carpeta"] for e in self._escritos]
        if ultimo in carpetas and (usan.get(next(e["proyecto"] for e in self._escritos if e["carpeta"] == ultimo)) is not None or not usan):
            if not del_curso or usan.get(next(e["proyecto"] for e in self._escritos if e["carpeta"] == ultimo)) is not None:
                return ultimo
        return carpetas[0] if carpetas else ""

    @Slot(str, "QVariant")
    def fijar(self, campo: str, valor) -> None:
        if campo not in self._datos or self._datos[campo] == valor:
            return
        self._datos = dict(self._datos, **{campo: valor})
        if campo == "tipo":
            self._datos["categoria"] = "Cita clave" if valor == "textual" else "Idea principal"
        self.cambiado.emit()
        self.simulacionCambiada.emit()              # lo simulado ya no corresponde: hay que simular de nuevo

    # ------------------------------------------------------------------------------------------------ la ficha
    def _huella(self) -> str:
        d = self._datos
        return "|".join(str(d.get(k, "")) for k in ("tipo", "literal", "pagina", "carpeta", "categoria", "uso", "tema", "parafrasis", "analisis", "ia"))

    def _para_la_puerta(self) -> dict:
        d = self._datos
        if d["tipo"] == "textual":
            secciones = {"Cita exacta": d["literal"], "Análisis": d.get("analisis", "")}
        else:
            secciones = {"Paráfrasis": d.get("parafrasis", ""), "Origen literal": d["literal"], "Control de fidelidad": d.get("analisis", "")}
        salida = {"tipo": d["tipo"], "calibre_id": d["calibre_id"], "pagina": d["pagina"], "categoria": d["categoria"],
                  "uso": d.get("uso", ""), "tema": d.get("tema", ""), "secciones": {k: v for k, v in secciones.items() if v}}
        if d.get("ia"):
            salida["origen"] = fichado.origen_ia(herramienta=d.get("herramienta", ""))
        return salida

    def _correr(self, nombre: str, fn, al_terminar) -> None:
        self._ocupado = True
        self.simulacionCambiada.emit()

        def listo(r):
            self._ocupado = False
            al_terminar(r)

        def fallo(texto):
            self._ocupado = False
            self._simulacion = {"error": str(texto)}
            self.simulacionCambiada.emit()

        if self.tareas is None:
            try:
                listo(fn())
            except Exception as e:  # noqa: BLE001 — la puerta explica qué falta
                fallo(e)
            return
        self.tareas.funcion(nombre, lambda **_: fn(), al_terminar=listo, al_fallar=fallo, silenciosa=True)

    @Slot()
    def simular(self) -> None:
        if not self._datos:
            return
        if not self._datos.get("carpeta"):
            self._simulacion = {"error": "Elija el escrito donde va la ficha."}
            self.simulacionCambiada.emit()
            return
        huella = self._huella()
        datos = self._para_la_puerta()
        carpeta = self._datos["carpeta"]

        def hecho(r):
            v = r.get("verificacion") or {}
            self._simulacion = {"archivo": (r.get("archivo") or "").rsplit("/", 1)[-1], "estado": v.get("estado", ""),
                                "detalle": v.get("detalle") or v.get("metodo", ""), "problemas": r.get("problemas") or [],
                                "nuevaFuente": bool(r.get("nueva_fuente")), "clave": r.get("clave", ""), "escrito": False,
                                "_huella": huella}
            if r.get("clave") and not self._datos.get("clave"):
                self._datos["clave"] = r["clave"]
                self.cambiado.emit()
            self.simulacionCambiada.emit()

        self._correr("Simular la ficha", lambda: self.puerta.nueva(carpeta, datos, aplicar=False), hecho)

    @Slot()
    def guardar(self) -> None:
        if not self.puedeGuardar:
            self.aviso.emit("Simule la ficha antes de guardarla (F5 en el diálogo).", "pista")
            return
        datos = self._para_la_puerta()
        carpeta = self._datos["carpeta"]
        tipo = self._datos["tipo"]

        def hecho(r):
            v = r.get("verificacion") or {}
            archivo = (r.get("archivo") or "").rsplit("/", 1)[-1]
            self._simulacion = dict(self._simulacion, escrito=True, archivo=archivo, estado=v.get("estado", ""))
            self.simulacionCambiada.emit()
            QSettings().setValue("fichar/escrito", carpeta)
            self.lector.enlazarFicha(self._glosa, {"archivo": archivo, "carpeta": carpeta, "tipo": tipo,
                                                   "estado": v.get("estado", ""), "ia": bool(datos.get("origen"))})
            estado = {"verificada_script": "cotejada con la página", "observada": "observada: el literal no está en esa página",
                      "pendiente": "por cotejar"}.get(v.get("estado", ""), v.get("estado", ""))
            self.aviso.emit(f"Ficha guardada: {archivo} ({estado}).", "positivo" if v.get("estado") == "verificada_script" else "aviso")

        self._correr("Guardar la ficha", lambda: self.puerta.nueva(carpeta, datos, aplicar=True), hecho)

    # ------------------------------------------------------------------------------------------ citar y la IA
    @Slot()
    def copiarCita(self) -> None:
        texto = self.cita
        if not texto:
            self.aviso.emit("El libro aún no tiene clave para citar (Zotero, por la puerta de Biblioteca Studio).", "pista")
            return
        QGuiApplication.clipboard().setText(texto)
        self.aviso.emit(f"Copiado: {texto}", "pista")

    @Slot()
    def copiarPrompt(self) -> None:
        d = self._datos
        if not d:
            return
        escrito = next((e["titulo"] for e in self._escritos if e["carpeta"] == d.get("carpeta")), "")
        r = fichado.prompt_parafrasis(d["literal"], f"{d.get('obra') or ''} ({d.get('clave') or 'sin clave'})", d["pagina"],
                                      d.get("uso", ""), escrito)
        QGuiApplication.clipboard().setText(r["prompt"])
        if r.get("aviso"):                               # C12.3: el prompt puede llevar datos sensibles
            self.aviso.emit(r["aviso"], "aviso")
            return
        self.aviso.emit("Prompt de paráfrasis copiado: péguelo en la IA y traiga su respuesta con «Pegar lo de la IA».", "pista")

    def preparar_desde_ia(self, propuesta: str, herramienta: str, pagina_ia: str = "") -> bool:
        """Una ficha de paráfrasis del pasaje seleccionado con la afirmación que propuso la IA (lo importado de un cuaderno de
        Gemini Notebook): el literal es el del PDF, la paráfrasis la de la IA, y la ficha queda con su origen (C3.3)."""
        if not self.lector.haySeleccion:
            return False
        self._callar_pagina = True                      # su propio aviso ya dice lo de la página
        try:
            self.preparar("parafrasis")
        finally:
            self._callar_pagina = False
        if not self._datos:
            return False
        self._datos = dict(self._datos, parafrasis=" ".join((propuesta or "").split()), ia=True, herramienta=herramienta)
        self.cambiado.emit()
        sin_pagina = not self._datos.get("pagina")
        pista = (f" Este PDF no trae sus páginas impresas: escriba la del ejemplar{f' (la IA dijo p. {pagina_ia}: cotéjela)' if pagina_ia else ''}."
                 if sin_pagina else "")
        self.aviso.emit(f"La afirmación la propuso {herramienta}: el literal ya es el del PDF; revise la paráfrasis con la página "
                        f"antes de guardar (la ficha queda marcada como de la IA).{pista}", "aviso")
        return True

    @Slot()
    def pegarDeLaIa(self) -> None:
        texto = (QGuiApplication.clipboard().text() or "").strip()
        if not texto:
            self.aviso.emit("El portapapeles está vacío.", "pista")
            return
        self._datos = dict(self._datos, parafrasis=texto, ia=True, tipo="parafrasis")
        self.cambiado.emit()
        self.simulacionCambiada.emit()
        self.aviso.emit("La propuso la IA: cotéjela con la página antes de citarla (la ficha queda marcada como de la IA).", "aviso")
