"""
Inicia el servidor de la WebApp y el de probar chatbots. Después, abre TaskGraph Designer en el navegador.
"""

import os
import threading
import uvicorn
import webbrowser
from pathlib import Path

from server import app

URL = "http://127.0.0.1:8000"

os.chdir(Path(__file__).resolve().parent.parent / "TaskGraph")

threading.Timer(2, lambda: webbrowser.open(URL)).start()
uvicorn.run(app, host="127.0.0.1", port=8000)