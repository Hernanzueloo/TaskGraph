"""
Servidor para probar desde TaskGraph Designer el chatbot editado.

Se arranca desde la carpeta TaskGraph con:
    uvicorn server:app
"""

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src import TaskBot

app = FastAPI()

# El editor se sirve desde Vite, hay que evitar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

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
        raise HTTPException(status_code=400, detail=f"Error al construir el chatbot: {e}")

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