# CHANGELOG — nawinchay

Formato de [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Unreleased]

### Added

- 2026-12-02 · **Escribir a mano el porqué de una obra de la mesa** («Escribir el porqué…», en el menú de cada libro):
  el diálogo abre con el porqué que ya tiene —heredado o propio—, y guardarlo vacío lo quita. Hacía falta para las
  obras que ningún escrito declara todavía, que no tienen de dónde heredarlo. Un porqué escrito a mano deja de ser
  prestado, así que el aviso de procedencia desaparece de esa fila.

- 2026-12-02 · **La fila dice de qué trabajo salió el porqué de una obra**: una mesa hereda el porqué que ya estaba
  escrito en el manifiesto de algún escrito, y cuando viene de un trabajo distinto de aquel al que la mesa sirve, la
  fila lo dice con su título. Sin eso, «apartados 8» —escrito en una monografía de genética— se lee como el porqué de
  una mesa de derechos de estudiantes. Una mesa armada del catálogo no sirve a ningún escrito, así que marca todos
  los porqués que heredó.
- 2026-12-02 · **Una mesa que no se puede leer se muestra rota** en vez de desaparecer de la columna: con cero obras
  y su error en el detalle, igual que la obra que le falta a una mesa.

- 2026-12-02 · **Crear y editar una mesa de trabajo desde el lector**: «Nueva mesa de trabajo…» (Archivo), «Añadir a
  una mesa» y «Quitar de esta mesa» en el menú de cada libro, y borrar una mesa con su confirmación, que dice que los
  libros, las fichas y lo subrayado no se tocan. Escribe solo por `lib/mesas.py` de biblioteca-studio —su única
  puerta— y simula antes de aplicar: si el plan no sale limpio no se escribe nada y se dice por qué. El tipo se elige
  al crearla, que es lo que decide en qué grupo de la columna cae.

- 2026-12-02 · **Las mesas de trabajo, agrupadas por tipo** («quiero poder agrupar por tipo, monografías, leyes,
  tesis… y no estoy viendo de las leyes»): la columna separa Tesis, Monografías, Ensayos, Artículos, Informes,
  Libros, **Leyes** y Lecturas según el tipo que declara cada escrito o cada mesa —no la carpeta en que vive—, y los
  grupos van por su mesa más reciente, así que el tipo en que se está trabajando queda arriba.
- 2026-12-02 · **Las dos columnas de la Biblioteca se ajustan** («quiero poder ajustar estas dos columnas»): la de
  los estantes y la de «Para hoy» se arrastran por su borde y recuerdan su ancho entre sesiones, como los paneles de
  la lectura. Y la entrada de un estante enseña en una ayuda emergente su título entero y su detalle, que con la
  columna estrecha salían cortados.

### Fixed

- 2026-12-02 · **Los grupos de mesas salían partidos en dos** cuando dos empataban en fecha (todas las mesas
  guardadas llevan la del día en que se tocaron): sus entradas se intercalaban («Leyes · Monografías · Leyes ·
  Monografías») y el mismo rótulo aparecía dos veces. Los grupos se ordenan ahora antes que las entradas.

- 2026-12-01 · **Las mesas que el autor guarda él mismo** (`mesa:<nombre>`, grupo «Mesas guardadas»): las que arma a
  mano para lo que estudia antes de que sea el manifiesto de ningún escrito (las normas de un proyecto de ley, por
  ejemplo), con la misma fila que las de un escrito. Una mesa guardada que repite obra por obra lo que su escrito
  declara **no** se lista aparte —sería la misma lista con dos nombres—; el escrito dice «con mesa guardada». Se
  lista la que dice algo distinto, y entonces dice en qué («10 obras · 10 de las 18 fuentes de su escrito»). Una
  mesa que no sirve a ningún escrito no habla de fichas: no hay dónde contarlas.

### Fixed

