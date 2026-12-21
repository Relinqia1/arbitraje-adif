"""Motor de arbitraje de proyectos Adif.

Esqueleto de la arquitectura v2 (docs/arquitectura_agentes_v2.md):
- registro común de hallazgos (14 campos) en SQLite  -> motor.registro
- ficha del proyecto (alcance, partidas, elementos, actividades) -> motor.modelo
- lector unificado BC3 + PDF -> motor.lector
- orquestador por bloques -> motor.orquestador
"""
__version__ = "0.1.0"
