import sys
from pathlib import Path
from typing import Optional
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "TaskGraph"))
from src import TaskBot

app = FastAPI()

bot: Optional[TaskBot] = None # último bot recibido

class BodyCode(BaseModel):
    code: str

class BodyMsg(BaseModel):
    message: str
    thread_id: str


@app.post("/new_bot")
def new_bot(body: BodyCode) -> dict:
    """
    Ejecuta el código generado por el editor y guarda la variable bot que define.
    """
    global bot

    vars = {"__name__": "vars"}
    try:
        exec(body.code, vars)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al construir el chatbot: {e}")

    if not isinstance(vars.get("bot"), TaskBot):
        raise HTTPException(status_code=400, detail="Error al construir el chatbot: el código no define la variable bot")

    bot = vars["bot"]
    return {}


@app.post("/new_msg")
def new_msg(body: BodyMsg) -> dict:
    """Devuelve la respuesta del bot."""
    if bot is None:
        raise HTTPException(status_code=400, detail="No hay ningún chatbot guardado")

    try:
        respuesta = bot.chat(body.message, thread_id=body.thread_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"El chatbot ha fallado al responder: {e}")

    return {"reply": respuesta}

# El mismo servidor se usa para la WebApp
dist_folder = Path(__file__).resolve().parent / "dist"
app.mount("/", StaticFiles(directory=dist_folder, html=True))