"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en photography de Taskyto.
En este casa se usa LangGraph con la intención de adaptarlo posteriormente a la Libreria personalizada.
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
        name (str): nombre del cliente.
        phone_number (str): número de teléfono del cliente.
        email (str): email del cliente.
        date (str): fecha de la cita.

        pedir_estimacion_sesion (bool): vale True si y sólo si el cliente está en proceso de pedir una estimación de precios.
        media (str): tipo de medio de las obras de arte.
        number_artworks (int): número de obras de arte.
        type_artworks (str): tipo de obras de arte.
    """
    messages: Annotated[list, add_messages] # Se usa Annotated para que el nuevo mensaje de un nodo se añada la final de la lista.

    pedir_cita: bool
    name: str
    phone_number: str
    email: str
    date: str

    pedir_estimacion_sesion: bool
    media: str                  # Los únicos valores aceptados en 'media' son: `fotografía`, `video` y `renderizado 3D`.
    number_artworks: int        # El valor de "number_artworks" debe ser un entero estrictamente positivo.
    type_artworks: str          # Los únicos valores aceptados en 'type_artworks' son: "imagen", "escultura" y "ceramica".

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
# Para modificar State desde una @tool se usa Command con update.

@tool
def guardar_name(name: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el nombre del cliente para poder pedir cita.
    """
    return Command(update={
        "name": name,
        "messages": [ToolMessage(content=f"Se ha guardado que el nombre del cliente es {name}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_phone_number(phone_number: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el número de teléfono del cliente para poder pedir cita.
    """
    return Command(update={
        "phone_number": phone_number,
        "messages": [ToolMessage(content=f"Se ha guardado que el número de teléfono del cliente es {phone_number}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_email(email: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el email del cliente para poder pedir cita.
    """
    return Command(update={
        "email": email,
        "messages": [ToolMessage(content=f"Se ha guardado que el email del cliente es {email}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_date(date: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda la fecha de la cita que quiere pedir el cliente.
    """
    return Command(update={
        "date": date,
        "messages": [ToolMessage(content=f"Se ha guardado que el cliente quiere cita para el {date}.", tool_call_id=tool_call_id)]
    })


@tool
def guardar_media(media: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el medio de las obras de arte para la estimación de precio de la sesión.
    Los únicos valores aceptados en 'media' son: "fotografía", "video" y "renderizado 3D".
    """
    if media != "fotografía" and media != "video" and media != "renderizado 3D":
        return "Medio no soportado. Los únicos valores aceptados en 'media' son: `fotografía`, `video` y `renderizado 3D`."
    return Command(update={
        "media": media,
        "messages": [ToolMessage(content=f"Se ha guardado que el medio de las obras de arte es {media}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_number_artworks(number_artworks: int, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el número de las obras de arte para la estimación de precio de la sesión.
    El valor de "number_artworks" debe ser un entero estrictamente positivo.
    """
    if number_artworks <= 0:
        return "Error al guardar. El valor de 'number_artworks' debe ser un entero estrictamente positivo."
    return Command(update={
        "number_artworks": number_artworks,
        "messages": [ToolMessage(content=f"Se ha guardado que el número de obras de arte es {number_artworks}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_type_artworks(type_artworks: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el tipo de las obras de arte para la estimación de precio de la sesión.
    Los únicos valores aceptados en 'type_artworks' son: "imagen", "escultura" y "ceramica".
    """
    if type_artworks != "imagen" and type_artworks != "escultura" and type_artworks != "ceramica":
        return "Tipo de obra de arte no soportado. Los únicos valores aceptados en 'type_artworks' son: `imagen`, `escultura` y `ceramica`."
    return Command(update={
        "type_artworks": type_artworks,
        "messages": [ToolMessage(content=f"Se ha guardado que el tipo de las obras de arte es {type_artworks}.", tool_call_id=tool_call_id)]
    })


# ------------------------------------------------------
# Inicialización del modelo basado en LLM
# ------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0) # Definición del modelo y temperatura a usar

# Añadimos las herramientas a cada modelo.
# parallel_tool_calls=False sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError).
llm_chatbot = llm
llm_QandA = llm
llm_info_call_appointment = llm.bind_tools([guardar_name, guardar_phone_number, guardar_email, guardar_date], parallel_tool_calls=False)
llm_session_details = llm.bind_tools([guardar_media, guardar_number_artworks, guardar_type_artworks], parallel_tool_calls=False)

# ------------------------------------------------------
# Clasificación de intención (enrutamiento inicial del grafo)
# ------------------------------------------------------

class tiposIntencion(BaseModel):
    """Clase para estructurar la salida del router que identifica la intención del último mensaje del cliente (para dirigir el flujo al nodo adecuado)."""
    intent: Literal["QA", "appointment", "price_estimate", "unknown"] = Field(
        description=(
            "Categoría de la intención del cliente: "
            "'QA' si pregunta algo general sobre la tienda (horarios, ubicación, portfolio, soportes de trabajo ...). "
            "'appointment' si quiere pedir, cambiar o cancelar una cita para una sesión. "
            "'price_estimate' si quiere una estimación de precio para un trabajo concreto. "
            "'unknown' si no encaja claramente en ninguna de las anteriores."
        )
    )

llm_router = llm.with_structured_output(tiposIntencion)

# ------------------------------------------------------
# Lista de FAQs para el RAG del nodo chatbot_QandA_node 
# ------------------------------------------------------

# Almacenamos las FAQs en una lista
FAQs = [
    "Pregunta: ¿Qué horario tenéis?\nRespuesta: Realizamos sesiones fotográficas artísticas tanto en exteriores como en nuestro estudio del SoHo. Estamos abiertos de lunes a viernes, de 9:00 a 17:00.",
    "Pregunta: ¿Dónde está la tienda?\nRespuesta: La tienda está en el SoHo, en el número 14 de Wooster Street.",
    "Pregunta: Habladme de vuestro portfolio, ¿en qué proyectos importantes habéis trabajado?\nRespuesta: Recientemente hemos trabajado en grandes proyectos de digitalización in situ para el Taller del Prado, en Madrid (España), y el Museo de Arte del Centro Cultural Eduardo León Jiménez, en Santiago (República Dominicana).",
    "Pregunta: ¿Cobráis por hora o por número de fotos?\nRespuesta: Cobramos 200 $ por hora.",
    "Pregunta: ¿En qué soportes trabajáis?\nRespuesta: Principalmente en fotografías, pero también en vídeo y en renderización virtual/3D.",
]

# Almacenamos las FAQS en una estructura de datos vectorial + embedding
embeddings_model = FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2") #TODO 1 cambiar a un modelo de OpenAI (de momento hago el embedding en local porque no tengo permiso para acceder a un embedding de OpenAI)
vector_store_FAQs = InMemoryVectorStore(embeddings_model)
vector_store_FAQs.add_texts(FAQs)

def get_FAQs_parecidas(query: str, numero_FAQs: int = 3) -> list[str]:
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
#TODO pensar si quiero añadir summary o dejarlo así al ser sólo una recreación de Taskyto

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
        "Eres un chatbot de una tienda de fotografía llamad ArtClicks, especializada en fotografías para galerías de arte. \n"
        "La tienda también trabaja con otros productos como vídeo y renderizado 3D.\n"
        "Tu función es ayudar a los clientes a pedir cita para una sesión, dar estimaciones de precios y responder a problemas relacionados con la tienda.\n"
        "Si te saludan, da la bienvenida a la tienda, explica que estamos especializados en fotografías para galerías de arte y pregunta en qué puedes ayudar.\n\n"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_chatbot.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_PRINCIPAL"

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
        "Eres el encargado de responder a las preguntas del cliente basándote ÚNICAMENTE en las FAQs recuperadas a continuación.\n"
        "NUNCA te inventes una respuesta. Si no la puedes responder con la información siguiente, di que no tienes esa información.\n"
        "Estas son las FAQs recuperadas por ser las más relevantes para la pregunta del cliente:\n\n"
        f"{FAQs_parecidas_str}"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_QandA.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_QA"

    return {"messages": [response]}

def get_info_call_appointment_node(state: State):
    """
    Nodo encargado de obtener la información de la cita y de reservarla.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de obtener toda la información necesaria para reservar una cita.\n"
        "Es OBLIGATORIO para hacer una reserva saber el nombre del cliente, número de teléfono del cliente, email del cliente y fecha de la cita.\n"
        "Cuando sepas el nombre del cliente usa la herramienta 'guardar_name' para almacenarlo en el estado.\n"
        "Cuando sepas el número de teléfono del cliente usa la herramienta 'guardar_phone_number' para almacenarlo en el estado.\n"
        "Cuando sepas el email del cliente usa la herramienta 'guardar_email' para almacenarlo en el estado.\n"
        "Cuando sepas la fecha en la que quiere tener la cita usa la herramienta 'guardar_date' para almacenarlo en el estado.\n"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_info_call_appointment.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_INFO_CALL_APPOINTMENT"

    return {"pedir_cita": True, "messages": [response]}

def create_call_appointment_node(state: State):
    """
    Nodo encargado de reservar la cita una vez toda la información ya se ha obtenido.
    """

    confirmation = AIMessage(
        content=(
            f"Cita reservada para el '{state.get('date')}' para '{state.get('name')}'. "
            f"Se le mandará toda la información relacionada con la cita al teléfono '{state.get('phone_number')}' y al email '{state.get('email')}'."
        ),
        response_metadata={"bot_name": "BOT_CREATE_CALL_APPOINTMENT"}
    )

    return {"pedir_cita": False, "name": None, "phone_number": None, "email": None, "date": None, "messages": [confirmation]}

def chatbot_session_details_node(state: State):
    """
    Nodo encargado de obtener los detalles de la sesión, incluyendo el tipo de medio, el número y tipo de obras de arte.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
            "Eres el encargado de obtener toda la información necesaria para estimar el precio de una sesión.\n"
            "Es OBLIGATORIO para estimar el precio de una sesión saber el tipo de medio, el número y tipo de obras de arte.\n"
            "Cuando sepas tipo de medio de las obras de arte usa la herramienta 'guardar_media' para almacenarlo en el estado.\n"
            "Cuando sepas el número de obras de arte usa la herramienta 'guardar_number_artworks' para almacenarlo en el estado.\n"
            "Cuando sepas el tipo de las obras de arte usa la herramienta 'guardar_type_artworks' para almacenarlo en el estado.\n"
            )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_session_details.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_SESSION_DETAILS"

    return {"pedir_estimacion_sesion": True, "messages": [response]}

def chatbot_estimate_price_node(state: State):
    """
    Nodo encargado de hacer la estimación de precios una vez toda la información ya se ha obtenido.
    """

    artwork_prices = {
        "escultura": 10,
        "imagen": 1,
        "ceramica": 5,
    }
    media_prices = {
        "fotografía": 50,
        "video": 200,
        "renderizado 3D": 290,
    }
    price = artwork_prices[state["type_artworks"]]*media_prices[state["media"]]

    estimate = AIMessage(
        content=f"El precio rondará los {state['number_artworks']*price}€, pero puede depender de otros factores, como el tamaño de las obras.",
        response_metadata={"bot_name": "BOT_ESTIMATE_PRICE"}
    )

    return {"pedir_estimacion_sesion": False, "type_artworks": None, "media": None, "number_artworks": None, "messages": [estimate]}

def route_entry(state: State):
    """
    Router basado en LLM para identificar la intención del último mensaje del cliente (para dirgir el flujo al nodo adecuado).
    """
    
    if state.get("pedir_cita", False) == True: # Si pedir_cita en State está marcado, es porque el usuario está en proceso de reservar una cita.
        return "appointment"

    if state.get("pedir_estimacion_sesion", False) == True: # Si pedir_estimacion_sesion en State está marcado, es porque el usuario está en pedir una estimación de precio.
            return "price_estimate"
    
    last_message = state["messages"][-1]

    router_prompt = [
        SystemMessage(content=(
            "Eres el encargado de identificar la intención de un cliente de ArtClicks, una tienda de fotografía "
            "especializada en fotografías para galerías de arte (también ofrece vídeo y renderizado 3D).\n"
            "Clasifica ÚNICAMENTE el último mensaje del cliente en una de estas categorías:\n"
            "- QA: pregunta general sobre la tienda (horarios, ubicación, portfolio, precios generales, soportes de trabajo, etc.).\n"
            "- appointment: quiere pedir, cambiar o cancelar una cita para una sesión.\n"
            "- price_estimate: quiere una estimación de precio para un trabajo concreto.\n"
            "- unknown: no encaja claramente en ninguna de las anteriores (saludos, mensajes ambiguos, etc.)."
        )),
        last_message,
    ]

    result = llm_router.invoke(router_prompt)

    return result.intent

def route_info_call_appointment(state: State):
    """
    Decide el flujo del grafo tras info_call_appointment_node.
    """

    last_message = state["messages"][-1]
    
    if getattr(last_message, "tool_calls", None): # TODO 1 definir una tool que pueda ejecutar SQL y otra que use tavily (para conectarse a internet)
        return "tools_node_info_call_appointment"

    if state.get("pedir_cita") == True and state.get("name") != None and state.get("phone_number") != None and state.get("email") != None and state.get("date") != None:
        return "create_call_appointment_node"

    return END

def route_session_details(state: State):
    """
    Decide el flujo del grafo tras session_details_node.
    """

    last_message = state["messages"][-1]
    
    if getattr(last_message, "tool_calls", None):
        return "tools_node_session_details"

    if state.get("pedir_estimacion_sesion") == True and state.get("media") != None and state.get("number_artworks") != None and state.get("type_artworks") != None :
        return "chatbot_estimate_price_node"

    return END

# Creamos los nodos de las tools
tools_node_info_call_appointment = ToolNode([guardar_name, guardar_phone_number, guardar_email, guardar_date])
tools_node_session_details = ToolNode([guardar_media, guardar_number_artworks, guardar_type_artworks])

# ------------------------------------------------------
# Construimos el grafo del agente
# ------------------------------------------------------

builder = StateGraph(State) # Indicamos que la estructura State es la que usaremos de memoria entre nodos

# Añadimos los nodos
builder.add_node("chatbot_node", chatbot_node)

builder.add_node("chatbot_QandA_node", chatbot_QandA_node)

builder.add_node("get_info_call_appointment", get_info_call_appointment_node)
builder.add_node("tools_node_info_call_appointment", tools_node_info_call_appointment)

builder.add_node("create_call_appointment_node", create_call_appointment_node)

builder.add_node("chatbot_session_details_node", chatbot_session_details_node)
builder.add_node("tools_node_session_details", tools_node_session_details)

builder.add_node("chatbot_estimate_price_node", chatbot_estimate_price_node)


# DEFINIMOS LAS ARISTAS
# Enrutador inicial
builder.add_conditional_edges(
    START,
    route_entry,
    {
        "unknown": "chatbot_node",
        "QA": "chatbot_QandA_node",
        "appointment": "get_info_call_appointment",
        "price_estimate": "chatbot_session_details_node",
    }
)

# Flujo por defecto
builder.add_edge("chatbot_node", END)

# Flujo de QandA
builder.add_edge("chatbot_QandA_node", END)

# Flujo para pedir cita
builder.add_conditional_edges(
    "get_info_call_appointment",
    route_info_call_appointment,
    {
        "tools_node_info_call_appointment" : "tools_node_info_call_appointment",
        "create_call_appointment_node": "create_call_appointment_node",
        END: END
    }
)
builder.add_edge("tools_node_info_call_appointment", "get_info_call_appointment") # Después de ejecutar la tool vuelve a get_info_call_appointment
builder.add_edge("create_call_appointment_node", END)

# Flujo para pedir una estimación de sesión
builder.add_conditional_edges(
    "chatbot_session_details_node",
    route_session_details,
    {
        "tools_node_session_details" : "tools_node_session_details",
        "chatbot_estimate_price_node": "chatbot_estimate_price_node",
        END: END
    }
)
builder.add_edge("tools_node_session_details", "chatbot_session_details_node") # Después de ejecutar la tool vuelve a get_info_call_appointment
builder.add_edge("chatbot_estimate_price_node", END)


# Guarda la conversación a través de SQLiteSaver por si se cerrara el programa de forma repentina.
conexion_memory = sqlite3.connect("photography_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

# Compilamos el grafo
graph = builder.compile(checkpointer=memory)

# Hacemos el diagrama de la estructura del sistema
try:
    graph.get_graph().draw_mermaid_png(output_file_path='photography_graph.png')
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
    print("Bienvenido a ArtClicks, estamos especializados en fotografías para galerías de arte. ¿Qué puedo hacer por ti?. Escribe 'salir' o 'exit' para terminar.\n")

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