"""nawinchay_app/muestra.py — los libros de muestra de las pruebas y las capturas: un PDF y un EPUB escritos aquí, con
texto propio sobre capital humano (nunca libros reales ni de la biblioteca de Calibre).

- El PDF se escribe a mano (Helvetica, sin dependencias): cinco hojas cuya página impresa no es la hoja (`/PageLabels`:
  i y ii para las dos primeras; desde la tercera, 45, 46, 47…), como un capítulo suelto de un libro. Así se prueba que
  la página que se cita es la impresa.
- El EPUB lleva tres capítulos con su `nav.xhtml` y su `toc.ncx`, párrafos con énfasis, una lista y una imagen.

    /usr/bin/python3 -m nawinchay_app.muestra <carpeta>     # escribe muestra.pdf y muestra.epub
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

PARRAFOS_PDF = [
    ["Presentación de la muestra", "Este capítulo es un texto de prueba de Ñawinchay.", "Sus páginas impresas no coinciden con las hojas."],
    ["Índice de la muestra", "La inversión en capital humano, 45", "Costos y retornos, 46", "La decisión de estudiar, 47"],
    ["La inversión en capital humano",
     "Se llama inversión en capital humano a todo gasto que eleva la",
     "capacidad productiva futura de una persona: la escuela, el aprendizaje",
     "en el trabajo y la salud. Su rasgo común es que el rendimiento llega",
     "después del gasto y queda incorporado en quien lo recibe."],
    ["Costos y retornos",
     "El costo de estudiar incluye los ingresos que se dejan de percibir",
     "durante la formación. Por eso el capital humano no se vende ni se",
     "hipoteca como una máquina, y el crédito para financiarlo es escaso."],
    ["La decisión de estudiar",
     "Se invierte mientras el valor presente de los ingresos adicionales",
     "supere el costo. En la muestra, la diferencia de ingresos entre niveles",
     "educativos ronda el 60 por ciento, una cifra de ejemplo."],
]
ETIQUETAS = ["i", "ii", "45", "46", "47"]


def _escapar(t: str) -> str:
    return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf(destino: Path) -> Path:
    """El PDF de muestra: A5 (420 × 595 pt), cinco hojas, Helvetica en WinAnsi (las tildes como octales)."""
    objetos: list[bytes] = []

    def nuevo(contenido: bytes) -> int:
        objetos.append(contenido)
        return len(objetos)

    def winansi(t: str) -> bytes:
        return t.encode("cp1252")

    catalogo = nuevo(b"")           # se completa al final
    paginas = nuevo(b"")
    fuente = nuevo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    fuente_b = nuevo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    hojas = []
    for n, lineas in enumerate(PARRAFOS_PDF, start=1):
        flujo = [b"BT /F2 15 Tf 50 520 Td (" + winansi(_escapar(lineas[0])) + b") Tj ET"]
        y = 480
        for linea in lineas[1:]:
            flujo.append(b"BT /F1 11 Tf 50 %d Td (" % y + winansi(_escapar(linea)) + b") Tj ET")
            y -= 18
        flujo.append(b"BT /F1 9 Tf 200 40 Td (" + winansi(ETIQUETAS[n - 1]) + b") Tj ET")
        cuerpo = b"\n".join(flujo)
        contenido = nuevo(b"<< /Length %d >>\nstream\n" % len(cuerpo) + cuerpo + b"\nendstream")
        hojas.append(nuevo(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 420 595] /Contents %d 0 R "
                           b"/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> >>" % (paginas, contenido, fuente, fuente_b)))
    objetos[paginas - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % h for h in hojas), len(hojas))
    etiquetas = b"<< /Nums [0 << /S /r >> 2 << /S /D /St 45 >>] >>"
    info = nuevo(b"<< /Title (" + winansi(_escapar("Capital humano: muestra de Ñawinchay")) + b") /Author (Muestra) >>")
    # el índice por títulos (/Outlines): las tres secciones, en las hojas 3 a 5 (p. 45 a 47)
    raiz = nuevo(b"")
    marcas = [nuevo(b"") for _ in range(3)]
    for k, (m, hoja) in enumerate(zip(marcas, hojas[2:5])):
        vecinos = (b" /Prev %d 0 R" % marcas[k - 1] if k else b"") + (b" /Next %d 0 R" % marcas[k + 1] if k < 2 else b"")
        objetos[m - 1] = (b"<< /Title (" + winansi(_escapar(PARRAFOS_PDF[k + 2][0])) + b") /Parent %d 0 R /Dest [%d 0 R /XYZ null null null]"
                          % (raiz, hoja) + vecinos + b" >>")
    objetos[raiz - 1] = b"<< /Type /Outlines /First %d 0 R /Last %d 0 R /Count 3 >>" % (marcas[0], marcas[-1])
    objetos[catalogo - 1] = b"<< /Type /Catalog /Pages %d 0 R /PageLabels %s /Outlines %d 0 R >>" % (paginas, etiquetas, raiz)
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    desplazamientos = []
    for i, o in enumerate(objetos, start=1):
        desplazamientos.append(len(salida))
        salida += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for d in desplazamientos:
        salida += b"%010d 00000 n \n" % d
    salida += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, catalogo, info, xref)
    destino = Path(destino)
    destino.write_bytes(bytes(salida))
    return destino


CAPITULOS_EPUB = [
    ("cap1.xhtml", "1. Preguntas sobre preguntas",
     "<h1>1. Preguntas sobre preguntas</h1>\n<p>Una buena pregunta de investigación nombra una causa y un efecto. "
     "<em>Antes de estimar</em>, conviene escribir el experimento ideal.</p>\n"
     "<p>Si el experimento ideal no se puede describir, la pregunta todavía no está lista.</p>"),
    ("cap2.xhtml", "2. Variables instrumentales",
     "<h1>2. Variables instrumentales</h1>\n<p>Un instrumento sirve cuando mueve la variable de interés y no toca el "
     "resultado por ningún otro camino.</p>\n<p>Esa doble condición, <strong>relevancia y exclusión</strong>, es todo el "
     "método; lo demás es cuidar que se cumpla.</p>\n<ul><li>La relevancia se ve en los datos.</li>"
     "<li>La exclusión descansa en el argumento.</li></ul>\n<p><img src=\"img/diagrama.png\" alt=\"Diagrama\"/></p>"),
    ("cap3.xhtml", "3. Mundos paralelos",
     "<h1>3. Mundos paralelos</h1>\n<p>Las diferencias en diferencias comparan cómo cambia un grupo tratado frente a "
     "uno que no lo fue.</p>\n<p>El supuesto clave es que, sin el tratamiento, los dos habrían seguido caminos paralelos.</p>"),
]
# un PNG pequeño (gris), escrito con zlib para que sus sumas de control sean válidas


def _png(ancho: int = 24, alto: int = 16) -> bytes:
    import struct
    import zlib

    def trozo(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    filas = b"".join(b"\x00" + bytes([150, 150, 150]) * ancho for _ in range(alto))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


PNG = _png()


def epub(destino: Path) -> Path:
    destino = Path(destino)
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                   '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        items = "".join(f'<item id="c{i}" href="{h}" media-type="application/xhtml+xml"/>' for i, (h, _t, _c) in enumerate(CAPITULOS_EPUB, 1))
        spine = "".join(f'<itemref idref="c{i}"/>' for i in range(1, len(CAPITULOS_EPUB) + 1))
        z.writestr("OEBPS/content.opf",
                   '<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">muestra-nawinchay</dc:identifier>'
                   '<dc:title>Métodos de muestra</dc:title><dc:creator>Autora de Muestra</dc:creator><dc:language>es</dc:language></metadata>'
                   f'<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   f'<item id="img" href="img/diagrama.png" media-type="image/png"/>{items}</manifest>'
                   f'<spine>{spine}</spine></package>')
        nav = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t, _c in CAPITULOS_EPUB)
        z.writestr("OEBPS/nav.xhtml",
                   '<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
                   f'<head><title>Índice</title></head><body><nav epub:type="toc"><ol>{nav}</ol></nav></body></html>')
        for h, t, c in CAPITULOS_EPUB:
            z.writestr(f"OEBPS/{h}",
                       '<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml">'
                       f'<head><title>{t}</title><style>p {{ text-indent: 1em }}</style></head><body><section>\n{c}\n</section></body></html>')
        z.writestr("OEBPS/img/diagrama.png", PNG)
    return destino


MARKDOWN = """---
tipo: nota
---
# Notas de método

