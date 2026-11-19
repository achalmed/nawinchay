---
tipo: plan
titulo: "Ñawinchay, el lector principal del ecosistema: propuesta aprobada por delegación del autor (2026-11-19)"
genero: explicacion
estado: activo
actualizado: 2026-11-19
---
# Propuesta: Ñawinchay, el lector principal del ecosistema (2026-11-19)

Aprobada el 2026-11-19 por el asistente con la delegación expresa del autor («toma las mejores decisiones y continúe
[…] te autorizo todo lo necesario»), para que el autor la revise: el nombre, esta propuesta y la maqueta
([maqueta.html](maqueta.html)). **El autor aprobó la maqueta el mismo día** («apruebo la maqueta de nawinchay, está
excelente»); la fase 5 la terminó de construir (decisiones §2.5). Las decisiones que la concretan están en [decisiones.md](decisiones.md); lo que
cambió al construir la fase 1, en su §1.3.

## 1. El problema

Hoy se lee en cuatro programas y ninguno hace todo:

| lector | lo que hace bien | lo que no hace |
|---|---|---|
| KOReader (lector físico y escritorio) | resaltados y notas en EPUB y PDF, estadísticas por página y por día, diccionario sin red, progreso, el lector físico | no sabe de fichas, pasadas ni ficha de obra; en EPUB guarda xpointers que la base de lectura no conserva |
| Okular | anotaciones PDF nativas (notas, tinta, sellos), formularios, firmas, revisión | no sabe de Calibre ni de fichas; sus anotaciones viven en `docdata` |
| Lector de Zotero | anotaciones enlazadas al ítem y a la cita | solo PDF y EPUB de Zotero; nada de pasadas ni fichas con página impresa |
| Yachay «Leer» (web) | cinco intenciones, «Hacer ficha», pasadas con cronómetro, ficha de obra de seis preguntas, mapa de Novak, matriz de síntesis, «Llevar al escrito» | pide Qillqa en marcha y red; el EPUB se convierte a PDF; no hay Markdown; no es de escritorio |

La base de lectura de Biblioteca Studio (`lectura_base/`, §9.6 y §9.7 de sus decisiones) ya junta lo de los cuatro
cada hora y lo devuelve a cada uno. Falta el lector que escriba ahí directamente y que haga el flujo entero sin
saltar de programa.

## 2. El nombre

Los proyectos de la plataforma llevan nombre quechua y casi todos son verbos en infinitivo (Yachay, Rikchay, Ruray,
Kuyuy). Propongo tres; el identificador, la carpeta y el paquete van sin eñe.

| nombre | significa | id y carpeta | por qué |
|---|---|---|---|
| **Ñawinchay** (elegido) | leer (de *ñawi*, ojo: «pasar los ojos») | `nawinchay` | dice exactamente lo que hace y sigue la forma de Yachay y Rikchay |
| Ñawi | el ojo | `nawi` | corto; más imagen que acción |
| Yuyay | recordar, pensar | `yuyay` | subraya el repaso y la ficha; se aleja de «leer» |

## 3. Lugar en el ecosistema

- **Capa L2** (herramienta de base, como los demás studios), dominio E (el de biblioteca-studio), ruta
  `~/Documents/nawinchay`, repo propio sin remoto hasta que Edison lo pida; licencia como gui-comun si un día se publica.
- Es un **studio de escritorio** (QML + Kirigami sobre gui-comun 4.x, `/usr/bin/python3`), no un módulo de Tiqsi: no
  depende de Qillqa para leer. Yachay sigue siendo el lector web (celular, otros equipos, el equipo del despacho).
- Entrada de `meta/workspace.yml` (borrador):

```yaml
  - id: nawinchay
    ruta: nawinchay
    dominio: E
    capa: L2
    rol: Ñawinchay, el lector principal del ecosistema (PDF, EPUB y Markdown) en la familia de los studios; escribe
      subrayados, notas, progreso y horas en la base de lectura de biblioteca-studio y hace el flujo de la etapa 2
      (pasadas, ficha de obra, fichas con página, repaso) sin abrir Calibre ni Zotero
    git: {repo: true, remoto: null, visibilidad: privado}
    lee_de: [{a: core, via: import}, {a: gui-comun, via: import}, {a: biblioteca-studio, via: import}, {a: yachay, via: api}, {a: prompts, via: env}]
    escribe_en: [{a: biblioteca-studio, via: import}]   # la base de lectura y las fichas, por sus funciones
    verdad: []
    documentacion: suite
    estado: activo
```