- 2026-12-01 · **La mesa pedida con `--mesa` se perdía si la biblioteca se releía mientras se leía**: se descartaba
  con la primera lectura que no la tuviera —la vieja— y, encima, avisaba de que no existía. Ahora sobrevive mientras
  quede otra lectura en camino, y el aviso solo sale cuando ya no viene ninguna.

- 2026-12-01 · **La mesa de trabajo de un escrito** (`escrito:<proyecto>` en la columna de la izquierda): las fuentes
  que un escrito declara en su manifiesto, **en el orden en que se armó la mesa** —no alfabético ni por última
  lectura—, con el porqué de cada una delante del detalle, y cada una abriéndose en el lector con un clic: sin
  buscar libro por libro por número o por autor, y sin abrir Calibre ni Zotero. Lo que le falta a la mesa se ve,
  atenuado: la obra declarada que el índice ya no tiene, la que todavía no está catalogada y la que está en la
  biblioteca sin archivo; lo que aquí no se lee (una nota de prensa guardada en `.zip`) se abre con su aplicación.
  La resuelve biblioteca-studio y solo se lee: ni una escritura en ninguna base. `--mesa <proyecto>` arranca la
  ventana en una mesa, por su proyecto o por lo que la nombre sin ambigüedad.

### Fixed

- 2026-11-30 · **La hoja del PDF volvía sola a su sitio al desplazarla** («el scroll del PDF es muy lento, debe tener
  la velocidad que tiene Okular»): al ir a una hoja se la ancla mientras la vista se asienta, y ese plazo se
  reiniciaba con cada medida de QtPdf, que en un libro largo no para; así la rueda movía la hoja 72 px en la primera
  muesca y ni uno más (medido con 108 hojas). Ahora el plazo se cuenta desde que se ancló y cualquier gesto —la rueda,
  el arrastre— suelta el ancla. De paso, la rueda se atiende antes que el Flickable y mueve un cuarto de la vista por
  muesca en lugar de un 10 %; el desplazamiento fino del trackpad se le sigue dejando a él.
- 2026-11-30 · **Ctrl+rueda acercaba y desplazaba a la vez** («no me deja hacer el zoom con Ctrl y la rueda»): el
  evento lo tomaba también el Flickable, y al cambiar la escala la vista saltaba al principio de la hoja. Ahora el
  zoom se queda el evento y vuelve a lo que se estaba mirando: acercar y alejar deja la hoja y el renglón donde
  estaban.

- 2026-11-30 · **Leyendo en paralelo, desplazar el papel no llevaba el texto** (lo encontró el autor con el Manual de
  técnica legislativa del Congreso): el papel llegaba al índice y el texto seguía en la hoja 1, que es la portada y
  está vacía, así que media ventana quedaba en gris. Mandaba el texto y solo el texto. Ahora manda la vista que
  recibe el gesto y la otra la sigue, de hoja y de renglón; mientras una manda, la otra calla 400 ms, que es lo que
  impide que se empujen. La vuelta —de una altura del papel a un renglón del texto— va por el mismo anclaje que la
  ida, partiendo el texto en dos, porque preguntar «qué hay en este punto» solo funciona si el punto cae justo sobre
  un renglón (de seis alturas de una hoja de muestra, contestó una).
- 2026-11-30 · **Abrir un libro tardaba más de un minuto** (lo comparó el autor con Okular, que abre al instante):
  75 s con un PDF de 108 hojas, de los cuales 58 s eran cargar el QML. No era el PDF (abrirlo cuesta 7 ms), sino que
  la ventana se armaba entera al nacer —las dos vistas, los siete paneles del margen y otro juego de los siete en el
  cajón del celular— y varios de esos paneles preguntan al disco al nacer, compitiendo con el hilo que lee la
  biblioteca. Ahora el margen arma el panel que se está viendo (los demás, al elegirlos), el cajón arma el suyo
  cuando hace falta y la vista Lectura se arma con el primer libro. Medidas las dos versiones alternadas, tres
  corridas de cada una, cargar la interfaz pasa de 30,2 · 24,8 · 22,7 s a **10,6 · 13,2 · 11,7 s**; sin libro, el
  proceso entero pasa de 24-26 s a 8,4 s.

