"""
Enrutadores del grafo:
- make_entry_router: a qué nodo llega cada mensaje nuevo del usuario.
- make_flow_router y make_intent_router: a dónde se va después de cada nodo.
"""

from __future__ import annotations

from typing import Any, Callable, Dict

from .nodes import ChatbotNode, IntentNode
from .state import INTENT_PREFIX


def make_entry_router(nodes_dict: Dict[str, Any], entry_node: str) -> Callable:
    """
    Desde el nodo de entrada va siguiendo los goto mientras los required_fields del nodo estén completos.
    """
    def router(state):
        actual = entry_node
        visitados = set()

        while actual not in visitados: # Controlamos bucles infinitos
            visitados.add(actual)
            actual_node = nodes_dict.get(actual)

            # Sólo se avanza si es un chatbot con goto y required_fields
            if not isinstance(actual_node, ChatbotNode) or not actual_node.goto or not actual_node.required_fields:
                return actual

            for campo in actual_node.required_fields:
                if state.get(campo) is None:
                    return actual

            actual = actual_node.goto

        return actual

    return router


def make_flow_router(node: Any, summarize_enabled: bool, threshold: int) -> Callable:
    """
    Enrutador de salida de los chatbot y action nodes. El orden es tools, goto, resumen y END.
    """

    def router(state):
        last = state["messages"][-1]

        if getattr(node, "tools", None) and getattr(last, "tool_calls", None):
            return f"_tools_{node.name}"

        requisitos_cumplidos = True
        for campo in getattr(node, "required_fields", []):
            valor_campo = state.get(campo)
            if valor_campo is None:
                requisitos_cumplidos = False
                break

        if node.goto and requisitos_cumplidos:
            return node.goto

        if summarize_enabled and len(state["messages"]) > threshold:
            return "_summarize"

        return "END"

    return router


def make_intent_router(intent_node: IntentNode) -> Callable:
    # Obtiene el nodo asociado a la intención del intent node
    campo_intencion = f"{INTENT_PREFIX}{intent_node.name}"

    def router(state):
        return intent_node.intents.get(state.get(campo_intencion), intent_node.default)

    return router