- Suite `studio/suite.yml`: `id: nawinchay`, `objetivo: biblioteca`, `escribe_en: [archivos]` (la base de lectura y
  las fichas, que son archivos del usuario), `simula_por_defecto: false` (anotar escribe al instante, como en
  cualquier lector; fichar, repasar y exportar simulan antes), `interfaz: gui`, `pruebas: nawinchay/tests/run.sh`.

## 4. Arquitectura

### 4.1 Motores (todo ya instalado; nada pide `sudo`)

| formato | motor | posición de una anotación |
|---|---|---|
| PDF | **QtPdf** del sistema (PySide6 6.10.2): `QPdfDocument` en Python para el texto, la selección por índice y sus rectángulos en puntos, y `pageLabel` para la página impresa; en QML, `PdfPageImage` y las capas de gui-comun (`CapaQtPdf`, `BusquedaQtPdf`, `VistaPdf`) | hoja + rects en fracciones de la hoja sin girar (el formato de la base) + página impresa |
| EPUB | **motor de flujo propio**: Python lee el EPUB con `zipfile` y `xml` (OPF, spine, nav), normaliza cada capítulo al HTML que entiende `QTextDocument` y lo muestra en un `TextEdit` de solo lectura con tipografía elegible (fuente, tamaño, interlineado, márgenes, columna) | xpointer de KOReader (`/body/DocFragment[n]/body/…/text().k`), porque el normalizador guarda el camino de cada nodo de texto; además capítulo y el selector por cita (texto, prefijo y sufijo) |
| Markdown | el mismo motor de flujo (`markdown_it` del sistema → HTML → `QTextDocument`) | línea y columna del archivo fuente + selector por cita, que sobrevive a una edición del archivo |

Probado el 2026-11-19 sin pantalla: QtPdf da el texto de la hoja y los rectángulos de una selección por índice;
`QTextDocument` lee HTML y Markdown y da posiciones de cursor por bloque. Mejoras opcionales que sí piden `sudo` y
Edison decide: `python3-pyside6.qtwebenginequick` (EPUB de maquetación fija y MathML) y `python3-pymupdf` (exportar una
copia anotada sin `mutool run`).

### 4.2 Modelo de anotación (formato abierto)

Una anotación es la fila de `anotaciones` de la base de lectura (uid de 16 hex, calibre_id, md5, hoja, página,
capítulo, texto, rects, color, tipo, intención, nota, fechas, baja lógica) más un campo nuevo, **`posicion`** (JSON),
que guarda lo que la base hoy pierde:

```json
{"formato": "epub", "xpointer": ["/body/DocFragment[12]/body/p[5]/text().38", "/body/DocFragment[12]/body/p[6]/text().12"],
 "cita": {"exacto": "…", "prefijo": "…", "sufijo": "…"}, "pagina_impresa": "47"}
```

Exportar e importar usa el **W3C Web Annotation Data Model** (JSON-LD): `TextQuoteSelector` siempre,
`FragmentSelector` `page=N&viewrect=…` en PDF y un `XPathSelector` refinado para EPUB. Así las anotaciones se leen
fuera del ecosistema sin conversión propia.

### 4.3 La base de lectura, fuente única de verdad

- Ñawinchay **no tiene base propia** de anotaciones, progreso ni horas: lee y escribe la de biblioteca-studio
  (`LECTURA_DB` o `$XDG_DATA_HOME/biblioteca/lectura.sqlite`) cargando `../biblioteca-studio/lectura_base/lib/base.py` por ruta, como los
  demás cargan `core/py-common/biblioteca.py`. `base.py` sigue siendo el único que escribe la base.
- Muestra a la vez lo de todos los orígenes (KOReader, Zotero, Okular, Yachay y lo propio), cada uno con su marca, y
  «Hacerlo mío» como en Yachay.