### Added

- 2026-11-28 · **La hoja del PDF y su texto, lado a lado** («Ambas» en el conmutador, Ctrl+Mayús+T): se lee por el
  texto corrido, con «Aa», voz y enfoque de línea, mientras se mira la hoja impresa, que es por donde se cita. Las dos
  van juntas solas porque las dos enseñan la misma hoja; el borde entre ellas se arrastra y el reparto se recuerda.
- 2026-11-28 · **Leyendo en paralelo, la hoja acompaña al texto renglón a renglón**: al avanzar el texto, el papel
  se coloca para dejar ese mismo renglón a la misma altura. Manda el texto; el papel se puede desplazar a mano
  para mirar alrededor y el siguiente movimiento del texto lo vuelve a colocar.

### Fixed

- 2026-11-28 · **Pedir por una posición que ya no existe reventaba el anclaje** (`IndexError`): al pasar a una
  hoja más corta, la vista podía pedir todavía por una posición de la anterior. Es el mismo camino por el que se
  guarda una glosa hecha sobre el texto.
- 2026-11-28 · **La voz tartamudeaba y se iba sola libro adelante** al mover el enfoque mientras leía (lo vio el autor
  en la hoja 334 de su macroeconomía: «empezó a hablar como disco rayado y a leer todo sin parar»). Al reiniciar la
  lectura se corta la frase en curso, pero speechd avisa del corte **tarde**, cuando ya suena la nueva: ese aviso se
  tomaba por «la frase acabó sola», se pasaba a la siguiente, el reinicio volvía a cortar y cada corte fabricaba el
  aviso siguiente. Ahora una frase solo cuenta como terminada si llegó a sonar.
- 2026-11-28 · **El encabezado del libro se colaba pegado al texto** (lo vio el autor en una macroeconomía de 864
  hojas: «14 / Macroeconomía los efectos de la deuda pública»). Se detectaban solo los encabezados que se repiten
  **tal cual**, mirando las 30 primeras hojas; en un libro largo esas son portada, créditos e índice, y además el
  encabezado alterna entre pares e impares y cambia con cada capítulo. Ahora la señal principal es que **un encabezado
  lleva el número impreso de su propia página** y un separador, y la red de los repetidos muestrea hojas repartidas por
  todo el libro. Comprobado en tres PDF: 1 631 frases, ninguna mal anclada.
- 2026-11-28 · Una selección sobre el texto corrido iba del primer carácter al último, así que se tragaba lo que se
  hubiera descartado en medio (el eje de años de un gráfico salía dentro del pasaje). Ahora va por tramos seguidos.
- 2026-11-28 · **El enfoque de línea empieza arriba y avanza al leer**: se mueve con ↑ y ↓, con los dos botones o
  poniéndolo de un clic donde se quiera; al llegar al borde corre la hoja. Con ← y → se pasa de hoja.
- 2026-11-28 · **La lectura en voz alta empieza donde está el enfoque** y lo sigue: moverlo con ↑↓, con los botones
  o de un clic lleva allí la voz. Antes «Leer» arrancaba en el principio del capítulo —en un PDF leído como texto
  siempre, porque la posición guardada va por fracción y es del EPUB—, así que la voz se quedaba leyendo arriba
  mientras el enfoque bajaba.
- 2026-11-28 · **Los botones ↑↓ de la banda desaparecían al bajar por la hoja**: llevaban sumado el desplazamiento,
  como los velos, pero cuelgan de la vista y no del contenido, así que se iban de la pantalla. Además se apartan del
  carril de la barra de desplazamiento, donde se solapaban con ella.
- 2026-11-28 · **Un solo ↓ movía la banda más de un paso** cerca del final de la hoja: se desplazaba la vista un paso
  y *además* se pegaba la banda al borde. Ahora el paso se cuenta en el contenido y la hoja corre solo lo justo.
