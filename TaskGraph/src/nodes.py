"""
En este archivo se definen los tipos de nodo que puede tener un chatbot. Los tipos son:
- ChatbotNode: basado en un LLM, puede tener herramientas.
- ActionNode: ejecuta una acción y devuelve un mensaje a partir del estado y reinicia los campos que se le indiquen.
- IntentNode: clasifica la intención del último mensaje del usuario con un LLM y redirige el flujo de ejecución.
- BotNode: chatbot que actúa como un nodo que recibe el último mensaje del usuario y tiene su propio estado.
- SummaryNode: si los resúmenes están activados, se crea automáticamente y es el encargado de resumir la conversación.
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

DEFAULT_INTENT = "_default" # Categoría interna que se devuelve cuando el intent router no puede identificar la intención del mensaje del usuario
EXIT_INTENT = "_salir" # Categoría interna que se devuelve cuando el intent router detecta que el usuario quiere abandonar el proceso sticky en curso


# ------------------------------------------------------
# Definición de los nodos 
# ------------------------------------------------------
class ChatbotNode:
    """
    Descripción del nodo que conversa con el usuario apoyándose en un LLM, puede tener herramientas.

    Attributes:
        name (str): nombre del nodo dentro del grafo.
        prompt (str): prompt de sistema para el LLM del nodo.
        tools (List[BaseTool]): lista de tools que puede usar el nodo.
        required_fields (List[str]): campos del estado que tienen que estar rellenos para que se pase el flujo de ejecución a goto.
        goto (str): nodo al que se pasa el flujo de ejecución cuando todos los campos de required_fields están rellenos.
        sets (Dict[str, Any]): campos del estado en los que se guarda el valor dado al pasar por el nodo.
        knowledge (KnowledgeBase): base de conocimiento (RAG) sobre la que responder.
        knowledge_top_k (int): número de líneas que se recuperan de la base de conocimiento (RAG).
        parallel_tool_calls (bool): si vale False el LLM no podrá llamar a varias tools en un mismo mensaje (si dos escribieran el mismo campo a la vez LangGraph lanzaría un InvalidUpdateError).
        clear_intent (List[str]): intent nodes cuyo proceso sticky se borra al llegar al nodo.
    """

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
    """
    Descripción del nodo que ejecuta una acción y devuelve un mensaje a partir del estado y reinicia los campos que se le indiquen.

    Attributes:
        name (str): nombre del nodo dentro del grafo.
        action (Callable): función que recibe el estado, ejecuta la acción definida y devuelve el texto con el que responde el nodo.
        resets (Dict[str, Any]): con el formato {campo: valor} indica los campos del estado que se deben modificar al salir del nodo.
        goto (str): nodo al que se pasa el flujo de ejecución cuando todos los campos de required_fields están rellenos.
        clear_intent (List[str]): los intent nodes de los que se borra la sticky intention al llegar al nodo.
    """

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
    """
    Descripción del nodo que clasifica la intención del último mensaje del usuario con un LLM y redirige el flujo de ejecución.

    Attributes:
        name (str): nombre del nodo dentro del grafo.
        intents (Dict[str, str]): opciones de intención en formato {valor que devuelve el enrutador: nodo al que lleva}.
        default (str): nodo al que se mandan los mensajes si el LLM no consigue identificar una intención de las dadas y no hay un sticky_intention guardado.
        prompt (str): prompt que explica su rol al LLM y cada categoría.
        sticky_intentions (List[str]): intenciones que el enrutador recuerda para mantener el proceso entre distintos mensajes del usuario.
        goto (str): siempre vacío, porque el destino lo elige el enrutador de intención entre los nodos de intents.
    """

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
    """
    Descripción del nodo que está formado por un subchatbot y devuelve su respuesta al nodo padre.
    El chatbot interno tiene su propio estado y no puede acceder al de chatbot padre.

    Attributes:
        name (str): nombre del nodo dentro del grafo.
        bot (TaskBot): subchatbot al que se le pasa el mensaje.        
        goto: nodo al que se pasa el flujo de ejecución tras recibir la respuesta del subchatbot.
        clear_intent (List[str]): los intent nodes de los que se borra la sticky intention al llegar al nodo.
    """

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


# ------------------------------------------------------
# Definición de las funciones builder
# ------------------------------------------------------

def _clean_text(text: Any) -> Any:
    """
        Limpia strings para evitar que los modelos fallen por caracteres no reconocidos.
    
        Args:
            text (str): string que va a ser limpiado.
    
        Returns:
            str: string sin caracteres fuera del UTF-8.
        """
    if not isinstance(text, str):
        return text
    return text.encode("utf-8", errors="ignore").decode("utf-8")


def make_chatbot_node(chatbot_node: ChatbotNode, llm: BaseChatModel, llm_query: BaseChatModel) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea un ChatbotNode.

    Args:
        chatbot_node (ChatbotNode): descripción del nodo que conversa con el usuario apoyándose en un LLM.
        llm (BaseChatModel): modelo del nodo (si necesita herramientas, ya están vinculadas).
        llm_query (BaseChatModel): modelo sin tools para construir la consulta para la base de conocimiento (RAG).

    Returns:
        Callable: nodo listo para añadirlo al grafo.
    """
    # Prompt para que el LLM construya la consulta para la base de conocimiento (RAG)
    query_prompt = (
        "Eres un agente encargado de buscar en una base de conocimiento (RAG) la información necesaria para responder al último mensaje del usuario. "
        "A partir de la conversación, escribe la consulta que se usará para hacer la búsqueda en la base de conocimiento (RAG). "
        "La consulta tiene que entenderse sin el resto de la conversación, así que sustituye las referencias a mensajes anteriores (por ejemplo 'eso' o '¿y cuánto cuesta?') por aquello a lo que se refieren. "
        "Devuelve ÚNICAMENTE el texto de la consulta, sin explicaciones."
    )

    def node(state):
        # Limpiamos los mensajes que se le pasan al modelo
        messages = state["messages"]
        for msg in messages:
            if hasattr(msg, "content") and isinstance(msg.content, str):
                msg.content = _clean_text(msg.content)

        prompt = chatbot_node.prompt
        summary = state.get("summary")

        # Si el nodo tiene base de conocimiento (RAG), buscamos los documentos relevantes + añadirlos al prompt
        if chatbot_node.knowledge is not None:
            # Se busca el último mensaje escrito por el usuario
            user_msg = None
            for msg in messages:
                if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                    user_msg = msg.content

            # Si no hay ningún mensaje del usuario no se hace la búsqueda
            if user_msg is not None:
                # El LLM construye la consulta a partir de user_msg y del contexto almacenado en el state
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

                # Si hay algún error se usa user_msg para buscar
                if not consulta:
                    consulta = user_msg

                recuperado = chatbot_node.knowledge.search(consulta, chatbot_node.knowledge_top_k)
                prompt = prompt + f"\n\nEsta es la información de la base de conocimiento más relevante para la pregunta del cliente:\n\n{recuperado}"

        # Añadimos el resumen al final del prompt
        if summary:
            prompt = prompt + f"\n\nResumen de la conversación previa relevante: {summary}"

        # El prompt es un mensaje de sistema y el historial
        bot_prompt = [SystemMessage(content=prompt)] + list(messages)

        # Mandamos el prompt al LLM y devolvemos la respuesta para que se añada a State
        response = llm.invoke(bot_prompt)
        response.content = _clean_text(response.content)

        # Guardamos el nombre del nodo en los metadatos para saber después quién ha respondido
        response.response_metadata["bot_name"] = chatbot_node.name

        cambios = dict(chatbot_node.sets) # Diccionario de los campos del estado en los que hay que guardar el valor dado
        for intent_node in chatbot_node.clear_intent: # Se borra la intención sticky de los intent nodes en clear_intent
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""
        cambios["messages"] = [response]

        return cambios

    return node


