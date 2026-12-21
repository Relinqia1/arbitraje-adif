"""Orquestador: ejecuta los bloques en orden, los agentes de un bloque en paralelo, y
reabre los hallazgos que un bloque posterior devuelve a uno anterior."""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby

from .agentes.base import Agente, Contexto

log = logging.getLogger("motor")


class Orquestador:
    def __init__(self, agentes: list[Agente], max_vueltas: int = 3):
        self.agentes = sorted(agentes, key=lambda a: a.bloque)
        self.max_vueltas = max_vueltas
        self.estado: list[str] = []

    def _bloques(self, desde: int = 0):
        sel = [a for a in self.agentes if a.bloque >= desde]
        return [(b, list(g)) for b, g in groupby(sel, key=lambda a: a.bloque)]

    def _ejecutar_bloque(self, ctx: Contexto, bloque: int, agentes: list[Agente]):
        with ThreadPoolExecutor(max_workers=max(1, len(agentes))) as ex:
            resultados = list(ex.map(lambda a: (a, a.ejecutar(ctx)), agentes))
        for a, hs in resultados:
            for h in hs or []:
                h.historial.append(f"abierto por {a.nombre} en bloque {bloque}")
                if not h.campos_vacios():
                    h.estado = "completo"
                ctx.registro.guardar(h)
            self.estado.append(f"bloque {bloque} · {a.nombre}: {len(hs or [])} hallazgo(s)")
            log.info(self.estado[-1])

    def ejecutar(self, ctx: Contexto) -> Contexto:
        bloques_presentes = {a.bloque for a in self.agentes}
        for b, ags in self._bloques():
            self._ejecutar_bloque(ctx, b, ags)
            # Devoluciones: un hallazgo con devolver_a apunta a un bloque <= actual.
            for _ in range(self.max_vueltas):
                devueltos = [h for h in ctx.registro.devueltos()
                             if h.devolver_a is not None and h.devolver_a <= b and h.devolver_a in bloques_presentes]
                if not devueltos:
                    break
                for h in devueltos:
                    destino = h.devolver_a
                    h.devolver_a = None
                    h.bloque = destino
                    h.historial.append(f"devuelto al bloque {destino}")
                    for a in self.agentes:
                        if a.bloque == destino:
                            a.revisar(ctx, h)
                    ctx.registro.guardar(h)
        # Un hallazgo devuelto a un bloque que aún no existe queda esperando en ese bloque.
        for h in ctx.registro.devueltos():
            if h.devolver_a not in bloques_presentes:
                h.historial.append(f"espera al bloque {h.devolver_a} (sin agente todavía)")
                h.bloque = h.devolver_a
                ctx.registro.guardar(h)
        return ctx
