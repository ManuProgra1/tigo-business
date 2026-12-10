@echo off
REM Instala las dependencias (si faltan) y abre TIGO BUSINESS.
setlocal
cd /d "%~dp0"

python -c "import PySide6" >nul 2>&1
if errorlevel 1 (
    echo Instalando PySide6...
    python -m pip install --disable-pip-version-check -r requirements.txt || goto :error
)

start "" pythonw main.py
goto :eof

:error
echo No se pudieron instalar las dependencias.
pause
exit /b 1
