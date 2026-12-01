#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install --upgrade -r requirements.txt
python3 -m PyInstaller --noconfirm --windowed --name Kolorsync \
  --icon assets/kolorsync.icns \
  --add-data "assets:assets" --add-data "VERSION:." \
  --osx-bundle-identifier com.kolorsync.app \
  --collect-all customtkinter --exclude-module platform_win \
  Kolorsync.py
echo
echo "Pronto: dist/Kolorsync.app  (arrasta para a pasta Aplicações)"
