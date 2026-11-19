#!/usr/bin/env bash
# tests/run.sh — las pruebas de Ñawinchay con pytest, sin pantalla (QT_QPA_PLATFORM=offscreen) y con el Python del
# PATH (el que tiene pytest; su PySide6 trae QtPdf). La ventana y cada QML se prueban en un proceso hijo con
# /usr/bin/python3 (el Qt con Kirigami), como en los demás studios. Nada toca datos reales: la base de lectura, los datos de
# Ñawinchay, los respaldos y la caché van a carpetas temporales (conftest.py); los libros son los de la muestra.
# Uso: tests/run.sh [opciones de pytest]
set -euo pipefail
DIR_PRUEBAS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_TMP="${XDG_CACHE_HOME:-$HOME/.cache}/pytest/nawinchay"
rm -rf "$BASE_TMP"
mkdir -p "$BASE_TMP"
export PYTHONDONTWRITEBYTECODE=1
export QT_QPA_PLATFORM=offscreen
exec python3 -m pytest "$DIR_PRUEBAS" --basetemp "$BASE_TMP" -p no:cacheprovider -q "$@"