def make_action_node(action_node: ActionNode) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea un ActionNode.

    Args:
        action_node (ActionNode): descripción del nodo que ejecuta una acción a partir del estado y reinicia los campos que se le indiquen.

    Returns:
        Callable: nodo listo para añadirlo al grafo.
    """

    def node(state):
        cambios = dict(action_node.resets)  # Diccionario de los campos del estado que hay que reiniciar
        for intent_node in action_node.clear_intent: # Se borra la intención sticky de los intent nodes en clear_intent
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""

        # Ejecutamos la acción del nodo y construimos el mensaje a partir de lo que haya en el estado
        contenido = action_node.action(state)
        if contenido:
            mensaje = AIMessage(content=_clean_text(contenido), response_metadata={"bot_name": action_node.name}) # Guardamos el retorno de la función y el nombre del nodo
            cambios["messages"] = [mensaje]

        return cambios

    return node


def make_intent_node(intent_node: IntentNode, llm: BaseChatModel) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea un IntentNode. Clasifica la intención y la guarda en el estado para que la lea su router.

    Args:
        intent_node (IntentNode): descripción del nodo que clasifica la intención del último mensaje del usuario.
        llm (BaseChatModel): modelo con el que se clasifica la intención.

    Returns:
        Callable: nodo listo para añadirlo al grafo.
    """
    intent_names = tuple(intent_node.intents) + (DEFAULT_INTENT,) # Añadimos la categoría por defecto
    prompt = intent_node.prompt + f"\n- {DEFAULT_INTENT}: el mensaje no encaja claramente en ninguna de las categorías anteriores."

    if intent_node.sticky_intentions: # Añadimos la categoría de salir de un proceso
        intent_names += (EXIT_INTENT,)
        prompt += (
            f"\n- {EXIT_INTENT}: el usuario dice explícitamente que quiere dejar, cancelar o abandonar lo que estaba haciendo, sin pedir otra cosa. "
            "Una respuesta negativa a una pregunta (por ejemplo 'no' o 'no quiero confirmarla') NO cuenta."
            "\n\nSi se indica que hay un proceso en curso, el usuario está en mitad de ese proceso: sus respuestas a las preguntas del asistente, tanto afirmativas (por ejemplo 'sí', 'vale' o 'confirmo') como negativas (por ejemplo 'no'), y los datos que aporte para él forman parte "
            "de ese proceso, así que clasifícalos en su categoría. En cambio, si el último mensaje pide claramente algo de otra categoría, clasifícalo en esa otra categoría aunque haya un proceso en curso."
        )

    prompt += "\n\nClasifica únicamente el último mensaje del usuario. El resto de la conversación es sólo contexto para entenderlo."

    # Se hace una clase de pydantic para estructurar la salida del LLM (así sólo puede responder con una de las intenciones)
    tiposIntencion = create_model(
        "tiposIntencion",
        intent=(Literal[intent_names], Field(description="Categoría de la intención del cliente.")),
        __doc__="Intención detectada en el último mensaje del cliente.",
    )
    llm_router = llm.with_structured_output(tiposIntencion)

    campo_intencion = f"{INTENT_PREFIX}{intent_node.name}" # Campo del state que se guarda la intención del mensaje
    campo_proceso = f"{PROCESS_PREFIX}{intent_node.name}"  # Campo del state que guarda la sticky intention

    def node(state):
        messages = state["messages"]
        for msg in messages:
            if hasattr(msg, "content") and isinstance(msg.content, str):
                msg.content = _clean_text(msg.content)

        # Se busca el último mensaje escrito por el usuario
        user_msg = None
        for msg in messages:
            if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                user_msg = msg.content

        # Se le pasa el contexto de la conversación al intent router
        contexto = []
        for msg in messages:
            if msg.type in ("human", "ai") and isinstance(msg.content, str) and msg.content.strip(): # Sólo se pasan los 4 últimos mensajes del usuario y del asistente
                role = "Asistente"
                if msg.type == "human":
                    role = "Usuario"
                contexto.append(f"{role}: {msg.content}")
        contexto = contexto[-4:]

        current_process = state.get(campo_proceso) or ""
        if current_process: # Se pasa al intent router el proceso actual
            contexto.append(f"\nProceso en curso: {current_process}")

        contexto.append(f"\nÚltimo mensaje del usuario: {user_msg}")

        router_prompt = [SystemMessage(content=prompt), HumanMessage(content="\n".join(contexto))]

        try:
            intent = llm_router.invoke(router_prompt).intent # Se obtiene la intención con la que clasifica el LLM al mensaje
        except Exception as e:
            print(f"Error al clasificar la intención del mensaje: {e}")
            intent = DEFAULT_INTENT

        cambios = {}
        if intent_node.sticky_intentions:
            if intent in intent_node.sticky_intentions: # Se guarda si la intención es una sticky intention
                current_process = intent
            elif intent == EXIT_INTENT: # Se borra la sticky intention si el intent router devuelve EXIT_INTENT
                current_process = ""
            elif intent == DEFAULT_INTENT and current_process: # Se sigue con la sticky intention guardada si no se ha identificado la intención
                intent = current_process
            cambios[campo_proceso] = current_process

        cambios[campo_intencion] = intent
        return cambios

    return node


