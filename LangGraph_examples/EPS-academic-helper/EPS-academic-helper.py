"""
Se busca crear un chatbot con una estructura y propósito igual a la del definido en EPS-academic-helper de Taskyto.
En este caso se usa LangGraph directamente para comparar con el bot equivalente de TaskGraph/examples/EPS_academic_helper.
"""

import sqlite3
from typing import Annotated, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv() # Para leer la API Key del .env

# ESTADO

class State(TypedDict):
    messages: Annotated[list, add_messages] # add_messages añade los mensajes nuevos al final

# MODELO

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

llm_chatbot = llm
llm_QandA = llm

# ROUTER DE INTENCIÓN

class tiposIntencion(BaseModel):
    """Salida estructurada del router de intención."""
    intent: Literal["QA", "unknown"] = Field(
        description=(
            "Categoría de la intención del usuario: "
            "'QA' si hace una pregunta sobre la EPS o sus trámites académicos (grados, másteres, doctorado, normativa o plazos de los TFM, etc.). "
            "'unknown' si no encaja claramente en la anterior (saludos, mensajes ambiguos...)."
        )
    )

llm_router = llm.with_structured_output(tiposIntencion)

# RAG (FAQs de chatbot_QandA_node)

FAQs = [
    "Pregunta: ¿Qué estudios de grado se imparten en la EPS?\nRespuesta: La EPS imparte los siguientes grados: Grado en Ingeniería Biomédica, Grado en Ciencia e Ingeniería de Datos, Grado en Ingeniería Informática (EURO-INF), Grado en Ingeniería de Tecnologías y Servicios de Telecomunicación (EUR-ACE) y Doble Grado en Ingeniería Informática y Matemáticas. Tienes más información aquí: https://www.uam.es/EPS/Home.htm?language=es",
    "Pregunta: ¿Qué másteres se imparten en la EPS?\nRespuesta: La EPS imparte los siguientes másteres: Máster Universitario en Deep Learning for Audio and Video Signal Processing, Máster Universitario en Ingeniería Informática, Máster Universitario en Ingeniería de Telecomunicación (EUR-ACE), Máster Universitario en Image Processing and Computer Vision, Máster Universitario en Sistemas Interactivos Inteligentes, Máster Universitario en Bioinformática y Biología Computacional (Facultad de Medicina). Tienes más información aquí: https://www.uam.es/EPS/Home.htm?language=es",
    "Pregunta: ¿Dónde está la normativa de trabajos de fin de máster (TFM)?\nRespuesta: Aquí la tienes: https://www.uam.es/EPS/documento/1242700679175/Normativa_TFMs_EPS.pdf?blobheader=application/pdf",
    "Pregunta: ¿Cuál es el calendario de plazos para el TFM en el año 2024/25?\nRespuesta: Aquí está: https://www.uam.es/EPS/documento/1446848909624/tfms---plazos-para-tramitar-2024-25.pdf?blobheader=application/pdf",
    "Pregunta: ¿Hay programa de doctorado en la EPS?\nRespuesta: Sí, hay un programa de doctorado, tienes más información aquí: https://www.uam.es/EPS/DoctoradoIIT2011/1242675218285.htm?language=es&nodepath=Doctorado%20Ing.%20Inform%C3%A1tica%20y%20Telecomunicaci%C3%B3n%20RD2011%20(Escuela%20de%20Doctorado%20de%20la%20UAM)",
]

# Embeddings de las FAQs
embeddings_model = FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
vector_store_FAQs = InMemoryVectorStore(embeddings_model)
vector_store_FAQs.add_texts(FAQs)

