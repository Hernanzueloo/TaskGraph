"""
En este archivo se define la función build_state_schema para construir la estructura de datos que sirve de memoria entre nodos.
"""

from __future__ import annotations

from typing import Annotated, Any, Dict, List

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

FIXED_FIELDS = ("messages", "summary")  # Campos que la memoria tiene siempre (y el usuario no puede sobreescribir)
INTENT_PREFIX = "_intencion_"           # Prefijo de campo con la intención identificada por cada intent node
PROCESS_PREFIX = "_proceso_"            # Prefijo de campo con la sticky intention guardada de cada intent node


def build_state_schema(fields: List[str], with_summary: bool):
    """
    Función para construir la estructura de memoria del chatbot. messages es un campo fijo, summary sólo se añade si los resúmenes están activados, y se añaden los campos extra del usuario.

    Args:
        fields (List[str]): nombres de los campos extra.
        with_summary (bool): True si y sólo si los resúmenes están activados (with_summarization).

    Returns:
        type: un TypedDict listo para pasárselo a StateGraph.
    """
    fields_dict: Dict[str, Any] = {
        "messages": Annotated[list, add_messages],  # Historial de mensajes (se usa add_messages para que los nuevos mensajes se añadan al final).
    }

    if with_summary:
        fields_dict["summary"] = str                # Resumen de los mensajes (para ahorrar tokens).

    # Añadimos los campos extra
    for name in fields:
        fields_dict[name] = Any

    return TypedDict("TaskBotState", fields_dict, total=False) # total=False es para ningún campo sea obligatorio