"""Lector de PDF del proyecto (memoria, anejos, pliego, planos, presupuesto en PDF).

Saca el texto por página con pypdfium2 o pdfplumber (librerías libres, sin red). Las páginas sin capa de
texto (escaneadas) se anotan como aviso: el OCR / modelo local pequeño irá aquí más adelante.
"""
from __future__ import annotations

from pathlib import Path

from ..modelo import Documento
from . import patrones

_TIPOS = [
    ("pcap", ("pliego de clausulas administrativas", "pcap")),
    ("pliego", ("pliego de prescripciones", "pliego")),
    ("presupuesto", ("presupuesto", "mediciones", "cuadro de precios")),
    ("planos", ("plano",)),
    ("anejo", ("anejo", "anexo")),
    ("memoria", ("memoria",)),
]


def tipo_documento(nombre: str, primera_pagina: str) -> str:
    n = patrones.normaliza(nombre)
    for tipo, claves in _TIPOS:
        if any(c in n for c in claves):
            return tipo
    p = patrones.normaliza(primera_pagina[:800])
    for tipo, claves in _TIPOS:
        if any(c in p for c in claves):
            return tipo
    return "otro"


def _texto_paginas(ruta: Path) -> list[str]:
    """pypdfium2 (rápido) y, si no está, pdfplumber."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        import pdfplumber
        with pdfplumber.open(ruta) as pdf:
            return [pg.extract_text() or "" for pg in pdf.pages]
    pdf = pdfium.PdfDocument(str(ruta))
    try:
        return [pdf[i].get_textpage().get_text_range().replace("\r\n", "\n") for i in range(len(pdf))]
    finally:
        pdf.close()


def leer_pdf(ruta: str | Path):
    """Devuelve (Documento, [texto de cada página])."""
    ruta = Path(ruta)
    paginas = _texto_paginas(ruta)
    sin_texto = [i for i, t in enumerate(paginas, 1) if len(t.strip()) < 20]
    doc = Documento(ruta=str(ruta), paginas=len(paginas), sin_texto=sin_texto,
                    tipo=tipo_documento(ruta.name, paginas[0] if paginas else ""),
                    titulo=next((l.strip() for l in (paginas[0] if paginas else "").splitlines() if l.strip()), ""))
    return doc, paginas


def leer_texto(ruta: str | Path):
    """Igual que leer_pdf para .txt/.md (útil para pruebas y para texto ya extraído)."""
    ruta = Path(ruta)
    t = ruta.read_text(encoding="utf-8", errors="replace")
    paginas = t.split("\f") if "\f" in t else [t]
    doc = Documento(ruta=str(ruta), paginas=len(paginas), tipo=tipo_documento(ruta.name, paginas[0]),
                    titulo=next((l.strip() for l in paginas[0].splitlines() if l.strip()), ""))
    return doc, paginas
