"""controladores/estudio.py — los paneles «Pasadas», «Obra» y «Repaso» del libro abierto (la lógica, en `estudio.py`).

- Pasadas: un cronómetro a la vez; el que corre se ve también en la barra de arriba. Pausar cierra el tramo (tope de
  240 min); «Corregir el tiempo» fija el total; la nota de cada pasada se guarda al salir del campo.
- Obra: la ficha de obra de Yachay, como la trae la base de lectura; lo escrito aquí es un borrador en el diario hasta
  «Llevar a Yachay» (primero «Simular»: qué cambia y con qué versión). Un 409 muestra la versión de Yachay y deja elegir
  («Llevar la mía sobre la suya» o «Quedarme con la de Yachay»). Cada respuesta dice si es propia, corta o copiada.
- Repaso: las fichas del libro que tocan hoy (Leitner); «La sabía» y «Repasar luego» se simulan; «Guardar el repaso»
  las escribe (`lib/repaso.py responder --aplicar`, con su respaldo del día).
"""

from __future__ import annotations

import threading

from gui_comun.qt import Property, QObject, Qt, QTimer, Signal, Slot

from nawinchay_app import estudio as es

TRAMO_HOJAS = 12                     # hojas del PDF que se extraen en cada rato libre


class Estudio(QObject):
    pasadasCambiadas = Signal()
    obraCambiada = Signal()
    repasoCambiado = Signal()
    tic = Signal()
    aviso = Signal(str, str)
    _repasoListo = Signal(object)       # lo que el hilo del repaso trae (las fichas del libro en sus escritos)

    def __init__(self, lector, parent=None):
        super().__init__(parent)
        self.lector = lector
        self._pasadas: es.Pasadas | None = None
        self._hojas: list[str] | None = None
        self._obra: dict = {}
        self._obra_base: dict | None = None
        self._resultado_obra: dict = {}
        self._tarjetas: list[dict] = []
        self._cola: list[str] = []
        self._respuestas: list[dict] = []
        self._mostrada = False
        self._proxima = None
        self._reloj = QTimer(self)
        self._reloj.setInterval(1000)
        self._reloj.timeout.connect(self.tic.emit)
        self._repaso_gen = 0
        self._cargando_repaso = False
        self._repasoListo.connect(self._al_repaso, Qt.ConnectionType.QueuedConnection)
        self._extrayendo = QTimer(self)          # el texto del libro para «Obra», a ratos (un libro de 864 hojas congelaba)
        self._extrayendo.setInterval(0)
        self._extrayendo.timeout.connect(self._extraer_tramo)
        self._parcial: list[str] = []
        self._siguiente = 1
        lector.cambiado.connect(self._libro_cambiado)

    # ------------------------------------------------------------------------------------------------ el libro
    def _libro_cambiado(self) -> None:
        if self._pasadas and self._pasadas.curso:
            self._pasadas.pausar()             # cerrar el libro (o abrir otro) cierra el tramo
        self._hojas = None
        self._extrayendo.stop()
        self._resultado_obra = {}
        self._respuestas, self._mostrada = [], False
        d = self.lector._diario
        self._pasadas = es.Pasadas(d) if d else None
        self._cargar_obra()
        self._reloj.stop()
        self.pasadasCambiadas.emit()
        self.obraCambiada.emit()
        self.recargarRepaso()

    def _calibre_id(self):
        lb = self.lector._libro
        return lb.calibre_id if lb else None

    def _textos_del_libro(self) -> list[str] | None:
        """El texto de cada hoja o capítulo para ver si una respuesta copia el libro. En un libro largo se extrae a ratos
        (un tramo cada vez que la ventana está libre) y mientras tanto devuelve None: «comprobando…»."""
        if self._hojas is None and not self._extrayendo.isActive():
            self._parcial, self._siguiente = [], 1
            self._extrayendo.start()
        return self._hojas

    def _extraer_tramo(self) -> None:
        lector = self.lector
        total = lector._pdf.hojas if lector._pdf else (len(lector._epub.capitulos) if lector._epub else 0)
        hasta = min(total, self._siguiente + (TRAMO_HOJAS if lector._pdf else 2) - 1)
        for n in range(self._siguiente, hasta + 1):
            if lector._pdf:
                self._parcial.append(lector._pdf.texto(n))
            elif lector._epub:
                self._parcial.append(lector._mapa_de(lector._epub.capitulos[n - 1].indice).texto)
        self._siguiente = hasta + 1
        if self._siguiente > total:
            self._extrayendo.stop()
            self._hojas = self._parcial
            self.obraCambiada.emit()

    # ------------------------------------------------------------------------------------------------- pasadas
    @Property("QVariantList", notify=pasadasCambiadas)
    def pasadas(self):
        if not self._pasadas:
            return []
        curso = self._pasadas.curso
        salida = []
        for n, titulo, guia in es.PASADAS:
            d = self._pasadas.datos[str(n)]
            salida.append({"n": n, "titulo": titulo, "guia": guia, "nota": d.get("nota", ""), "terminada": bool(d.get("terminada")),
                           "enCurso": bool(curso and int(curso["pasada"]) == n), "tramos": len(d.get("tramos") or []),
                           "corregida": bool(d.get("corregida"))})
        return salida

    @Slot(int, result=str)
    def tiempo(self, n: int) -> str:
        return es.duracion(self._pasadas.segundos(n)) if self._pasadas else ""

    @Property(str, notify=tic)
    def textoCurso(self):
        if not self._pasadas or not self._pasadas.curso:
            return ""
        n = int(self._pasadas.curso["pasada"])
        return f"{es.PASADAS[n - 1][1]} · {es.duracion(self._pasadas.segundos(n))}"

    @Property(bool, notify=pasadasCambiadas)
    def hayCurso(self):
        return bool(self._pasadas and self._pasadas.curso)

    @Slot(int)
    def empezar(self, n: int) -> None:
        if not self._pasadas:
            return
        self._pasadas.empezar(n)
        self._reloj.start()
        self.pasadasCambiadas.emit()
        self.tic.emit()

    @Slot()
    def pausar(self) -> None:
        if self._pasadas and self._pasadas.curso:
            seg = self._pasadas.pausar()
            self._reloj.stop()
            self.pasadasCambiadas.emit()
            self.tic.emit()
            if seg >= es.TOPE_TRAMO:
                self.aviso.emit("El tramo llegó al tope de 240 min: si leyó más, «Corregir el tiempo».", "aviso")

    @Slot(int)
    def terminar(self, n: int) -> None:
        if self._pasadas:
            self._pasadas.terminar(n)
            self._reloj.stop()
            self.pasadasCambiadas.emit()
            self.tic.emit()

    @Slot(int, float)
    def corregir(self, n: int, minutos: float) -> None:
        if not self._pasadas:
            return
        try:
            self._pasadas.corregir(n, minutos)
        except ValueError as e:
            self.aviso.emit(str(e), "aviso")
            return
        self._reloj.stop()
        self.pasadasCambiadas.emit()
        self.tic.emit()

    @Slot(int, str)
    def fijarNota(self, n: int, texto: str) -> None:
        if self._pasadas:
            self._pasadas.nota(n, texto)

    # ---------------------------------------------------------------------------------------------- ficha de obra
    def _cargar_obra(self) -> None:
        d = self.lector._diario
        self._obra, self._obra_base = {}, None
        if not d:
            return
        cid = self._calibre_id()
        if cid is not None:
            try:
                self._obra_base = es.ficha_obra_de_la_base(cid)
            except Exception:              # la base sin la tabla todavía, o ilegible
                self._obra_base = None
        borrador = d.estudio.get("obra")
        de_base = (self._obra_base or {}).get("ficha") or {}
        self._obra = dict(borrador) if borrador else {k: de_base.get(k, "") for k in (*es.CAMPOS_OBRA, "signo")} | {
            "temas": ", ".join(de_base.get("temas") or [])}

    @Property("QVariantList", notify=obraCambiada)
    def obra(self):
        hojas = None
        salida = []
        for k in es.CAMPOS_OBRA:
            texto = self._obra.get(k, "") or ""
            if hojas is None and texto:
                hojas = self._textos_del_libro()
            if not texto:
                estado = {"estado": "vacía", "pasajes": []}
            elif hojas is None:
                estado = {"estado": "comprobando", "pasajes": []}
            else:
                estado = es.palabras_propias(texto, hojas)
            salida.append({"clave": k, "titulo": es.TITULOS_OBRA[k], "guia": es.GUIAS_OBRA[k], "texto": texto,
                           "estado": estado["estado"], "pasaje": (estado["pasajes"] or [""])[0]})
        return salida

    @Property(str, notify=obraCambiada)
    def temas(self):
        return self._obra.get("temas", "") or ""

    @Property(str, notify=obraCambiada)
    def signo(self):
        return self._obra.get("signo", "") or ""

    @Property("QVariantList", constant=True)
    def signos(self):
        return list(es.SIGNOS)

    @Property(str, notify=obraCambiada)
    def estadoObra(self):
        """Dónde está la ficha: en Yachay (versión y si está leída), borrador sin llevar, o el resultado de lo último."""
        r = self._resultado_obra
        if r.get("codigo") == "lectura_modificada":
            return f"Su ficha cambió en Yachay (versión {r.get('version')}): no se envió nada."
        if r.get("salida") == 3:
            return "Sin canal con Yachay (falta el token de los studios): el borrador queda aquí."
        if r.get("error") and not r.get("escrita"):
            return f"No se pudo: {r['error']}"
        if r.get("escrita"):
            return f"Llevada a Yachay (versión {r.get('version')})" + (" y dada por leída." if r.get("leida_en") else ".")
        if r and not r.get("escrita"):
            cambian = ", ".join(r.get("cambian") or []) or "nada"
            faltan = ", ".join(r.get("faltan") or [])
            return f"Simulación: cambia {cambian}; iría sobre la versión {r.get('version_base')}." + (f" Faltan: {faltan}." if faltan else "")
        b = self._obra_base
        if b:
            return f"En Yachay, versión {b.get('version')}" + (" · leída" if b.get("leida") else "") + \
                   (" · con cambios aquí sin llevar" if self.lector._diario and self.lector._diario.estudio.get("obra") else "")
        return "Todavía no hay ficha de obra en Yachay." if self._calibre_id() is not None else "El libro no está en Calibre: la ficha de obra queda aquí."

    @Property(bool, notify=obraCambiada)
    def conflictoObra(self):
        return self._resultado_obra.get("codigo") == "lectura_modificada"

    @Slot(str, str)
    def fijarObra(self, campo: str, texto: str) -> None:
        d = self.lector._diario
        if not d or campo not in (*es.CAMPOS_OBRA, "temas", "signo") or (self._obra.get(campo) or "") == (texto or ""):
            return
        self._obra = dict(self._obra, **{campo: texto})
        d.estudio["obra"] = self._obra
        d.guardar()
        self._resultado_obra = {}
        self.obraCambiada.emit()

    def _respuestas_obra(self) -> dict:
        salida = {k: self._obra.get(k, "") for k in es.CAMPOS_OBRA}
        salida["temas"] = [t.strip() for t in (self._obra.get("temas") or "").split(",") if t.strip()]
        salida["signo"] = self._obra.get("signo", "") or ""
        return salida

    @Slot()
    def simularObra(self) -> None:
        self._llevar(aplicar=False)

    @Slot(bool)
    def llevarObra(self, leida: bool = False) -> None:
        self._llevar(aplicar=True, leida=leida)

    @Slot()
    def llevarSobreYachay(self) -> None:
        self._llevar(aplicar=True, sobre=self._resultado_obra.get("version"))

    def _llevar(self, aplicar: bool, leida: bool = False, sobre=None) -> None:
        cid = self._calibre_id()
        if cid is None:
            self.aviso.emit("El libro no está en Calibre: Yachay identifica la obra por su calibre_id.", "aviso")
            return
        self._resultado_obra = es.llevar_a_yachay(cid, self._respuestas_obra(), aplicar=aplicar, leida=leida, sobre=sobre)
        if aplicar and self._resultado_obra.get("escrita"):
            d = self.lector._diario
            d.estudio.pop("obra", None)                  # lo llevado ya es la ficha de la base
            d.guardar()
            self._obra_base = es.ficha_obra_de_la_base(cid)
            self.aviso.emit("Ficha de obra llevada a Yachay.", "positivo")
        self.obraCambiada.emit()

    @Slot()
    def quedarseConYachay(self) -> None:
        r = self._resultado_obra.get("actual") or {}
        ficha = r.get("ficha") or (self._obra_base or {}).get("ficha") or {}
        d = self.lector._diario
        if d:
            d.estudio.pop("obra", None)
            d.guardar()
        self._obra = {k: ficha.get(k, "") for k in (*es.CAMPOS_OBRA, "signo")} | {"temas": ", ".join(ficha.get("temas") or [])}
        self._resultado_obra = {}
        self.obraCambiada.emit()

    # ---------------------------------------------------------------------------------------------------- repaso
    @Slot()
    def recargarRepaso(self) -> None:
        """Las fichas del libro en los escritos que lo usan, en un hilo aparte: leerlas (cientos de YAML) congelaba la
        ventana al abrir un libro citado en muchos escritos. Mientras tanto, `cargandoRepaso`."""
        cid = self._calibre_id()
        self._tarjetas, self._cola, self._proxima = [], [], None
        self._mostrada = False
        self._repaso_gen += 1
        self._cargando_repaso = cid is not None
        self.repasoCambiado.emit()
        if cid is None:
            return
        gen, pendientes = self._repaso_gen, {x["clave"] for x in self._respuestas}

        def trabajo():
            try:
                tarjetas = es.fichas_del_libro(cid)
                r = es.repaso()
                claves = [t["clave"] for t in tarjetas]
                cola = [k for k in r.para_hoy(claves) if k not in pendientes]
                self._repasoListo.emit((gen, tarjetas, cola, r.proxima(claves), ""))
            except Exception as e:  # noqa: BLE001 — sin escritos o sin base del repaso: sin repaso, con su motivo
                self._repasoListo.emit((gen, [], [], None, str(e)))

        threading.Thread(target=trabajo, name="nawinchay-repaso", daemon=True).start()

    def _al_repaso(self, datos) -> None:
        gen, tarjetas, cola, proxima, error = datos
        if gen != self._repaso_gen:                # otro libro (o otra recarga) llegó después: esto ya no vale
            return
        self._tarjetas, self._cola, self._proxima, self._cargando_repaso = tarjetas, cola, proxima, False
        if error:
            self.aviso.emit(f"Repaso: {error}", "pista")
        self.repasoCambiado.emit()

    @Property(bool, notify=repasoCambiado)
    def cargandoRepaso(self):
        return self._cargando_repaso

    @Property("QVariantMap", notify=repasoCambiado)
    def tarjeta(self):
        if not self._cola:
            return {"hay": False}
        clave = self._cola[0]
        t = next((x for x in self._tarjetas if x["clave"] == clave), None)
        if t is None:
            return {"hay": False}
        try:
            e = es.repaso().estado([clave]).get(clave)
        except Exception:
            e = None
        return {"hay": True, **t, "caja": (e or {}).get("caja", 1), "nueva": e is None}

    @Property(bool, notify=repasoCambiado)
    def mostrada(self):
        return self._mostrada

    @Property(str, notify=repasoCambiado)
    def resumenRepaso(self):
        if not self._tarjetas:
            return "Este libro aún no tiene fichas en sus escritos: fiche un pasaje (Ctrl+Alt+F) y vuelva."
        total = len(self._tarjetas)
        partes = [f"{len(self._cola)} por repasar hoy de {total} ficha" + ("" if total == 1 else "s")]
        if self._respuestas:
            partes.append(f"{len(self._respuestas)} respondidas (sin guardar)")
        if self._proxima is not None and not self._cola:
            partes.append(f"las próximas en {self._proxima} día" + ("" if self._proxima == 1 else "s"))
        return " · ".join(partes)

    @Property(int, notify=repasoCambiado)
    def respondidas(self):
        return len(self._respuestas)

    @Property("QVariantMap", notify=repasoCambiado)
    def sesionRepaso(self):
        """La sesión de hoy para la vista (2026-11-22): cuántas van de cuántas, cuántas sabidas y para repasar, y lo que pasó
        con la última respuesta («Sube a la caja 3: vuelve en 4 días» o «Vuelve a la caja 1: mañana otra vez»)."""
        sabidas = sum(1 for x in self._respuestas if x["sabia"])
        ultima = ""
        if self._respuestas:
            pl = self._respuestas[-1]["plan"]
            try:
                dias = getattr(es.repaso(), "INTERVALOS", {}).get(pl["caja"])
            except Exception:              # sin biblioteca-studio: sin la fecha
                dias = None
            cuando = "mañana otra vez" if dias == 1 else (f"vuelve en {dias} días" if dias else "")
            ultima = (f"Sube a la caja {pl['caja']}" if pl["sabia"] else "Vuelve a la caja 1") + (f": {cuando}" if cuando else "")
        hechas = len(self._respuestas)
        return {"hechas": hechas, "total": hechas + len(self._cola), "sabidas": sabidas, "luego": hechas - sabidas,
                "ultima": ultima, "ultimaSabia": bool(self._respuestas and self._respuestas[-1]["sabia"])}

    @Property("QVariantList", notify=repasoCambiado)
    def cajas(self):
        try:
            estado = es.repaso().estado([t["clave"] for t in self._tarjetas])
        except Exception:
            estado = {}
        cuenta = {n: 0 for n in range(1, 6)}
        for t in self._tarjetas:
            cuenta[(estado.get(t["clave"]) or {}).get("caja", 1)] += 1
        try:
            intervalos = dict(es.repaso().INTERVALOS)
        except Exception:
            intervalos = {}
        return [{"caja": n, "n": cuenta[n], "dias": intervalos.get(n, 0)} for n in range(1, 6)]

    @Slot()
    def mostrar(self) -> None:
        self._mostrada = True
        self.repasoCambiado.emit()

    @Slot(bool)
    def responder(self, sabia: bool) -> None:
        if not self._cola:
            return
        clave = self._cola.pop(0)
        try:
            plan = es.repaso().plan(clave, bool(sabia))
        except Exception as e:  # noqa: BLE001
            self.aviso.emit(f"Repaso: {e}", "aviso")
            return
        self._respuestas.append({"clave": clave, "sabia": bool(sabia), "plan": plan})
        self._mostrada = False
        self.repasoCambiado.emit()

    @Slot()
    def guardarRepaso(self) -> None:
        if not self._respuestas:
            return
        r = es.repaso()
        hechas = 0
        for x in self._respuestas:
            try:
                r.responder(x["clave"], x["sabia"], aplicar=True)
                hechas += 1
            except Exception as e:  # noqa: BLE001
                self.aviso.emit(f"No se guardó el repaso de una ficha: {e}", "aviso")
        self._respuestas = []
        self.aviso.emit(f"Repaso guardado: {hechas} ficha" + ("" if hechas == 1 else "s") + ".", "positivo")
        self.recargarRepaso()

    @Slot()
    def descartarRepaso(self) -> None:
        self._respuestas = []
        self.recargarRepaso()
