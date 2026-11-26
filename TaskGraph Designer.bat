@echo off
rem Abre TaskGraph Designer e inicia el servidor para probar los chatbots. Si no existe el entorno con las dependencias, lo crea y las instala.
cd /d "%~dp0"

if not exist venv-windows (
    python -m venv venv-windows
    venv-windows\Scripts\python -m pip install -r requirements.txt
)

cd TaskGraph
..\venv-windows\Scripts\python iniciar_server.py
pause