- 2026-11-28 · **El enfoque se quedaba arriba mientras la voz seguía leyendo abajo** (lo vio el autor en la hoja 15 de
  su Mankiw): la voz movía **solo la vista** para dejar su frase dentro de la banda, y eso falla en cuanto no queda
  desplazamiento —el final de un capítulo, o cualquiera más corto que la ventana—. Ahora, mientras la voz habla, es la
  banda la que va a la frase que suena, con la vista centrada en ella, y crece si la frase es más alta que las líneas
  elegidas, para no dejar bajo el velo parte de lo que se está diciendo. Lo comprueba `tests/pilotar_banda.py --voz`,
  que pilota la ventana con un motor de voz falso.
- 2026-11-28 · **Las flechas del enfoque no hacían nada hasta que se hacía clic en el texto**: `Keys.onPressed` solo
  salta en quien tiene el foco activo, y en el lector nadie lo pedía. Ahora la vista nace con el foco y, al encender el
  enfoque, el teclado se lo queda el texto. Lo comprueba una prueba que pilota la ventana con teclas de verdad
  (`tests/pilotar_banda.py`), y `capturar.py --banda N` baja la banda para que la figura muestre los dos velos.

- 2026-11-28 · **El enfoque de línea se quedaba al fondo de la vista** (lo encontró el autor leyendo una macroeconomía
  de 864 hojas en modo texto): la banda seguía al ratón, y esa posición no descuenta el desplazamiento, así que al bajar
  por un libro largo el valor crecía y el recorte la clavaba abajo. La banda ya no sigue al ratón: se queda quieta y el
  texto pasa por ella con dos flechas, como en el Lector inmersivo; cuando la voz habla, es la vista la que se mueve
  para dejar la frase dentro de la banda.

### Added

- 2026-11-28 · **La hoja de un PDF, leída como texto** (decisiones §2.15): un conmutador «Hoja · Texto» (Ctrl+T) muestra
  la hoja como texto que fluye, y entonces valen «Aa», la voz y el enfoque de línea también en PDF. **No convierte nada
  ni toca el archivo**: lo que se selecciona vuelve a sus rectángulos de la hoja (`Pdf.fluida` lleva un mapa a los
  índices crudos y `seleccion_por_indice` hace el resto), así que una glosa hecha leyendo el texto se guarda igual que
  una hecha sobre la hoja y se sigue citando por página impresa; y al revés, lo anotado en la hoja se ve en el texto.
  Para que se lea de corrido, `fluida` une los renglones que no cierran frase, repara las palabras partidas (U+FFFE) y
  quita encabezados, pies y folios repetidos. La voz dejó de saber de formatos: encadena `unidad`/`unidades`, que son
  el capítulo o la hoja, así que al acabar una hoja sigue sola en la siguiente.

### Fixed

- 2026-11-28 · `Pdf.buscar` no encontraba un pasaje cuando una palabra quedaba partida al final del renglón:
  `_normalizar_con_mapa` no saltaba el guion de corte de QtPdf (U+FFFE), solo el `-` de toda la vida. Afectaba también
  a las glosas que llegan de otros lectores.

### Added

- 2026-11-28 · **El Lector inmersivo** (decisiones §2.14), en tres piezas. **Leer en voz alta** el libro de flujo con el
  pasaje resaltado mientras suena: menú «Voz», controles en la barra (frase anterior, leer o pausar, frase siguiente,
  callar), «Leer» en la barra de la selección, F7 y Mayús+F7, la voz y la velocidad en su flotante, y al acabar el
  capítulo sigue en el siguiente. Se resalta la **frase**, no la palabra, porque `speechd` no declara
  `WordByWordProgress` ni emite `sayingWord`; y la pausa la hace Ñawinchay, porque la de speechd corta la locución.
  **Enfoque de línea** de una, tres o cinco líneas, que sigue a la voz mientras habla y al ratón cuando calla.
  **Espaciado de letras y de palabras** en «Aa», y las fuentes de legibilidad (Andika, Atkinson Hyperlegible,
  OpenDyslexic, Lexend) ofrecidas si están instaladas.

