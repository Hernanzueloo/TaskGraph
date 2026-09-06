"""
En este archivo se define la clase GraphState que sirve de memoria entre nodos, el nodo principal basado en un LLM con herramientas,
un nodo para resumir la cantidad de mensajes, el nodo enrutador para saber haci donde dirigir el flujo de ejecución y la clase
pública TaskBot que representa al grafo compilado de LangGraph.
"""

from __future__ import annotations

import sqlite3
from typing import Annotated, Any, List, Optional
from typing_extensions import TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, RemoveMessage, SystemMessage
from langgraph.graph.message import add_messages


# ------------------------------------------------------
# Definición de los métodos y clases auxiliares
# ------------------------------------------------------

def _clean_text(text):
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


class GraphState(TypedDict):
    """
    Estructura de datos que sirve de memoria entre nodos (para que se comuniquen entre sí)
    
        Attributes:
            messages (list): Historial de mensajes (se usa add_messages para que los nuevos mensajes se añadan al final).
            summary (str): Resumen de los mensajes (para ahorrar tokens)
    """
    messages: Annotated[list, add_messages]
    summary: str


def make_chatbot_node(llm_with_tools: BaseChatModel, system_prompt: SystemMessage):
    """
    Siguiendo el patrón factory, esta función crea el nodo principal que gestiona el uso de tools y procesa los mensajes del usuario.
    """

    def node(state: GraphState):
        raw_messages = state["messages"]

        # Para evitar errores, controla que el primer mensaje no sea un ToolMessage
        idx = 0
        while idx < len(raw_messages) and getattr(raw_messages[idx], "type", None) == "tool":
            idx += 1
        valid_messages = raw_messages[idx:]

        # Limpiamos los mensajes válidos
        for msg in valid_messages:
            if hasattr(msg, "content") and isinstance(msg.content, str):
                msg.content = _clean_text(msg.content)

        # Construimos el prompt (SYSTEM_PROMPT+summary+messages)
        messages: List[BaseMessage] = [system_prompt]
        
        summary = state.get("summary", "")
        if summary:
            messages.append(SystemMessage(content=f"Resumen de la conversación previa relevante: {summary}"))
        messages.extend(valid_messages)

        # Mandamos el prompt al LLM y devolvemos la respuesta para que se añada a State
        response = llm_with_tools.invoke(messages)

        if hasattr(response, "content") and isinstance(response.content, str):
            response.content = _clean_text(response.content)
            
        return {"messages": [response]}

    return node


def make_summarizer_node(llm: BaseChatModel, keep_last: int):
    """
    Siguiendo el patrón factory, esta función crea el nodo para resumir los mensajes cuando se supera un límite preestablecido,
    dejando sólo unos pocos mensajes en la memoria.
    """

    def node(state: GraphState):
        summary = state.get("summary", "") # Si summary no existe, devuelve ""
        messages = state["messages"]
        cut_index = len(messages) - keep_last # Se dejan $keep_last mensajes (pueden ser más si el primero que se iba a dejar era un ToolMessage)
        
        # Si el primer mensaje es un ToolMessage, cortamos en el AIMessage original (si no LangGraph fallaría).
        while cut_index > 0 and getattr(messages[cut_index], "type", None) == "tool":
            cut_index -= 1

        # Comprobamos que haya mensajes que resumir
        if cut_index <= 0:
            return {}

        # Guardamos el contenido de los mensajes en conversation_text
        to_summarize = messages[:cut_index]
        text_lines = []
        for msg in to_summarize:
            if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content.strip():
                role = "Asistente"
                if msg.type == "human":
                    role = "Usuario"
                text_lines.append(f"{role}: {msg.content}")

        if not text_lines:
            return {}

        # Creamos el prompt para que el LLM pueda hacer el resumen
        prefix = (
            f"Resumen previo: {summary}\n\nActualiza el resumen incorporando este fragmento:"
            if summary
            else "Crea un resumen conciso de la siguiente conversación:"
        )
        full_prompt = f"{prefix}\n\n" + "\n".join(text_lines)

        # Obtenemos el resumen
        response = llm.invoke([HumanMessage(content=full_prompt)])
        new_summary = _clean_text(response.content)

        # Usamos RemoveMessage par eliminar los mensajes resumidos (hay que hacerlo así porque messages en de tipo Annotated[list, add_messages])
        delete_messages = [
            RemoveMessage(id=m.id) for m in to_summarize if getattr(m, "id", None) is not None
        ]
        return {"summary": new_summary, "messages": delete_messages}

    return node


