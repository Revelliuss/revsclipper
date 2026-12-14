@echo off
setlocal
title Revs Clipper Studio - EXE Yapici

echo ==============================================================================
echo   REVS CLIPPER STUDIO v0.1 - TEK DOSYA EXE URETICISI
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
pause
exit /b 1

:python_found
:: 2. Ikonlar
echo [1/4] Uygulama ikonlari dogrulaniyor...
%PY_CMD% icon_generator.py

:: 3. PyInstaller
echo [2/4] PyInstaller paketi kontrol ediliyor...
%PY_CMD% -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo PyInstaller kuruluyor...
    %PY_CMD% -m pip install pyinstaller
)

:: 4. PyInstaller Derleme
echo [3/4] Tek dosya EXE derleniyor...
%PY_CMD% -m PyInstaller ^
    --onefile ^
    --noconsole ^
    --clean ^
    --icon=app_icon.ico ^
    --name="Revs_Clipper_Studio" ^
    --add-data "web;web" ^
    --add-data "assets;assets" ^
    --add-data "app_icon*.png;." ^
    --add-data "app_icon.ico;." ^
    --add-data "icon_generator.py;." ^
    --collect-all soundcard ^
    --collect-all mss ^
    --collect-all windows_capture ^
    main.py

if errorlevel 1 (
    echo [HATA] EXE derleme islemi basarisiz oldu!
    pause
    exit /b 1
)

:: 5. Kopyalama
echo [4/4] Cikti Masaustune kopyalaniyor...
set "EXE_SRC=dist\Revs_Clipper_Studio.exe"
set "DESKTOP_DIR=%USERPROFILE%\Desktop"

if exist "%EXE_SRC%" (
    copy /y "%EXE_SRC%" "%DESKTOP_DIR%\Revs_Clipper_Studio.exe" >nul
    echo.
    echo ==============================================================================
    echo  [BASARILI] Revs_Clipper_Studio.exe Masaustune kopyalandi!
    echo ==============================================================================
) else (
    echo [HATA] Cikti dosyasi bulunamadi: %EXE_SRC%
)

echo.
pause
endlocal