def make_bot_node(bot_node: BotNode) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea un BotNode.

    Args:
        bot_node (BotNode): descripción del nodo que contendrá al subchatbot.

    Returns:
        Callable: nodo listo para añadirlo al grafo.
    """

    def node(state, config): # LangGraph inyecta config
        cambios = {}
        for intent_node in bot_node.clear_intent: # Se borra la intención sticky de los intent nodes en clear_intent
            cambios[f"{PROCESS_PREFIX}{intent_node}"] = ""

        # Se busca el último mensaje escrito por el usuario
        user_msg = None
        for msg in state["messages"]:
            if getattr(msg, "type", None) == "human" and isinstance(msg.content, str):
                user_msg = msg.content

        if user_msg is None:
            return cambios

        # El chatbot interno usa el mismo thread_id que el externo
        respuesta = bot_node.bot._invoke(user_msg, config["configurable"]["thread_id"])

        if respuesta is not None and respuesta.content: # Guardamos la respuesta del subchatbot y su nombre
            cambios["messages"] = [AIMessage(content=respuesta.content, response_metadata={"bot_name": respuesta.response_metadata.get("bot_name")})]

        return cambios

    return node


def make_summarizer_node(llm: BaseChatModel, keep_last: int) -> Callable:
    """
    Siguiendo el patrón Factory, es el builder que crea el nodo para resumir los mensajes.

    Args:
        llm (BaseChatModel): modelo con el que se redacta el resumen.
        keep_last (int): número de mensajes que se mantienen en memoria y no se resumen.

    Returns:
        Callable: nodo listo para añadirlo al grafo.
    """

    def node(state):
        summary = state.get("summary", "")  # Si summary no existe, devuelve ""
        messages = state["messages"]

        # Se dejan keep_last mensajes (pueden ser más si el primero que se iba a dejar era un ToolMessage)
        if keep_last <= 0:
            cut_index = len(messages) - 1
        else:
            cut_index = len(messages) - keep_last

        # Si el primer mensaje es un ToolMessage, cortamos en el AIMessage original (si no LangGraph fallaría)
        while cut_index > 0 and getattr(messages[cut_index], "type", None) == "tool":
            cut_index -= 1

        # Comprobamos que haya mensajes que resumir
        if cut_index <= 0:
            return {}

        # Guardamos el contenido de los mensajes en conversation_text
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

        # Creamos el prompt para que el LLM pueda hacer el resumen
        summary_prompt = (
            f"Resumen previo: {summary}\n\nActualiza el resumen incorporando este fragmento:" 
            if summary else "Crea un resumen conciso de la siguiente conversación:"
        )
        full_prompt = f"{summary_prompt}\n\n" + "\n".join(conversation_text)

        # Obtenemos el resumen
        response = llm.invoke([HumanMessage(content=full_prompt)])
        new_summary = _clean_text(response.content)

        # Usamos RemoveMessage par eliminar los mensajes resumidos (hay que hacerlo así porque messages es de tipo Annotated[list, add_messages])
        delete_messages = [
            RemoveMessage(id=m.id) for m in messages_to_summarize
            if hasattr(m, "id") and m.id is not None
        ]

        return {"summary": new_summary, "messages": delete_messages}

    return node
