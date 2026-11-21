"""
TaskBot: el chatbot ya construido. Envuelve el grafo compilado de LangGraph.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage


class TaskBot:
    """
    Se crea al llamar a TaskBotBuilder.build().
    """

    def __init__(self, graph: Any, connection: Optional[sqlite3.Connection] = None):
        self._graph = graph
        self._connection = connection # Conexión de SQLite para la persistencia de conversaciones (opcional)

    def chat(
        self,
        message: str = "",
        thread_id: str = "default",
        console: bool = False,
        welcome_message: str = "Chatbot conectado.",
        exit_words: List[str] = ["salir", "exit"],
        show_names: bool = False,
    ) -> str:
        """
        Dos modos para hablar con el chatbot:
        - Si se pasa message (y console=False), sólo responde a ese mensaje.
        - Si no, abre una conversación por consola.

        Args:
            thread_id: conversación a la que pertenece el mensaje. Cada thread_id tiene su propia memoria.
            welcome_message: sólo en modo consola.
            show_names: en modo consola pone el nombre del nodo en la respuesta.

        Returns:
            La respuesta del bot o "" en modo consola.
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
        """Mensajes guardados de la conversación"""
        return self.state(thread_id).get("messages", [])

    def summary(self, thread_id: str = "default") -> str:
        return self.state(thread_id).get("summary", "")

    def state(self, thread_id: str = "default") -> Dict[str, Any]:
        """Todo el estado de la conversación: mensajes, resumen y campos extra"""
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        return snapshot.values

    def draw(self, output_path: str = "chatbot_graph.png") -> None:
        """Guarda un PNG con el grafo"""
        try:
            self._graph.get_graph().draw_mermaid_png(output_file_path=output_path)
        except Exception as e:
            print(f"Error al generar el diagrama de la estructura del sistema: {e}")

    def _invoke(self, message: str, thread_id: str) -> Optional[BaseMessage]:
        config = {"configurable": {"thread_id": thread_id}}
        state_final = self._graph.invoke({"messages": [("user", message)]}, config=config)
        last = state_final["messages"][-1]

        if last is not None and getattr(last, "type", None) == "ai":
            return last
        else:
            return None

    def _run_console(self, thread_id: str, welcome_message: str, exit_words: List[str], show_names: bool = True) -> None:
        print(welcome_message)
        while True:
            user_input = input("Usuario: ")
            if user_input.lower() in exit_words:
                break
            respuesta = self._invoke(user_input, thread_id)
            if respuesta is not None and respuesta.content:
                nombre = respuesta.response_metadata.get("bot_name")
                if show_names and nombre:
                    print(f"Bot: [{nombre}] {respuesta.content}\n")
                else:
                    print(f"Bot: {respuesta.content}\n")
