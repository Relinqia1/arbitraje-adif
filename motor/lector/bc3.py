"""Lector de BC3 (FIEBDC-3) -> partidas con capítulo, descompuesto, medición y texto.

Registros que se usan: ~V (juego de caracteres), ~C (conceptos), ~D/~Y (descompuestos),
~T (textos), ~M (mediciones). El resto se ignora sin error.
"""
from __future__ import annotations

import re
from pathlib import Path

from ..modelo import Documento, Fuente, LineaMedicion, Partida, Recurso
from . import patrones

_CHARSET = {"ANSI": "cp1252", "850": "cp850", "437": "cp437", "UTF-8": "utf-8", "UTF8": "utf-8"}
# Clase del recurso por el prefijo BPA cuando el BC3 no trae el campo TIPO.
_CLASE_PREFIJO = {"MO": "mano_obra", "MQ": "maquinaria", "MN": "material", "MP": "material", "%": "porcentaje"}
_TIPO_FIEBDC = {"1": "mano_obra", "2": "maquinaria", "3": "material", "4": "residuo", "5": "residuo"}
# Código de precio o material no BPA según NAG 9-0-0.0: 7º carácter W (material nuevo), 10º Z (precio nuevo).
_NO_BPA = re.compile(r"^.{6}W|^.{9}Z")


def _num(s: str, defecto=None):
    s = (s or "").strip()
    if not s:
        return defecto
    try:
        return float(s)
    except ValueError:
        try:
            return float(s.replace(".", "").replace(",", "."))
        except ValueError:
            return defecto


def _decodifica(raw: bytes) -> str:
    cab = raw[:400].decode("latin-1", errors="replace")
    m = re.search(r"~V\|([^~]*)", cab)
    enc = "cp1252"
    if m:
        f = m.group(1).split("|")
        if len(f) > 4 and f[4].strip().upper() in _CHARSET:
            enc = _CHARSET[f[4].strip().upper()]
    if raw.startswith(b"\xef\xbb\xbf"):
        enc = "utf-8-sig"
    return raw.decode(enc, errors="replace")


def _registros(txt: str):
    # Un registro empieza por "~X|" al principio de línea (o del fichero).
    for r in re.split(r"(?:^|\r?\n)~(?=[A-Z]\|)", txt):
        r = r.strip("\r\n")
        if len(r) > 1 and r[1] == "|":
            yield r[0], r[2:].split("|")


