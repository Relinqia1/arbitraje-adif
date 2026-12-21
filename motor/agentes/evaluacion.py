"""Agente NoBo-DeBo-AsBo · versión 0 (reglas de criterio, sin IA).

Para cada punto de una matriz de evaluación dice: de qué tema es, qué evidencia hará falta para
cerrarlo, quién la produce y qué partida del presupuesto paga ese trabajo. Su respuesta se compara
con lo que pasó de verdad (respuesta y resolución del registro) para medir cuánto sabe: motor/examen.py.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache

from ..lector import patrones
from ..lector.matrices import EVIDENCIAS, PuntoEvaluacion, evidencias

NOMBRES_EVIDENCIA = {
    "declaracion_conformidad": "declaración/certificado de conformidad de los equipos",
    "condiciones_uso": "condiciones de uso y limitaciones del producto",
    "subset": "cumplimiento de SUBSET (p. ej. 091)",
    "sil": "SIL de los equipos",
    "mantenimiento": "plan / documentación de mantenimiento",
    "ppi_series": "PPI de instalación con números de serie",
    "acopios": "acopios y trazabilidad de componentes",
    "pruebas": "protocolos e informes de pruebas",
    "planos_asbuilt": "planos as-built / tira de vía",
    "perfil_gradientes": "perfil de gradientes / declividades",
    "dvi_previo": "DVI o evaluación previa de diseño",
    "analisis_riesgos": "análisis de riesgos / registro de peligros / caso de seguridad",
    "cem": "ensayos o justificación de compatibilidad electromagnética",
}


@lru_cache(maxsize=None)
def _criterio() -> dict:
    return json.loads((patrones.CONOCIMIENTO / "evaluacion.json").read_text(encoding="utf-8"))["temas"]


@dataclass
class Respuesta:
    temas: list[str] = field(default_factory=list)
    evidencias: list[str] = field(default_factory=list)
    quien: str = ""
    partidas: list[str] = field(default_factory=list)   # "CODIGO resumen"
    aplica: bool = True
    texto: str = ""


def responder(p: PuntoEvaluacion, partidas: dict | None = None) -> Respuesta:
    t = patrones.normaliza(" ".join([p.requisito, p.titulo, p.descripcion[:1500], p.evidencia_pedida[:1500]]))
    crit = _criterio()
    temas = [k for k, v in crit.items() if any(w in t for w in v["palabras"])]
    r = Respuesta(temas=temas)
    if "no_aplica" in temas and len(temas) <= 2:
        r.aplica = False
        r.texto = "Probablemente no aplica al alcance (requisito de a bordo o fuera del ámbito); confirmar con la declaración de alcance."
        return r
    ev = []
    for k in temas:
        ev += crit[k]["evidencias"]
    ev += [e for e in evidencias(PuntoEvaluacion(archivo="", hoja="", evidencia_pedida=p.evidencia_pedida,
                                                 descripcion=p.descripcion, organismo=p.organismo))]
    r.evidencias = list(dict.fromkeys(ev))
    r.quien = " · ".join(dict.fromkeys(crit[k]["quien"] for k in temas if crit[k]["quien"] != "—"))
    if partidas:
        claves = list(dict.fromkeys(w for k in temas for w in crit[k]["partidas"]))
        for cod, pa in partidas.items():
            txt = patrones.normaliza(pa.resumen + " " + " ".join(pa.capitulo))
            if any(w in txt for w in claves):
                r.partidas.append(f"{cod} {pa.resumen[:60]} ({pa.importe:,.0f} €)")
        r.partidas = r.partidas[:6]
    if not temas:
        r.texto = "No reconozco el tema: me falta criterio para este punto."
    else:
        r.texto = ("Para cerrarlo hará falta: " + "; ".join(NOMBRES_EVIDENCIA.get(e, e) for e in r.evidencias)
                   + (f". Lo produce: {r.quien}." if r.quien else ".")
                   + (" Partidas que pagan ese trabajo: " + ", ".join(r.partidas) if r.partidas
                      else (" No encuentro partida que lo pague." if partidas else "")))
    return r


def nota_automatica(p: PuntoEvaluacion, r: Respuesta) -> tuple[str, float | None]:
    """Compara las evidencias que el agente esperaba con las que aparecen en la respuesta y la
    resolución reales. Devuelve (comentario, aciertos/esperables) o (motivo, None) si no hay con qué comparar."""
    real = set(evidencias(PuntoEvaluacion(archivo="", hoja="", respuesta=p.respuesta, resolucion=p.resolucion)))
    estado = patrones.normaliza(p.estado + " " + p.resolucion)
    if "no aplic" in estado or estado.strip() in ("na", "n/a"):
        return ("acierta (no aplica)" if not r.aplica else "falla: el punto no aplicaba"), (1.0 if not r.aplica else 0.0)
    if not real:
        return "sin evidencia real con la que comparar", None
    ok = real & set(r.evidencias)
    precision = len(ok) / len(r.evidencias) if r.evidencias else 0
    return (f"real: {', '.join(sorted(real))} · acertadas: {', '.join(sorted(ok)) or 'ninguna'} · "
            f"de {len(r.evidencias)} que dijo, sobraban {len(r.evidencias) - len(ok)} (precisión {precision:.0%})"), len(ok) / len(real)
