from __future__ import annotations

from ..lector import leer_proyecto
from .base import Agente, Contexto


class AgenteLector(Agente):
    nombre = "lector"
    bloque = 0
    FICHA = """Convierte el proyecto en datos: alcance (líneas, tramos, PK), partidas con descompuesto
y medición, elementos que se montan con su ubicación, verbos de obra con su cita, normas citadas
con edición. No juzga: deja avisos de lo que no ha podido leer (páginas escaneadas, BC3 sin raíz)."""

    def ejecutar(self, ctx: Contexto):
        ctx.ficha = leer_proyecto(ctx.entradas, codigo=ctx.codigo)
        ctx.registro.guardar_ficha(ctx.ficha)
        return []
