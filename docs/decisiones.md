---
tipo: decision
titulo: "Decisiones de nawinchay: el nombre, el margen de las glosas, la base de lectura como fuente única, los motores"
genero: explicacion
estado: activo
actualizado: 2026-11-19
---
# Decisiones — nawinchay

Por qué Ñawinchay es como es, con fecha. Lo pendiente vive en [../estado.md](../estado.md); el diseño completo, en
[propuesta.md](propuesta.md).

## §1 Nacimiento (2026-11-19)

### §1.1 El nombre, el lugar y la forma

- **Ñawinchay** («leer», de *ñawi*, ojo): un verbo en infinitivo, como Yachay, Rikchay y Ruray. Id, carpeta y paquete
  sin eñe (`nawinchay`, `nawinchay_app`). Descartados: Ñawi (más imagen que acción) y Yuyay (subraya el repaso y se
  aleja de leer).
- **Capa L2, dominio E** (el de biblioteca-studio), un studio de escritorio en QML + Kirigami sobre gui-comun 4.x con
  `/usr/bin/python3`. No es un módulo de Tiqsi: leer no depende de Qillqa ni de la red. Yachay sigue siendo el lector
  web (celular, otros equipos).
- **Repo público** (`achalmed/nawinchay`) desde el 2026-12-06, por decisión del autor; hasta entonces fue
  privado y sin remoto. Queda pendiente del autor el `LICENSE` («como gui-comun si un día se publica»,
  `docs/propuesta.md` §Dónde vive), que la norma pide en un repo público.
- Aprobado por el asistente con la delegación expresa del autor, para su revisión (propuesta §7).

### §1.2 La metáfora: el margen de las glosas

La hoja manda al centro; a su derecha, las glosas de todos los lectores (intención, dónde vive, lugar); a la izquierda,
el índice o las hojas con su página impresa; abajo, la cinta de la lectura (el libro entero, una marca por glosa,
dónde quedó cada lector). A poco ancho, la hoja ocupa todo y las glosas suben en un cajón. Colores y fuentes del tema
de KDE; los colores de las cinco intenciones son datos de la anotación (los de Zotero), no estilo de la ventana.

### §1.3 La base de lectura como fuente única, sin tocar biblioteca-studio en la fase 1

- Ñawinchay es **un origen más** (`nawinchay`) de la base de lectura (biblioteca-studio, §9.6 y §9.7 de sus
  decisiones) y escribe en ella **solo por `base.importar`**, cargado por ruta: biblioteca-studio sigue siendo el único
  que escribe la base, con su respaldo verificado antes de aplicar. `importar` ya acepta un origen que no está en
  `ORIGENES` (esa tupla solo limita la orden `sincronizar`), y lo comprobé en el código: la vuelta a Yachay se salta lo
  que solo vive en un origen que Yachay no conoce y la ventana de Biblioteca muestra el nombre del origen tal cual.
  Por eso la fase 1 **no modifica biblioteca-studio**; el contrato completo (el escritor de clientes, `nawinchay` en
  `ORIGENES` y `NOMBRES`, la columna `posicion`) queda en `estado.md` para hacerlo con esa sesión.
- **El diario del libro** (`<datos>/diario/<clave>.json`) es a Ñawinchay lo que el sidecar `.sdr` a KOReader: lo
  propio con su posición exacta (rectángulos en el PDF; capítulo, xpointers y el pasaje con su contexto en el EPUB),
  el progreso y las sesiones, y si falta volcarlo. Se escribe al instante; la base no guarda aún la posición de un
  EPUB, el diario sí.
- **El volcado**: alcance = el libro entero (lo quitado aquí queda «ausente»; se borra solo si ya no vive en ningún
  otro lector). Corre solo 15 s después del último cambio y al cerrar el libro, siempre simulado antes en una copia en
  memoria; F5 lo simula a pedido y Ctrl+Intro lo aplica tras confirmar con sus consecuencias. Se apaga en
  «Lectura › Volcar solo». Si la base está ocupada (el ciclo de cada hora), lo pendiente se queda en el diario y se
  reintenta.
- Lo que se muestra al leer sale de la base: lo de todos los orígenes. Lo ajeno se puede «hacer mío» (como en
  Yachay); la base lo reconoce como el mismo pasaje y le suma la presencia de Ñawinchay.

### §1.4 Los motores

- **PDF por QtPdf** del PySide6 del sistema: `QPdfDocument` en Python para el texto, la selección entre dos puntos y
  sus rectángulos (en fracciones de la hoja, la forma de la base) y `pageLabel` para la página impresa; en QML,
  `PdfPageImage`. Lo ajeno sin rectángulos se vuelve a encontrar por su texto en su hoja.
- **EPUB por un motor de flujo propio**, con la biblioteca estándar: cada capítulo al HTML de `QTextDocument` (el de un
  `TextEdit` de QML), cada nodo de texto dentro de `<a name="nK">` para traducir posiciones a xpointers con la forma
  de crengine (KOReader). Qt pone el nombre del ancla solo en el primer carácter del nodo: el nodo llega hasta la
  siguiente ancla. Las glosas se pintan sobre el mismo documento, sin recargar el texto.
- Probado el 2026-11-19 con seis EPUB y dos PDF de la biblioteca (solo lectura): de 0,03 a 0,3 s por libro y los
  xpointers de ida y vuelta. Un `Nodo` se compara por identidad (`eq=False`): por campos, `list.index` recorría el árbol
  en ciclo.
- **Lo ajeno en un EPUB** llega con el nombre de capítulo de su lector (KOReader usa su propio índice): si no calza
  con el del EPUB, el pasaje se busca por su texto en todos los capítulos (con caché). Con un EPUB real, 2 de 8
  subrayados de KOReader se ubicaban por el nombre; con la búsqueda, 8 de 8 en 0,1 s.
- WebEngine (EPUB de maquetación fija, MathML) y PyMuPDF quedan como mejoras: piden `sudo`.

### §1.5 Lo que no hace (y por qué)

- Formularios, firmas digitales y sellos de PDF: siguen en Okular («Archivo › Abrir en Okular»); sus anotaciones
  entran a la base por su adaptador.
- No escribe nunca en el PDF ni en el EPUB, ni en Calibre ni en Zotero: a Zotero y a KOReader llega lo anotado aquí por
  la vuelta de la base, por la puerta de biblioteca-studio.
- No llama a ningún modelo de IA: la ayuda de la fase 2 copiará el prompt y marcará el origen (C3.3).

## §2 Fases 2 a 4: el flujo dentro del lector (2026-11-19)

Con la misma delegación del autor («toma las mejores decisiones y continúe»), para su revisión.

### §2.1 Fichar por la puerta de biblioteca-studio

- Ñawinchay no escribe fichas: arma lo que la persona revisó y llama a la CLI de `../biblioteca-studio/lib/consulta.py` (`nueva_ficha`,
  `escritos`, `formulario`) en un proceso aparte, la misma puerta de Biblioteca Studio y LaTeX Studio. Así hay un solo
  escritor de fichas (`../biblioteca-studio/lib/fichar.py`), con la norma única, el cotejo de `../biblioteca-studio/fichas/lib/verificar.py` y la cita del libro
  en el escrito si aún no era su fuente.
- Toda ficha nace de una glosa (si se ficha desde la selección, antes se anota) y queda enlazada a ella en el diario.
- La página es la impresa (`/PageLabels`); en un EPUB, «cap. N» (la norma admite un lugar que no es página).
- El escrito propuesto: primero los que ya usan el libro (`consulta.usos`), y el último elegido.
- La clave para citar sale del índice compartido de la biblioteca (el mismo del complemento de KOReader), en solo lectura.
- La IA (C3.3): el paso «paráfrasis» del repo de prompts, limpio con `para_ia_externa`, como Yachay. Ñawinchay no llama
  a ningún modelo; lo pegado marca `origen: llm`, y `../biblioteca-studio/lib/fichar.py` lo lleva al registro de IA del escrito.

### §2.2 Pasadas, ficha de obra y repaso

- Las pasadas viven en el diario del libro: la API de Yachay no las expone (solo la ficha de obra). No crean sesiones en
  la base: el tiempo de lectura ya lo miden las sesiones, y contarlo dos veces inflaría las horas.
- La ficha de obra es la de Yachay: se lee de la base (que la trae) y se lleva por `lectura_base/main.py
  ficha-a-yachay` (el único con el token y el único escritor de la base), siempre simulada antes. Lo escrito aquí es un
  borrador en el diario hasta llevarlo; un 409 no pisa y deja elegir. La regla de las palabras propias es la de
  `copiado` de `../biblioteca-studio/lib/fichar.py` (8 palabras seguidas del libro).
- El repaso es el de `../biblioteca-studio/lib/repaso.py` (su único escritor), sobre las fichas del libro en sus escritos; lo de la IA sin
  cotejar no se repasa.
- Las pruebas de Yachay usan un cliente falso por `YACHAY_CLIENTE`: nunca el Yachay de producción.

### §2.3 Markdown, horas y diccionario

- Markdown con el motor de flujo (`markdown_it`; sin él, `QTextDocument.setMarkdown`), sin el HTML crudo ni el
  frontmatter. Se identifica por su ruta (`md5` de la ruta, no del contenido: cambia al editarlo) y lo anotado se
  reubica por su cita.
- Las horas son las de la base (`consulta.libro`, `resumen`, `semanas`): de todos los lectores, sin sumar dos veces.
- El diccionario lee StarDict donde los busca KOReader, para que los mismos sirvan en los dos; sin ellos, la web (solo
  https). Ninguno venía instalado.
- El papel del PDF es blanco también en el tema oscuro (como `PaginaQtPdf` de gui-comun, que no se exporta en su
  `qmldir`): es el color del documento, no de la ventana.

### §2.5 La maqueta aprobada por el autor, entera: la fase 5 (2026-11-19)

El autor aprobó la maqueta («apruebo la maqueta de nawinchay, está excelente», 2026-11-19, transmitido por la sesión
madre). Al cotejarla con lo construido en las fases 1 a 4, la lectura estaba casi completa y la Biblioteca no: era una
lista de lo que se leía. La fase 5 hace lo que faltaba, con estas decisiones:

- **La Biblioteca sale de un solo lugar sin Qt** (`estantes.py`, `Datos`), que **solo lee**: el catálogo de Calibre por
  `../biblioteca-studio/lib/indice.py editorial` (`mode=ro`; 0,15 s con la biblioteca real) y la clave de `indice.json`; la base de lectura en
  pocas consultas; los escritos y sus fichas por `../biblioteca-studio/lib/consulta.py`; el repaso por `../biblioteca-studio/lib/repaso.py`; las muestras C14.3 por
  sus `registro/muestra-parafrasis-*.yml`; los diarios y recientes propios. Se lee en un hilo (las tareas de gui-comun):
  con los datos reales tarda de 4 a 7 s, sobre todo por las fichas de los escritos. Lo que se pide releer mientras se lee
  se relee al terminar (nada se pierde).
- **Las cifras tienen que servir para decidir.** Contadas sin filtro, con los datos reales daban 257 «leyendo» y 2 204
  tarjetas «para hoy». Por eso: **Leyendo ahora** es lo no terminado y leído en los últimos 30 días en cualquier lector
  (`DIAS_LEYENDO`), más lo abierto aquí; **Para repasar hoy** cuenta las tarjetas que vencen hoy y ya entraron al repaso,
  y las nuevas solo de los libros que se están leyendo (la regla de `../biblioteca-studio/lib/repaso.py` cuenta toda ficha nueva como del día);
  **Por fichar** es la regla de Biblioteca Studio (`inicio.por_fichar`: un subrayado de 12 caracteres o más que ninguna
  ficha de su libro contiene). Con los datos reales: 29, 9 y 117.
- **«Va delante» solo si el libro ya se leyó aquí**: si no, la fila dice dónde quedó cada lector y abrirla lleva ahí (lo
  natural para un libro empezado en KOReader). «Seguir ahí» abre donde va el otro lector.
- **Colecciones de Calibre = sus series**, como el filtro «Colección» de Biblioteca Studio; se muestran las ocho mayores.
- **Buscar en el libro** (Ctrl+F) recorre el libro entero (cada aparición, sin mayúsculas y con los espacios colapsados,
  como el cotejo) y deja el hallazgo seleccionado: se anota o se ficha en el acto. **Ctrl+H** resalta con la intención
  elegida en la barra.
- **«Aa»**: el papel y el sepia son colores del documento (como el blanco del PDF) y vienen de Python como dato; la fuente
  y el interlineado se aplican sobre el `QTextDocument` del capítulo (`pintarFlujo`), no en QML: la familia de los studios
  no fija fuentes en QML (`test_qml_sin_colores_ni_fuentes_propios`). Se ofrecen solo las fuentes de lectura instaladas.
- **El índice del PDF** por sus marcadores (`QPdfBookmarkModel`), con la página impresa, y debajo las hojas; el encabezado
  de cada parte va dentro de su primera fila (las secciones del `ListView` se repetían al reposicionarse).
- **El celular**: una columna; los estantes en un desplegable; «Para hoy» debajo de la lista; abajo, la barra de la
  maqueta (Biblioteca, Leer, Glosas, Pasadas, Repaso), con el margen en un cajón.

Pruebas: `tests/test_fase5.py` (sobre un Calibre de muestra de cinco libros y tres series, `muestra.calibre`).

### §2.4 El contrato con la base de lectura, completo (2026-11-19)

Lo que §1.3 dejó pendiente se hizo en biblioteca-studio (su decisión §9.14, commit `705475a`): `nawinchay` es un origen
registrado (`base.CLIENTES`, con nombre y color en el área Lectura de Biblioteca Studio), la conexión espera si otro
escribe y la base guarda la `posicion` de un pasaje en un EPUB (esquema 3). De este lado:

- **`pos1` es el fin exclusivo**, como KOReader: lo cotejé con los tres resaltados reales de KOReader en EPUB (los tres
  `pos0` y `pos1` iguales). La fase 1 guardaba el último carácter; `Mapa.xpointers(inicio, fin)` da los dos como KOReader
  (el nodo del último carácter, desplazamiento más uno) y `anotaciones.posicion_base` convierte lo de un diario anterior.
- **Al volcar viaja** `pos0`, `pos1` y la cita en un EPUB; en Markdown solo la cita (el archivo se edita y no hay
  xpointers que valgan); en un PDF, nada (van la hoja y los rectángulos). Lo que solo sirve aquí (capítulo, inicio, fin)
  queda en el diario.
- **Lo de KOReader se ubica por sus xpointers**: el margen recibe la posición de la base para lo ajeno; el capítulo sale
  de `DocFragment[N]` y el pasaje de `Mapa.posicion`, si el texto que abarcan es el de la glosa. Si no (otra edición del
  EPUB), se busca por la cita o el texto, como antes. Un pasaje repetido en el capítulo cae donde KOReader lo marcó.
- **La vuelta** la hace biblioteca-studio (`exportar koreader`, con KOReader cerrado), no Ñawinchay: escribe en
  `metadata.epub.lua` del libro que KOReader ya abrió y le pide paginar y ordenar al abrir (`annotations_externally_modified`).

### §2.6 La lectura guiada por prompt (2026-11-19)

Pedido del autor: prompts que guíen la lectura por párrafos, secciones, capítulos u obra, para entender a fondo,
identificar y etiquetar conceptos, fichar, explicar por niveles y hacer mapas conceptuales antes de leer, adaptados al
tipo de documento, con sustento científico y dentro del flujo de conocimiento.

- **Los prompts viven en el repo de prompts** (`15 lectura guiada`, prompts d9e6fe3), como el de la paráfrasis: aquí
  solo el catálogo (`guia.TECNICAS`, `PERFILES`), como `catalogo.py` de Yachay para `14 estudio`. Una prueba exige que el
  repo real tenga cada archivo.
- **No es la familia `14 estudio`**: aquella arma un paquete por unidades «u123» y devuelve un bloque que Qillqa
  verifica; esta acompaña la lectura en un chat (pregunta, aclara, contrasta) y lo que vuelve no se interpreta: se
  guarda como texto con su sesión. El estudio a fondo de una parte sigue en Yachay.
- **Primero lo de quien lee**: cada técnica dice qué escribe la persona antes (lo que sabe, su intento, su resumen, su
  recuerdo); el prompt se copia igual sin ello, pero la IA lo pide antes de explicar (la recuperación antes que la
  explicación; principio 7 del flujo). Sin colores ni bloqueos: lo dice la pista de «Copiar».
- **Los lugares los pone Ñawinchay**: cada párrafo de la unidad viaja como «[p. 45 ¶2]» (PDF, página impresa) o
  «[cap. 3 ¶7]» (EPUB y Markdown), para que toda afirmación de la IA se pueda cotejar y la persona encuentre el pasaje.
  Los párrafos del PDF salen de las líneas en blanco o, si no hay, del punto final seguido de una línea larga. Una
  unidad pasa de 40 000 caracteres solo recortada, con la nota de lo que falta.
- **Probado con obras reales** (la prueba de la lectura guiada en el repo de prompts, 2026-11-19): un PDF sin `/PageLabels`
  se rotula «hoja N», nunca «p. N» (la página impresa de Dunlosky era la 14, no la 3); el guion blando de QtPdf (U+FFFE)
  se quita; en una norma, cada línea que empieza con «Artículo N» abre párrafo (los numerales de un mismo artículo
  siguen juntos).
- **La sección de un PDF** es la entrada más honda del índice que contiene la hoja, hasta la siguiente del mismo nivel o
  más alto; sin índice, la hoja.
- **Lo de la IA no entra solo a ningún lado**: la sesión (técnica, perfil, unidad, lugar, lo propio, la respuesta con
  `origen_respuesta: llm`, `verificacion: pendiente`) queda en `diario.estudio["guia"]`; las glosas, las fichas y la ficha
  de obra las hace la persona con sus herramientas de siempre («Lo que sigue» lleva a ellas).
- **Pestaña nueva al final** (Ctrl+Alt+6) para no mover los atajos de las otras; con seis pestañas, «Pasadas» se recorta
  en el margen angosto.

### §2.7 Subrayar, vocabulario y otra lengua; la Guía desde la selección (2026-11-19)

Pedido del autor: que la guía ayude a decidir qué subrayar y qué no, las palabras desconocidas y sus definiciones y la
traducción de lecturas en inglés, con la bibliografía revisada a detalle y buscada en internet si no está.

- **Tres técnicas más** (`prompts/15 lectura guiada/prompt_12` a `14`), en el momento «mientras lee». Revisar lo
  subrayado trabaja sobre las glosas que ya viajan en el paquete: quien lee subraya primero y la IA revisa (la
  evidencia pide marcar después de leer, con límite y con entrenamiento).
- **Las palabras buscadas con «Definir»** quedan en `diario.estudio["guia"]["consultadas"]` (palabra, lugar, fecha; la
  misma seguida no se repite) y viajan en el paquete; la técnica de vocabulario parte de ellas.
- **La lengua del texto** se reconoce por sus palabras más frecuentes (`guia.lengua`: inglés, español u otra); el paquete
  la dice y «Copiar» sugiere la técnica de otra lengua si se eligió otra. No traduce por su cuenta: la traducción es
  de la técnica, después del intento de quien lee.
- **Desde la selección**: el botón «Guía» de la barra de anotar y Anotar › Guía copian de una vez explicar (Ctrl+Alt+E),
  palabras, otra lengua o párrafo a párrafo sobre el pasaje seleccionado y dejan el panel Guía a la vista para pegar la
  respuesta (`Guia.rapida`). La conversación sigue en el chat; Ñawinchay prepara y guarda, no conversa (§1.5).

### §2.8 Lo que el autor encontró al usarlo (2026-11-19)

Con sus capturas: seleccionar dibujaba un recuadro, no había opciones al hacer clic en un resaltado, los paneles no se
podían ensanchar, faltaban formas de ver el PDF, «hacerla mía» duplicaba y la ventana se congelaba al abrir un libro
largo o al cambiar de pestaña.

- **Los congelamientos tenían cuatro causas**, medidas con un PDF de 900 hojas y el perfil del arranque: (1) el índice
  del PDF marcaba la fila actual recorriendo en QML la lista entera y pidiéndola de nuevo a Python por cada fila, en cada
  movimiento (≈ 0,9 s por movimiento): ahora `indice` se arma una vez por libro, `indiceActual` la calcula Python y cada
  fila dice si abre su parte; (2) «Obra» extraía de golpe el texto del libro entero al abrir (para ver si una respuesta
  copia el libro): ahora a ratos, 12 hojas cada vez que la ventana está libre, con «comprobando…»; (3) el repaso leía en
  el hilo de la ventana las fichas del libro en sus escritos: ahora en un hilo aparte (`cargandoRepaso`); (4) la
  Biblioteca releía unas 2 200 fichas al abrir y cerrar cada libro: `estudio.fichas_de` las guarda por carpeta mientras
  sus archivos no cambien (2,75 s → 0,14 s). `consulta.fichas` sigue siendo de biblioteca-studio, sin cambios.