def leer_bc3(ruta: str | Path):
    """Devuelve (Documento, titulo, dict codigo->Partida, avisos)."""
    ruta = Path(ruta)
    txt = _decodifica(ruta.read_bytes())
    C: dict[str, dict] = {}
    D: dict[str, list] = {}
    T: dict[str, str] = {}
    M: dict[tuple[str, str], list] = {}
    raiz = ""
    avisos: list[str] = []

    for tipo, f in _registros(txt):
        g = lambda i: f[i] if len(f) > i else ""
        if tipo == "C":
            precios = g(3).split("\\")
            for i, cod in enumerate(c for c in g(0).split("\\") if c):
                limpio = cod.rstrip("#")
                if cod.endswith("##") and not raiz:
                    raiz = limpio
                C[limpio] = dict(cap=cod.endswith("#"), unidad=g(1).strip(), resumen=g(2).strip(),
                                 precio=_num(precios[min(i, len(precios) - 1)]), tipo=g(5).strip())
        elif tipo in ("D", "Y"):
            padre = g(0).rstrip("#")
            partes = g(1).split("\\")
            hijos = D.setdefault(padre, []) if tipo == "Y" else []
            for i in range(0, len(partes) - 2, 3):
                if partes[i]:
                    hijos.append((partes[i].rstrip("#"), _num(partes[i + 1], 1.0), _num(partes[i + 2], 0.0)))
            D[padre] = hijos
        elif tipo == "T":
            T[g(0).rstrip("#")] = g(1).replace("\r\n", "\n").strip()
        elif tipo == "M":
            cods = g(0).split("\\")
            padre, hijo = (cods[0].rstrip("#"), cods[1]) if len(cods) > 1 else ("", cods[0])
            vals = g(3).split("\\")
            lineas = []
            for i in range(0, len(vals) - 5, 6):
                if vals[i].strip() in ("1", "2"):   # subtotales
                    continue
                com = vals[i + 1].split("#")[0].strip()
                pk = patrones.pks(com)
                lineas.append(LineaMedicion(
                    comentario=com, uds=_num(vals[i + 2]), longitud=_num(vals[i + 3]),
                    anchura=_num(vals[i + 4]), altura=_num(vals[i + 5]),
                    pk=pk[0] if pk else None, ubicacion="" if pk else com))
            M.setdefault((padre, hijo.rstrip("#")), []).extend(lineas)

    if not raiz:
        caps = [k for k, v in C.items() if v["cap"]]
        raiz = caps[0] if caps else ""
        avisos.append(f"{ruta.name}: sin concepto raíz '##'; se usa {raiz or 'ninguno'}")

    precio_cache: dict[str, float] = {}

    def precio(cod: str, prof: int = 0) -> float:
        if cod in precio_cache:
            return precio_cache[cod]
        c = C.get(cod, {})
        p = c.get("precio")
        if p is None and cod in D and prof < 30:
            sub = 0.0
            for h, fac, ren in D[cod]:
                if h.startswith("%"):
                    sub += sub * ren * fac / 100
                else:
                    sub += precio(h, prof + 1) * fac * ren
            p = round(sub, 2)
        precio_cache[cod] = p or 0.0
        return precio_cache[cod]

    partidas: dict[str, Partida] = {}

    def clase(cod: str, c: dict) -> str:
        if c.get("tipo") in _TIPO_FIEBDC:
            return _TIPO_FIEBDC[c["tipo"]]
        for pre, cl in _CLASE_PREFIJO.items():
            if cod.startswith(pre):
                return cl
        return "auxiliar" if cod in D else ""

    def recorre(cod: str, ruta_cap: list[str], prof: int = 0):
        if prof > 30:
            avisos.append(f"Árbol de capítulos demasiado profundo en {cod}")
            return
        for hijo, fac, ren in D.get(cod, []):
            ch = C.get(hijo, {})
            if ch.get("cap"):
                recorre(hijo, ruta_cap + [f"{hijo} {ch.get('resumen', '')}".strip()], prof + 1)
                continue
            cant = (ren or 0) * (fac or 1)
            p = partidas.get(hijo)
            if p is None:
                p = Partida(codigo=hijo, resumen=ch.get("resumen", ""), unidad=ch.get("unidad", ""),
                            precio=precio(hijo), capitulo=ruta_cap, texto=T.get(hijo, ""),
                            no_bpa=bool(_NO_BPA.match(hijo)))
                for r, rf, rr in D.get(hijo, []):
                    rc = C.get(r, {})
                    p.recursos.append(Recurso(codigo=r, resumen=rc.get("resumen", ""), unidad=rc.get("unidad", ""),
                                              precio=precio(r) if not r.startswith("%") else rc.get("precio"),
                                              rendimiento=rr, factor=rf, tipo=clase(r, rc)))
                partidas[hijo] = p
            p.medicion = round(p.medicion + cant, 4)
            p.lineas_medicion.extend(M.get((cod, hijo), []))

    recorre(raiz, [])
    if not partidas:
        avisos.append(f"{ruta.name}: no se ha encontrado ninguna partida bajo la raíz {raiz}")

    titulo = C.get(raiz, {}).get("resumen", "")
    doc = Documento(ruta=str(ruta), tipo="bc3", paginas=0, titulo=titulo)
    return doc, titulo, partidas, avisos


def fuente_partida(p: Partida, cita: str = "") -> Fuente:
    return Fuente(documento="BC3", partida=p.codigo, cita=(cita or p.resumen)[:300])
