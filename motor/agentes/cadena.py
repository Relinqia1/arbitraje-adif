"""Agente de la cadena proyecto -> presupuesto -> norma.

Primer agente que escribe en el registro común. Es una regla de los bloques 1 y 3 a la vez:
para cada verbo de obra del proyecto mira si el presupuesto paga los recursos que implica y
qué requisitos normativos cuelgan de él. Los requisitos sin norma concreta quedan con
veredicto «calla» y la pregunta para el experto normativo (bloque 2).
"""
from __future__ import annotations

from ..lector.patrones import normaliza
from ..modelo import formato_pk
from ..registro import Hallazgo
from .base import Agente, Contexto


class AgenteCadena(Agente):
    nombre = "cadena"
    bloque = 1
    FICHA = """Cada verbo del proyecto (atornillar, hormigonar, tender cable...) se descompone en los
recursos que el presupuesto debería pagar y en las obligaciones de la norma sobre esa actividad.
- Recurso que nadie paga -> hallazgo (dice el proyecto / paga el presupuesto rellenos).
- Recurso que sólo nombra el texto de la partida y no paga el descompuesto -> hallazgo de solidez baja
  (Adif dirá «está incluido en el precio»): sirve para medir, no para reclamar sin más.
- Requisito de cálculo/ensayo/ubicación sin partida que lo pague -> hallazgo abierto con la pregunta
  para el experto normativo: ¿qué norma y apartado lo exige? Si la norma calla, se pide el dato.
- Elemento que los documentos dicen que se monta y ninguna partida paga -> hueco de alcance."""

    def ejecutar(self, ctx: Contexto) -> list[Hallazgo]:
        f = ctx.ficha
        out: list[Hallazgo] = []
        acts = {a.id: a for a in f.actividades}
        els = {e.id: e for e in f.elementos}

        def ubic(e):
            if not e:
                return "", []
            u = ", ".join(e.ubicaciones[:5]) or ", ".join(formato_pk(p) for p in e.pks[:5])
            return u, e.pks

        # 1 · recursos que la actividad implica y nadie paga
        agrupa: dict[tuple, list] = {}
        for v in f.vinculos:
            if v.estado in ("no_encontrado", "solo_texto"):
                a = acts[v.actividad_id]
                agrupa.setdefault((a.verbo, a.elemento_id, v.estado), []).append((a, v))
        for (verbo, eid, estado), lst in agrupa.items():
            a = lst[0][0]
            e = els.get(eid)
            recursos = sorted({v.recurso_esperado for _, v in lst})
            u, pks = ubic(e)
            partidas = ", ".join(e.partidas) if e and e.partidas else "ninguna partida asociada"
            h = self.hallazgo(
                ctx, prefijo="C", titulo=f"«{verbo}» {('en ' + e.tipo) if e else ''}: el presupuesto no paga {', '.join(recursos)}",
                pieza=e.descripcion if e else a.objeto, ubicacion=u, pks=pks,
                dice_proyecto=f"{a.fuente.etiqueta()}: «{a.fuente.cita}»",
                paga_presupuesto=(f"{partidas}: el descompuesto no incluye {', '.join(recursos)}"
                                  + (" (el texto de la partida sí lo nombra)" if estado == "solo_texto" else "")),
                que_hacer=f"Comprobar si {', '.join(recursos)} está(n) en otra partida o en medios auxiliares; si no, precio nuevo.",
                solidez="baja" if estado == "solo_texto" else "",
                objecion="Adif: «está incluido en el precio de la unidad»" if estado == "solo_texto" else "",
                fuentes=[a.fuente.etiqueta()] + ([f"BC3 {c}" for c in e.partidas] if e else []),
                pregunta="¿Lo paga otra partida o un auxiliar? Revisar descompuestos afines.")
            out.append(h)

        # 2 · requisitos normativos de las actividades sin partida que los pague
        for r in f.requisitos:
            if r.tipo not in ("calculo", "ensayo", "ubicacion"):
                continue
            clave = {"calculo": ("calculo", "dimensionado", "estudio"), "ensayo": ("ensayo", "prueba", "medicion de"),
                     "ubicacion": ("plano", "replanteo", "ubicacion")}[r.tipo]

            pagan = [p.codigo for p in f.partidas.values()
                     if any(k in normaliza(p.resumen) for k in clave)]
            if pagan:
                continue
            ejemplos = [a for a in f.actividades if a.verbo == r.aplica_a][:3]
            h = self.hallazgo(
                ctx, prefijo="N", titulo=f"{r.id}: {r.tipo} exigible a «{r.aplica_a}» sin partida",
                pieza=", ".join(sorted({els[a.elemento_id].tipo for a in ejemplos if a.elemento_id})) or r.aplica_a,
                dice_proyecto="; ".join(f"{a.fuente.etiqueta()}: «{a.fuente.cita[:120]}»" for a in ejemplos),
                exige_norma=(f"{r.norma} {r.apartado}: " if r.norma else "Plantilla de criterio (sin norma atada): ") + r.texto,
                veredicto=r.veredicto,
                paga_presupuesto=f"Ninguna partida de {r.tipo}",
                que_hacer=r.texto,
                devolver_a=2 if not r.norma else None,
                pregunta=("Experto normativo: ¿qué norma vigente, edición y apartado lo exige? "
                          "Si la norma calla, pedir el dato (plano tipo, ficha del fabricante).") if not r.norma else "",
                fuentes=[a.fuente.etiqueta() for a in ejemplos])
            out.append(h)

        # 3 · lo que se monta según los documentos y ninguna partida paga
        for e in f.elementos:
            if e.partidas or not f.partidas:
                continue
            h = self.hallazgo(
                ctx, prefijo="A", titulo=f"Hueco de alcance: {e.tipo} sin partida", pieza=e.descripcion[:200],
                ubicacion=", ".join(formato_pk(p) for p in e.pks), pks=e.pks,
                dice_proyecto="; ".join(f"{x.etiqueta()}: «{x.cita[:150]}»" for x in e.fuentes[:3]),
                paga_presupuesto="No se ha encontrado partida de este tipo de elemento",
                que_hacer="Confirmar si va en otra partida (con otro nombre) o en otro contrato; si no, partida nueva.",
                fuentes=[x.etiqueta() for x in e.fuentes[:3]],
                pregunta="¿Lo paga otra partida con otro nombre u otro contrato?")
            out.append(h)
        return out
