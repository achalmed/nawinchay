---
tipo: readme
estado: activo
actualizado: 2026-11-19
---
# nawinchay/ — Ñawinchay, el lector principal del ecosistema (PDF y EPUB)

<!-- suites:inicio -->
Suites de esta carpeta (1); índice global en `meta/INDICE_SCRIPTS.md`. Patrón: M main · C config · L lib.

| Suite | Carpeta | Objetivo | Escribe en | Simula | Timer | Estado | Patrón |
|---|---|---|---|---|---|---|---|
| `nawinchay` | [nawinchay/studio](studio/) | biblioteca | archivos | no |  | activo | `M··` |

<sub>Bloque generado desde los `suite.yml` por `core/suites.py generar` (2026-11-19); no se edita a mano.</sub>
<!-- suites:fin -->

## Qué es

El lector del ecosistema: **PDF, EPUB y Markdown** con las anotaciones de todos los lectores (KOReader, Zotero, Okular, Yachay y
lo anotado aquí) en un solo margen. Lo que se anota va a la **base de lectura** de Biblioteca Studio, la fuente única
de subrayados, notas, progreso y horas, y desde ella vuelve a los demás lectores. *Ñawinchay* es «leer» en quechua
(de *ñawi*, ojo).

![La Biblioteca: estantes, lo que se lee y «Para hoy»](docs/figuras/nawinchay-biblioteca-claro.png)

![El PDF con su índice, sus glosas y la barra de lectura](docs/figuras/nawinchay-pdf-claro.png)

![Un clic sobre un resaltado: su menú](docs/figuras/nawinchay-pdf-menu-glosa.png)

![Dos hojas, la hoja entera y el índice](docs/figuras/nawinchay-pdf-dos-hojas.png)

![La lectura guiada: el documento, la técnica, la unidad y lo que escribe quien lee](docs/figuras/nawinchay-guia.png)

Todas las capturas del proyecto, en [docs/capturas.md](docs/capturas.md).

## Uso

### Abrirlo

```bash
/usr/bin/python3 ~/Documents/nawinchay/studio/main.py
```

Con un libro: `/usr/bin/python3 ~/Documents/nawinchay/studio/main.py libro.pdf` (o `.epub`, `.md`). Ya está en el menú
de aplicaciones como «Ñawinchay» y en «Abrir con» de los PDF, EPUB y Markdown (`./install.sh` lo instala de nuevo; con
`-n` dice qué escribiría; `--quitar` lo retira).

### Un recorrido de la etapa 2 del flujo

1. **Biblioteca** (Ctrl+1): elija lo que está leyendo (aunque lo haya empezado en KOReader: se abre donde quedó allí)
   o lo que pide «Para hoy», a la derecha; o «Abrir…» (Ctrl+O).
2. **Pasadas** (pestaña del margen, Ctrl+Alt+2): «Empezar» la 1, el vistazo; el cronómetro se ve arriba.
3. **Subrayar**: arrastre sobre el pasaje y elija su intención (Alt+1 a Alt+5).
4. **Fichar** (Ctrl+Alt+F o «Fichar…» en la barra): textual o paráfrasis, la página impresa ya puesta, el escrito
   (primero los que ya usan el libro), «Simular» y «Guardar la ficha». «Copiar la cita» deja `\parencite[p.~N]{clave}`.
5. **Ficha de obra** (Ctrl+Alt+3): las seis preguntas con palabras propias; «Simular» y «Llevar a Yachay».
6. **Repaso** (Ctrl+Alt+4): las fichas del libro que tocan hoy; «Guardar el repaso» al final.
7. **Horas** (Ctrl+Alt+5): las horas de este libro en todos los lectores y las de las últimas 12 semanas.
8. **Guía** (Ctrl+Alt+6), en cualquier momento: la lectura guiada por prompt (abajo).

### Qué hace ya (fases 1 a 5)