- **Una glosa por pasaje**: `hacerMia` no copia lo que ya es suyo (`Diario.ya_es_mia`); el margen junta el mismo pasaje de
  todos los lectores en una sola glosa con lo propio encima (`_juntar_repetidas`: el mismo texto normalizado y la misma
  hoja); al abrir, `Diario.deduplicar` quita las repeticiones propias y el próximo volcado corrige la base.
- **Seleccionar como en cualquier lector**: el arrastre pide la selección a Python cada 60 ms (crece en vivo); los clics
  se cuentan en QML por tiempo y distancia (2: la palabra; 3: el párrafo, por `Pdf.palabra` y `Pdf.parrafo`), sin depender
  del doble clic de la plataforma; un clic solo espera 280 ms por si llega el segundo y, si cae sobre un resaltado
  (`glosaEnPdf`), abre `MenuGlosa`, que deja la glosa seleccionada para que la barra de anotar trabaje sobre ella. En el
  EPUB, un `TapHandler` sobre el texto hace lo mismo con `glosaEn`.
- **La vista**: el zoom (0 al ancho, -1 la hoja entera, o un factor), una o dos hojas, el ancho del índice y del margen
  (un `SplitView` cuyos bordes se arrastran), qué panel se ve y el índice o las miniaturas viven en `Lector` y se guardan
  en los ajustes; al cambiar la escala se vuelve a la hoja que se leía. «Lectura» en el margen pasa a «Horas» (lo que
  muestra) y las pestañas se reparten en proporción a su texto para que ninguna se recorte.
- **Pruebas**: `tests/test_vista.py` y `tests/test_raton.py` (el ratón sobre la ventana de verdad, con `QMouseEvent`:
  el PySide6 del sistema no trae QtTest).


### §2.9 «Leyendo ahora» sin lo que está de paso; el menú de una fila (2026-11-22)

Con sus capturas: el autor abre a veces PDF descargados que no piensa conservar (entran por Descargas) y luego los borra
o los mueve, y quedaban en «Leyendo ahora», atenuados y sin forma de quitarlos.

- **Lo que no entra en «Leyendo ahora»**: un archivo **fuera de la biblioteca de Calibre** (sin `(<id>)` en su carpeta)
  que **ya no está en su ruta** o que vive **de paso**: en Descargas (`XDG_DOWNLOAD_DIR` de `user-dirs.dirs`), `/tmp`,
  `/var/tmp`, `/run/user/<uid>` o `$TMPDIR` (`NAWINCHAY_DE_PASO` las reemplaza). No se pierden: van al estante
  **«Archivos sueltos»** (aparece solo si hay alguno), con su carpeta en el detalle y, si ya no está, «Ya no está en …:
  se movió o se borró». Un suelto en otra carpeta (unos apuntes propios) sí cuenta como lectura en curso. Los libros
  de la biblioteca no cambian: los resuelve Calibre aunque se muevan.
- **Okular no metía estos archivos**: el adaptador de Okular de la base de lectura solo lee los docdata de libros de la
  biblioteca (`(<id>)/` en la ruta); lo suelto venía de los recientes de Ñawinchay, abiertos aquí desde Descargas.
- **El menú de una fila** (clic derecho, la tecla Menú o una pulsación larga): «Abrir», «Retirar de «Leyendo ahora»»,
  «Olvidar este archivo» (un suelto: lo quita de los recientes; el archivo no se toca), «Mostrar en Dolphin» y «Abrir en
  Okular». Retirar guarda la fecha en `<datos>/leyendo.json` (lo único nuevo que escribe la Biblioteca, como
  `recientes.json`) y el libro **vuelve cuando se lo lee de nuevo** en cualquier lector; la fecha es la mayor entre ahora
  y su última lectura, para que un lector con el reloj adelantado no lo devuelva. Nada va a la base ni al libro.
- Un archivo que ya no está se ve tenue pero no deshabilitado (antes, `enabled: false` impedía también su menú).
- Pruebas: `tests/test_fase5.py` (`test_leyendo_ahora_sin_lo_de_paso_y_lo_retirado_vuelve_al_leerlo`); capturas con
  `studio/capturar.py --libro ninguno --sueltos --menu-fila`.

### §2.10 La barra y el borde, el reloj de la lectura y el repaso como tarjetas (2026-11-22)

Con sus capturas, el autor encontró tres cosas más.

- **Arrastrar la barra de desplazamiento cambiaba el ancho del margen.** El borde del `SplitView` de qqc2-desktop-style
  recoge el ratón 6 px a cada lado de su raya y 12 px si ya está bajo el cursor (el `containmentMask` del `SplitView`
  de `org.kde.desktop`); la barra de la hoja, pegada al borde y fina con el tema del autor, quedaba dentro de esa
  franja al llegar desde el margen. La barra del PDF y la del EPUB se apartan 14 px del borde (fuera de la franja); el borde
  conserva su aspecto (el autor no quería otro). Prueba: `tests/test_barra.py` (falla con HEAD: el margen pasaba de 780 a
  760 px y el libro no se movía).
- **El reloj contaba de más** (1 h 09 min en un libro del que se leyó un párrafo, entre pruebas y la IA): se sumaba el
  tiempo entre dos cambios de hoja con cualquier pausa de hasta 10 min, con la ventana delante o no. Ahora (`TOPE_TRAMO`,
  como los 120 s por página de KOReader) cada tramo entre dos señales de lectura cuenta **a lo sumo 2 min**; son señales
  cambiar de hoja, desplazarse en ella, mover el ratón sobre el libro (una cada 5 s) y anotar (`Lector.actividad`,
  `Diario.latido`); con la ventana en segundo plano **el reloj se detiene** (`fijarVentanaActiva`: `pausar` y `reanudar`).
  Una hoja muy densa leída sin tocar nada más de 2 min cuenta 2 min: se prefiere quedarse corto a inflar. Lo ya
  registrado no se recalcula (no se guardaron los momentos intermedios). Prueba en `tests/test_anotaciones.py`.
- **El repaso, como tarjetas de estudio**: la sesión de hoy («Tarjeta 2 de 5» y su barra, ✓ sabidas y ↻ para luego),
  las cajas con cada cuántos días vuelven, la tarjeta que se da vuelta (clic, Espacio o «Mostrar la ficha»), «La sabía»
  (S) y «Repasar luego» (R) a lo ancho, la línea que dice adónde fue la última («Sube a la caja 2: vuelve en 2 días») y,
  al terminar, el resumen del día con «Guardar el repaso». La lógica no cambia (`Estudio.sesionRepaso` solo la cuenta).
- **`tests/test_raton.py` ya no falla a ratos**: miraba la hoja 3 tras 1,5 s fijos y, con la máquina cargada, aún no
  estaba pintada (fallaba también en HEAD, 3 de 8 veces); ahora la espera hasta 8 s.

### §2.11 Lo que vuelve de un cuaderno de Gemini Notebook (2026-11-22)

Pedido del autor, tras el análisis de cómo trabajar con NotebookLM (hoy Gemini Notebook): «importamos los resultados de
google notebook», y «sí o sí voy [con] el PDF al notebook». Sin la API de Google todavía (está en vista previa y no
responde preguntas: solo crea cuadernos y sube fuentes).

- **La ida es el PDF de Calibre, tal cual.** El cuaderno lo tiene entero; el prompt con «Para un cuaderno de Gemini
  Notebook» (`Guia.paraCuaderno`, recordado en los ajustes) no repite el texto de la unidad, solo dice cuál es y dónde
  está (`guia.paquete(destino="cuaderno")`), y su nota de uso es la del repo de prompts
  (`para_ia_externa.NOTA_CUADERNO`, destino «cuaderno»; con un repo de prompts anterior, la de siempre). La pide en el
  prompt de la técnica y en el del perfil.
- **El pasaje literal, porque la cita del cuaderno no viaja.** Copiar una respuesta del cuaderno deja solo los números
  de cita («…humano1,2» o «[1]»), sin el texto que señalan; «Guardar en nota» los conserva dentro del cuaderno y la
  exportación a Docs no los trae (la ayuda de Google no lo documenta; lo dicen las extensiones y los foros, 2026-11-22).
  Por eso el prompt pide, tras cada afirmación, el pasaje literal entre «…» y su página impresa; comillas angulares para
  no confundirlas con las de la obra. También se leen los fragmentos que dejan las extensiones que abren cada cita (en
  línea, `[1: "…"]`, o al pie, «Fuentes:» con `[1] archivo.pdf: …`) y un pasaje largo entre comillas rectas.
- **Cada pasaje se busca en el mismo PDF** (`cuaderno.ubicar`, sobre `Lector.partes_de_texto`): tal cual, con los
  espacios colapsados y sin guiones de corte, es «exacto»; si no, por tramos de cinco palabras sin tildes ni signos, la
  hoja con tres de cada cinco tramos o más lo da por «aproximado» (con su porcentaje y el tramo que sí está, para
  seleccionarlo); si no, «no está en este libro». Si la IA dijo otra página, se avisa. Un pasaje ubicado dice dónde está
  el texto, no que la afirmación sea cierta.
- **Lo importado no entra solo a ningún lado** (C3.3, como la Guía §2.6): queda en `diario.estudio["cuaderno"]`
  (`cuaderno.Importaciones`) con `origen: {autor: llm, herramienta: Gemini Notebook, verificacion: pendiente}`, aparte
  de las sesiones de la Guía, para no tocar el contrato de `mapa.py` con Biblioteca Studio (si trae el bloque
  `nawinchay:`, se guarda su estructura; el mapa aún no la lee). «Ir» deja el pasaje seleccionado (`Lector.irAPasaje`)
  para glosarlo con la barra de siempre; «Fichar…» abre la ficha de paráfrasis con el literal del PDF y la afirmación de
  la IA (`Fichador.preparar_desde_ia`), con `origen.herramienta: Gemini Notebook` (`fichado.origen_ia`).
- **Las tarjetas del cuaderno** (su CSV) se importan para practicar aquí, no entran a `repaso.sqlite`: el repaso es de
  fichas con su página, y una tarjeta de la IA no la tiene.
