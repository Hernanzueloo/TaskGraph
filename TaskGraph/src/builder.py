"""
En este archivo se define la clase TaskBotBuilder que sirve para construir un objeto de tipo TaskBot siguiendo el patrón Factory.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Callable, Dict, List, Optional

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from .bot import TaskBot
from .knowledge import KnowledgeBase
from .nodes import ActionNode, BotNode, ChatbotNode, IntentNode, make_action_node, make_bot_node, make_chatbot_node, make_intent_node, make_summarizer_node
from .routers import make_entry_router, make_flow_router, make_intent_router
from .state import FIXED_FIELDS, INTENT_PREFIX, PROCESS_PREFIX, build_state_schema

load_dotenv()  # Lo usamos para cargar la API Key desde el archivo .env

# ------------------------------------------------------
# Función auxiliar para construir el LLM
# ------------------------------------------------------

def _build_llm(
    model: str | BaseChatModel,
    provider: str = "groq", # Groq es el proveedor por defecto
    api_key: str = "",
    temperature: float = 0.0,
) -> BaseChatModel:
    """
    Construye el LLM o se usa el pasado por argumento.
    Opciones de provider son groq, openai y anthropic.
    """
    # Si el usuario ha pasado un BaseChatModel, se usa sin modificarlo
    if isinstance(model, BaseChatModel):
        return model

    # Definimos los argumentos para la inicialización
    kwargs = {"model": model, "temperature": temperature}
    if api_key: # Si no se pasa api_key, se buscar en las variables de entorno
        kwargs["api_key"] = api_key

    # Importamos dinámicamente el proveedor solicitado
    provider = provider.lower()

    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(**kwargs)
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(**kwargs)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(**kwargs)

    # Lanzamos una excepción si en provider no hay uno de los valores anteriores
    raise ValueError(f"'{provider}' no soportado como proveedor. ")


# ------------------------------------------------------
# Definición de la clase pública TaskBotBuilder
# ------------------------------------------------------

class TaskBotBuilder:
    """
    Constructor para crear y personalizar un agente conversacional de la clase TaskBot siguiendo el patrón Factory.
    """

    def __init__(
        self,
        model: str | BaseChatModel,
        provider: str = "groq",
        api_key: str = "",
        temperature: float = 0.0,
    ):
        """
        Inicializa el constructor con la información básica del LLM principal.

        Args:
            model: nombre o una instancia del modelo del LLM.
            provider: nombre del proveedor (soportados groq, openai, anthropic).
            api_key: API Key, si no se pasa como argumento se buscará en las variables de entorno.
            temperature: creatividad del LLM.
        """
        # Construimos el LLM
        self._llm = _build_llm(model, provider, api_key, temperature)

        # Almacenamos las características del chatbot
        self._nodes: Dict[str, Any] = {}                        # Nodos almacenados en el orden en el que se han añadido.
        self._state_fields: List[str] = []                      # Campos extra para añadir a la memoria (aparte de messages y summary).
        self._entry_node = ""                                   # Nodo al que se redirigen los mensajes del usuario.

        # Almacenamos las características de la memoria
        self._summarize_enabled = False                         # Por defecto no se resumen mensajes.
        self._summarize_threshold = 6                           # Por defecto se empieza a resumir a partir de 6 (si sea activan los resúmenes).
        self._summarize_keep = 4                                # Por defecto cada vez que se resumese mantiene 4 mensajes en memoria (si sea activan los resúmenes).
        self._sqlite_path: Optional[str] = None                 # PATH de la bd donde se guarda la memoria.

    # ------------------------------------------------------
    # Configuración de la memoria
    # ------------------------------------------------------

    def with_state(self, *fields: str) -> "TaskBotBuilder":
        """
        Añade los campos extra especificados a la memoria.
        
        No puede haber 2 campos en memoria con el mismo nombre, ni se puede crear un campo extra llamado "messages" o "summary", ni que empiece por "_".

        Args:
            *fields: nombres de los campos extra.

        Raises:
            ValueError: si el nombre del campo es uno de los que ya crea la librería o empieza por "_".
        """
        for campo in fields:
            if campo in FIXED_FIELDS:
                raise ValueError(f"El nombre de campo '{campo}' está reservado por la librería.")

            if campo.startswith("_"):
                raise ValueError(f"'{campo}' no es un nombre de campo válido porque empieza por '_'.")

            if campo not in self._state_fields:
                self._state_fields.append(campo)
        return self

    def with_summarization(self, threshold: int = 6, keep: int = 4) -> "TaskBotBuilder":
        """
        Activa el mecanismo de resumen de mensajes.

        Args:
            threshold: número de mensajes a partir del cual se empieza a resumir.
            keep: número de mensajes que se mantienen en memoria tras resumir (si es mayor o igual que threshold no se resumirá).

        Raises:
            ValueError: si keep es negativo o no es menor que threshold.
        """
        # Con menos de 1 mensaje de margen se resumiría en todos los turnos, así que equivale a no activar los resúmenes
        if threshold < 1 or keep >= threshold:
            self._summarize_enabled = False
            return self

        if keep < 0:
            raise ValueError(f"keep ({keep}) no puede ser negativo.")

        self._summarize_enabled = True
        self._summarize_threshold = threshold
        self._summarize_keep = keep
        return self

    def with_sqlite_memory(self, db_path: str = "chat_memory.sqlite") -> "TaskBotBuilder":
        """
        Activa la persistencia de memoria en disco (usando SQLite).

        Args:
            db_path: PATH al archivo donde se guardará la memoria.
        """
        self._sqlite_path = db_path
        return self

    # ------------------------------------------------------
    # Declaración de los nodos
    # ------------------------------------------------------

    def add_chatbot_node(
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
        entry: bool = False,
    ) -> "TaskBotBuilder":
        """
        Añade un nodo basado en un LLM.

        Args:
            name: nombre del nodo dentro del grafo. No puede haber 2 nodos en el grafo con el mismo nombre, ni pueden empezar por "_".
            prompt: prompt de sistema para el LLM del nodo.
            tools: lista de tools que puede usar el nodo.
            required_fields: campos del estado que tienen que estar rellenos para que se pase el flujo de ejecución a goto.
            goto: nodo al que se pasa el flujo de ejecución cuando todos los campos de required_fields están rellenos.
            sets: campos del estado en los que se guarda el valor dado al pasar por el nodo.
            knowledge: base de conocimiento (RAG) sobre la que responder.
            knowledge_top_k: número de líneas que se recuperan de la base de conocimiento (RAG).
            parallel_tool_calls: si vale False el LLM no podrá llamar a varias tools en un mismo mensaje (si dos escribieran el mismo campo a la vez LangGraph lanzaría un InvalidUpdateError).
            clear_intent: los intent nodes de los que se borra la sticky intention al llegar al nodo.
            entry: para que el nodo sea el noo de entrada del chatbot.

        Raises:
            ValueError: si el nodo declara required_fields pero no goto, porque entonces nunca avanzaría, o si pide que su base de conocimiento devuelva menos de un documento.
        """
        # Pedir campos sin decir el goto (error de definición)
        if required_fields and not goto:
            raise ValueError(f"El nodo '{name}' declara required_fields pero no goto.")

        if knowledge is not None and knowledge_top_k < 1:
            raise ValueError(f"El nodo '{name}' pide que su base de conocimiento devuelva {knowledge_top_k} documentos.")

        self._register_node(ChatbotNode(
            name=name,
            prompt=prompt,
            tools=tools,
            required_fields=required_fields,
            goto=goto,
            sets=sets,
            knowledge=knowledge,
            knowledge_top_k=knowledge_top_k,
            parallel_tool_calls=parallel_tool_calls,
            clear_intent=clear_intent,
        ), entry)
        return self

    def add_action_node(
        self,
        name: str,
        action: Callable[[Dict[str, Any]], str] = lambda state: "",
        resets: Dict[str, Any] = {},
        goto: str = "",
        clear_intent: List[str] = [],
        entry: bool = False,
    ) -> "TaskBotBuilder":
        """
        Añade un nodo que ejecuta una acción usando los valores del estado.

        Args:
            name: nombre del nodo dentro del grafo. No puede haber 2 nodos en el grafo con el mismo nombre, ni pueden empezar por "_".
            action: función que recibe el estado ejecuta la acción definida y devuelve el texto con el que responde el nodo.
            resets: con el formato {campo: valor} indica los campos del estado que se deben modificar al salir del nodo.
            goto: nodo al que se pasa el flujo de ejecución cuando todos los campos de required_fields están rellenos.
            clear_intent: los intent nodes de los que se borra la sticky intention al llegar al nodo.
            entry: para que el nodo sea el noo de entrada del chatbot.
        """
        self._register_node(ActionNode(
            name=name,
            action=action,
            resets=resets,
            goto=goto,
            clear_intent=clear_intent,
        ), entry)
        return self

    def add_intent_node(
        self,
        name: str,
        intents: Dict[str, str],
        default: str,
        prompt: str = "Eres el encargado de identificar la intención del usuario.\nClasifica ÚNICAMENTE el último mensaje del usuario en una de las categorías disponibles.",
        sticky_intentions: List[str] = [],
        entry: bool = False,
    ) -> "TaskBotBuilder":
        """
        Añade un nodo en el que el LLM clasifica la intención del usuario y redirige el flujo de ejecución.

        Args:
            name: nombre del nodo dentro del grafo. No puede haber 2 nodos en el grafo con el mismo nombre, ni pueden empezar por "_".
            intents: opciones de intención en formato {intención: nodo}.
            default: nodo al que se mandan los mensajes si el LLM no consigue identificar una intención de las dadas y no hay un sticky_intention guardado.
            prompt: prompt que explica su rol al LLM y cada categoría.
            sticky_intentions: intenciones que el enrutador recuerda para mantener el proceso entre distintos mensajes del usuario.
            entry: indica si el nodo es el punto de entrada del chatbot.
        """
        self._register_node(IntentNode(
            name=name,
            intents=intents,
            default=default,
            prompt=prompt,
            sticky_intentions=sticky_intentions,
        ), entry)
        return self

    def add_bot_node(
        self,
        name: str,
        bot: TaskBot,
        goto: str = "",
        clear_intent: List[str] = [],
        entry: bool = False,
    ) -> "TaskBotBuilder":
        """
        Añade como nodo un chatbot que recibe el último mensaje del usuario.
        El chatbot interno tiene su propio estado y no puede acceder al de chatbot padre.
        El chatbot interno usa el mismo thread_id que el padre, así que no pueden compartir la base de datos en with_sqlite_memory.

        Args:
            name: nombre del nodo dentro del grafo. No puede haber 2 nodos en el grafo con el mismo nombre, ni pueden empezar por "_".
            bot: chatbot que actuará como nodo.
            goto: nodo al que se pasa el flujo de ejecución tras recibir la respuesta del subchatbot.
            clear_intent: los intent nodes de los que se borra la sticky intention al llegar al nodo.
            entry: para que el nodo sea el noo de entrada del chatbot.
        """
        self._register_node(BotNode(
            name=name,
            bot=bot,
            goto=goto,
            clear_intent=clear_intent,
        ), entry)
        return self

    # ------------------------------------------------------
    # Construcción del chatbot
    # ------------------------------------------------------

    def build(self) -> TaskBot:
        """
        Crea el objeto TaskBot con las características definidas.

        Returns:
            TaskBot: objeto de la clase TaskBot listo para interactuar con el usuario.

        Raises:
            ValueError: si hay problemas en la definición del chatbot.
        """
        if not self._nodes:
            raise ValueError("El chatbot no tiene nodos.")

        self._validate() # Se comprueba si hay algún error básico en la definición del chatbot

        # Campos internos de los intent nodes
        campos_internos = []
        for name, node in self._nodes.items():
            if isinstance(node, IntentNode):
                campos_internos.append(f"{INTENT_PREFIX}{name}")
                if node.sticky_intentions:
                    campos_internos.append(f"{PROCESS_PREFIX}{name}")

        # Indicamos que la estructura State es la que usaremos de memoria entre nodos
        graph_builder = StateGraph(build_state_schema(self._state_fields + campos_internos, self._summarize_enabled))

        # Añadimos los nodos
        self._add_nodes(graph_builder)
        self._add_edges(graph_builder)
        self._add_entry_router(graph_builder)

        # Hacemos la conexión para la persistencia
        if self._sqlite_path is not None:
            connection = sqlite3.connect(self._sqlite_path, check_same_thread=False)
            checkpointer = SqliteSaver(connection)
        else:
            connection = None
            checkpointer = MemorySaver()

        # Compilamos el grafo añadiendo el gestor de persistencia y lo devolvemos en un objeto TaskBot
        compiled = graph_builder.compile(checkpointer=checkpointer)
        return TaskBot(compiled, connection=connection)

    # ------------------------------------------------------
    # Funciones auxiliares
    # ------------------------------------------------------

    def _register_node(self, node: Any, entry: bool) -> None:
        """
        Registra un nodo y define el nodo de entrada del chatbot.
        """
        if not node.name:
            raise ValueError("El nombre del nodo está vacío.")

        if node.name.startswith("_"):
            raise ValueError(f"El nombre de nodo '{node.name}' no es válido porque empieza por '_'.")

        if node.name in self._nodes:
            raise ValueError(f"Ya hay un nodo llamado '{node.name}'.")

        self._nodes[node.name] = node

        if entry or not self._entry_node:
            self._entry_node = node.name # Si no se marca ningún nodo de entrada es el primero que registró

    def _validate(self) -> None:
        """
        Comprueba si hay algún error básico en la definición del chatbot.
        """
        for name, node in self._nodes.items():
            if node.goto and node.goto not in self._nodes:  # Se comprueba que todos los saltos apunten a un nodo registrado
                raise ValueError(f"El nodo '{name}' salta a '{node.goto}', que no está declarado.")

            if isinstance(node, ChatbotNode): # Se comprueba que los fields del nodo estén registrados y que no repita el nombre de ninguna tool
                self._check_reg_fields(node.required_fields, f"required_fields del nodo '{name}'")
                self._check_reg_fields(node.sets, f"sets del nodo '{name}'")
                self._check_dup_name_tools(node.tools, name)

            if isinstance(node, ActionNode):
                self._check_reg_fields(node.resets, f"resets del nodo '{name}'")

            # Se comprueba que el nodo intent apunte a nodos registrados
            if isinstance(node, IntentNode):
                self._check_intent_node(node)
            else: # Se comprueba que clear_intent sólo nombre intent nodes registrados
                for intent_node in node.clear_intent:
                    if not isinstance(self._nodes.get(intent_node), IntentNode):
                        raise ValueError(f"El nodo '{name}' tiene en clear_intent a '{intent_node}', que no es un nodo de intención registrado.")

        self._check_reachable()

    def _next_nodes(self, node: Any) -> List[str]:
        """
        Devuelve los nodos a los que se puede ir desde un nodo.
        """
        if isinstance(node, IntentNode):
            return list(node.intents.values()) + [node.default]
        if node.goto:
            return [node.goto]
        return []

    def _check_reachable(self) -> None:
        """
        Comprueba que todos los nodos son alcanzables.
        """
        reached = {self._entry_node}
        toCheck = [self._entry_node]
        while toCheck:
            for nextNode in self._next_nodes(self._nodes[toCheck.pop()]):
                if nextNode not in reached:
                    reached.add(nextNode)
                    toCheck.append(nextNode)

        for name in self._nodes:
            if name not in reached:
                raise ValueError(f"El nodo '{name}' no es alcanzable desde el nodo de entrada '{self._entry_node}'.")

    def _check_reg_fields(self, fields, contexto: str) -> None:
        """
        Comprueba que los fields estén registrados en el estado (messages y summary los gestiona la propia librería y no se pueden tocar).
        """
        for campo in fields:
            if campo in FIXED_FIELDS:
                raise ValueError(f"El campo '{campo}' de {contexto} está reservado.")

            if campo not in self._state_fields:
                raise ValueError(f"El campo '{campo}' de {contexto} no está declarado. ")

    def _check_dup_name_tools(self, tools: List[BaseTool], node_name: str) -> None:
        """
        Comprueba que no haya dos tools con el mismo nombre.
        """
        nombres = []
        for herramienta in tools:
            if herramienta.name in nombres:
                raise ValueError(f"El nodo '{node_name}' tiene dos tools llamadas '{herramienta.name}'.")
            nombres.append(herramienta.name)

    def _check_intent_node(self, node: IntentNode) -> None:
        """
        Comprueba que un nodo de intención esté bien definido.
        """
        if not node.intents:
            raise ValueError(f"El nodo de intención '{node.name}' no tiene intenciones resgistradas.")

        for intent, nodo in node.intents.items():
            if not intent.strip():
                raise ValueError(f"El nodo de intención '{node.name}' tiene una intención sin nombre.")

            if nodo not in self._nodes:
                raise ValueError(f"'{intent}' redirige al nodo '{nodo}' que no está registrado.")

        if node.default not in self._nodes:
            raise ValueError(f"El nodo por defecto '{node.default}' del enrutador de intención '{node.name}' no está registrado.")

        for intent in node.sticky_intentions:
            if intent not in node.intents:
                raise ValueError(f"'{intent}' está en sticky_intentions del enrutador de intención '{node.name}' pero no está en intents.")

    def _add_nodes(self, graph_builder: StateGraph) -> None:
        """
        Añade los nodos al grafo.
        """
        for name, node in self._nodes.items():
            if isinstance(node, ChatbotNode):
                # Se vinculan las tools del nodo a su LLM
                llm = self._llm
                if node.tools:
                    llm = self._llm.bind_tools(node.tools, parallel_tool_calls=node.parallel_tool_calls)

                graph_builder.add_node(name, make_chatbot_node(node, llm, self._llm))

                # Si un nodo tiene tools, se crea el nodo necesario y se añade al grafo
                if node.tools:
                    graph_builder.add_node(f"_tools_{name}", ToolNode(tools=node.tools))
                    graph_builder.add_edge(f"_tools_{name}", name) # Tras una tool se redirige el flujo al nodo que la llamó

            elif isinstance(node, IntentNode):
                graph_builder.add_node(name, make_intent_node(node, self._llm))

            elif isinstance(node, BotNode):
                graph_builder.add_node(name, make_bot_node(node))

            else:
                graph_builder.add_node(name, make_action_node(node))

        # Si los resúmenes están activados, se añade el nodo interno _summarize
        if self._summarize_enabled:
            graph_builder.add_node("_summarize", make_summarizer_node(self._llm, self._summarize_keep))
            graph_builder.add_edge("_summarize", END)

    def _add_edges(self, graph_builder: StateGraph) -> None:
        """
        Añade al grafo las aristas de salida de cada nodo.
        """
        for name, node in self._nodes.items():
            if isinstance(node, IntentNode):
                self._add_intent_edges(graph_builder, node)
                continue

            routes = {"END": END} # Posibles destinos del enrutador del nodo
            if self._summarize_enabled:
                routes["_summarize"] = "_summarize"
            if node.goto:
                routes[node.goto] = node.goto

            if isinstance(node, ChatbotNode) and node.tools:
                routes[f"_tools_{name}"] = f"_tools_{name}"

            # Los nodos chatbot siempre necesitan enrutador y los de acción sólo si los resúmenes están activados
            if isinstance(node, ChatbotNode) or self._summarize_enabled:
                graph_builder.add_conditional_edges(
                    name,
                    make_flow_router(node, self._summarize_enabled, self._summarize_threshold),
                    routes,
                )
            elif node.goto: # Aristas de nodos sin LLM ni resúmenes
                graph_builder.add_edge(name, node.goto)
            else:
                graph_builder.add_edge(name, END)

    def _add_intent_edges(self, graph_builder: StateGraph, node: IntentNode) -> None:
        """
        Añade al grafo las aristas de salida de un nodo intent.
        """
        destinos = {} # Diccionario con el formato {valor que devuelve el enrutador: nodo al que lleva}
        for nodo in list(node.intents.values()) + [node.default]:
            destinos[nodo] = nodo

        graph_builder.add_conditional_edges(
            node.name,
            make_intent_router(node),
            destinos,
        )

    def _add_entry_router(self, graph_builder: StateGraph) -> None:
        """
        Crea el enrutador de entrada que busca el primer nodo del flujo que tenga required_fields sin rellenar.
        """
        dict_nodos = {} # Diccionario con el formato {valor que devuelve el enrutador: nodo al que lleva}
        for name in self._nodes:
            dict_nodos[name] = name

        graph_builder.add_conditional_edges(START, make_entry_router(self._nodes, self._entry_node), dict_nodos)
