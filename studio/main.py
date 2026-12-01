#!/usr/bin/python3
"""
main.py — Punto de entrada de Ñawinchay, el lector del ecosistema. Sin lógica: la aplicación se arma en
nawinchay_app/aplicacion.py.

Corre con el Python del sistema (/usr/bin/python3), cuyo Qt es el que trae Kirigami y QtPdf; el PySide6 de un entorno
de pip o de Anaconda no puede cargar los módulos QML de KDE.

Uso:
    /usr/bin/python3 main.py [libro.pdf|libro.epub]     # ejecución normal; con un libro, lo abre
    /usr/bin/python3 main.py --mesa <mesa>             # abre en una mesa de trabajo, con sus obras en el orden en que
                                                        # se armó: el proyecto de un escrito («reports/2026-11-03-...»),
                                                        # el nombre de una mesa guardada o lo que la nombre sin
                                                        # ambigüedad («senado»)
    /usr/bin/python3 main.py --smoke                    # construye la interfaz y sale (prueba de humo)
    /usr/bin/python3 main.py --instalar-lanzador        # el acceso directo del menú de aplicaciones (-n simula)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))      # el paquete del studio

from nawinchay_app.aplicacion import main                       # noqa: E402  (nawinchay_app localiza gui_comun al importarse)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
