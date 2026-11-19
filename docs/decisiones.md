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
- **Repo privado y sin remoto** hasta que el autor lo pida.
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
