"""
Tipos de nodo y las funciones make_* que los convierten en funciones de nodo de LangGraph.

- ChatbotNode: responde con un LLM, puede tener tools y base de conocimiento.
- ActionNode: ejecuta una función Python sobre el estado.
- IntentNode: clasifica la intención del usuario y redirige el flujo de ejecución.
- BotNode: otro TaskBot usado como nodo con su propio estao.
- El nodo de resumen se añade con with_summarization.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Literal, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, SystemMessage
from langchain_core.tools import BaseTool
from pydantic import Field, create_model

from .bot import TaskBot
from .knowledge import KnowledgeBase
from .state import INTENT_PREFIX, PROCESS_PREFIX

# Categorías internas del intent router, empiezan por "_" para que no coincidan con las del usuario.
DEFAULT_INTENT = "_default"
EXIT_INTENT = "_salir" # el usuario quiere abandonar el proceso sticky en curso


# Las clases sólo guardan la configuración de cada nodo. Los parámetros están explicados en los métodos add_node de TaskBotBuilder.

class ChatbotNode:

    def __init__(
        self,
        name: str,
        prompt: str,
        tools: List[BaseTool] = [],
        required_fields: List[str] = [],
        goto: str = "",
        sets: Dict[str, Any] = {},
        knowledge: Optional[KnowledgeBase] = None,
        knowledge_top_k: int = 3,
        parallel_tool_calls: bool = True,
        clear_intent: List[str] = [],
    ):
        self.name = name
        self.prompt = prompt

        self.tools = list(tools)
        self.required_fields = list(required_fields)
        self.sets = dict(sets)
        self.clear_intent = list(clear_intent)
        self.goto = goto

        self.knowledge = knowledge
        self.knowledge_top_k = knowledge_top_k
        self.parallel_tool_calls = parallel_tool_calls


class ActionNode:

    def __init__(
        self,
        name: str,
        action: Callable[[Dict[str, Any]], str] = lambda state: "",
        resets: Dict[str, Any] = {},
        goto: str = "",
        clear_intent: List[str] = [],
    ):
        self.name = name
        self.action = action

        self.resets = dict(resets)
        self.clear_intent = list(clear_intent)
        self.goto = goto


class IntentNode:

    def __init__(
        self,
        name: str,
        intents: Dict[str, str],
        default: str,
        prompt: str,
        sticky_intentions: List[str] = [],
    ):
        self.name = name

        self.intents = dict(intents)
        self.sticky_intentions = list(sticky_intentions)

        self.default = default
        self.prompt = prompt
        self.goto = ""


class BotNode:

    def __init__(
        self,
        name: str,
        bot: TaskBot,
        goto: str = "",
        clear_intent: List[str] = [],
    ):
        self.name = name
        self.bot = bot

        self.clear_intent = list(clear_intent)
        self.goto = goto


def _clean_text(text: Any) -> Any:
    # Algunos proveedores fallan con caracteres que no son UTF-8 válido
    if not isinstance(text, str):
        return text
    return text.encode("utf-8", errors="ignore").decode("utf-8")


def make_chatbot_node(chatbot_node: ChatbotNode, llm: BaseChatModel, llm_query: BaseChatModel) -> Callable:
    """
    llm es el modelo con tools, llm_query es sin tools y eescribe la query para buscar en la base de conocimiento.
    """
    query_prompt = (
        "Eres un agente encargado de buscar en una base de conocimiento (RAG) la información necesaria para responder al último mensaje del usuario. "
        "A partir de la conversación, escribe la consulta que se usará para hacer la búsqueda en la base de conocimiento (RAG). "
        "La consulta tiene que entenderse sin el resto de la conversación, así que sustituye las referencias a mensajes anteriores (por ejemplo 'eso' o '¿y cuánto cuesta?') por aquello a lo que se refieren. "
        "Devuelve ÚNICAMENTE el texto de la consulta, sin explicaciones."
    )

    def node(state):
        messages = state["messages"]
        for msg in messages:
            if hasattr(msg, "content") and isinstance(msg.content, str):
                msg.content = _clean_text(msg.content)

        prompt = chatbot_node.prompt
        summary = state.get("summary")

        if chatbot_node.knowledge is not None:
            user_msg = None
            for msg in messages:
                if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                    user_msg = msg.content

            if user_msg is not None:
                # Se usa el LLM para que eescriba la query con el contexto
                contexto = []
                if summary:
                    contexto.append(f"Resumen de la conversación previa: {summary}")
                for msg in messages:
                    if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content.strip():
                        role = "Asistente"
                        if msg.type == "human":
                            role = "Usuario"
                        contexto.append(f"{role}: {msg.content}")
                contexto.append(f"\nÚltimo mensaje del usuario: {user_msg}")

                try:
                    response = llm_query.invoke([SystemMessage(content=query_prompt), HumanMessage(content="\n".join(contexto))])
                    consulta = _clean_text(response.content).strip()
                except Exception as e:
                    print(f"Error al construir la consulta para la base de conocimiento: {e}")
                    consulta = ""

                if not consulta:
                    consulta = user_msg

                recuperado = chatbot_node.knowledge.search(consulta, chatbot_node.knowledge_top_k)
                prompt = prompt + f"\n\nEsta es la información de la base de conocimiento más relevante para la pregunta del cliente:\n\n{recuperado}"

        if summary:
            prompt = prompt + f"\n\nResumen de la conversación previa relevante: {summary}"

        bot_prompt = [SystemMessage(content=prompt)] + list(messages)

        response = llm.invoke(bot_prompt)
        response.content = _clean_text(response.content)

        # Para que show_names sepa qué nodo ha respondido
        response.response_metadata["bot_name"] = chatbot_node.name

        cambios = dict(chatbot_node.sets)
        for intent_node in chatbot_node.clear_intent:
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""
        cambios["messages"] = [response]

        return cambios

    return node


def make_action_node(action_node: ActionNode) -> Callable:

    def node(state):
        cambios = dict(action_node.resets)
        for intent_node in action_node.clear_intent:
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""

        # Si la acción devuelve "" el nodo no responde nada
        contenido = action_node.action(state)
        if contenido:
            mensaje = AIMessage(content=_clean_text(contenido), response_metadata={"bot_name": action_node.name})
            cambios["messages"] = [mensaje]

        return cambios

    return node


def make_intent_node(intent_node: IntentNode, llm: BaseChatModel) -> Callable:
    """
    El nodo clasifica y guarda la intención en el estado, después make_intent_router decide a dónde va.
    """
    intent_names = tuple(intent_node.intents) + (DEFAULT_INTENT,)
    prompt = intent_node.prompt + f"\n- {DEFAULT_INTENT}: el mensaje no encaja claramente en ninguna de las categorías anteriores."

    if intent_node.sticky_intentions:
        intent_names += (EXIT_INTENT,)
        prompt += (
            f"\n- {EXIT_INTENT}: el usuario dice explícitamente que quiere dejar, cancelar o abandonar lo que estaba haciendo, sin pedir otra cosa. "
            "Una respuesta negativa a una pregunta (por ejemplo 'no' o 'no quiero confirmarla') NO cuenta."
            "\n\nSi se indica que hay un proceso en curso, el usuario está en mitad de ese proceso: sus respuestas a las preguntas del asistente, tanto afirmativas (por ejemplo 'sí', 'vale' o 'confirmo') como negativas (por ejemplo 'no'), y los datos que aporte para él forman parte "
            "de ese proceso, así que clasifícalos en su categoría. En cambio, si el último mensaje pide claramente algo de otra categoría, clasifícalo en esa otra categoría aunque haya un proceso en curso."
        )

    prompt += "\n\nClasifica únicamente el último mensaje del usuario. El resto de la conversación es sólo contexto para entenderlo."

    # Con Literal el LLM sólo puede devolver una de las intenciones válidas
    tiposIntencion = create_model(
        "tiposIntencion",
        intent=(Literal[intent_names], Field(description="Categoría de la intención del cliente.")),
        __doc__="Intención detectada en el último mensaje del cliente.",
    )
    llm_router = llm.with_structured_output(tiposIntencion)

    campo_intencion = f"{INTENT_PREFIX}{intent_node.name}"
    campo_proceso = f"{PROCESS_PREFIX}{intent_node.name}"

    def node(state):
        messages = state["messages"]
        for msg in messages:
            if hasattr(msg, "content") and isinstance(msg.content, str):
                msg.content = _clean_text(msg.content)

        user_msg = None
        for msg in messages:
            if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                user_msg = msg.content

        # Se usan los 4 últimos mensajes como contexto
        contexto = []
        for msg in messages:
            if msg.type in ("human", "ai") and isinstance(msg.content, str) and msg.content.strip():
                role = "Asistente"
                if msg.type == "human":
                    role = "Usuario"
                contexto.append(f"{role}: {msg.content}")
        contexto = contexto[-4:]

        current_process = state.get(campo_proceso) or ""
        if current_process:
            contexto.append(f"\nProceso en curso: {current_process}")

        contexto.append(f"\nÚltimo mensaje del usuario: {user_msg}")

        router_prompt = [SystemMessage(content=prompt), HumanMessage(content="\n".join(contexto))]

        try:
            intent = llm_router.invoke(router_prompt).intent
        except Exception as e:
            print(f"Error al clasificar la intención del mensaje: {e}")
            intent = DEFAULT_INTENT

        cambios = {}
        if intent_node.sticky_intentions:
            if intent in intent_node.sticky_intentions:
                current_process = intent
            elif intent == EXIT_INTENT:
                current_process = ""
            elif intent == DEFAULT_INTENT and current_process: # Si no se ha identificado la intención sigue con la sticky intention guardada
                intent = current_process
            cambios[campo_proceso] = current_process

        cambios[campo_intencion] = intent
        return cambios

    return node


def make_bot_node(bot_node: BotNode) -> Callable:

    def node(state, config): # LangGraph pasa config
        cambios = {}
        for intent_node in bot_node.clear_intent:
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""

        user_msg = None
        for msg in state["messages"]:
            if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                user_msg = msg.content

        if user_msg is None:
            return cambios

        # Mismo thread_id que el padre así que no pueden compartir el archivo de with_sqlite_memory
        respuesta = bot_node.bot._invoke(user_msg, config["configurable"]["thread_id"])

        if respuesta is not None and respuesta.content:
            cambios["messages"] = [AIMessage(content=respuesta.content, response_metadata={"bot_name": respuesta.response_metadata.get("bot_name")})]

        return cambios

    return node


def make_summarizer_node(llm: BaseChatModel, keep_last: int) -> Callable:
    """
    Resume y borra todos los mensajes menos los keep_last últimos.
    """

    def node(state):
        summary = state.get("summary", "")
        messages = state["messages"]

        if keep_last <= 0:
            cut_index = len(messages) - 1
        else:
            cut_index = len(messages) - keep_last

        # No se puede dejar un ToolMessage sin el AIMessage que hizo la llamada (LangGraph da error)
        while cut_index > 0 and getattr(messages[cut_index], "type", None) == "tool":
            cut_index -= 1

        if cut_index <= 0:
            return {}

        messages_to_summarize = messages[:cut_index]
        conversation_text = []
        for msg in messages_to_summarize:
            if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content.strip():
                role = "Asistente"
                if msg.type == "human":
                    role = "Usuario"
                conversation_text.append(f"{role}: {msg.content}")

        if not conversation_text:
            return {}

        summary_prompt = (
            f"Resumen previo: {summary}\n\nActualiza el resumen incorporando este fragmento:"
            if summary else "Crea un resumen conciso de la siguiente conversación:"
        )
        full_prompt = f"{summary_prompt}\n\n" + "\n".join(conversation_text)

        response = llm.invoke([HumanMessage(content=full_prompt)])
        new_summary = _clean_text(response.content)

        # Hay que mandar un RemoveMessage por cada mensaje para borrarlos
        delete_messages = [
            RemoveMessage(id=m.id) for m in messages_to_summarize
            if hasattr(m, "id") and m.id is not None
        ]

        return {"summary": new_summary, "messages": delete_messages}

    return node