- **Sin panel nuevo**: la sección «Del cuaderno de Gemini Notebook» va en la Guía (ya hay siete pestañas) y la revisión,
  en su ventana (`VentanaCuaderno.qml`). Prueba: `tests/test_cuaderno.py`; captura: `capturar.py --cuaderno`
  (`docs/figuras/nawinchay-cuaderno.png`).

### §2.12 El cuaderno real: dos piezas, la hoja sin página impresa y el guion de corte (2026-11-22)

Probado el mismo día con un cuaderno real (Dunlosky, 2013, Calibre 11124: 10 hojas sin `/PageLabels`; técnica «Sección»
sobre dos secciones, con y sin el perfil de artículo). El cuaderno obedece el pasaje literal entre «…» y el botón «Copiar»
de su respuesta entrega Markdown sin los números de cita y con esos pasajes intactos: el importador ubicó 16 de 16 y
19 de 19. Tres cosas que no se veían con la muestra:

- **El prompt no cabía.** La caja del chat deja de aceptar entre 3 750 y 3 998 caracteres; los prompts de la Guía medían
  de 8 400 a 13 500 (hasta 23 000 con perfil). «Configure Chat › Custom» admite 10 000. Con «Para un cuaderno», la Guía da
  dos piezas (`guia.para_cuaderno`): las **instrucciones del chat**, condensadas por el destino «cuaderno» del repo de
  prompts (sin contexto, entrada, verificación ni anexos; el perfil sin su nota), que `encajar` deja en 10 000 recortando
  primero el perfil (formato, restricciones, objetivo, rol y, al final, las últimas líneas de su flujo); y la
  **pregunta**, la entrada, que `pregunta_para_cuaderno` deja en 3 700 quitando primero lo marcado. El cierre en YAML no va
  (no cabe y lo importado aún no alimenta el mapa). Las instrucciones se pegan una vez por técnica; el diario del libro
  recuerda de cuál son (`guia.cuaderno_instrucciones`) y el panel avisa si se cambió de técnica. Con la técnica «Sección»
  y el perfil de artículo: 9 545 y 1 027 caracteres, y el cuaderno siguió los dos formatos.
- **La página que dice la IA no es fiable, y sin páginas impresas no hay con qué compararla.** Sin `/PageLabels` el lugar
  es «hoja N» y el aviso «la IA dijo p. N» saltaba en todos los pasajes. Ahora solo se compara con la página impresa;
  con «hoja N» lo que dijo la IA va como dato, entre paréntesis. La IA, además, se equivocó: dio p. 13 y p. 15 para
  pasajes de la p. 14. Ubicar el pasaje en el PDF da la página; creerle a la IA, no.
- **Cinco pasajes exactos no se dejaban seleccionar.** `Pdf.buscar` no deshace el guion de corte de palabra que QtPdf
  entrega como U+FFFE y no sigue un pasaje en la hoja siguiente. `Lector.irAPasaje` usa entonces `cuaderno.tramo`, con
  el mismo normalizado que la importación y su mapa al original (`normal_con_mapa`), y selecciona lo que hay en la hoja.
- **Ruido conocido**: una frase de quien lee citada entre «…» o una glosa propuesta en español quedan «no está en este
  libro»; la nota de las instrucciones pide no hacerlo.

Prueba: `tests/test_cuaderno.py`; captura: `capturar.py --cuaderno --vista-ia panel`.

### §2.13 Probado en la ventana: la afirmación de cada pasaje y la ficha sin página impresa (2026-11-22)

La ventana entera, con el cuaderno real (sin pantalla y con datos aislados, porque la sesión no controla el escritorio):
la Guía con «Para un cuaderno» copió instrucciones idénticas a las guardadas en el chat del cuaderno y una pregunta de
1 071 caracteres; «Importar…» ubicó 22 de 22 pasajes, todos seleccionables. Dos defectos, corregidos:

- **La afirmación de cada pasaje** (`cuaderno._contexto`) tomaba la línea entera, y el cuaderno escribe líneas largas: partes
  separadas por «·», tablas, listas de citas entre paréntesis y varias citas en una oración. La misma línea se repetía para
  cada cita y pasaba a la paráfrasis de la ficha. Ahora una afirmación termina también en «·», en la raya de una celda y en
  un punto seguido de mayúscula («p. 16» y «e.g.» no cortan); se toma la frase que va justo antes de la cita (o después de
  la cita anterior); dentro de una lista entre paréntesis, lo que va antes del paréntesis; y si la cita va sola en su celda,
  la celda anterior de la fila. Sin las citas, las páginas ni los rótulos en mayúsculas («SU IDEA PRINCIPAL:»).
- **La ficha de un PDF sin páginas impresas** ponía la hoja como «Página impresa» (5 en vez de 16): `Pdf.etiqueta` da el
  número de hoja cuando el PDF no trae `/PageLabels`. Ahora `Fichador.preparar` la deja vacía y avisa que se escriba la del
  ejemplar, y desde el cuaderno el aviso dice además la página que dio la IA, para cotejarla. Vale para cualquier ficha de
  un PDF así, no solo las del cuaderno.

Prueba: `tests/test_cuaderno.py`; captura: `docs/figuras/nawinchay-cuaderno-real.png`.


### §2.14 El Lector inmersivo: leer en voz alta, enfoque de línea y espaciado (2026-11-28)

El autor leyó en LinkedIn sobre su «Immersive Reader» y lo quiso aquí. Es el Lector inmersivo de Microsoft, que LinkedIn
incrusta en sus artículos: preferencias de texto, enfoque de línea y traducción, lectura en voz alta con resaltado
sincronizado, y gramática (sílabas y partes del discurso en colores). Auditado contra Ñawinchay, media casa ya estaba:
`AjustesLectura.qml` cubría casi entera la primera (fuente, tamaño, interlineado, columna, fondo), `DialogoDefinicion.qml`
el diccionario, la Guía «leer en otra lengua», y el lector de flujo **es** el aislamiento del contenido. Faltaban tres
piezas, y son las que entran: la voz, el enfoque de línea y los dos ajustes que faltaban del «Aa».

**Se resalta la frase, no la palabra, porque el motor no da la palabra.** Manda sobre todo lo demás y se tomó
midiendo. El único motor de esta máquina es `speechd` sobre espeak-ng:

| medido | resultado |
|---|---|
| `engineCapabilities()` | `Speak\|PauseResume`: **no** declara `WordByWordProgress` |
| `sayingWord` en una lectura real | **0 emisiones** (la señal existe; el motor no la emite) |
| `pause()` | **roto**: el estado nunca llega a `Paused` y la locución se corta (3,8 s de un texto de ~9 s) |
| `stop()`, `rate` | bien (−0,75 → 6,3 s · +1,0 → 1,6 s en la misma frase) |
| encadenar `say()` frase a frase | **hueco de ~0,00 s**: no se oye el corte |

Las dos últimas filas abaratan el plan B: encadenar no se oye, así que decir frase a frase suena igual que de corrido;
y como la pausa de speechd no sirve, la hace `Reproduccion.pausar` (calla el motor, recuerda el tramo y al seguir
repite la frase entera). El troceado, que era obligado, resuelve también la pausa rota y da «frase anterior» y
«siguiente».

Lo que sí engaña de speechd es que **avisa tarde**: el `Ready` del `stop` con que `decir` corta una frase en curso
llega cuando ya suena la siguiente, y tomarlo por «acabó sola» avanzaba de frase, cortaba otra vez y así sin fin
(2026-11-28). `MotorQt` ya no mira un indicador que se baja a mano sino el camino recorrido: un `Ready` cuenta solo si
hubo `Speaking` por medio. Nadie reiniciaba al motor hablando hasta que la banda del enfoque movió la lectura.

**Dos textos por tramo, y por eso el resaltado cae en su sitio.** espeak lee bien el español llano y los números
(«87 %» → «ochenta y siete por ciento»), pero destroza lo académico: «art. 14» → «artkatorce», «pp. 45-47» → «pepe
cuarenta y cinco», «β₁» → «(el) vita (es)» soltando los marcadores. Arreglarlo exige cambiar el texto, y cambiarlo
**en el sitio** correría las posiciones y rompería el anclaje. De ahí que `voz.Tramo` lleve `texto` (el del libro,
cuyas posiciones son las del `QTextDocument`) y `dicho` (abreviaturas, voladitas y griegas en palabras). La misma
tabla evita los cortes falsos: el punto de «art.» o «p. ej.» no termina la frase.

**El resaltado no es infraestructura nueva.** Lo pinta `Lector.pintarVoz` sobre el mismo `QTextDocument` que las
glosas, con el mecanismo que ya existía. Toca solo los dos tramos —el que se va y el que llega—, no el capítulo
entero, porque hacerlo cada dos segundos se notaría; y al despintar devuelve el color de la glosa que tapaba. Pintarlo
destapó dos defectos, uno viejo:

- **`_quitar_fondos` se caía** (SIGSEGV): escribía en el documento mientras recorría sus fragmentos, y eso invalida el
  recorrido. No saltaba porque las glosas dejan pocos fragmentos; el pasaje de la voz, que parte en cualquier posición,
  deja muchos. Ahora son dos pasadas: primero se apunta qué despintar, después se despinta.
- **`clearBackground()` fusionado no despinta nada**: `mergeCharFormat` solo aplica lo que el formato trae puesto, y
  `clearBackground` justamente lo quita. Se despinta con un pincel `NoBrush`.

**Escuchar es leer.** Mientras la voz habla, el reloj cuenta y el avance sigue a la frase que suena (más exacto que
la estimación del desplazamiento); con la ventana detrás el reloj **no** se detiene, porque un libro en voz alta se
escucha sin mirarlo (`Lector.fijarEscuchando`). El vigía del `Flickable` deja de mirar mientras la voz arrastra la
vista (`desplazandoVoz`), como ya hacía el PDF con su hoja anclada.

**La voz es de los libros de flujo.** Una hoja de PDF no es texto que fluya; volverla texto («aislar el contenido») es la
pieza más valiosa que queda y toca el anclaje por rectángulo y página, así que va en su propia fase (estado.md).

