#!/usr/bin/python3
"""studio/capturar.py — una captura de Ñawinchay para la documentación, sobre los LIBROS DE MUESTRA (`nawinchay_app/muestra.py`:
texto propio, nunca libros reales) y una base de lectura de muestra (con glosas de «KOReader» y «Zotero» inventadas), con
HOME de datos, configuración y caché temporales, sin pantalla, y el esquema de color que se pida.

    /usr/bin/python3 studio/capturar.py docs/figuras/nawinchay-pdf-claro.png --esquema ~/Documents/lliphi/generado/esquema/LliphiClaro.colors --libro pdf --seleccion
    /usr/bin/python3 studio/capturar.py docs/figuras/nawinchay-epub-oscuro.png --esquema …/LliphiOscuro.colors --libro epub
    /usr/bin/python3 studio/capturar.py docs/figuras/nawinchay-biblioteca.png --libro ninguno
    /usr/bin/python3 studio/capturar.py docs/figuras/nawinchay-celular.png --libro pdf --ancho 390 --alto 844

`preparar_muestra(carpeta)` también lo usan las pruebas de la ventana (tests/test_ventana.py).
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))


def _motor_de_muestra():
    """Un motor de voz para las capturas: dice que está disponible, apunta lo que «dice» y **no suena**. Así la figura
    muestra la voz andando (el pasaje teñido y la barra en «hablando») en una máquina sin el plugin de speechd, y una
    captura nunca abre los altavoces. Se le pasa a `aplicacion.construir(motor_voz=…)`."""
    from gui_comun.qt import QObject, Signal

    class MotorDeMuestra(QObject):
        terminado = Signal()

        def __init__(self):
            super().__init__()
            self.dicho = []
            self.motivo = ""

        @property
        def disponible(self):
            return True

        def voces(self):
            return ["Spanish (Spain)", "Spanish (Spain)+Andrea", "Spanish (Latin America)"]

        def fijar_voz(self, nombre):
            pass

        def fijar_velocidad(self, v):
            pass

        def decir(self, texto):
            self.dicho.append(texto)

        def callar(self):
            pass

    return MotorDeMuestra()


def mesa_de_muestra(carpeta: Path) -> None:
    """La mesa de trabajo del escrito de muestra (§2.18), para la captura: enriquece el índice con lo que
    `consulta.fuentes` lee de él (formatos, carpeta, título, autores) y pone en el manifiesto las cuatro situaciones de
    una mesa —una obra con archivo y una ficha, otra con archivo, una declarada que el índice ya no tiene y una todavía
    sin catalogar—. La mesa la resuelve `lib/consulta.py` de verdad, no una copia."""
    import json

    indice = carpeta / "estado" / "biblioteca" / "indice.json"
    libros = {
        "9001": {"clave": "muestra2026capital", "titulo": "Capital humano: muestra de Ñawinchay", "autores": ["Muestra"],
                 "carpeta": "Muestra/Capital humano (9001)",
                 "formatos": ["Muestra/Capital humano (9001)/Capital humano - Muestra.pdf"]},
        "9002": {"clave": "autora2026metodos", "titulo": "Métodos de muestra", "autores": ["Autora de Muestra"],
                 "carpeta": "Autora de Muestra/Metodos de muestra (9002)",
                 "formatos": ["Autora de Muestra/Metodos de muestra (9002)/Metodos de muestra - Autora de Muestra.epub"]},
    }
    indice.write_text(json.dumps({"biblioteca": str(carpeta / "biblioteca"), "libros": libros}), encoding="utf-8")
    d = carpeta / "escritura" / "reports" / "2026-11-19-informe-de-muestra"
    (d / "fuentes" / "fuentes.yml").write_text(
        "proyecto: 2026-11-19-informe-de-muestra\nfuentes:\n"
        "- calibre_id: 9001\n  clave_bibtex: muestra2026capital\n  uso: marco teórico de la inversión\n"
        "  nota: la página impresa no es la hoja; se cita por la impresa\n"
        "- calibre_id: 9002\n  clave_bibtex: autora2026metodos\n  uso: el método de la estimación\n"
        "- calibre_id: 9777\n  clave_bibtex: muestra2024retirado\n  titulo: Un informe que el índice ya no tiene\n"
        "  uso: antecedente de la serie\n"
        "- titulo: Una obra que falta por adquirir\n  uso: dato de contexto\n", encoding="utf-8")
    (d / "fuentes" / "fichas" / "2026-11-19-capital-humano-01.md").write_text(
        "---\ntipo: textual\ncalibre_id: 9001\npagina: 46\n---\n\n> El costo de estudiar incluye los ingresos que se dejan de "
        "percibir durante la formación.\n", encoding="utf-8")
    # una mesa guardada (§9.25) que no sirve a ningún escrito: en MESAS_DIR, que la captura tiene en su temporal.
    # La leen `consulta.mesas` y `consulta.mesa` de verdad; aquí solo se escribe el YAML, que es lo que es.
    mesas = Path(os.environ["MESAS_DIR"])
    mesas.mkdir(parents=True, exist_ok=True)
    (mesas / "normas-de-la-muestra.yml").write_text(
        "mesa: normas-de-la-muestra\ntitulo: Normas del proyecto de ley de muestra\ncreada: '2026-12-01'\n"
        "actualizada: '2026-12-02'\norigen: manifiesto\ntipo: normas\nescrito: ''\nobras:\n"
        "- calibre_id: 9002\n  clave_bibtex: autora2026metodos\n  uso: 'artículo 4: el método que la norma exige'\n"
        "  heredado: reports/2026-11-19-informe-de-muestra\n"    # §9.27: el porqué viene de otro trabajo, y se dice
        "- titulo: Reglamento de la muestra (sin catalogar todavía)\n  uso: la norma que desarrolla\n", encoding="utf-8")
    (mesas / "lo-que-leo-suelto.yml").write_text(
        "mesa: lo-que-leo-suelto\ntitulo: Lo que leo suelto\ncreada: '2026-12-01'\nactualizada: '2026-12-01'\n"
        "origen: catalogo\ntipo: lectura\nescrito: ''\nobras:\n"
        "- calibre_id: 9001\n  clave_bibtex: muestra2026capital\n  uso: para entender la inversión en personas\n",
        encoding="utf-8")


def preparar_muestra(carpeta: Path) -> dict:
    """Los libros de muestra en carpetas con forma de Calibre (`Autora/Título (9001)/`), y en la base de lectura de
    muestra (LECTURA_DB ya fijada) dos glosas y el progreso de otros lectores. Devuelve las rutas de los libros."""
    import time

    from nawinchay_app import entorno, muestra

    pdf_dir = carpeta / "biblioteca" / "Muestra" / "Capital humano (9001)"
    epub_dir = carpeta / "biblioteca" / "Autora de Muestra" / "Metodos de muestra (9002)"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    epub_dir.mkdir(parents=True, exist_ok=True)
    pdf = muestra.pdf(pdf_dir / "Capital humano - Muestra.pdf")
    (carpeta / "notas").mkdir(parents=True, exist_ok=True)
    md = muestra.markdown(carpeta / "notas" / "notas-metodo.md")
    epub = muestra.epub(epub_dir / "Metodos de muestra - Autora de Muestra.epub")
    base, _c, bib = entorno.lectura_base()
    libros = {9001: {"md5": bib.md5_parcial(pdf), "titulo": "Capital humano: muestra de Ñawinchay", "autores": "Muestra"},
              9002: {"md5": bib.md5_parcial(epub), "titulo": "Métodos de muestra", "autores": "Autora de Muestra"}}
    koreader = base.Lectura(origen="koreader", libros=libros, alcance=None, anotaciones=[
        {"origen_id": "k:1", "calibre_id": 9001, "hoja": 4, "pagina": "46", "texto": "el crédito para financiarlo es escaso",
         "intencion": "", "color": "#ffd400", "nota": "Liga con el racionamiento del crédito.", "creada": "2026-11-12T15:00:00Z"},
        {"origen_id": "k:2", "calibre_id": 9002, "capitulo": "2. Variables instrumentales",
         "texto": "Un instrumento sirve cuando mueve la variable de interés", "color": "#5fb236", "creada": "2026-11-09T21:00:00Z"}],
        sesiones=[{"origen_id": f"k:s{i}", "calibre_id": 9001 if i % 3 else 9002, "inicio": int(time.time()) - i * 4 * 86400 - 3600,
                   "fin": int(time.time()) - i * 4 * 86400, "segundos": 1800 + (i * 937) % 5400, "paginas": 12 + i % 9}
                  for i in range(1, 21)],
        progreso=[{"calibre_id": 9001, "hoja": 4, "hojas": 5, "fraccion": 0.8, "estado": "reading", "ultima": "2026-11-18T22:00:00Z",
                   "segundos": 29_000},
                  {"calibre_id": 9002, "fraccion": 0.55, "estado": "reading", "ultima": "2026-11-17T22:00:00Z"}])
    zotero = base.Lectura(origen="zotero", alcance=None, anotaciones=[
        {"origen_id": "z:1", "calibre_id": 9001, "hoja": 5, "pagina": "47", "texto": "ronda el 60 por ciento",
         "color": "#ff6666", "nota": "Cifra de ejemplo: no citar.", "creada": "2026-11-03T10:00:00Z"}])
    base.importar([koreader, zotero], aplicar=True)
    # un escrito de muestra que ya declara el libro 9001, y el índice de la biblioteca con su clave (para fichar y citar)
    d = carpeta / "escritura" / "reports" / "2026-11-19-informe-de-muestra"
    (d / "fuentes" / "fichas").mkdir(parents=True, exist_ok=True)
    (d / "proyecto.yaml").write_text("titulo: Informe de muestra sobre capital humano\ntipo: informe\n", encoding="utf-8")
    (d / "fuentes" / "fuentes.yml").write_text("proyecto: 2026-11-19-informe-de-muestra\nfuentes:\n- calibre_id: 9001\n"
                                               "  zotero_key: ABCD1234\n  clave_bibtex: muestra2026capital\n  uso: marco\n", encoding="utf-8")
    indice = carpeta / "estado" / "biblioteca" / "indice.json"
    indice.parent.mkdir(parents=True, exist_ok=True)
    import json
    indice.write_text(json.dumps({"libros": {"9001": {"clave": "muestra2026capital"}, "9002": {"clave": "autora2026metodos"}}}), encoding="utf-8")
    muestra.calibre(carpeta / "biblioteca" / "metadata.db")
    return {"pdf": pdf, "epub": epub, "md": md}


# una respuesta de la IA inventada, sobre el libro de muestra (para --respuesta): texto propio, nunca de una obra real
RESPUESTA_MUESTRA = """PROPÓSITO: entender por qué estudiar es invertir · TIEMPO: 45 min · UNIDAD: «La inversión en capital humano» [p. 45 ¶1]

