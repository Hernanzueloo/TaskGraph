"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en smart_calculator de Taskyto.
En este caso se usa LangGraph directamente para comparar con el bot equivalente de TaskGraph/examples/smart_calculator.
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

    operacion: str # Los únicos valores aceptados son "suma", "resta", "multiplicacion" y "division".
    izq: float
    dcho: float

# TOOLS
# Para modificar State desde una @tool se usa Command con update.

@tool
def guardar_operacion(operacion: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda la operación que quiere hacer el usuario. Los únicos valores que puedes introducir son: "suma", "resta", "multiplicacion" y "division".
    """
    if operacion not in ["suma", "resta", "multiplicacion", "division"]:
        return "Operación no soportada. Los únicos valores aceptados en 'operacion' son: `suma`, `resta`, `multiplicacion` y `division`."
    return Command(update={
        "operacion": operacion,
        "messages": [ToolMessage(content=f"Se ha guardado que la operación es {operacion}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_izquierdo(izq: float, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el primer número de la operación (el de la izquierda).
    """
    return Command(update={
        "izq": izq,
        "messages": [ToolMessage(content=f"Se ha guardado que el primer número es {izq}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_derecho(dcho: float, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el segundo número de la operación (el de la derecha).
    """
    return Command(update={
        "dcho": dcho,
        "messages": [ToolMessage(content=f"Se ha guardado que el segundo número es {dcho}.", tool_call_id=tool_call_id)]
    })

# MODELO

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# parallel_tool_calls=False para que no llame a más de una tool en el mismo mensaje (si se modifica la misma variable del State más de una ves en el mismo paso LangGraph lanza InvalidUpdateError).
llm_pedir_datos = llm.bind_tools([guardar_operacion, guardar_izquierdo, guardar_derecho], parallel_tool_calls=False)

# NODOS

# Algunos modelos sólo soportan UTF-8
def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return text
    return text.encode("utf-8", errors="ignore").decode("utf-8")

def pedir_datos_node(state: State):
    """
    Nodo encargado de obtener la operación y los dos números.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres un chatbot calculadora que ayuda a los usuarios a hacer operaciones aritméticas.\n"
        "Responde SOLO a mensajes relacionados con cálculos. No respondas a preguntas que no estén relacionadas.\n"
        "Es OBLIGATORIO saber la operación (suma, resta, multiplicacion o division), el primer número y el segundo número.\n"
        "Cuando sepas la operación usa la herramienta 'guardar_operacion' para almacenarla en el estado.\n"
        "Cuando sepas el primer número usa la herramienta 'guardar_izquierdo' para almacenarlo en el estado.\n"
        "Cuando sepas el segundo número usa la herramienta 'guardar_derecho' para almacenarlo en el estado.\n"
        "Si falta algún dato, pídeselo al usuario."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_pedir_datos.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_PEDIR_DATOS"

    return {"messages": [response]}

def calcular_node(state: State):
    """
    Nodo encargado de hacer la operación cuando se tienen todos los datos.
    """
    operacion = state["operacion"]
    izq = state["izq"]
    dcho = state["dcho"]

    if operacion == "suma":
        resultado = izq + dcho
    elif operacion == "resta":
        resultado = izq - dcho
    elif operacion == "multiplicacion":
        resultado = izq * dcho
    else:
        resultado = izq / dcho

    respuesta = AIMessage(
        content=f"El resultado es {resultado:g}",
        response_metadata={"bot_name": "BOT_CALCULAR"}
    )

    return {"operacion": None, "izq": None, "dcho": None, "messages": [respuesta]}

def route_pedir_datos(state: State):
    """
    Decide el flujo del grafo tras pedir_datos_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_node_pedir_datos"

    if state.get("operacion") != None and state.get("izq") != None and state.get("dcho") != None:
        return "calcular_node"

    return END

# Creamos los nodos de las tools
tools_node_pedir_datos = ToolNode([guardar_operacion, guardar_izquierdo, guardar_derecho])

# GRAFO

builder = StateGraph(State)

# Nodos
builder.add_node("pedir_datos_node", pedir_datos_node)
builder.add_node("tools_node_pedir_datos", tools_node_pedir_datos)

builder.add_node("calcular_node", calcular_node)


# Aristas
builder.add_edge(START, "pedir_datos_node")

builder.add_conditional_edges(
    "pedir_datos_node",
    route_pedir_datos,
    {
        "tools_node_pedir_datos": "tools_node_pedir_datos",
        "calcular_node": "calcular_node",
        END: END
    }
)
builder.add_edge("tools_node_pedir_datos", "pedir_datos_node") # Después de ejecutar la tool vuelve a pedir_datos_node
builder.add_edge("calcular_node", END)


# Se persiste la conversación en SQLite
conexion_memory = sqlite3.connect("smart-calculator_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

graph = builder.compile(checkpointer=memory)

# Imagen del grafo
try:
    graph.get_graph().draw_mermaid_png(output_file_path='smart-calculator_graph.png')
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
    print("¿Qué operación quieres hacer? Escribe 'salir' o 'exit' para terminar.\n")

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
