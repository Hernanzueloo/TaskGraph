"""
Tools predefinidas de TaskGraph:
- tool_save / tool_set: escriben en el estado del chatbot.
- tool_sql: ejecuta un comando SQL en una base de datos SQLite.
- tool_search: busca en internet con Tavily.
- tool_custom: para crear una tool personalizada.
"""

from __future__ import annotations

import inspect
import sqlite3
from pathlib import Path
from typing import Annotated, Any, Callable, List, Optional, Union

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, InjectedToolCallId, StructuredTool, tool
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from pydantic import Field, create_model


__all__ = ["tool", "tool_save", "tool_set", "tool_sql", "tool_search", "tool_custom"]

VALID_SQL_COMMANDS = ("SELECT", "INSERT", "UPDATE", "DELETE")

# Número máximo de resultados impuesto por Tavily que puede devolver una tool_search
MAX_SEARCH_RESULTS = 20


def tool_save(
    field: str,
    description: str,
    name: str,
    tipo: type = str,
    options: List[Any] = [],
    validator: Optional[Callable[[Any], str]] = None,
) -> BaseTool:
    """
    Crea una tool con la que el LLM guarda un valor en field.

    Args:
        description: la lee el LLM para saber cuándo usarla y qué valor pasar.
        tipo: tipo de dato del valor.
        options: si está definida sólo se aceptan estos valores.
        validator: recibe el valor y devuelve "" si es válido o el mensaje de error para el LLM.
    """
    # tool_call_id lo inyecta LangGraph.
    args_schema = create_model(
        f"{name}_args",
        value=(tipo, Field(description=description)),
        tool_call_id=(Annotated[str, InjectedToolCallId], Field(default="")),
    )

    def _guardar(value: Any, tool_call_id: str = "") -> Union[Command, str]:
        if options and value not in options:
            return (f"{value} no es un valor válido para '{field}'. ")

        if validator is not None:
            error = validator(value)
            if error:
                return error

        # Para escribir en el estado hay que devolver un Command con el ToolMessage de respuesta
        texto = f"Se ha guardado que '{field}' es {value}."
        return Command(update={
            field: value,
            "messages": [ToolMessage(content=texto, tool_call_id=tool_call_id)],
        })

    return StructuredTool.from_function(
        func=_guardar,
        name=name,
        description=description,
        args_schema=args_schema,
    )


def tool_set(
    field: str,
    description: str,
    name: str,
    value: Any = True,
) -> BaseTool:
    """
    Como tool_save pero el valor es fijo y el LLM llama a la tool sin argumentos.
    """
    args_schema = create_model(
        f"{name}_args",
        tool_call_id=(Annotated[str, InjectedToolCallId], Field(default="")),
    )

    def _guardar(tool_call_id: str = "") -> Command:
        texto = f"Se ha guardado que '{field}' es {value}."
        return Command(update={
            field: value,
            "messages": [ToolMessage(content=texto, tool_call_id=tool_call_id)],
        })

    return StructuredTool.from_function(
        func=_guardar,
        name=name,
        description=description,
        args_schema=args_schema,
    )


def tool_sql(
    database: Path,
    query: str,
    variables: List[str],
    description: str,
    name: str,
    rows: int = 5,
) -> BaseTool:
    """
    Crea una tool que ejecuta una query en una base de datos SQLite. El LLM sólo rellena las variables.

    Args:
        query: SELECT, INSERT, UPDATE o DELETE con un "?" por cada variable.
        variables: nombres de los argumentos que rellena el LLM en el orden de los "?".
        rows: máximo de filas que se devuelven en un SELECT.
    """
    error_msg = ""  # Mensaje de error
    command = query.strip()
    if not command.upper().startswith(VALID_SQL_COMMANDS):
        error_msg = f"Error: la query no es de estos tipos: {', '.join(VALID_SQL_COMMANDS)}."

    args_dict = {}
    for variable in variables:
        args_dict[variable] = (str, Field(description=f"Valor de '{variable}' para la query."))

    args_schema = create_model(f"{name}_args", **args_dict)

    def _ejecutar_SQL(**argumentos: str) -> str:
        if error_msg:
            return error_msg

        valores_vars = tuple(argumentos[variable] for variable in variables)

        try:
            conexion = sqlite3.connect(database)
            cursor = conexion.cursor()

            cursor.execute(command, valores_vars)

            if command.upper().startswith("SELECT"):
                resultado = str(cursor.fetchmany(rows))
            else:
                conexion.commit()
                resultado = f"Comando ejecutado, se han modificado {cursor.rowcount} fila(s)."

            conexion.close()
            return resultado

        except Exception as e:
            return f"Error al ejecutar el comando: {str(e)}"

    return StructuredTool.from_function(
        func=_ejecutar_SQL,
        name=name,
        description=description,
        args_schema=args_schema,
    )


