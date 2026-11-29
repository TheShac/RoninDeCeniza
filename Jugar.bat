@echo off
rem Lanzador de Ronin de Ceniza: doble clic para jugar.
title Ronin de Ceniza
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" goto crear
"%PY%" -c "import sys" >nul 2>&1
if errorlevel 1 goto venv_roto
"%PY%" -c "import pygame" >nul 2>&1
if errorlevel 1 goto instalar
goto jugar

:crear
echo Preparando el juego por primera vez. Se necesita internet.
where py >nul 2>&1
if errorlevel 1 goto crear_con_python
py -3 -m venv .venv
goto creado
:crear_con_python
python -m venv .venv
:creado
if not exist "%PY%" goto sin_python

:instalar
echo Instalando pygame-ce...
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto sin_pygame

:jugar
echo Abriendo el juego. Esta ventana se cierra sola al salir.
"%PY%" src\main.py
if not "%errorlevel%"=="0" goto error
exit /b 0

:sin_python
echo.
echo No se pudo usar Python. Instala Python 3.11 o superior desde python.org
echo y marca la casilla "Add python.exe to PATH".
goto fin

:venv_roto
echo.
echo La carpeta .venv no funciona en este equipo (suele pasar al copiarla desde otro).
echo Borra la carpeta .venv y vuelve a abrir Jugar.bat con internet.
goto fin

:sin_pygame
echo.
echo No se pudo instalar pygame-ce. Revisa la conexion a internet.
goto fin

:error
echo.
echo El juego se cerro con un error. El detalle aparece arriba.

:fin
echo.
pause
exit /b 1
