"""controladores/biblioteca.py — la Biblioteca de la maqueta aprobada (2026-11-19): los estantes con su cifra, los libros con
su avance aquí y en el lector que va delante, la búsqueda en la biblioteca, en lo subrayado y en las fichas, y «Para hoy».
Solo lee: todo sale de `estantes.Datos` (en un hilo, por las tareas de gui-comun); la ruta de un libro de Calibre, del
resolutor único `core/py-common/biblioteca.py`; los recientes, de `<datos>/recientes.json` (lo único que escribe, al abrir).
El menú de una fila (clic derecho, 2026-11-22) retira un libro de «Leyendo ahora» (`<datos>/leyendo.json`: vuelve cuando se lo
lee de nuevo), olvida un archivo suelto de los recientes, lo muestra en Dolphin o lo abre en Okular.
Lo único que escribe fuera de `<datos>/`: las mesas guardadas (2026-12-02, pedido del autor), y **solo** por
`lib/mesas.py` de biblioteca-studio, que es su única puerta; aquí no se arma ningún YAML de mesa. Toda escritura simula
primero y solo aplica si el plan sale limpio (normativa 5.10).
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

from gui_comun.qt import Property, QObject, QSettings, Signal, Slot

from nawinchay_app import entorno, estantes
from nawinchay_app.anotaciones import ahora

MAX_RECIENTES = 30
FORMATOS = (".pdf", ".epub", ".md", ".markdown")


def _resolutor_calibre():
    env = entorno.core_env()
    ruta = Path(getattr(env, "PY_COMMON", "") or "") / "biblioteca.py" if env else None
    if ruta is None or not ruta.is_file():
        return None
    s = importlib.util.spec_from_file_location("nawinchay_biblioteca_calibre", ruta)
    m = importlib.util.module_from_spec(s)
    try:
        s.loader.exec_module(m)
    except Exception:              # sin core/env o sin metadata.db: la portada sigue con los recientes
        return None
    return m


def ruta_de_calibre(calibre_id: int) -> Path | None:
    """El archivo de lectura de un libro de Calibre (PDF antes que EPUB), o None."""
    m = _resolutor_calibre()
    if m is None:
        return None
    for formato in ("PDF", "EPUB"):
        try:
            p = m.ruta(int(calibre_id), formato)
        except Exception:
            p = None
        if p:
            return Path(p)
    return None


def _ruta_recientes() -> Path:
    return entorno.datos_dir() / "recientes.json"


def leer_recientes() -> list[dict]:
    try:
        return json.loads(_ruta_recientes().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _ruta_retirados() -> Path:
    return entorno.datos_dir() / "leyendo.json"


def leer_retirados() -> dict[str, str]:
    """{clave de fila: cuándo se retiró de «Leyendo ahora»}."""
    try:
        d = json.loads(_ruta_retirados().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in (d.get("retirados") or {}).items()} if isinstance(d, dict) else {}


def _escribir_json(destino: Path, datos) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, destino)


def guardar_retirados(retirados: dict[str, str]) -> None:
    _escribir_json(_ruta_retirados(), {"retirados": retirados})


def apuntar_reciente(ruta: str, titulo: str, autores: str, formato: str, fraccion: float) -> None:
    lista = [r for r in leer_recientes() if r.get("ruta") != str(ruta)]
    lista.insert(0, {"ruta": str(ruta), "titulo": titulo, "autores": autores, "formato": formato,
                     "fraccion": round(float(fraccion or 0), 4), "ultima": ahora()})
    _escribir_json(_ruta_recientes(), lista[:MAX_RECIENTES])


class Biblioteca(QObject):
    cambiado = Signal()
    abrirRuta = Signal(str)
    abrirCon = Signal(str, "QVariantMap")          # ruta y qué hacer al abrir: {panel, glosa, fraccion, hoja}
    abrirFuera = Signal(str, str)                   # programa («okular», «dolphin») y ruta: lo abre la aplicación
    aviso = Signal(str, str)

    def __init__(self, tareas=None, parent=None):
        super().__init__(parent)
        self.tareas = tareas
        self._datos = estantes.Datos()
        self._estante = "leyendo"
        self._orden = "ultima"
        self._busqueda = ""
        self._filas: list[dict] = []
        self._resultados = {"subrayados": [], "fichas": []}
        self._recientes: list[dict] = []
        self._cargando = False
        self._leido = False
        self._estantes: list[dict] = []
        self._hoy: list[dict] = []
        self._otra_vez = False          # se pidió releer mientras se leía: se relee al terminar (nada se pierde)
        self._mesa_pedida = ""          # la mesa de trabajo de «--mesa», hasta que la biblioteca esté leída
        self._ajustes = QSettings()     # el ancho de las dos columnas, como los paneles de la lectura
        self._ancho_estantes = float(self._ajustes.value("biblioteca/anchoEstantes", 0) or 0)
        self._ancho_hoy = float(self._ajustes.value("biblioteca/anchoHoy", 0) or 0)

    # ------------------------------------------------------------------------------------------------- lo que se ve
    @Property("QVariantList", notify=cambiado)
    def estantes(self):
        return self._estantes

    @Property(str, notify=cambiado)
    def estante(self):
        return self._estante

    @Property(str, notify=cambiado)
    def tituloLista(self):
        if self._busqueda:
            return f"Lo que dice «{self._busqueda}»"
        e = next((x for x in self._estantes if x["clave"] == self._estante), None)
        if e and e.get("detalle"):                     # un curso que se toma: su modalidad y su avance por módulos
            return f"{e['texto']} · {e['detalle']}"
        return e["texto"] if e else ""

    @Property("QVariantList", notify=cambiado)
    def mesasGuardadas(self):
        """Las mesas que se pueden editar desde aquí: las guardadas. La mesa de un escrito es su `fuentes.yml` y se
        edita donde se escribe, en el escrito, no en el lector."""
        return [{"nombre": n, "texto": g["ficha"].get("titulo") or n, "obras": len(g["obras"])}
                for n, g in self._datos.guardadas.items()]

    @Property("QVariantList", constant=True)
    def tiposDeMesa(self):
        """El vocabulario de tipos con su rótulo, para elegir al crear una mesa; lo declara biblioteca-studio y aquí
        solo se le pone nombre (`estantes.GRUPOS_TIPO`)."""
        return [{"clave": k, "texto": v} for k, v in estantes.GRUPOS_TIPO.items()]

    @Property(str, notify=cambiado)
    def mesaAbierta(self):
        """El nombre de la mesa guardada que se está mirando, o vacío si el estante es otra cosa."""
        return self._estante[5:] if self._estante.startswith("mesa:") else ""

    @Property(float, notify=cambiado)
    def anchoEstantes(self):
        """Lo que mide la columna de los estantes; 0 es la de siempre (pedido del autor, 2026-12-02)."""
        return self._ancho_estantes

    @Property(float, notify=cambiado)
    def anchoHoy(self):
        """Lo que mide la columna de «Para hoy»; 0 es la de siempre."""
        return self._ancho_hoy

    @Slot(float, float)
    def fijarAnchos(self, estantes_: float, hoy: float) -> None:
        """Lo que el autor arrastró en los bordes de las dos columnas; se recuerda entre sesiones, como los paneles de
        la lectura (`lector.fijarAnchos`). Un 0 es «esa columna no estaba a la vista»: no se guarda."""
        if estantes_ > 0:
            self._ancho_estantes = round(estantes_)
            self._ajustes.setValue("biblioteca/anchoEstantes", self._ancho_estantes)
        if hoy > 0:
            self._ancho_hoy = round(hoy)
            self._ajustes.setValue("biblioteca/anchoHoy", self._ancho_hoy)

    @Property("QVariantList", constant=True)
    def ordenes(self):
        return [{"clave": k, "texto": t} for k, t in estantes.ORDENES]

    @Property(str, notify=cambiado)
    def orden(self):
        return self._orden

    @Property(str, notify=cambiado)
    def busqueda(self):
        return self._busqueda

    @Property("QVariantList", notify=cambiado)
    def filas(self):
        return self._filas

    @Property("QVariantList", notify=cambiado)
    def subrayados(self):
        return self._resultados["subrayados"]

    @Property("QVariantList", notify=cambiado)
    def fichas(self):
        return self._resultados["fichas"]

    @Property("QVariantList", notify=cambiado)
    def paraHoy(self):
        return self._hoy

    @Property("QVariantList", notify=cambiado)
    def recientes(self):
        return self._recientes

    @Property(bool, notify=cambiado)
    def cargando(self):
        return self._cargando

    @Property(bool, notify=cambiado)
    def leida(self):
        return self._leido

    @Property(bool, notify=cambiado)
    def vacia(self):
        return self._leido and not self._datos.ids_leyendo() and not self._datos.cat and not self._recientes

    @Property(str, notify=cambiado)
    def resumen(self):
        if not self._leido:
            return "Leyendo la biblioteca…"
        avisos = " · ".join(self._datos.avisos)
        return self._datos.resumen() + (f" · {avisos}" if avisos else "")

    # ------------------------------------------------------------------------------------------------- leer
    @Slot()
    def recargar(self) -> None:
        """Vuelve a leer todo (en un hilo si hay tareas): el catálogo, la base, los escritos, los diarios y los recientes."""
        if self._cargando:
            self._otra_vez = True
            return
        self._recientes = self._recientes_vistos()
        if self.tareas is None:
            self._listo(estantes.Datos.leer())
            return
        self._cargando, self._otra_vez = True, False
        self.cambiado.emit()
        self.tareas.funcion("Leer la biblioteca", lambda **_: estantes.Datos.leer(), al_terminar=self._listo,
                            al_fallar=self._fallo, silenciosa=True)

    def _listo(self, datos) -> None:
        self._datos, self._cargando, self._leido = datos, False, True
        self._recientes = self._recientes_vistos()
        self._componer()
        self._abrir_mesa()
        otra, self._otra_vez = self._otra_vez, False
        if otra:
            self.recargar()

    def _fallo(self, texto: str) -> None:
        self._cargando, self._otra_vez = False, False
        self.aviso.emit(f"La biblioteca no se pudo leer: {texto}", "error")
        self.cambiado.emit()

    def _componer(self) -> None:
        self._estantes = self._datos.estantes()
        self._hoy = self._datos.para_hoy()
        if self._busqueda:
            r = self._datos.buscar(self._busqueda)
            self._filas = estantes.ordenar(r["libros"], self._orden) if self._orden != "ultima" else r["libros"]
            self._resultados = {"subrayados": r["subrayados"], "fichas": r["fichas"]}
        else:
            self._filas = self._datos.filas(self._estante, self._orden)
            self._resultados = {"subrayados": [], "fichas": []}
        self.cambiado.emit()

    def _recientes_vistos(self) -> list[dict]:
        salida = []
        for r in leer_recientes():
            existe = Path(r.get("ruta", "")).is_file()
            salida.append(dict(r, existe=existe))
        return salida

    @Slot(str)
    def fijarEstante(self, clave: str) -> None:
        self._estante, self._busqueda = clave, ""
        self._componer()

    @Slot(str)
    def fijarMesa(self, texto: str) -> None:
        """Abre la Biblioteca en la mesa de trabajo de un escrito (`--mesa <proyecto>`). Si la biblioteca aún no está
        leída, se fija en cuanto lo esté."""
        self._mesa_pedida = texto or ""
        if self._leido:
            self._abrir_mesa()

    def _abrir_mesa(self) -> None:
        """La mesa pedida, en cuanto se la pueda hallar. Lo pedido **no se descarta** porque una lectura no lo
        encuentre: si queda otra en camino (la biblioteca se releyó mientras se leía), la mesa puede aparecer en ella,
        y avisar aquí sería decir que no existe algo que sí existe."""
        if not self._mesa_pedida:
            return
        estante = self._datos.estante_de_mesa(self._mesa_pedida)
        if estante is None and (self._cargando or self._otra_vez):
            return
        texto, self._mesa_pedida = self._mesa_pedida, ""
        if estante is None:
            self.aviso.emit(f"Ninguna mesa de trabajo dice «{texto}»: ni un escrito que declare fuentes ni una mesa "
                            "guardada se llaman así (o se llaman así más de una).", "aviso")
            return
        self.fijarEstante(estante)

    # --------------------------------------------------------------------------------------- escribir una mesa
    def _escribir_mesa(self, hacer, bien: str) -> bool:
        """Simula la orden y, si el plan sale limpio, la aplica. `hacer(aplicar)` es una orden de `lib/mesas.py`: la
        única que escribe. Lo que la mesa no pueda resolver se dice y no se escribe nada."""
        try:
            plan = hacer(False)
        except Exception as e:            # noqa: BLE001 — lo que diga la puerta se le enseña a quien lee
            self.aviso.emit(str(e), "aviso")
            return False
        sin = plan.get("sin_resolver") or []
        if sin and not plan.get("anadidas"):
            self.aviso.emit(sin[0].get("porque", "esa obra no está en el índice de la biblioteca") + ".", "aviso")
            return False
        if plan.get("ya_estaban") and not plan.get("anadidas"):
            self.aviso.emit("Esa obra ya estaba en la mesa.", "pista")
            return False
        try:
            hacer(True)
        except Exception as e:            # noqa: BLE001
            self.aviso.emit(f"La mesa no se pudo escribir: {e}", "error")
            return False
        self.aviso.emit(bien, "pista")
        self.recargar()
        return True

    def _obra_de(self, clave: str):
        """(la puerta, las obras resueltas, lo que no se resolvió, el título) de la fila; None si no es un libro de la
        biblioteca: una mesa guarda referencias, no archivos sueltos."""
        from nawinchay_app import estudio
        fila = self._fila(clave)
        if fila is None or int(fila.get("calibre_id", -1)) < 0:
            self.aviso.emit("Una mesa de trabajo guarda obras de la biblioteca; un archivo suelto no se puede poner en "
                            "ella.", "aviso")
            return None
        puerta = estudio.mesas()
        dentro, fuera = puerta.desde_ids([int(fila["calibre_id"])])
        return puerta, dentro, fuera, fila.get("titulo") or "Esa obra"

    @Slot(str, str)
    def anadirAMesa(self, clave: str, nombre: str) -> None:
        """Pone la obra de esa fila en una mesa guardada que ya existe."""
        que = self._obra_de(clave)
        if que is None:
            return
        puerta, dentro, fuera, titulo = que
        self._escribir_mesa(lambda ap: puerta.anadir(nombre, nuevas=dentro, sin_resolver=fuera, aplicar=ap),
                            f"«{titulo}» está ahora en la mesa.")

    @Slot(str, str, str)
    def crearMesaCon(self, titulo: str, tipo: str, clave: str) -> None:
        """Una mesa nueva, con la obra de esa fila si se da una. El origen es `catalogo`: las obras salen de la
        biblioteca, que es lo único que esta ventana sabe ofrecer."""
        from nawinchay_app import estudio
        titulo = " ".join((titulo or "").split())
        if not titulo:
            self.aviso.emit("Una mesa necesita un nombre para poder volver a ella.", "aviso")
            return
        dentro, fuera = [], []
        if clave:
            que = self._obra_de(clave)
            if que is None:
                return
            _p, dentro, fuera, _t = que
        puerta = estudio.mesas()
        nombre = puerta.slug(titulo)
        cuantas = f" con «{dentro[0]['titulo'] or titulo}»" if dentro else " (vacía: añádale obras desde su fila)"
        if self._escribir_mesa(lambda ap: puerta.crear(nombre, titulo=titulo, nuevas=dentro, sin_resolver=fuera,
                                                       origen="catalogo", tipo=tipo, aplicar=ap),
                               f"Mesa «{titulo}» creada{cuantas}."):
            self.fijarMesa(nombre)

    @Slot(str)
    def quitarDeMesa(self, clave: str) -> None:
        """Quita la obra de esa fila de la mesa que se está mirando."""
        from nawinchay_app import estudio
        fila, nombre = self._fila(clave), self.mesaAbierta
        if fila is None or not nombre or int(fila.get("calibre_id", -1)) < 0:
            return
        puerta = estudio.mesas()
        self._escribir_mesa(lambda ap: puerta.quitar(nombre, [int(fila["calibre_id"])], aplicar=ap),
                            f"«{fila.get('titulo') or 'Esa obra'}» ya no está en la mesa.")

    def consecuencias_borrar_mesa(self) -> str:
        """Lo que se pierde al borrar la mesa que se está mirando (lo lee el diálogo de confirmación de gui-comun)."""
        g = self._datos.guardadas.get(self.mesaAbierta) or {}
        titulo = (g.get("ficha") or {}).get("titulo") or self.mesaAbierta or "esta mesa"
        n = len(g.get("obras") or [])
        return (f"Se borrará la mesa «{titulo}» y con ella la lista de sus {n} obra{'s' if n != 1 else ''} y el porqué de "
                "cada una. Los libros, las fichas y lo subrayado no se tocan: una mesa solo guarda referencias. No hay "
                "respaldo junto a la mesa; se rehace volviéndola a armar.")

    @Slot(str, str)
    def escribirPorque(self, clave: str, uso: str) -> None:
        """El porqué de una obra de la mesa que se está mirando, escrito a mano (`mesas.py editar`, §9.28). Un porqué
        escrito aquí deja de ser prestado: la puerta borra `heredado`, así que el aviso «el porqué es de …» desaparece
        solo de esa fila. Dejar el campo vacío quita el porqué."""
        from nawinchay_app import estudio
        fila, nombre = self._fila(clave), self.mesaAbierta
        if fila is None or not nombre or int(fila.get("calibre_id", -1)) < 0:
            return
        if (fila.get("uso") or "") == (uso or ""):
            return                        # lo mismo que ya estaba: la puerta no lo tomaría por cambio
        puerta = estudio.mesas()
        titulo = fila.get("titulo") or "esa obra"
        bien = f"El porqué de «{titulo}» quedó escrito." if uso else f"«{titulo}» se quedó sin porqué."
        self._escribir_mesa(lambda ap: puerta.editar(nombre, int(fila["calibre_id"]), uso=uso, aplicar=ap), bien)

    @Slot(str)
    def borrarMesa(self, nombre: str) -> None:
        """Borra una mesa guardada entera. La confirma el QML, que dice cuántas obras se van; el libro no se toca."""
        from nawinchay_app import estudio
        if not nombre:
            return
        puerta = estudio.mesas()
        if self._escribir_mesa(lambda ap: puerta.borrar(nombre, aplicar=ap), "La mesa se borró; los libros siguen donde estaban."):
            self.fijarEstante("leyendo")

    @Slot(str)
    def fijarOrden(self, clave: str) -> None:
        if clave in dict(estantes.ORDENES):
            self._orden = clave
            self._componer()

    @Slot(str)
    def buscar(self, texto: str) -> None:
        texto = " ".join((texto or "").split())
        if texto == self._busqueda:
            return
        self._busqueda = texto
        self._componer()

    # ------------------------------------------------------------------------------------------------- abrir
    def _ruta_de(self, fila: dict) -> str:
        ruta = fila.get("ruta") or ""
        if ruta and Path(ruta).is_file():
            return ruta
        if int(fila.get("calibre_id", -1)) >= 0:
            p = ruta_de_calibre(int(fila["calibre_id"]))
            return str(p) if p else ""
        return ""

    def _fila(self, clave: str) -> dict | None:
        return next((f for f in self._filas if f["clave"] == clave), None)

    def _abrir(self, fila: dict, que: dict | None = None) -> None:
        ruta = self._ruta_de(fila)
        if not ruta:
            self.aviso.emit(f"«{fila.get('titulo') or 'Ese libro'}» no tiene PDF ni EPUB a mano (ni en Calibre ni en su ruta).", "aviso")
            return
        if fila.get("fuera"):                # un libro de Excel o un cuaderno de un curso: con la aplicación del escritorio
            self.abrirFuera.emit("xdg-open", ruta)
            self.aviso.emit(f"«{fila.get('titulo')}» se abre con su aplicación: Ñawinchay lee PDF, EPUB y Markdown.", "pista")
            return
        if que:
            self.abrirCon.emit(ruta, que)
        else:
            self.abrirRuta.emit(ruta)

    @Slot(str)
    def abrirFila(self, clave: str) -> None:
        f = self._fila(clave)
        if f is not None:
            self._abrir(f, f.get("abrirEn") or None)        # nunca abierto aquí: donde quedó en el otro lector

    @Slot(str)
    def seguirAhi(self, clave: str) -> None:
        """Abre el libro donde lo dejó el lector que va delante."""
        f = self._fila(clave)
        if f is not None and f.get("seguir"):
            s = f["seguir"]
            self._abrir(f, {"fraccion": s.get("fraccion") or 0.0, "hoja": s.get("hoja") or 0})

    def _por_id(self, calibre_id: int) -> dict:
        return self._datos.fila(int(calibre_id))

    @Slot(int)
    def abrirDeCalibre(self, calibre_id: int) -> None:
        self._abrir(self._por_id(calibre_id))

    @Slot(int, str)
    def abrirSubrayado(self, calibre_id: int, uid: str) -> None:
        self._abrir(self._por_id(calibre_id), {"panel": "glosas", "glosa": uid})

    @Slot(int)
    def accionHoy(self, i: int) -> None:
        hoy = self._hoy
        if not 0 <= i < len(hoy):
            return
        p = hoy[i]
        if p["accion"] == "muestra":
            self.aviso.emit("La muestra C14.3 se coteja en Biblioteca Studio (Método › Fichas › «Muestra de paráfrasis»): "
                            f"{Path(p.get('archivo', '')).name}.", "pista")
        elif p["accion"] in ("repaso", "fichar", "obra") and p.get("calibre_id", -1) >= 0:
            self._abrir(self._por_id(p["calibre_id"]), {"panel": {"repaso": "repaso", "fichar": "glosas", "obra": "obra"}[p["accion"]]})

    @Slot(str)
    def abrirReciente(self, ruta: str) -> None:
        if Path(ruta).is_file():
            self.abrirRuta.emit(ruta)
        else:
            self.aviso.emit("El archivo ya no está en esa ruta; ábralo de nuevo con «Abrir…».", "pista")

    @Slot(str)
    def olvidarReciente(self, ruta: str) -> None:
        lista = [r for r in leer_recientes() if r.get("ruta") != ruta]
        if _ruta_recientes().exists():
            _escribir_json(_ruta_recientes(), lista)
        self.recargar()

    # ------------------------------------------------------------------------------------------------- el menú de una fila
    @Slot(str)
    def retirarDeLeyendo(self, clave: str) -> None:
        """Lo saca de «Leyendo ahora» hasta que se lo vuelva a leer (aquí o en otro lector). No toca la base ni el libro."""
        f = self._fila(clave)
        retirados = leer_retirados()
        retirados[clave] = max(ahora(), (f or {}).get("ultima") or "")     # un lector con el reloj adelantado no lo devuelve
        guardar_retirados(retirados)
        self._datos.ret = retirados
        self._datos._leyendo = None
        self._componer()
        titulo = (f or {}).get("titulo") or "El libro"
        self.aviso.emit(f"«{titulo}» salió de «Leyendo ahora»; vuelve cuando lo lea de nuevo.", "pista")

    @Slot(str)
    def olvidarFila(self, clave: str) -> None:
        """Un archivo suelto: lo quita de los recientes (y de «Leyendo ahora»); el archivo no se toca."""
        f = self._fila(clave)
        if f is not None and f.get("ruta") and not f.get("enBiblioteca"):
            self.olvidarReciente(f["ruta"])

    @Slot(str)
    def mostrarEnCarpeta(self, clave: str) -> None:
        f = self._fila(clave)
        ruta = self._ruta_de(f) if f is not None else ""
        if ruta:
            self.abrirFuera.emit("dolphin", ruta)
        elif f is not None:
            self.aviso.emit(f"«{f.get('titulo') or 'Ese archivo'}» ya no está en su ruta.", "pista")

    @Slot(str)
    def abrirEnOkular(self, clave: str) -> None:
        f = self._fila(clave)
        ruta = self._ruta_de(f) if f is not None else ""
        if ruta:
            self.abrirFuera.emit("okular", ruta)
        elif f is not None:
            self.aviso.emit(f"«{f.get('titulo') or 'Ese archivo'}» ya no está en su ruta.", "pista")
