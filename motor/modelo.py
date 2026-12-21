"""Ficha del proyecto: lo que el lector deja para todos los agentes.

La cadena que hay que poder recorrer es:

    proyecto (texto)  ->  actividad ("atornillar el armario a la bancada")
                      ->  recursos que debería pagar el presupuesto (tornillo, arandela, tuerca)
                      ->  requisitos de la norma sobre esa actividad
                          (cálculo que dimensiona el tornillo, posición dentro del armario...)

Por eso la ficha separa:
- Alcance: línea(s), tramos y fronteras de PK.
- Elemento: cada cosa nueva que se monta (o se desmonta / sustituye), con su ubicación.
- Actividad: cada verbo de obra que el proyecto pide sobre un elemento, con la cita de origen.
- Partida / Recurso: lo que paga el BC3, con descompuesto y mediciones.
- Vinculo: el cruce actividad -> recurso esperado -> recurso/partida encontrado (o no).
- Requisito: la obligación de la norma que cuelga de una actividad o elemento.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Fuente:
    """De dónde sale un dato: documento + página, o código de partida del BC3."""
    documento: str = ""
    pagina: Optional[int] = None
    partida: str = ""
    cita: str = ""          # texto literal, recortado

    def etiqueta(self) -> str:
        if self.partida:
            return f"BC3 {self.partida}"
        if self.pagina:
            return f"{self.documento} p.{self.pagina}"
        return self.documento


@dataclass
class PK:
    km: int
    m: float

    @property
    def metros(self) -> float:
        return self.km * 1000 + self.m

    def __str__(self) -> str:
        return formato_pk(self.metros)


def formato_pk(metros: float) -> str:
    """412350.0 -> '412+350'."""
    km, m = divmod(round(metros), 1000)
    return f"{km}+{m:03d}"


@dataclass
class Tramo:
    linea: str = ""                 # "L-600", "300"...
    origen: str = ""                # estación o punto ("La Encina")
    destino: str = ""
    pk_inicio: Optional[float] = None   # en metros (km*1000+m)
    pk_fin: Optional[float] = None
    fuente: Fuente = field(default_factory=Fuente)


@dataclass
class Alcance:
    lineas: list[str] = field(default_factory=list)
    tramos: list[Tramo] = field(default_factory=list)
    pk_min: Optional[float] = None
    pk_max: Optional[float] = None
    estaciones: list[str] = field(default_factory=list)
    fuentes: list[Fuente] = field(default_factory=list)


@dataclass
class LineaMedicion:
    comentario: str = ""
    uds: Optional[float] = None
    longitud: Optional[float] = None
    anchura: Optional[float] = None
    altura: Optional[float] = None
    pk: Optional[float] = None       # PK detectado en el comentario, en metros
    ubicacion: str = ""              # estación / tramo detectado en el comentario


@dataclass
class Recurso:
    """Línea del descompuesto de una partida (material, mano de obra, maquinaria, %)."""
    codigo: str
    resumen: str = ""
    unidad: str = ""
    precio: Optional[float] = None
    rendimiento: float = 0.0
    factor: float = 1.0
    tipo: str = ""                   # 1 MO, 2 maquinaria, 3 material (FIEBDC tipo) o clase por prefijo

    @property
    def importe(self) -> float:
        return round((self.precio or 0) * self.rendimiento * self.factor, 4)


@dataclass
class Partida:
    codigo: str
    resumen: str = ""
    unidad: str = ""
    precio: Optional[float] = None
    medicion: float = 0.0
    capitulo: list[str] = field(default_factory=list)   # ruta de capítulos ["01 Señalización", "01.02 Agujas"]
    texto: str = ""
    recursos: list[Recurso] = field(default_factory=list)
    lineas_medicion: list[LineaMedicion] = field(default_factory=list)
    no_bpa: bool = False             # código con W / Z según NAG 9-0-0.0

    @property
    def importe(self) -> float:
        return round((self.precio or 0) * self.medicion, 2)


@dataclass
class Elemento:
    """Algo que se monta, sustituye o desmonta. Lo que el proyecto debería listar."""
    id: str
    tipo: str                         # clave del catálogo: "senal", "motor_aguja", "armario"...
    descripcion: str = ""
    accion: str = "nuevo"             # nuevo | sustitucion | desmontaje | modificacion
    cantidad: Optional[float] = None
    unidad: str = ""
    ubicaciones: list[str] = field(default_factory=list)
    pks: list[float] = field(default_factory=list)
    partidas: list[str] = field(default_factory=list)   # partidas del BC3 que lo pagan
    fuentes: list[Fuente] = field(default_factory=list)
    estado_partida: str = ""          # estado real en campo; lo rellena Alcance


@dataclass
class Actividad:
    """Un verbo de obra que el proyecto pide: 'atornillar', 'tender', 'hormigonar'..."""
    id: str
    verbo: str                        # forma canónica del catálogo de descomposiciones
    objeto: str = ""                  # sobre qué (texto libre o tipo de elemento)
    elemento_id: str = ""
    fuente: Fuente = field(default_factory=Fuente)


@dataclass
class Vinculo:
    """Actividad -> recurso que el presupuesto debería pagar -> lo que se ha encontrado."""
    actividad_id: str
    recurso_esperado: str             # "tornillo", "arandela", "tuerca"
    encontrado_en: list[str] = field(default_factory=list)  # "PARTIDA/RECURSO"
    estado: str = "pendiente"         # pagado | no_encontrado | pendiente


@dataclass
class Requisito:
    """Obligación normativa que cuelga de una actividad o elemento."""
    id: str
    norma: str
    edicion: str = ""
    apartado: str = ""
    texto: str = ""
    tipo: str = ""                    # calculo | ubicacion | ensayo | documento | material
    aplica_a: str = ""                # verbo o tipo de elemento
    veredicto: str = ""               # exige | se_deduce | calla


@dataclass
class NormaCitada:
    codigo: str
    edicion: str = ""
    fuente: Fuente = field(default_factory=Fuente)


@dataclass
class Documento:
    ruta: str
    tipo: str = ""                    # memoria | anejo | pliego | planos | presupuesto | pcap | bc3
    paginas: int = 0
    titulo: str = ""
    sin_texto: list[int] = field(default_factory=list)  # páginas escaneadas sin capa de texto


@dataclass
class FichaProyecto:
    codigo: str = ""
    titulo: str = ""
    bpa_anio: Optional[int] = None
    documentos: list[Documento] = field(default_factory=list)
    alcance: Alcance = field(default_factory=Alcance)
    partidas: dict[str, Partida] = field(default_factory=dict)
    elementos: list[Elemento] = field(default_factory=list)
    actividades: list[Actividad] = field(default_factory=list)
    vinculos: list[Vinculo] = field(default_factory=list)
    requisitos: list[Requisito] = field(default_factory=list)
    normas: list[NormaCitada] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)      # lo que el lector no pudo leer

    def to_dict(self) -> dict:
        return asdict(self)