### Fixed

- 2026-11-28 · `_quitar_fondos` se caía (SIGSEGV) al despintar un documento con muchos fragmentos pequeños: escribía
  mientras recorría los fragmentos del `QTextDocument`, y eso invalida el recorrido. Ahora apunta primero y despinta
  después. No saltaba con las glosas, que dejan pocos fragmentos; sí con el pasaje de la voz.

### Added

- 2026-11-24 · La ronda intercalada de la técnica 15: abierta una evaluación de un curso que se toma, el paquete trae lo
  que falló quien lee en las tres evaluaciones anteriores del mismo curso (lo omitido y lo entendido distinto de sus
  sesiones guardadas), para que la IA lo mezcle sin decir de qué módulo es.

### Fixed

- 2026-11-24 · Lo que dejó probar los prompts con una IA sin contexto (fase 6): el paquete de una evaluación dice la
  modalidad del curso y avisa que el material del módulo no viene, para que la IA indique el módulo y el tema en vez de
  escribir «pendiente» en cada fila.
- 2026-11-24 · Al fichar un pasaje de un módulo de un curso que se toma, ese curso va primero y queda propuesto como
  destino («el curso de esta obra»), salvo que el último destino elegido ya use el libro.
- 2026-11-24 · Lo que salió de estudiar un curso como un estudiante (prueba en vivo con Econometría I de CAF y el curso
  presencial de la UNI): la obra breve (una práctica de dos hojas) va entera a la IA y no como «índice y comienzo»;
  la técnica 15 toma la evaluación entera; «Documento» dice «es de un curso que toma» cuando el perfil sale del curso;
  en una evaluación, «Clave para citar» ya no dice «sin clave»; las bases que no están en el acervo no van al prompt
  ni encienden el botón de Datafw Studio.

### Added

- 2026-11-24 · «Copiar la clave del curso»: la solución de la evaluación abierta, como texto, para pegarla después de
  responder sin mirar. El estante de un curso presencial lista todos los archivos de sus sesiones (un libro de Excel
  se abre con su aplicación) y, aparte, su sesión resuelta.
- 2026-11-23 · En «Cursos que tomo», bajo cada módulo, el enunciado de su práctica o su examen (de la sección de
  evaluaciones de docencia, que core encuentra por la serie del curso), con «con solución» si el expediente la trae;
  un curso sin módulos en Calibre muestra sus evaluaciones. Abierta una de ellas, la Guía la reconoce (perfil 27) y
  dice que la clave del curso está aparte. El estante cuenta las evaluaciones y cuántas bases están en el acervo.
- 2026-11-23 · **Estudiar un curso que se toma, de cualquier modalidad** (plan «aprender y enseñar», fase 2): el
  estante «Cursos que tomo» (cada `curso-tomado.yml` de `notas/40-cursos-y-formacion/`, por `core`), con sus módulos en
  el orden del curso y su avance de la base de lectura (los de un curso presencial, los documentos de sus sesiones);
  en la Guía, la técnica «Estudiar con las evaluaciones del curso» (`15/15`) y el perfil «Material de un curso tomado»
  (`15/27`), elegido solo cuando la obra es un módulo, con el curso, el módulo, sus evaluaciones y sus bases en el
  paquete; y «Sus bases en Datafw Studio», que lo abre con las bases del módulo como ejercicio. Las fichas pueden ir
  a un curso y su repaso es la misma cola (`consulta.py destinos`).

### Changed

- 2026-11-23 · El bloque `nawinchay:` de la respuesta lo saca el lector común de lo pegado (`prompts/scripts/pegado.py`,
  por `core`): un valor con dos puntos sin comillas ya no hace perder el bloque entero; se lee y se avisa.
