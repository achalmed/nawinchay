---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — nawinchay

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace a
este archivo. Léase antes: `README.md`, `estado.md`, `docs/decisiones.md`, `docs/propuesta.md` (el diseño y las fases)
y, para la ventana, `studio/README.md` y `gui-comun/CLAUDE.md`.

## Reglas que no se negocian

- **Lo de biblioteca-studio se escribe solo por su puerta**, cargada por ruta y simulando antes de aplicar: la base de
  lectura (subrayados, notas, progreso, horas) **solo por `base.importar`** (`entorno.lectura_base()`, con el origen
  `nawinchay`) y las mesas guardadas **solo por `../biblioteca-studio/lib/mesas.py`** (`estudio.mesas()`, §2.21). Ni SQL
  sobre `lectura.sqlite`, ni base propia de anotaciones, ni YAML de mesa armado aquí; su esquema se cambia allá (§1.3).
- **Calibre y Zotero, nunca**: ni se escriben ni se abren para escribir; la ruta de un libro sale de
  `core/py-common/biblioteca.py` (solo lectura). Lo anotado llega a Zotero y KOReader por la vuelta de la base.
- **Nunca se escribe en el libro** (PDF o EPUB). Lo propio va al diario (`<datos>/diario/`), fuera de los repos.
- **Simular antes de escribir en la base**: `Diario.volcar()` simula por omisión; el volcado de la ventana simula y
  luego aplica, y Ctrl+Intro confirma con sus consecuencias.
- **Pruebas y capturas solo sobre la muestra** (`studio/nawinchay_app/muestra.py`, texto propio) y con la base, los datos,
  los respaldos y la caché en carpetas temporales (`tests/conftest.py`, `studio/capturar.py`). Nunca la base real.
- **La ventana, de la familia de los studios**: cero colores, fuentes o radios propios en QML (los de las intenciones
  son datos que llegan de Python; `tests/test_ventana.py` lo vigila); Python no construye interfaz y QML no escribe;
  una operación existe una vez, en `Acciones`; la barra de menú registra los atajos; avisos sin decisión a las
  notificaciones de Plasma (`Mensajes`), lo efímero como `pista`.

## Cómo se verifica un cambio

```bash
tests/run.sh                                                    # motores, diario y volcado, la ventana con /usr/bin/python3
/usr/bin/python3 studio/capturar.py /tmp/x.png --libro epub --esquema ~/Documents/lliphi/generado/esquema/LliphiOscuro.colors
( cd .. && python3 core/archivos.py validar nawinchay )         # requisitos V
( cd .. && python3 core/suites.py validar )                     # suite.yml
```

`tests/run.sh` corre pytest con el `python3` del PATH (el que lo tiene); la ventana se prueba en un proceso hijo con
`/usr/bin/python3` (el único con Kirigami).

## Detalles que cuesta redescubrir

- En `QTextDocument`, `<a name="nK">` marca solo el primer carácter del nodo (`Mapa` en `motor_epub.py`): el nodo va
  hasta la siguiente ancla o el fin del bloque. Las posiciones del `TextEdit` de QML y las del `QTextDocument` de
  Python coinciden porque ambos importan el mismo HTML.
- `Nodo` es `@dataclass(eq=False)`: comparar por campos recorre padre ⇄ hijos en ciclo (RecursionError con EPUB reales).
- Pintar las glosas del EPUB: `pintarFlujo(textEdit.textDocument)` cambia el formato en su lugar (sin recargar el texto,
  sin perder el desplazamiento); quitar los fondos va fragmento por fragmento para no borrar las anclas.
- `getSelection` de QtPdf necesita que el primer punto caiga sobre texto; `buscar` reubica un pasaje por su texto con
  los espacios colapsados y sin guiones de corte de línea.
- La base no es WAL y el ciclo de cada hora de biblioteca-studio puede tenerla ocupada: un volcado fallido deja lo
  pendiente en el diario y se reintenta.
- zsh no separa palabras: los bucles de capturas, con `bash -c`.
- **Un PDF se lee como texto sin convertirlo** (§2.15): `Pdf.fluida(hoja)` da el texto corrido **y un mapa** a los
  índices crudos; de ahí `seleccion_por_indice` saca los rectángulos, así que anotar leyendo el texto ancla igual que
  anotar sobre la hoja. Nunca se convierte ni se borra un PDF: se perderían la página impresa (las fichas citan por
  ella), el `#ko_md5` con que KOReader empareja y el anclaje por rectángulo de las glosas. Calibre, además, intercala
  las columnas: se midió.
- `getAllText` corta línea en cada renglón **visual**, no por párrafos: sin unir renglones la voz se para en cada uno
  (90 trozos por hoja contra 36 reales). Los encabezados y pies se reconocen comparando el primer y el último renglón
  de cada hoja **sin sus cifras**.
