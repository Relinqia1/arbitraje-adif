# -*- coding: utf-8 -*-
"""
Reglas de arbitraje para la familia AGUJAS (motores, cerrojos, comprobadores, calces).
Funciona SIN conexión y SIN IA: solo Python estándar (+ openpyxl opcional para el Excel).

Uso:
  python reglas_agujas.py --proyecto 0317 --bc3 presupuesto.bc3 [--pliego pliego.txt] [--salida carpeta]
  python reglas_agujas.py --lote lote.json --salida carpeta
     lote.json = [{"proyecto":"0317","bc3":"...","pliego":"..."} , ...]

El pliego se pasa en texto (pdftotext -layout pliego.pdf pliego.txt).

Salidas: hallazgos.json, hallazgos.csv, hallazgos.xlsx (si hay openpyxl) y
referencia_recursos.json (descripción y precio de cada recurso en cada proyecto: la "base de referencia").

Cada hallazgo lleva: regla, proyecto, partida, importe afectado, evidencia y nivel
(HECHO = sale de los documentos; REVISAR = lectura de pliego a dos columnas, confirmar a mano).
"""
import argparse, csv, json, os, re, sys, unicodedata
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "..", "datos")

# ------------------------------------------------------------------ directrices (editable)
FAMILIA = {
    "nombre": "Agujas: motores, cerrojos, comprobadores y calces",
    "codigos": r"^CFA",                                   # familia BPA
    "palabras": r"AGUJA|CERROJO|COMPROBADOR|CALCE|ACCIONAMIENTO EL",
    # elementos que se cuentan en el texto de la unidad y en el descompuesto
    "elementos": {
        "timoneria": {"texto": r"TIMONER", "recurso": r"TIMONER"},
        "cerrojo": {"texto": r"CERROJO", "recurso": r"CERROJO"},
        "calefactor": {"texto": r"CALEFAC", "recurso": r"CALEFAC"},
        "bastidor": {"texto": r"BASTIDOR", "recurso": r"BASTIDOR"},
    },
    # mano de obra: el último dígito 1 = nocturno en la BPA (MOM0000601, MOM0001001...)
    "mo_nocturna": r"^MOM\d{6}1$",
    "mo_diurna": r"^MOM\d{6}0$",
}
NUMEROS = {"UN": 1, "UNA": 1, "UNO": 1, "DOS": 2, "TRES": 3, "CUATRO": 4}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).upper().strip()


# ------------------------------------------------------------------ lectura BC3 (FIEBDC-3)
def leer_bc3(path):
    raw = open(path, "rb").read()
    try:
        txt = raw.decode("utf-8")
    except UnicodeDecodeError:
        txt = raw.decode("cp1252", errors="replace")
    txt = txt.replace("\r\n", "\n")
    C, D, T, M = {}, {}, {}, {}
    for r in re.split(r"\n?~", txt):
        if not r:
            continue
        f = r.split("|")
        t = f[0]
        if t == "C" and len(f) > 4:
            for code in f[1].split("\\"):
                if code:
                    p = (f[4].split("\\")[0] or "0").replace(",", ".")
                    try:
                        p = float(p)
                    except ValueError:
                        p = 0.0
                    C[code] = dict(ud=f[2], res=f[3], precio=p, tipo=f[6] if len(f) > 6 else "")
        elif t == "D" and len(f) > 2:
            parts = f[2].split("\\")
            ch = []
            for i in range(0, len(parts) - 2, 3):
                if parts[i]:
                    def num(x, d):
                        try:
                            return float(x.replace(",", ".")) if x.strip() else d
                        except ValueError:
                            return d
                    ch.append((parts[i], num(parts[i + 1], 1.0), num(parts[i + 2], 0.0), parts[i + 2].strip() == ""))
            D[f[1].rstrip("#")] = ch
        elif t == "T" and len(f) > 2:
            T[f[1]] = f[2]
        elif t == "M" and len(f) > 3:
            par, _, hijo = f[1].partition("\\")
            lines = f[4].split("\\") if len(f) > 4 else []
            L = []
            for i in range(0, len(lines) - 5, 6):
                if any(lines[i:i + 6]):
                    L.append(dict(com=lines[i + 1], n=lines[i + 2], l=lines[i + 3], a=lines[i + 4], h=lines[i + 5]))
            try:
                tot = float((f[3] or "0").replace(",", "."))
            except ValueError:
                tot = 0.0
            M.setdefault(hijo, []).append(dict(total=tot, lineas=L))
    return C, D, T, M


