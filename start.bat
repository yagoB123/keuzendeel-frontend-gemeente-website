@echo off
cd /d "%~dp0"
title Gemeente Opmeer - websiteprototype

echo === Gemeente Opmeer prototype wordt gestart ===
echo.

REM --- 1. Virtual environment aanmaken als die er nog niet is ---
if not exist .venv\Scripts\python.exe (
    echo Virtual environment aanmaken...
    py -3 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 (
        echo.
        echo FOUT: kan geen Python-venv maken. Installeer Python 3.10 of nieuwer
        echo van https://www.python.org/downloads/ en vink "Add python.exe to PATH" aan.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

REM --- 2. Afhankelijkheden installeren ---
echo Packages installeren...
python -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo.
    echo FOUT: pip install mislukt. Controleer je internetverbinding.
    pause
    exit /b 1
)

REM --- 3. Database initialiseren ( automatisch veilig om te herhalen ) ---
python backend\app.py init-db
if errorlevel 1 (
    echo.
    echo FOUT: database initialiseren mislukt.
    pause
    exit /b 1
)

REM --- 4. Medewerker-account aanmaken als er nog geen gebruikers zijn ---
python -c "import sqlite3,sys; c=sqlite3.connect('instance/opmeer.sqlite3'); sys.exit(0 if c.execute('SELECT COUNT(*) FROM users').fetchone()[0]>0 else 1)" >nul 2>nul
if errorlevel 1 (
    echo.
    echo Er is nog geen CMS-account. Maak er een aan:
    echo   Gebruikersnaam: kies zelf (bijv. admin)
    echo   Wachtwoord: minimaal 12 tekens
    echo.
    python backend\app.py create-user admin admin
    if errorlevel 1 (
        echo.
        echo FOUT: account aanmaken mislukt.
        pause
        exit /b 1
    )
)

REM --- 5. Server starten en browser openen ---
echo.
echo Server draait op http://127.0.0.1:5000/
echo CMS-login: http://127.0.0.1:5000/pages/login.html
echo.
echo Sluit dit venster om de server te stoppen.
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:5000/
python backend\app.py
pause