def get_FAQs_parecidas(query: str, numero_FAQs: int = 3) -> list[str]:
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
        "Eres un chatbot que ayuda a estudiantes y profesores de la Escuela Politécnica Superior (EPS) de la Universidad Autónoma de Madrid (UAM) en obtener información sobre trámites académicos. Respondes siempre en Español.\n"
        "Tu mensaje de bienvenida es: ¡Hola! Soy un asistente que te proporcionará información sobre trámites de la EPS de la UAM. ¿Qué necesitas saber?\n"
        "Si no sabes que responder di: Perdona, pero no te he entendido, ¿puedes repetirlo?"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_chatbot.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_GENERAL"

    return {"messages": [response]}

def chatbot_QandA_node(state: State):
    """
    Nodo encargado de responder a las preguntas del usuario.
    Se usa RAG para que tenga una base de FAQs sobre la que basar sus respuestas.
    """
    cleaned_messages = []
    for msg in state["messages"]:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            msg.content = clean_text(msg.content)
        cleaned_messages.append(msg)

    last_message = state["messages"][-1]

    # Obtenemos las FAQs parecidas a la pregunta del usuario
    FAQs_parecidas = get_FAQs_parecidas(last_message.content)
    FAQs_parecidas_str = "\n\n".join(FAQs_parecidas)

    bot_prompt = [SystemMessage(content=(
        "Eres el encargado de responder a las preguntas del usuario basándote ÚNICAMENTE en las FAQs recuperadas.\n"
        "NUNCA te inventes una respuesta. Si no la puedes responder con la información que tienes, di que no tienes esa información.\n"
        "Incluye los enlaces de las FAQs en tu respuesta. Responde siempre en español.\n"
        "Estas son las FAQs recuperadas por ser las más relevantes para la pregunta del usuario:\n\n"
        f"{FAQs_parecidas_str}"
        )
    )]
    bot_prompt.extend(cleaned_messages)

    response = llm_QandA.invoke(bot_prompt)
    response.content = clean_text(response.content)
    response.response_metadata["bot_name"] = "BOT_QA"

    return {"messages": [response]}

def route_entry(state: State):
    """
    Router basado en LLM para identificar la intención del último mensaje del usuario (para dirgir el flujo al nodo adecuado).
    """
    last_message = state["messages"][-1]

    router_prompt = [
        SystemMessage(content=(
            "Eres el encargado de identificar la intención del mensaje de un usuario que manda al asistente de la Escuela Politécnica Superior (EPS) de la Universidad Autónoma de Madrid (UAM).\n"
            "Clasifica ÚNICAMENTE el último mensaje del usuario en una de estas categorías:\n"
            "- QA: pregunta sobre la EPS o sus trámites académicos (grados, másteres, doctorado, normativa o plazos de los TFM, etc.).\n"
            "- unknown: no encaja claramente en la anterior (saludos, mensajes ambiguos, etc.)."
        )),
        last_message,
    ]

    result = llm_router.invoke(router_prompt)

    return result.intent

# GRAFO

builder = StateGraph(State)

# Nodos
builder.add_node("chatbot_node", chatbot_node)

builder.add_node("chatbot_QandA_node", chatbot_QandA_node)


# Aristas
# Enrutador inicial
builder.add_conditional_edges(
    START,
    route_entry,
    {
        "unknown": "chatbot_node",
        "QA": "chatbot_QandA_node",
    }
)

# Flujo por defecto
builder.add_edge("chatbot_node", END)

# Flujo de QandA
builder.add_edge("chatbot_QandA_node", END)


# Se persiste la conversación en SQLite
conexion_memory = sqlite3.connect("EPS-academic-helper_memory.sqlite", check_same_thread=False)
memory = SqliteSaver(conexion_memory)

graph = builder.compile(checkpointer=memory)

# Imagen del grafo
try:
    graph.get_graph().draw_mermaid_png(output_file_path='EPS-academic-helper_graph.png')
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
    print("¡Hola! Soy un asistente que te proporcionará información sobre trámites de la EPS de la UAM (https://www.uam.es/EPS/Home.htm?language=es). ¿Qué necesitas saber? Escribe 'salir' o 'exit' para terminar.\n")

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
