# Arbitraje de proyectos Adif

Herramientas, reglas y fichas de agentes para revisar proyectos de Adif (normativa ↔ proyecto ↔ presupuesto/BPA) y preparar reclamaciones. Pensado para usarse desde Claude Code: abre el repositorio en Claude y empieza por `CLAUDE.md`.

## Contenido

| Carpeta | Qué hay |
|---|---|
| `CLAUDE.md` | Contexto, criterio de experto y reglas de confidencialidad |
| `docs/` | Arquitectura de agentes v2 y flujo de 6 agentes con fichas, ventaja y producto propio |
| `herramientas/base_arbitraje/` | Base acumulativa: `arbitraje_base.py anadir "NOMBRE" --bc3 … --docs …` + catálogo de normas, control de cambios y cambios con impacto |
| `herramientas/agente_licitaciones/` | Agente 1: inventario de licitaciones Adif desde los datos abiertos de PLACSP |
| `herramientas/reglas/` | `reglas_agujas.py` (8 reglas sobre BC3) y `agente_presupuesto/` (contraste con la BPA) |
| `herramientas/bpa_evolucion/` | Lee BPA (.men/.bc3), compara años y propone piezas nuevas |
| `proyectos_ejemplo/` | Scripts de los dos pilotos (DCO Valencia L600 y La Encina–Alicante 0317): georreferencia por PK, MDT, QGIS. Sin datos |

## Requisitos

Python 3.11+, `pip install openpyxl pyarrow`, `pdftotext` (poppler) y `mdbtools` para los .men. QGIS 3.34+ para los scripts de mapas.

## Datos

El repositorio **no** lleva BC3, PDF, Excel de resultados ni GeoPackages. Cada uno los tiene en su carpeta de trabajo. Varios scripts tienen rutas fijas del caso piloto (`/mnt/project-files/...`, `/tmp/w/...`): cámbialas por las tuyas.

`herramientas/base_arbitraje/datos/` sí incluye lo derivado de fuentes públicas: `catalogo_normas.json` y `control_cambios.json` (normativa técnica Adif), `bpa2026_eliminados.json` (NAG 9-0-0.1) y `cambios_impacto.json` (criterio propio). `base.json` y `propuestas.json` se generan en local.
