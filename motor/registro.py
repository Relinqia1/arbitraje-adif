"""Registro común de hallazgos (14 campos) y base SQLite de la ficha del proyecto.

Cada agente rellena sus campos. Un hallazgo con un campo que no se puede rellenar
queda `abierto` con la `pregunta` concreta (p. ej. «falta el plano del pedido del fabricante»).
Un agente puede devolver un hallazgo a un bloque anterior con `devolver_a`.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass, field, asdict, fields
from typing import Optional

# Los 14 campos del formato común (arquitectura v2) y quién los rellena.
CAMPOS = [
    ("identificacion", "Alcance", "Id, proyecto, pieza y estado de partida"),
    ("ubicacion", "Territorio y QGIS", "PK o lista de elementos"),
    ("dice_proyecto", "Lector, Alcance", "Qué dice el proyecto"),
    ("exige_norma", "Experto normativo", "Qué exige la norma y veredicto"),
    ("paga_presupuesto", "Presupuesto y BPA", "Qué paga el presupuesto"),
    ("que_hacer", "Especialista", "Qué hay que hacer"),
    ("importe", "Presupuesto y BPA", "Importe mínimo y máximo"),
    ("precio_nuevo", "Presupuesto y BPA", "Partida propuesta con código NAG"),
    ("via_limite", "Contractual", "Vía y límite"),
    ("quien_responde", "Contractual", "Quién responde"),
    ("punto_parada", "Planificación", "Punto de parada y fecha"),
    ("justificantes", "Evidencias", "Justificantes y cuándo tomarlos"),
    ("solidez", "Abogado del diablo", "Solidez y objeción de Adif"),
    ("resultado", "Curador", "Resultado final"),
]

VEREDICTOS = ("exige", "se_deduce", "calla")
ESTADOS = ("abierto", "completo", "descartado")


@dataclass
class Hallazgo:
    # 1 · identificación
    id: str
    proyecto: str = ""
    pieza: str = ""
    estado_partida: str = ""
    # 2 · ubicación
    ubicacion: str = ""
    pks: list[float] = field(default_factory=list)
    # 3 · qué dice el proyecto
    dice_proyecto: str = ""
    # 4 · qué exige la norma y veredicto
    exige_norma: str = ""
    veredicto: str = ""               # exige | se_deduce | calla
    # 5 · qué paga el presupuesto
    paga_presupuesto: str = ""
    # 6 · qué hay que hacer
    que_hacer: str = ""
    # 7 · importe mínimo y máximo
    importe_min: Optional[float] = None
    importe_max: Optional[float] = None
    # 8 · precio nuevo
    precio_nuevo: str = ""
    # 9 · vía y límite
    via: str = ""                     # contradictorio | exceso_medicion | modificado | reclamacion
    limite: str = ""
    # 10 · quién responde
    quien_responde: str = ""
    # 11 · punto de parada y fecha
    punto_parada: str = ""
    # 12 · justificantes
    justificantes: str = ""
    # 13 · solidez y objeción
    solidez: str = ""                 # alta | media | baja
    objecion: str = ""
    # 14 · resultado final
    resultado: str = ""
    # --- control del flujo ---
    titulo: str = ""
    agente: str = ""                  # quién lo abrió
    bloque: int = 0                   # bloque en el que está
    estado: str = "abierto"
    pregunta: str = ""                # lo que falta para cerrarlo
    devolver_a: Optional[int] = None  # bloque al que se devuelve
    fuentes: list[str] = field(default_factory=list)
    historial: list[str] = field(default_factory=list)

    def campos_vacios(self) -> list[str]:
        """Campos de los 14 que siguen sin rellenar."""
        v = []
        chk = {
            "identificacion": self.pieza, "ubicacion": self.ubicacion or self.pks,
            "dice_proyecto": self.dice_proyecto, "exige_norma": self.exige_norma and self.veredicto,
            "paga_presupuesto": self.paga_presupuesto, "que_hacer": self.que_hacer,
            "importe": self.importe_min is not None, "precio_nuevo": self.precio_nuevo,
            "via_limite": self.via, "quien_responde": self.quien_responde,
            "punto_parada": self.punto_parada, "justificantes": self.justificantes,
            "solidez": self.solidez, "resultado": self.resultado,
        }
        for nombre, *_ in CAMPOS:
            if not chk[nombre]:
                v.append(nombre)
        return v



ESQUEMA = """
CREATE TABLE IF NOT EXISTS proyecto (codigo TEXT PRIMARY KEY, titulo TEXT, bpa_anio INTEGER, ficha_json TEXT);
CREATE TABLE IF NOT EXISTS documento (proyecto TEXT, ruta TEXT, tipo TEXT, paginas INTEGER, titulo TEXT);
CREATE TABLE IF NOT EXISTS tramo (proyecto TEXT, linea TEXT, origen TEXT, destino TEXT, pk_inicio REAL, pk_fin REAL, fuente TEXT);
CREATE TABLE IF NOT EXISTS partida (proyecto TEXT, codigo TEXT, capitulo TEXT, resumen TEXT, unidad TEXT,
    precio REAL, medicion REAL, importe REAL, no_bpa INTEGER, texto TEXT, PRIMARY KEY (proyecto, codigo));
