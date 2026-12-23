"""Precio de una unidad paramétrica a partir de los precios de sus recursos."""
from __future__ import annotations

from .parametrico import ErrorPrograma, Familia, redondea


def precio(familia: Familia, recursos: dict[str, float], codigo: str):
    """Devuelve (precio, [(código, rendimiento o porcentaje, precio, importe)]).

    Un recurso sin precio es un error: no se rellena con cero.
    """
    r = familia.evalua(codigo, con_textos=False)
    lineas, suma = [], 0.0
    for c, q in r["recursos"]:
        p = recursos.get(c)
        if p is None:
            raise ErrorPrograma(f"{codigo}: el recurso {c} no tiene precio")
        imp = redondea(q * p)
        suma += imp
        lineas.append((c, q, p, imp))
    for c, q in r["porcentajes"]:
        imp = redondea(suma * q)
        suma += imp
        lineas.append((c, q, None, imp))
    return redondea(suma), lineas
