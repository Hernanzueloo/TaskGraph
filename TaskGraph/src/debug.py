"""
Tool para ver la memoria del chatbot mientras se desarrolla.
"""

from __future__ import annotations

from typing import Annotated, Any, Dict

from langgraph.prebuilt import InjectedState

from .tools import tool


# El docstring es la descripción que lee el LLM
@tool
def revisar_memoria(state: Annotated[Dict[str, Any], InjectedState]) -> str:
    """
    Herramienta de depuración. Úsala cuando el usuario pida ver, revisar,
    inspeccionar o depurar la memoria, el historial o el estado interno
    del bot: qué mensajes conserva en memoria activa y qué resumen
    acumulado tiene generado hasta ahora y qué flujo está en proceso.
    """
    try:
        summary = state.get("summary", "")
        messages = state.get("messages", [])

        if summary:
            resumen_texto = f"Resumen acumulado: {summary}"
        else:
            resumen_texto = "Resumen acumulado: (vacío, aún no se ha generado ninguno)"

        lines = [
            resumen_texto,
            "",
            f"Mensajes en memoria activa ({len(messages)}):",
        ]

        if not messages:
            lines.append("(sin mensajes)")

        for i, msg in enumerate(messages, start=1):
            role = getattr(msg, "type", "?")
            content = getattr(msg, "content", "")
            tool_calls = getattr(msg, "tool_calls", None)
            extra = ""
            if tool_calls:
                extra = f" | tool_calls={tool_calls}"
            lines.append(f"{i}. [{role}] {content}{extra}")

        return "\n".join(lines)
    except Exception as e:
        # Se devuelve como texto en lugar de lanzar para que el bot pueda seguir la conversación
        return f"No se pudo leer la memoria del bot: {e}"
