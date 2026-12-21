"""Patrones de texto comunes a BC3 y PDF: PK, líneas, tramos, normas, elementos y verbos."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

CONOCIMIENTO = Path(__file__).resolve().parent.parent / "conocimiento"


def normaliza(s: str) -> str:
    """Minúsculas y sin acentos, para comparar."""
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


# --- PK -------------------------------------------------------------------
# "PK 412+350", "P.K. 412,350", "p.k. 412.350", "pk 33+120,5". Exige el prefijo PK para no
# confundir con importes; el formato "412+350" suelto también se acepta (es inequívoco).
_PK = re.compile(
    r"(?:\bp\.?\s?k\.?\s*(?P<km>\d{1,3})\s*[+.,]\s*(?P<m>\d{3}(?:[.,]\d+)?)"
    r"|(?<![\d.,])(?P<km2>\d{1,3})\+(?P<m2>\d{3}(?:[.,]\d+)?)(?![\d]))",
    re.I,
)


def pks(texto: str) -> list[float]:
    """Todos los PK del texto, en metros."""
    out = []
    for m in _PK.finditer(texto or ""):
        km = m.group("km") or m.group("km2")
        mm = (m.group("m") or m.group("m2")).replace(",", ".")
        out.append(int(km) * 1000 + float(mm))
    return out


# "entre los PK 412+350 y 418+900", "del PK 1+200 al PK 3+400"
_RANGO_PK = re.compile(
    r"(?:entre (?:los |el )?|del |desde (?:el )?)p\.?\s?k\.?\s*(\d{1,3}\s*[+.,]\s*\d{3}(?:[.,]\d+)?)"
    r"\s*(?:y|al|a|hasta)(?: el)?\s*(?:p\.?\s?k\.?)?\s*(\d{1,3}\s*[+.,]\s*\d{3}(?:[.,]\d+)?)",
    re.I,
)


def rangos_pk(texto: str) -> list[tuple[float, float]]:
    out = []
    for a, b in _RANGO_PK.findall(texto or ""):
        pa, pb = pks("pk " + a), pks("pk " + b)
        if pa and pb:
            out.append((min(pa[0], pb[0]), max(pa[0], pb[0])))
    return out


# --- Líneas y tramos ---------------------------------------------------------
# "Línea 300", "línea 336 Zaragoza-Valencia", "L-600", "L600", "L/330"
_LINEA = re.compile(r"\b(?:l[ií]nea(?:s)?\s+(?:n[º°.]?\s*)?|l\s?[-/]\s?|l(?=\d{3}\b))(\d{3})\b", re.I)


def lineas(texto: str) -> list[str]:
    vistos = []
    for n in _LINEA.findall(texto or ""):
        if n not in vistos:
            vistos.append(n)
    return vistos


# "tramo La Encina – Alicante", "trayecto Sagunto-Castellón", "entre las estaciones de X y Y"
_NOMBRE = r"[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+(?:\s(?:(?:de|del|la|el|las|los)\s)*[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+){0,3}"
_TRAMO = re.compile(
    rf"\b(?:[Tt]ramo|[Tt]rayecto|[Ss]ubtramo)\s*:?\s*({_NOMBRE})\s*[-–—/]\s*({_NOMBRE})"
    rf"|\b[Ee]ntre (?:las estaciones de |la estación de |)({_NOMBRE}) y ({_NOMBRE})",
)


def tramos(texto: str) -> list[tuple[str, str]]:
    out = []
    for m in _TRAMO.finditer(texto or ""):
        a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        a, b = a.strip(" ."), b.strip(" .")
        if a.lower().startswith(("los pk", "el pk")):
            continue
        if (a, b) not in out:
            out.append((a, b))
    return out


# --- Normas citadas ---------------------------------------------------------------
_NORMA = re.compile(
    r"\b(ET\s?\d{2}\.\d{3}\.\d{3}\.\d"           # ET 03.365.405.4
    r"|N(?:AG|AP|AS|AV|RV|EA)\s?\d-\d-\d\.\d"     # NAG 9-0-0.0, NAP 2-0-0.4
    r"|(?:UNE[- ])?EN\s?\d{5}(?:-\d+)?"           # EN 50126, UNE-EN 50129
    r"|ETI\s[A-Z]{2,4}"                           # ETI CCS
    r"|Reglamento\s\(?UE\)?\s?\d{3,4}/\d{4})"     # Reglamento (UE) 402/2013
    r"(?:[^.\n]{0,25}?\b(?:ed(?:ici[oó]n)?\.?\s?(\d{1,2}[A-Z0-9]*)|(\d{4})\b))?",
    re.I,
)


def normas(texto: str) -> list[tuple[str, str]]:
    """[(codigo normalizado, edición o año si aparece cerca)]"""
    out = {}
    for m in _NORMA.finditer(texto or ""):
        cod = re.sub(r"\s+", " ", m.group(1).upper().replace("UNE-", "UNE ")).strip()
        ed = m.group(2) or m.group(3) or ""
        if cod not in out or (ed and not out[cod]):
            out[cod] = ed
    return list(out.items())


# --- Acción sobre el elemento -------------------------------------------------------
def accion(texto: str) -> str:
    t = normaliza(texto)
    if re.search(r"\b(desmontajes?|desmontar|retirada|levantes?)\b", t):
        return "desmontaje"
    if re.search(r"\b(sustitucion|sustituir|reposicion|renovacion)\b", t):
        return "sustitucion"
    if re.search(r"\b(modificacion|adaptacion|ampliacion)\b", t):
        return "modificacion"
    return "nuevo"


CAPITULO_SERVICIO = re.compile(r"\b(ingenieria|pruebas|puesta en servicio|rams|documentacion|formacion|seguridad y salud"
                               r"|residuos|integracion ambiental|bim|software|asistencia tecnica)\b")

ES_MONTAJE = re.compile(r"\b(suministro|instalacion|montaje|colocacion|tendido|ejecucion|nuevo|nueva|implantacion)\b")


# --- Catálogos -----------------------------------------------------------------
@lru_cache(maxsize=None)
def catalogo_elementos() -> dict:
    d = json.loads((CONOCIMIENTO / "catalogo_elementos.json").read_text(encoding="utf-8"))
    return {k: dict(v, _re=[re.compile(p) for p in v["patrones"]]) for k, v in d.items() if not k.startswith("_")}


@lru_cache(maxsize=None)
def descomposiciones() -> dict:
    d = json.loads((CONOCIMIENTO / "descomposiciones.json").read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


@lru_cache(maxsize=None)
def componentes() -> dict:
    d = json.loads((CONOCIMIENTO / "componentes.json").read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def tipo_elemento(texto: str) -> str:
    """Primer tipo del catálogo que encaja con el texto, o ''."""
    t = normaliza(texto) + " "
    for k, v in catalogo_elementos().items():
        if any(r.search(t) for r in v["_re"]):
            return k
    return ""


def verbos(texto: str) -> list[tuple[str, str]]:
    """[(verbo canónico, frase donde aparece)] según el catálogo de descomposiciones."""
    t = normaliza(texto)
    out = []
    for frase in re.split(r"(?<=[.;:])\s+|\n", t):
        for verbo, d in descomposiciones().items():
            if any(v in frase for v in d["verbos"]):
                out.append((verbo, frase.strip()[:300]))
    return out
