@echo off
cd /d "%~dp0"
python visualizar_resultados.py --live
if errorlevel 1 pause
