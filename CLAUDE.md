# CLAUDE.md · Arbitraje de proyectos Adif

Contexto y criterio para trabajar con Claude en este repositorio. Léelo antes de tocar nada.

## Qué es "arbitraje" aquí

Buscar incoherencias que se repiten en los proyectos de Adif (sobre todo señalización y CMS) entre:

1. lo que **dice el proyecto** (memoria, pliego, anejos, planos, BC3);
2. lo que **exige la normativa Adif vigente** (ET, NAG, NAP, NAS, NAV) y la que el proyecto cita;
3. lo que **paga el presupuesto** frente a la BPA (Base de Precios de Adif) de cada año.

Si discrepan, es un posible error de presupuesto: se propone partida nueva o precio contradictorio según NAG 9-0-0.0 y se identifica la vía de cobro en la LCSP.

## Criterio de trabajo (reglas propias)

- **La norma manda, pero solo si lo dice.** El experto normativo devuelve siempre una de tres respuestas: *exige* / *se deduce* / *la norma calla*. Si calla, se pide el dato (plano del fabricante, PCAP, consulta a la DO); no se declara error.
- **Cruzar SIEMPRE cada obligación normativa** ("se deberá…") con el presupuesto, y decir quién responde si no se cumple. Ejemplo aprendido: el estudio de resistencia de la malla antivandálica que exige la ET de DCO se escapó en la primera revisión.
- **El proyecto supone el mejor caso** ("no hacer nada"). Lo que exige la norma cambia según el estado de partida: pensar en "piezas de lego" (pieza × estado) y en puntos de parada con evidencia (P0 = inventario de partida).
- **Edición de la norma**: comparar la edición citada con la vigente a la fecha del proyecto. Los cambios de edición con impacto económico (p. ej. armadura de cables) van en `herramientas/base_arbitraje/datos/cambios_impacto.json`.
- **BPA**: la BPA es precio máximo (NAG 9-0-0.0); un precio no BPA tiene que estar justificado y autorizado. Mirar qué BPA (año) usa el proyecto y recalcular a la vigente. Códigos de precio nuevo según NAG: material nuevo, 7º carácter `W`; precio nuevo, dígito 10 = `Z`; la baja se aplica.
- **Señales de alarma en un BC3**: códigos BPA renombrados (mismo código, otro objeto), precios testigo con medición 1, unidades cuyo texto dice una cosa y cuyo descompuesto paga otra.
- **Vía de cobro LCSP**: 242.4 (hasta 3 % sin modificado; 10 % en medición), 204 (20 %), 205 (50 %), acopios 240.2. Siempre indicar cuál aplica.
- **Revisor contrario**: cada hallazgo pasa por el "abogado del diablo" (qué dirá Adif). Riesgo típico: "eso se paga en otro contrato" (p. ej. timonerías con el desvío, malla en el contrato de adecuación).
- **Lo que lleva directo a modificado**: el proyecto se apoya en obra de OTROS contratos (espacio en edificios técnicos, malla existente, canaletas que se liberarán…).
- **Cada requisito en tres columnas**: teórico (qué dice la norma) / práctico (cómo se aplicó en proyectos) / demostrado (con qué evidencia se aceptó).
- **Huella de cada partida**: visible, oculta, sin huella, documento, por jornada. La obra oculta exige aviso previo a la DO.
- En CMS el dinero no está en las tierras: hay que ser más ingenioso (interfaces, ENCE, pruebas, señalización de corte, pilotos de seguridad, encargado de trabajos).

## Arquitectura

Ver `docs/arquitectura_agentes_v2.md` (19 agentes en 6 bloques, formato común de hallazgo de 14 campos, qué está construido). Sustituye al diseño de 6 agentes de `docs/flujo_agentes_y_fichas.md`, que sigue valiendo por las fichas y por las pestañas "Ventaja y conocimiento" y "Producto propio".

Principios de construcción: cada agente es un módulo Python (ficha + reglas + pruebas con casos reales); registro y bases en SQLite; GeoPackage + QGIS como gemelo "en bruto" (por PK, con clase IFC + GUID) y después IFC 4.3 con IfcOpenShell; salidas Excel / BC3 / Word. La IA potente solo trabaja sobre contenido público para escribir reglas; el análisis del cliente corre sin red.

## Confidencialidad (obligatorio)

Cuatro capas: **P** pública · **N** nuestro criterio · **A** experiencia anonimizada con permiso · **C** cliente.
En este repositorio solo entra **P** y **N**. Nunca subir:
- documentos, BC3, presupuestos ni resultados de un cliente o de una contrata;
- informes de reclamación con importes de una obra concreta;
- datos personales ni credenciales.

Los datos de trabajo (BC3, PDF, xlsx, gpkg) se guardan fuera del repo; `.gitignore` los bloquea por defecto.

## Lecciones técnicas

- **BC3**: codificación cp1252; partir registros por salto de línea + `~X|`. Las unidades paramétricas no traen precio en el BC3: comparar opciones (`\PARAM\op\`), recursos y fórmulas.
- **.men de Menfis** = base Access: se lee con `mdbtools` (tabla `con` = conceptos con cod/res/pre/fec; `conpar` = programa paramétrico).
- **Menfis** no tiene API conocida: integrar por BC3.
- **QGIS**: dos capas con `setSubsetString` sobre el mismo gpkg rompen sqlite; usar `|subset=` en la URI.
- **Georreferencia por PK**: eje OSM/Overture calibrado con PK conocidos del proyecto (estaciones, túneles); ojo a las ecuaciones de PK (saltos de km).
- **normativatecnica.adif.es** se consulta por API con token CSRF. **PLACSP** (datos abiertos ATOM) da el inventario; la descarga masiva de documentos desde servidores la rechaza ("Request Rejected"): ejecutar desde un PC.
- MDT Copernicus 30 m y Overture Maps (S3 de AWS) se leen sin credenciales.

## Pendiente conocido

- BPA 2026 completa en .bc3 y BPA anteriores a 2024.
- Proyectos modificados (la fuente que más vale) y PCAP de cada contrato.
- Generalizar `herramientas/reglas/agente_presupuesto` para que lea un BC3 cualquiera (hoy tiene rutas fijas del caso piloto).
- Capa QGIS de hallazgos de agujas.
