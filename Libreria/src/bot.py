"""
En este archivo se define la clase pública TaskBot que representa al grafo compilado de LangGraph.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage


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
        message: str = "",
        thread_id: str = "default",
        console: bool = False,
        welcome_message: str = "Chatbot conectado.\n",
        exit_words: List[str] = ["salir", "exit"],  # TODO decidir si quiero dejar estas palabras de salida por defecto
        show_names: bool = True,
    ) -> str:
        """
        Función para interactuar con el chatbot. 2 modos:
        -Mensaje puntual (console=False y message con texto): llama a la función _invoke, se usa si sólo se quiere la respuesta a un único mensaje.
        -Modo consola (console=True o message vacío): llama a la función _run_console, se usa para tener una conversación hasta que se introduzca una de las exit_words.

        Args:
            message: mensaje del usuario para el modo Mensaje puntual.
            thread_id: identifica la sesión del usuario.
            console: activa el modo consola.
            welcome_message: mensaje de introducción en el Modo consola.
            exit_words: palabras para salir den Modo consola.
            show_names: enseña el nombre del nodo que responde si y sólo si vale True.

        Returns:
            str: en el modo Mensaje puntual, la respuesta del chatbot (si no, la cadena vacía).
        """
        if console or not message:
            self._run_console(
                thread_id=thread_id,
                welcome_message=welcome_message,
                exit_words=exit_words,
                show_names=show_names,
            )
            return ""

        respuesta = self._invoke(message, thread_id)
        if respuesta is None:
            return ""

        return respuesta.content

    def history(self, thread_id: str = "default") -> List[BaseMessage]:
        """
        Devuelve los mensaje almacenados de la sesión.
        
        Args:
            thread_id: Identificador de la sesión del usuario.

        Returns:
            List[BaseMessage]: lista de los mensaje almacenados de la sesión.
        """
        return self.state(thread_id).get("messages", [])

    def summary(self, thread_id: str = "default") -> str:
        """
        Devuelve el resumen almacenado de la sesión.
        
        Args:
            thread_id: Identificador de la sesión del usuario.

        Returns:
            str: resumen almacenado de la sesión.
        """
        return self.state(thread_id).get("summary", "")

    def resume(self, thread_id: str = "default") -> str:
        """
        Devuelve el nodo al que se mandará el mensaje del usuario.

        Args:
            thread_id: Identificador de la sesión del usuario.

        Returns:
            str: nombre del nodo al que se mandará el mensaje del usuario.
        """
        return self.state(thread_id).get("resume", "")

    def state(self, thread_id: str = "default") -> Dict[str, Any]:
        """
        Devuelve la memoria completa de la sesión.

        Args:
            thread_id: Identificador de la sesión del usuario.

        Returns:
            Dict[str, Any]: memoria completa de la sesión.
        """
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        return snapshot.values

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

    def close(self) -> None:
        """
        Cierra la conexión con la base de datos de la memoria (útil si se llamó a with_sqlite_memory).
        """
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    # ------------------------------------------------------------------
    # Definición de los métodos auxiliares a los que llama la función chat.
    # ------------------------------------------------------------------
    def _invoke(self, message: str, thread_id: str) -> Optional[BaseMessage]:
        """
        Se usa si sólo se quiere la respuesta a un único mensaje.
        """
        config = {"configurable": {"thread_id": thread_id}}
        state_final = self._graph.invoke({"messages": [("user", message)]}, config=config)
        last = state_final["messages"][-1]

        if last is not None and getattr(last, "type", None) == "ai":
            return last # Se devuelve el mensaje entero por si se quiere imprimir el nombre del nodo
        else:
            return None

    def _run_console(self, thread_id: str, welcome_message: str, exit_words: List[str], show_names: bool = True) -> None:
        """
        Se usa para tener una conversación hasta que se introduzca una de las exit_words.
        """
        print(welcome_message)
        while True:
            user_input = input("Usuario: ")
            if user_input.lower() in exit_words:
                break
            respuesta = self._invoke(user_input, thread_id)
            if respuesta is not None and respuesta.content:
                nombre = respuesta.response_metadata.get("bot_name") # Obtenemos el nombre del nodo que mandó el último mensaje
                if show_names and nombre:
                    print(f"Bot: [{nombre}] {respuesta.content}\n")
                else:
                    print(f"Bot: {respuesta.content}\n")
