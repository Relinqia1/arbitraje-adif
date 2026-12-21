#!/usr/bin/env python3
"""
Agente 1 · Buscador de proyectos constructivos de Adif en la Plataforma de Contratación del Sector Público (PLACSP).

Sin IA y sin dependencias externas (solo Python estándar). Funciona en el contenedor o en el PC del cliente.

Qué hace:
  1. Descarga los ficheros de datos abiertos de PLACSP (ATOM/CODICE, zip mensual o anual), o lee los que ya tengas.
  2. Se queda con las licitaciones de Adif / Adif AV de tipo OBRAS (o todas con --todos-tipos).
  3. Marca la familia (CMS, electrificación, vía, plataforma, estaciones, telecom...) por palabras del objeto.
  4. Guarda un inventario (SQLite + CSV) con expediente, objeto, importe, estado, CPV, enlaces y documentos.
  5. Opcional: descarga los documentos (pliegos, proyecto, anuncios de modificación) a una carpeta por expediente.

Uso típico:
  python agente_licitaciones.py inventario --desde 2018 --hasta 2026 --salida C:\\ruta\\placsp
  python agente_licitaciones.py descargar --salida C:\\ruta\\placsp --familia CMS --max-mb 400
"""
import argparse, csv, io, json, os, re, sqlite3, sys, time, unicodedata, urllib.request, zipfile
import xml.etree.ElementTree as ET

BASE = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3"
UA = "agente-licitaciones/1.0"

TIPOS = {"1": "Suministros", "2": "Servicios", "3": "Obras", "21": "Gestión de servicios públicos",
         "31": "Concesión de obras públicas", "40": "Colaboración público-privada", "7": "Administrativo especial",
         "8": "Privado", "50": "Patrimonial"}

FAMILIAS = [  # orden = prioridad
    ("CMS", r"SENALIZACION|ENCLAVAMIENTO|ERTMS|ETCS|CONTROL[ -]MANDO|\bCTC\b|BLOQUEO|ASFA|INSTALACIONES DE SEGURIDAD|IISS|CIRCUITOS? DE VIA|CONTADORES DE EJES|PASOS? A NIVEL"),
    ("Telecomunicaciones", r"TELECOMUNICACION|GSM-?R|FIBRA OPTICA|RADIOTELEFONIA|COMUNICACIONES"),
    ("Electrificacion", r"ELECTRIFICACION|CATENARIA|SUBESTACION|LINEA AEREA DE CONTACTO|ENERGIA|TELEMANDO DE ENERGIA|AUTOTRANSFORMADOR"),
    ("Via", r"\bVIA\b|DESVIOS?|RENOVACION|CARRIL|BALASTO|TRAVIESAS|APARATOS DE VIA"),
    ("Plataforma", r"PLATAFORMA|TUNEL|VIADUCTO|MOVIMIENTO DE TIERRAS|TRINCHERA|TERRAPLEN|DRENAJE|INTEGRACION"),
    ("Estaciones", r"ESTACION|APEADERO|ANDEN|MARQUESINA|ACCESIBILIDAD|EDIFICIO"),
]


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").upper()


def familia(objeto):
    t = norm(objeto)
    for nombre, pat in FAMILIAS:
        if re.search(pat, t):
            return nombre
    return "Otros"


# ---------------------------------------------------------------- XML (sin depender de prefijos de espacio de nombres)
def ln(tag):
    return tag.rsplit("}", 1)[-1]


def hijos(e, nombre):
    return [c for c in e if ln(c.tag) == nombre]


def primero(e, *ruta):
    """Primer descendiente siguiendo la ruta de nombres locales (cada paso busca en cualquier profundidad)."""
    cur = e
    for paso in ruta:
        nxt = None
        for d in cur.iter():
            if d is not cur and ln(d.tag) == paso:
                nxt = d
                break
        if nxt is None:
            return None
        cur = nxt
    return cur


def texto(e, *ruta):
    n = primero(e, *ruta) if ruta else e
    return (n.text or "").strip() if n is not None and n.text else ""


def documentos(cfs):
    """Pliegos y documentos enlazados: devuelve [(tipo, nombre, url)]."""
    out = []
    for tipo in ("LegalDocumentReference", "TechnicalDocumentReference", "AdditionalDocumentReference",
                 "GeneralDocument"):
        for d in cfs.iter():
            if ln(d.tag) != tipo:
                continue
            nombre = texto(d, "ID") or texto(d, "FileName")
            uri = texto(d, "URI")
            if uri:
                out.append((tipo.replace("DocumentReference", ""), nombre, uri))
    return out


def avisos(cfs):
    """Tipos de anuncio publicados (para detectar anuncios de modificación)."""
    return sorted({texto(v, "NoticeTypeCode") for v in cfs.iter() if ln(v.tag) == "ValidNoticeInfo"} - {""})


