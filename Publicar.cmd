@echo off
setlocal
cd /d "%~dp0"
title Fotos en orden - Publicar en GitHub
echo 1. Subir cambios ahora
echo 2. Sincronizar automaticamente mientras esta ventana siga abierta
echo 3. Salir
choice /c 123 /n /m "Seleccion: "
if errorlevel 3 exit /b
if errorlevel 2 (py -3.13 sincronizar.py --auto) else (py -3.13 sincronizar.py)
pause
