"""
En este archivo se define la clase TaskBotBuilder que sirve para construir un objeto de tipo TaskBot siguiendo el patrón Factory.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from .bot import GraphState, TaskBot, make_chatbot_node, make_router, make_summarizer_node

DEFAULT_SYSTEM_PROMPT = "Eres un asistente útil." # Prompt del sistema por defecto
load_dotenv()  # Lo usamos para cargar la API Key desde el archivo .env

# ------------------------------------------------------
# Función auxiliar para construir el LLM
# ------------------------------------------------------

def _build_llm(
    model: str | BaseChatModel,
    provider: str = "groq", # Groq es el proveedor por defecto
    api_key: Optional[str] = None,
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
    raise ValueError(
        f"'{provider}' no soportado como proveedor. "
    )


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
        api_key: Optional[str] = None,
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

        # Almacenamos las características del agente
        self._system_prompt = SystemMessage(content=DEFAULT_SYSTEM_PROMPT)
        self._tools: List[BaseTool] = []                        # El usuario debe vincular las tools con add_tools.
        self._summarize_enabled = False                         # Por defecto no se resumen mensajes.
        self._summarize_threshold = 6                           # Por defecto se empieza a resumir a partir de 6 (si sea activan los resúmenes).
        self._summarize_keep = 4                                # Por defecto cada vez que se resumese mantiene 4 mensajes en memoria (si sea activan los resúmenes).
        self._checkpointer = MemorySaver()                      # Por defecto no hay persistencia en disco.
        self._connection: Optional[sqlite3.Connection] = None   # Conexión con la bd donde se guarda la memoria.

    def with_system_prompt(self, system_prompt: str) -> "TaskBotBuilder":
        """
        Modificar el prompt inicial en el que se definen las funciones y reglas del bot.

        Args:
            system_prompt: prompt donde se definen las funciones y reglas del bot.
        """
        self._system_prompt = SystemMessage(content=system_prompt)
        return self

    def add_tools(self, tools: List[BaseTool]) -> "TaskBotBuilder":
        """
        Añade una lista de tools al repertorio del agente.

        Args:
            tools: lista de tools (funciones con el decorador @tool).
        """
        self._tools.extend(tools)
        return self

    def with_summarization(self, threshold: int = 6, keep: int = 4) -> "TaskBotBuilder":
        """
        Activa el mecanismo de resumen de mensajes.

        Args:
            threshold: número de mensajes a partir del cual se empieza a resumir.
            keep: número de mensajes que se mantienen en memoria tras resumir (si es mayor o igual que threshold no se resumirá).
        """
        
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
        self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._checkpointer = SqliteSaver(self._connection)
        return self

    def build(self) -> TaskBot:
        """
        Crea el objeto TaskBot con las características definidas.

        Returns:
            TaskBot: objeto de la clase TaskBot listo para interactuar con el usuario.
        """
        # Añade las tools al modelo
        llm_with_tools = self._llm
        if self._tools:
            llm_with_tools = self._llm.bind_tools(self._tools)
        graph_builder = StateGraph(GraphState) # Inicializa el grafo

        # Añade el nodo principal
        graph_builder.add_node("chatbot", make_chatbot_node(llm_with_tools, self._system_prompt))
        graph_builder.add_edge(START, "chatbot")

        routes = {"END": END} # Diccionario con los posibles destinos para el enrutador

        # Si hay tools, se añade el nodo para usarlas y los edges
        if self._tools:
            graph_builder.add_node("tools", ToolNode(tools=self._tools))
            graph_builder.add_edge("tools", "chatbot")
            routes["tools"] = "tools"

        # Si los resúmenes están activados, se añade el nodo para resumir y los edges
        if self._summarize_enabled:
            graph_builder.add_node(
                "summarize", make_summarizer_node(self._llm, self._summarize_keep)
            )
            graph_builder.add_edge("summarize", END)
            routes["summarize"] = "summarize"

        # Añade el nodo enrutador con las características del modelo (controla el flujo de ejecución al acabar el nodo principal)
        router = make_router(
            tools_enabled=bool(self._tools),
            summarize_enabled=self._summarize_enabled,
            threshold=self._summarize_threshold,
        )
        graph_builder.add_conditional_edges("chatbot", router, routes)

        # Compilamos el grafo añadiendo el gestor de persistencia y lo devolvemos en un objeto TaskBot
        compiled = graph_builder.compile(checkpointer=self._checkpointer)
        return TaskBot(compiled, connection=self._connection)