"""controladores/cuaderno.py — «Del cuaderno de Gemini Notebook», en el panel Guía: importar lo que devolvió el cuaderno
(la respuesta del chat, una nota, una guía de estudio o un informe, las tarjetas en CSV), ubicar en el libro abierto cada
pasaje que cita y llevar cada uno a su lugar o a una ficha (la lógica, en `cuaderno.py`).

Lo importado queda en el diario del libro, marcado `origen: llm`, `herramienta: Gemini Notebook`, `verificacion:
pendiente`: nada entra solo a la base de lectura ni a un escrito. «Ir» deja el pasaje seleccionado en su hoja para
glosarlo con la barra de siempre; «Fichar» abre la ficha de paráfrasis con el literal del PDF y la afirmación de la IA.
"""

from __future__ import annotations

from gui_comun.qt import Property, QObject, Signal, Slot

from nawinchay_app import cuaderno as cu


class Cuaderno(QObject):
    cambiado = Signal()
    aviso = Signal(str, str)

    def __init__(self, lector, fichador=None, parent=None):
        super().__init__(parent)
        self.lector = lector
        self.fichador = fichador
        self._imps: cu.Importaciones | None = None
        lector.cambiado.connect(self._libro_cambiado)

    def _libro_cambiado(self) -> None:
        d = self.lector._diario
        self._imps = cu.Importaciones(d) if d else None
        self.cambiado.emit()

    # ---------------------------------------------------------------------------------------------- propiedades
    @Property("QVariantList", constant=True)
    def tipos(self):
        return [{"clave": c, "titulo": t} for c, t in cu.TIPOS]

    @Property("QVariantList", notify=cambiado)
    def importaciones(self):
        """Lo importado de este libro, lo último primero, listo para las tarjetas del panel."""
        if not self._imps:
            return []
        salida = []
        for imp in reversed(self._imps.lista):
            pasajes = [dict(p, k=k, estadoTexto=_estado(p)) for k, p in enumerate(imp.get("pasajes") or [])]
            salida.append({"id": imp["id"], "titulo": imp.get("titulo") or cu.NOMBRE_TIPO.get(imp["tipo"], ""),
                           "tipo": imp["tipo"], "tipoTexto": cu.NOMBRE_TIPO.get(imp["tipo"], imp["tipo"]),
                           "fecha": imp.get("fecha", "")[:16].replace("T", " "), "resumen": cu.resumen(imp),
                           "cuerpo": imp.get("cuerpo", ""), "pasajes": pasajes, "tarjetas": imp.get("tarjetas") or [],
                           "lugar": imp.get("lugar", "")})
        return salida

    # ------------------------------------------------------------------------------------------------ importar
    @Slot(str, str, str, result=str)
    def importar(self, texto: str, tipo: str, titulo: str) -> str:
        """Lee lo pegado, ubica sus pasajes en el libro abierto y lo guarda en el diario. Devuelve el id, o "" si no se pudo."""
        if not self._imps or not self.lector.abierto:
            self.aviso.emit("Abra el libro que subió al cuaderno antes de importar lo que devolvió.", "pista")
            return ""
        try:
            leido = cu.leer(texto, "" if tipo in ("", "auto") else tipo)
            if tipo and tipo not in ("", "auto", "tarjetas") and leido["tipo"] != "tarjetas":
                leido["tipo"] = tipo
        except ValueError as e:
            self.aviso.emit(str(e), "aviso")
            return ""
        ubicados = cu.ubicar(leido["pasajes"], self.lector.partes_de_texto()) if leido["pasajes"] else []
        imp = self._imps.guardar(leido, ubicados, titulo=titulo, lugar=self.lector.lugar)
        self.cambiado.emit()
        if imp["tipo"] == "tarjetas":
            self.aviso.emit(f"Importadas {cu.resumen(imp)} del cuaderno: para practicar aquí; no entran al repaso de sus fichas.", "pista")
        elif not imp["pasajes"]:
            extra = (f" Trae {imp['sin_pasaje']} números de cita, pero copiar del cuaderno no lleva su texto." if imp["sin_pasaje"] else "")
            self.aviso.emit("Importado, sin pasajes que ubicar." + extra + " Copie el prompt con «Para un cuaderno»: así cada "
                            "afirmación trae su pasaje entre «…».", "aviso")
        else:
            self.aviso.emit(f"Importado del cuaderno: {cu.resumen(imp)}. Lo propuso la IA: coteje cada afirmación con su pasaje.", "aviso")
        return imp["id"]

    @Slot(str)
    def quitar(self, id_: str) -> None:
        if self._imps and self._imps.quitar(id_):
            self.cambiado.emit()

    # ------------------------------------------------------------------------------------------- a su lugar
    def _pasaje(self, id_: str, k: int) -> dict | None:
        imp = self._imps.buscar(id_) if self._imps else None
        if imp is None or not (0 <= k < len(imp.get("pasajes") or [])):
            return None
        return imp["pasajes"][k]

    @Slot(str, int)
    def ir(self, id_: str, k: int) -> None:
        """Al pasaje en su hoja, seleccionado (para glosarlo con la barra de siempre)."""
        p = self._pasaje(id_, int(k))
        if p is None:
            return
        if p.get("estado") == "no_hallado":
            self.aviso.emit("Ese pasaje no está en este libro tal como lo citó la IA: búsquelo con Ctrl+F o descártelo.", "aviso")
            return
        if self.lector.irAPasaje(int(p["posicion"]), p.get("ancla") or p["texto"]):
            self.aviso.emit(f"El pasaje, seleccionado en {p['lugar']}: glóselo o fíchelo si la afirmación se sostiene.", "pista")
        else:
            self.aviso.emit(f"Está en {p['lugar']}, pero no se pudo seleccionar tal cual: búsquelo en la hoja.", "pista")

    @Slot(str, int)
    def fichar(self, id_: str, k: int) -> None:
        """La ficha de paráfrasis del pasaje: el literal del PDF (seleccionado) y la afirmación de la IA como propuesta."""
        p = self._pasaje(id_, int(k))
        if p is None or self.fichador is None:
            return
        if p.get("estado") == "no_hallado":
            self.aviso.emit("Sin el pasaje en el libro no hay ficha: la página tiene que poder cotejarse.", "aviso")
            return
        if not self.lector.irAPasaje(int(p["posicion"]), p.get("ancla") or p["texto"]):
            self.aviso.emit(f"Está en {p['lugar']}, pero no se pudo seleccionar tal cual: selecciónelo y use «Fichar…».", "pista")
            return
        self.fichador.preparar_desde_ia(p.get("contexto") or "", cu.HERRAMIENTA, p.get("pagina_dicha") or "")     # la ficha se enlaza a su glosa al guardarla


def _estado(p: dict) -> str:
    """Lo que se muestra del lugar de un pasaje: «p. 45», «p. 45 · aproximado (80 %)», «no está en este libro» y, si la
    IA dijo otra página, cuál."""
    if p.get("estado") == "no_hallado":
        return "no está en este libro" + (f" (la IA dijo p. {p['pagina_dicha']})" if p.get("pagina_dicha") else "")
    texto = p.get("lugar", "")
    if p.get("estado") == "aproximado":
        texto += f" · aproximado ({int(round((p.get('confianza') or 0) * 100))} %)"
    if p.get("discrepa"):
        texto += f" · la IA dijo p. {p['pagina_dicha']}"
    elif p.get("pagina_dicha") and texto.startswith("hoja"):     # sin páginas impresas: lo que dijo la IA, como dato
        texto += f" (la IA dijo p. {p['pagina_dicha']})"
    return texto
