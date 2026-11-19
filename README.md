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

El lector del ecosistema: **PDF y EPUB** con las anotaciones de todos los lectores (KOReader, Zotero, Okular, Yachay y
lo anotado aquí) en un solo margen. Lo que se anota va a la **base de lectura** de Biblioteca Studio, la fuente única
de subrayados, notas, progreso y horas, y desde ella vuelve a los demás lectores. *Ñawinchay* es «leer» en quechua
(de *ñawi*, ojo).

![El PDF con sus glosas](docs/figuras/nawinchay-pdf-claro.png)

## Uso

### Abrirlo

```bash
/usr/bin/python3 ~/Documents/nawinchay/studio/main.py
```

Con un libro: `/usr/bin/python3 ~/Documents/nawinchay/studio/main.py libro.pdf` (o `.epub`). Para tenerlo en el menú
de aplicaciones (y en «Abrir con» de los PDF y los EPUB): `./install.sh` (con `-n` dice qué escribiría; `--quitar` lo
retira).

### Qué hace ya (fase 1)

- **Biblioteca** (Ctrl+1): lo que se está leyendo en cualquier lector, según la base de lectura (un clic lo abre desde
  Calibre, en PDF o EPUB), y lo abierto aquí.
- **Leer PDF** hoja tras hoja, con su **página impresa** (la de `/PageLabels`: la que se cita), acercar y alejar
  (Ctrl+rueda), las hojas a la izquierda.
- **Leer EPUB sin convertirlo**: el texto vuelve a fluir, con su índice; Ctrl+más y Ctrl+menos cambian la letra.
- **Anotar**: seleccione un pasaje (arrastrando) y elija su intención en la barra que aparece o con Alt+1 a Alt+5:
  **cita, paráfrasis, dato, concepto, duda** (las cinco de Yachay). «Nota…» (Ctrl+Alt+N) anota con una nota propia;
  «Copiar» copia el pasaje con su página (Ctrl+Mayús+C).
- **El margen**: las glosas del libro de todos los lectores, cada una con su intención, dónde vive y su lugar. Lo
  propio se corrige ahí (nota, intención, quitar); lo de otro lector se puede «hacer mío». El filtro deja solo las de
  la hoja o el capítulo.
- **La cinta** de abajo: el libro entero, una marca por glosa, dónde quedó KOReader (u otro lector); un clic lleva ahí.
- **Dónde quedó y cuánto leyó**: la hoja o el capítulo y las sesiones de lectura (como KOReader: más de 10 min sin
  moverse cierra la sesión) van a la base, junto con las horas de los demás lectores.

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

Fichar con página cotejada, citar para LaTeX Studio, pasadas con cronómetro, ficha de obra, repaso y Markdown son las
fases 2 a 4 ([docs/propuesta.md](docs/propuesta.md) §6). Formularios y firmas siguen en Okular («Archivo › Abrir en
Okular»). Lo anotado aquí en un EPUB todavía no vuelve a KOReader (la base no guarda la posición de un EPUB).

## Estructura

`studio/` (la ventana y sus motores; [studio/README.md](studio/README.md)), `tests/` (las pruebas), `docs/` (propuesta,
decisiones, maqueta y capturas).

### Probar

```bash
tests/run.sh                                                     # 24 pruebas, sin pantalla y sin datos reales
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
