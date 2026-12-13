"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en song-recommender de Taskyto.
En este caso se usa LangGraph directamente para comparar con el bot equivalente de TaskGraph/examples/song_recommender.
"""

import sqlite3
from typing import Annotated
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import SystemMessage, ToolMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv() # Para leer la API Key del .env

# ESTADO

class State(TypedDict):
    messages: Annotated[list, add_messages] # add_messages añade los mensajes nuevos al final

    idioma: str # Los únicos valores aceptados son "español", "inglés" y "francés".
    genero: str

# TOOLS
# Para modificar State desde una @tool se usa Command con update.

@tool
def guardar_idioma(idioma: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el idioma de las canciones que quiere el usuario. Los únicos valores que puedes introducir son: 'español', 'inglés' y 'francés'.
    """
    if idioma not in ["español", "inglés", "francés"]:
        return "Idioma no soportado. Los únicos valores aceptados en 'idioma' son: `español`, `inglés` y `francés`."
    return Command(update={
        "idioma": idioma,
        "messages": [ToolMessage(content=f"Se ha guardado que el idioma es {idioma}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_genero(genero: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el género de las canciones que quiere el usuario.
    """
    return Command(update={
        "genero": genero,
        "messages": [ToolMessage(content=f"Se ha guardado que el género es {genero}.", tool_call_id=tool_call_id)]
    })

# MODELO

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# parallel_tool_calls=False para que no llame a más de una tool en el mismo mensaje (si se modifica la misma variable del State más de una ves en el mismo paso LangGraph lanza InvalidUpdateError).
llm_pedir_datos = llm.bind_tools([guardar_idioma, guardar_genero], parallel_tool_calls=False)

# NODOS

# Algunos modelos sólo soportan UTF-8
def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return text
    return text.encode("utf-8", errors="ignore").decode("utf-8")

def pedir_datos_node(state: State):
    """
    Nodo encargado de obtener el género y el idioma de las canciones.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres parte de un chatbot que recomienda canciones a los usuarios. "
        "Responde SOLO a mensajes relacionados con la recomendación de canciones. No respondas a preguntas que no estén relacionadas. "
        "Es OBLIGATORIO saber el idioma (español, inglés o francés) y el género de las canciones.\n"
        "Cuando sepas el idioma usa la herramienta 'guardar_idioma' para almacenarlo en el estado. "
        "Cuando sepas el género usa la herramienta 'guardar_genero' para almacenarlo en el estado. "
        "Si falta algún dato, pídeselo al usuario. "
        "Cuando no sepas que responder di \"¡Hola! Puedo recomendarte algo de música. Sólo tienes que decirme qué género musical te gusta y en qué idioma está la canción.\""
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_pedir_datos.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_PEDIR_DATOS"

    return {"messages": [response]}

def recomendador_node(state: State):
    """
    Nodo encargado de recomendar las canciones cuando se tienen todos los datos.
    """
    idioma = state["idioma"]
    genero = state["genero"].lower()

    if idioma == "español" and genero == "rock":
        recomendacion = "Feo, fuerte y formal y La chica de ayer"
    elif idioma == "inglés" and genero == "pop":
        recomendacion = "Sky full of stars y Yellow"
    else:
        recomendacion = None

    if recomendacion:
        texto = f"Recomendando canciones de {genero} en {idioma}: {recomendacion}"
    else:
        texto = f"No conozco ninguna canción de {genero} en {idioma}"

    respuesta = AIMessage(
        content=texto,
        response_metadata={"bot_name": "BOT_RECOMENDADOR"}
    )

    return {"genero": None, "idioma": None, "messages": [respuesta]}

def route_pedir_datos(state: State):
    """
    Decide el flujo del grafo tras pedir_datos_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_node_pedir_datos"

    if state.get("genero") != None and state.get("idioma") != None:
        return "recomendador_node"

    return END

# Creamos los nodos de las tools
tools_node_pedir_datos = ToolNode([guardar_idioma, guardar_genero])

# GRAFO

builder = StateGraph(State)

# Nodos
builder.add_node("pedir_datos_node", pedir_datos_node)
builder.add_node("tools_node_pedir_datos", tools_node_pedir_datos)

builder.add_node("recomendador_node", recomendador_node)


# Aristas
builder.add_edge(START, "pedir_datos_node")

builder.add_conditional_edges(
    "pedir_datos_node",
    route_pedir_datos,
    {
        "tools_node_pedir_datos": "tools_node_pedir_datos",
        "recomendador_node": "recomendador_node",
        END: END
    }
)
builder.add_edge("tools_node_pedir_datos", "pedir_datos_node") # Después de ejecutar la tool vuelve a pedir_datos_node
builder.add_edge("recomendador_node", END)


# Se persiste la conversación en SQLite
conexion_memory = sqlite3.connect("song-recommender_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

graph = builder.compile(checkpointer=memory)

# Imagen del grafo
try:
    graph.get_graph().draw_mermaid_png(output_file_path='song-recommender_graph.png')
except Exception as e:
    print(f"Error al generar el diagrama de la estructura del sistema: {e}")

# CONSOLA

# Para depurar imprime los mensajes guardados en el State
def print_state(graph, config):
    state_snapshot = graph.get_state(config)

    print("--- ESTADO ACTUAL ---")
    print("Mensajes almacenados:")
    for msg in state_snapshot.values.get("messages", []):
        print(f" [{msg.type.upper()}] (ID: {getattr(msg, 'id', 'NULL')}): {msg.content}")


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "usuario_sesion_001"}} # thread_id identifica la conversación
    print("¡Hola! ¿Cómo puedo ayudarte? Escribe 'salir' o 'exit' para terminar.\n")

    while True:
        user_input = input("Usuario: ")
        if user_input.lower() in ["salir", "exit"]:
            break

        state_final = graph.invoke(
            {"messages": [("user", user_input)]},
            config=config
        )
        last_message = state_final['messages'][-1]

        # Los ToolMessage y los mensajes vacíos no se imprimen
        if last_message.type == "ai" and last_message.content:
            bot_name = last_message.response_metadata.get("bot_name")
            if bot_name:
                print(f"Bot: [{bot_name}] {last_message.content}\n")
            else:
                print(f"Bot: {last_message.content}\n")

        # print_state(graph, config)
