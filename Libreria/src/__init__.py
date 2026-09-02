"""
Este archivo sirve para hacer que la carpeta taskbot sea un archivo importable y es el punto de entrada público de taskbot como librería.
"""

# Importación de las clases desde los archivos donde están definidas
from .bot import TaskBot
from .builder import TaskBotBuilder
from .tools import tool

__all__ = ["TaskBot", "TaskBotBuilder", "tool"] #Lista de lo que se importa al hacer "from taskbot import *"
__version__ = "0.1.0"