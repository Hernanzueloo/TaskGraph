"""
Define una herramienta que imprime la memoria almacenada en el estado del chatbot. En principio no se debería usar en el agente final,
está pensada para ser usada durante el desarrollo para ayudar al programador a depurar.
"""

from __future__ import annotations

from typing import Annotated, Any, Dict

from langgraph.prebuilt import InjectedState

from .tools import tool


@tool
def revisar_memoria(state: Annotated[Dict[str, Any], InjectedState]) -> str:
    """
    Herramienta de depuración. Úsala cuando el usuario pida ver, revisar,
    inspeccionar o depurar la memoria, el historial o el estado interno
    del bot: qué mensajes conserva en memoria activa y qué resumen
    acumulado tiene generado hasta ahora y qué flujo está en proceso.
    """
    try:
        summary = state.get("summary", "")  # Si summary no existe, devuelve ""
        messages = state.get("messages", [])  # Si messages no existe, devuelve []
        resume = state.get("resume", "")  # Si resume no existe, devuelve ""

        # Obtenemos el resumen
        if summary:
            resumen_texto = f"Resumen acumulado: {summary}"
        else:
            resumen_texto = "Resumen acumulado: (vacío, aún no se ha generado ninguno)"

        # Obtenemos el nodo por el que se retomará la conversación
        if resume:
            pendiente_texto = f"Se continuará por el nodo: {resume}"
        else:
            pendiente_texto = "Se continuará por el nodo inicial"

        lines = [
            resumen_texto,
            pendiente_texto,
            "",
            f"Mensajes en memoria activa ({len(messages)}):",
        ]

        if not messages:
            lines.append("(sin mensajes)")

        # Añadimos los mensaje a lines uno a uno
        for i, msg in enumerate(messages, start=1):
            role = getattr(msg, "type", "?")                # Obtiene el tipo (devuelve ? si no está definido)
            content = getattr(msg, "content", "")           # Obtiene el contenido (devuelve "" si no hay)
            tool_calls = getattr(msg, "tool_calls", None)   # Obtiene las tool_calls (devuelve None si no hay)
            extra = ""
            if tool_calls:
                extra = f" | tool_calls={tool_calls}"
            lines.append(f"{i}. [{role}] {content}{extra}")

        return "\n".join(lines)
    except Exception as e:
        # Retornamos el error formateado como texto para que el LLM sepa qué falló en la consulta
        return f"No se pudo leer la memoria del bot: {e}"