- **Biblioteca** (Ctrl+1), la de la maqueta aprobada por el autor: a la izquierda, los **estantes** con su cifra (Leyendo
  ahora, Por fichar, Para repasar hoy, Leídos, Toda la biblioteca), las **mesas de trabajo** agrupadas por tipo (Tesis,
  Monografías, Informes, Leyes…) —las obras que un escrito declara y las que uno guarda a mano, siempre en el orden en
  que se armó la mesa, y que se crean y se editan desde aquí—, los **cursos** que se toman, las **colecciones** de Calibre (sus series) y las carpetas de
  **Markdown**; el borde de esta columna y el de «Para hoy» se arrastran y su ancho se recuerda; al centro, cada libro con su tapa, «autores · año · formato · clave», la barra de avance (aquí
  y la marca del lector que va delante), dónde quedó cada lector («Aquí, p. 45 (hoja 3) · KOReader, hoja 4 · pasada 2 en
  curso»; si otro va delante, **Seguir ahí**), sus horas, sus subrayados y cuántos siguen sin ficha; a la derecha, **Para
  hoy**: las tarjetas del repaso, lo que queda por fichar, las muestras C14.3 sin cotejar, la ficha de obra a medias y el
  libro que se lee sin clave para citar (un clic lleva a su lugar). **Buscar** arriba encuentra en los títulos, autores y
  claves, en lo subrayado en cualquier lector y en las fichas de los escritos. A ancho de celular, una sola columna y,
  abajo, Biblioteca · Leer · Glosas · Pasadas · Repaso.
- **Ver el PDF a su manera**: el zoom (al ancho, Ctrl+0; la hoja entera, Ctrl+Shift+0; o 50 a 300 %; Ctrl+rueda), **una o
  dos hojas** lado a lado y, a la izquierda, el **índice** o las **miniaturas**; los bordes del índice y del margen se
  **arrastran** para darles el ancho que quiera, y cada uno se muestra o se esconde (F9, F8). Todo se recuerda.
- **Seleccionar como en cualquier lector**: arrastrar marca el texto en vivo; doble clic, la palabra; triple clic, el
  párrafo. **Un clic sobre un resaltado** abre su menú: intención, nota, fichar, la Guía, copiar con su página, verlo
  en el margen, hacerlo suyo o quitarlo (también en EPUB y Markdown).
- **La barra de lectura**: **Buscar en el libro** (Ctrl+F: cada aparición con su contexto; el
  hallazgo queda seleccionado para anotarlo o ficharlo), **Aa** en EPUB y Markdown (fuente, tamaño, interlineado, columna
  y fondo papel, tema o sepia) y la **Intención** con que resalta Ctrl+H.
- **El índice del PDF** por títulos, con su página impresa, y debajo sus hojas.
- **Leer PDF** hoja tras hoja, con su **página impresa** (la de `/PageLabels`: la que se cita), acercar y alejar
  (Ctrl+rueda).
- **Leer EPUB sin convertirlo**: el texto vuelve a fluir, con su índice; Ctrl+más y Ctrl+menos cambian la letra.
- **Leer Markdown** (notas, escritos, fichas) con el mismo motor: el índice son sus títulos; lo anotado sigue en su
  sitio aunque el archivo se edite.
- **Anotar**: seleccione un pasaje (arrastrando) y elija su intención en la barra que aparece o con Alt+1 a Alt+5:
  **cita, paráfrasis, dato, concepto, duda** (las cinco de Yachay). «Nota…» (Ctrl+Alt+N) anota con una nota propia;
  «Copiar» copia el pasaje con su página (Ctrl+Mayús+C).
- **El margen**: las glosas del libro de todos los lectores, cada una con su intención, dónde vive y su lugar. Lo
  propio se corrige ahí (nota, intención, quitar); lo de otro lector se puede «hacer mío». El filtro deja solo las de
  la hoja o el capítulo.
- **La cinta** de abajo: el libro entero, una marca por glosa, dónde quedó KOReader (u otro lector); un clic lleva ahí.
- **Dónde quedó y cuánto leyó**: la hoja o el capítulo y las sesiones de lectura (como KOReader: más de 10 min sin
  moverse cierra la sesión) van a la base, junto con las horas de los demás lectores.
- **Fichar con página cotejada** (C2.1, C14.3): textual o de paráfrasis, por la puerta de Biblioteca Studio
  (`lib/consulta.py nueva_ficha`): la ficha va a fuentes/fichas/ del escrito con su nombre de la norma, se coteja con
  el texto del PDF y queda enlazada a su glosa («Ficha textual · cotejada» en el margen). Si el libro aún no es fuente
  del escrito, se cita antes (su `fuentes.yml` y su `references.bib`). La **muestra C14.3** sigue en Biblioteca Studio.
