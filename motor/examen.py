"""Examen del agente NoBo-DeBo-AsBo: Excel con, por cada punto de las matrices, lo que pidió el
evaluador, lo que pasó de verdad, lo que responde el agente y columnas para tu nota.

    python -m motor.examen matriz1.xlsx matriz2.xlsm --bc3 proyecto.bc3 --salida examen.xlsx

El Excel lleva datos de proyectos reales: se guarda fuera del repositorio.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict

from .agentes.evaluacion import nota_automatica, responder
from .lector.bc3 import leer_bc3
from .lector.matrices import leer_matriz


def main(argv=None):
    ap = argparse.ArgumentParser(prog="motor.examen")
    ap.add_argument("matrices", nargs="+")
    ap.add_argument("--bc3", help="BC3 cuyo presupuesto se usa para buscar la partida que paga cada evidencia")
    ap.add_argument("--salida", default="examen_nobo.xlsx")
    a = ap.parse_args(argv)

    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    partidas = leer_bc3(a.bc3)[2] if a.bc3 else None
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Examen"
    cab = ["Archivo", "Organismo", "Requisito", "Título", "Lo que pidió el evaluador", "Respuesta real",
           "Resolución real", "Estado", "Temas (agente)", "Lo que dice el agente", "Nota automática",
           "Acierto auto", "TU NOTA (bien/regular/mal/no sabe)", "Tu comentario: qué le falta saber"]
    ws.append(cab)
    stats = defaultdict(list)
    sin_tema = Counter()
    for m in a.matrices:
        for p in leer_matriz(m):
            r = responder(p, partidas)
            com, acierto = nota_automatica(p, r)
            if acierto is not None:
                stats[p.organismo].append(acierto)
            if not r.temas:
                sin_tema[p.organismo] += 1
            ws.append([p.archivo, p.organismo, p.requisito[:200], p.titulo[:200],
                       (p.evidencia_pedida or p.descripcion)[:1500], p.respuesta[:1500], p.resolucion[:1500], p.estado,
                       ", ".join(r.temas), r.texto[:1500], com, acierto, "", ""])
    widths = [22, 10, 22, 30, 60, 50, 40, 10, 22, 70, 35, 9, 16, 40]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[1][12:14]:
        c.fill = PatternFill("solid", fgColor="C00000")
    for fila in ws.iter_rows(min_row=2):
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    dv = DataValidation(type="list", formula1='"bien,regular,mal,no sabe"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"M2:M{ws.max_row}")
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = ws.dimensions

    rs = wb.create_sheet("Resumen")
    rs.append(["Organismo", "Puntos con resultado real", "Acierto medio automático", "Puntos sin tema reconocido"])
    for org in sorted(set(stats) | set(sin_tema)):
        v = stats.get(org, [])
        rs.append([org, len(v), round(sum(v) / len(v), 2) if v else None, sin_tema.get(org, 0)])
    rs.append([])
    rs.append(["Cómo leerlo: «acierto automático» = parte de las evidencias reales (respuesta y resolución) que el agente había previsto."])
    rs.append(["La columna TU NOTA es la que mide de verdad el conocimiento: lo que marques como «mal» o «no sabe» se convierte en criterio nuevo."])
    wb.save(a.salida)
    print(a.salida, ws.max_row - 1, "puntos")
    for r in rs.iter_rows(values_only=True):
        if r and r[0]:
            print("  ", r)


if __name__ == "__main__":
    main()
