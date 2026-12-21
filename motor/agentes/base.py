from __future__ import annotations

from dataclasses import dataclass, field

from ..modelo import FichaProyecto
from ..registro import Hallazgo, Registro


@dataclass
class Contexto:
    """Lo que comparten todos los agentes: la ficha del proyecto y el registro de hallazgos."""
    registro: Registro
    ficha: FichaProyecto = field(default_factory=FichaProyecto)
    entradas: list[str] = field(default_factory=list)   # rutas de BC3/PDF del proyecto
    codigo: str = ""


class Agente:
    nombre = "agente"
    bloque = 0          # 0 entrada · 1 alcance · 2 norma · 3 dinero · 4 filtro · 5 obra
    FICHA = ""          # criterio en texto: qué busca, con qué, qué entrega

    def ejecutar(self, ctx: Contexto) -> list[Hallazgo]:
        raise NotImplementedError

    def revisar(self, ctx: Contexto, h: Hallazgo) -> None:
        """Se llama cuando otro bloque devuelve un hallazgo a éste. Por defecto no hace nada."""

    # utilidades
    def hallazgo(self, ctx: Contexto, prefijo: str = "H", **kw) -> Hallazgo:
        h = Hallazgo(id=ctx.registro.nuevo_id(prefijo), proyecto=ctx.ficha.codigo, agente=self.nombre,
                     bloque=self.bloque, **kw)
        return h
