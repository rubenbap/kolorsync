#!/bin/bash
# Kolorsync - cria dist/Kolorsync.app
# Precisa do Python do python.org (já traz o Tk). Com Homebrew: brew install python-tk
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install --upgrade -r requirements.txt
python3 -m PyInstaller --noconfirm --windowed --name Kolorsync \
  --icon assets/kolorsync.icns \
  --add-data "assets:assets" \
  --osx-bundle-identifier com.kolorsync.app \
  --collect-all customtkinter --exclude-module platform_win \
  Kolorsync.py
echo
echo "Pronto: dist/Kolorsync.app  (arrasta para a pasta Aplicações)"