**El enfoque de línea** son dos velos sobre la vista (no sobre el contenido) con una banda de una, tres o cinco líneas,
como Microsoft. Callada la voz, la banda **se queda quieta** y el texto pasa por ella con dos flechas. (Al principio
seguía al ratón, y el autor lo encontró roto en una macroeconomía de 864 hojas: esa posición no descuenta el
desplazamiento, así que al bajar por el libro crecía sin límite y el recorte clavaba la banda al fondo. Lo correcto era
además lo que hace Microsoft.) **Cuando la voz habla, la banda va a la frase que suena** y la vista la deja en el
centro; y crece si la frase es más alta, porque una banda de tres líneas sobre una frase de cuatro dejaría bajo el velo
parte de lo que se está diciendo (el **paso** de las flechas sigue siendo el de las líneas elegidas: si fuera el alto
crecido, cada ↓ saltaría lo que midiera la frase). Y al revés: **la banda es dónde se lee**, así que «Leer» arranca en
el renglón que tiene debajo y, si la voz ya habla, moverla lleva allí la lectura. Quien lo dice es la vista, la única
que sabe qué hay bajo la banda: la posición guardada del lector va por fracción y es del EPUB, de modo que en un PDF
leído como texto valía siempre 0 y la voz arrancaba en lo alto de la hoja por mucho que el enfoque estuviera abajo. Mover solo la vista, como se hizo primero, falla en cuanto no queda desplazamiento
—el final de un capítulo, o cualquiera más corto que la ventana—: ahí la banda se quedaba arriba y la voz seguía
leyendo debajo del velo (el autor lo vio en la hoja 15 de su Mankiw). Su color, como el del papel y el de la voz, es un
dato que da Python: en QML no se escriben colores. El de la voz es **gris pizarra**, y a propósito: las cinco intenciones
son cinco tonos saturados (azul, verde, amarillo, morado, rojo), no queda ninguno libre, y lo que distingue a la voz es
estar apagada —que es justo lo que dice que es una marca de paso y no un resaltado propio—.

**Lo que no entra, y por qué.** Las partes del discurso piden un etiquetador entrenado (spaCy `es_core_news_sm`):
dependencia pesada para lo que menos sirve aquí. El diccionario de imágenes necesita un banco licenciado. La
traducción ya la cubre la Guía. Las sílabas son baratas (`pyphen`) pero sirven a quien decodifica palabras, no a quien
lee econometría: queda propuesta en estado.md.

Pruebas: `tests/test_voz.py` (troceado y reproducción, con un motor falso), `tests/test_inmersivo.py` (pintado, enfoque,
espaciado y reloj) y `tests/pilotar_banda.py`, que pilota la ventana de verdad con teclas y con la voz, lo único que ve
dónde queda pintada la banda. Capturas: `docs/figuras/nawinchay-voz-{claro,oscuro}.png` (la voz con el enfoque puesto)
y `-enfoque-{claro,oscuro}.png`.

### §2.15 La hoja del PDF leída como texto, sin convertirla (2026-11-28)

El Lector inmersivo (§2.14) dejó fuera el PDF, que es casi toda la biblioteca del autor. Él propuso convertirlos a
EPUB con Calibre y **borrar el PDF**. Se evaluó sobre una copia de su propio PDF (Dunlosky, `calibre_id` 11124, a dos
columnas) y se descartó con datos:

- **Los dos motores de Calibre intercalan las columnas**, renglón a renglón: «ing both the right learning strategies
  and background knowledge *gies that teachers could coach students to use without sacrificing* is important…». No es
  un ajuste que falte: el PDF no guarda columnas, guarda texto en coordenadas. Y un paper a dos columnas es el caso
  normal aquí, no el raro.
- **Borrar el PDF destruye lo que sostiene el método.** Las fichas citan la página impresa (`\parencite[p.~45]`) y un
  EPUB no tiene páginas; KOReader empareja por `#ko_md5` y convertir cambia el archivo; las glosas del PDF viven por
  rectángulo y página y no habría adónde llevarlas; Zotero enlaza el adjunto por su ruta. Además lo prohíben las
  reglas del repo. Si alguna vez se quiere el EPUB, va **como otro formato del mismo libro** («las variantes OCR son
  formatos, no libros»), nunca en lugar del PDF.

**En su lugar, la misma hoja se lee de otra manera.** Un conmutador «Hoja · Texto · Ambas» (Ctrl+T) la muestra como
texto que fluye, y entonces valen «Aa», la voz y el enfoque de línea. No se convierte, no se copia ni se toca el archivo.

**Las dos a la vez** (2026-11-28, lo pidió el autor leyendo): se lee por el texto y se mira la hoja impresa, que es por
donde se cita. No hubo sincronía que escribir, y por eso salió barato: las dos vistas se alimentan de `unidad`, que en
un PDF **es** la hoja, así que desplazarse por las hojas recarga el texto y pasar de hoja en el texto mueve la pila de
hojas. Lo único que hizo falta fue dejar de preguntar «¿estoy en modo texto?» —un booleano para tres estados— y pasar a
`vistaPdf` (`hoja`, `texto`, `paralelo`), de donde salen `enHoja`, que manda en el zoom y en las dos hojas, y `enTexto`,
que manda en `textoCapitulo`, en lo que pinta `pintarFlujo` y en cómo ancla `seleccionarFlujo`.

**La hoja sigue al texto también dentro de la hoja** (lo pidió el autor viendo las dos): el texto avisa por dónde va
—la banda si el enfoque está puesto, el primer tercio de la vista si no— y a qué altura cae, y la hoja se coloca para
dejar ese renglón a la misma altura. No se estima por porcentajes, que es lo que parecería barato y saldría torcido:
en una hoja de la muestra el 75 % del texto cae en el **24 %** del papel, porque se le quitaron encabezados y el resto
está en blanco. Se usa el anclaje de siempre, que devuelve la posición a su rectángulo impreso.

**Manda la vista que recibe el gesto** (2026-11-30). Al principio mandaba el texto y solo el texto: en paralelo el
vigía de la hoja dejaba de fijarla, con lo que las dos vistas no podían empujarse. El autor lo encontró enseguida con
el Manual de técnica legislativa del Congreso: desplazaba el papel con la rueda, llegaba al índice y el texto seguía
clavado en la hoja 1 —que es la portada, y está vacía—, así que la mitad derecha de la ventana estaba en gris.
Desplazar el papel es leer, y leer tiene que llevar el texto. Ahora las dos vistas avisan y cada una sigue a la otra:

- el texto avisa con `seguirTexto(posición, altura)` y la hoja se coloca (`seguirEnHoja`), como antes;
- la hoja avisa con `seguirHoja(hoja, dentro, altura)` —qué hoja queda a la altura de referencia y a qué fracción de
  su alto— y el texto va a ese renglón (`seguirEnTexto`); si con ello se cambió de hoja, el texto se recarga y el
  renglón queda pendiente hasta que el `TextEdit` vuelve a medir, igual que la frase que suena.

Lo que impide que se empujen ya no es callar a una, sino **un mando con dueño**: la primera que avisa manda durante
400 ms (`ESPERA_MANDO_MS`) y la otra calla mientras tanto. Hace falta porque cada vista avisa al cambiar su
desplazamiento, también cuando quien lo cambió fue el aviso de la otra: sin el candado, el menor desajuste se
realimentaría y las dos se irían libro adelante. El rato ha de durar más que el respiro con que avisan (50 ms el
texto, 250 ms la hoja).

La vuelta —de una altura del papel a un renglón del texto— **no se pregunta por coordenadas**. `getSelection` de
QtPdf exige que el punto caiga sobre texto, y entre dos renglones, en el margen o sobre una figura no contesta: sobre
la muestra, de seis alturas contestó una. `Pdf.posicion_fluida_en` parte el texto en dos una y otra vez preguntando
por la altura impresa de cada posición (el mismo anclaje de la ida) y devuelve el último renglón que queda por
encima; con catorce vueltas, una hoja de 16 000 caracteres queda por debajo de un renglón. Sobre el PDF del autor:
pedir el 40 % de la hoja 20 devuelve un renglón impreso al 40,0 %, y seis consultas cuestan 0,1 s.

**Salió barato porque las tres piezas ya estaban**: `Pdf.texto` envolvía `getAllText`, `Pdf.seleccion_por_indice`
traducía índices a rectángulos (`getSelectionAtIndex`) y `_normalizar_con_mapa` ya era el patrón de «texto
transformado + mapa a las posiciones originales». `Pdf.fluida` solo añade el mapa que faltaba, y con él el anclaje va
de ida y vuelta:

- **Ida**: se selecciona sobre el texto → `rango_crudo` → `seleccion_por_indice` → los rectángulos de siempre. Una
  glosa hecha leyendo el texto se guarda **exactamente igual** que una hecha arrastrando sobre la hoja, con su hoja y
  su página impresa. Se sigue citando por página.
- **Vuelta**: una glosa guardada se ubica por su texto (`Pdf.buscar`) y `tramo_fluido` la lleva a posiciones del texto
  corrido. Lo anotado en una vista se ve en la otra.

Medido sobre tres PDF, uno de ellos de los que el autor lee: **1 631 frases, ninguna mal anclada**. Las dos que
fallaban estaban en gráficos y enseñaron algo: una selección no puede ir del primer carácter al último, porque entre
dos vecinos del texto corrido puede haber mucho descartado en el crudo (el eje de años de un gráfico salía dentro del
pasaje). Va por **tramos seguidos**.
Extraer el libro entero cuesta 0,06 s.

**Lo que hubo que arreglar para que se leyera de corrido**, y que es la diferencia entre «hay texto» y «se puede
escuchar»: un PDF no guarda párrafos, guarda renglones, así que `getAllText` corta línea en cada renglón **visual** y
la voz se habría parado en cada uno (90 trozos en una hoja, contra 36 reales). `fluida` une el renglón que no cierra
frase, repara las palabras partidas (el guion de corte de QtPdf es U+FFFE) y quita los encabezados, pies y folios.

Reconocer el encabezado costó dos intentos; el segundo lo enseñó el autor con su Mankiw de 864 hojas, donde salía
«14 / Macroeconomía los efectos de la deuda pública». Contar repeticiones del primer y último renglón sin sus cifras,
mirando las 30 primeras hojas, falla en un libro largo: esas hojas son portada, créditos e índice, y el encabezado
alterna entre pares e impares y cambia por capítulo, así que ninguna variante llega al umbral. La señal buena no
necesita repetirse: **un encabezado lleva el número impreso de su propia página** y un separador. El conteo queda de
red, muestreando hojas de todo el libro. De paso, `_normalizar_con_mapa` ahora salta U+FFFE, así que `buscar` encuentra un pasaje aunque una palabra
esté partida: eso valía ya para las glosas que llegan de otros lectores.

La voz dejó de saber de formatos: pide `textoCapitulo` y encadena `unidad` con `unidades`, que son el capítulo de un
libro de flujo o la hoja de un PDF. Por eso, al acabar la hoja, sigue sola en la siguiente sin código nuevo.