| Paso | Momento | Qué hace quien lee | Minutos |
|---|---|---|---:|
| 1 | Antes | Escribe en una línea qué espera del capítulo | 3 |
| 2 | Durante | Lee párrafo a párrafo y predice lo que sigue | 25 |
| 3 | Después | Resume sin mirar y lo compara con el texto | 10 |

**Su versión**

Captó que estudiar es invertir: "se gasta hoy y el rendimiento llega después" [p. 45 ¶1]. Le faltó el costo de lo que se deja de ganar.

```yaml
nawinchay:
  tareas:
    - {titulo: "Escriba qué espera del capítulo", detalle: "Una línea, antes de leer.", minutos: 3, momento: antes}
    - {titulo: "Lea párrafo a párrafo y prediga", detalle: "Antes de cada párrafo, anote qué cree que dirá.", minutos: 25, momento: durante}
    - {titulo: "Resuma sin mirar", detalle: "Cinco líneas; luego compárelas con el texto.", minutos: 10, momento: despues}
  captado:
    - texto: "Estudiar es una inversión: se gasta hoy y el rendimiento llega después"
      lugar: "p. 45 ¶1"
  omitido:
    - texto: "El costo incluye el ingreso que se deja de ganar mientras se estudia"
      lugar: "p. 46 ¶1"
  distinto:
    - texto: "No es un gasto perdido: queda incorporado en quien lo recibe"
      lugar: "p. 45 ¶1"
  conceptos:
    - termino: "Capital humano"
      definicion: "Todo gasto que eleva la capacidad productiva futura de una persona."
      lugar: "p. 45 ¶1"
    - termino: "Costo de oportunidad"
      definicion: "Lo que se deja de ganar por estudiar en lugar de trabajar."
      lugar: "p. 46 ¶1"
  preguntas:
    - "¿Por qué el crédito para financiar la educación es escaso?"
    - "¿Cómo se compara el valor presente de los ingresos con el costo?"
  citas:
    - texto: "el rendimiento llega después del gasto y queda incorporado en quien lo recibe"
      lugar: "p. 45 ¶1"
      tipo: textual
      por_que: "Define el capital humano en una frase citable para el marco teórico."
    - texto: "Se invierte mientras el valor presente de los ingresos adicionales supere al costo"
      lugar: "p. 47 ¶1"
      tipo: parafrasis
      por_que: "La regla de decisión: dígala con sus palabras al explicar el modelo."
  etiquetas: [capital humano, inversión, educación]
  relaciones:
    - {de: "Capital humano", tipo: causa, a: "Ingreso futuro"}
    - {de: "Costo de oportunidad", tipo: parte_de, a: "Capital humano"}
```
"""


# lo que devolvería un cuaderno de Gemini Notebook (para --cuaderno): texto propio sobre el libro de muestra, con un pasaje
# exacto, uno en otra página de la que dice, uno aproximado y uno inventado
CUADERNO_MUESTRA = """## La inversión en capital humano