- **La IA con su origen** (C3.3): «Copiar el prompt» (el paso «paráfrasis» del repo de prompts) y «Pegar lo de la IA»;
  la ficha nace `origen: llm` y por cotejar, y el uso queda en el registro de IA del escrito.
- **Pasadas** (C3.4): las tres, con un cronómetro a la vez (tope de 240 min por tramo), «Corregir el tiempo» y la nota
  de cada una. Quedan en el diario del libro.
- **Ficha de obra** (C3.1): la de Yachay, que trae la base de lectura; cada respuesta dice si es propia, corta o copiada
  del libro; «Llevar a Yachay» simula antes y no pisa una versión más nueva (deja elegir).
- **Repaso Leitner** (C3.2): las fichas del libro en sus escritos; «La sabía» y «Repasar luego» se simulan hasta
  «Guardar el repaso».
- **Lectura guiada** (pestaña **Guía**, Ctrl+Alt+6): el tipo de documento (artículo, manual, libro académico o ensayo,
  norma, sentencia, informe, texto formal; sugerido por el título y recordado por libro), la **técnica** (antes de leer:
  el plan de la sesión, el vistazo con lo que ya sabe y sus preguntas previas, el mapa conceptual previo; mientras lee:
  párrafo a párrafo, la sección o el capítulo, conceptos y etiquetas, la explicación por niveles; después: recordar sin
  mirar, el resumen propio y explicar a otro, el mapa final, qué fichar; y el cierre de la obra) y la **unidad** (el
  pasaje seleccionado, la hoja, la sección del índice o el capítulo, la obra por su estructura). Usted escribe primero lo
  suyo (lo que sabe, su intento, su resumen); «Copiar el prompt» (Ctrl+Alt+G) deja el prompt de `prompts/15 lectura
  guiada` con la unidad numerada por párrafos («[p. 45 ¶2]») y lo que ya marcó; «Pegar lo de la IA» trae la respuesta y
  «Guardar la sesión» la deja en el diario del libro, marcada como de la IA y por cotejar. «Lo que sigue» lleva a la
  pestaña que la técnica alimenta (Glosas, Pasadas, Obra, Repaso). No llama a ningún modelo ni escribe en la base.
  Mientras lee también: **revisar lo que subrayó** (qué sí, qué no y qué faltó, con el criterio para la próxima página),
  **palabras desconocidas** (inferir, comprobar, definir en el sentido del autor y decidir cuáles aprender; las que buscó
  con «Definir» viajan solas) y **leer en inglés u otra lengua** (comprender primero, glosar lo que bloquea, traducir lo
  que siga oscuro y citar el original; Ñawinchay reconoce un texto en inglés y lo avisa). Con un pasaje seleccionado, el
  botón **Guía** de la barra (o Anotar › Guía, Ctrl+Alt+E para explicar) copia de una vez explicar, palabras, otra lengua
  o párrafo a párrafo.
- **Con un cuaderno de Gemini Notebook** (antes NotebookLM; en la pestaña **Guía**): usted sube el PDF del libro a su
  cuaderno; con **«Para un cuaderno de Gemini Notebook»** marcado, la Guía da dos piezas, porque la caja del chat del
  cuaderno no admite más de unos 3 750 caracteres: **«Instrucciones del chat»** (la técnica y el perfil, condensados, hasta
  10 000) se pegan una vez por técnica en ⋮ › Configure Chat › Custom, y **«Copiar la pregunta»** lleva solo la entrada,
  sin el texto de la unidad (el cuaderno ya lo tiene). El panel dice si el chat tiene las instrucciones de otra técnica.
  Se pide el pasaje literal de cada afirmación entre «…». **«Importar…»** trae lo que devolvió el
  cuaderno (una respuesta, una nota, una guía de estudio o un informe, o las tarjetas en CSV): cada pasaje se busca en el
  mismo PDF y queda con su página («p. 45», «aproximado», «la IA dijo p. 47», «no está en este libro»); «Revisar» los
  muestra con **«Ir»** (lo deja seleccionado en su hoja, para glosarlo) y **«Fichar…»** (la ficha de paráfrasis con el
  literal del PDF y la afirmación de la IA, marcada `origen: llm`, `herramienta: Gemini Notebook`). Copiar del cuaderno
  no lleva el texto de sus citas, solo sus números: se ubican los pasajes entre «…» y los que dejan las extensiones que
  abren cada cita. Lo importado queda en el diario del libro como de la IA y por cotejar; las tarjetas, para practicar
  aquí, no entran al repaso de sus fichas.