En modo texto el `TextEdit` va en texto llano, no en HTML: así sus posiciones son **exactamente** las de `fluida`, sin
un paso de HTML que pudiera correrlas.

Lo que **no** arregla: un PDF escaneado no tiene nada que leer (necesita `ocrmypdf -l spa` antes); las fórmulas, las
tablas y las notas al pie salen como el texto que el PDF guarda, que no es su estructura.

Pruebas: `tests/test_inmersivo.py` y `tests/test_vista.py` (las tres vistas, que la hoja sigue al texto y que el
texto sigue a la hoja), y `tests/pilotar_paralelo.py` en la ventana de verdad.
Capturas: `docs/figuras/nawinchay-pdf-texto-{claro,oscuro}.png`, `-paralelo-{claro,oscuro}.png`.

### §2.16 La ventana no arma lo que nadie mira (2026-11-30)

El autor midió lo que importa: «he comparado con Okular y Okular abre un archivo casi al instante, mientras Ñawinchay
demora mucho». Medido aquí, con su Manual de técnica legislativa (108 hojas) y sin pantalla: **75 s** desde la orden
hasta la ventana, de los cuales 58 s eran cargar `Main.qml`. Okular no hace nada de eso porque no construye una
biblioteca ni siete paneles: pinta una hoja.

Dónde se iban. No en el PDF —abrirlo cuesta 7 ms y extraer el texto de sus 108 hojas, 0,6 s— sino en que **la ventana
se armaba entera al nacer**: las dos vistas (Biblioteca y Lectura), los siete paneles del margen y otro juego más de
los siete dentro del cajón del celular, que en escritorio no se abre nunca. Y varios de esos paneles preguntan al
disco al nacer, de modo que la construcción de la interfaz competía por el GIL con el hilo que estaba leyendo la
biblioteca: el 85 % del tiempo era YAML (`yaml.safe_load`, el cargador puro de Python), 604 fichas de evaluaciones
leídas dos veces y 2 701 fichas de escritos.

Lo que se cambió, todo en QML y sin tocar lo que hace cada panel:

- el margen arma **el panel que se está viendo** y los demás al elegirlos (`Perezoso`, en `PanelLateral.qml`); una vez
  armado, un panel se queda, así que conserva lo escrito y lo desplegado;
- el cajón del celular arma su margen cuando la ventana es angosta o cuando se abre;
- la vista Lectura se arma **con el primer libro**: sin libro no enseña nada (`Main.qml`).

Resultado. Comparando las dos versiones **alternadas**, tres corridas de cada una con el mismo libro y la misma
máquina, cargar `Main.qml` pasa de 30,2 · 24,8 · 22,7 s a **10,6 · 13,2 · 11,7 s**: menos de la mitad. Las cifras
sueltas bailan mucho —la primera medición del día, con todo frío, dio 58 s antes y 3,4 s después— porque dependen de
cuánto tarde en ese momento el hilo que lee la biblioteca, que es con quien compite la construcción de la interfaz;
por eso se miden alternadas. Sin libro, el proceso entero pasó de 24-26 s a 8,4 s.

Una trampa de QML por el camino: estos paneles son `ScrollView` con `contentWidth: availableWidth`, que es su ancho.
Dentro de un `StackLayout` eso no se nota, porque el layout les impone el tamaño antes de que nadie pregunte; dentro
de un `Loader`, Qt evalúa su `implicitWidth` al crearlos y avisa «Binding loop detected for property implicitWidth».
Se corta en el panel, que es de quien es el ciclo: `implicitWidth: 0` —no pide ancho, se lo dan—.

Lo que **no** arregla y queda medido: leer la biblioteca entera sigue costando 6,6 s en su hilo (4 s de ellos, los
cursos), con la ventana ya en pie; el motor de voz tarda 1 s en arrancar y se arranca siempre. El grueso de esos 6,6 s
no es de este repo: `curso_tomado.py` (core) relee el frontmatter de 604 fichas dos veces por curso, y ni él ni las
fichas de biblioteca-studio usan el cargador de libyaml, que está instalado y es diez veces más rápido
(medido: con `CSafeLoader`, cargar `Main.qml` bajaba de 58 s a 8,7 s antes de este cambio).

Pruebas: `tests/pilotar_paralelo.py` (los paneles duermen al abrir y nacen al elegirlos), en la ventana de verdad.

### §2.17 La rueda sobre la hoja: la vista deja de volver sola, y Ctrl acerca (2026-11-30)

Dos cosas que el autor midió con el ojo: «el scroll del PDF es muy lento, debe tener la velocidad que tiene Okular» y
«no me deja hacer el zoom con Ctrl y la rueda del ratón».

**Lo lento no era el paso: era que la hoja volvía sola.** Al ir a una hoja se la **ancla** mientras la vista se
asienta —las hojas tardan en tomar su alto y la escala, el ancho del panel—, y mientras el ancla está puesta, cada
cambio del alto del contenido vuelve a colocarla ahí; eso se añadió para que el PDF abriera en la hoja guardada y el
vigía no contara ese vaivén (§2.8). El plazo de 400 ms se reiniciaba **en cada medida**, y en un libro largo QtPdf no
para de medir: el ancla no se soltaba nunca. Medido con el Manual de técnica legislativa (108 hojas), la rueda movía
la hoja 72 px en la primera muesca y **ni un píxel más**: la medida siguiente la devolvía. Con cinco hojas de muestra
no se ve, porque ahí la vista se asienta enseguida.

Ahora el plazo se cuenta desde que se ancló (2,5 s como mucho, `anclaMaxima`) y, sobre todo, **cualquier gesto de
quien lee suelta el ancla**: la rueda y el arrastre. La hoja guardada manda hasta que alguien toca; desde ahí, manda
quien toca.

**La rueda, atendida aquí.** El Flickable la atendía con su propio paso, ese mismo 10 % de la vista por muesca. Ahora
la atiende un `WheelHandler` antes que él y la da por atendida: un cuarto de la vista por muesca (`pasoRueda`), que
es lo que se siente como un lector de PDF. El desplazamiento fino del trackpad (`pixelDelta`) se le sigue dejando al
Flickable, que es quien sabe hacerlo suave.

**Y el zoom con Ctrl funcionaba a medias, que es peor que no funcionar.** El `WheelHandler` de Ctrl acercaba, pero no
marcaba el evento como atendido, así que el Flickable lo tomaba **además** y desplazaba 72 px mientras se acercaba; y
al cambiar la escala la vista saltaba al principio de la hoja. Entre las dos cosas, lo que se veía era una hoja que
brincaba. Ahora el evento se da por atendido y, antes de cambiar la escala, se apunta qué se estaba mirando (hoja y
fracción de su alto, con la misma referencia del vigía) para volver ahí: acercar cuatro muescas y alejar cuatro deja
la hoja y el renglón donde estaban.

Pruebas: `tests/test_raton.py` (la rueda desplaza la hoja y con Ctrl acerca), en la ventana de verdad y con
eventos de rueda de verdad. Comprueba lo que el arreglo garantiza —que el gesto suelta el ancla—, porque el síntoma
(la vista que vuelve) necesita un libro largo que la muestra no tiene.

### §2.18 La mesa de trabajo de un escrito como estante (2026-12-01)

Lo que el autor perdía: tiempo. Cada vez que quería leer las fuentes de un trabajo tenía que buscarlas en la
biblioteca **una por una**, por número de Calibre o por autor, sin más guía que la memoria de qué obras eran.

El artefacto que faltaba tiene nombre —la **mesa de trabajo**: el conjunto de obras que un trabajo tiene abiertas
sobre el escritorio— y su nivel A ya estaba hecho aguas arriba (biblioteca-studio, decisiones §9.24): un escrito **ya
es** una mesa, porque su manifiesto `fuentes.yml` declara qué obras usa y por qué, y `lib/consulta.py fuentes <carpeta>`
la publica resuelta contra el índice compartido. Aquí no se inventa nada de eso: la mesa es **un estante más**,
`escrito:<proyecto>`, al lado de `curso:`, `serie:` y `md:`. Ninguna base nueva, ninguna llamada nueva para el QML,
ninguna escritura: lo que llega resuelto se muestra.

**El orden del manifiesto es lo que la mesa aporta.** No es alfabético ni por última lectura: es el orden en que el
autor puso las obras sobre la mesa. Por eso `escrito:` entra en la lista de estantes que `ordenar()` deja en paz,
junto a «Por fichar», «Para repasar hoy» y los cursos. Se ve en la prueba: la última fuente de la mesa es la que se
está leyendo, y por última lectura saltaría al principio. Si quien lee pide otro orden (título, autor, avance), se le
obedece: lo que se conserva es el orden **por omisión**.

**Lo que le falta a la mesa se muestra, atenuado; no se esconde**, porque saber qué le falta es parte de la mesa. Son
tres situaciones distintas y el estado de la fila las dice con sus palabras: la obra **declarada que el índice ya no
tiene**; la que **todavía no está catalogada** (la entrada no lleva `calibre_id`: es del paso 02 del Método
Documental, no de la cita); y la que está **en la biblioteca sin archivo que abrir**. Y una cuarta que no es falta
pero hay que saberla antes de citar: cuando la clave con que compila el escrito no es la de Better BibTeX
(`discrepa_clave`), la fila lo avisa y muestra la del escrito, que es la que no rompe su `.bib`. Atenuarlas no costó
QML: `FilaLibro.qml` ya baja la opacidad de una fila con `existe === false` —se hizo para los archivos que ya no están
en su ruta—, y una fuente que falta es el mismo hecho: declarada y no está.

**No todas las fuentes son un libro del catálogo.** `catalogo()` solo guarda lo que tiene PDF o EPUB, que es lo que
aquí se lee; en un informe de seis fuentes, dos eran notas de prensa guardadas (`.zip`). Para esas, `fila()` sola
diría «Sin título»: las arma `_fila_de_fuente` con lo que el manifiesto y el índice sí saben (título, autores, año,
portada) y las marca `fuera`, el camino que ya usan las hojas de cálculo de un curso, así que se abren con su
aplicación y la ventana lo dice. Sus cifras van vacías (`metricas: []`): fuera del catálogo no hay subrayados ni
fichas que contar, y un «0 subrayados» sería un cero inventado.