- En modo texto el `TextEdit` va en **texto llano**, no en HTML: así sus posiciones son exactamente las de `fluida`.
- **La voz dice frases porque el motor no da palabras** (§2.14): `speechd` (el único de esta máquina, sobre espeak-ng)
  no declara `WordByWordProgress` y no emite `sayingWord` ni una vez; su `pause()` además **corta** la locución y el
  estado nunca llega a `Paused`. Por eso `voz.Reproduccion` hace la pausa (callar y recordar el tramo) y se encadena
  `say()` frase a frase, que no deja hueco audible (~0,00 s medido). Antes de rediseñar nada, remedir con
  `engineCapabilities()`: si algún día declara la palabra, el pincel ya está puesto.
- **Un `Tramo` lleva dos textos**: `texto` (el del libro, cuyas posiciones son las del `QTextDocument`: con eso se
  resalta) y `dicho` (abreviaturas, voladitas y griegas en palabras: con eso se habla). Expandirlas en el sitio correría
  las posiciones y rompería el anclaje. La misma tabla evita cortar la frase en «art.» o «p. ej.».
- **Escribir en un `QTextDocument` mientras se recorren sus fragmentos lo tumba** (SIGSEGV): `_quitar_fondos` apunta
  primero y despinta después. Y `mergeCharFormat` solo aplica lo que el formato **trae puesto**, así que un
  `clearBackground()` fusionado no despinta nada: se despinta con un pincel `NoBrush`.
- **`Keys.onPressed` solo salta en quien tiene el foco activo**, y en el lector nadie lo pedía: las flechas del enfoque
  de línea no llegaban a ninguna parte hasta que se hacía clic en el texto. La vista nace con `focus: true` y al
  **encender** el enfoque el texto se lleva el teclado; se mira el valor de `enfoqueLineas`, no `ajustesCambiados`, que
  salta también al cambiar la letra (si no, «Aa» perdería el foco mientras se usa). Lo fija
  `tests/pilotar_banda.py`, que pilota la ventana con teclas de verdad (y, con `--voz`, con la voz andando).
- **Una ventana sin pantalla no se dispone hasta que algo la dibuja**: con solo `processEvents()` el Flickable mide
  0×0 y cualquier comprobación de geometría pasa sin comprobar nada. `grabWindow()` fuerza el dibujado síncrono; y para
  que el QML navegue al lector hay que emitir `biblioteca.abrirRuta`, no llamar a `lector.abrir`. Las animaciones
  tampoco avanzan solas, así que antes de mirar (o de capturar) dónde quedó pintada la banda hay que apagar su
  `Behavior`; y la disposición del texto llega **después** del `textChanged`, por eso la frase de la voz se vuelve a
  traer en `onContentHeightChanged`, que es lo que cambia cuando ya está dispuesto.
- **Qué se mira en una hoja no se pregunta por coordenadas** (`getSelection` pide texto bajo el punto): §2.15 y §2.16.
- **Dentro de un `Flickable` conviven dos sistemas de coordenadas**: lo que cuelga del `contentItem` (lo normal, como
  los dos velos del enfoque) va en el contenido y necesita `raiz.contentY +` para quedarse quieto en la vista; lo que
  lleva `parent: raiz` (el fondo, el contenedor de los botones ↑↓ de la banda) va **en la vista**, y sumarle `contentY`
  lo echa fuera de la pantalla al bajar por la hoja. No se ve en las capturas, que salen con la hoja arriba. Si son
  varios, se reparenta **un solo contenedor**, no cada delegado de un `Repeater`: uno a uno dejan de ser hermanos y Qt
  avisa `stackAfter … must be a sibling`.
- **Quien entra al bucle de eventos por su cuenta cierra la ventana él mismo**: `ejecutar()` llama a `cerrar()`, que
  destruye ventana y motor antes de que Python libere lo expuesto; sin eso cada ligadura viva grita (300 `TypeError:
  … of null`, que no se arreglan con guardas en el QML). Y no se baja por el árbol entero buscando un Item: hay Items
  de Kirigami que ni responden a `metaObject` y envolverlos acaba en violación de segmento; se va por `objectName`.
- El plugin del motor no viene con `libqt6texttospeech6`: hacen falta `qt6-speech-speechd-plugin` **y**
  `python3-pyside6.qttexttospeech`, o `availableEngines()` sale vacío (la ventana lo dice y sigue andando).
- Las capturas mueren con SIGSEGV si `QT_QPA_PLATFORMTHEME` trae cualquier valor (pasa también con `--libro ninguno`):
  `export QT_QPA_PLATFORMTHEME=""` antes de `capturar.py`. `capturar.py --voz` usa un motor de muestra que no suena.
