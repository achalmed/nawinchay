---
tipo: readme
estado: activo
actualizado: 2026-11-19
---
# studio/ — la ventana de Ñawinchay

<!-- suite:inicio -->
**Suite `nawinchay`** · objetivo *biblioteca* · estado *activo* · python · interfaz gui

El lector del ecosistema (QML + Kirigami sobre gui-comun 4.x): PDF por QtPdf con su página impresa y EPUB sin convertir por un motor de flujo propio; anotar con las cinco intenciones de Yachay; el margen con las glosas de todos los lectores (KOReader, Zotero, Okular, Yachay) y la cinta de la lectura; lo anotado, el progreso y las horas van a la base de lectura de biblioteca-studio como origen nawinchay.

- Escribe en: archivos · simula por defecto: no
- Depende de: /usr/bin/python3 con PySide6 del sistema (python3-pyside6.qtpdf y compañía) y Kirigami (qml6-module-org-kde-kirigami, qml6-module-qtquick-pdf), gui-comun 4.x (módulo QML GuiComun; QApplication para los diálogos de KDE), biblioteca-studio/lectura_base (base.importar, el único escritor de la base de lectura)
- Nota: Anotar escribe al instante en el diario del libro (~/.local/share/nawinchay, fuera de los repos); la base de lectura se escribe solo por base.importar de biblioteca-studio, simulado antes y con el respaldo de la puerta (15 s después del último cambio, al cerrar el libro, o con Ctrl+Intro tras confirmar; F5 simula). Nunca escribe en el libro, en Calibre ni en Zotero.

Comandos:

```bash
main.py [libro.pdf|libro.epub]
main.py --smoke
../install.sh
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-11-19); no se edita a mano.</sub>
<!-- suite:fin -->

QML + Kirigami sobre gui-comun 4.x, con `/usr/bin/python3`. `main.py` no tiene lógica: la aplicación se arma en
`nawinchay_app/aplicacion.py`.

| archivo | qué es |
|---|---|
| `main.py` | punto de entrada (`[libro]`, `--smoke`, `--instalar-lanzador`) |
| `capturar.py` | capturas de la documentación sobre los libros de muestra, con datos temporales |
| `nawinchay_app/aplicacion.py` | controladores, acciones, menús y atajos; carga `nawinchay_app/qml/Main.qml` |
| `nawinchay_app/entorno.py` | `core/env.py`, la base de lectura de biblioteca-studio y la carpeta de datos |
| `nawinchay_app/motor_pdf.py` | el PDF por QtPdf: página impresa, índice por títulos, selección y rectángulos, buscar y reubicar un pasaje, y la hoja como texto corrido con su mapa de vuelta (`fluida`, §2.15) |
| `nawinchay_app/motor_epub.py` | el motor de flujo: EPUB → HTML de `QTextDocument`, índice, xpointers, cita |
| `nawinchay_app/anotaciones.py` | el libro, el diario, el volcado a la base y las glosas de todos los orígenes |
| `nawinchay_app/estantes.py` | la Biblioteca sin Qt y solo leyendo: estantes, filas, «Para hoy» y buscar (Calibre, base, escritos, repaso) |
| `nawinchay_app/motor_markdown.py`, `fichado.py`, `estudio.py`, `diccionario.py` | Markdown; fichar por la puerta; pasadas, ficha de obra y repaso; StarDict |
| `nawinchay_app/guia.py` | la lectura guiada sin Qt: técnicas y perfiles (los prompts de `prompts/15 lectura guiada`), la unidad numerada por párrafos, el paquete y las sesiones en el diario |
| `nawinchay_app/voz.py` | la voz sin Qt: trocear el capítulo en frases (con las abreviaturas del español académico, para no cortar mal y para que el motor no las destroce) y la máquina de reproducción |
| `nawinchay_app/muestra.py` | el PDF (con índice), el EPUB y el Markdown de muestra (texto propio) y un Calibre de muestra |
| `nawinchay_app/controladores/` | `Biblioteca`, `Lector` (el libro abierto), `Fichador`, `Estudio`, `Guia`, `Estadisticas`, `Definidor` y `Voz` (leer en alto, con el motor tras `MotorQt` para poder probarla con uno falso) |
| `nawinchay_app/qml/` | `Main.qml` y `componentes/` (Biblioteca, FilaLibro, ParaHoy, Lectura, BarraLectura, AjustesLectura, AjustesVoz, LectorPdf, LectorFlujo, los paneles del margen, BarraAnotar, CintaLectura, diálogos) |
