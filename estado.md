---
tipo: estado
estado: activo
actualizado: 2026-11-19
---
# estado.md — nawinchay

El estado único del repo: lo hecho, lo que está en curso y lo pendiente, con fecha y dueño. Las decisiones vigentes
viven en [docs/decisiones.md](docs/decisiones.md).

## Hecho

| fecha | qué | dónde se ve |
|---|---|---|
| 2026-11-19 | **Fase 1: leer PDF y EPUB y anotar en la base de lectura.** Biblioteca (en curso en cualquier lector, abiertos aquí); PDF por QtPdf con su página impresa; EPUB por el motor de flujo con xpointers de KOReader; cinco intenciones, nota, copiar con página; el margen de glosas de todos los lectores; la cinta; progreso y sesiones; el diario del libro y el volcado a la base (simulado antes, con el respaldo de la puerta). Sin tocar biblioteca-studio (decisiones §1.3) | `tests/run.sh` (29); `docs/figuras/nawinchay-*.png`; probado con libros reales sobre una copia de la base (un PDF con 14 glosas de los cuatro lectores, un EPUB con 8 de KOReader) |
| 2026-11-19 | **Nace Ñawinchay**: auditoría de KOReader, Okular, Zotero, Yachay «Leer», la base de lectura y la norma del flujo; propuesta y maqueta (claro, oscuro, celular), aprobadas por delegación del autor para su revisión | `docs/propuesta.md`, `docs/maqueta.html` |

## En curso

Nada.

## Por hacer

- 2026-11-19 · dueño: **el autor** · revisar el nombre, la propuesta y la maqueta (aprobados por delegación) y usarlo
  con libros reales: `/usr/bin/python3 ~/Documents/nawinchay/studio/main.py`. Lo que no convenza se anota aquí.
- 2026-11-19 · dueño: director, con la sesión de biblioteca-studio · el contrato completo con la base de lectura
  (propuesta §4.3): `nawinchay` en `ORIGENES` y `NOMBRES` (y su color en el área Lectura del studio), un escritor para
  clientes con WAL y `busy_timeout`, y la columna `posicion` (esquema 3) que guarde también `pos0`/`pos1` de KOReader en
  EPUB. Con eso, lo anotado aquí en un EPUB podrá volver a KOReader.
- 2026-11-19 · dueño: director, con la sesión de Yachay · que `POST /lector/{id}/resaltados` acepte `origen=nawinchay`
  (hoy solo propio, koreader, zotero, okular): lo que solo vive aquí no llega a Yachay.
- 2026-11-19 · dueño: director · **fase 2**: fichar textual y de paráfrasis con página cotejada
  (`fichas/lib/fichar.guardar`, `verificar.cotejar`), copiar la cita para LaTeX Studio (`\parencite[p.~N]{clave}`), la
  ayuda de la IA con el origen marcado (C3.3), la muestra C14.3.
- 2026-11-19 · dueño: director · **fase 3**: pasadas con cronómetro (C3.4), ficha de obra con Yachay (C3.1), repaso
  Leitner (`lib/repaso.py`). **Fase 4**: Markdown, estadísticas unidas, diccionario StarDict de KOReader.
- 2026-11-19 · dueño: director · la prueba del cambio de claro a oscuro en vivo, aislada (HOME, `kdeglobals` y bus
  propios), como en los demás studios; las capturas ya salen en los dos esquemas.

## Futuro

- Fase 5 (propuesta §6): exportar en W3C Web Annotation y una copia anotada del PDF (nunca el original de Calibre);
  buscar en toda la biblioteca; con `python3-pyside6.qtwebenginequick`, EPUB de maquetación fija y MathML.