CREATE TABLE IF NOT EXISTS recurso (proyecto TEXT, partida TEXT, codigo TEXT, resumen TEXT, unidad TEXT,
    precio REAL, rendimiento REAL, factor REAL, tipo TEXT);
CREATE TABLE IF NOT EXISTS medicion (proyecto TEXT, partida TEXT, comentario TEXT, uds REAL, longitud REAL,
    anchura REAL, altura REAL, pk REAL, ubicacion TEXT);
CREATE TABLE IF NOT EXISTS elemento (proyecto TEXT, id TEXT, tipo TEXT, descripcion TEXT, accion TEXT,
    cantidad REAL, unidad TEXT, ubicaciones TEXT, pks TEXT, partidas TEXT, fuentes TEXT, estado_partida TEXT);
CREATE TABLE IF NOT EXISTS actividad (proyecto TEXT, id TEXT, verbo TEXT, objeto TEXT, elemento_id TEXT, fuente TEXT);
CREATE TABLE IF NOT EXISTS vinculo (proyecto TEXT, actividad_id TEXT, recurso_esperado TEXT, encontrado_en TEXT, estado TEXT);
CREATE TABLE IF NOT EXISTS requisito (proyecto TEXT, id TEXT, norma TEXT, edicion TEXT, apartado TEXT, texto TEXT,
    tipo TEXT, aplica_a TEXT, veredicto TEXT);
