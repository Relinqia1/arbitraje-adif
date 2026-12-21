"""Agentes. Cada uno: ficha de criterio (FICHA), reglas (ejecutar) y pruebas en motor/tests."""
from .base import Agente, Contexto  # noqa: F401
from .lector import AgenteLector  # noqa: F401
from .cadena import AgenteCadena  # noqa: F401

def por_defecto() -> list:
    return [AgenteLector(), AgenteCadena()]
