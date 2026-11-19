#!/usr/bin/env bash
# install.sh — instala Ñawinchay: su acceso directo en el menú de aplicaciones, con su icono y los tipos PDF y EPUB
# («Abrir con»), por gui_comun.lanzador.
# Uso: ./install.sh [-n]        instala (con -n, solo dice qué escribiría)
#      ./install.sh --quitar    quita el acceso directo y su icono
# Corre con el Python del sistema (/usr/bin/python3): su Qt es el que trae Kirigami y QtPdf.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-/usr/bin/python3}"
if [[ "${1:-}" == "--quitar" ]]; then
    shift
    exec "$PYTHON" "$DIR/studio/main.py" --quitar-lanzador "$@"
fi
exec "$PYTHON" "$DIR/studio/main.py" --instalar-lanzador "$@"