CREATE TABLE IF NOT EXISTS norma_citada (proyecto TEXT, codigo TEXT, edicion TEXT, fuente TEXT);
CREATE TABLE IF NOT EXISTS hallazgo (id TEXT PRIMARY KEY, proyecto TEXT, bloque INTEGER, estado TEXT, datos TEXT);
"""


class Registro:
    """Registro de hallazgos en memoria, con volcado a SQLite."""

    def __init__(self, ruta: str = ":memory:"):
        self.ruta = ruta
        self.db = sqlite3.connect(ruta, check_same_thread=False)
        self.db.executescript(ESQUEMA)
        self._h: dict[str, Hallazgo] = {}
        self._cerrojo = threading.Lock()
        self._contador: dict[str, int] = {}
        for (datos,) in self.db.execute("SELECT datos FROM hallazgo"):
            h = Hallazgo(**json.loads(datos))
            self._h[h.id] = h

    # --- hallazgos ---
    def nuevo_id(self, prefijo: str = "H") -> str:
        """Reserva un id nuevo (seguro con agentes en paralelo)."""
        with self._cerrojo:
            if prefijo not in self._contador:
                usados = [int(k[len(prefijo):]) for k in self._h
                          if k.startswith(prefijo) and k[len(prefijo):].isdigit()]
                self._contador[prefijo] = max(usados, default=0)
            self._contador[prefijo] += 1
            return f"{prefijo}{self._contador[prefijo]:03d}"

    def guardar(self, h: Hallazgo) -> Hallazgo:
        with self._cerrojo:
            return self._guardar(h)

    def _guardar(self, h: Hallazgo) -> Hallazgo:
        if h.veredicto and h.veredicto not in VEREDICTOS:
            raise ValueError(f"veredicto no válido: {h.veredicto}")
        if h.estado not in ESTADOS:
            raise ValueError(f"estado no válido: {h.estado}")
        self._h[h.id] = h
        self.db.execute("INSERT OR REPLACE INTO hallazgo VALUES (?,?,?,?,?)",
                        (h.id, h.proyecto, h.bloque, h.estado, json.dumps(asdict(h), ensure_ascii=False)))
        self.db.commit()
        return h

    def get(self, id_: str) -> Optional[Hallazgo]:
        return self._h.get(id_)

    def todos(self, estado: Optional[str] = None) -> list[Hallazgo]:
        return [h for h in self._h.values() if estado is None or h.estado == estado]

    def devueltos(self) -> list[Hallazgo]:
        return [h for h in self._h.values() if h.devolver_a is not None]

    # --- ficha del proyecto ---
    def guardar_ficha(self, ficha) -> None:
        p = ficha.codigo or "SIN_CODIGO"
        d = self.db
        for t in ("documento", "tramo", "partida", "recurso", "medicion", "elemento", "actividad",
                  "vinculo", "requisito", "norma_citada"):
            d.execute(f"DELETE FROM {t} WHERE proyecto=?", (p,))
        d.execute("INSERT OR REPLACE INTO proyecto VALUES (?,?,?,?)",
                  (p, ficha.titulo, ficha.bpa_anio, json.dumps(ficha.to_dict(), ensure_ascii=False)))
        for doc in ficha.documentos:
            d.execute("INSERT INTO documento VALUES (?,?,?,?,?)", (p, doc.ruta, doc.tipo, doc.paginas, doc.titulo))
        for t in ficha.alcance.tramos:
            d.execute("INSERT INTO tramo VALUES (?,?,?,?,?,?,?)",
                      (p, t.linea, t.origen, t.destino, t.pk_inicio, t.pk_fin, t.fuente.etiqueta()))
        for pa in ficha.partidas.values():
            d.execute("INSERT INTO partida VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (p, pa.codigo, " > ".join(pa.capitulo), pa.resumen, pa.unidad, pa.precio,
                       pa.medicion, pa.importe, int(pa.no_bpa), pa.texto))
            for r in pa.recursos:
                d.execute("INSERT INTO recurso VALUES (?,?,?,?,?,?,?,?,?)",
                          (p, pa.codigo, r.codigo, r.resumen, r.unidad, r.precio, r.rendimiento, r.factor, r.tipo))
            for m in pa.lineas_medicion:
                d.execute("INSERT INTO medicion VALUES (?,?,?,?,?,?,?,?,?)",
                          (p, pa.codigo, m.comentario, m.uds, m.longitud, m.anchura, m.altura, m.pk, m.ubicacion))
        j = lambda x: json.dumps(x, ensure_ascii=False, default=lambda o: o.__dict__)
        for e in ficha.elementos:
            d.execute("INSERT INTO elemento VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                      (p, e.id, e.tipo, e.descripcion, e.accion, e.cantidad, e.unidad, j(e.ubicaciones),
                       j(e.pks), j(e.partidas), j([f.etiqueta() for f in e.fuentes]), e.estado_partida))
        for a in ficha.actividades:
            d.execute("INSERT INTO actividad VALUES (?,?,?,?,?,?)",
                      (p, a.id, a.verbo, a.objeto, a.elemento_id, a.fuente.etiqueta()))
        for v in ficha.vinculos:
            d.execute("INSERT INTO vinculo VALUES (?,?,?,?,?)",
                      (p, v.actividad_id, v.recurso_esperado, j(v.encontrado_en), v.estado))
        for r in ficha.requisitos:
            d.execute("INSERT INTO requisito VALUES (?,?,?,?,?,?,?,?,?)",
                      (p, r.id, r.norma, r.edicion, r.apartado, r.texto, r.tipo, r.aplica_a, r.veredicto))
        for n in ficha.normas:
            d.execute("INSERT INTO norma_citada VALUES (?,?,?,?)", (p, n.codigo, n.edicion, n.fuente.etiqueta()))
        d.commit()

    def cerrar(self):
        self.db.close()
