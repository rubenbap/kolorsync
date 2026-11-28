@echo off
REM Kolorsync - cria dist\Kolorsync.exe
cd /d "%~dp0.."
python -m pip install --upgrade -r requirements.txt || goto :erro
python -m PyInstaller --noconfirm --noconsole --onefile --name Kolorsync ^
  --icon assets\kolorsync.ico ^
  --add-data "assets;assets" ^
  --collect-all customtkinter --exclude-module platform_mac ^
  Kolorsync.py || goto :erro
echo.
echo Pronto: dist\Kolorsync.exe
pause
exit /b 0
:erro
echo.
echo Ocorreu um erro. Confirma que o Python esta instalado e no PATH.
pause
exit /b 1
