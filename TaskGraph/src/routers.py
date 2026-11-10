"""
En este archivo se definen los tipos de enrutadores del grafo. Los grupos son:
- Enrutador de entrada: decide a qué nodo llega el mensaje del usuario (make_entry_router).
- Enrutadores de salida: deciden a qué nodo se redirige el flujo de ejecución tras un nodo (make_flow_router y make_intent_router).
"""

from __future__ import annotations

from typing import Any, Callable, Dict

from .nodes import ChatbotNode, IntentNode
from .state import INTENT_PREFIX

# ------------------------------------------------------
# Enrutador de entrada
# ------------------------------------------------------

def make_entry_router(nodes_dict: Dict[str, Any], entry_node: str) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador de entrada que busca el primer nodo del flujo sin required_fields completo.

    Args:
        nodes_dict (Dict[str, Any]): diccionario con todos los nodos registrados.
        entry_node (str): nombre del nodo por el que empieza la búsqueda.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge desde START.
    """
    def router(state):
        actual = entry_node
        visitados = set()

        while actual not in visitados: # Controlamos bucles infinitos
            visitados.add(actual)
            actual_node = nodes_dict.get(actual)

            # Para continuar la búsqueda al goto, tiene que ser un ChatbotNode tener goto, que existan condiciones y estén cumplidas
            if not isinstance(actual_node, ChatbotNode) or not actual_node.goto or not actual_node.required_fields:
                return actual

            for campo in actual_node.required_fields:
                if state.get(campo) is None: # Comprueba si la condición está cumplida
                    return actual

            actual = actual_node.goto

        return actual # Se llega aquí si se ha detectado un bucle

    return router

# ------------------------------------------------------
# Enrutadores de salida
# ------------------------------------------------------

def make_flow_router(node: Any, summarize_enabled: bool, threshold: int) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador que se usa después de un nodo chatbot o de acción. Prioriza el uso de tools.

    Args:
        node (Any): nodo origen.
        summarize_enabled (bool): True si y sólo si los resúmenes están activados.
        threshold (int): número de mensajes mínimo para resumir.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge.
    """

    def router(state):
        last = state["messages"][-1]

        # Si en el último mensaje se llama a una herramienta (prioridad máxima)
        if getattr(node, "tools", None) and getattr(last, "tool_calls", None):
            return f"_tools_{node.name}"

        # Comprobamos si todos los requisitos están cumplidos
        requisitos_cumplidos = True
        for campo in getattr(node, "required_fields", []):
            valor_campo = state.get(campo)
            if valor_campo is None: # Comprueba si la condición está cumplida
                requisitos_cumplidos = False
                break

        # Si los requisitos están cumplidos, se va al goto del nodo
        if node.goto and requisitos_cumplidos:
            return node.goto

        # Si hace falta resumir se resume y si no, se acaba el flujo de ejecución
        if summarize_enabled and len(state["messages"]) > threshold:
            return "_summarize"

        return "END"

    return router


def make_intent_router(intent_node: IntentNode) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador que se usa después de un nodo de intención.
    Devuelve el nodo asociado a la intención que el IntentNode ha guardado en el state.

    Args:
        intent_node (IntentNode): IntentNode del que sale el router.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge.
    """
    campo_intencion = f"{INTENT_PREFIX}{intent_node.name}"

    def router(state):
        return intent_node.intents.get(state.get(campo_intencion), intent_node.default) # Se devuelve el nodo asociado a la intención

    return router
