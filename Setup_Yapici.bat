@echo off
setlocal enabledelayedexpansion
title Revs Clipper Studio v1.0 - Setup Yapici (PyInstaller --onedir + Inno Setup 6)

cd /d "%~dp0"

set "NO_PAUSE=0"
if /I "%~1"=="--nopause" set "NO_PAUSE=1"
if /I "%REVS_NONINTERACTIVE%"=="1" set "NO_PAUSE=1"

echo ==============================================================================
echo   REVS CLIPPER STUDIO v1.0 - MASTER EDITION (V) KURULUM PAKETLEYICI
echo ==============================================================================
echo.

:: 1. Python Tespiti
set "PY_CMD="
py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3"
    goto :python_found
)
python --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
    goto :python_found
)
echo [HATA] Sistemde Python bulunamadi!
goto :fail

:python_found
echo [1/4] Uygulama ikonlari dogrulaniyor...
%PY_CMD% icon_generator.py
if errorlevel 1 (
    echo [HATA] Ikon uretimi basarisiz!
    goto :fail
)

echo [2/4] PyInstaller --onedir ile Revs_Clipper_Studio derleniyor (Drive/Defender kilit korumali)...
set "PYI_WORK=%TEMP%\revs_pyi_build_clipper"
set "PYI_DIST=%TEMP%\revs_pyi_dist_clipper"
if not exist "!PYI_WORK!" mkdir "!PYI_WORK!"
if not exist "!PYI_DIST!" mkdir "!PYI_DIST!"
%PY_CMD% -m PyInstaller --clean --noconfirm --workpath "!PYI_WORK!" --distpath "!PYI_DIST!" Revs_Clipper_Studio.spec
if errorlevel 1 (
    echo [HATA] PyInstaller derleme hatasi!
    goto :fail
)

if not exist "!PYI_DIST!\Revs_Clipper_Studio\Revs_Clipper_Studio.exe" (
    echo [HATA] !PYI_DIST!\Revs_Clipper_Studio\Revs_Clipper_Studio.exe olusturulamadi!
    goto :fail
)

:: dist\Revs_Clipper_Studio klasorunu guvenli sekilde guncelle (robocopy kilit toleransli)
if not exist "dist\Revs_Clipper_Studio" mkdir "dist\Revs_Clipper_Studio"
robocopy "!PYI_DIST!\Revs_Clipper_Studio" "dist\Revs_Clipper_Studio" /E /NFL /NDL /NJH /NJS /NP /R:3 /W:1 >nul
if errorlevel 8 (
    echo [UYARI] dist klasor senkronizasyonunda kilit uyarisi alindi, kurulum gecici derlemeden devam ediyor.
)

:: 3. Inno Setup 6 (ISCC.exe) Tespiti
echo [3/4] Inno Setup 6 araniyor...
set "ISCC_EXE="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC_EXE=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not defined ISCC_EXE if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC_EXE=C:\Program Files\Inno Setup 6\ISCC.exe"
if not defined ISCC_EXE if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC_EXE (
    for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do (
        if not defined ISCC_EXE set "ISCC_EXE=%%I"
    )
)

if not defined ISCC_EXE (
    echo [HATA] Inno Setup 6 ISCC.exe bulunamadi!
    goto :fail
)
echo       ISCC bulundu: "!ISCC_EXE!"

:: 4. Drive/Defender Error 32 Korumali Kurulum Derlemesi
set "TEMP_OUT=%TEMP%\revs_iscc_out_clipper"
if not exist "!TEMP_OUT!" mkdir "!TEMP_OUT!"
if exist "!TEMP_OUT!\Revs_Clipper_Studio_Setup.exe" del /f /q "!TEMP_OUT!\Revs_Clipper_Studio_Setup.exe" >nul 2>&1
if not exist "release" mkdir "release"

echo [4/4] Inno Setup 6 kurulum paketi derleniyor (Error 32 kilit korumali)...
"!ISCC_EXE!" /DAppSourceDir="!PYI_DIST!\Revs_Clipper_Studio" /O"!TEMP_OUT!" "installer\Revs_Clipper_Studio.iss"
if errorlevel 1 (
    echo [HATA] Inno Setup 6 derleme basarisiz!
    goto :fail
)

set "SRC_SETUP=!TEMP_OUT!\Revs_Clipper_Studio_Setup.exe"
set "DST_SETUP=%~dp0release\Revs_Clipper_Studio_Setup.exe"

if not exist "!SRC_SETUP!" (
    echo [HATA] Gecici setup dosyasi bulunamadi: !SRC_SETUP!
    goto :fail
)

:: 10 denemeli guvenli tasima (Defender / OneDrive / Drive kilit korumasi)
set "MOVED=0"
for /L %%R in (1,1,10) do (
    if "!MOVED!"=="0" (
        move /y "!SRC_SETUP!" "!DST_SETUP!" >nul 2>&1
        if not errorlevel 1 (
            set "MOVED=1"
        ) else (
            copy /y "!SRC_SETUP!" "!DST_SETUP!" >nul 2>&1
            if not errorlevel 1 (
                del /f /q "!SRC_SETUP!" >nul 2>&1
                set "MOVED=1"
            ) else (
                echo       [Deneme %%R/10] Dosya kilidi bekleniyor...
                timeout /t 1 /nobreak >nul
            )
        )
    )
)

if "!MOVED!"=="0" (
    echo [HATA] Setup dosyasi 10 denemede release klasorune tasinamadi!
    goto :fail
)

echo.
echo ==============================================================================
echo  [BASARILI] Kurulum paketi hazir:
echo    - dist\Revs_Clipper_Studio\Revs_Clipper_Studio.exe
echo    - release\Revs_Clipper_Studio_Setup.exe
echo ==============================================================================
if "!NO_PAUSE!"=="0" pause
exit /b 0

:fail
echo.
echo [BASARISIZ] Paketleme islemi hata ile sonlandi.
if "!NO_PAUSE!"=="0" pause
exit /b 1