- 2026-11-23 · El ciclo con la IA usa el módulo común de `core` (`core/py-common/ia_externa.py`): el repo de prompts, la
  traducción y una sola forma del bloque `origen` en la sesión, la ficha y lo importado del cuaderno. Al copiar un prompt
  que declara datos sensibles (estudiantes, despacho, personales), la Guía y Fichar lo avisan (control C12.3).

### Added

- 2026-11-22 · Probado en la ventana con el cuaderno real (22 de 22 pasajes ubicados y seleccionables): cada pasaje
  importado lleva su propia afirmación (la frase de antes de la cita, la parte entre «·», la celda de la tabla), no la
  línea entera; y al fichar de un PDF sin páginas impresas la «Página impresa» queda vacía con un aviso, en vez de tomar
  la hoja por página (decisiones §2.13).

- 2026-11-22 · Probado con un cuaderno real: «Para un cuaderno de Gemini Notebook» da dos piezas, «Instrucciones del
  chat» (técnica y perfil condensados, hasta 10 000 caracteres, para ⋮ › Configure Chat › Custom) y «Copiar la pregunta»
  (la entrada, hasta 3 700: la caja del chat no admite más de unos 3 750); el panel recuerda de qué técnica son las
  instrucciones del chat. Sin páginas impresas en el PDF ya no salta «la IA dijo p. N» en cada pasaje, y «Ir» selecciona
  también los pasajes con guion de corte o que siguen en la hoja siguiente (decisiones §2.12).

- 2026-11-22 · Con un cuaderno de Gemini Notebook (antes NotebookLM), en la pestaña Guía: «Para un cuaderno de Gemini
  Notebook» copia el prompt sin el texto de la unidad y pidiendo el pasaje literal de cada afirmación entre «…»;
  «Importar…» trae lo que devolvió el cuaderno (respuesta, nota, guía de estudio o informe, tarjetas en CSV), busca cada
  pasaje en el mismo PDF y lo deja con su página (exacto, aproximado, en otra página de la que dijo la IA o no hallado);
  «Revisar» lleva a cada pasaje seleccionado («Ir») o a una ficha de paráfrasis marcada `herramienta: Gemini Notebook`
  («Fichar…»). Lo importado queda en el diario como de la IA y por cotejar (decisiones §2.11).

### Changed

- 2026-11-22 · La fila de un libro en la Biblioteca dice «autores · año · formato», sin la clave de cita de Better
  BibTeX (no decía nada al leer); buscar por la clave sigue encontrando el libro.

- 2026-11-22 · La caja de Leitner de la ficha actual, en el repaso, sigue al esquema de color de la ventana
  (`EstiloSeleccion` de gui-comun 4.4): con «Ajustes ▸ Esquema de color de la ventana ▸ Lliphi Dark» es un bloque lleno
  como en Dolphin con su cifra en el texto resaltado; con «Predeterminado», el tinte de siempre.

- 2026-11-19 · El acabado de la ventana entera, al nivel de la barra de la selección (gui-comun 4.2): la hoja del PDF y
  las miniaturas son papel con sombra sobre una mesa; las tres cabeceras de la lectura comparten altura y sus
  conmutadores son selectores segmentados u opciones teñidas; lo elegido va teñido con su marca (nunca el bloque rojo
  del acento de Lliphi Oscuro); los libros llevan lomo, avance a todo el ancho y sus cifras como etiquetas; «Para hoy»
  en tarjetas; las glosas son tarjetas del color de su intención con la nota escrita en su lugar; los paneles del margen
  tienen márgenes y la ficha de obra el rótulo «Temas»; la acción principal de Fichar, Obra, Repaso, Pasadas y Guía
  con el relleno del acento; ningún cierre rojo; «Aa» flota con muestras del fondo; la cinta lleva un tirador y un punto
  por glosa; las semanas de «Horas», barras redondeadas con su fecha. La barra de la selección usa las piezas de la
  base (`BarraFlotante`, `GrupoOpciones`, `OpcionColor`, `BotonCierre`) sin cambiar su aspecto.

