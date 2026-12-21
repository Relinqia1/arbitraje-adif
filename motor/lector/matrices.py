"""Lector de matrices de evaluación NoBo / DeBo / AsBo (Excel) -> puntos de evaluación.

Formatos vistos (2026): Ricardo/Polarion («Compliance Matrix»), Bureau Veritas («Matriz Diseño /
Ejecución», «Cuadro 6.3»), Certifer (hojas «Diseño N» / «Producción» / «IC») y Cetren («ROB»,
registro de observaciones). Cada fila con requisito se convierte en un PuntoEvaluacion.

Son datos de proyectos reales (capa C): las matrices no entran en el repositorio, solo este lector.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path

from . import patrones


@dataclass
class PuntoEvaluacion:
    archivo: str
    hoja: str
    organismo: str = ""        # Ricardo, BV, Certifer, Cetren...
    requisito: str = ""        # cláusula: «ETI CMS 2023 3.2.1-1», «NAS 154 ap. 3», «4.2.3»
    titulo: str = ""
    descripcion: str = ""      # texto del requisito u observación
    fase: str = ""             # diseño | montaje/ejecución | producción | ...
    evidencia_pedida: str = "" # lo que el evaluador pide para cerrar el punto
    respuesta: str = ""
    resolucion: str = ""       # cómo lo cerró el evaluador (lo «demostrado»)
    estado: str = ""           # abierto | cerrado | no aplica | ...
    clase: str = ""            # mayor | observación | ...

    def to_dict(self):
        return asdict(self)


# Cabecera -> campo. Se busca la fila de cabecera en las 12 primeras filas de cada hoja.
_CAMPOS = [
    ("requisito", ("referencia del requisito", "requirement (clause) reference", "requisito", "titulo /requisito",
                   "titulo/requisito", "nº1", "apartado", "id")),
    ("titulo", ("título", "title", "aspecto", "documento")),
    ("fase", ("fase de evaluación", "assessment phase", "tipo de evidencia")),
    ("evidencia_pedida", ("ricardo consulta", "ricardo query", "preguntas y comentarios", "comentario(s) bv")),
    ("descripcion", ("descripción", "description", "qué debe evaluarse")),
    ("respuesta", ("respuesta del cliente", "client response", "respuesta a comentarios", "respuesta")),
    ("resolucion", ("resolucion", "analisis", "declaracion de evaluacion final", "final assessment statement")),
    ("estado", ("estado de cumplimiento", "compliance status", "bv estado", "estado")),
    ("clase", ("clase", "tipo")),
]
_ORGANISMO = [("certifer", "Certifer"), ("cetren", "Cetren"), ("ricardo", "Ricardo"), ("bureau veritas", "BV"),
              ("bv estado", "BV")]


def _cabecera(filas):
    for i, f in enumerate(filas[:12]):
        celdas = [re.sub(r"\s+", " ", patrones.normaliza(str(c or ""))).strip() for c in f]
        mapa = {}
        for campo, claves in _CAMPOS:
            claves = [patrones.normaliza(k) for k in claves]
            hecho = False
            for k in claves:                 # el orden de las claves manda
                for j, c in enumerate(celdas):
                    if c and j not in mapa.values() and (c == k or c.startswith(k)):
                        mapa[campo] = j
                        hecho = True
                        break
                if hecho:
                    break
        if "requisito" in mapa and len(mapa) >= 3:
            return i, mapa
    return None, None


def leer_matriz(ruta: str | Path) -> list[PuntoEvaluacion]:
    import openpyxl
    ruta = Path(ruta)
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    texto_libro = ""
    out: list[PuntoEvaluacion] = []
    for ws in wb.worksheets:
        filas = [r for r in ws.iter_rows(values_only=True)]
        texto_libro += " ".join(str(c) for f in filas[:15] for c in f if c)[:3000].lower()
        if ws.title.startswith(("_", "Polarion", "Guidance", "Leyenda", "Data", "Check", "Portada", "Hist")):
            continue
        i, mapa = _cabecera(filas)
        if i is None:
            continue
        for f in filas[i + 1:]:
            g = lambda k: str(f[mapa[k]]).strip() if k in mapa and mapa[k] < len(f) and f[mapa[k]] not in (None, "") else ""
            req = g("requisito")
            if not req or req.lower() in ("texto", "titulo", "título", "none"):
                continue
            if req.lower() == "requisito":      # BV: la columna marca el tipo de fila; el texto va al lado
                j = mapa["requisito"] + 1
                req = str(f[j]).strip() if j < len(f) and f[j] else ""
                if not req:
                    continue
            p = PuntoEvaluacion(archivo=ruta.name, hoja=ws.title, requisito=req, titulo=g("titulo"),
                                descripcion=g("descripcion"), fase=g("fase") or ws.title, evidencia_pedida=g("evidencia_pedida"),
                                respuesta=g("respuesta"), resolucion=g("resolucion"), estado=g("estado"), clase=g("clase"))
            if p.evidencia_pedida or p.estado or p.titulo or p.descripcion:
                out.append(p)
    org = next((o for k, o in _ORGANISMO if k in texto_libro or k in ruta.name.lower()), "")
    for p in out:
        p.organismo = org
    return out


# Evidencias típicas que piden los evaluadores. Cada una es trabajo o documento que alguien
# tiene que producir y pagar: se cruza con el presupuesto (ingeniería, documentación, pruebas, RAMS).
EVIDENCIAS = {
    "declaracion_conformidad": ("declaracion de conformidad", "declaraciones de conformidad", "certificado de conformidad", "coc"),
    "condiciones_uso": ("condiciones de uso", "restricciones o limitaciones"),
    "subset": ("subset-",),
    "sil": ("sil ",),
    "mantenimiento": ("mantenimiento",),
    "ppi_series": ("ppi", "numero de serie", "numeros de serie", "nº de serie"),
    "acopios": ("acopio",),
    "pruebas": ("prueba", "ensayo", "protocolo"),
    "planos_asbuilt": ("as built", "as-built", "tira de via", "plano"),
    "perfil_gradientes": ("gradiente", "declividad", "perfil longitudinal"),
    "dvi_previo": ("dvi",),
    "analisis_riesgos": ("analisis de riesgos", "registro de peligros", "caso de seguridad"),
    "cem": ("electromagnetic", "compatibilidad electromagnetica", "cem"),
}


def evidencias(punto: PuntoEvaluacion) -> list[str]:
    t = patrones.normaliza(" ".join([punto.evidencia_pedida, punto.descripcion if punto.organismo == "Cetren" else "",
                                     punto.respuesta, punto.resolucion]))
    return [k for k, claves in EVIDENCIAS.items() if any(c in t for c in claves)]
