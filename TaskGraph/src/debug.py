"""
Tool para ver la memoria del chatbot mientras se desarrolla.
"""

from typing import Annotated, Any, Dict

from langgraph.prebuilt import InjectedState

from .tools import tool


@tool
def revisar_memoria(state: Annotated[Dict[str, Any], InjectedState]) -> str:
    """
    Herramienta de depuración. Úsala cuando el usuario pida ver la memoria del bot (mensajes guardados y resumen).
    """
    mensajes = state.get("messages", [])

    texto = [f"Resumen: {state.get('summary', '')}", f"Mensajes ({len(mensajes)}):"]

    for i, msg in enumerate(mensajes, start=1):
        linea = f"{i}. [{msg.type}] {msg.content}"
        if getattr(msg, "tool_calls", None):
            linea += f" | tool_calls={msg.tool_calls}"
        texto.append(linea)

    return "\n".join(texto)