def parse_entry(entry):
    cfs = primero(entry, "ContractFolderStatus")
    if cfs is None:
        return None
    link = ""
    for l in hijos(entry, "link"):
        link = l.get("href", "") or link
    organo = texto(cfs, "LocatedContractingParty", "PartyName", "Name")
    pp = primero(cfs, "ProcurementProject")
    objeto = texto(pp, "Name") if pp is not None else ""
    tipo = texto(pp, "TypeCode") if pp is not None else ""
    cpvs = sorted({(c.text or "").strip() for c in (pp.iter() if pp is not None else [])
                   if ln(c.tag) == "ItemClassificationCode" and c.text})
    importe = texto(pp, "BudgetAmount", "TaxExclusiveAmount") if pp is not None else ""
    lugar = texto(pp, "RealizedLocation", "CountrySubentity") if pp is not None else ""
    mods = [m for m in cfs.iter() if ln(m.tag) in ("ContractModification", "ModificationContract")]
    av = avisos(cfs)
    return {
        "id_entry": texto(entry, "id"),
        "actualizado": texto(entry, "updated"),
        "expediente": texto(cfs, "ContractFolderID"),
        "estado": texto(cfs, "ContractFolderStatusCode"),
        "organo": organo,
        "objeto": objeto,
        "tipo": TIPOS.get(tipo, tipo),
        "cpv": " ".join(cpvs),
        "importe_sin_iva": importe,
        "lugar": lugar,
        "familia": familia(objeto),
        "avisos": " ".join(av),
        "tiene_modificacion": "SI" if mods or any("MOD" in a.upper() for a in av) else "",
        "url_ficha": link,
        "documentos": json.dumps(documentos(cfs), ensure_ascii=False),
    }


def es_adif(organo):
    t = norm(organo)
    return "ADIF" in t or "ADMINISTRADOR DE INFRAESTRUCTURAS FERROVIARIAS" in t


# ---------------------------------------------------------------- descarga de datos abiertos
def bajar(url, destino, intentos=3):
    if os.path.exists(destino) and os.path.getsize(destino) > 0:
        return destino
    tmp = destino + ".part"
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            os.replace(tmp, destino)
            return destino
        except Exception as e:  # noqa
            print(f"  aviso: {url} -> {e} (intento {i + 1})", file=sys.stderr)
            time.sleep(5 * (i + 1))
    return None


