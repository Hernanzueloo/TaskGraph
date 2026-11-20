"""
En este archivo se define el servidor con el que TaskGraph Designer ejecuta el chatbot diseñado en el editor.

Se arranca desde la carpeta TaskGraph con:
    uvicorn server:app
"""

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src import TaskBot

app = FastAPI()

# Se permite que la web del editor (servida por Vite) haga peticiones al servidor
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

bot: Optional[TaskBot] = None

# Cuerpo del mensaje que manda un nuevo bot
class BodyCode(BaseModel):
    code: str

# Cuerpo del mensaje que manda un nuevo mensaje
class BodyMsg(BaseModel):
    message: str
    thread_id: str


@app.post("/new_bot")
def new_bot(body: BodyCode) -> dict:
    """
    Guarda el chatbot definido en el código recibido.

    Args:
        body: código del chatbot.

    Raises:
        HTTPException: si hay algún error.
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
    """
    Manda el mensaje recibido al chatbot y devuelve su respuesta.

    Args:
        body: mensaje del usuario y conversación a la que pertenece.

    Returns:
        dict: respuesta del chatbot en el campo reply.

    Raises:
        HTTPException: si hay algún error.
    """
    if bot is None:
        raise HTTPException(status_code=400, detail="No hay ningún chatbot guardado")

    try:
        respuesta = bot.chat(body.message, thread_id=body.thread_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"El chatbot ha fallado al responder: {e}")

    return {"reply": respuesta}