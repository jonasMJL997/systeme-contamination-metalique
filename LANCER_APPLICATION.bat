@echo off
title Systeme de Controle de la Contamination Metallique
echo ================================================
echo  SYSTEME DE CONTROLE DE LA CONTAMINATION METALLIQUE
echo  Likasi, Haut-Katanga - RDC
echo ================================================
echo.

REM Verifier que Python est installe
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERREUR: Python n'est pas installe ou non accessible.
    echo Installez Python depuis https://www.python.org
    pause
    exit /b 1
)

REM Installer les dependances si necessaire
echo Installation des dependances...
pip install matplotlib reportlab --quiet

echo.
echo Lancement de l'application...
python main.py

pause
