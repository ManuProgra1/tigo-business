@echo off
REM Compila TIGO BUSINESS como aplicacion de escritorio (carpeta portable).
setlocal
cd /d "%~dp0"

echo [1/4] Instalando dependencias...
python -m pip install --disable-pip-version-check -r requirements.txt || goto :error
python -m pip install --disable-pip-version-check pyinstaller || goto :error

echo [2/4] Generando icono...
python -c "from tigo import theme; theme.logo_pixmap(256).save('assets/tigo_business.ico')" || goto :error

echo [3/4] Compilando con PyInstaller...
python -m PyInstaller --noconfirm --clean tigo_business.spec || goto :error

echo [4/4] Listo.
echo Ejecutable: dist\TigoBusiness\TigoBusiness.exe
goto :eof

:error
echo.
echo La compilacion fallo. Revisa el mensaje anterior.
exit /b 1
