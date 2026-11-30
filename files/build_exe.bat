@echo off
chcp 65001 >nul
echo ============================================
echo   Creation de PhotoEffets.exe
echo ============================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    echo Python n'est pas installe. Installe-le depuis https://www.python.org/downloads/
    echo ^(coche "Add python.exe to PATH" pendant l'installation^), puis relance ce fichier.
    pause
    exit /b 1
)

py -m pip install --upgrade pip
py -m pip install pyinstaller opencv-python pillow numpy
if errorlevel 1 goto erreur

py -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name PhotoEffets ^
    --collect-data cv2 ^
    photo.py
if errorlevel 1 goto erreur

echo.
echo ============================================
echo   Termine !  Ton exe est ici : dist\PhotoEffets.exe
echo ============================================
explorer dist
pause
exit /b 0

:erreur
echo.
echo Une erreur est survenue, regarde les messages ci-dessus.
pause
exit /b 1