## Estrategia de identificación

La ecuación de Mincer se estima con `log(ingreso)` sobre años de estudio, experiencia y su cuadrado. El coeficiente de
estudios se lee como retorno solo si la habilidad omitida está controlada.

- Instrumento candidato: la distancia a la universidad pública más cercana.
- ¿Cumple la exclusión si la distancia también mide ruralidad?

## Datos

| modelo | estimador | estado |
|---|---|---|
| base | MCO | listo |
| IV | MC2E | falta el instrumento |
"""


def markdown(destino: Path) -> Path:
    destino = Path(destino)
    destino.write_text(MARKDOWN, encoding="utf-8")
    return destino


def crear(carpeta: Path) -> dict:
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    return {"pdf": pdf(carpeta / "muestra.pdf"), "epub": epub(carpeta / "muestra.epub"), "md": markdown(carpeta / "notas-metodo.md")}


if __name__ == "__main__":
    print(crear(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))


# --------------------------------------------------------------------------------------- un Calibre mínimo de muestra
LIBROS_CALIBRE = (  # (id, título, autor, año, serie, carpeta relativa, formato)
    (9001, "Capital humano: muestra de Ñawinchay", "Muestra", "1964", "Tesis de retornos", "Muestra/Capital humano (9001)", "PDF"),
    (9002, "Métodos de muestra", "Autora de Muestra", "2009", "Métodos de datafw", "Autora de Muestra/Metodos de muestra (9002)", "EPUB"),
    (9003, "Escolaridad, experiencia e ingresos de muestra", "Autor de Muestra", "1974", "Tesis de retornos",
     "Autor de Muestra/Escolaridad (9003)", "PDF"),
    (9004, "Econometría de muestra", "Docente de Muestra", "2020", "Econometría I", "Docente de Muestra/Econometria (9004)", "PDF"),
    (9005, "Datos de muestra", "Equipo de Muestra", "2023", "Métodos de datafw", "Equipo de Muestra/Datos (9005)", "EPUB"),
)


def calibre(db: Path) -> Path:
    """Una `metadata.db` mínima con el esquema que lee `lib/indice.py editorial` (libros, autores, series, formatos):
    los dos libros de muestra y tres más, con títulos inventados. Solo para pruebas y capturas."""
    import sqlite3

    db = Path(db)
    db.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(db)
    c.executescript("""
        create table books(id integer primary key, title text, path text, pubdate text, series_index real, author_sort text,
                           sort text, timestamp text, has_cover integer default 0);
        create table authors(id integer primary key, name text);
        create table books_authors_link(id integer primary key, book integer, author integer);
        create table series(id integer primary key, name text);
        create table books_series_link(id integer primary key, book integer, series integer);
        create table data(id integer primary key, book integer, format text, name text, uncompressed_size integer);
    """)
    series: dict[str, int] = {}
    for i, (b, titulo, autor, anio, serie, carpeta, formato) in enumerate(LIBROS_CALIBRE, 1):
        c.execute("insert into books values (?,?,?,?,1,?,?,?,0)", (b, titulo, carpeta, f"{anio}-01-01", autor, titulo, "2026-11-01"))
        c.execute("insert into authors values (?,?)", (i, autor))
        c.execute("insert into books_authors_link values (?,?,?)", (i, b, i))
        if serie not in series:
            series[serie] = len(series) + 1
            c.execute("insert into series values (?,?)", (series[serie], serie))
        c.execute("insert into books_series_link values (?,?,?)", (i, b, series[serie]))
        c.execute("insert into data values (?,?,?,?,0)", (i, b, formato, Path(carpeta).name))
    c.commit()
    c.close()
    return db