def mediciones(D, C):
    """cantidad total de cada partida en el presupuesto (suma de capítulos)."""
    med = defaultdict(float)
    for padre, hijos in D.items():
        if padre.endswith("#") or padre + "#" in C or (padre and padre in C and C[padre].get("res") and padre.isupper() is False):
            pass
        for h, fac, q, vacio in hijos:
            if h in C and not h.startswith("%") and h not in D or (h in D and not h.endswith("#")):
                pass
    # forma robusta: partidas = hijos de capítulos (códigos que terminan en '#')
    for padre, hijos in D.items():
        cod_padre = padre
        if (cod_padre + "#") in C or cod_padre.endswith("#"):
            for h, fac, q, vacio in hijos:
                if not h.endswith("#"):
                    med[h] += q * fac
    return med


def precio_desde_descompuesto(code, C, D):
    base, pct = 0.0, 0.0
    for h, fac, q, vacio in D.get(code, []):
        if h.startswith("%"):
            pct += q
            continue
        base += (0 if vacio else q * fac) * C.get(h, {}).get("precio", 0)
    return round(base * (1 + pct), 2), base, pct


# ------------------------------------------------------------------ lectura de pliego
def desdoblar_columnas(txt):
    """Pliegos a dos columnas (pdftotext -layout): pone la columna izquierda y luego la derecha de cada página."""
    from collections import Counter
    out = []
    for page in txt.split("\f"):
        lines = page.split("\n")
        w = max((len(l) for l in lines), default=0)
        if w < 120:
            out.append(page); continue
        c = Counter()
        for l in lines:
            for m in re.finditer(r"\s{3,}(?=\S)", l):
                if 0.3 * w < m.end() < 0.7 * w:
                    c[m.end()] += 1
        if not c or c.most_common(1)[0][1] < 8:
            out.append(page); continue
        mode = c.most_common(1)[0][0]
        pos = min(p for p, n in c.items() if abs(p - mode) <= 6 and n >= 3)
        L, R = [], []
        for l in lines:
            if len(l) > pos and l[pos - 1:pos] == " ":
                L.append(l[:pos].rstrip()); R.append(l[pos:].strip())
            elif len(l) <= pos:
                L.append(l.rstrip())
            else:
                g = [mm.end() for mm in re.finditer(r"\s{2,}(?=\S)", l) if abs(mm.end() - pos) <= 8]
                if g:
                    L.append(l[:g[0]].rstrip()); R.append(l[g[0]:].strip())
                else:
                    L.append(l.rstrip())
        out.append("\n".join(L) + "\n" + "\n".join(R))
    return "\f".join(out)


def articulo_pliego(pliego_txt, code):
    """Texto del artículo del pliego de esa partida, desde su cabecera hasta el siguiente artículo (salta el índice)."""
    if not pliego_txt:
        return ""
    for m in re.finditer(re.escape(code), pliego_txt, flags=re.I):
        cabecera = "\n".join(pliego_txt[m.start():].split("\n")[:4])
        if re.search(r"\.{8,}\s*\d+", cabecera) or "ART" not in norm(pliego_txt[max(0, m.start() - 80): m.start()]):
            continue
        fin = re.search(r"\n\s*ART[IÍ]CULO\s", pliego_txt[m.start() + 50: m.start() + 40000])
        return pliego_txt[m.start(): m.start() + 50 + (fin.start() if fin else 12000)]
    return ""


def contar_en_texto(texto, patron):
    """Cuántos elementos dice el texto que se suministran: 'CON 2 TIMONERIAS', 'CON DOS...', 'CON TIMONERIAS' (=1).
    No cuenta 'EQUIPADA CON UN CERROJO' (describe la aguja, no el suministro)."""
    t = norm(texto)
    m = re.search(r"(?<!EQUIPADA )(?<!EQUIPADO )CON\s+(\d+|UNA|UNO|UN|DOS|TRES|CUATRO)?\s*(JUEGOS? DE\s+)?" + patron, t)
    if not m:
        return 0
    v = m.group(1)
    return int(v) if v and v.isdigit() else NUMEROS.get(v, 1)