- Libros y archivos: por el resolutor único `core/py-common/biblioteca.py` (`datos`, `ruta`), nunca `metadata.db` a
  mano. Calibre y Zotero solo por la puerta de biblioteca-studio, y solo a través de la vuelta de la base.
- Lo que pide a biblioteca-studio (contrato nuevo, lo hace esa sesión o yo con su acuerdo, en un commit propio):
  1. `ORIGENES` gana `nawinchay`; el studio de Biblioteca le da nombre y marca.
  2. Un escritor para clientes, lectura_base/lib/escritor.py (por crear): `anotar`, `cambiar(uid, version_base)`, `borrar`,
     `progreso`, `sesion`. Transacciones cortas, `PRAGMA journal_mode=WAL` y `busy_timeout`, para que la ventana
     escriba al instante sin chocar con el ciclo de cada hora (que sigue tomando `ciclo.lock`).
  3. La columna `posicion` (esquema 3), que también recoge `pos0`/`pos1` de KOReader en EPUB: con eso los EPUB dejan
     de unirse «solo por el texto» y la vuelta puede escribirlos en KOReader.
- Hasta que eso exista, la fase 1 escribe en una base de muestra con el mismo esquema y las pruebas usan una temporal;
  nunca la real sin el visto bueno.

### 4.4 Contratos con los demás

| con | qué | cómo |
|---|---|---|
| Biblioteca Studio | anotaciones, progreso, sesiones; fichas (`fichar.guardar` de biblioteca-studio, `verificar.cotejar`); repaso (`repaso.py` de biblioteca-studio) | por sus funciones, cargadas por ruta; cada una simula antes de escribir donde ellas lo hacen |
| Yachay | ficha de obra, pasadas, intenciones, «Llevar al escrito» | por su API con token (`../yachay/cliente/yachay_cliente.py`: `ficha_obra`, `guardar_ficha_obra` con `version_base`, `dar_por_leida`); si Qillqa no responde, la ficha se edita en la copia de la base (`fichas_obra`) y se manda después. Pide a Yachay aceptar `origen=nawinchay` en `POST /lector/{id}/resaltados` |
| Zotero | anotaciones enlazadas al ítem; la clave de Better BibTeX | nunca directo: la vuelta de la base escribe en Zotero por la puerta, con Zotero cerrado |
| KOReader | convivir mientras se lea en el lector físico | la base ya importa sus sidecars y estadísticas cada hora; con `posicion`, lo resaltado aquí en un EPUB vuelve al sidecar de KOReader; «seguir donde quedé» toma la última posición de cualquier origen; el diccionario StarDict de KOReader se lee sin copiarlo |
| Okular | formularios, firmas digitales, sellos | **no se reimplementan**: «Abrir en Okular» en el menú; sus anotaciones siguen entrando a la base |
| LaTeX Studio | citar y fichar desde lo leído | «Copiar la cita» (`\parencite[p.~47]{clave}` con la clave de Better BibTeX y la página impresa) y «Fichar en…» el proyecto que LaTeX Studio tiene abierto (su carpeta fuentes/fichas/) |
| prompts | la ayuda de la IA | copia el prompt de la paráfrasis con el pasaje; lo pegado nace con `origen: {autor: llm}` y `verificacion: pendiente` y el aviso «La propuso la IA: cotéjela con la página» (C3.3); nunca llama a un modelo por su cuenta (principio 7) |

### 4.5 El flujo dentro del lector (etapas 1, 2 y 6)

- **Pasadas (C3.4)**: la cinta inferior lleva la pasada en curso (1. Vistazo, 2. Comprensión, 3. Crítica) con su
  cronómetro, uno a la vez, tope de 240 min por tramo, «Corregir el tiempo» y «Lo que saqué de esta pasada». Cada
  tramo es también una `sesion` de la base, así las horas cuentan junto a las de KOReader.
- **Ficha de obra (C3.1)**: las seis preguntas con la regla de las ocho palabras seguidas («copiada») y «corta»,
  temas, signo, «Dar por leída»; la misma ficha de Yachay.
