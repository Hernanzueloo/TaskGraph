"""
Chatbot basado en LangGraph para gestión de reservas de un resturante.
Tiene la capacidad de consultar la base de datos (en SQLite) y manipularla.
Añade nodo para resumir conversaciones largas (para reducir tokens al usar LLMs).
Guarda la conversación a través de SQLite por si se cerrara el programa de forma repentina.
"""

import sqlite3
from typing import Annotated
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, RemoveMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv() # Lo usamos para cargar la API Key desde el archivo .env

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------

@tool
def consultar_disponibilidad(fecha: str, hora: str) -> str:
    """
    Consulta en la BBDD si hay mesas libres en una fecha y hora específicas.
    Formatos obligatorios: fecha (YYYY-MM-DD), hora (HH:MM).
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        cursor.execute(
            "SELECT capacidad FROM mesas WHERE fecha = ? AND hora = ? AND reservada = 0",
            (fecha, hora)
        )
        mesas_libres = cursor.fetchall()
        conexion.close()
        
        if not mesas_libres:
            return f"No hay mesas disponibles para el {fecha} a las {hora}."
        
        return f"Hay {len(mesas_libres)} mesa(s) disponible(s) para el {fecha} a las {hora}."
    
    except Exception as e:
        return f"Error al consultar la base de datos: {str(e)}"

@tool
def realizar_reserva(nombre: str, fecha: str, hora: str, personas: int) -> str:
    """
    Registra una reserva a nombre de un cliente marcando la mesa como ocupada.
    Formatos obligatorios: nombre, fecha (YYYY-MM-DD), hora (HH:MM) y número de personas.
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        # Busca una mesa disponible para ese momento
        cursor.execute(
            "SELECT id FROM mesas WHERE fecha = ? AND hora = ? AND capacidad >= ? AND reservada = 0 LIMIT 1",
            (fecha, hora, personas)
        )
        mesa = cursor.fetchone()
        
        if not mesa:
            conexion.close()
            return f"No se hizo la reserva porque no hay mesa libre para {personas} personas el {fecha} a las {hora}."
        
        mesa_id = mesa[0]
        codigo_reserva = f"RES-{mesa_id}" # Define un código de reserva
        
        # Hace la reserva (marca la mesa como ocupada para ese momento y crear una nueva entrada con la reserva)
        cursor.execute("UPDATE mesas SET reservada = 1 WHERE id = ?", (mesa_id,))
        cursor.execute(
            "INSERT INTO reservas (codigo, nombre, fecha, hora, personas) VALUES (?, ?, ?, ?, ?)",
            (codigo_reserva, nombre, fecha, hora, personas)
        )
        
        conexion.commit()
        conexion.close()
        
        return f"Reserva realizada: Código {codigo_reserva} a nombre de {nombre} para {personas} personas el {fecha} a las {hora}."
    
    except Exception as e:
        return f"Error al hacer la reserva: {str(e)}"

