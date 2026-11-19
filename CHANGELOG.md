# CHANGELOG — nawinchay

Formato de [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Unreleased]

### Changed

- 2026-11-19 · La barra de la selección, rediseñada con el tema: las cinco intenciones son chips con su color en un pozo
  propio (la elegida para Ctrl+H, rellena y con borde; las demás se tiñen al pasar el ratón), las acciones aparte, el
  cierre es una X monocroma y discreta, y cada ayuda emergente dice su atajo. Se ajusta al ancho: con texto, solo
  iconos o, en el celular, las intenciones arriba y las acciones abajo.
- 2026-11-19 · La barra, comprobada con ratón, teclado y clic sobre la muestra (claro y oscuro): el menú «Guía» se abre
  hacia arriba (abría hacia el borde de la ventana), el foco por teclado es un borde doble del color de la intención
  (el de foco de Lliphi es rojo y parecía la Duda), la elegida también responde al ratón y su ayuda dice «también con
  Ctrl+H».

### Added

- 2026-11-19 · Lo que el autor encontró al usarlo: seleccionar como en cualquier lector (arrastre en vivo, doble y triple
  clic), el menú de un resaltado al hacer clic, los bordes del índice y del margen arrastrables (F9, F8), el zoom del PDF
  (al ancho, la hoja entera, porcentajes), una o dos hojas y las miniaturas; todo se recuerda.

### Fixed

- 2026-11-19 · Se congelaba con libros largos: el índice del PDF se rearmaba por cada fila en cada movimiento (unos
  0,9 s cada vez con 900 hojas); «Obra» extraía de golpe el texto del libro entero al abrir; el repaso leía en la ventana
  las fichas de los escritos; la Biblioteca las releía al abrir y cerrar cada libro (ahora en caché por carpeta).
- 2026-11-19 · «Hacerla mía» duplicaba la glosa: ahora no repite, el margen junta el mismo pasaje de todos los lectores y
  el diario limpia las repeticiones al abrir. Lo de otro lector muestra su página impresa («p. 45», no «hoja 46»).
- 2026-11-19 · La Guía, más técnicas: revisar lo subrayado, palabras desconocidas (con las buscadas en «Definir») y leer en
  inglés u otra lengua (reconoce el inglés); el botón «Guía» de la barra de la selección y Anotar › Guía (Ctrl+Alt+E).
- 2026-11-19 · La lectura guiada por prompt: la pestaña «Guía» (Ctrl+Alt+6) con el tipo de documento, doce técnicas de
  antes, durante y después de leer y la unidad (pasaje, hoja, sección o capítulo, obra) numerada por párrafos; «Copiar el
  prompt» (Ctrl+Alt+G) de `prompts/15 lectura guiada`, «Pegar lo de la IA» y las sesiones en el diario; «Lo que sigue»
  hacia Glosas, Pasadas, Obra o Repaso.
- 2026-11-19 · Fase 5, la maqueta aprobada por el autor: la Biblioteca con estantes, colecciones, «Seguir ahí», «Para
  hoy» y buscar en la biblioteca, en lo subrayado y en las fichas; buscar en el libro (Ctrl+F); «Aa»; la intención
  elegida (Ctrl+H); el índice del PDF por títulos; la barra de estado de la base; la barra de abajo en el celular.
- 2026-11-19 · El contrato con la base de lectura: la posición del EPUB (`pos0`/`pos1` como KOReader y la cita) viaja
  al volcar y vuelve a KOReader por Biblioteca Studio; lo de KOReader se ubica por sus xpointers.
- 2026-11-19 · Fase 4: Markdown con el motor de flujo; la pestaña «Lectura» (horas de todos los lectores); «Definir»
  con StarDict o la web.
- 2026-11-19 · Fase 3: pasadas con cronómetro; la ficha de obra con Yachay (simula, 409 sin pisar); el repaso Leitner.
- 2026-11-19 · Fase 2: fichar textual y de paráfrasis con página cotejada por la puerta de biblioteca-studio; copiar la
  cita para LaTeX Studio; la paráfrasis de la IA con su origen.
- 2026-11-19 · Fase 1: leer PDF (QtPdf, página impresa) y EPUB (motor de flujo, xpointers de KOReader); anotar con
  cinco intenciones y nota; el margen de glosas de todos los lectores de la base de lectura; la cinta de la lectura;
  progreso y sesiones; el diario del libro y el volcado a la base como origen `nawinchay` (simulado antes, con el
  respaldo de la puerta); la biblioteca (en curso y recientes); el lanzador del menú con los tipos PDF y EPUB.
- 2026-11-19 · La propuesta, la maqueta y las decisiones de nacimiento.