- **Fichas con página (etapa 2)**: de un subrayado a una ficha textual o de paráfrasis con todas las claves de
  `fichas_formato_y_voz.md`; la página impresa sale de `/PageLabels` o del número de la hoja; el cotejo
  (`verificar.cotejar`) corre antes de guardar y la ficha nace `verificada_script` u `observada`. Cero citas sin página.
- **Muestra C14.3**: el lector muestra qué paráfrasis del libro cayeron en la muestra y deja anotar «coincide» o
  «difiere» (con nota), que escribe `../biblioteca-studio/fichas/lib/muestra.py`.
- **Repaso Leitner (C3.2, etapa 6)**: las tarjetas de hoy de las fichas del libro, con «Mostrar la ficha», «La
  sabía», «Repasar luego» y «Guardar el repaso» al final (simula hasta guardar), por `repaso.py` de biblioteca-studio.
- **Etapa 1**: el lector no busca fuentes, pero muestra si la obra tiene `calibre_id` y clave de Zotero y avisa si le
  falta alguna (lo que pide el criterio de la etapa).

### 4.6 Lo que supera a cada uno

Un solo lugar con las anotaciones de los cuatro; EPUB sin convertir a PDF; Markdown; fichas con página cotejada en un
paso; pasadas que suman horas reales; repaso sin cambiar de programa; sin red ni Qillqa para leer; estadísticas que
juntan KOReader y escritorio; exportación en un estándar abierto.

## 5. Ventana (ver la maqueta)

La metáfora es **el margen de las glosas**: la hoja manda al centro; a su derecha, las glosas (cada subrayado con su
nota, intención y origen) alineadas a la altura de su línea, como las notas al margen de un libro de estudio; a la
izquierda, el índice y las miniaturas, plegables; abajo, **la cinta de la lectura**: el libro entero de punta a
punta con las marcas, dónde quedó cada lector y la pasada en curso. A ancho de celular, la hoja ocupa todo, las
glosas pasan a marcas en el borde y los paneles a hojas que suben desde abajo.

Reglas de la familia: color y tamaños del tema de KDE (`Kirigami.Theme`, `Kirigami.Units`), las intenciones con la
paleta categórica de gui-comun, avisos sin acciones a las notificaciones de Plasma, la barra de menú registra los
atajos, F5 simula y Ctrl+Intro aplica, `Accessible.name` en cada control sin texto.

## 6. Plan por fases

| fase | qué | listo cuando |
|---|---|---|
| 0 | propuesta y maqueta | Edison las aprueba |
| 1 | repo, suite, registro; biblioteca (recientes y en curso desde la base); leer PDF y EPUB; resaltar con las cinco intenciones y anotar; ver lo de todos los orígenes; progreso y horas en la base | pruebas sin pantalla (motor EPUB, posiciones, escritor), `--smoke`, capturas sobre muestra en claro, oscuro y angosto |
| 2 | fichar textual y de paráfrasis con página cotejada; copiar la cita para LaTeX Studio; la IA con origen marcado; la muestra C14.3 | una ficha de muestra pasa `fichas/main.py validar` |
| 3 | pasadas con cronómetro; ficha de obra con Yachay; repaso Leitner | la ficha de obra de muestra se guarda con `version_base` y vuelve por `cambios` |
| 4 | Markdown; `posicion` en la base y la vuelta de EPUB a KOReader; estadísticas unidas; diccionario StarDict | un resaltado de EPUB hecho aquí aparece en KOReader en el sidecar de una copia |
| 5 | exportar en Web Annotation y una copia anotada del PDF (nunca el original de Calibre); búsqueda en toda la biblioteca | — |

Cada fase: simular antes de escribir, pruebas sin pantalla, capturas sobre muestra, `CHANGELOG.md`, `estado.md`. La
guía del flujo y la skill `flujo-de-conocimiento` lo nombran desde la fase 1.

## 7. Lo que queda para el autor

1. Revisar el nombre, la propuesta y la maqueta (aprobados por delegación).
2. El contrato con biblioteca-studio (el escritor de clientes, `nawinchay` en `ORIGENES` y la columna `posicion`) y
   que Yachay acepte el origen nuevo: no se tocaron en la fase 1 (decisiones §1.3); van a `estado.md` §Por hacer.
