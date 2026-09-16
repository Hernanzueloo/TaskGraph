"""
Vuelve a exportar el decorador @tool de LangGraph para que el usuario lo pueda importar desde esta libreria personalizada
en lugar de tener que usar el de LangGraph (se puede hacer "from src import tool").

También define tool_save y tool_set que son tools para escribir en el estado del chatbot, tool_sql que es una tool para ejecutar un comando SQL en una base de datos SQLite, tool_search que es una tool para buscar información en internet con Tavily y tool_custom que permite al usuario definir una tool personalizada.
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

# Comandos que puede ejecutar una tool_sql
VALID_SQL_COMMANDS = ("SELECT", "INSERT", "UPDATE", "DELETE")

# Número máximo de resultados impuesto por Tavily que puede devolver una tool_search
MAX_SEARCH_RESULTS = 20


# ------------------------------------------------------
# Definición de las funciones builder
# ------------------------------------------------------
def tool_save(
    field: str,
    description: str,
    name: str,
    tipo: type = str,
    options: List[Any] = [],
    validator: Optional[Callable[[Any], str]] = None,
) -> BaseTool:
    """
    Siguiendo el patrón Factory, es el builder que crea la tool para almacenar datos en el estado.
    El campo NO puede llamarse "tool_call_id".

    Args:
        field (str): nombre del campo en el que se guarda el valor.
        description (str): descripción de la herramienta para que el LLM sepa usarla.
        name (str): nombre de la herramienta.
        tipo (type): tipo del valor a guardar.
        options (List[Any]): opciones admitidas para el valor (por si sólo se quieren opciones limitadas).
        validator (Callable): función encargada de validar el valor.

    Returns:
        BaseTool: herramienta lista para añadirla a un nodo.
    """
    # Definimos el esquema de argumentos de la herramienta
    args_schema = create_model(
        f"{name}_args",
        value=(tipo, Field(description=description)),
        tool_call_id=(Annotated[str, InjectedToolCallId], Field(default="")),
    )

    def _guardar(value: Any, tool_call_id: str = "") -> Union[Command, str]:
        if options and value not in options: # Comprobamos que el valor sea uno de los admitidos
            return (f"{value} no es un valor válido para '{field}'. ")

        # Comprobamos que el validator apruebe el valor
        if validator is not None:
            error = validator(value)
            if error:
                return error

        # Comando para modificar campo + guardar mensaje de éxito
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
    Siguiendo el patrón Factory, es el builder que crea la tool para guardar un valor fijo en un campo del estado.
    El campo NO puede llamarse "tool_call_id".

    Args:
        field (str): nombre del campo en el que se guarda el valor.
        description (str): descripción de la herramienta para que el LLM sepa usarla.
        name (str): nombre de la herramienta.
        value (Any): valor que se guarda en el campo.

    Returns:
        BaseTool: herramienta lista para añadirla a un nodo.
    """
    # Definimos el esquema de argumentos de la herramienta (esta tool se llama sin parámetros)
    args_schema = create_model(
        f"{name}_args",
        tool_call_id=(Annotated[str, InjectedToolCallId], Field(default="")),
    )

    def _guardar(tool_call_id: str = "") -> Command:
        # Comando para modificar campo + guardar mensaje de éxito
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
    Siguiendo el patrón Factory, es el builder que crea la tool para ejecutar un comando SQL (de tipo SELECT, INSERT, UPDATE o DELETE) en una base de datos SQLite.
    Sólo devuelve el resultado del comando.

    Args:
        database (Path): archivo de la base de datos SQLite sobre la que se ejecuta el comando.
        query (str): comando de SQL que se va a ejecutar con un "?" por cada variable.
        variables (List[str]): nombres en orden de las variables del comando que se van a sustituir por los "?".
        description (str): descripción de la herramienta para que el LLM sepa usarla.
        name (str): nombre de la herramienta.
        rows (int): número de filas del resultado que se devuelven como máximo (sólo si query es un SELECT).

    Returns:
        BaseTool: herramienta lista para añadirla a un nodo.
    """
    error_msg = "" # Mensaje de error
    # Comprobamos que el comando sea del tipo permitido
    command = query.strip()
    if not command.upper().startswith(VALID_SQL_COMMANDS):
        error_msg = f"Error: la query no es de estos tipos: {', '.join(VALID_SQL_COMMANDS)}."

    # Definimos el esquema de argumentos de la herramienta
    args_dict = {}
    for variable in variables:
        args_dict[variable] = (str, Field(description=f"Valor de '{variable}' para la query."))

    args_schema = create_model(f"{name}_args", **args_dict)

    def _ejecutar_SQL(**argumentos: str) -> str:
        if error_msg: # Si hay algún error con el comando
            return error_msg

        valores_vars = tuple(argumentos[variable] for variable in variables) # El orden de los valores en valores_vars es en el que se pasaron las variables

        try:
            conexion = sqlite3.connect(database)
            cursor = conexion.cursor()

            cursor.execute(command, valores_vars)

            if command.upper().startswith("SELECT"): # Si es un SELECT se devuelve el resultado
                resultado = str(cursor.fetchmany(rows))
            else: # Si no es un SELECT se devuelven cuántas filas han cambiado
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
    Siguiendo el patrón Factory, es el builder que crea la tool para buscar información en internet con Tavily.
    En la variable de entorno TAVILY_API_KEY hay que tener una API Key de Tavily.

    Args:
        description (str): descripción de la herramienta para que el LLM sepa usarla.
        name (str): nombre de la herramienta.
        max_results (int): número de páginas que se devuelven como máximo.
        include_domains (List[str]): si no se deja vacía, la búsqueda se limita a esos dominios.

    Returns:
        BaseTool: herramienta lista para añadirla a un nodo.
    """
    error_msg = "" # Mensaje de error
    # Comprobamos que el número de páginas pedidas esté entre 1 y MAX_SEARCH_RESULTS
    if not 1 <= max_results <= MAX_SEARCH_RESULTS:
        error_msg = f"Error: max_results tiene que estar entre 1 y {MAX_SEARCH_RESULTS}."

    # Se pone el import aquí para que sólo sea necesario tener la librería instalada si se usa esta tool
    from tavily import TavilyClient

    cliente_tavily = TavilyClient() # Lee la API Key de la variable de entorno TAVILY_API_KEY

    # Definimos el esquema de argumentos de la herramienta
    args_schema = create_model(
        f"{name}_args",
        busqueda=(str, Field(description="Consulta que se va a buscar en internet.")),
    )

    def _buscar(busqueda: str) -> str:
        if error_msg: # Si hay algún error con max_results
            return error_msg

        try:
            respuesta = cliente_tavily.search(
                busqueda,
                max_results=max_results,
                include_domains=include_domains,
            )

            # Guardamos el título, enlace y fragmento relevante de cada página
            paginas = []
            for pagina in respuesta["results"]:
                paginas.append(f"Título: {pagina['title']}\nURL: {pagina['url']}\nContenido: {pagina['content']}")

            if not paginas: # Si no se ha encontrado ninguna página para la búsqueda dada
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
    Siguiendo el patrón Factory, es el builder que crea una tool a partir de una función (los parámetros deben estar tipados).
    Si la función declara un parámetro llamado "state" recibe el estado del chatbot.
    func NO puede tener parámetros llamados "tool_call_id" ni "state".

    Args:
        func (Callable): función que ejecuta la herramienta.
        description (str): descripción de la herramienta para que el LLM sepa usarla.
        name (str): nombre de la herramienta.
        field (str): nombre del campo del estado en el que se guarda el retorno de la función.

    Returns:
        BaseTool: herramienta lista para añadirla a un nodo.
    """
    args_dict = {}
    usa_estado = False

    for nombre, parametro in inspect.signature(func).parameters.items(): # Definimos el esquema de argumentos de la herramienta a partir de la firma de la función
        if nombre == "state": # Comprobamos si se usa state como argumento
            usa_estado = True
            continue

        tipo = parametro.annotation # Obtenemos el tipo del parámetro
        args_dict[nombre] = (tipo, Field(description=f"Valor de '{nombre}' para la herramienta."))

    if usa_estado:
        args_dict["state"] = (Annotated[dict, InjectedState], Field(default=None)) # Se añade la anotación InjectedState al tipo de dato porque el estado lo inyecta LangGraph (no los rellena el LLM)

    if field: # Guardamos el tool_call_id si se va a escribir en el estado
        args_dict["tool_call_id"] = (Annotated[str, InjectedToolCallId], Field(default="")) # Se añade la anotación InjectedToolCallId al tipo de dato porque el tool_call_id lo inyecta LangGraph (no los rellena el LLM)

    args_schema = create_model(f"{name}_args", **args_dict)

    def _ejecutar(**argumentos: Any) -> Union[Command, str]:
        tool_call_id = argumentos.pop("tool_call_id", "") # Se saca tool_call_id porque no es un argumento de func

        try:
            resultado = func(**argumentos)
        except Exception as e:
            return f"Error al ejecutar la herramienta: {str(e)}"

        if not field: # Si no hay que escribir en el estado
            return str(resultado)

        # Se devuelve el comando para escribir en field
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
