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

load_dotenv() # Lo usamos para cargar la API Key desde el archivo .env

# ------------------------------------------------------
# Definimos la clase State (memoria entre nodos)
# ------------------------------------------------------

class State(TypedDict):
    """
    Estructura de datos que sirve de memoria entre nodos (para que se comuniquen entre sí)

    Attributes:
        messages (list): Historial de mensajes (se usa add_messages para que los nuevos mensajes se añadan al final).

        pedir_cita (bool): vale True si y sólo si el cliente está en proceso de pedir una cita.
        fecha (str): fecha de la cita.
        hora (str): hora de la cita.
        servicio (str): servicio que quiere el cliente.
    """
    messages: Annotated[list, add_messages] # Se usa Annotated para que el nuevo mensaje de un nodo se añada la final de la lista.

    pedir_cita: bool
    fecha: str
    hora: str
    servicio: str  # Los únicos valores aceptados son "reparación" y "revisión general".

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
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

# ------------------------------------------------------
# Inicialización del modelo basado en LLM
# ------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0) # Definición del modelo y temperatura a usar

# Añadimos las herramientas a cada modelo.
# parallel_tool_calls=False sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError).
llm_chatbot = llm
llm_QandA = llm
llm_pedir_cita = llm.bind_tools([guardar_fecha, guardar_hora, guardar_servicio], parallel_tool_calls=False)

# ------------------------------------------------------
# Clasificación de intención (enrutamiento inicial del grafo)
# ------------------------------------------------------

class tiposIntencion(BaseModel):
    """Clase para estructurar la salida del router que identifica la intención del último mensaje del cliente (para dirigir el flujo al nodo adecuado)."""
    intent: Literal["QA", "pedir_cita", "unknown"] = Field(
        description=(
            "Categoría de la intención del cliente: "
            "'QA' si hace una pregunta general sobre bicicletas (precios de neumáticos, revisiones, sillines o cómo cuidar la bicicleta). "
            "'pedir_cita' si quiere pedir una cita o está dando datos de la cita (fecha, hora o servicio). "
            "'unknown' si no encaja claramente en ninguna de las anteriores (saludos, preguntas sobre el horario...)."
        )
    )

llm_router = llm.with_structured_output(tiposIntencion)

# ------------------------------------------------------
# Lista de FAQs para el RAG del nodo chatbot_QandA_node
# ------------------------------------------------------

# Almacenamos las FAQs en una lista
FAQs = [
    "Pregunta: ¿Cuánto cuesta un neumático nuevo?\nRespuesta: 20€.",
    "Pregunta: ¿Cuánto cuesta una revisión general?\nRespuesta: 150€.",
    "Pregunta: ¿Cuánto cuesta un sillín nuevo?\nRespuesta: Entre 50€ y 100€.",
    "Pregunta: ¿Qué puedo hacer para cuidar mi bicicleta?\nRespuesta: Deberías limpiarla habitualmente, revisar la presión de los neumáticos y lubricar la cadena.",
]

# Almacenamos las FAQS en una estructura de datos vectorial + embedding
embeddings_model = FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
vector_store_FAQs = InMemoryVectorStore(embeddings_model)
vector_store_FAQs.add_texts(FAQs)

def get_FAQs_parecidas(query: str, numero_FAQs: int = 2) -> list[str]:
    """
    Devuelve las 'numero_FAQs' FAQs que más se parecen a query.

    Args:
        query (str): string a comparar con las FAQs.
        numero_FAQs (int): número de FAQs parecidas que se quieren devolver.

    Returns:
        list[str]: lista de FAQs más parecidas a query ordenadas de más similitud a menos (están formateadas como "Pregunta: ...\nRespuesta: ...").
    """
    # Hace la búsqueda/comparación.
    FAQs_devueltas = vector_store_FAQs.similarity_search(query, k=numero_FAQs) # Es de tipo list[Document]

    # Guardamos el texto de las FAQs devueltas en una lista
    FAQs_parecidas = []
    for faq in FAQs_devueltas:
        FAQs_parecidas.append(faq.page_content)

    return FAQs_parecidas

# ------------------------------------------------------
# Definimos los nodos
# ------------------------------------------------------

def clean_text(text: str) -> str:
    """
    Limpia strings para evitar que los modelos fallen por caracteres no reconocidos.

    Args:
        text (str): string que va a ser limpiado.

    Returns:
        str: string sin caracteres fuera del UTF-8.
    """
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

    last_message = state["messages"][-1] # Obtenemos el mensaje con la pregunta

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

    if state.get("pedir_cita", False) == True: # Si pedir_cita en State está marcado, es porque el usuario está en proceso de reservar una cita.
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

# ------------------------------------------------------
# Construimos el grafo del agente
# ------------------------------------------------------

builder = StateGraph(State) # Indicamos que la estructura State es la que usaremos de memoria entre nodos

# Añadimos los nodos
builder.add_node("chatbot_node", chatbot_node)

builder.add_node("chatbot_QandA_node", chatbot_QandA_node)

builder.add_node("pedir_cita_node", pedir_cita_node)
builder.add_node("tools_node_pedir_cita", tools_node_pedir_cita)

builder.add_node("crear_cita_node", crear_cita_node)


# DEFINIMOS LAS ARISTAS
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


# Guarda la conversación a través de SQLiteSaver por si se cerrara el programa de forma repentina.
conexion_memory = sqlite3.connect("bike-shop_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

# Compilamos el grafo
graph = builder.compile(checkpointer=memory)

# Hacemos el diagrama de la estructura del sistema
try:
    graph.get_graph().draw_mermaid_png(output_file_path='bike-shop_graph.png')
except Exception as e:
    print(f"Error al generar el diagrama de la estructura del sistema: {e}")

# ------------------------------------------------------
# Interacción con el agente por terminal
# ------------------------------------------------------

def print_state(graph, config):
    """
    Función para imprimir la memoria de tipo State.

    Args:
        graph (CompiledStateGraph): Grafo compilado de LangGraph.
        config (dict): Configuración (contiene el thread_id).
    """
    state_snapshot = graph.get_state(config)

    print("--- ESTADO ACTUAL ---")
    print("Mensajes almacenados:")
    for msg in state_snapshot.values.get("messages", []):
        print(f" [{msg.type.upper()}] (ID: {getattr(msg, 'id', 'NULL')}): {msg.content}")


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "cliente_sesion_001"}} # config sirve para pasar metadatos (thread_id identifica la sesión de usuario)
    print("Bienvenido a mi tienda de bicicletas. ¿Qué puedo hacer por ti? Escribe 'salir' o 'exit' para terminar.\n")

    while True:
        user_input = input("Usuario: ")
        # Acaba la ejecución si el usuario escribe "salir" o "exit"
        if user_input.lower() in ["salir", "exit"]:
            break

        # Transmitimos el mensaje a través del grafo usando el thread_id configurado (state_final es un generador)
        state_final = graph.invoke(
            {"messages": [("user", user_input)]},
            config=config
        )
        last_message = state_final['messages'][-1]

        # Mostramos la respuesta por consola si proviene de la IA y tiene contenido legible
        if last_message.type == "ai" and last_message.content:
            bot_name = last_message.response_metadata.get("bot_name")
            if bot_name:
                print(f"Bot: [{bot_name}] {last_message.content}\n")
            else:
                print(f"Bot: {last_message.content}\n")

        # Imprimimos el State
        # print_state(graph, config)