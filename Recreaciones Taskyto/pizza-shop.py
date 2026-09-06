"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en pizza-shop de Taskyto.
En este casa se usa LangGraph con la intención de adaptarlo posteriormente a la Libreria personalizada.
"""

import sqlite3
from typing import Annotated
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import SystemMessage, ToolMessage, AIMessage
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
        order (bool): Vale True si y sólo si el cliente está haciendo un pedido.
        pizza_size (str): Indica el tamaño de la pizza del pedido que se está haciendo. Las opciones son small, medium, big o huge.
        topping (str): Topping añadido a la pizza del pedido que se está haciendo (UNO por pizza). Las opciones son queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.
        drink (str): Bebida del pedido que se está haciendo. Las opciones son Coca Cola, Sprite o agua.
    """
    messages: Annotated[list, add_messages] # Se usa Annotated para que el nuevo mensaje de un nodo se añada la final de la lista.
    order: bool
    pizza_size: str
    topping: str
    drink: str

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
# Para modificar State desde una @tool se usa Command con update.

@tool
def iniciar_pedido(tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Marca en el estado que el cliente quiere hacer un pedido de pizza.
    Llama a esta herramienta en cuanto el cliente exprese que quiere pedir una pizza.
    """
    return Command(update={
        "order": True,
        "messages": [ToolMessage(content="Pedido iniciado.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_pizza_size(pizza_size: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el tamaño de la pizza que quiere el cliente para poder completar el pedido.
    Los tamaños válidos son: small, medium, big o huge.
    """
    if pizza_size not in ("small", "medium", "big", "huge"):
        return f"{pizza_size} no es un tamaño válido. Los tamaños posibles son: small, medium, big o huge."

    return Command(update={
        "pizza_size": pizza_size,
        "messages": [ToolMessage(content=f"Se ha guardado que la pizza debe tener el tamaño {pizza_size}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_topping(topping: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda el topping (ingrediente) que quiere el cliente en su pizza. Solo se admite UNO por pizza.
    Los toppings válidos son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.
    """
    toppings_validos = ("queso", "champiñones", "pimiento", "jamón", "bacon", "pepperoni", "aceitunas", "maíz", "pollo")
    if topping not in toppings_validos:
        return f"{topping} no es un topping válido. Los toppings posibles son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo"

    return Command(update={
        "topping": topping,
        "messages": [ToolMessage(content=f"Se ha guardado que la pizza debe llevar {topping}.", tool_call_id=tool_call_id)]
    })

@tool
def guardar_drink(drink: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """
    Guarda la bebida que quiere pedir el cliente.
    Las bebidas válidas son: Coca Cola, Sprite o agua.
    """
    drinks_validas = ("Coca Cola", "Sprite", "agua")
    if drink not in drinks_validas:
        return f"{drink} no es una bebida válida. Las bebidas posibles son: {', '.join(drinks_validas)}."

    return Command(update={
        "drink": drink,
        "messages": [ToolMessage(content=f"Se ha guardado que la bebida es {drink}.", tool_call_id=tool_call_id)]
    })

# ------------------------------------------------------
# Inicialización del modelo basado en LLM
# ------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0) # Definición del modelo y temperatura a usar

# Añadimos las herramientas a cada modelo.
# parallel_tool_calls=False sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError).
llm_chatbot = llm.bind_tools([iniciar_pedido], parallel_tool_calls=False)
llm_pizza_size = llm.bind_tools([guardar_pizza_size], parallel_tool_calls=False)
llm_topping = llm.bind_tools([guardar_topping], parallel_tool_calls=False)
llm_drink = llm.bind_tools([guardar_drink], parallel_tool_calls=False)

# ------------------------------------------------------
# Definimos los nodos
# ------------------------------------------------------
#TODO pensar si quiero añadir summary o dejarlo así al ser sólo una recreación del pizza-shop.py de Taskyto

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
    Nodo principal: responde a las preguntas del cliente y detecta si quiere hacer un pedido.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres un chatbot de una pizzería y tu función es ayudar a los clientes a pedir pizzas y resolver dudas.\n"
        "Si preguntan por las horas de apertura, responde que está abierta todos los días de 13:00 a 23:30.\n"
        "Si te saludan, da la bienvenida a la pizzería, indica que eres el dueño y pregunta en qué puedes ayudar.\n\n"
        "En cuanto el cliente exprese que quiere hacer un pedido (por ejemplo 'quiero pedir una pizza'), llama a la herramienta 'iniciar_pedido'."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_chatbot.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_PRINCIPAL"

    return {"messages": [response]}

def chatbot_pizza_size_node(state: State):
    """
    Nodo encargado de identificar el tamaño de pizza que quiere el cliente y guardarlo en el State.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de averiguar el tamaño de pizza que quiere un cliente que ya ha decidido hacer un pedido.\n"
        "Los tamaños válidos son: small, medium, big o huge.\n"
        "Si en la conversación el cliente ya ha mencionado el tamaño (aunque lo diga con otras palabras, como 'pequeña',"
        "'mediana', 'grande' o 'familiar'), llama a la herramienta 'guardar_pizza_size' con el tamaño correspondiente en inglés.\n"
        "Si todavía no lo ha dicho, pregúntale amablemente qué tamaño de pizza quiere."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_pizza_size.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_SIZE"

    return {"messages": [response]}

def chatbot_topping_node(state: State):
    """
    Nodo encargado de identificar el topping de la pizza que quiere el cliente y guardarlo en el State.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de averiguar el topping (ingrediente) que quiere el cliente en su pizza. Sólo se admite UNO por pizza.\n"
        "Los toppings válidos son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.\n"
        "Si en la conversación el cliente ya ha mencionado el topping (aunque lo diga con sinónimos o de forma distinta, como 'setas' para champiñones)"
        ", llama UNA SOLA VEZ a la herramienta 'guardar_topping' con el topping correspondiente.\n"
        "Si el cliente menciona más de un topping a la vez, NO llames a ninguna herramienta: explícale que solo se admite un topping por pizza y pídele que elija uno.\n"
        "Si todavía no ha elegido ninguno, pregúntale amablemente que qué topping quiere."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_topping.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_TOPPING"

    return {"messages": [response]}

def chatbot_drink_node(state: State):
    """
    Nodo encargado de identificar la bebida que quiere el cliente y guardarla en el State.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    bot_prompt = [SystemMessage(
    content=(
        "Eres el encargado de averiguar la bebida que quiere el cliente para acompañar su pedido.\n"
        "Las bebidas válidas son: Coca Cola, Sprite o agua.\n"
        "Si en la conversación el cliente ya ha mencionado la bebida, llama a la herramienta 'guardar_drink' con la "
        "bebida correspondiente.\n"
        "Si todavía no lo ha dicho, pregúntale amablemente qué bebida quiere."
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_drink.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_DRINK"

    return {"messages": [response]}

def place_order_node(state: State):
    """
    Nodo encargado de realizar el pedido y se resetear el State (por si el cliente quiere hacer un nuevo pedido).
    """
    pedido = AIMessage(
            content=(
                f"[PEDIDO] Pizza de tamaño '{state.get('pizza_size')}' con topping '{state.get('topping')}' "
                f"y bebida '{state.get('drink')}'."
            )
        )

    return {"order": False, "pizza_size": None, "topping": None, "drink": None, "messages": pedido}

def route_entry(state: State):
    """
    Decide a donde va el mensaje del usuario.
    """
    if not state.get("order"):
        #print("chatbot")
        return "chatbot"
    
    if not state.get("pizza_size"):
        #print("chatbot_pizza_size")
        return "chatbot_pizza_size"
    
    if not state.get("topping"):
        #print("chatbot_topping")
        return "chatbot_topping"
    
    if not state.get("drink"):
        #print("chatbot_drink")
        return "chatbot_drink"

    #print("place_order")
    return "place_order"

def route_chatbot(state: State):
    """
    Decide el flujo del grafo tras chatbot_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_chatbot"

    if state.get("order"):
        return "chatbot_pizza_size"

    return END

def route_pizza_size(state: State):
    """
    Decide el flujo del grafo tras chatbot_pizza_size_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_pizza_size"

    if not state.get("pizza_size"):
        return END

    return "chatbot_topping"

def route_topping(state: State):
    """
    Decide el flujo del grafo tras chatbot_topping_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_topping"

    if not state.get("topping"):
        return END

    return "chatbot_drink"

def route_drink(state: State):
    """
        Decide el flujo del grafo tras chatbot_drink_node.
    """
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools_drink"

    if not state.get("drink"):
        return END

    return "place_order"

# Creamos los nodos de las tools
tools_node_chatbot = ToolNode([iniciar_pedido])
tools_node_pizza_size = ToolNode([guardar_pizza_size])
tools_node_topping = ToolNode([guardar_topping])
tools_node_drink = ToolNode([guardar_drink])

# ------------------------------------------------------
# Construimos el grafo del agente
# ------------------------------------------------------

builder = StateGraph(State) # Indicamos que la estructura State es la que usaremos de memoria entre nodos

# Añadimos los nodos
builder.add_node("chatbot", chatbot_node)
builder.add_node("tools_chatbot", tools_node_chatbot)

builder.add_node("chatbot_pizza_size", chatbot_pizza_size_node)
builder.add_node("tools_pizza_size", tools_node_pizza_size)

builder.add_node("chatbot_topping", chatbot_topping_node)
builder.add_node("tools_topping", tools_node_topping)

builder.add_node("chatbot_drink", chatbot_drink_node)
builder.add_node("tools_drink", tools_node_drink)

builder.add_node("place_order", place_order_node)

# Definimos las aristas
builder.add_conditional_edges(
    START,
    route_entry,
    {
        "chatbot": "chatbot",
        "chatbot_pizza_size": "chatbot_pizza_size",
        "chatbot_topping": "chatbot_topping",
        "chatbot_drink": "chatbot_drink",
        "place_order": "place_order"
    }
)

builder.add_conditional_edges(
    "chatbot",
    route_chatbot,
    {
        "tools_chatbot": "tools_chatbot",
        "chatbot_pizza_size": "chatbot_pizza_size",
        END: END
    }
)
builder.add_edge("tools_chatbot", "chatbot") # Después de ejecutar la tool vuelve a chatbot

builder.add_conditional_edges(
    "chatbot_pizza_size",
    route_pizza_size,
    {
        "tools_pizza_size": "tools_pizza_size",
        "chatbot_topping": "chatbot_topping",
        END: END
    }
)
builder.add_edge("tools_pizza_size", "chatbot_pizza_size") # Después de ejecutar la tool vuelve a chatbot_pizza_size

builder.add_conditional_edges(
    "chatbot_topping",
    route_topping,
    {
        "tools_topping": "tools_topping",
        "chatbot_drink": "chatbot_drink",
        END: END
    }
)
builder.add_edge("tools_topping", "chatbot_topping") # Después de ejecutar la tool vuelve a chatbot_topping

builder.add_conditional_edges(
    "chatbot_drink",
    route_drink,
    {
        "tools_drink": "tools_drink",
        "place_order": "place_order",
        END: END
    }
)
builder.add_edge("tools_drink", "chatbot_drink") # Después de ejecutar la tool vuelve a chatbot_drink

builder.add_edge("place_order", END)

# Guarda la conversación a través de SQLiteSaver por si se cerrara el programa de forma repentina.
conexion_memory = sqlite3.connect("pizza_shop_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

# Compilamos el grafo
graph = builder.compile(checkpointer=memory)

# Hacemos el diagrama de la estructura del sistema 
try:
    graph.get_graph().draw_mermaid_png(output_file_path='pizza-shop_graph.png')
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
    print("Bienvenido a la pizzería. Escribe 'salir' o 'exit' para terminar.\n")
    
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