- **Definir** (Ctrl+Alt+D): la palabra en los diccionarios StarDict de KOReader (`~/.config/koreader/data/dict`; hoy
  vacía: los que copie ahí sirven en los dos); sin ellos, el DLE de la RAE o Wikipedia en el navegador.

### Dónde queda lo anotado

1. Al instante, en el **diario del libro** (`~/.local/share/nawinchay/diario/<clave>.json`): lo propio con su posición
   exacta.
2. A los 15 s del último cambio y al cerrar el libro, en la **base de lectura** (`~/.local/share/biblioteca/lectura.sqlite`),
   como origen `nawinchay`, con el respaldo verificado de la puerta antes de escribir. **Lectura › Simular el volcado**
   (F5) dice qué escribiría sin escribir; **Volcar a la base de lectura…** (Ctrl+Intro) lo hace a pedido; **Volcar
   solo** lo apaga.
3. Desde la base, en el ciclo de cada hora de Biblioteca Studio, a Zotero, KOReader y Okular (por la puerta).

Nunca escribe en el PDF ni en el EPUB, ni en Calibre ni en Zotero.

## Límite honesto

- Formularios, firmas digitales y sellos de PDF siguen en Okular («Archivo › Abrir en Okular»).
- Lo anotado aquí en un EPUB vuelve a KOReader solo por la vuelta de Biblioteca Studio (Coherencia › Sincronizar, o
  `lectura_base/main.py exportar koreader --aplicar`), con KOReader cerrado y si KOReader ya abrió ese EPUB alguna vez.
  Aún no se ha visto una de esas entradas abierta en KOReader.
- Lo que solo vive aquí no llega a Yachay hasta que Yachay acepte el origen `nawinchay`.
- Las pasadas no viajan a Yachay (su API no las expone) y la matriz de síntesis, el mapa conceptual y «Llevar al
  escrito» siguen en Yachay.
- Un libro que no está en Calibre (o un Markdown) se lee y se anota, pero no se ficha ni tiene ficha de obra: ambas se
  identifican por su `calibre_id`.

## Estructura

`studio/` (la ventana y sus motores; [studio/README.md](studio/README.md)), `tests/` (las pruebas), `docs/` (propuesta,
decisiones, maqueta y capturas).

### Probar

```bash
tests/run.sh                                                     # 81 pruebas, sin pantalla y sin datos reales
/usr/bin/python3 studio/capturar.py salida.png --libro pdf --seleccion    # una captura sobre los libros de muestra
```

## Documentos

[CLAUDE.md](CLAUDE.md) (para el asistente) · [estado.md](estado.md) · [CHANGELOG.md](CHANGELOG.md) ·
[docs/propuesta.md](docs/propuesta.md) · [docs/decisiones.md](docs/decisiones.md) · [docs/maqueta.html](docs/maqueta.html) ·
[studio/README.md](studio/README.md)

## Contratos con otros repos

- **biblioteca-studio**: lee y escribe la base de lectura con `../biblioteca-studio/lectura_base/lib/base.py` (`importar`, `lector`,
  `anotacion_publica`) y `biblioteca.py` (`id_de_ruta`, `md5_parcial`); la portada usa `consulta.en_curso`. Ruta por
  `SCRIPTS_BIBLIOTECA` de `../core/env.py`.
- **core**: `../core/env.py` (rutas) y `../core/py-common/biblioteca.py` (la ruta de un libro de Calibre, solo lectura).
- **gui-comun**: la ventana (`VentanaBase`, `BarraEstado`, `BotonAccion`, `ElegirArchivos`, acciones, lanzador).

## Licencia

[MIT](LICENSE).
