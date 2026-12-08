@echo off
rem Lance la galerie sur http://localhost:8765 (fermer cette fenetre pour arreter)
cd /d "%~dp0"
where python >nul 2>nul && (python serve.py) || (py serve.py)
pause
