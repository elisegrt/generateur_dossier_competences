@echo off
mode con: cols=80 lines=15
echo =========================================
echo    LANCEMENT DU GENERATEUR DE DOSSIER DE COMPETENCES...
echo =========================================
echo.
echo Ne fermez pas cette fenetre tant que vous utilisez l'outil.
echo.

:: Ouvre automatiquement votre navigateur web par defaut
start http://127.0.0.1:5000

:: Lance le serveur Flask
python src/app.py

pause