"""
Vuelve a exportar el decorador @tool de LangGraph para que el usuario lo pueda importar desde esta libreria personalizada
en lugar de tener que usar el de LangGraph (se puede hacer "from taskbot import tool").
"""

from __future__ import annotations

from langchain_core.tools import tool

__all__ = ["tool"]
