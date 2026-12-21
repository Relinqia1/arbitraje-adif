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
    tipos: dict[str, str] = {}                      # documento -> tipo (memoria, anejo, pliego...)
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
            tipos[r.name] = doc.tipo
        elif ext in (".txt", ".md"):
            doc, pags = leer_texto(r)
            ficha.documentos.append(doc)
            paginas += [(r.name, i, t) for i, t in enumerate(pags, 1)]
            tipos[r.name] = doc.tipo
        else:
            ficha.avisos.append(f"{r.name}: formato no soportado todavía ({ext})")

    frases = _frases(ficha, paginas, tipos)
    # Los PDF cortan las frases en líneas: se unen las líneas que no acaban en punto.
    paginas = [(d, pg, re.sub(r"(?<![.:;])[ \t]*\n(?!\s*\n)", " ", t)) for d, pg, t in paginas]
    if not ficha.titulo:
        ficha.titulo = next((x.titulo for x in ficha.documentos if x.tipo == "memoria" and x.titulo), "")
    # El pliego es en buena parte texto genérico (otras líneas, otros tramos): no define el alcance.
    _alcance(ficha, [x for x in paginas if tipos.get(x[0]) != "pliego"])
    _normas(ficha, paginas)
    _elementos(ficha, frases)
    _actividades(ficha, frases)
    _componentes(ficha, frases)
    _vinculos(ficha)
    _requisitos(ficha)
    return ficha


# ---------------------------------------------------------------- frases con su partida
# El código de la partida abre el apartado, solo o tras «ARTÍCULO III.1.5.1.» (formato del pliego de Adif).
_CODIGO_LINEA = re.compile(r"^\s*(?:ART[ÍI]CULO\s+[0-9IVXLC.]+\s+)?([A-Za-z0-9%_]{6,16})\b", re.I)


def _frases(ficha: FichaProyecto, paginas, tipos):
    """Parte los documentos en frases y ata cada frase a la partida del BC3 cuyo apartado la contiene.

    El pliego (y los anejos de justificación de precios) va por unidades: cada apartado empieza
    con el código de la partida. Desde esa línea hasta el siguiente código, el texto describe esa
    partida. Así «atornillar» en el apartado de CFA040cbb se cruza con el descompuesto de CFA040cbb.
    """
    idx = {k.lower(): k for k in ficha.partidas if len(k) >= 6}
    out = []
    actual, doc_actual = "", None
    for doc, pg, t in paginas:
        if doc != doc_actual:
            actual, doc_actual = "", doc
        buf = []

        def vacia():
            if buf:
                texto = " ".join(buf)
                for fr in re.split(r"(?<=[.;])\s+", texto):
                    if len(fr.strip()) > 8:
                        out.append(Frase(doc, tipos.get(doc, ""), pg, fr.strip(), actual))
                buf.clear()

        for linea in t.splitlines():
            m = _CODIGO_LINEA.match(linea)
            if m and m.group(1).lower() in idx:
                vacia()
                actual = idx[m.group(1).lower()]
            buf.append(linea.strip())
            if not linea.strip():
                vacia()
        vacia()
    return out


class Frase:
    __slots__ = ("doc", "tipo_doc", "pagina", "texto", "partida")

    def __init__(self, doc, tipo_doc, pagina, texto, partida):
        self.doc, self.tipo_doc, self.pagina, self.texto, self.partida = doc, tipo_doc, pagina, texto, partida

    def fuente(self) -> Fuente:
        return Fuente(self.doc, self.pagina, self.partida, re.sub(r"\s+", " ", self.texto)[:300])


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
def _elementos(ficha: FichaProyecto, frases):
    n = 0
    por_tipo: dict[str, list[Elemento]] = {}
    por_partida: dict[str, Elemento] = {}
    for p in ficha.partidas.values():
        cap = p.capitulo[-1] if p.capitulo else ""
        if patrones.CAPITULO_SERVICIO.search(patrones.normaliza(cap)):
            continue                      # ingeniería, pruebas, RAMS, documentación, SyS, residuos...
        # Todo lo físico entra en el inventario; si el catálogo no lo conoce queda como «otro» con su capítulo.
        tipo = patrones.tipo_elemento(p.resumen) or patrones.tipo_elemento(cap) or "otro"
        n += 1
        ubic = [m.ubicacion for m in p.lineas_medicion if m.ubicacion]
        acc = patrones.accion(p.resumen)
        if acc == "nuevo" and patrones.accion(cap) == "desmontaje":
            acc = "desmontaje"
        e = Elemento(id=f"E{n:03d}", tipo=tipo, descripcion=p.resumen, accion=acc,
                     cantidad=p.medicion, unidad=p.unidad, ubicaciones=list(dict.fromkeys(ubic)),
                     pks=[m.pk for m in p.lineas_medicion if m.pk is not None],
                     partidas=[p.codigo], fuentes=[fuente_partida(p)])
        ficha.elementos.append(e)
        por_tipo.setdefault(tipo, []).append(e)
        por_partida[p.codigo] = e

    # Lo que los documentos dicen que se monta. Si la frase está en el apartado de una partida, se
    # cita en ese elemento. Si no (memoria, anejos) y el tipo no está en el presupuesto, queda como
    # elemento SIN partida: posible hueco de alcance. El pliego sin partida es texto genérico: se ignora.
    for fr in frases:
        if fr.partida:
            e = por_partida.get(fr.partida)
            if e and len(e.fuentes) < 6 and patrones.ES_MONTAJE.search(patrones.normaliza(fr.texto)):
                e.fuentes.append(fr.fuente())
            continue
        if fr.tipo_doc == "pliego":
            continue
        nf = patrones.normaliza(fr.texto)
        if not patrones.ES_MONTAJE.search(nf):
            continue
        tipo = patrones.tipo_elemento(fr.texto)
        if not tipo:
            continue
        fu = fr.fuente()
        if tipo in por_tipo:
            for e in por_tipo[tipo]:
                if len(e.fuentes) < 6:
                    e.fuentes.append(fu)
            continue
        n += 1
        e = Elemento(id=f"E{n:03d}", tipo=tipo, descripcion=fu.cita, accion=patrones.accion(fr.texto),
                     pks=patrones.pks(fr.texto), fuentes=[fu])
        ficha.elementos.append(e)
        por_tipo[tipo] = [e]


