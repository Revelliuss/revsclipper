@echo off
setlocal
title Revs Clipper Studio v0.1

echo ==============================================================================
echo   REVS CLIPPER STUDIO v0.1 - MASTER EDITION [V]
echo   Ekosistem: Revs Media [R] - Revs Novel [E] - Revs Clipper [V]
echo   120 FPS Frameless In-Memory Zero-FPS-Drop Game Clipper
echo ==============================================================================
echo.

:: 1. Python Tespiti
set "PY_CMD="
py --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py"
    goto :python_found
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
    goto :python_found
)

echo [HATA] Sistemde Python bulunamadi!
echo Lutfen Python 3.10 veya uzeri bir surumu kurup PATH ortam degiskenine ekleyin.
echo.
pause
exit /b 1

:python_found
echo [1/3] Python Tespit Edildi: %PY_CMD%

:: 2. Gerekli Paketlerin Kontrolu
echo [2/3] Paketler kontrol ediliyor...
%PY_CMD% -c "import webview, PIL, certifi, soundcard, mss, numpy" >nul 2>&1
if errorlevel 1 (
    echo [BILGI] Eksik paketler tespit edildi, yukleniyor...
    %PY_CMD% -m pip install pywebview pillow certifi requests pyinstaller soundcard mss windows-capture pygame-ce numpy
)

:: 3. Uygulamayi Baslat
echo [3/3] Revs Clipper Studio baslatiliyor...
echo.
%PY_CMD% main.py

if errorlevel 1 (
    echo.
    echo [UYARI] Uygulama bir hata ile kapandi!
    echo Lutfen yukaridaki hata mesajini kontrol edin.
    echo.
    pause
)

endlocal
