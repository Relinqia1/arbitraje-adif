#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base acumulativa de arbitraje normativo y de partidas para proyectos Adif.

Uso:
  python arbitraje_base.py anadir "NOMBRE PROYECTO" --bc3 presupuesto.bc3 --docs pliego.pdf memoria.pdf
  python arbitraje_base.py anadir "NOMBRE PROYECTO" --docs pliego.pdf          (sin BC3: solo normativa)
  python arbitraje_base.py excel                                              (regenera el Excel)
  python arbitraje_base.py listar

Datos en ./datos:
  catalogo_normas.json   catálogo de la carpeta de normativa (vigente / derogada por código)
  control_cambios.json   tabla "Control de cambios y versiones" de cada norma vigente
  cambios_impacto.json   cambios de edición con impacto económico y a qué partidas afectan (se amplía a mano)
  base.json              la base: un registro por proyecto (se crea sola)
Necesita: python3, openpyxl y pdftotext (poppler) para leer PDF.
"""
import sys, os, re, json, argparse, subprocess, collections, datetime, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(HERE, "datos")
BASE = os.path.join(DAT, "base.json")
XLSX = os.path.join(HERE, "Base_arbitraje_Adif.xlsx")

def jload(name, default=None):
    p = os.path.join(DAT, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def jsave(name, obj):
    with open(os.path.join(DAT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- BC3
def parse_bc3(path):
    raw = open(path, "rb").read().decode("cp1252", errors="replace")
    C, D = {}, {}
    for r in raw.split("~"):
        if not r.strip():
            continue
        f = r.rstrip("\r\n").split("|")
        g = lambda i: f[i] if len(f) > i else ""
        if f[0] == "C":
            for code in f[1].split("\\"):
                if not code:
                    continue
                c = code.rstrip("#")
                try:
                    p = float(g(4).split("\\")[0]) if g(4).split("\\")[0] else None
                except ValueError:
                    p = None
                C[c] = dict(raw=code, unit=g(2).strip(), summ=g(3).strip(), price=p, date=g(5))
        elif f[0] == "D":
            par = f[1].rstrip("#")
            items = f[2].split("\\") if len(f) > 2 else []
            ch = []
            for i in range(0, len(items) - 2, 3):
                if items[i]:
                    try:
                        q = float(items[i + 2] or 1)
                    except ValueError:
                        q = None
                    ch.append((items[i].rstrip("#"), items[i + 1], q))
            D[par] = ch
    return C, D

def quantities(C, D):
    roots = [k for k, c in C.items() if c["raw"].endswith("##")]
    qty = collections.Counter()
    def walk(code, mult, depth=0):
        if depth > 25:
            return
        for ch, _f, q in D.get(code, []):
            q = q or 0
            if C.get(ch, {}).get("raw", "").endswith("#"):
                walk(ch, mult * q, depth + 1)
            else:
                qty[ch] += mult * q
    for r in roots:
        walk(r, 1)
    return qty

TAG = re.compile(r"\(\s*([A-Z\-]{0,3})\s*/\s*([^/()]*?)\s*/\s*([A-Z\-]{0,3})\s*\)\s*\.?\s*$")
def es_recurso_no_bpa(code):
    return bool(re.match(r"^.{6}W", code) or re.match(r"^...W", code) or re.match(r"^....W", code)
                or (code.endswith("N") and re.match(r"^M[NQO]", code)))

def analizar_bc3(path, todos_recursos):
    C, D = parse_bc3(path)
    Q = quantities(C, D)
    partidas, flags = [], []
    pem = sum(q * (C[k]["price"] or 0) for k, q in Q.items() if k in C)
    for code, q in Q.items():
        c = C.get(code)
        if not c or not c["price"]:
            continue
        amt = q * c["price"]
        s, u = c["summ"], c["unit"].upper()
        w = len(code) > 3 and code[3] == "W"
        m = TAG.search(s)
        partidas.append(dict(codigo=code, ud=c["unit"], resumen=s, medicion=round(q, 3), precio=c["price"],
                             importe=round(amt, 2), precio_nuevo=w,
                             trabajo=m.group(1) if m else "", banda=m.group(2) if m else "", condicion=m.group(3) if m else ""))
        dec = D.get(code, [])
        f = []
        alz = u in ("PA", "PAJ", "PAI", "PJ") or re.search(r"(?i)alzad|a justificar", s)
        if alz and not dec: f.append("Alzada sin descomposición")
        elif alz: f.append("Alzada descompuesta")
        if w and not dec and not alz: f.append("Precio nuevo sin descomposición")
        if s.startswith("["): f.append("Precio de tecnólogo " + s[:s.find("]") + 1])
        plug = []
        for ch, _f, qq in dec:
            cc = C.get(ch, {})
            pr = cc.get("price") or 0
            if es_recurso_no_bpa(ch) and pr * (qq or 0) > 0:
                share = pr * (qq or 0) / c["price"]
                rnd = pr >= 100 and abs(pr - round(pr, -2)) < 0.01
                plug.append(dict(codigo=ch, resumen=cc.get("summ", "")[:90], precio=pr, peso=round(share, 3), redondo=rnd))
            # recurso BPA renombrado: mismo código + 'N' con otra descripción
            if ch.endswith("N") and ch[:-1] in todos_recursos:
                orig = todos_recursos[ch[:-1]]
                if orig[:20].lower() != cc.get("summ", "")[:20].lower():
                    f.append("Recurso BPA renombrado: %s '%s' (en BPA es '%s') a %.2f €" % (ch, cc.get("summ", "")[:50], orig[:50], pr))
        big = [p for p in plug if p["peso"] >= 0.15]
        if big:
            f.append("Recurso no BPA pesa %d%% del precio%s" % (round(100 * sum(p["peso"] for p in big)),
                                                             " (importe redondo)" if any(p["redondo"] for p in big) else ""))
        if u in ("UD", "PA", "PAJ", "PAI") and abs(q - round(q)) > 0.01:
            f.append("Medición no entera en %s" % c["unit"])
        if u == "UD" and q >= 1000 and c["price"] < 50 and w:
            f.append("Medición artificial (%d ud x %.2f €)" % (q, c["price"]))
        if abs(q - 1) < 1e-6 and u.lower() in ("m", "m2", "m3", "ml", "kg", "t", "tkm", "m²", "m³"):
            f.append("Precio testigo (medición 1 %s)" % c["unit"])
        if f:
            flags.append(dict(codigo=code, ud=c["unit"], resumen=s[:200], medicion=round(q, 3), precio=c["price"],
                              importe=round(amt, 2), pct_pem=round(100 * amt / pem, 3) if pem else 0,
                              precio_nuevo=w, motivos=f, recursos_no_bpa=plug))
    # precios nuevos fuera de su familia BPA
    fam = collections.defaultdict(collections.Counter)
    stop = set("suministro montaje instalación instalacion incluso incluye para con tipo totalmente".split())
    tok = lambda s: set(x for x in re.findall(r"[a-záéíóúñ]{4,}", s.lower()) if x not in stop)
    for k, c in C.items():
        if re.match(r"^[A-Z]{3}\d{3}", k):
            fam[k[:3]].update(tok(c["summ"]))
    fl = {x["codigo"]: x for x in flags}
    for p in partidas:
        if p["precio_nuevo"] and p["codigo"][:3] in fam:
            t = tok(p["resumen"])
            sc = len([x for x in t if fam[p["codigo"][:3]][x] >= 2]) / max(1, len(t))
            if sc < 0.2:
                msg = "Precio nuevo fuera de su familia BPA %s" % p["codigo"][:3]
                if p["codigo"] in fl:
                    fl[p["codigo"]]["motivos"].append(msg)
                else:
                    x = dict(p); x["motivos"] = [msg]; x["recursos_no_bpa"] = []
                    x["pct_pem"] = round(100 * p["importe"] / pem, 3) if pem else 0
                    flags.append(x); fl[p["codigo"]] = x
    # alzadas repetidas
    cnt = collections.Counter((x["precio"], x["resumen"][:60]) for x in flags if any("Alzada" in m for m in x["motivos"]))
    for x in flags:
        n = cnt.get((x["precio"], x["resumen"][:60]), 0)
        if n > 1:
            x["motivos"].append("Alzada repetida x%d" % n)
    recursos = {k: [c["summ"][:120], c["price"]] for k, c in C.items()
                if re.match(r"^(M[NOQ]|AU|%)", k) and c["price"] is not None}
    fecha = ""
    for k, c in C.items():
        if c["raw"].endswith("##"):
            fecha = c["date"]
    return dict(pem=round(pem, 2), n_partidas=len(partidas), fecha_bc3=fecha,
                partidas=partidas, cuadre=flags, recursos=recursos)

# ---------------------------------------------------------------- Normativa citada
PAT = re.compile(r"\b(ET)\s*\.?\s*(0?3)\s*[\.\s]\s*(\d{3})\s*[\.\s]\s*(\d{3})\s*[\.\s]\s*(\d)\b|\b(NAP|NAG|NAV|NAE|NAS|NAT|NAI|NRS|ITS|IGP|PPT|NAPN)[\s\-\.]*(\d(?:[\s\-\.]\d){0,4})(?!\d)")
ORD = {"primera": 1, "segunda": 2, "tercera": 3, "cuarta": 4, "quinta": 5, "sexta": 6, "séptima": 7, "octava": 8}

def clave(m):
    if m.group(1):
        return "ET 03.%s.%s.%s" % (m.group(3), m.group(4), m.group(5))
    t = m.group(6); n = re.sub(r"\s", "", m.group(7)); d = re.sub(r"\D", "", n)
    if len(d) == 4 and re.search(r"[\-\.]", n):
        return "%s %s-%s-%s.%s" % (t, *d)
    return "%s %s" % (t, d)

def ed_etiqueta(lbl, code):
    s = lbl.upper().replace(code.upper(), "").replace(code.upper().replace(" ", ""), "")
    if "2026" in s: return 2026
    m = re.search(r"ED\s*(\d+)", s) or re.search(r"_(\d+)", s)
    return int(m.group(1)) if m else 1

def ed_citada(ctx, code):
    i = ctx.find(code.split()[-1][:6]); tail = ctx[max(0, i):i + 220]
    m = re.match(r"[\d\.\-]+\s*_\s*(?:ED)?\s*(\d)", tail, re.I)
    if m: return int(m.group(1))
    m = (re.search(r"(\d)\s*[ªa]\s*\.?\s*(ed|edici)", tail, re.I) or re.search(r"(?<![A-Z])ED\.?\s*(\d)\b", tail, re.I)
         or re.search(r"edici[oó]n\s*(\d)", tail, re.I))
    if m: return int(m.group(1))
    m = re.search(r"(primera|segunda|tercera|cuarta|quinta|sexta|séptima|octava)\s+edici", tail, re.I)
    return ORD[m.group(1).lower()] if m else None

def texto(path):
    if path.lower().endswith(".txt"):
        return open(path, errors="ignore").read()
    out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True)
    return out.stdout.decode("utf-8", errors="ignore")

def analizar_docs(paths, cat):
    R = collections.defaultdict(list)
    for p in paths:
        t = texto(p)
        for m in PAT.finditer(t):
            ctx = re.sub(r"\s+", " ", t[max(0, m.start() - 120):m.end() + 160])
            R[clave(m)].append((os.path.basename(p)[:60], ctx))
    citas = {}
    for k, v in R.items():
        e = cat.get(k)
        ces = [x for x in (ed_citada(c, k) for _, c in v) if x]
        ce = min(ces) if ces else None
        if not e:
            est, ve = "No está en la carpeta de normativa", None
        elif e["VIG"] and not e["DER"]:
            est, ve = "Vigente (sin versiones derogadas)", e["VIG"][0]
        elif e["VIG"]:
            vn = max(ed_etiqueta(l, k) for l in e["VIG"]); ve = e["VIG"][0]
            if ce is None: est = "Sin edición indicada (hay versiones derogadas)"
            elif vn != 2026 and ce < vn: est = "Edición antigua (cita %s, vigente %s)" % (ce, vn)
            else: est = "Edición vigente"
        else:
            est, ve = "Solo existe derogada", (e["DER"][0] if e["DER"] else None)
        citas[k] = dict(estado=est, ed_citada=ce, vigente=ve, n=len(v), doc=v[0][0], contexto=v[0][1][:260])
    return citas

# ---------------------------------------------------------------- Exposición a cambios
def exposicion(partidas, cambios):
    out = []
    for cb in cambios:
        pr = re.compile(cb["patron_resumen"], re.I) if cb.get("patron_resumen") else None
        pc = re.compile(cb["patron_codigo"]) if cb.get("patron_codigo") else None
        sel = [p for p in partidas if (not pr or pr.search(p["resumen"])) and (not pc or pc.search(p["codigo"]))]
        if sel:
            out.append(dict(id=cb["id"], norma=cb["norma"], edicion=cb["edicion"], n=len(sel),
                            importe=round(sum(p["importe"] for p in sel), 2),
                            partidas=[p["codigo"] for p in sorted(sel, key=lambda p: -p["importe"])][:40]))
    return out

# ---------------------------------------------------------------- Novedades frente a la base
def novedades(nombre, reg, base):
    nov = []
    vistos = set(k for n, r in base["proyectos"].items() if n != nombre for k in r.get("citas", {}))
    nuevas = sorted(set(reg.get("citas", {})) - vistos)
    if nuevas:
        nov.append(("Normas citadas por primera vez en la base", len(nuevas), ", ".join(nuevas[:40])))
    precios = collections.defaultdict(list)
    for n, r in base["proyectos"].items():
        if n == nombre: continue
        for k, (d, p) in r.get("recursos", {}).items():
            precios[k].append(p)
    if reg.get("recursos"):
        nuevos = [k for k in reg["recursos"] if k not in precios]
        nov.append(("Recursos (materiales/mano de obra/maquinaria) nuevos en la base", len(nuevos), ", ".join(nuevos[:30])))
        dif = []
        for k, (d, p) in reg["recursos"].items():
            if k in precios and p and precios[k] and not es_recurso_no_bpa(k):
                med = statistics.median(precios[k])
                if med and abs(p - med) / med > 0.10:
                    dif.append("%s %s: %.2f vs mediana %.2f" % (k, d[:40], p, med))
        nov.append(("Recursos con precio >10% distinto de la mediana de la base", len(dif), " | ".join(dif[:25])))
        mot = collections.Counter(re.sub(r"[\(\:].*|\d+%.*|x\d+", "", m).strip() for x in reg.get("cuadre", []) for m in x["motivos"])
        nov.append(("Señales de cuadre detectadas", sum(mot.values()), "; ".join("%s: %d" % kv for kv in mot.most_common())))
    for e in reg.get("exposicion", []):
        nov.append(("Exposición a %s %s [%s]" % (e["norma"], e["edicion"], e["id"]), e["n"], "%.0f €" % e["importe"]))
    return [dict(proyecto=nombre, fecha=reg["fecha_carga"], tipo=a, n=b, detalle=c) for a, b, c in nov]

# ---------------------------------------------------------------- Excel
def excel(base):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = openpyxl.Workbook()
    hdr = lambda ws: [setattr(c, "font", Font(bold=True, color="FFFFFF")) or setattr(c, "fill", PatternFill("solid", fgColor="1F4E78")) for c in ws[1]]
    def sheet(title, cols, rows, widths):
        ws = wb.create_sheet(title)
        ws.append(cols); hdr(ws)
        for r in rows: ws.append(list(r))
        for i, w in enumerate(widths):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        return ws
    ws = wb.active; ws.title = "LEEME"
    for line in [
        "Base acumulativa de arbitraje normativo y de partidas (proyectos Adif de señalización)",
        "Se amplía con: python arbitraje_base.py anadir \"NOMBRE\" --bc3 fichero.bc3 --docs pliego.pdf memoria.pdf",
        "Hojas: Proyectos · Novedades (qué aporta cada proyecto al cargarlo) · Citas (normas citadas y su estado) · Normas (control de cambios de la edición vigente)",
        "Cambios con impacto (catálogo de cambios de edición que mueven precio) · Exposición (importe de cada proyecto afectado por cada cambio)",
        "Partidas a cuadrar (señales automáticas de partidas forzadas) · Partidas nuevas (propuestas razonadas) · Recursos (precio de cada material/MO/maquinaria por proyecto)",
        "Las señales automáticas son indicios para revisar a mano, no conclusiones. La valoración jurídica de una reclamación necesita abogado.",
        "Generado: " + datetime.datetime.now().strftime("%d/%m/%Y %H:%M")]:
        ws.append([line])
    ws.column_dimensions["A"].width = 160; ws["A1"].font = Font(bold=True, size=13)
    P = base["proyectos"]
    rows = []
    for n, r in P.items():
        mot = collections.Counter()
        imp = collections.Counter()
        for x in r.get("cuadre", []):
            for m in x["motivos"]:
                k = re.sub(r"[\(\:].*|\d+%.*|x\d+|\[.*", "", m).strip(); mot[k] += 1; imp[k] += x["importe"]
        est = collections.Counter(c["estado"].split(" (")[0] for c in r.get("citas", {}).values())
        rows.append((n, r["fecha_carga"], r.get("pem"), r.get("n_partidas"), len(r.get("citas", {})),
                     est.get("Edición antigua", 0), est.get("Sin edición indicada", 0), est.get("Solo existe derogada", 0),
                     round(sum(p["importe"] for p in r.get("partidas", []) if p["precio_nuevo"]), 0) if r.get("partidas") else None,
                     round(imp["Alzada sin descomposición"], 0) if r.get("partidas") else None,
                     mot.get("Precio testigo", 0) if r.get("partidas") else None,
                     ", ".join(r.get("docs", []))[:300]))
    sheet("Proyectos", ["Proyecto", "Cargado", "PEM €", "Nº partidas", "Normas citadas", "Citas edición antigua",
                        "Citas sin edición", "Citas solo derogadas", "Precios nuevos (W) €", "Alzadas sin descomponer €",
                        "Precios testigo (medición 1)", "Documentos leídos"], rows, [22, 12, 14, 10, 10, 10, 10, 10, 14, 14, 12, 80])
    sheet("Novedades", ["Proyecto", "Fecha carga", "Qué aporta", "Nº", "Detalle"],
          [(x["proyecto"], x["fecha"], x["tipo"], x["n"], x["detalle"]) for x in base.get("novedades", [])], [22, 12, 55, 8, 120])
    rows = []
    for n, r in P.items():
        for k, c in sorted(r.get("citas", {}).items()):
            rows.append((n, k, c["estado"], c["ed_citada"], c["vigente"], c["n"], c["doc"], c["contexto"]))
    sheet("Citas", ["Proyecto", "Norma", "Estado", "Edición citada", "Vigente en carpeta", "Nº citas", "Documento", "Contexto"],
          rows, [22, 20, 40, 10, 30, 8, 30, 100])
    cc = jload("control_cambios.json", {})
    citadas = collections.Counter(k for r in P.values() for k in r.get("citas", {}))
    rows = []
    for k, n in citadas.most_common():
        c = cc.get(k) or next((v for kk, v in cc.items() if kk.startswith(k + "_")), None)
        rows.append((k, n, (c or {}).get("ultimo"), ((c or {}).get("cc") or "")[:1500]))
    ws = sheet("Normas", ["Norma", "Nº proyectos que la citan", "Año último cambio", "Control de cambios (texto de la norma vigente)"],
               rows, [20, 12, 10, 160])
    for row in ws.iter_rows(min_row=2):
        row[3].alignment = Alignment(wrap_text=True, vertical="top")
    cambios = jload("cambios_impacto.json", [])
    sheet("Cambios con impacto", ["Id", "Norma", "Edición", "Área", "Qué cambia", "Efecto en coste", "¿Partida nueva?"],
          [(c["id"], c["norma"], c["edicion"], c["area"], c["cambio"], c["efecto"], c["partida_nueva"]) for c in cambios],
          [12, 18, 22, 22, 90, 18, 90])
    rows = []
    for n, r in P.items():
        for e in r.get("exposicion", []):
            rows.append((n, e["id"], e["norma"], e["edicion"], e["n"], e["importe"],
                         round(100 * e["importe"] / r["pem"], 2) if r.get("pem") else None, ", ".join(e["partidas"][:15])))
    sheet("Exposición", ["Proyecto", "Cambio", "Norma", "Edición", "Nº partidas", "Importe €", "% PEM", "Partidas principales"],
          rows, [22, 12, 18, 22, 10, 14, 8, 100])
    rows = []
    for n, r in P.items():
        for x in sorted(r.get("cuadre", []), key=lambda x: -x["importe"]):
            rows.append((n, x["codigo"], x["ud"], x["resumen"], x["medicion"], x["precio"], x["importe"], x["pct_pem"],
                         " | ".join(x["motivos"]),
                         "; ".join("%s %s %.2f € (%d%%)" % (p["codigo"], p["resumen"][:50], p["precio"], round(100 * p["peso"]))
                                   for p in x["recursos_no_bpa"] if p["peso"] >= 0.15)[:400]))
    sheet("Partidas a cuadrar", ["Proyecto", "Código", "Ud", "Descripción", "Medición", "Precio €", "Importe €", "% PEM",
                                 "Señales", "Recursos no BPA que forman el precio"], rows, [22, 13, 6, 80, 10, 11, 12, 7, 70, 80])
    prop = jload("propuestas.json", [])
    sheet("Partidas nuevas", ["Proyecto", "Partida actual", "Importe actual €", "Alcance que exige (norma/pliego)",
                              "Qué paga realmente la partida", "Partida nueva / contradictoria propuesta", "Fuerza del argumento", "Comprobado en"],
          [(p["proyecto"], p["partida"], p.get("importe"), p["exige"], p["paga"], p["propuesta"], p["fuerza"], p["fuente"]) for p in prop],
          [10, 34, 13, 60, 60, 60, 14, 50])
    allk = sorted(set(k for r in P.values() for k in r.get("recursos", {})))
    names = [n for n, r in P.items() if r.get("recursos")]
    rows = []
    for k in allk:
        vals = [P[n]["recursos"].get(k, [None, None])[1] for n in names]
        desc = next(P[n]["recursos"][k][0] for n in names if k in P[n]["recursos"])
        v = [x for x in vals if x]
        spread = round(100 * (max(v) - min(v)) / min(v), 1) if len(v) > 1 and min(v) else None
        rows.append([k, desc] + vals + [spread])
    sheet("Recursos", ["Código", "Descripción"] + names + ["Dispersión %"], rows, [14, 70] + [12] * len(names) + [10])
    wb.save(XLSX)
    return XLSX

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd")
    a = sp.add_parser("anadir"); a.add_argument("nombre"); a.add_argument("--bc3"); a.add_argument("--docs", nargs="*", default=[])
    sp.add_parser("excel"); sp.add_parser("listar")
    args = ap.parse_args()
    base = jload("base.json", {"proyectos": {}, "novedades": []})
    if args.cmd == "anadir":
        cat = jload("catalogo_normas.json", {})
        todos = {}
        for r in base["proyectos"].values():
            for k, (d, p) in r.get("recursos", {}).items():
                todos.setdefault(k, d)
        reg = dict(fecha_carga=datetime.date.today().isoformat(), docs=[os.path.basename(x) for x in args.docs])
        if args.bc3:
            reg.update(analizar_bc3(args.bc3, todos))
            reg["docs"].append(os.path.basename(args.bc3))
            reg["exposicion"] = exposicion(reg["partidas"], jload("cambios_impacto.json", []))
        if args.docs:
            reg["citas"] = analizar_docs(args.docs, cat)
        base["proyectos"][args.nombre] = reg
        base["novedades"] = [x for x in base["novedades"] if x["proyecto"] != args.nombre] + novedades(args.nombre, reg, base)
        jsave("base.json", base)
        print("Proyecto %s cargado. Novedades:" % args.nombre)
        for x in base["novedades"]:
            if x["proyecto"] == args.nombre:
                print(" - %s: %s  %s" % (x["tipo"], x["n"], x["detalle"][:200]))
        print("Excel:", excel(base))
    elif args.cmd == "excel":
        print(excel(base))
    elif args.cmd == "listar":
        for n, r in base["proyectos"].items():
            print(n, r["fecha_carga"], r.get("pem"), len(r.get("citas", {})), "citas")
    else:
        ap.print_help()

if __name__ == "__main__":
    main()
