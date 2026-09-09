"""
Vuelve a exportar el decorador @tool de LangGraph para que el usuario lo pueda importar desde esta libreria personalizada
en lugar de tener que usar el de LangGraph (se puede hacer "from src import tool").

También define state_tool y flag_tool que son tools para escribir en el estado del chatbot.
"""

from __future__ import annotations

from typing import Annotated, Any, Callable, List, Optional, Union

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, InjectedToolCallId, StructuredTool, tool
from langgraph.types import Command
from pydantic import Field, create_model


__all__ = ["tool", "state_tool", "flag_tool", "STATE_FIELD_KEY"]

# Clave con la que las herramientas creadas aquí anotan qué campo del estado escriben (el builder la usa para validar)
STATE_FIELD_KEY = "taskbot_state_field"


# ------------------------------------------------------
# Definición de las funciones builder
# ------------------------------------------------------
# TODO permitir tools personalizadas (o hacer más como la que ejecuta comandos en bases de datos)
def state_tool(
    field: str,
    description: str,
    name: str,
    tipo: type = str,
    options: List[Any] = [],
    validator: Optional[Callable[[Any], Optional[str]]] = None,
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
        metadata={STATE_FIELD_KEY: field},
    )


def flag_tool( # TODO pensar si quiero fusionarlo con state_tool (simplemente poniendo una opción en options)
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
        metadata={STATE_FIELD_KEY: field},
    )