El capital humano se define por lo que rinde después: «Se llama inversión en capital humano a todo gasto que eleva la
capacidad productiva futura de una persona» (p. 45). El crédito para financiarlo escasea [1, 2].

- Estudiar cuesta también lo que se deja de ganar: «El costo de estudiar incluye los ingresos que se dejan de percibir
  durante la formación» (p. 47)
- No se puede empeñar como una máquina: «el capital humano no se vende ni se hipoteca como una maquina, y el credito para financiarlo es muy escaso»
- Se compra en bolsa: «el capital humano se compra en la bolsa de valores como cualquier acción»
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Captura de Ñawinchay sobre los libros de muestra")
    parser.add_argument("salida")
    parser.add_argument("--esquema", help="archivo .colors de KDE (relanza con XDG_CONFIG_HOME temporal)")
    parser.add_argument("--libro", default="pdf", help="pdf · epub · md · ninguno (la biblioteca)")
    parser.add_argument("--sueltos", action="store_true", help="con --libro ninguno: un PDF de Descargas y uno borrado, en «Archivos sueltos»")
    parser.add_argument("--menu-fila", action="store_true", help="con --libro ninguno: abre el menú (clic derecho) de la primera fila")
    parser.add_argument("--mesa", nargs="?", const="escrito", default="",
                        help="con --libro ninguno: las mesas de trabajo (§2.18 y §2.19). «escrito» (por omisión) elige "
                             "la de un escrito; «guardada», la que el autor guardó él mismo")
    parser.add_argument("--definir", action="store_true", help="abre «Definir» con una palabra del PDF")
    parser.add_argument("--seleccion", action="store_true", help="deja un pasaje seleccionado (la barra de anotar a la vista)")
    parser.add_argument("--fichar", action="store_true", help="abre «Fichar…» con un pasaje, simulado")
    parser.add_argument("--panel", default="", help="el panel lateral: glosas · pasadas · obra · repaso · lectura · guia · plan")
    parser.add_argument("--aa", action="store_true", help="abre «Aa» (fuente, tamaño, interlineado, columna y fondo) en un EPUB")
    parser.add_argument("--buscar", default="", help="busca ese texto en el libro abierto (la fila de «Buscar»)")
    parser.add_argument("--paralelo", action="store_true", help="la hoja del PDF y su texto lado a lado (§2.15)")
    parser.add_argument("--texto", action="store_true", help="un PDF leído como texto que fluye (§2.15), no como hoja")
    parser.add_argument("--voz", action="store_true", help="la voz leyendo (con un motor de muestra, que no suena): el pasaje resaltado y los controles")
    parser.add_argument("--enfoque", type=int, default=0, help="el enfoque de línea: 1, 3 o 5 líneas (0, apagado)")
    parser.add_argument("--banda", type=int, default=0, help="con --enfoque y sin --voz: baja la banda N renglones (como pulsar ↓), "
                        "para que se vean los dos velos")
    parser.add_argument("--fondo", default="", help="papel · tema · sepia (el fondo de un libro de flujo)")
    parser.add_argument("--zoom", default="", help="ancho · hoja · un factor (1.25): el zoom del PDF")
    parser.add_argument("--doble", action="store_true", help="dos hojas lado a lado (PDF)")
    parser.add_argument("--miniaturas", action="store_true", help="el panel de la izquierda en miniaturas (PDF)")
    parser.add_argument("--menu", action="store_true", help="abre el menú del primer resaltado de la hoja (PDF)")
    parser.add_argument("--respuesta", action="store_true", help="la Guía con una respuesta de muestra de la IA y su ventana de lectura")
    parser.add_argument("--vista-ia", default="tarjetas", help="con --respuesta: tarjetas · texto · panel (la ventana cerrada: el plan en el panel)")
    parser.add_argument("--cuaderno", action="store_true", help="la Guía para un cuaderno de Gemini Notebook, con lo importado y su ventana "
                        "(con --vista-ia panel, sin la ventana)")
    parser.add_argument("--porque", action="store_true", help="con --mesa guardada: abre «Escribir el porqué…» de la "
                                                             "primera obra (§2.23)")
    parser.add_argument("--anchos", default="", help="«estantes,hoy» en píxeles: deja las dos columnas de la Biblioteca "
                                                     "a ese ancho, como si se hubiera arrastrado su borde (§2.20)")
    parser.add_argument("--ancho", type=int, default=1440)
    parser.add_argument("--alto", type=int, default=900)
    args = parser.parse_args()

    if "NAWINCHAY_CAPTURA" not in os.environ:          # primera pasada: entorno temporal (y esquema) y relanzar
        from nawinchay_app import aplicacion  # noqa: F401  (localiza gui_comun)
        from gui_comun.galeria.esquema import entorno_con_esquema
        carpeta = Path(tempfile.mkdtemp(prefix="nawinchay-captura-", dir=os.environ.get("XDG_CACHE_HOME") or None))
        (carpeta / "config").mkdir(parents=True, exist_ok=True)
        config_usuario = Path(os.environ.get("XDG_CONFIG_HOME") or Path(os.path.expanduser("~")) / ".config")
        for nombre in ("kdeglobals", "Kvantum"):
            origen = config_usuario / nombre
            if origen.is_dir():
                shutil.copytree(origen, carpeta / "config" / nombre, dirs_exist_ok=True)
            elif origen.is_file():
                shutil.copy2(origen, carpeta / "config" / nombre)
        if args.esquema:
            env = entorno_con_esquema(Path(args.esquema).expanduser(), carpeta / "config")
            tema, kv = Path(args.esquema).stem, carpeta / "config" / "Kvantum"
            if (kv / tema).is_dir():
                (kv / "kvantum.kvconfig").write_text(f"[General]\ntheme={tema}\n", encoding="utf-8")
        else:
            env = dict(os.environ, XDG_CONFIG_HOME=str(carpeta / "config"))
        env.update(XDG_CACHE_HOME=str(carpeta / "cache"), XDG_STATE_HOME=str(carpeta / "estado"),
                   LECTURA_DB=str(carpeta / "lectura" / "lectura.sqlite"), NAWINCHAY_DATOS=str(carpeta / "datos"),
                   PUERTA_RESPALDOS=str(carpeta / "respaldos"), NAWINCHAY_CAPTURA=str(carpeta),
                   WRITING_DIR=str(carpeta / "escritura"), REPASO_DB=str(carpeta / "repaso" / "repaso.sqlite"),
                   MESAS_DIR=str(carpeta / "mesas"),          # nunca las mesas guardadas del autor: el repo es público
                   BIBLIOTECA=str(carpeta / "biblioteca"), QIR_BIBLIOTECA=str(carpeta / "biblioteca"),
                   CALIBRE_DB=str(carpeta / "biblioteca" / "metadata.db"),
                   GUI_COMUN_SIN_NOTIFICACIONES="1", QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen"))
        env.setdefault("QT_QPA_PLATFORMTHEME", "kde")
        (carpeta / "lectura").mkdir(parents=True, exist_ok=True)
        orden = [sys.executable, str(AQUI / "capturar.py")] + [a for a in sys.argv[1:] if not a.startswith("--esquema") and a != args.esquema]
        codigo = subprocess.run(orden, env=env).returncode
        shutil.rmtree(carpeta, ignore_errors=True)
        return codigo

    from nawinchay_app import aplicacion
    from gui_comun.nucleo import Aplicacion
    from gui_comun.qt import QMetaObject, QObject, QTimer

    app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
    libros = preparar_muestra(Path(os.environ["NAWINCHAY_CAPTURA"]))
    if args.mesa:                                      # antes de construir, que es quien lanza la primera lectura
        mesa_de_muestra(Path(os.environ["NAWINCHAY_CAPTURA"]))
    piezas = aplicacion.construir(app, motor_voz=_motor_de_muestra() if args.voz else None)
    lector, biblioteca = piezas["lector"], piezas["biblioteca"]
    if args.anchos:                      # como si se hubiera arrastrado el borde de las dos columnas (§2.20)
        ancho_e, ancho_h = (args.anchos.split(",") + ["0"])[:2]
        biblioteca.fijarAnchos(float(ancho_e or 0), float(ancho_h or 0))
    # lo anotado «aquí» en la muestra: una cita y una duda en el PDF, un concepto en el EPUB (y se vuelca)
    lector.abrir(str(libros["pdf"]))
    for hoja, pasaje, intencion, nota in ((3, "el rendimiento llega después del gasto", "cita", "Definición para el marco teórico."),
                                          (5, "Se invierte mientras el valor presente", "concepto", ""),
                                          (5, "una cifra de ejemplo", "duda", "¿De qué año es la cifra?")):
        s = lector._pdf.buscar(hoja, pasaje)
        lector._sel = dict(s, hoja=hoja)
        lector.anotarConNota(intencion, nota)
    lector.volcar(True)
    lector.irAHoja(3)
    lector.cerrar()
    lector.abrir(str(libros["epub"]))
    lector.irACapitulo(2)
    i, f = lector._mapa.buscar("relevancia y exclusión")
    lector.seleccionarFlujo(i, f)
    lector.anotar("concepto")
    lector.volcar(True)
    lector.cerrar()
    lector.abrir(str(libros["md"]))                    # un Markdown abierto aquí: su estante en la Biblioteca
    lector.cerrar()
    if args.fondo:
        lector.fijarFondo(args.fondo)
    if args.sueltos:                                   # lo de paso (2026-11-22): un PDF de Descargas y uno que ya no está
        from nawinchay_app.controladores.biblioteca import apuntar_reciente
        raiz_c = Path(os.environ["NAWINCHAY_CAPTURA"])
        descargas, apuntes = raiz_c / "Descargas", raiz_c / "apuntes"
        descargas.mkdir(exist_ok=True)
        apuntes.mkdir(exist_ok=True)
        (Path(os.environ["XDG_CONFIG_HOME"]) / "user-dirs.dirs").write_text(f'XDG_DOWNLOAD_DIR="{descargas}"\n', encoding="utf-8")
        for ruta in (descargas / "Criterios-de-incorporacion-2025.pdf", apuntes / "Informe del mes pasado.pdf"):
            shutil.copy2(libros["pdf"], ruta)
            apuntar_reciente(str(ruta), ruta.stem, "", "pdf", 0.2)
        (apuntes / "Informe del mes pasado.pdf").unlink()
    biblioteca.recargar()
    if args.libro in ("pdf", "epub", "md"):
        biblioteca.abrirRuta.emit(str(libros[args.libro]))
        if args.libro == "pdf":
            lector.irAHoja(3)
        else:
            lector.irACapitulo(2)
    lector.fijarZoom({"ancho": 0, "hoja": -1, "": 0}[args.zoom] if args.zoom in ("ancho", "hoja", "") else float(args.zoom))
    lector.fijarDobleHoja(args.doble)
    lector.fijarModoIndice("miniaturas" if args.miniaturas else "indice")
    lector.fijarEnfoqueLineas(args.enfoque if args.enfoque in (0, 1, 3, 5) else 0)
    lector.fijarVistaPdf("paralelo" if args.paralelo else ("texto" if args.texto else "hoja"))
    if not app.cargar(aplicacion.QML_DIR / "Main.qml"):
        return 1
    raiz = app.motor.rootObjects()[0]
    raiz.setProperty("width", args.ancho)
    raiz.setProperty("height", args.alto)

    temporizadores = []                                # los QTimer de `listo`, vivos hasta que disparan

    def listo():
        if args.sueltos and not lector.abierto:
            biblioteca.fijarEstante("sueltos")
        if args.mesa and not lector.abierto:                      # como `--mesa` en la línea de órdenes
            biblioteca.fijarMesa("normas-de-la-muestra" if args.mesa == "guardada" else "informe de muestra")
        if args.porque and biblioteca.filas:
            from gui_comun.qt import QObject as _Q
            from PySide6.QtCore import Q_ARG
            QMetaObject.invokeMethod(raiz.findChild(_Q, "biblioteca"), "pedirPorque", Q_ARG("QVariant", biblioteca.filas[0]))
        if args.menu_fila and not lector.abierto and biblioteca.filas:
            from gui_comun.qt import QObject as _Q
            from PySide6.QtCore import Q_ARG
            QMetaObject.invokeMethod(raiz.findChild(_Q, "biblioteca"), "abrirMenuFila", Q_ARG("QVariant", biblioteca.filas[0]))
        if args.menu and lector.abierto and lector.formato == "pdf":
            from gui_comun.qt import QObject as _Q
            menu = raiz.findChild(_Q, "menuGlosa")
            clave = next((r["clave"] for r in lector.rectsDeHoja(lector.hoja)), "")
            if menu is not None and clave:
                from PySide6.QtCore import Q_ARG
                QMetaObject.invokeMethod(menu, "abrirPara", Q_ARG("QVariant", clave))
        if args.seleccion and lector.abierto:
            if lector.formato == "pdf":
                s = lector._pdf.buscar(4, "el capital humano no se vende")
                lector._sel = dict(s, hoja=4)
                lector.seleccionCambiada.emit()
            else:
                i, f = lector._mapa.buscar("Un instrumento sirve")
                lector.seleccionarFlujo(i, f + 40)
        if lector.abierto:
            lector.irA.emit(lector.hoja if lector.formato == "pdf" else lector.capitulo, 0.0)
        if args.voz and lector.abierto and (lector.formato != "pdf" or lector.enTexto):
            # la voz arranca en un pasaje: su frase queda teñida y la barra, «hablando»
            if lector.enTexto:
                pos = lector.textoCapitulo.find("Se llama inversión")
            else:
                hallado = lector._mapa.buscar("Esa doble condición")
                pos = hallado[0] if hallado else 0
            piezas["voz"].leerDesde(max(0, pos))
        if args.panel:
            piezas["espacio"].fijarPanel(args.panel)
            est = piezas["estudio"]
            if args.panel == "pasadas" and lector.abierto:
                import time
                est.corregir(1, 9)
                est.fijarNota(1, "Tesis: la escuela es inversión; el capítulo siguiente separa la habilidad.")
                est.terminar(1)
                est._pasadas.empezar(2, ahora=time.time() - 1421)
                est._reloj.start()
                est.fijarNota(2, "El costo incluye lo que se deja de ganar; el crédito no cubre el capital humano.")
                est.pasadasCambiadas.emit()
            if args.panel == "obra" and lector.abierto:
                est.fijarObra("pregunta", "¿Por qué la gente invierte en formarse y qué decide cuánto?")
                est.fijarObra("metodo", "Teoría de la inversión: valor presente de los ingresos frente al costo.")
                est.fijarObra("hallazgo", "Se llama inversión en capital humano a todo gasto que eleva la capacidad productiva futura")
                est.fijarObra("limites", "La habilidad.")
                est.fijarObra("temas", "retorno de la educación, crédito")
                est.fijarObra("signo", "positivo")
            if args.panel == "guia" and lector.abierto:
                g = piezas["guia"]
                g.elegirTecnica("parrafo")
                g.fijarPropio("Dice que estudiar es invertir: se gasta hoy y el rendimiento llega después. No entiendo por qué "
                              "el costo incluye lo que se deja de ganar.")
                g._sesiones.guardar(tecnica_clave="antes", perfil_clave="texto", unidad="obra", lugar="índice y comienzo",
                                    propio="Sé que la educación aumenta los ingresos; espero ver cómo se mide el retorno.")
                g.sesionesCambiadas.emit()
                g.cambiado.emit()
            if args.panel == "repaso" and lector.abierto:
                f = piezas["fichador"]
                f.tareas = None
                s = lector._pdf.buscar(3, "el rendimiento llega después del gasto y queda incorporado en quien lo recibe")
                lector._sel = dict(s, hoja=3)
                f.blockSignals(True)                  # en la captura, sin el diálogo encima
                f.preparar("textual")
                f.fijar("tema", "capital humano")
                f.simular()
                f.guardar()
                f.blockSignals(False)
                est.recargarRepaso()
                import time
                while est.cargandoRepaso:                 # las fichas se leen en un hilo aparte
                    app.app.processEvents()
                    time.sleep(0.01)
                est.mostrar()
        if args.definir and lector.abierto and lector.formato == "pdf":
            s = lector._pdf.buscar(3, "capital humano")
            lector._sel = dict(s, hoja=3)
            lector.seleccionCambiada.emit()
            piezas["definidor"].definir()
        if args.fichar and lector.abierto:
            s = lector._pdf.buscar(5, "Se invierte mientras el valor presente de los ingresos adicionales")
            lector._sel = dict(s, hoja=5)
            piezas["fichador"].preparar("textual")
            piezas["fichador"].fijar("uso", "Definir la decisión de estudiar en el marco teórico")
            piezas["fichador"].simular()
        if args.enfoque and lector.abierto:
            # Todo lo de la banda se hace **tarde**, no aquí mismo: hasta que la ventana no se dibuja, el lector mide
            # 0×0 y no se distingue del que el QML instancia para el otro formato, así que se movería la banda del que
            # no se ve. Primero se apaga su animación, porque sin pantalla las animaciones no avanzan y la banda
            # saldría a medio camino; después, con `--banda`, baja unos renglones (así la figura muestra los dos
            # velos) y, con `--voz`, se trae la frase que suena, que cuando arrancó medía sobre una ventana sin poner.
            def poner_banda():
                flujos = [h for h in raiz.findChildren(QObject) if h.metaObject().className().startswith("LectorFlujo")]
                flujo = max(flujos, key=lambda f: f.property("height") or 0, default=None)
                if flujo is None or (flujo.property("height") or 0) < 10:
                    print("AVISO: no hallé el lector de flujo puesto; la banda se queda arriba")
                    return
                from PySide6.QtCore import Q_ARG
                for b in flujo.findChildren(QObject):
                    if b.metaObject().className().startswith("QQuickBehavior"):
                        b.setProperty("enabled", False)
                for _ in range(args.banda or 0):
                    QMetaObject.invokeMethod(flujo, "pasarBanda", Q_ARG("QVariant", 1))
                if args.voz:
                    QMetaObject.invokeMethod(flujo, "traerLaVoz")
            temporizadores.append(QTimer())                 # con una referencia viva: si no, se lo lleva el recolector
            temporizadores[-1].setSingleShot(True)
            temporizadores[-1].timeout.connect(poner_banda)
            temporizadores[-1].start(1200)
        if args.buscar and lector.abierto:
            lector.buscarEnLibro(args.buscar)
            raiz.findChild(QObject, "barraLectura").setProperty("buscando", True)
        if args.aa and lector.abierto:
            QMetaObject.invokeMethod(raiz.findChild(QObject, "ajustesLectura"), "open")
        if args.respuesta and lector.abierto:
            piezas["espacio"].fijarPanel(args.panel or "guia")
            piezas["guia"].elegirTecnica("sesion")
            piezas["guia"].usarRespuesta(RESPUESTA_MUESTRA, "Quiero entender por qué estudiar es invertir.")
            plan = piezas["guia"].tareasEnCurso
            piezas["guia"].cumplirEscribiendo(plan["id"], "Escriba qué espera del capítulo", "Que explique por qué conviene estudiar.")
            if args.vista_ia != "panel":
                v = raiz.findChild(QObject, "ventanaLeer")
                from PySide6.QtCore import Q_ARG
                QMetaObject.invokeMethod(v, "leer", Q_ARG("QVariant", piezas["guia"].sesiones[0]))
                if args.vista_ia == "texto":
                    QTimer.singleShot(300, lambda: v.setProperty("vista", "texto"))
        if args.cuaderno and lector.abierto:
            piezas["espacio"].fijarPanel("guia")
            piezas["guia"].fijarParaCuaderno(True)            # la configuración es la temporal de la captura
            id_ = piezas["cuaderno"].importar(CUADERNO_MUESTRA, "respuesta", "¿Qué es invertir en capital humano?")
            imp = next(i for i in piezas["cuaderno"].importaciones if i["id"] == id_)
            from PySide6.QtCore import Q_ARG
            if args.vista_ia != "panel":                       # «--vista-ia panel»: el panel con las dos piezas, sin la ventana
                QMetaObject.invokeMethod(raiz.findChild(QObject, "ventanaCuaderno"), "abrir", Q_ARG("QVariant", imp))
        app.capturar(args.salida, espera_ms=2500)

    QTimer.singleShot(600, listo)
    codigo = app.app.exec()
    app.cerrar()
    print("CAPTURA", args.salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