def tool_search(
    description: str,
    name: str,
    max_results: int = 3,
    include_domains: List[str] = [],
) -> BaseTool:
    """
    Crea una tool para buscar en internet con Tavily (hace falta TAVILY_API_KEY).
    Si include_domains está definida sólo se busca en esos dominios.
    """
    error_msg = ""
    if not 1 <= max_results <= MAX_SEARCH_RESULTS:
        error_msg = f"Error: max_results tiene que estar entre 1 y {MAX_SEARCH_RESULTS}."

    # Import de tavily sólo si se usa esta tool
    from tavily import TavilyClient

    cliente_tavily = TavilyClient()

    args_schema = create_model(
        f"{name}_args",
        busqueda=(str, Field(description="Consulta que se va a buscar en internet.")),
    )

    def _buscar(busqueda: str) -> str:
        if error_msg:
            return error_msg

        try:
            respuesta = cliente_tavily.search(
                busqueda,
                max_results=max_results,
                include_domains=include_domains,
            )

            paginas = []
            for pagina in respuesta["results"]:
                paginas.append(f"Título: {pagina['title']}\nURL: {pagina['url']}\nContenido: {pagina['content']}")

            if not paginas:
                return f"No se ha encontrado ninguna página para: {busqueda}."

            return "\n\n".join(paginas)

        except Exception as e:
            return f"Error al buscar en internet: {str(e)}"

    return StructuredTool.from_function(
        func=_buscar,
        name=name,
        description=description,
        args_schema=args_schema,
    )


def tool_custom(
    func: Callable,
    description: str,
    name: str,
    field: str = "",
) -> BaseTool:
    """
    Convierte una función en tool. Los parámetros tienen que estar tipados.

    Si la función tiene un parámetro llamado state, recibe el estado del chatbot.
    Si se indica field, lo que devuelve la función se guarda en ese campo del estado.
    """
    args_dict = {}
    usa_estado = False

    for nombre, parametro in inspect.signature(func).parameters.items():
        if nombre == "state":
            usa_estado = True
            continue

        tipo = parametro.annotation
        args_dict[nombre] = (tipo, Field(description=f"Valor de '{nombre}' para la herramienta."))

    # state y tool_call_id los inyecta LangGraph
    if usa_estado:
        args_dict["state"] = (Annotated[dict, InjectedState], Field(default=None))

    if field:
        args_dict["tool_call_id"] = (Annotated[str, InjectedToolCallId], Field(default=""))

    args_schema = create_model(f"{name}_args", **args_dict)

    def _ejecutar(**argumentos: Any) -> Union[Command, str]:
        tool_call_id = argumentos.pop("tool_call_id", "")

        try:
            resultado = func(**argumentos)
        except Exception as e:
            return f"Error al ejecutar la herramienta: {str(e)}"

        if not field:
            return str(resultado)

        texto = f"Se ha guardado que '{field}' es {resultado}."
        return Command(update={
            field: resultado,
            "messages": [ToolMessage(content=texto, tool_call_id=tool_call_id)],
        })

    return StructuredTool.from_function(
        func=_ejecutar,
        name=name,
        description=description,
        args_schema=args_schema,
    )