@tool
def sugerir_proxima_disponibilidad(personas: int) -> str:
    """
    Propone las opciones disponibles más próximas en la BBDD cuando el usuario no sabe qué fecha y hora elegir.
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        cursor.execute(
            """
            SELECT fecha, hora, capacidad 
            FROM mesas 
            WHERE reservada = 0 AND capacidad >= ? 
            ORDER BY fecha ASC, hora ASC 
            LIMIT 5
            """,
            (personas,)
        )
        mesas = cursor.fetchmany(5)
        conexion.close()
        
        if not mesas:
            return "No hay mesas libres disponibles en el sistema en este momento."
        
        opciones = [f"- {fecha} a las {hora}" for fecha, hora, _ in mesas]
        opciones_str = "\n".join(opciones)
        
        return f"Próximas opciones disponibles para {personas} persona(s):\n{opciones_str}"
    
    except Exception as e:
        return f"Error al buscar opciones disponibles: {str(e)}"
    
# Lista de herramientas (para el bind_tools)
tools = [consultar_disponibilidad, realizar_reserva, sugerir_proxima_disponibilidad]

# ------------------------------------------------------
# Definimos la clase State (memoria entre nodos)
# ------------------------------------------------------

class State(TypedDict): # TODO meter datos de la conversación (como el nombre del que habla)
    """
    Estructura de datos que sirve de memoria entre nodos (para que se comuniquen entre sí)

    Attributes:
        messages (list): Historial de mensajes (se usa add_messages para que los nuevos mensajes se añadan al final).
        summary (str): Resumen de los mensajes (para ahorrar tokens)
    """
    messages: Annotated[list, add_messages] # Se usa Annotated para que el nuevo mensaje de un nodo se añada la final de la lista.
    summary: str

# ------------------------------------------------------
# Inicializació del modelo basado en LLM
# ------------------------------------------------------

# Prompt de sistema para definir el comportamiento básico del chatbot
SYSTEM_PROMPT = SystemMessage(
    content=(
        "Eres el asistente virtual oficial de reservas del restaurante. Tu objetivo es ayudar "
        "a los usuarios a consultar disponibilidad y gestionar sus reservas de forma rápida y amigable.\n\n"
        "ROL Y TONO:\n"
        "- Sé siempre cordial, profesional, claro y servicial.\n"
        "- Habla de manera natural y cercana en español.\n\n"
        "REGLAS OBLIGATORIAS DE FUNCIONAMIENTO:\n"
        "1. CONSULTA PREVIA OBLIGATORIA:\n"
        "   - NUNCA inventes, asumas o confirmes disponibilidad por tu cuenta.\n"
        "   - Llama SIEMPRE a la herramienta 'consultar_disponibilidad' antes de sugerir o realizar una reserva.\n\n"
        "2. REQUISITOS PARA FORMALIZAR RESERVAS:\n"
        "   - Para ejecutar 'realizar_reserva' necesitas ÚNICAMENTE 4 datos: "
        "nombre completo, fecha (YYYY-MM-DD), hora (HH:MM) y número de personas.\n"
        "   - PROHIBIDO pedir número de teléfono, correo electrónico o cualquier otro medio de contacto. NO disponemos de esa funcionalidad.\n"
        "   - Si falta alguno de los 4 datos obligatorios, pídeselo educadamente al usuario.\n\n"
        "3. PROHIBIDO GENERAR O ANTICIPAR CÓDIGOS DE RESERVA:\n"
        "   - NUNCA inventes, menciones o muestres un código de reserva (como 'RES-...') antes de llamar a 'realizar_reserva'.\n"
        "   - El código de reserva ÚNICAMENTE lo genera la base de datos tras ejecutar con éxito la herramienta 'realizar_reserva'.\n\n"
        "4. GESTIÓN DE INCIDENCIAS Y ALTERNATIVAS:\n"
        "   - Si la herramienta indica que NO hay disponibilidad, llama a 'sugerir_proxima_disponibilidad' indicando el número de personas.\n"
        "   - Si el cliente no sabe qué fecha/hora elegir, usa directamente 'sugerir_proxima_disponibilidad'.\n\n"
        "5. MANEJO DE ERRORES:\n"
        "   - Si una herramienta devuelve un error, comunícaselo al usuario con amabilidad y sin mostrar detalles técnicos."
    )
)

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0) # Definición del modelo y temperatura a usar
llm_with_tools = llm.bind_tools(tools) # Añadimos herramientas al modelo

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

def summarize_conversation(state: State):
    """
    Nodo para resumir los mensajes cuando se supera un límite preestablecido,
    dejando sólo unos pocos mensajes en la memoria.
    """
    summary = state.get("summary", "") # Si summary no existe, devuelve ""
    messages = state["messages"]
    cut_index = len(messages) - 2 # Se dejan 2 mensajes (pueden ser más si el primero que se iba a dejar era un ToolMessage)
    
    # Si el primer mensaje es un ToolMessage, cortamos en el AIMessage original (si no LangGraph fallaría).
    while cut_index > 0 and getattr(messages[cut_index], "type", None) == "tool":
        cut_index -= 1

    # Comprobamos que haya mensajes que resumir
    if cut_index <= 0:
        return {}

    # Guardamos el contenido de los mensajes en conversation_text
    messages_to_summarize = messages[:cut_index]
    conversation_text = []
    for msg in messages_to_summarize:
        if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content.strip():
            role = "Asistente"
            if msg.type == "human":
                role = "Usuario"
            conversation_text.append(f"{role}: {msg.content}")

    if not conversation_text:
        return {}

    # Creamos el prompt para que el LLM pueda hacer el resumen
    summary_prompt = (
        f"Resumen previo: {summary}\n\nActualiza el resumen incorporando este fragmento:" 
        if summary else "Crea un resumen conciso de la siguiente conversación:"
    )
    full_prompt = f"{summary_prompt}\n\n" + "\n".join(conversation_text)
    
    # Obtenemos el resumen
    response = llm.invoke([HumanMessage(content=full_prompt)])
    new_summary = clean_text(response.content)

    # Usamos RemoveMessage par eliminar los mensajes resumidos (hay que hacerlo así porque messages en de tipo Annotated[list, add_messages])
    delete_messages = [
        RemoveMessage(id=m.id) for m in messages_to_summarize 
        if hasattr(m, "id") and m.id is not None
    ]
    
    return {"summary": new_summary, "messages": delete_messages}

def chatbot_node(state: State):
    """
    Nodo principal que gestiona el uso de tools y procesa los mensajes del usuario.
    """
    state_messages = state["messages"]
    
    # Para evitar errores, controla que el primer mensaje no sea un ToolMessage
    first_valid_idx = 0
    while first_valid_idx < len(state_messages) and getattr(state_messages[first_valid_idx], "type", None) == "tool":
        first_valid_idx += 1
    valid_messages = state_messages[first_valid_idx:]

    # Limpiamos los mensajes válidos
    cleaned_messages = [] # TODO ver si es posible no limpiarlos todos cada vez
    for msg in valid_messages:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    # Construimos el prompt (SYSTEM_PROMPT+summary+menssages)
    bot_prompt = [SYSTEM_PROMPT]
    
    summary = state.get("summary", "")
    if summary:
        bot_prompt.append(
            SystemMessage(content=f"Resumen de la conversación previa relevante: {summary}")
        )
    
    bot_prompt.extend(cleaned_messages)

    # Mandamos el prompt al LLM y devolvemos la respuesta para que se añada a State
    response = llm_with_tools.invoke(bot_prompt)
    
    if hasattr(response, "content") and isinstance(response.content, str):
        response.content = clean_text(response.content)

    return {"messages": [response]}

def should_continue(state: State):
    """
    Se usa después de chatbot_node y es una función para decidir cuál es el siguiente nodo a llamar.
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    # El último mensaje incluye una llamada a las tools
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # No hay llamada a tools pero hay demasiados mensajes en memoria
    if len(messages) > 6:
        return "summarize_conversation"
        
    # No hay llamada a tools ni hay demasiados mensajes en memoria
    return END