- 2026-11-19 · La barra de la selección, rediseñada con el tema: las cinco intenciones son chips con su color en un pozo
  propio (la elegida para Ctrl+H, rellena y con borde; las demás se tiñen al pasar el ratón), las acciones aparte, el
  cierre es una X monocroma y discreta, y cada ayuda emergente dice su atajo. Se ajusta al ancho: con texto, solo
  iconos o, en el celular, las intenciones arriba y las acciones abajo.
- 2026-11-19 · La barra, comprobada con ratón, teclado y clic sobre la muestra (claro y oscuro): el menú «Guía» se abre
  hacia arriba (abría hacia el borde de la ventana), el foco por teclado es un borde doble del color de la intención
  (el de foco de Lliphi es rojo y parecía la Duda), la elegida también responde al ratón y su ayuda dice «también con
  Ctrl+H».

### Added

- 2026-11-22 · El repaso como tarjetas de estudio: la sesión de hoy con su barra, la tarjeta que se da vuelta (clic o
  Espacio), «La sabía» (S) y «Repasar luego» (R), adónde fue la última respuesta y el resumen del día (decisiones §2.10).
- 2026-11-22 · El menú de un libro en la Biblioteca (clic derecho, la tecla Menú o una pulsación larga): abrir, retirar de
  «Leyendo ahora» (vuelve cuando se lo lee de nuevo), olvidar un archivo suelto, mostrarlo en Dolphin y abrirlo en Okular.
- 2026-11-22 · El estante «Archivos sueltos»: lo abierto aquí que no está en la biblioteca de Calibre, con su carpeta.

- 2026-11-19 · Lo que el autor encontró al usarlo: seleccionar como en cualquier lector (arrastre en vivo, doble y triple
  clic), el menú de un resaltado al hacer clic, los bordes del índice y del margen arrastrables (F9, F8), el zoom del PDF
  (al ancho, la hoja entera, porcentajes), una o dos hojas y las miniaturas; todo se recuerda.

### Fixed

- 2026-11-22 · Un PDF vuelve a abrir en la hoja donde se dejó: si la vista se colocaba antes de que QtPdf cargara las
  hojas, o mientras tomaban su alto, volvía a la hoja 1 y esa quedaba como la leída. Ahora la hoja pedida espera a que la
  lista la tenga y se mantiene mientras la vista se asienta, sin contar ese vaivén como lectura.

- 2026-11-22 · Arrastrar la barra de desplazamiento de la hoja ya no cambia el ancho del margen (la barra se aparta de
  la franja con que el borde recoge el ratón).
- 2026-11-22 · El reloj de la lectura contaba de más: cada tramo sin señales de lectura cuenta a lo sumo 2 min y, con la
  ventana en segundo plano, se detiene.
- 2026-11-22 · «Leyendo ahora» ya no muestra PDF de Descargas o de carpetas temporales ni archivos que se movieron o se
  borraron (van a «Archivos sueltos»); la fila de un archivo que ya no está tenía también su menú deshabilitado.

- 2026-11-19 · La Guía decía «eso es el prompt» sin decir dónde iba la respuesta de la IA: tras copiar el prompt (en
  el panel o desde la barra de la selección) aparecen tres pasos y la caja «Pegue aquí la respuesta de la IA», que
  acepta Ctrl+V; «Pegar la respuesta» pega en ella. En la barra de la selección, «Nota» y «Fichar» sin los puntos
  suspensivos, que se leían como texto cortado.

- 2026-11-19 · En el celular la hoja «Al ancho» se salía por la derecha y la barra de la lectura se cortaba: la columna
  de la hoja ya no crece con el ancho mínimo de su barra, la barra se queda con lo esencial y la ventana baja a 20
  unidades de ancho. Las tablas de un EPUB o un Markdown con un filete (no el borde doble de HTML); «1 ficha».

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