**La fila lleva la ruta que el manifiesto ya resolvió.** `fila()` solo conoce la ruta de un libro **abierto aquí**
(la saca de los recientes o del diario), así que una fuente nunca leída llegaba sin ruta y había que volver a
preguntarle al resolutor de Calibre al hacer clic. La mesa ya la trae del índice: se pone, y así la fuente se abre
con un clic y se tiñe si es la que está abierta.

**Qué escritos son mesas, y en qué orden.** Solo los que declaran fuentes: de 91 escritos, 25 (los demás no son una
mesa, son una carpeta). Van de la mesa armada más recientemente a la más vieja, por la fecha del propio manifiesto.
Leerlas todas cuesta 1,94 s medidos, en el mismo hilo que ya lee el catálogo, la base y los cursos; la cifra de cada
estante es cuántas fuentes tiene, y su detalle, qué le pasa a la mesa: «6 fuentes · 2 faltan · 1 sin archivo · 4 sin
fichar».

**`--mesa <proyecto>`** arranca la ventana en una mesa: el proyecto exacto o lo que la nombre sin ambigüedad
(«senado»), que es lo que se puede escribir a mano. No se adivina: si dos mesas calzan, ninguna. Y la biblioteca se
lee en un hilo, así que la mesa pedida al arrancar se fija **cuando la lectura termina**, no antes.

Degradación, como en el resto: sin biblioteca-studio, sin escritos o con un manifiesto roto, el grupo no aparece (y
un manifiesto roto no se lleva las demás mesas) y la ventana sigue andando.

Pruebas: `tests/test_mesas.py`, al estilo de `tests/test_cursos.py` —el precedente de un grupo de estantes alimentado
por otro repo—. El contrato de `fuentes` se sustituye por sus claves (las que declara
`../biblioteca-studio/docs/consumidores.md`): producirlo bien es asunto de ese repo y de sus siete pruebas; aquí se
prueba que Ñawinchay lo consume bien, y así ninguna prueba abre la biblioteca de Calibre real ni escribe en ninguna
base. Y en la ventana de verdad, `capturar.py --libro ninguno --mesa`, que resuelve la mesa de muestra con el
`consulta.py` de verdad: `docs/figuras/nawinchay-mesa-claro.png` y `-oscuro.png`.

### §2.19 Las mesas que el autor guarda él mismo, sin repetir las que ya están (2026-12-01)

El estante de §2.18 solo sabía de las mesas que **son** un escrito. Faltaba el otro nivel, que biblioteca-studio hizo
el mismo día (su §9.25, `../biblioteca-studio/lib/mesas.py`): las mesas que el autor arma y guarda él, para lo que
estudia antes de que sea el manifiesto de ningún escrito —su caso, las normas de un proyecto de ley—. Viven fuera de
los repos
(`$XDG_DATA_HOME/biblioteca/mesas/`, o `MESAS_DIR`) y se leen con dos órdenes nuevas, `mesas` y `mesa <nombre>`.

**No hubo que tocar cómo se pinta una fila.** `mesa` sale del mismo resolvedor que `fuentes` y devuelve las mismas
claves, así que el armador de filas de §2.18 pasó a ser uno solo (`_filas_de_obras`) para las dos clases de mesa, y
`escrito:` y `mesa:` son dos nombres de estante con el mismo contenido detrás. Esa es la prueba de que el contrato de
biblioteca-studio estaba bien puesto: el consumidor no se enteró.

**El solapamiento, que es la decisión de verdad.** Las seis mesas guardadas del autor tienen hoy `origen: escrito` y
apuntan a un escrito que la columna **ya muestra**. Listarlas sin más le daría la misma lista dos veces con dos
nombres, que es peor que no tenerlas. Pero tampoco son una copia inútil: una mesa guardada es una copia **congelada y
editable**, y puede divergir. Se midió antes de decidir, que es lo que evitó elegir mal: **cuatro de las seis repiten
obra por obra lo que su escrito declara y dos no** —10 de 18 y 1 de 3, porque el autor les quitó justo las obras que
el índice no tiene—. Una regla fija habría acertado en un caso y fallado en el otro.

Así que la regla **se calcula, no se supone**: una mesa guardada entra en la columna cuando dice algo distinto de su
escrito (las mismas obras, en el mismo orden y con el mismo porqué: si cambia cualquiera de las tres, es otra mesa),
y entonces su entrada dice **en qué** se distingue («10 obras · 10 de las 18 fuentes de su escrito»). Cuando repite,
no se lista, pero el escrito dice «con mesa guardada», para que el autor sepa que la copia existe y está en paz con
su manifiesto. No se esconde nada que no sea, demostradamente, lo mismo.

**Una mesa que no sirve a ningún escrito no habla de fichas.** `fichas` vale 0 ahí no porque no se haya fichado sino
porque no hay escrito donde contar, así que la cifra «N sin fichar» no sale: diría una falsedad. En su lugar, la
entrada dice de dónde salió («de un manifiesto de normas», «de un .bib», «del catálogo»), como un curso dice su
modalidad.

**`--mesa` sigue nombrando una sola cosa: una mesa.** Da igual que sea la de un escrito o una guardada; eso es un
detalle de dónde vive, no del artefacto. Se busca el nombre exacto de una guardada, luego el proyecto exacto de un
escrito y, si no, lo que la nombre sin ambigüedad **de entre las que están en la columna** —buscar entre todas haría
ambigua cualquier mesa guardada que repite a su escrito, justo por el título que comparten—. Si dos se llaman igual,
ninguna: no se adivina. Y el nombre exacto de una guardada que repite a su escrito lleva al estante del escrito, que
es el que está en la columna con esa misma lista.

**Un fallo que salió al capturar la ventana, y que no era de la captura.** La mesa pedida se descartaba con la primera
lectura que no la tuviera, y encima avisaba de que no existía. Cuando la biblioteca se relee mientras se leía (lo que
pasa si algo cambia entre que arranca la lectura y termina), esa primera lectura es la vieja: la mesa estaba, la
ventana decía que no. Ahora lo pedido **sobrevive** a una lectura que no lo encuentra mientras quede otra en camino, y
el aviso solo sale cuando ya no viene ninguna.

Las pruebas y las capturas nunca leen el almacén del autor: `MESAS_DIR` va a un temporal en `tests/conftest.py` y en
`capturar.py`, como la base de lectura y los datos. Importa más de lo que parece: sin eso, una figura de este repo
—que es público— saldría con los títulos de sus mesas reales.

Pruebas: `tests/test_mesas.py` (14), con el contrato de `mesas`/`mesa` sustituido por sus claves y una que comprueba
la costura con el lector de verdad de biblioteca-studio sobre un `MESAS_DIR` de juguete. En la ventana,
`capturar.py --libro ninguno --mesa guardada`: `docs/figuras/nawinchay-mesa-guardada-claro.png` y `-oscuro.png`.

### §2.20 Las mesas, agrupadas por tipo; y las dos columnas, ajustables (2026-12-02)

Dos cosas que el autor pidió sobre una captura de la ventana: «esta sección de mesa de trabajo quiero poder agrupar
por tipo, monografías, leyes, tesis… etc y no estoy viendo de las leyes, ya quiero ver las leyes en la mesa de
trabajo», y «quiero poder ajustar estas dos columnas», señalando la de los estantes y la de «Para hoy».

**El tipo lo declara el escrito; aquí solo se le pone nombre.** biblioteca-studio publica desde hoy `tipo` en
`escritos` y en `mesas` (§9.26), con vocabulario cerrado: `tesis · monografia · ensayo · articulo · informe · libro ·
normas · lectura`. No se deduce del prefijo de la carpeta (`monographs/…`): hoy coinciden, pero el que manda es el
declarado, y deducirlo aquí sería tener el dato en dos sitios y que un día discrepen. Los rótulos sí son cosa de esta
ventana, y se eligen con las palabras del autor: `normas` se rotula **«Leyes»**, que es como las llamó él.

**Las dos clases de mesa van en el mismo grupo de tipo**, y no cada una en el suyo. Es forzoso y además es lo
correcto: `normas` y `lectura` son tipos que **solo** puede tener una mesa guardada, así que las «Leyes» que el autor
quería ver no existirían si las guardadas siguieran en un grupo aparte. Dentro de un grupo, una mesa guardada y su
escrito se distinguen por el detalle que ya traían de §2.19 («10 obras · 10 de las 18 fuentes de su escrito»), y la
que repite a su escrito sigue sin listarse.

**Los grupos van por su mesa más reciente**, y dentro de cada uno, la más reciente primero. No hay una lista de
preferencias escrita a mano: el tipo en el que se está trabajando sube solo. Hoy eso pone «Leyes» arriba, que es
justo lo que el autor pedía ver, pero no porque se lo haya puesto ahí.

**Un fallo que solo se vio con los datos de verdad.** Ordenar por «lo más reciente del grupo» con la fecha de primera
clave **parte los grupos**: todas las mesas guardadas llevan la fecha del día en que se tocaron, así que dos grupos
empatan, y con el empate la segunda clave intercala las entradas de uno con las del otro. En la columna salió
«Leyes · Monografías · Leyes · Monografías», y como el ListView separa por `grupo`, el mismo rótulo habría aparecido
dos veces. Se arregla ordenando los grupos **primero** y dándoles un número: la clave de grupo no puede ser algo que
empate. La prueba que había no lo cazó porque sus grupos empatados tenían una sola entrada, y una entrada no se
intercala consigo misma; ahora hay otra con dos y dos.

**Las dos columnas, con el mismo mecanismo que los paneles de la lectura.** Las tres columnas de la Biblioteca pasan a
una `SplitView`: el borde se arrastra y el ancho se guarda en los ajustes (`biblioteca.fijarAnchos`, como
`lector.fijarAnchos`), así que la sesión siguiente lo encuentra. Los dos separadores que había a mano se van, porque
el tirador lo pone la `SplitView` y dejarlos le robaría el sitio al arrastre. La columna de los estantes va de 8 a 30
unidades de rejilla y «Para hoy», de 12 a 30; un 0 al guardar significa «esa columna no estaba a la vista» y no se
guarda, para que esconder «Para hoy» no borre su ancho.

Y, ya que la queja era que los títulos salen cortados, la entrada de un estante enseña en una ayuda emergente su
título entero y su detalle, que si no solo se ve cuando está elegida. Lo que no se hizo: dar a elegir entre «ver
todas las mesas» y «ocultar las que repiten», porque nadie lo pidió y la regla de §2.19 ya se calcula sola.

