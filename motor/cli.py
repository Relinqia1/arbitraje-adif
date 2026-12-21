"""Uso:
    python -m motor.cli analizar proyecto.bc3 memoria.pdf anejo_X.pdf --codigo 0317 --salida 0317.sqlite

Escribe la ficha y el registro en SQLite y un resumen por pantalla. Funciona sin red.
"""
from __future__ import annotations

import argparse
import json
import sys

from .agentes import Contexto, por_defecto
from .modelo import formato_pk
from .orquestador import Orquestador
from .registro import Registro


def resumen(ctx: Contexto) -> str:
    f = ctx.ficha
    al = f.alcance
    L = [f"Proyecto: {f.codigo} {f.titulo}".strip(), ""]
    L.append("ALCANCE")
    L.append(f"  Líneas: {', '.join(al.lineas) or '—'}")
    for t in al.tramos:
        tr = f"{t.origen} – {t.destino}" if t.origen else ""
        pk = f"PK {formato_pk(t.pk_inicio)} a {formato_pk(t.pk_fin)}" if t.pk_inicio is not None else ""
        L.append(f"  Tramo: {' · '.join(x for x in (tr, pk) if x)}  [{t.fuente.etiqueta()}]")
    if al.pk_min is not None:
        L.append(f"  Fronteras de PK observadas: {formato_pk(al.pk_min)} – {formato_pk(al.pk_max)}")
    L += ["", f"LO QUE SE MONTA ({len(f.elementos)} elementos)"]
    for e in f.elementos:
        cant = f"{e.cantidad:g} {e.unidad}" if e.cantidad else ""
        pag = ",".join(e.partidas) or "SIN PARTIDA"
        L.append(f"  {e.id} [{e.tipo}] {e.accion}: {e.descripcion[:70]} · {cant} · {pag}")
    L += ["", f"CADENA PROYECTO → PRESUPUESTO ({len(f.actividades)} actividades)"]
    by = {}
    for v in f.vinculos:
        by.setdefault(v.actividad_id, []).append(v)
    for a in f.actividades:
        rs = " ".join(f"{v.recurso_esperado}:{v.estado}" for v in by.get(a.id, []))
        L.append(f"  {a.id} {a.verbo} ({a.objeto}) [{a.fuente.etiqueta()}] → {rs}")
    L += ["", f"NORMAS CITADAS ({len(f.normas)})"]
    L += [f"  {n.codigo} {('ed. ' + n.edicion) if n.edicion else ''} [{n.fuente.etiqueta()}]" for n in f.normas]
    hs = ctx.registro.todos()
    L += ["", f"HALLAZGOS ({len(hs)})"]
    for h in hs:
        L.append(f"  {h.id} [{h.estado}, bloque {h.bloque}] {h.titulo}")
        if h.pregunta:
            L.append(f"       ? {h.pregunta}")
    if f.avisos:
        L += ["", "AVISOS DEL LECTOR"] + [f"  - {a}" for a in f.avisos]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="motor")
    sub = ap.add_subparsers(dest="orden", required=True)
    a = sub.add_parser("analizar", help="Leer el proyecto y pasar los agentes")
    a.add_argument("entradas", nargs="+", help="BC3, PDF o TXT del proyecto")
    a.add_argument("--codigo", default="")
    a.add_argument("--salida", default=":memory:", help="fichero SQLite de salida")
    a.add_argument("--json", action="store_true", help="volcar la ficha en JSON por la salida estándar")
    args = ap.parse_args(argv)

    ctx = Contexto(registro=Registro(args.salida), entradas=args.entradas, codigo=args.codigo)
    Orquestador(por_defecto()).ejecutar(ctx)
    if args.json:
        json.dump(ctx.ficha.to_dict(), sys.stdout, ensure_ascii=False, indent=1, default=str)
    else:
        print(resumen(ctx))


if __name__ == "__main__":
    main()