def make_router(tools_enabled: bool, summarize_enabled: bool, threshold: int):
    """
    Siguiendo el patrón factory, esta función crea la función para decidir cuál es el siguiente nodo a llamar.
    """

    def router(state: GraphState):
        last = state["messages"][-1]
        
        # Si el último mensaje incluye una llamada a las tools
        if tools_enabled and getattr(last, "tool_calls", None):
            return "tools"
            
        # Si no hay llamada a tools pero hay demasiados mensajes en memoria
        if summarize_enabled and len(state["messages"]) > threshold:
            return "summarize"
            
        # Si no hay llamada a tools ni hay demasiados mensajes en memoria
        return "END"

    return router


# ------------------------------------------------------
# Definición de la clase pública TaskBot
# ------------------------------------------------------

class TaskBot:
    """
    Clase que representa un grafo de LangGraph ya compilado.
    Se instancia a través de TaskBotBuilder con el método build.
    Se interactua con el chatbot a través del método chat.
    """

    def __init__(self, graph: Any, connection: Optional[sqlite3.Connection] = None):
        """
        Inicialización del chatbot.
        
        Args:
            graph: El StateGraph compilado de LangGraph.
            connection: Conexión de SQLite para la persistencia de conversaciones (opcional).
        """
        self._graph = graph
        self._connection = connection

    def chat(
        self,
        message: Optional[str] = None,
        thread_id: str = "default",
        console: bool = False,
        welcome_message: str = "Chatbot conectado.\n",
        exit_words: Optional[List[str]] = ["salir", "exit"], #TODO decidir si quiero dejar estas palabras de salida por defecto
    ) -> Optional[str]:
        """
        Función para interactuar con el chatbot. 2 modos:
        -Mensaje puntual (console=False y message!=None): llama a la función _invoke, se usa si sólo se quiere la respuesta a un único mensaje.
        -Modo consola (console=True o message=None): llama a la función _run_console, se usa para tener una conversación hasta que se introduzca una de las exit_words.
        """
        if console or message is None:
            self._run_console(
                thread_id=thread_id,
                welcome_message=welcome_message,
                exit_words=exit_words,
            )
            return None
        return self._invoke(message, thread_id)

    def history(self, thread_id: str = "default") -> List[BaseMessage]:
        """
        Devuelve los mensaje almacenados de la sesión.
        
        Args:
            thread_id: Identificador de la sesión del usuario.
        """
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        return snapshot.values.get("messages", [])

    def summary(self, thread_id: str = "default") -> str:
        """
        Devuelve el resumen almacenado de la sesión.
        
        Args:
            thread_id: Identificador de la sesión del usuario.
        """
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        return snapshot.values.get("summary", "")

    def draw(self, output_path: str = "chatbot_graph.png") -> None:
        """
        Crea una imagen PNG con el diagrama de la estructura del sistema.
        
        Args:
            output_path: PATH donde se creará la imagen.
        """
        try:
            self._graph.get_graph().draw_mermaid_png(output_file_path=output_path)
        except Exception as e:
            print(f"Error al generar el diagrama de la estructura del sistema: {e}")

    # ------------------------------------------------------------------
    # Definición de los métodos auxiliares a los que llama la función chat.
    # ------------------------------------------------------------------
    def _invoke(self, message: str, thread_id: str) -> str:
        """
        Se usa si sólo se quiere la respuesta a un único mensaje.
        """
        config = {"configurable": {"thread_id": thread_id}}
        state_final = self._graph.stream(
            {"messages": [("user", message)]},
            config=config,
            stream_mode="values",
        )
        last = None
        for event in state_final:
            last = event["messages"][-1]
        
        if last is not None and getattr(last, "type", None) == "ai":
            return last.content
        else:
            return ""

    def _run_console(self, thread_id: str, welcome_message: str, exit_words: List[str]) -> None:
        """
        Se usa para tener una conversación hasta que se introduzca una de las exit_words.
        """
        print(welcome_message)
        while True:
            user_input = input("Usuario: ")
            if user_input.lower() in exit_words:
                break
            respuesta = self._invoke(user_input, thread_id)
            if respuesta:
                print(f"Bot: {respuesta}\n")