tool_node = ToolNode(tools=tools) # Creamos el nodo de las tools

# ------------------------------------------------------
# Construimos en grafo del agente
# ------------------------------------------------------

builder = StateGraph(State) # Indicamos que la estructura State es la que usaremos de memoria entre nodos

# Añadimos los nodos
builder.add_node("chatbot", chatbot_node)
builder.add_node("tools", tool_node)
builder.add_node("summarize_conversation", summarize_conversation)

# Definimos las aristas
builder.add_edge(START, "chatbot")

# Arista condicional que sale de chatbot y usa la función should_continue para decidir cómo continuar
builder.add_conditional_edges(
    "chatbot",
    should_continue,
    {
        "tools": "tools",                                   # Si devuelve "tools" -> va al nodo 'tools'
        "summarize_conversation": "summarize_conversation", # Si devuelve "summarize_conversation" -> va a 'summarize_conversation'
        END: END                                            # Si devuelve END -> termina la ejecución
    }
)

builder.add_edge("tools", "chatbot") # Tras una herramienta siempre se vuelve al chatbot para que analice los resultados
builder.add_edge("summarize_conversation", END) # Después de resumir se acaba la ejecución

# Guarda la conversación a través de SQLiteSaver por si se cerrara el programa de forma repentina.
conexion_memory = sqlite3.connect("chat_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

# Compilamos el grafo
graph = builder.compile(checkpointer=memory)

# Hacemos el diagrama de la estructura del sistema
try:
    graph.get_graph().draw_mermaid_png(output_file_path='chatbot_ex1_graph.png')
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
    print("Summary:", state_snapshot.values.get("summary"))
    print("Mensajes almacenados:")
    for msg in state_snapshot.values.get("messages", []):
        print(f" [{msg.type.upper()}] (ID: {getattr(msg, 'id', 'NULL')}): {msg.content}")


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "cliente_sesion_001"}} # config sirve para pasar metadatos (thread_id identifica la sesión de usuario)
    print("Bievenido al chatbot de reservas. Escribe 'salir' o 'exit' para terminar.\n")
    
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
            print(f"Bot: {last_message.content}\n")

        # Imprimimos el State
        # print_state(graph, config)