def paquetes(desde, hasta, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hoy = time.gmtime()
    for anio in range(desde, hasta + 1):
        if anio < hoy.tm_year:
            nombres = [f"{BASE.rsplit('/', 1)[1]}_{anio}.zip"]
        else:  # año en curso: paquetes mensuales
            nombres = [f"{BASE.rsplit('/', 1)[1]}_{anio}{m:02d}.zip" for m in range(1, hoy.tm_mon + 1)]
        for n in nombres:
            url = BASE.rsplit("/", 1)[0] + "/" + n
            print("Descargando", n)
            p = bajar(url, os.path.join(carpeta, n))
            if p:
                yield p


def entradas_zip(ruta):
    with zipfile.ZipFile(ruta) as z:
        for n in z.namelist():
            if not n.lower().endswith(".atom"):
                continue
            with z.open(n) as f:
                for _, el in ET.iterparse(f, events=("end",)):
                    if ln(el.tag) == "entry":
                        yield el
                        el.clear()


# ---------------------------------------------------------------- base
CAMPOS = ["expediente", "organo", "objeto", "tipo", "familia", "importe_sin_iva", "estado", "cpv", "lugar",
          "avisos", "tiene_modificacion", "actualizado", "url_ficha", "documentos", "id_entry"]


def abrir_db(salida):
    os.makedirs(salida, exist_ok=True)
    db = sqlite3.connect(os.path.join(salida, "inventario_placsp.sqlite"))
    db.execute("CREATE TABLE IF NOT EXISTS licitacion (" + ", ".join(
        f"{c} TEXT" for c in CAMPOS) + ", PRIMARY KEY (id_entry))")
    db.execute("CREATE TABLE IF NOT EXISTS descarga (url TEXT PRIMARY KEY, expediente TEXT, ruta TEXT, bytes INTEGER, fecha TEXT)")
    return db


def cmd_inventario(a):
    db = abrir_db(a.salida)
    fuentes = a.zip or list(paquetes(a.desde, a.hasta, os.path.join(a.salida, "_datos_abiertos")))
    n_total = n_ok = 0
    for z in fuentes:
        for e in entradas_zip(z):
            n_total += 1
            r = parse_entry(e)
            if not r or not es_adif(r["organo"]):
                continue
            if not a.todos_tipos and r["tipo"] != "Obras":
                continue
            prev = db.execute("SELECT actualizado FROM licitacion WHERE id_entry=?", (r["id_entry"],)).fetchone()
            if prev and prev[0] >= r["actualizado"]:
                continue  # nos quedamos con la versión más reciente de cada licitación
            db.execute(f"INSERT OR REPLACE INTO licitacion ({','.join(CAMPOS)}) VALUES ({','.join('?' * len(CAMPOS))})",
                       [r[c] for c in CAMPOS])
            n_ok += 1
        db.commit()
        print(f"  {os.path.basename(z)}: leídas {n_total} entradas, Adif guardadas/actualizadas {n_ok}")
    exportar_csv(db, a.salida)


def exportar_csv(db, salida):
    filas = db.execute(f"SELECT {','.join(CAMPOS)} FROM licitacion ORDER BY familia, actualizado DESC").fetchall()
    ruta = os.path.join(salida, "inventario_placsp.csv")
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(CAMPOS + ["n_documentos"])
        for fila in filas:
            w.writerow(list(fila) + [len(json.loads(fila[CAMPOS.index("documentos")] or "[]"))])
    resumen = db.execute("SELECT familia, COUNT(*), SUM(tiene_modificacion='SI') FROM licitacion GROUP BY familia ORDER BY 2 DESC").fetchall()
    print("Inventario:", ruta)
    for fam, n, m in resumen:
        print(f"  {fam:20s} {n:6d} licitaciones, {m or 0} con modificación")


def nombre_seguro(s):
    s = re.sub(r"[^\w\-. ]+", "_", s, flags=re.U).strip()
    return s[:120] or "doc"


def cmd_descargar(a):
    db = abrir_db(a.salida)
    q = "SELECT expediente, objeto, familia, documentos FROM licitacion WHERE 1=1"
    p = []
    if a.familia:
        q += " AND familia=?"; p.append(a.familia)
    if a.solo_modificados:
        q += " AND tiene_modificacion='SI'"
    if a.expediente:
        q += " AND expediente=?"; p.append(a.expediente)
    filas = db.execute(q + " ORDER BY actualizado DESC", p).fetchall()
    if a.limite:
        filas = filas[: a.limite]
    tope = a.max_mb * 1024 * 1024
    for exp, obj, fam, docs in filas:
        carpeta = os.path.join(a.salida, "proyectos", fam, nombre_seguro(exp))
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, "_ficha.json"), "w", encoding="utf-8") as f:
            json.dump({"expediente": exp, "objeto": obj, "familia": fam, "documentos": json.loads(docs)}, f,
                      ensure_ascii=False, indent=1)
        for tipo, nombre, url in json.loads(docs):
            if db.execute("SELECT 1 FROM descarga WHERE url=?", (url,)).fetchone():
                continue
            destino = os.path.join(carpeta, nombre_seguro(f"{tipo}_{nombre}"))
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=180) as r:
                    cd = r.headers.get("Content-Disposition", "")
                    m = re.search(r'filename="?([^";]+)', cd)
                    if m:
                        destino = os.path.join(carpeta, nombre_seguro(f"{tipo}_{m.group(1)}"))
                    total = 0
                    with open(destino + ".part", "wb") as f:
                        while True:
                            b = r.read(1 << 20)
                            if not b:
                                break
                            total += len(b)
                            if total > tope:
                                raise ValueError(f"supera {a.max_mb} MB")
                            f.write(b)
                with open(destino + ".part", "rb") as f:
                    cabeza = f.read(400)
                if b"Request Rejected" in cabeza:
                    raise ValueError("la plataforma rechazó la petición (protección contra accesos automáticos)")
                os.replace(destino + ".part", destino)
                db.execute("INSERT OR REPLACE INTO descarga VALUES (?,?,?,?,datetime('now'))", (url, exp, destino, total))
                db.commit()
                print(f"  {exp}: {os.path.basename(destino)} ({total / 1e6:.1f} MB)")
            except Exception as e:  # noqa
                print(f"  aviso {exp}: {nombre} -> {e}", file=sys.stderr)
                if os.path.exists(destino + ".part"):
                    os.remove(destino + ".part")
            time.sleep(a.pausa)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("inventario", help="lee datos abiertos de PLACSP y guarda las licitaciones de Adif")
    i.add_argument("--desde", type=int, default=2018)
    i.add_argument("--hasta", type=int, default=time.gmtime().tm_year)
    i.add_argument("--zip", nargs="*", help="usar zips ya descargados en lugar de bajarlos")
    i.add_argument("--todos-tipos", action="store_true", help="no limitar a obras")
    i.add_argument("--salida", required=True)
    d = sp.add_parser("descargar", help="descarga los documentos de las licitaciones del inventario")
    d.add_argument("--salida", required=True)
    d.add_argument("--familia", help="CMS, Telecomunicaciones, Electrificacion, Via, Plataforma, Estaciones, Otros")
    d.add_argument("--expediente")
    d.add_argument("--solo-modificados", action="store_true")
    d.add_argument("--limite", type=int, default=0)
    d.add_argument("--max-mb", type=int, default=400)
    d.add_argument("--pausa", type=float, default=1.0, help="segundos entre descargas (no saturar la plataforma)")
    a = ap.parse_args()
    {"inventario": cmd_inventario, "descargar": cmd_descargar}[a.cmd](a)


if __name__ == "__main__":
    main()
