#!/usr/bin/env bash
set -euo pipefail

LO_PROGRAM="${LO_PROGRAM:-$HOME/.local-lo/official/root/opt/libreoffice26.8/program}"
LO_LIBS="${LO_LIBS:-$HOME/.local-lo/root}"
carpeta="$(cd "$(dirname "$0")" && pwd)"
salida="${1:-$carpeta/assets}"
perfil="$(mktemp -d)"
trap 'rm -rf "$perfil"' EXIT

export LD_LIBRARY_PATH="$LO_PROGRAM:$LO_LIBS/usr/lib/x86_64-linux-gnu:$LO_LIBS/lib/x86_64-linux-gnu"
mkdir -p "$salida"
"$LO_PROGRAM/python" "$carpeta/convertir_pdf.py" "$perfil" "$salida" "$carpeta"/assets/*.docx
