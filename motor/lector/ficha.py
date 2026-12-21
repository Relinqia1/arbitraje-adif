"""Lector unificado: BC3 + PDF -> FichaProyecto.

Tres pasos, en el orden que pide el criterio de trabajo:
1. Alcance: línea(s), tramos, fronteras de PK.
2. Inventario de lo que se monta (elementos), desde el presupuesto y desde los documentos.
3. Cadena proyecto -> presupuesto -> norma: cada verbo de obra del proyecto ("atornillar")
   se descompone en los recursos que el presupuesto debería pagar (tornillo, arandela, tuerca)
   y en los requisitos que la norma pone a esa actividad (cálculo, posición en el armario...).
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable

from ..modelo import (Actividad, Elemento, FichaProyecto, Fuente, NormaCitada, Requisito, Tramo, Vinculo)
from . import patrones
from .bc3 import fuente_partida, leer_bc3
from .pdf import leer_pdf, leer_texto


def leer_proyecto(rutas: Iterable[str | Path], codigo: str = "") -> FichaProyecto:
    ficha = FichaProyecto(codigo=codigo)
    paginas: list[tuple[str, int, str]] = []        # (documento, página, texto)
    for r in map(Path, rutas):
        ext = r.suffix.lower()
        if ext == ".bc3":
            doc, titulo, partidas, avisos = leer_bc3(r)
            ficha.documentos.append(doc)
            ficha.titulo = ficha.titulo or titulo
            for k, p in partidas.items():
                if k in ficha.partidas:
                    ficha.avisos.append(f"Partida {k} repetida en {r.name}; se suma la medición")
                    ficha.partidas[k].medicion += p.medicion
                else:
                    ficha.partidas[k] = p
            ficha.avisos += avisos
        elif ext == ".pdf":
            doc, pags = leer_pdf(r)
            ficha.documentos.append(doc)
            if doc.sin_texto:
                ficha.avisos.append(f"{r.name}: {len(doc.sin_texto)} página(s) sin texto (escaneadas): "
                                    f"{doc.sin_texto[:10]}{'…' if len(doc.sin_texto) > 10 else ''}")
            paginas += [(r.name, i, t) for i, t in enumerate(pags, 1)]
        elif ext in (".txt", ".md"):
            doc, pags = leer_texto(r)
            ficha.documentos.append(doc)
            paginas += [(r.name, i, t) for i, t in enumerate(pags, 1)]
        else:
            ficha.avisos.append(f"{r.name}: formato no soportado todavía ({ext})")

    # Los PDF cortan las frases en líneas: se unen las líneas que no acaban en punto.
    paginas = [(d, pg, re.sub(r"(?<![.:;])[ \t]*\n(?!\s*\n)", " ", t)) for d, pg, t in paginas]
    _alcance(ficha, paginas)
    _normas(ficha, paginas)
    _elementos(ficha, paginas)
    _actividades(ficha, paginas)
    _vinculos(ficha)
    _requisitos(ficha)
    return ficha


# ---------------------------------------------------------------- 1 · alcance
def _textos_bc3(ficha):
    for p in ficha.partidas.values():
        yield p, " ".join([p.resumen, p.texto, *p.capitulo])


def _alcance(ficha: FichaProyecto, paginas):
    al = ficha.alcance
    cuenta = Counter()
    fuentes_linea: dict[str, Fuente] = {}
    for doc, pg, t in paginas:
        for n in patrones.lineas(t):
            cuenta[n] += 1
            fuentes_linea.setdefault(n, Fuente(doc, pg, cita=_cita(t, n)))
        for a, b in patrones.tramos(t):
            if not any(x.origen == a and x.destino == b for x in al.tramos):
                al.tramos.append(Tramo(origen=a, destino=b, fuente=Fuente(doc, pg, cita=_cita(t, a))))
        for a, b in patrones.rangos_pk(t):
            al.tramos.append(Tramo(pk_inicio=a, pk_fin=b, fuente=Fuente(doc, pg, cita=_cita(t, "p.k") or _cita(t, "pk"))))
    titulo_lineas = patrones.lineas(ficha.titulo)
    for p, t in _textos_bc3(ficha):
        for n in patrones.lineas(t):
            cuenta[n] += 1
            fuentes_linea.setdefault(n, fuente_partida(p))
    for n in titulo_lineas:
        cuenta[n] += 10
    al.lineas = [n for n, _ in cuenta.most_common()]
    al.fuentes = [fuentes_linea[n] for n in al.lineas if n in fuentes_linea]
    # Línea del tramo cuando sólo hay una
    if len(al.lineas) == 1:
        for t in al.tramos:
            t.linea = al.lineas[0]
    # Fronteras de PK: rangos declarados y PK sueltos (mediciones y documentos)
    todos = [x for t in al.tramos for x in (t.pk_inicio, t.pk_fin) if x is not None]
    todos += [m.pk for p in ficha.partidas.values() for m in p.lineas_medicion if m.pk is not None]
    for _, _, t in paginas:
        todos += patrones.pks(t)
    if todos:
        al.pk_min, al.pk_max = min(todos), max(todos)
    al.estaciones = sorted({x for t in al.tramos for x in (t.origen, t.destino) if x})


def _cita(texto: str, clave: str, ancho: int = 160) -> str:
    i = patrones.normaliza(texto).find(patrones.normaliza(clave))
    if i < 0:
        return ""
    a = max(0, i - ancho // 3)
    return re.sub(r"\s+", " ", texto[a:a + ancho]).strip()


# ---------------------------------------------------------------- normas citadas
def _normas(ficha: FichaProyecto, paginas):
    vistas: dict[str, NormaCitada] = {}
    fuentes = [(Fuente(d, pg), t) for d, pg, t in paginas] + [(fuente_partida(p), t) for p, t in _textos_bc3(ficha)]
    for fu, t in fuentes:
        for cod, ed in patrones.normas(t):
            if cod not in vistas:
                fu2 = Fuente(fu.documento, fu.pagina, fu.partida, _cita(t, cod.split()[0] + " " + cod.split()[-1][:4]))
                vistas[cod] = NormaCitada(cod, ed, fu2)
            elif ed and not vistas[cod].edicion:
                vistas[cod].edicion = ed
    ficha.normas = list(vistas.values())


# ---------------------------------------------------------------- 2 · lo que se monta
def _elementos(ficha: FichaProyecto, paginas):
    n = 0
    por_tipo: dict[str, list[Elemento]] = {}
    for p in ficha.partidas.values():
        tipo = patrones.tipo_elemento(p.resumen) or patrones.tipo_elemento(p.texto[:400])
        if not tipo:
            continue
        n += 1
        ubic = [m.ubicacion for m in p.lineas_medicion if m.ubicacion]
        e = Elemento(id=f"E{n:03d}", tipo=tipo, descripcion=p.resumen, accion=patrones.accion(p.resumen),
                     cantidad=p.medicion, unidad=p.unidad, ubicaciones=list(dict.fromkeys(ubic)),
                     pks=[m.pk for m in p.lineas_medicion if m.pk is not None],
                     partidas=[p.codigo], fuentes=[fuente_partida(p)])
        ficha.elementos.append(e)
        por_tipo.setdefault(tipo, []).append(e)

    # Lo que los documentos dicen que se monta: si el tipo ya está en el presupuesto se añade
    # la cita; si no, queda como elemento SIN partida (posible hueco para el agente de alcance).
    for doc, pg, t in paginas:
        for frase in re.split(r"(?<=[.;])\s+|\n", t):
            nf = patrones.normaliza(frase)
            if not patrones.ES_MONTAJE.search(nf):
                continue
            tipo = patrones.tipo_elemento(frase)
            if not tipo:
                continue
            fu = Fuente(doc, pg, cita=re.sub(r"\s+", " ", frase).strip()[:300])
            if tipo in por_tipo:
                for e in por_tipo[tipo]:
                    if len(e.fuentes) < 6:
                        e.fuentes.append(fu)
                continue
            n += 1
            e = Elemento(id=f"E{n:03d}", tipo=tipo, descripcion=fu.cita, accion=patrones.accion(frase),
                         pks=patrones.pks(frase), fuentes=[fu])
            ficha.elementos.append(e)
            por_tipo[tipo] = [e]


# ---------------------------------------------------------------- 3 · cadena proyecto -> presupuesto -> norma
def _actividades(ficha: FichaProyecto, paginas):
    n = 0
    vistos = set()
    por_tipo = {}
    for e in ficha.elementos:
        por_tipo.setdefault(e.tipo, e)
    fuentes = [(Fuente(d, pg), t) for d, pg, t in paginas]
    fuentes += [(fuente_partida(p), p.texto) for p in ficha.partidas.values() if p.texto]
    for fu, t in fuentes:
        for verbo, frase in patrones.verbos(t):
            # En el texto de una partida, el elemento es el de la partida; en un documento, el que nombra la frase.
            tipo = next((e.tipo for e in ficha.elementos if fu.partida in e.partidas), "") if fu.partida else ""
            tipo = tipo or patrones.tipo_elemento(frase)
            el = por_tipo.get(tipo)
            clave = (verbo, el.id if el else frase[:60], fu.documento, fu.pagina, fu.partida)
            if clave in vistos:
                continue
            vistos.add(clave)
            n += 1
            ficha.actividades.append(Actividad(
                id=f"A{n:03d}", verbo=verbo, objeto=tipo or frase[:80], elemento_id=el.id if el else "",
                fuente=Fuente(fu.documento, fu.pagina, fu.partida, frase)))


def _vinculos(ficha: FichaProyecto):
    desc = patrones.descomposiciones()
    el = {e.id: e for e in ficha.elementos}
    for a in ficha.actividades:
        if a.fuente.partida:
            alcance = [a.fuente.partida]
        elif a.elemento_id and el[a.elemento_id].partidas:
            alcance = el[a.elemento_id].partidas
        else:
            alcance = list(ficha.partidas)
        for recurso, palabras in desc[a.verbo]["recursos"].items():
            v = Vinculo(actividad_id=a.id, recurso_esperado=recurso)
            texto_menciona = []
            for cod in alcance:
                p = ficha.partidas.get(cod)
                if not p:
                    continue
                for r in p.recursos:
                    if any(w in patrones.normaliza(r.resumen) for w in palabras):
                        v.encontrado_en.append(f"{cod}/{r.codigo}")
                if any(w in patrones.normaliza(p.resumen + " " + p.texto) for w in palabras):
                    texto_menciona.append(cod)
            if v.encontrado_en:
                v.estado = "pagado"
            elif texto_menciona:
                v.estado = "solo_texto"       # el texto de la partida lo nombra, el descompuesto no lo paga
                v.encontrado_en = texto_menciona
            elif not ficha.partidas:
                v.estado = "pendiente"        # no hay presupuesto que mirar
            else:
                v.estado = "no_encontrado"
            ficha.vinculos.append(v)


def _requisitos(ficha: FichaProyecto):
    desc = patrones.descomposiciones()
    for verbo in dict.fromkeys(a.verbo for a in ficha.actividades):
        for r in desc[verbo].get("requisitos", []):
            ficha.requisitos.append(Requisito(
                id=r["id"], norma=r.get("norma", ""), apartado=r.get("apartado", ""), texto=r["texto"],
                tipo=r["tipo"], aplica_a=verbo, veredicto="exige" if r.get("norma") else "calla"))
