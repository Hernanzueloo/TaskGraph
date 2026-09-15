"""
En este archivo se definen los tipos de enrutadores del grafo. Los grupos son:
- Enrutador de entrada: decide a qué nodo llega el mensaje del usuario (make_flow_entry_router).
- Enrutadores de salida: deciden a qué nodo se redirige el flujo de ejecución tras un nodo (make_flow_router, make_simple_router y make_intent_router).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Literal

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import SystemMessage
from pydantic import Field, create_model

from .nodes import ChatbotNode

DEFAULT_INTENT = "_default" # Categoría interna que se devuelve cuando el LLM de un intent router no es capaz de clasificar un mensaje en una de las categorías dadas

# TODO pensar como hacer menus para que el usuario decida que acción tomar (como un intent router pero algorítmico)
# ------------------------------------------------------
# Enrutador de entrada
# ------------------------------------------------------

def make_flow_entry_router(nodes_dict: Dict[str, Any], entry_node: str) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador de tipo "flow".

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
                if not state.get(campo): # Comprueba si la condición está cumplida
                    return actual

            actual = actual_node.goto

        return actual # Se llega aquí si se ha detectado un bucle

    return router

# ------------------------------------------------------
# Enrutadores de salida
# ------------------------------------------------------

def make_flow_router(chatbot_node: ChatbotNode, summarize_enabled: bool, threshold: int) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador que se usa después de un nodo chatbot. Prioriza el uso de tools.

    Args:
        chatbot_node (ChatbotNode): nodo origen.
        summarize_enabled (bool): True si y sólo si los resúmenes están activados.
        threshold (int): número de mensajes mínimo para resumir.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge.
    """

    def router(state):
        last = state["messages"][-1]

        # Si en el último mensaje se llama se llama a una herramienta (prioridad máxima) 
        if chatbot_node.tools and getattr(last, "tool_calls", None):
            return f"_tools_{chatbot_node.name}"

        # Comprobamos si todos los requisitos están cumplidos
        requisitos_cumplidos = True
        for campo in chatbot_node.required_fields:
            valor_campo = state.get(campo)
            if not valor_campo: # Comprueba si la condición está cumplida
                requisitos_cumplidos = False
                break

        # Si los requisitos están cumplidos, se va al goto del nodo
        if chatbot_node.goto and requisitos_cumplidos:
            return chatbot_node.goto

        # Si hace falta resumir se resume y si no, se acaba el flujo de ejecución
        if summarize_enabled and len(state["messages"]) > threshold:
            return "_summarize"

        return "END"

    return router


def make_simple_router(goto: str, summarize_enabled: bool, threshold: int) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea un enrutador simple (siempre al mismo nodo).

    Args:
        goto (str): nodo al que se redirige el flujo de ejecución (si está vacío se acaba el flujo de ejecución).
        summarize_enabled (bool): True si y sólo si los resúmenes están activados.
        threshold (int): número de mensajes mínimo para resumir.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge.
    """

    def router(state):
        if goto:
            return goto

        # Si hace falta resumir se resume y si no, se acaba el flujo de ejecución
        if summarize_enabled and len(state["messages"]) > threshold:
            return "_summarize"

        return "END"

    return router


def make_intent_router(
    llm: BaseChatModel,
    intents: Dict[str, str],
    default: str,
    prompt: str,
    sticky_intentions: List[str] = [],
) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el enrutador que se usa después de un nodo de intención.

    Args:
        llm (BaseChatModel): modelo con el que se clasifica la intención.
        intents (Dict[str, str]): opciones de intención en formato {intención: nodo}.
        default (str): nodo al que se mandan los mensajes si el LLM no consigue identificar una intención de las dadas y no hay un sticky_intention guardado.
        prompt (str): prompt que explica su rol al LLM y cada categoría.
        sticky_intentions (List[str]): intenciones que el enrutador recuerda para mantener el proceso entre distintos mensajes del usuario.

    Returns:
        Callable: enrutador listo para usarlo en un conditional edge.
    """
    intent_names = tuple(intents) + (DEFAULT_INTENT,) # Añadimos la categoría por defecto
    prompt = prompt + f"\n- {DEFAULT_INTENT}: el mensaje no encaja claramente en ninguna de las categorías anteriores."

    # Se hace una clase de pydantic para estructurar la salida del router (así el LLM sólo puede responder con una de las intenciones)
    tiposIntencion = create_model(
        "tiposIntencion",
        intent=(Literal[intent_names], Field(description="Categoría de la intención del cliente.")),
        __doc__="Intención detectada en el último mensaje del cliente.",
    )
    llm_router = llm.with_structured_output(tiposIntencion)

    current_process = "" # Intención de sticky_intentions que se guarda para retomar procesos

    def router(state):
        nonlocal current_process
        router_prompt = [SystemMessage(content=prompt), state["messages"][-1]]

        try:
            intent = llm_router.invoke(router_prompt).intent # Se obtiene la intención con la que clasifica el LLM al mensaje
        except Exception as e:
            print(f"Error al clasificar la intención del mensaje: {e}")
            intent = DEFAULT_INTENT

        if intent in sticky_intentions: # Si la intención está en sticky_intentions, se recuerda
            current_process = intent
        elif intent == DEFAULT_INTENT and current_process != "": # Si no se identifica la intención, se sigue con el proceso asociado a la intención almacenada
            intent = current_process

        return intents.get(intent, default) # Se devuelve el nodo asociado a la intención

    return router