# ---------------------------------------------------------------- 3 · cadena proyecto -> presupuesto -> norma
def _actividades(ficha: FichaProyecto, frases):
    """Verbos de obra. Sólo se guardan los que se pueden atar a algo: a una partida (texto de la
    partida o apartado del pliego) o a un tipo de elemento nombrado en la frase."""
    n = 0
    vistos = set()
    el_partida = {c: e for e in ficha.elementos for c in e.partidas}
    el_tipo = {}
    for e in ficha.elementos:
        el_tipo.setdefault(e.tipo, e)
    fuentes = [(fr.fuente(), fr.texto, fr.tipo_doc) for fr in frases]
    fuentes += [(fuente_partida(p, p.texto), p.texto, "bc3") for p in ficha.partidas.values() if p.texto]
    for fu, t, tipo_doc in fuentes:
        if not fu.partida and tipo_doc == "pliego":
            continue
        for verbo, frase in patrones.verbos(t):
            if fu.partida:
                el = el_partida.get(fu.partida)
                objeto = el.tipo if el else fu.partida
            else:
                tipo = patrones.tipo_elemento(frase)
                el = el_tipo.get(tipo)
                objeto = tipo or frase[:80]
            clave = (verbo, fu.partida or (el.id if el else frase[:60]))
            if clave in vistos:
                continue
            vistos.add(clave)
            n += 1
            ficha.actividades.append(Actividad(
                id=f"A{n:03d}", verbo=verbo, objeto=objeto, elemento_id=el.id if el else "",
                fuente=Fuente(fu.documento, fu.pagina, fu.partida, frase)))


def _componentes(ficha: FichaProyecto, frases):
    """«Incluye X, Y y Z»: componentes que el texto de cada partida promete. Se miran el resumen,
    el texto del BC3 y las primeras frases de su apartado en el pliego (el título del artículo)."""
    comp = patrones.componentes()
    textos: dict[str, list[Fuente]] = {}
    for p in ficha.partidas.values():
        textos.setdefault(p.codigo, []).append(fuente_partida(p, p.resumen + ". " + p.texto[:600]))
    vistos_doc: dict[str, int] = {}
    citas_vistas: set[tuple[str, str]] = {(p.codigo, f.cita) for p in ficha.partidas.values() for f in textos[p.codigo]}
    for fr in frases:
        if fr.partida and vistos_doc.get(fr.partida + fr.doc, 0) < 2:   # título del artículo
            vistos_doc[fr.partida + fr.doc] = vistos_doc.get(fr.partida + fr.doc, 0) + 1
            fu = fr.fuente()
            if (fr.partida, fu.cita) not in citas_vistas:
                citas_vistas.add((fr.partida, fu.cita))
                textos[fr.partida].append(fu)
    n = len(ficha.actividades)
    for cod, fuentes in textos.items():
        p = ficha.partidas[cod]
        if patrones.CAPITULO_SERVICIO.search(patrones.normaliza(p.capitulo[-1] if p.capitulo else "")):
            continue
        hechos = set()
        for fu in fuentes:
            t = patrones.normaliza(fu.cita)
            for nombre, raices in comp.items():
                if nombre in hechos or not any(r in t for r in raices):
                    continue
                if re.search(r"\b(sin|excepto|no incluye|excluid[oa]s?)\b[^.]{0,40}" + re.escape(raices[0]), t):
                    continue
                hechos.add(nombre)
                n += 1
                ficha.actividades.append(Actividad(
                    id=f"A{n:03d}", verbo="incluye", objeto=nombre,
                    elemento_id=next((e.id for e in ficha.elementos if cod in e.partidas), ""),
                    fuente=Fuente(fu.documento, fu.pagina, cod, fu.cita)))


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
        esperados = ({a.objeto: patrones.componentes()[a.objeto]} if a.verbo == "incluye"
                     else desc[a.verbo]["recursos"])
        for recurso, palabras in esperados.items():
            v = Vinculo(actividad_id=a.id, recurso_esperado=recurso)
            texto_menciona = []
            for cod in alcance:
                p = ficha.partidas.get(cod)
                if not p:
                    continue
                for r in p.recursos:
                    # Un recurso con rendimiento 0 está en el descompuesto pero no se paga.
                    if (r.rendimiento or 0) * (r.factor or 0) > 0 and any(w in patrones.normaliza(r.resumen) for w in palabras):
                        v.encontrado_en.append(f"{cod}/{r.codigo}")
                if a.verbo != "incluye" and any(w in patrones.normaliza(p.resumen + " " + p.texto) for w in palabras):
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
        for r in desc.get(verbo, {}).get("requisitos", []):
            ficha.requisitos.append(Requisito(
                id=r["id"], norma=r.get("norma", ""), apartado=r.get("apartado", ""), texto=r["texto"],
                tipo=r["tipo"], aplica_a=verbo, veredicto="exige" if r.get("norma") else "calla"))
