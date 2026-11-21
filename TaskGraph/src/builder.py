"""
TaskBotBuilder: se declaran el modelo, el estado y los nodos. build() monta el StateGraph de LangGraph.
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

load_dotenv()  # para las API Keys del .env


def _build_llm(
    model: str | BaseChatModel,
    provider: str = "groq",
    api_key: str = "",
    temperature: float = 0.0,
) -> BaseChatModel:
    # Si ya es un modelo de LangChain se usa sin modificarlo
    if isinstance(model, BaseChatModel):
        return model

    kwargs = {"model": model, "temperature": temperature}
    if api_key: # sin api_key se busca en las variables de entorno
        kwargs["api_key"] = api_key

    # Imports dentro para que sólo haga falta instalar el paquete del proveedor que se usa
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

    raise ValueError(f"'{provider}' no soportado como proveedor. ")


class TaskBotBuilder:
    """
    Todos los métodos devuelven self para poder encadenarlos
    """

    def __init__(
        self,
        model: str | BaseChatModel,
        provider: str = "groq",
        api_key: str = "",
        temperature: float = 0.0,
    ):
        """
        Args:
            model: nombre del modelo o un BaseChatModel ya creado.
            provider: groq, openai o anthropic.
            api_key: si se deja vacía se lee de la variable de entorno del proveedor.
        """
        self._llm = _build_llm(model, provider, api_key, temperature)

        self._nodes: Dict[str, Any] = {} # en orden de inserción
        self._state_fields: List[str] = []
        self._entry_node = ""

        self._summarize_enabled = False
        self._summarize_threshold = 6
        self._summarize_keep = 4
        self._sqlite_path: Optional[str] = None

    def with_state(self, *fields: str) -> "TaskBotBuilder":
        """
        Declara los campos extra del estado (además de messages y summary).
        No pueden llamarse messages ni summary, ni empezar por "_".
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
        Cuando hay más de threshold mensajes se resumen todos menos los keep últimos.
        Si keep >= threshold los resúmenes quedan desactivados.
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
        """Guarda las conversaciones en SQLite para que no se pierdan al cerrar el programa."""
        self._sqlite_path = db_path
        return self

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
            prompt: prompt de sistema del nodo.
            required_fields: cuando todos estos campos del estado tienen valor se pasa a goto.
            sets: se escriben en el estado cada vez que se pasa por el nodo.
            knowledge: base de conocimiento en la que se busca antes de responder.
            knowledge_top_k: cuántos documentos se recuperan.
            parallel_tool_calls: ponerlo a False si dos tools pueden escribir el mismo campo (si se llaman a la vez LangGraph lanza InvalidUpdateError).
            clear_intent: intent nodes cuyo proceso sticky se borra al pasar por aquí.
            entry: marca el nodo como entrada (si no hay ninguno es el primero que se añade).

        Raises:
            ValueError: si hay required_fields sin goto o knowledge_top_k < 1.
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
        Nodo que ejecuta una función sin LLM.

        Args:
            action: recibe el estado y devuelve el texto con el que responde el nodo ("" para no responder).
            resets: {campo: valor} que se escriben en el estado después de la acción.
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
        Nodo que clasifica el último mensaje y lo manda al nodo de esa intención.

        Args:
            intents: {intención: nodo}.
            default: nodo para los mensajes que no encajan en ninguna intención.
            prompt: lo que recibe el LLM para saber qué significa cada intención.
            sticky_intentions: intenciones que se recuerdan entre mensajes.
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
        Usa otro TaskBot como nodo, le pasa el último mensaje del usuario y devuelve su respuesta.
        El subchatbot tiene su propio estado y no ve el del padre.
        Como usa el mismo thread_id, no puede compartir con el padre el archivo de with_sqlite_memory.
        """
        self._register_node(BotNode(
            name=name,
            bot=bot,
            goto=goto,
            clear_intent=clear_intent,
        ), entry)
        return self

    def build(self) -> TaskBot:
        """
        Valida la definición y compila el grafo.

        Raises:
            ValueError: si hay problemas en la definición del chatbot.
        """
        if not self._nodes:
            raise ValueError("El chatbot no tiene nodos.")

        self._validate()

        # Campos internos de los intent nodes
        campos_internos = []
        for name, node in self._nodes.items():
            if isinstance(node, IntentNode):
                campos_internos.append(f"{INTENT_PREFIX}{name}")
                if node.sticky_intentions:
                    campos_internos.append(f"{PROCESS_PREFIX}{name}")

        graph_builder = StateGraph(build_state_schema(self._state_fields + campos_internos, self._summarize_enabled))

        self._add_nodes(graph_builder)
        self._add_edges(graph_builder)
        self._add_entry_router(graph_builder)

        if self._sqlite_path is not None:
            connection = sqlite3.connect(self._sqlite_path, check_same_thread=False)
            checkpointer = SqliteSaver(connection)
        else:
            connection = None
            checkpointer = MemorySaver()

        compiled = graph_builder.compile(checkpointer=checkpointer)
        return TaskBot(compiled, connection=connection)

    # ------------------------------------------------------
    # Validación y montaje del grafo
    # ------------------------------------------------------

    def _register_node(self, node: Any, entry: bool) -> None:
        if not node.name:
            raise ValueError("El nombre del nodo está vacío.")

        # Los nombres con "_" son internos
        if node.name.startswith("_"):
            raise ValueError(f"El nombre de nodo '{node.name}' no es válido porque empieza por '_'.")

        if node.name in self._nodes:
            raise ValueError(f"Ya hay un nodo llamado '{node.name}'.")

        self._nodes[node.name] = node

        if entry or not self._entry_node:
            self._entry_node = node.name

    def _validate(self) -> None:
        for name, node in self._nodes.items():
            if node.goto and node.goto not in self._nodes:
                raise ValueError(f"El nodo '{name}' salta a '{node.goto}', que no está declarado.")

            if isinstance(node, ChatbotNode):
                self._check_reg_fields(node.required_fields, f"required_fields del nodo '{name}'")
                self._check_reg_fields(node.sets, f"sets del nodo '{name}'")
                self._check_dup_name_tools(node.tools, name)

            if isinstance(node, ActionNode):
                self._check_reg_fields(node.resets, f"resets del nodo '{name}'")

            if isinstance(node, IntentNode):
                self._check_intent_node(node)
            else:
                for intent_node in node.clear_intent:
                    if not isinstance(self._nodes.get(intent_node), IntentNode):
                        raise ValueError(f"El nodo '{name}' tiene en clear_intent a '{intent_node}', que no es un nodo de intención registrado.")

        self._check_reachable()

    def _next_nodes(self, node: Any) -> List[str]:
        if isinstance(node, IntentNode):
            return list(node.intents.values()) + [node.default]
        if node.goto:
            return [node.goto]
        return []

    def _check_reachable(self) -> None:
        # Comprueba que todos los nodos son alcanzables.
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
        for campo in fields:
            if campo in FIXED_FIELDS:
                raise ValueError(f"El campo '{campo}' de {contexto} está reservado.")

            if campo not in self._state_fields:
                raise ValueError(f"El campo '{campo}' de {contexto} no está declarado. ")

    def _check_dup_name_tools(self, tools: List[BaseTool], node_name: str) -> None:
        nombres = []
        for herramienta in tools:
            if herramienta.name in nombres:
                raise ValueError(f"El nodo '{node_name}' tiene dos tools llamadas '{herramienta.name}'.")
            nombres.append(herramienta.name)

    def _check_intent_node(self, node: IntentNode) -> None:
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
        for name, node in self._nodes.items():
            if isinstance(node, ChatbotNode):
                llm = self._llm
                if node.tools:
                    llm = self._llm.bind_tools(node.tools, parallel_tool_calls=node.parallel_tool_calls)

                graph_builder.add_node(name, make_chatbot_node(node, llm, self._llm))

                # Cada chatbot con tools tiene su propio ToolNode, vuelve siempre al chatbot
                if node.tools:
                    graph_builder.add_node(f"_tools_{name}", ToolNode(tools=node.tools))
                    graph_builder.add_edge(f"_tools_{name}", name)

            elif isinstance(node, IntentNode):
                graph_builder.add_node(name, make_intent_node(node, self._llm))

            elif isinstance(node, BotNode):
                graph_builder.add_node(name, make_bot_node(node))

            else:
                graph_builder.add_node(name, make_action_node(node))

        if self._summarize_enabled:
            graph_builder.add_node("_summarize", make_summarizer_node(self._llm, self._summarize_keep))
            graph_builder.add_edge("_summarize", END)

    def _add_edges(self, graph_builder: StateGraph) -> None:
        for name, node in self._nodes.items():
            if isinstance(node, IntentNode):
                self._add_intent_edges(graph_builder, node)
                continue

            routes = {"END": END}
            if self._summarize_enabled:
                routes["_summarize"] = "_summarize"
            if node.goto:
                routes[node.goto] = node.goto

            if isinstance(node, ChatbotNode) and node.tools:
                routes[f"_tools_{name}"] = f"_tools_{name}"

            # Un action node sin resúmenes siempre va al mismo nodo
            if isinstance(node, ChatbotNode) or self._summarize_enabled:
                graph_builder.add_conditional_edges(
                    name,
                    make_flow_router(node, self._summarize_enabled, self._summarize_threshold),
                    routes,
                )
            elif node.goto:
                graph_builder.add_edge(name, node.goto)
            else:
                graph_builder.add_edge(name, END)

    def _add_intent_edges(self, graph_builder: StateGraph, node: IntentNode) -> None:
        destinos = {}
        for nodo in list(node.intents.values()) + [node.default]:
            destinos[nodo] = nodo

        graph_builder.add_conditional_edges(
            node.name,
            make_intent_router(node),
            destinos,
        )

    def _add_entry_router(self, graph_builder: StateGraph) -> None:
        dict_nodos = {}
        for name in self._nodes:
            dict_nodos[name] = name

        graph_builder.add_conditional_edges(START, make_entry_router(self._nodes, self._entry_node), dict_nodos)
