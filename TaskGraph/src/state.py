"""
Esquema del estado (la memoria compartida entre los nodos).
"""

from __future__ import annotations

from typing import Annotated, Any, Dict, List

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

FIXED_FIELDS = ("messages", "summary")    # Campos que la memoria tiene siempre (y el usuario no puede sobreescribir)
INTENT_PREFIX = "_intencion_"
PROCESS_PREFIX = "_proceso_"


def build_state_schema(fields: List[str], with_summary: bool):
    """
    Construye el TypedDict que se le pasa a StateGraph. messages siempre está y summary si los resúmenes están activados.
    """
    # add_messages añade los mensajes nuevos al final
    fields_dict: Dict[str, Any] = {
        "messages": Annotated[list, add_messages],
    }

    if with_summary:
        fields_dict["summary"] = str

    for name in fields:
        fields_dict[name] = Any

    return TypedDict("TaskBotState", fields_dict, total=False) # total=False es para ningún campo sea obligatorio