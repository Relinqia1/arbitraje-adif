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

        # 1 · recursos que la actividad implica y el descompuesto no paga.
        # Un hallazgo por verbo y recurso que falta, con todas las partidas afectadas: es la forma
        # en que se reclama (una misma omisión repetida en N unidades).
        agrupa: dict[tuple, list] = {}
        incluye: dict[str, list] = {}
        for v in f.vinculos:
            if v.estado in ("no_encontrado", "solo_texto"):
                a = acts[v.actividad_id]
                if a.verbo == "incluye":
                    incluye.setdefault(a.fuente.partida, []).append(a)
                    continue
                agrupa.setdefault((a.verbo, v.recurso_esperado, v.estado), []).append(a)
        for (verbo, recurso, estado), lst in sorted(agrupa.items()):
            partidas = list(dict.fromkeys(a.fuente.partida or c for a in lst
                                          for c in (els[a.elemento_id].partidas if a.elemento_id else [""]) if (a.fuente.partida or c)))
            sin_partida = [a for a in lst if not a.fuente.partida and not (a.elemento_id and els[a.elemento_id].partidas)]
            importe = sum(f.partidas[c].importe for c in partidas if c in f.partidas)
            pks = [p for a in lst if a.elemento_id for p in els[a.elemento_id].pks]
            ej = lst[:3]
            h = self.hallazgo(
                ctx, prefijo="C",
                titulo=(f"«{verbo}» sin {recurso} en el descompuesto · {len(partidas)} partida(s)"
                        + (f" + {len(sin_partida)} cita(s) sin partida" if sin_partida else "")
                        + (" · el texto sí lo nombra" if estado == "solo_texto" else "")),
                pieza=", ".join(sorted({els[a.elemento_id].tipo for a in lst if a.elemento_id})) or verbo,
                pks=pks[:50], ubicacion=f"{len(pks)} PK en mediciones" if pks else "",
                dice_proyecto="; ".join(f"{a.fuente.etiqueta()}: «{a.fuente.cita[:140]}»" for a in ej),
                paga_presupuesto=(f"{', '.join(partidas[:12])}{'…' if len(partidas) > 12 else ''}: el descompuesto no incluye "
                                  f"{recurso}. Importe de esas partidas: {importe:,.2f} €"
                                  + (" (el texto de la partida sí lo nombra)" if estado == "solo_texto" else "")),
                que_hacer=f"Ver si {recurso} va incluido en un material compuesto o en un auxiliar; si no, precio nuevo.",
                solidez="baja" if estado == "solo_texto" else "",
                objecion="Adif: «está incluido en el precio de la unidad»" if estado == "solo_texto" else "",
                fuentes=[a.fuente.etiqueta() for a in ej],
                pregunta=f"¿{recurso} está dentro de un material compuesto (p. ej. «kit», «conjunto») del descompuesto?")
            out.append(h)

        # 1b · el texto de la partida dice que incluye un componente y el descompuesto no lo paga
        for cod, lst in incluye.items():
            p = f.partidas[cod]
            faltan = list(dict.fromkeys(a.objeto for a in lst))
            lst = list({a.fuente.cita: a for a in lst}.values())
            e = els.get(lst[0].elemento_id)
            u, pks = ubic(e)
            h = self.hallazgo(
                ctx, prefijo="T", titulo=f"{cod}: el texto incluye {', '.join(faltan)} y el descompuesto no lo paga",
                pieza=p.resumen[:200], ubicacion=u, pks=pks,
                dice_proyecto="; ".join(f"{a.fuente.etiqueta()}: «{a.fuente.cita[:200]}»" for a in lst[:3]),
                paga_presupuesto=(f"{cod} · {p.medicion:g} {p.unidad} × {p.precio or 0:,.2f} € = {p.importe:,.2f} €. "
                                  f"Recursos: " + "; ".join(f"{r.codigo} {r.resumen[:50]} ({r.rendimiento:g})" for r in p.recursos[:10])),
                que_hacer=f"Confirmar en plano o pedido si {', '.join(faltan)} es necesario y si lo cubre otro recurso; si no, recalcular el descompuesto.",
                fuentes=[a.fuente.etiqueta() for a in lst[:3]] + [f"BC3 {cod}"],
                pregunta="¿Lo cubre un material compuesto del descompuesto o lo paga otra partida?")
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