# ------------------------------------------------------------------ reglas
def reglas_partida(pr, code, C, D, T, M, med, pliego_txt, ref_desc, eliminados):
    H = []
    c = C[code]
    texto = (c["res"] or "") + " " + T.get(code, "")
    nt = norm(texto)
    q = med.get(code, 0.0)
    imp = round(q * c["precio"], 2)
    desc = D.get(code, [])

    def h(regla, evid, nivel="HECHO", efecto=None):
        H.append(dict(proyecto=pr, partida=code, resumen=c["res"][:120], medicion=q, precio=c["precio"],
                      importe=imp, regla=regla, evidencia=evid, nivel=nivel, efecto_ud=efecto))

    # R1 el precio no sale de su descompuesto
    p_calc, base, pct = precio_desde_descompuesto(code, C, D)
    if desc and abs(p_calc - c["precio"]) > 0.05:
        h("R1 Precio distinto de su descompuesto", f"precio {c['precio']} frente a {p_calc} recalculado")

    # R2 recurso con cantidad vacía
    for hh, fac, qq, vacio in desc:
        if vacio and not hh.startswith("%"):
            h("R2 Recurso en el descompuesto sin cantidad (no se paga)",
              f"{hh} {C.get(hh, {}).get('res', '')} a {C.get(hh, {}).get('precio', 0)} €",
              efecto=round(C.get(hh, {}).get("precio", 0) * (1 + pct), 2))

    # R3 código BPA alterado (letra añadida) o renombrado respecto a otros proyectos
    for hh, fac, qq, vacio in desc:
        m = re.match(r"^([A-Z]{2}\d{8})([A-Z])$", hh)
        if m:
            base_cod = m.group(1)
            ref = ref_desc.get(base_cod)
            txt_ref = f" En otros proyectos {base_cod} = «{ref[0]}» a {ref[1]} €." if ref else ""
            h("R3 Código BPA con letra añadida",
              f"{hh} «{C.get(hh, {}).get('res', '')}» a {C.get(hh, {}).get('precio', 0)} €.{txt_ref}",
              efecto=round((ref[1] - C.get(hh, {}).get("precio", 0)) * qq * (1 + pct), 2) if ref else None)
        elif hh in ref_desc and norm(ref_desc[hh][0])[:25] != norm(C.get(hh, {}).get("res", ""))[:25]:
            h("R3 Recurso BPA con descripción distinta a la de otros proyectos",
              f"{hh} «{C.get(hh, {}).get('res', '')}» / referencia «{ref_desc[hh][0]}»", "REVISAR")

    # R4 recurso eliminado en la BPA 2026
    for hh, fac, qq, vacio in desc:
        if hh in eliminados:
            h("R4 Recurso eliminado en la BPA 2026 (NAG 9-0-0.1)", f"{hh} {eliminados[hh]}".strip())

    # R5 elementos: texto de la unidad frente a descompuesto
    desmontaje = re.search(r"LEVANTE|DESMONTAJE|RETIRADA|CONEXIONADO DE ACCIONAMIENTO", nt)
    for el, pat in FAMILIA["elementos"].items():
        n_txt = 0 if desmontaje else contar_en_texto(texto, pat["texto"])
        n_rec = sum((0 if v else qq) for hh, fac, qq, v in desc
                    if re.search(pat["recurso"], norm(C.get(hh, {}).get("res", ""))))
        if n_txt and n_rec < n_txt:
            h(f"R5 El texto pide {n_txt} {el} y el descompuesto paga {n_rec:g}",
              f"texto: «{texto[:160].strip()}»")

    # R6 diurno / nocturno: título, texto, mano de obra y pliego
    mo_n = any(re.match(FAMILIA["mo_nocturna"], hh) for hh, *_ in desc)
    mo_d = any(re.match(FAMILIA["mo_diurna"], hh) for hh, *_ in desc)
    decl = "N" if re.search(r"\(N[E]?/|NOCTURN", nt) else ("D" if re.search(r"\(D[E]?/|DIURN", nt) else "")
    art = articulo_pliego(pliego_txt, code)
    na = norm(art)
    pl = "N" if re.search(r"HORARIO NOCTURNO|TRABAJO: ?NOCTURNO", na) and not re.search(r"HORARIO DIURNO|TRABAJO: ?DIURNO", na) else ""
    if decl == "N" and mo_d and not mo_n:
        h("R6 Unidad nocturna con mano de obra diurna", "título/texto nocturno, MOM...0 en el descompuesto")
    if decl == "D" and mo_n and not mo_d:
        h("R6 Unidad diurna con mano de obra nocturna", "título/texto diurno, MOM...1 en el descompuesto")
    if pl == "N" and mo_d and not mo_n:
        h("R6 El pliego habla de trabajo nocturno y el descompuesto es diurno",
          "artículo del pliego: «" + (re.search(r"[^.]*(?:horario|trabajo:?)\s*nocturno[^.]*", art, re.I) or re.search(r".{0,80}", art)).group(0).strip()[:200] + "»")

    # R7 pliego: elementos listados en materiales frente a texto y descompuesto
    if art:
        for el, pat in FAMILIA["elementos"].items():
            m = re.search(r"[•\-]\s*(\d+)\s+(JUEGOS? DE\s+)?" + pat["texto"], na)
            if m:
                n_pl = int(m.group(1))
                n_txt = contar_en_texto(texto, pat["texto"])
                if n_txt and n_pl != n_txt:
                    h(f"R7 Pliego y texto de la unidad no coinciden en {el}",
                      f"pliego (materiales) lista {n_pl}, texto de la unidad {n_txt}")
        if re.search(r"CALEFAC", na) and not any(
                re.search("CALEFAC", norm(C.get(hh, {}).get("res", ""))) and not v for hh, f_, qq, v in desc):
            h("R7 El pliego incluye calefactor y el descompuesto no lo paga",
              "artículo del pliego: «" + re.search(r"[^.\n]*calefact[^.\n]*", art, re.I).group(0).strip()[:160] + "»")

    # R8 aparato multimotor medido como "aguja sencilla"
    for bloque in M.get(code, []):
        cants = []
        for L in bloque["lineas"]:
            try:
                cants.append(float(L["n"]))
            except (ValueError, TypeError):
                pass
        multi = [x for x in cants if x >= 3]
        if "SENCILLA" in nt and multi and len(multi) >= max(2, len(cants) // 3):
            h("R8 Aparatos con 3 o más motores medidos como «aguja sencilla»",
              f"líneas de medición con {sorted(set(int(x) for x in multi))} ud por aparato; comprobar timonerías y bastidores por punto",
              "REVISAR")
            break
    return H


def es_familia(code, res):
    return re.search(FAMILIA["codigos"], code) or re.search(FAMILIA["palabras"], norm(res))


def analizar(lote, salida):
    os.makedirs(salida, exist_ok=True)
    elim = json.load(open(os.path.join(DATOS, "bpa2026_eliminados.json"), encoding="utf-8"))["codigos"]
    cargados = []
    ref = {}   # recurso -> (descripcion, precio) de proyectos donde NO está alterado
    for p in lote:
        C, D, T, M = leer_bc3(p["bc3"])
        pl = desdoblar_columnas(open(p["pliego"], encoding="utf-8", errors="replace").read()) if p.get("pliego") else ""
        cargados.append((p["proyecto"], C, D, T, M, pl))
        for k, v in C.items():
            if re.match(r"^[A-Z]{2}\d{8}$", k) and k not in ref and v["res"]:
                ref[k] = (v["res"], v["precio"])
    # la referencia buena es la mayoritaria entre proyectos
    votos = defaultdict(lambda: defaultdict(int))
    for _, C, *_ in cargados:
        for k, v in C.items():
            if re.match(r"^[A-Z]{2}\d{8}$", k) and v["res"]:
                votos[k][(norm(v["res"])[:40], v["res"], v["precio"])] += 1
    for k, opts in votos.items():
        (_, res, pr), _n = max(opts.items(), key=lambda kv: kv[1])
        ref[k] = (res, pr)

    hall = []
    for pr, C, D, T, M, pl in cargados:
        med = mediciones(D, C)
        for code, c in C.items():
            if code.endswith("#") or code not in D or not med.get(code):
                continue
            if not es_familia(code, c["res"]):
                continue
            hall += reglas_partida(pr, code, C, D, T, M, med, pl, ref, elim)

    json.dump(hall, open(os.path.join(salida, "hallazgos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ref, open(os.path.join(salida, "referencia_recursos.json"), "w", encoding="utf-8"), ensure_ascii=False)
    campos = ["proyecto", "partida", "resumen", "medicion", "precio", "importe", "regla", "nivel", "efecto_ud", "evidencia"]
    with open(os.path.join(salida, "hallazgos.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, campos, delimiter=";")
        w.writeheader()
        for x in hall:
            w.writerow({k: x.get(k) for k in campos})
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Hallazgos agujas"
        ws.append([c.capitalize().replace("_", " ") for c in campos])
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="DDE6F0")
        for x in hall:
            ws.append([x.get(k) for k in campos])
        for col, wd in zip("ABCDEFGHIJ", [9, 13, 50, 10, 11, 14, 55, 9, 10, 90]):
            ws.column_dimensions[col].width = wd
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        wb.save(os.path.join(salida, "hallazgos.xlsx"))
    except ImportError:
        pass
    return hall


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proyecto")
    ap.add_argument("--bc3")
    ap.add_argument("--pliego")
    ap.add_argument("--lote")
    ap.add_argument("--salida", default="salida_agujas")
    a = ap.parse_args()
    if a.lote:
        lote = json.load(open(a.lote, encoding="utf-8"))
    elif a.bc3:
        lote = [dict(proyecto=a.proyecto or os.path.basename(a.bc3), bc3=a.bc3, pliego=a.pliego)]
    else:
        ap.error("indica --bc3 o --lote")
    H = analizar(lote, a.salida)
    print(f"{len(H)} hallazgos en {len(set(h['partida'] + h['proyecto'] for h in H))} partidas -> {a.salida}")