Pruebas: `tests/test_mesas.py` (18) para el tipo declarado, el empate de grupos, la degradación sin `tipo` y el grupo
que sube; `tests/test_fase5.py`, el ancho que se arrastra y se recuerda. En la ventana,
`capturar.py --libro ninguno --mesa [--anchos 330,230]`: `docs/figuras/nawinchay-mesa-{claro,oscuro}.png` y
`nawinchay-mesa-anchos-{claro,oscuro}.png`, donde se ve que con la columna ancha ya no se corta ningún título.

### §2.21 Crear y editar una mesa desde la ventana, por la puerta de `mesas.py` (2026-12-02)

El autor preguntó si las mesas se crean solas o a mano. Se crean de las dos maneras —la de un escrito sale sola de su
manifiesto; las guardadas se arman con una orden— y, como él no corre órdenes, las guardadas se las tenía que crear
una sesión. Pidió poder hacerlo desde el lector: «Sí, agrégalo».

**Una sola puerta, y no es esta ventana.** `../biblioteca-studio/lib/mesas.py` de biblioteca-studio es el único escritor de
`<datos>/biblioteca/mesas/` y así se queda: Ñawinchay lo carga por ruta (`estudio.mesas()`, como `consulta.py`) y le
pide `crear`, `anadir`, `quitar` o `borrar`. Aquí **no se arma ningún YAML de mesa**, igual que lo anotado solo entra
a la base de lectura por `base.importar`. La clave para citar la pone el índice, no la ventana, y en el archivo no
entra ninguna ruta física: una mesa guarda referencias.

**Simular antes de escribir, como el volcado.** Cada operación llama a la orden dos veces: la primera sin aplicar, que
devuelve el plan, y solo si el plan sale limpio, la segunda aplicando. Si no sale limpio no se escribe nada y se dice
por qué, con las palabras de la puerta: una mesa que ya existe manda a «añadir» (`crear` no la pisa), una obra que ya
estaba se dice y no toca la fecha de la mesa, y una obra que el índice no tiene no entra.

**Lo que no puede ir en una mesa se dice, no se intenta.** Un archivo suelto —uno de Descargas, un Markdown— no es una
obra de la biblioteca y no tiene `calibre_id`: el menú de su fila lo deja deshabilitado y, si se fuerza, la ventana lo
explica en vez de escribir media mesa.

**Borrar usa la maquinaria que ya existe**, no un diálogo propio: la acción se registra con `operacion="eliminacion"`,
`confirmar=True` y sus `consecuencias`, que es lo mismo que hace el volcado a la base (§2.4) y lo que gui-comun sabe
enseñar. El texto dice lo único que importa: se pierde la lista y el porqué de cada obra, y **los libros, las fichas y
lo subrayado no se tocan**, porque una mesa solo guarda referencias. Se habilita solo cuando hay una mesa guardada a
la vista.

**El tipo se elige al crearla** porque es lo que decide su grupo en la columna (§2.20), y el vocabulario llega de
Python: el QML no inventa ni los tipos ni sus rótulos. El origen que se guarda es `catalogo`, que es la verdad —las
obras salen de la biblioteca, que es lo único que esta ventana sabe ofrecer—, y no `mano`.

**Solo se editan las guardadas.** La mesa de un escrito es su `fuentes.yml`: se edita donde se escribe, en el escrito,
no en el lector. Si alguna vez conviene lo contrario, es una decisión de escritura, no de lectura.

Pruebas: `tests/test_mesas.py` (20), dos de ellas con la **puerta de verdad** sobre un `MESAS_DIR` temporal y el
Calibre de muestra —crear, añadir, no duplicar, quitar y borrar, comprobando el YAML que escribe `mesas.py`—, y una
que comprueba que lo que no se puede poner se dice y no escribe nada. En la ventana, el menú de una fila:
`docs/figuras/nawinchay-mesa-menu-{claro,oscuro}.png`.

### §2.22 El porqué prestado se dice, y una mesa rota se ve rota (2026-12-02)

biblioteca-studio hace que una mesa **herede** el porqué que el autor ya escribió para esa obra en algún escrito suyo
(su §9.27), y lo marca con `heredado`: de qué escrito se copió. Las dos claves nuevas de su contrato —`heredado` en
`mesa` y `error` en `mesas`— cambian algo aquí, y las dos por la misma razón: lo que no es de esta mesa no puede
parecerlo.

**Un porqué heredado se dice en la fila, con el trabajo de donde salió.** No es un adorno: se ve en los datos del
autor. Su mesa de derechos de estudiantes heredó 13 porqués, y uno de ellos —«apartados 8», para la Ley General de la
Persona con Discapacidad— viene de su monografía de anomalías genéticas, que no tiene nada que ver con el tema. Otro,
«Art. 79» para la Constitución, salió del informe del PAE y es correcto de origen pero escrito para otro propósito: la
iniciativa de gasto, cuando en una mesa de derechos pesan los arts. 13 a 17. En una fila, delante del detalle y sin
más, los dos se leen como el porqué **de esta mesa**. Así que la fila dice «el porqué es de «<el escrito>»», con su
título y no con su ruta.

**Qué compara exactamente, porque no es lo que parece.** La marca sale cuando el escrito del que se heredó no es
**aquel al que la mesa sirve** (`escrito` de la mesa). No se mira de dónde vienen las demás: no hay ninguna regla de
mayoría. La consecuencia es la que se ve en esa mesa: como el autor la armó del catálogo, **no sirve a ningún
escrito**, así que las 13 llevan la marca —las 12 del informe del PAE incluidas—, y solo quedan sin ella las obras sin
porqué y las que lo tienen escrito a mano. Es repetitivo y es la verdad: en una mesa sin escrito propio, cada porqué
que se enseña se escribió para otro trabajo. Se descartó marcar solo «la excepción» —la procedencia distinta de la
mayoría— porque eso sí sería adivinar: acierta con 12 contra 1 y falla con 7 contra 6, y en una mesa repartida en dos
mitades marcaría la mitad equivocada sin que nada avise.

**Una mesa que no se puede leer se muestra rota.** Antes desaparecía de la columna: `mesa <slug>` lanzaba y aquí se la
saltaba. Desaparecer es la peor respuesta —el autor creería que nunca la armó— y además el caso es real: una mesa es
un YAML pensado para editarse a mano, y lo que se edita a mano se rompe a mano (lo encontré rompiendo el mío al
preparar una captura, §2.19). Ahora entra en la columna con cero obras y su error en el detalle, que es lo mismo que se
hace con la obra que le falta a una mesa (§2.18). Una mesa rota tampoco se da nunca por repetida de su escrito: sin
obras que comparar, no hay nada que repetir.

Lo que no se hizo: enseñar la ruta del escrito del que se heredó (el título dice más y cabe), ni distinguir en la fila
un porqué heredado del escrito al que la mesa sirve (es el suyo), ni dar a elegir entre ver o no la procedencia.

Pruebas: `tests/test_mesas.py` (21), con el caso de los datos del autor —una mesa sin escrito propio, donde se marcan
todos los heredados y no el escrito a mano, y otra que sí sirve a un escrito, donde el suyo no se marca— y con la mesa
rota, que ahora se comprueba presente en vez de ausente. En la ventana,
`docs/figuras/nawinchay-mesa-guardada-{claro,oscuro}.png`.

### §2.23 Escribir el porqué de una obra desde la ventana (2026-12-02)

Lo pidió el autor después de ver que seis de las diecinueve obras de su mesa de derechos de estudiantes no tenían
porqué y no podían heredarlo de ninguna parte: son justo las del núcleo del tema —la Ley 30512 y su reglamento, el
D.S. 011-2012-ED, la Ley 32304, el Código de los Niños y Adolescentes y la Convención sobre los derechos del niño—, y
ningún escrito suyo las declara porque ese trabajo todavía no existe como escrito. Ahí no hay nada que heredar: el
porqué lo tiene que escribir él.

**No se pudo hacer hasta que hubo puerta.** Desde §2.21 esta ventana escribe las mesas solo por `mesas.py`, y esa orden
no tenía forma de cambiar el `uso` de una obra ya puesta: `anadir` no pisa una obra que ya está (y hace bien: protege
el porqué que el autor escribió) y `crear --rehacer` rehace la mesa y se lleva todos los porqués. Se pidió, y
biblioteca-studio la hizo (`editar <mesa> <calibre_id> --uso …`, su §9.28). Montar antes un diálogo que no pudiera
guardar habría sido fingir que estaba hecho.

**El diálogo abre con el porqué que ya hay** —heredado o escrito a mano— y lo deja seleccionado, porque reescribir es
lo normal y empezar de cero, la excepción. Guardarlo vacío quita el porqué, que es una operación legítima («esta obra
está aquí y todavía no sé para qué»). Pedir lo mismo que ya estaba no se envía: la puerta no lo tomaría por cambio y
la fecha de la mesa no tiene por qué moverse.

**La marca de prestado se borra sola, y eso es del contrato.** `editar --uso` borra `heredado`, así que en cuanto el
autor reescribe el porqué de una fila, el aviso «el porqué es de «…»» (§2.22) desaparece de ella. Es lo correcto:
sería falso decirle que viene de otro escrito una frase que acaba de escribir él. De paso resuelve por su cuenta lo
repetitivo de esa marca en su mesa —doce filas con el mismo aviso—: cada porqué que reescriba se queda sin él.

**De qué trabajo venía se pasa como campo de la fila** (`prestado`), no leyendo el texto del estado. La primera versión
lo sacaba partiendo esa cadena, que es frágil y ata el diálogo a cómo se redacta un aviso; el QML lee un campo, como
hace con el `uso`.

Lo que no se hizo: editar la `nota` (la puerta la admite, pero en la fila no se enseña y no habría dónde verla), ni
editar el porqué de la mesa de un escrito, que es su `fuentes.yml` y se edita en el escrito (§2.21).

Pruebas: `tests/test_mesas.py` (22), con la puerta de verdad sobre un `MESAS_DIR` temporal: el porqué se escribe y
`heredado` se va, pedir lo mismo no escribe, vaciarlo lo quita, y fuera de una mesa guardada no se escribe nada. En la
ventana, `capturar.py --libro ninguno --mesa guardada --porque`:
`docs/figuras/nawinchay-mesa-porque-{claro,oscuro}.png`.

Un aviso que no es de este cambio: `Kirigami.Dialog` informa de un «binding loop» en `y` al abrirse. Sale también con
`DialogoFichar`, que es anterior, así que es del componente y no de estos diálogos; se comprobó abriendo los dos.
