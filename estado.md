---
tipo: estado
estado: activo
actualizado: 2026-11-22
---
# estado.md — nawinchay

El estado único del repo: lo hecho, lo que está en curso y lo pendiente, con fecha y dueño. Las decisiones vigentes
viven en [docs/decisiones.md](docs/decisiones.md).

## Hecho

| fecha | qué | dónde se ve |
|---|---|---|
| 2026-11-22 | **«Leyendo ahora» sin lo que está de paso y el menú de una fila** (decisiones §2.9, pedido del autor con capturas): los archivos fuera de la biblioteca que ya no están en su ruta o viven en Descargas o en una carpeta temporal van al estante «Archivos sueltos»; clic derecho en un libro: abrir, retirar de «Leyendo ahora» (vuelve al leerlo de nuevo), olvidar un suelto, mostrarlo en Dolphin, abrirlo en Okular | `tests/run.sh` (91); `capturar.py --libro ninguno --sueltos --menu-fila` |
| 2026-11-20 | **La pestaña «Plan» y la hoja de ruta de la obra** (pedido del autor): la obra entera por partes, sacadas del índice (`guia.ruta_de_lectura`), con su estado según dónde se lee, sus sesiones y «Planificar con la IA» (va a su comienzo y elige el plan sobre esa sección); debajo, las tareas del plan de la parte en curso (el plan sigue a la parte que se lee: cada sesión guarda su `posicion`), en grupos numerados; cada tarea con su manera de cumplirla (escribir aquí, ir al lugar, «Hacer con la Guía», su panel). La Guía queda para las técnicas y el prompt | `tests/test_mapa.py`; `docs/figuras/nawinchay-plan.png`; `studio/capturar.py --respuesta --panel plan` |
| 2026-11-19 | **El mapa de lo leído, en Biblioteca Studio** (`73b0e31`, su §9.16): el área Lectura dibuja los conceptos y relaciones de las sesiones guiadas, leídos de este diario con `nawinchay_app/mapa.py`, que pasa a ser **contrato** (no renombrar `mapa()`, `clave()` ni la forma de `estructura` sin acordarlo con biblioteca-studio) | `../biblioteca-studio/docs/figuras/biblioteca-studio-mapa-oscuro.png` |
| 2026-11-19 | **La respuesta de la IA como dato**: el prompt de la Guía pide al final un bloque ```yaml `nawinchay:` (lo captado, lo omitido, lo entendido distinto con su lugar, conceptos, preguntas, etiquetas y relaciones; `mapa.CIERRE`); `mapa.separar` lo valida y la sesión lo guarda en el diario (`estructura`); la ventana de lectura lo muestra en tarjetas o el texto completo | `tests/test_mapa.py`; `docs/figuras/nawinchay-tarjetas-ia.png`; `studio/capturar.py --respuesta` |
| 2026-11-19 | **El acabado de toda la ventana, al nivel de la barra de la selección** (el autor: «sorpréndeme»; sobre las piezas de gui-comun 4.2, `97d087b`): la barra de la selección pasa a `BarraFlotante`, `GrupoOpciones`, `OpcionColor` y `BotonCierre` (igual a la vista); la hoja del PDF es papel con sombra sobre una mesa (y las miniaturas); las tres cabeceras de la lectura a una misma altura, con selectores segmentados (Índice · Miniaturas, Una · Dos, los seis paneles del margen, Todas · Esta hoja, Biblioteca · Lectura); los conmutadores de la barra teñidos, no bloques del acento; lo elegido teñido con su marca (índice, estantes, técnicas, el libro abierto); los libros con lomo, avance a todo el ancho y cifras como `EtiquetaNivel`; «Para hoy» en tarjetas; las glosas como tarjetas del color de su intención con la nota escrita en su lugar y las acciones sin saltos; los paneles del margen con márgenes, «Temas» con su rótulo; `BotonPrincipal` en Fichar, Obra, Repaso, Pasadas y Guía; sin cierres rojos (búsqueda, Fichar, Definir, Nota, Ir); «Aa» flotante con muestras de fondo; la cinta con tirador y puntos de color; en el celular la hoja «Al ancho» y la barra ya no se cortan | `tests/run.sh` (81); `docs/figuras/nawinchay-acabado.png` (antes y después, claro y oscuro) |
| 2026-11-19 | **La barra de la selección, rediseñada** (lo pidió el autor: «mejorar visualmente estas opciones»): las intenciones como chips con su color y estado al pasar y al elegir, los grupos separados, los atajos en la ayuda emergente, un cierre discreto; claro, oscuro y celular | `tests/run.sh` (81); `docs/figuras/nawinchay-barra-anotar.png` (antes y después), `-barra-anotar-estados.png` (ratón, elegida y foco por teclado, comprobados con eventos reales), `-pdf-claro.png` |
| 2026-11-19 | **Lo que el autor encontró al usarlo** (decisiones §2.8): sin congelamientos con libros largos (el índice, «Obra», el repaso y las fichas de la Biblioteca), una glosa por pasaje al hacerla suya, seleccionar como en cualquier lector (arrastre en vivo, doble y triple clic), el menú de un resaltado al hacer clic, los bordes de los paneles arrastrables, el zoom, una o dos hojas y las miniaturas | `tests/run.sh` (81; `test_vista.py`, `test_raton.py`); `docs/figuras/nawinchay-pdf-menu-glosa.png`, `-dos-hojas.png`, `-miniaturas.png` |
| 2026-11-19 | **La Guía, más técnicas y desde la selección** (decisiones §2.7): revisar lo subrayado, palabras desconocidas (con las buscadas en «Definir») y leer en inglés u otra lengua (reconoce el inglés); el botón «Guía» de la barra de la selección y Anotar › Guía (Ctrl+Alt+E explica) | `tests/test_guia.py` |
| 2026-11-19 | **La Guía probada con obras reales** (Dunlosky, la Ley 26889, Solé) en una IA sin contexto: «hoja N» cuando el PDF no trae páginas impresas, sin el guion blando y un párrafo por artículo de una norma (decisiones §2.6) | `tests/test_guia.py`; `prompts/docs/historial/pruebas/2026-11-19-lectura-guiada/` |
| 2026-11-19 | **La lectura guiada por prompt** (decisiones §2.6): la pestaña «Guía» (Ctrl+Alt+6) con el tipo de documento (sugerido por el título, recordado por libro), doce técnicas de antes, durante y después de leer y la unidad (pasaje, hoja, sección del índice o capítulo, obra) numerada por párrafos; «Copiar el prompt» (Ctrl+Alt+G) de `prompts/15 lectura guiada` (prompts d9e6fe3: las técnicas y los perfiles, con fuentes leídas), «Pegar lo de la IA», las sesiones en el diario y «Lo que sigue» hacia Glosas, Pasadas, Obra o Repaso | `tests/run.sh` (71; `tests/test_guia.py`); `docs/figuras/nawinchay-guia.png` |
| 2026-11-19 | **El autor aprobó la maqueta; fase 5: la maqueta entera** (decisiones §2.5). La Biblioteca de tres columnas: estantes con su cifra (Leyendo ahora, Por fichar, Para repasar hoy, Leídos, Toda la biblioteca), colecciones de Calibre y carpetas de Markdown; cada libro con su tapa, clave, avance aquí y en el lector que va delante («Seguir ahí»), horas, subrayados y lo que queda sin ficha; «Para hoy» (repaso, por fichar, muestra C14.3, ficha de obra a medias, sin clave); buscar en la biblioteca, en lo subrayado y en las fichas. En la lectura: «Ajustar al ancho», buscar en el libro (Ctrl+F), «Aa» (fuente, tamaño, interlineado, columna, fondo papel, tema o sepia), la intención elegida (Ctrl+H), el índice del PDF por títulos y la barra de estado de la base. En el celular, la barra de abajo. Con los datos reales, en solo lectura: 29 leyendo, 117 por fichar, 9 tarjetas para hoy | `tests/run.sh` (59); `docs/figuras/nawinchay-biblioteca-{claro,oscuro,celular}.png`, `-buscar-claro.png`, `-celular-sepia.png` |
| 2026-11-19 | **El contrato con la base de lectura, completo** (decisiones §2.4; biblioteca-studio §9.14, `705475a`): `nawinchay` registrado como origen; la posición del EPUB (`pos0`/`pos1` con fin exclusivo, como KOReader, y la cita) viaja al volcar y vuelve a KOReader por la vuelta de Biblioteca Studio; lo de KOReader se ubica por sus xpointers. Cotejado con los tres resaltados reales de KOReader en EPUB | `tests/run.sh` (50); `python3 -m pytest tests/lectura_base` en biblioteca-studio (53) |
| 2026-11-19 | **Fase 4: Markdown, horas de todos los lectores y diccionario.** Markdown con el motor de flujo (índice de títulos, reubicación por cita tras editar); la pestaña «Lectura» (horas, sesiones, días y páginas por hora del libro en cada lector; 12 semanas de toda la base); «Definir» con los StarDict de KOReader o, sin ellos, el DLE y Wikipedia | `tests/run.sh` (47); `docs/figuras/nawinchay-markdown.png`, `-lectura.png`, `-definir.png` |
| 2026-11-19 | **Fase 3: pasadas, ficha de obra y repaso.** Pasadas con cronómetro (C3.4) en el diario; la ficha de obra de Yachay por la base y `ficha-a-yachay` (simula; 409 sin pisar; palabras propias, corta o copiada); el repaso Leitner de las fichas del libro con `lib/repaso.py` | `tests/test_estudio.py` (Yachay con cliente falso); `docs/figuras/nawinchay-pasadas.png`, `-obra.png`, `-repaso.png` |
| 2026-11-19 | **Fase 2: fichar, citar y la IA con origen.** Ficha textual o de paráfrasis con página impresa por `lib/consulta.py nueva_ficha` (simula; cotejo con el PDF; enlazada a su glosa); `\parencite[p.~N]{clave}`; el paso «paráfrasis» de los prompts y `origen: llm`. Probado con un libro y un escrito reales en simulación: «verificada_script» en 0,5 s, nada escrito | `tests/test_fichar.py`; `docs/figuras/nawinchay-fichar-oscuro.png` |
| 2026-11-19 | **Fase 1: leer PDF y EPUB y anotar en la base de lectura.** Biblioteca (en curso en cualquier lector, abiertos aquí); PDF por QtPdf con su página impresa; EPUB por el motor de flujo con xpointers de KOReader; cinco intenciones, nota, copiar con página; el margen de glosas de todos los lectores; la cinta; progreso y sesiones; el diario del libro y el volcado a la base (simulado antes, con el respaldo de la puerta). Sin tocar biblioteca-studio (decisiones §1.3) | `tests/run.sh` (29); `docs/figuras/nawinchay-*.png`; probado con libros reales sobre una copia de la base (un PDF con 14 glosas de los cuatro lectores, un EPUB con 8 de KOReader) |
| 2026-11-19 | **Nace Ñawinchay**: auditoría de KOReader, Okular, Zotero, Yachay «Leer», la base de lectura y la norma del flujo; propuesta y maqueta (claro, oscuro, celular), aprobadas por delegación del autor para su revisión | `docs/propuesta.md`, `docs/maqueta.html` |

## En curso

Nada.

## Por hacer

- 2026-11-19 · dueño: **el autor** · usar la pestaña Guía con un libro real y un chat de IA (el plan, párrafo a párrafo y recordar sin mirar, al menos) y anotar aquí lo que no convenza; las técnicas aún no se probaron con un modelo real.
- 2026-11-19 · dueño: **el autor** · revisar el nombre y la propuesta (aprobados por delegación; la maqueta ya la aprobó
  él) y usarlo con libros reales: `/usr/bin/python3 ~/Documents/nawinchay/studio/main.py`. Lo que no convenza se anota aquí.
- 2026-11-19 · dueño: **el autor** · la primera vuelta real de un EPUB a KOReader: anotar algo aquí en un EPUB que
  KOReader ya abrió, volcar, cerrar KOReader y `python3 ~/Documents/biblioteca-studio/lectura_base/main.py exportar
  koreader` (simula; con `--aplicar` escribe), y abrir el libro en KOReader para ver el resaltado en su lugar.
- 2026-11-19 · dueño: director, con la sesión de Yachay · que `POST /lector/{id}/resaltados` acepte `origen=nawinchay`
  (hoy solo propio, koreader, zotero, okular): lo que solo vive aquí no llega a Yachay.
- 2026-11-19 · dueño: **el autor** · probar con lo real lo que las pruebas vieron sobre muestras: fichar en un escrito
  suyo (la simulación ya cotejó bien con un libro real), «Llevar a Yachay» una ficha de obra (necesita el token de los
  studios en el llavero), el repaso de un libro con fichas, y copiar diccionarios StarDict en
  `~/.config/koreader/data/dict` si quiere definir sin red.
- 2026-11-19 · dueño: director, con la sesión de Yachay · que la API exponga las pasadas (hoy solo en el diario de
  Ñawinchay) y que acepte `origen=nawinchay`.
- 2026-11-19 · dueño: director · la muestra C14.3 desde el lector (hoy en Biblioteca Studio) y «Corregir…» una ficha
  ya hecha desde su glosa (`lib/consulta.py guardar_ficha`).
- 2026-11-19 · dueño: director · la prueba del cambio de claro a oscuro en vivo, aislada (HOME, `kdeglobals` y bus
  propios), como en los demás studios; las capturas ya salen en los dos esquemas.

## Futuro

- Fase 5 (propuesta §6): exportar en W3C Web Annotation y una copia anotada del PDF (nunca el original de Calibre);
  buscar en toda la biblioteca; con `python3-pyside6.qtwebenginequick`, EPUB de maquetación fija y MathML.
