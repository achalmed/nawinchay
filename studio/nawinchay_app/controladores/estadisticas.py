"""controladores/estadisticas.py — «Lectura»: las horas de este libro en todos los lectores (KOReader, Yachay y aquí),
sus sesiones, días y páginas por hora, y las últimas 12 semanas de lectura de toda la base. Solo lee la base
(`consulta.libro`, `consulta.resumen`, `consulta.semanas` de biblioteca-studio)."""

from __future__ import annotations

from gui_comun.qt import Property, QObject, Signal, Slot

from nawinchay_app import entorno
from nawinchay_app.anotaciones import NOMBRES_ORIGEN


class Estadisticas(QObject):
    cambiado = Signal()

    def __init__(self, lector, parent=None):
        super().__init__(parent)
        self.lector = lector
        self._libro: dict = {}
        self._semanas: list[dict] = []
        self._global: dict = {}
        lector.cambiado.connect(self.recargar)
        lector.baseCambiada.connect(self.recargar)

    @Slot()
    def recargar(self) -> None:
        try:
            _base, consulta, _b = entorno.lectura_base()
        except entorno.SinBaseDeLectura:
            return
        lb = self.lector._libro
        libro = {}
        if lb is not None and lb.calibre_id is not None:
            r = consulta.libro(int(lb.calibre_id)) or {}
            if r:
                libro = {"tiempo": r.get("tiempo", ""), "sesiones": r.get("n_sesiones", 0), "dias": r.get("dias", 0),
                         "paginasHora": r.get("paginas_hora") or 0, "primera": r.get("primera", ""), "ultima": r.get("ultima", ""),
                         "origenes": [{"nombre": NOMBRES_ORIGEN.get(g["origen"], g["origen"]), "tiempo": g.get("tiempo", ""),
                                       "porcentaje": g.get("porcentaje") if g.get("porcentaje") is not None else -1}
                                      for g in r.get("progreso") or []]}
        elif lb is not None and self.lector._diario:
            d = self.lector._diario
            seg = sum(s["segundos"] for s in d.sesiones)
            libro = {"tiempo": consulta.texto_duracion(seg), "sesiones": len(d.sesiones), "dias": 0, "paginasHora": 0,
                     "primera": "", "ultima": "", "origenes": [{"nombre": "aquí", "tiempo": consulta.texto_duracion(seg),
                                                                 "porcentaje": int(round(self.lector.fraccion * 100))}]}
        self._libro = libro
        self._semanas = consulta.semanas(12)
        g = consulta.resumen()
        self._global = {"tiempo": g.get("tiempo", ""), "racha": g.get("racha", 0), "dias30": g.get("dias_30", 0),
                        "mes": (g.get("mes") or {}).get("tiempo", ""), "libros": g.get("libros", 0)} if g.get("existe") else {}
        self.cambiado.emit()

    @Property("QVariantMap", notify=cambiado)
    def libro(self):
        return self._libro

    @Property("QVariantList", notify=cambiado)
    def semanas(self):
        return self._semanas

    @Property("QVariantMap", notify=cambiado)
    def total(self):
        return self._global
