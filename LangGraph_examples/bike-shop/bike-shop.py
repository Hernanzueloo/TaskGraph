"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en bike-shop de Taskyto.
En este caso se usa LangGraph directamente para comparar con el bot equivalente de TaskGraph/examples/bike_shop.
"""

import sqlite3
from typing import Annotated, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import SystemMessage, ToolMessage, AIMessage
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv() # Para leer la API Key del .env

# ESTADO

class State(TypedDict):
    messages: Annotated[list, add_messages] # add_messages añade los mensajes nuevos al final

    pedir_cita: bool # True mientras el cliente está pidiendo cita
    fecha: str
    hora: str
    servicio: str  # Los únicos valores aceptados son "reparación" y "revisión general".

# TOOLS
# Para modificar State desde una @tool se usa Command con update.

@tool
def guardar_fecha(fecha: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda la fecha de la cita.
    """
    return Command(update={
        "fecha": fecha,
        "messages": [ToolMessage(content=f"Se ha guardado que la fecha de la cita es {fecha}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_hora(hora: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda la hora de la cita.
    """
    return Command(update={
        "hora": hora,
        "messages": [ToolMessage(content=f"Se ha guardado que la hora de la cita es {hora}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_servicio(servicio: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el servicio que quiere el cliente. Los únicos valores que puedes introducir son: "reparación" y "revisión general".
    Si el cliente lo escribe mal, tú debes escribirlo bien.
    """
    if servicio != "reparación" and servicio != "revisión general":
        return "Servicio no soportado. Los únicos valores aceptados en 'servicio' son: `reparación` y `revisión general`."
    return Command(update={
        "servicio": servicio,
        "messages": [ToolMessage(content=f"Se ha guardado que el cliente quiere el servicio {servicio}.", tool_call_id=tool_call_id)]
    })

# MODELO

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# parallel_tool_calls=False para que no llame a más de una tool en el mismo mensaje (si se modifica la misma variable del State más de una ves en el mismo paso LangGraph lanza InvalidUpdateError).
llm_chatbot = llm
llm_QandA = llm
llm_pedir_cita = llm.bind_tools([guardar_fecha, guardar_hora, guardar_servicio], parallel_tool_calls=False)

# ROUTER DE INTENCIÓN

class tiposIntencion(BaseModel):
    """Salida estructurada del router de intención."""
    intent: Literal["QA", "pedir_cita", "unknown"] = Field(
        description=(
            "Categoría de la intención del cliente: "
            "'QA' si hace una pregunta general sobre bicicletas (precios de neumáticos, revisiones, sillines o cómo cuidar la bicicleta). "
            "'pedir_cita' si quiere pedir una cita o está dando datos de la cita (fecha, hora o servicio). "
            "'unknown' si no encaja claramente en ninguna de las anteriores (saludos, preguntas sobre el horario...)."
        )
    )

llm_router = llm.with_structured_output(tiposIntencion)

# RAG (FAQs de chatbot_QandA_node)

FAQs = [
    "Pregunta: ¿Cuánto cuesta un neumático nuevo?\nRespuesta: 20€.",
    "Pregunta: ¿Cuánto cuesta una revisión general?\nRespuesta: 150€.",
    "Pregunta: ¿Cuánto cuesta un sillín nuevo?\nRespuesta: Entre 50€ y 100€.",
    "Pregunta: ¿Qué puedo hacer para cuidar mi bicicleta?\nRespuesta: Deberías limpiarla habitualmente, revisar la presión de los neumáticos y lubricar la cadena.",
]

# Embeddings de las FAQs
embeddings_model = FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
vector_store_FAQs = InMemoryVectorStore(embeddings_model)
vector_store_FAQs.add_texts(FAQs)

def get_FAQs_parecidas(query: str, numero_FAQs: int = 2) -> list[str]:
    """Devuelve el texto de las numero_FAQs FAQs más parecidas a query."""
    FAQs_devueltas = vector_store_FAQs.similarity_search(query, k=numero_FAQs)
    FAQs_parecidas = []
    for faq in FAQs_devueltas:
        FAQs_parecidas.append(faq.page_content)

    return FAQs_parecidas

# NODOS

# Algunos modelos sólo soportan UTF-8
def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return text
    return text.encode("utf-8", errors="ignore").decode("utf-8")

def chatbot_node(state: State):
    """
    Nodo principal: se redirige aquí todo mensaje sin intención clara.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres un chatbot que ayuda a los clientes de una tienda de bicicletas. Eres el dueño de la tienda.\n"
        "Si te preguntan por el horario, responde que la tienda abre todos los días laborables de 9:00 a 17:30.\n"
        "Si te saludan, responde: 'Bienvenido a mi tienda de bicicletas. Soy el dueño y estaré encantado de ayudarte. ¿Qué puedo hacer por ti?'.\n"
        "Si el mensaje no tiene que ver con la tienda, responde: 'Lo siento, hay un poco de ruido en la tienda, ¿puedes repetirlo?'"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_chatbot.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_GENERAL"

    return {"messages": [response]}

def chatbot_QandA_node(state: State):
    """
    Nodo encargado de responder a las preguntas del cliente.
    Se usa RAG para que tenga una base de FAQs sobre la que basar sus respuestas.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    last_message = state["messages"][-1]

    # Obtenemos las FAQs parecidas a la pregunta del cliente
    FAQs_parecidas = get_FAQs_parecidas(last_message.content)
    FAQs_parecidas_str = "\n\n".join(FAQs_parecidas)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de responder a las preguntas del usuario basándote ÚNICAMENTE en las FAQs recuperadas.\n"
        "NUNCA te inventes una respuesta, si no la puedes responder con la información que tienes, di que no tienes esa información.\n"
        "Estas son las FAQs recuperadas por ser las más relevantes para la pregunta del cliente:\n\n"
        f"{FAQs_parecidas_str}"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_QandA.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_QA"

    return {"messages": [response]}

def pedir_cita_node(state: State):
    """
    Nodo encargado de obtener la información necesaria para reservar la cita.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de registrar las citas de una tienda de reparación de bicicletas.\n"
        "Es OBLIGATORIO saber la fecha de la cita, la hora de la cita y el servicio que quiere el cliente (reparación o revisión general).\n"
        "Cuando sepas la fecha de la cita usa la herramienta 'guardar_fecha' para almacenarla en el estado.\n"
        "Cuando sepas la hora de la cita usa la herramienta 'guardar_hora' para almacenarla en el estado.\n"
        "Cuando sepas el servicio que quiere el cliente usa la herramienta 'guardar_servicio' para almacenarlo en el estado.\n"
        "Si falta algún dato, pídeselo al cliente."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_pedir_cita.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_PEDIR_CITA"

    return {"pedir_cita": True, "messages": [response]}

def crear_cita_node(state: State):
    """
    Nodo encargado de reservar la cita una vez toda la información ya se ha obtenido.
    """
    print("Cita guardada")

    confirmation = AIMessage(
        content=f"He reservado tu cita para el {state['fecha']} a las {state['hora']} para una {state['servicio']}. ¡Hasta la próxima!",
        response_metadata={"bot_name": "BOT_CREAR_CITA"}
    )

    return {"pedir_cita": False, "fecha": None, "hora": None, "servicio": None, "messages": [confirmation]}

def route_entry(state: State):
    """
    Router basado en LLM para identificar la intención del último mensaje del cliente (para dirgir el flujo al nodo adecuado).
    """

    if state.get("pedir_cita", False) == True: # Si está pidiendo cita no hace falta clasificar
        return "pedir_cita"

    last_message = state["messages"][-1]

    router_prompt = [
        SystemMessage(content=(
            "Eres el encargado de identificar la intención de un cliente de una tienda de bicicletas.\n"
            "Clasifica ÚNICAMENTE el último mensaje del cliente en una de estas categorías:\n"
            "- QA: pregunta general sobre bicicletas (precios de neumáticos, revisiones, sillines o cómo cuidar la bicicleta).\n"
            "- pedir_cita: quiere pedir una cita o está dando datos de la cita (fecha, hora o servicio).\n"
            "- unknown: no encaja claramente en ninguna de las anteriores (saludos, preguntas sobre el horario, mensajes ambiguos, etc.)."
        )),
        last_message,
    ]

    result = llm_router.invoke(router_prompt)

    return result.intent

def route_pedir_cita(state: State):
    """
    Decide el flujo del grafo tras pedir_cita_node.
    """

    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_node_pedir_cita"

    if state.get("pedir_cita") == True and state.get("fecha") != None and state.get("hora") != None and state.get("servicio") != None:
        return "crear_cita_node"

    return END

# Creamos los nodos de las tools
tools_node_pedir_cita = ToolNode([guardar_fecha, guardar_hora, guardar_servicio])

# GRAFO

builder = StateGraph(State)

# Nodos
builder.add_node("chatbot_node", chatbot_node)

builder.add_node("chatbot_QandA_node", chatbot_QandA_node)

builder.add_node("pedir_cita_node", pedir_cita_node)
builder.add_node("tools_node_pedir_cita", tools_node_pedir_cita)

builder.add_node("crear_cita_node", crear_cita_node)


# Aristas
# Enrutador inicial
builder.add_conditional_edges(
    START,
    route_entry,
    {
        "unknown": "chatbot_node",
        "QA": "chatbot_QandA_node",
        "pedir_cita": "pedir_cita_node",
    }
)

# Flujo por defecto
builder.add_edge("chatbot_node", END)

# Flujo de QandA
builder.add_edge("chatbot_QandA_node", END)

# Flujo para pedir cita
builder.add_conditional_edges(
    "pedir_cita_node",
    route_pedir_cita,
    {
        "tools_node_pedir_cita": "tools_node_pedir_cita",
        "crear_cita_node": "crear_cita_node",
        END: END
    }
)
builder.add_edge("tools_node_pedir_cita", "pedir_cita_node") # Después de ejecutar la tool vuelve a pedir_cita_node
builder.add_edge("crear_cita_node", END)


# Se persiste la conversación en SQLite
conexion_memory = sqlite3.connect("bike-shop_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

graph = builder.compile(checkpointer=memory)

# Imagen del grafo
try:
    graph.get_graph().draw_mermaid_png(output_file_path='bike-shop_graph.png')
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
    config = {"configurable": {"thread_id": "cliente_sesion_001"}} # thread_id identifica la conversación
    print("Bienvenido a mi tienda de bicicletas. ¿Qué puedo hacer por ti? Escribe 'salir' o 'exit' para terminar.\n")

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