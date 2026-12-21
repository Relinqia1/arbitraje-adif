# Arquitectura de agentes expertos para proyectos Adif

Dec 21, 2026

## Flujo de trabajo

El proyecto entra una vez, se convierte en datos y pasa por cuatro bloques en orden: alcance, norma, dinero y filtro. Dentro de cada bloque los agentes trabajan en paralelo. Todos escriben en un registro común de hallazgos y consultan la base de conocimiento.

*Diagram: Cada hallazgo pasa por alcance, norma y dinero antes de salir (flujo de trabajo · 19 agentes en 6 bloques)*

Un bloque posterior puede devolver un hallazgo al anterior. Por ejemplo, si el experto normativo encuentra una obligación que cambia una pieza, el alcance la vuelve a abrir. Durante la obra, el bloque 5 alimenta el registro con lo que pasa en campo, y el curador guarda cada resultado en la base.

## Catálogo de agentes

Son 19 agentes en cinco bloques más el de entrada. Todos leen la misma ficha del proyecto y escriben en el mismo registro de hallazgos. Así, uno puede reabrir lo que encontró otro.

### 0 · Entrada y lectura

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Orquestador | Reparte el trabajo, mantiene el registro de hallazgos y decide cuándo pasa un bloque al siguiente | Ficha del proyecto, registro de hallazgos | Orden de trabajo de cada agente, estado del análisis |
| Lector de proyecto | Convierte el proyecto en datos: partidas con descompuesto y medición, documentos con su índice, elementos con su PK | BC3, memoria y anejos, pliego, PCAP, planos, cuadros de precios | Ficha del proyecto: partidas, recursos, mediciones por ubicación, normas citadas con edición, elementos con PK |

### 1 · Entender el alcance

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Alcance | Qué hay que hacer, cómo, con quién y cuándo. Busca huecos, contradicciones entre documentos y solapes entre partidas. Parte cada instalación en piezas y pregunta en qué estado está hoy cada una en campo | Ficha del proyecto | Árbol de piezas por instalación, estados de partida posibles, huecos y contradicciones, solapes |
| Experto en señalización y subsistema | Sabe cómo se monta y se integra el subsistema: enclavamientos, CTC, ERTMS, detección y energía de señalización. Detecta piezas que faltan para que funcione | Árbol de piezas, fichas de subsistema de la base | Piezas que faltan, integraciones no previstas (por ejemplo, la modificación del enclavamiento), tecnólogo de cada equipo |
| Territorio y QGIS | Sitúa cada elemento por PK sobre el eje calibrado y lo cruza con el contexto: túneles, viaductos, carreteras, accesos, pendientes, inundables. Valida que cada elemento cae donde debe | Elementos con PK, capas públicas de la línea | Capa QGIS por elemento, incidencias de contexto (túnel sin identificar, acceso difícil), elementos mal situados |
| Interfaces y terceros | Lista cada dependencia externa: otros contratos de Adif, titulares de carreteras, ayuntamientos, tecnólogos. Dice quién, cuándo y qué partida la paga | Ficha del proyecto, planning, capa QGIS | Matriz de interfaces con fecha límite, responsable y partida; esperas que hay que registrar |
| Estructuras y obra civil | Comprueba si lo que se monta exige un cálculo o un estudio: mallas, pasos superiores, cimentaciones, edificios técnicos | Árbol de piezas, normas de estructura, capa QGIS | Estudios exigidos y no previstos, refuerzos probables, croquis |

### 2 · Contrastar con la norma

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Experto normativo | Lee cada obligación de la norma vigente en su edición (“deberá…”) y comprueba si el proyecto la recoge y si el presupuesto la paga. Su veredicto es exige, se deduce o la norma calla | Normas citadas y vigentes con historial de ediciones, árbol de piezas | Tabla de obligaciones: recoge sí o no, paga sí o no, riesgo, edición derogada o desfasada |
| Evaluación independiente (NoBo, DeBo y AsBo) | Decide qué evaluaciones exige cada cambio: ETI, normas nacionales y significatividad según el Reglamento 402/2013. Dice qué expedientes y certificados se entregan, quién firma, cuánto cuestan y si están pagados | Alcance, declaración de significatividad, ETI y normas nacionales | Matriz de evaluaciones y certificados, incoherencias (como un AsBo presupuestado con cambio no significativo) |
| RAMS y seguridad | Análisis de riesgos, plan RAMS, registro de peligros, caso de seguridad y ciberseguridad | Anejo RAMS, EN 50126, 50128 y 50129, árbol de piezas | Documentación de seguridad exigida y su coste; qué bloquea la puesta en servicio |

### 3 · Dinero, vía y plazos

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Presupuesto y BPA | Compara cada partida y recurso con la BPA de su año y su evolución. Recalcula descompuestos y redacta el precio nuevo con código NAG | Ficha del proyecto, base BPA 2024–2026, hallazgos de los bloques 1 y 2 | Diferencias por partida (reglas R01–R12 y las 8 de agujas), precios nuevos en BC3 |
| Contractual | Decide la vía de cada extra: precio contradictorio, exceso de medición, modificado o reclamación. Vigila el 3 %, el 10 %, la revisión de precios y los plazos para avisar | PCAP, LCSP y RGLCAP, registro de extras con importe | Vía y límite por extra, cuenta del 3 %, calendario de avisos |
| Planificación | Comprueba que el planning cuadra con compras, bandas de mantenimiento, cortes e interfaces. Fija los puntos de parada | Planning, matriz de interfaces, plazos de suministro | Incoherencias de plazo, puntos de parada (P0 a P6 en el DCO), esperas con coste |
| Certificación y cobro | Plan de acopios, curva de certificación y cobro, avales y anualidades | Presupuesto, planning, PCAP | Plan de acopios, curva de cobro mensual, tensión de caja |

### 4 · Filtro

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Abogado del diablo | Responde a cada hallazgo como lo haría Adif y descarta o rebaja lo flojo | Registro de hallazgos con vía e importe, catálogo de objeciones de Adif | Solidez final de cada hallazgo (alta, media, baja), argumentos en contra |

### 5 · Acompañar la obra

| Agente | Cometido | Inputs | Outputs |
| --- | --- | --- | --- |
| Diario de obra | Recibe todo lo que llega de obra (partes, fotos, actas, correos) y lo sitúa por partida, PK y fecha | Documentos de obra | Entradas en QGIS, avance real por partida |
| Evidencias y trazabilidad | Dice qué justificante necesita cada partida y cada extra, y cuándo hay que tomarlo, sobre todo lo que queda oculto (picas, canaleta, zanjas) | Registro de extras, plan de obra, diario | Lista de justificantes por partida, semáforo, expediente de cada extra |
| BIM | Pasa el gemelo de QGIS al IFC que pide Adif | Capa QGIS con clase IFC y GUID | Modelo IFC 4.3 con propiedades de partida, hallazgo y calidad |
| Curador de la base | Guarda cada resultado: norma, precio, decisión de Adif. Así el siguiente proyecto arranca sabiendo más | Todo lo anterior, resultado de cada reclamación | Base actualizada: reglas, precios, fichas de subsistema, catálogo de objeciones |

## Formato común del hallazgo

Todos los agentes escriben el mismo registro. Cada agente rellena sus campos y el hallazgo avanza de bloque en bloque hasta tener todos los campos. Si un campo no se puede rellenar, el hallazgo queda abierto con la pregunta concreta (por ejemplo, «falta el plano del pedido del fabricante»).

| Campo | Quién lo rellena | Ejemplo (malla del DCO) |
| --- | --- | --- |
| Id, proyecto, pieza y estado de partida | Alcance | E04 · DCO Valencia · malla antivandálica · «hay malla» |
| Ubicación (PK o lista de elementos) | Territorio y QGIS | 33 pasos de Sagunto–Castellón |
| Qué dice el proyecto | Lector, Alcance | Anejo 16: «no supondrá reducción apreciable de la resistencia» |
| Qué exige la norma y veredicto | Experto normativo (y especialistas) | ET 03.365.405.4 ap. 4 y 7: estudio obligatorio · exige |
| Qué paga el presupuesto | Presupuesto y BPA | 22 angulares de 38,48 € por paso |
| Qué hay que hacer | Especialista del tema | Estudio de resistencia y estabilidad, con ensayos |
| Importe mínimo y máximo | Presupuesto y BPA | 88.850 € |
| Precio nuevo | Presupuesto y BPA | Partida propuesta con código NAG |
| Vía y límite | Contractual | Precio contradictorio, dentro del 3 % |
| Quién responde | Contractual | Proyectista por omisión; la contrata si monta sin estudio |
| Punto de parada y fecha | Planificación | P1: antes de montar paneles |
| Justificantes y cuándo tomarlos | Evidencias | Ficha por paso, cálculo y ensayo de arrancamiento |
| Solidez y objeción de Adif | Abogado del diablo | Alta |
| Resultado final | Curador | Aceptado, rechazado o pendiente, con importe |

El registro se guarda en la base SQLite, se exporta a Excel y cada hallazgo con ubicación se dibuja en la capa QGIS.

## Lo aprendido en el 0317 y en el DCO de Valencia

Cada caso real enseñó algo que un agente tiene que hacer de serie.

| Caso | Qué pasó | Agente que lo debe cazar | Qué tiene que hacer de serie |
| --- | --- | --- | --- |
| Malla del DCO sin estudio | La ET exige un estudio de resistencia antes de montar los paneles; el proyecto no lo incluye ni lo paga (E04, unos 89 k€) | Estructuras, con el experto normativo | Buscar todo «deberá justificar o calcular» en las normas de lo que se monta |
| Malla según el estado de partida | El proyecto supone el mejor caso. Si no hay malla, o es antigua o está sin conexión al carril, aparecen extras (E05 a E07) | Alcance | Preguntar por el estado real de cada pieza y abrir una rama por cada estado peor |
| Enclavamientos del DCO | Faltan módulos de salidas vitales y la modificación de cada enclavamiento (E12 y E13), que puede ser el mayor importe | Señalización y subsistema | Seguir cada señal nueva hasta el enclavamiento y su tecnólogo |
| Pilotos y corte de carreteras | El anejo de seguridad valora 435 k€ de pilotos que ninguna partida paga; los cortes solo tienen horas de técnico (E01 y E03) | Interfaces y terceros, con Presupuesto | Cruzar lo que valora un anejo con lo que existe en el presupuesto |
| AsBo con cambio no significativo | Hay una partida de AsBo, pero el cambio se declaró no significativo (H5); no aparece el DeBo | Evaluación independiente | Comprobar la coherencia entre la significatividad, las evaluaciones y las partidas |
| Cable no ignífugo en el túnel de Elda (0317) | El anejo dice que cumple, pero el cable en percha del túnel no es ignífugo, y el túnel de Alicante ni está en la tabla | Territorio y QGIS, con el experto normativo | Sacar los túneles del terreno, no solo del anejo, y cruzarlos con los cables |
| Timonerías del 0317 | El texto pide 2 timonerías y el descompuesto paga 1; la norma calla y remite al fabricante | Señalización y subsistema, con Presupuesto | Si la norma calla, pedir el dato (plano del pedido) en lugar de declarar el error |
| Elementos mal situados en QGIS (0317) | Se listaron muchos elementos que no cayeron en su sitio | Territorio y QGIS | Calibrar el eje con PK conocidos, validar cada punto contra la estación o el tramo que nombra la medición y marcar los dudosos en lugar de dibujarlos |
| Planning que no cuadra (DCO) | El planning no cuadra con compras, bandas y cortes | Planificación | Fijar puntos de parada (P0 a P6) y registrar las esperas con coste |
| Justificantes de lo oculto (DCO) | Picas, canaleta o zanjas se tapan y luego no se pueden demostrar | Evidencias | Pedir la foto o el acta antes de tapar, con fecha y PK |

## Qué está construido y qué falta

Hay piezas hechas para casos concretos, pero ningún agente es todavía genérico: casi todos llevan rutas y supuestos del proyecto donde nacieron. El trabajo ahora es generalizarlos sobre el formato común.

| Agente | Estado | Dónde está | Lo siguiente |
| --- | --- | --- | --- |
| Lector de proyecto | Parcial | Lectores de BC3 en el 0317 y en la base de arbitraje; lector de descompuestos en texto del DCO | Un solo lector BC3 + PDF que dé la ficha del proyecto |
| Presupuesto y BPA | Primera versión | Reglas R01–R12 (agente\_presupuesto) y 8 reglas de agujas; evolución de la BPA 2024–2026 | Entrada directa por BC3; BPA 2023 y 2026 completas |
| Territorio y QGIS | Primera versión | Eje calibrado del 0317; ranking de facilidad del DCO con relieve y carreteras | Validar la posición de cada elemento y marcar los dudosos |
| Experto normativo | Parcial | Catálogo de normas y cambios entre ediciones; tabla de obligaciones del DCO | Extraer los «deberá» de cada norma con la IA potente (en la fábrica) |
| Alcance | Manual | Flujo de piezas de lego y puntos de parada del DCO | Plantilla de piezas por tipo de instalación |
| Evidencias | Manual | Justificantes por partida del DCO | Generarlos desde el registro de extras |
| Certificación y cobro | Manual | Plan de acopios y certificación del DCO | Generarlos desde el BC3 y el planning |
| Contractual | Manual | Límites LCSP del registro de extras | Matriz situación → vía → límite → plazo |
| Resto (señalización, interfaces, estructuras, evaluación independiente, RAMS, planificación, abogado del diablo, diario de obra, BIM, curador) | Solo diseño | Esta arquitectura y el plan estratégico | Ficha de criterio de cada uno, empezando por señalización y evaluación independiente |

Orden propuesto: primero el lector y el registro común, porque todo depende de ellos. Después presupuesto, territorio y normativo, que ya tienen base. Al final los especialistas. Para extraer normas y escribir reglas conviene usar el modelo de IA más potente disponible, como pediste recordar.

## Cómo se construye

Cada agente es un módulo Python con tres piezas: su ficha de criterio, sus reglas y sus pruebas con casos reales. Un orquestador sencillo los ejecuta en orden sobre el registro común. La IA potente no corre en casa del cliente: trabaja en nuestra fábrica, con contenido público, escribiendo y mejorando esas reglas.

### Tecnología

| Pieza | Qué usamos | Por qué |
| --- | --- | --- |
| Agente | Módulo Python: ficha de criterio (texto estructurado), reglas (funciones) y pruebas (casos del 0317, del DCO y de los que lleguen) | Determinista, auditable, funciona sin red |
| Registro común y bases | SQLite: proyecto, partidas, hallazgos, BPA por año, normas con ediciones | Un solo fichero, sin servidor, se abre desde Python, QGIS y Excel |
| Orquestador | Python: ejecuta los bloques en orden y en paralelo dentro de cada bloque, y reabre hallazgos devueltos | Sin dependencias de terceros |
| Lectura de documentos | Lector BC3 propio; extracción de PDF con librerías libres; modelo local pequeño solo para texto libre o escaneado | Nada sale del ordenador |
| Mapa | GeoPackage + complemento de QGIS propio | El cliente lo usa en el QGIS que ya tiene |
| Salidas | Excel, BC3 (FIEBDC-3) que abre Menfis o Presto, IFC con IfcOpenShell, Word o PDF | Encaja con lo que ya usan las contratas |
| Fábrica (nuestro servidor) | Modelo de IA más potente disponible, por API en región UE y sin retención, más un entorno de agentes que lee normas y modificados y propone reglas | Solo datos públicos; cada regla pasa por las pruebas y por nuestro experto antes de entrar |
| Paquete del cliente | Python embebido + complemento QGIS; reglas compiladas y paquete de conocimiento firmado y cifrado, con licencia | El cliente usa el motor sin ver el «cómo» |

### Orden de construcción (dos semanas)

1. **Días 1–2 · Esqueleto:** esquema del registro común (los 14 campos), orquestador y lector unificado BC3 + PDF.
2. **Días 3–4 · Migrar lo que funciona:** presupuesto (R01–R12 y agujas), territorio y QGIS con validación de posición, sobre el registro común.
3. **Días 5–7 · Norma:** en la fábrica, extraer los «deberá» de las normas de CMS con la IA potente; el agente normativo los cruza con el árbol de piezas.
4. **Días 8–9 · Especialistas con ficha:** señalización y subsistema, estructuras, NoBo-DeBo-AsBo. Empiezan con reglas sacadas de los casos ya vistos.
5. **Días 10–11 · Dinero y filtro:** contractual (matriz LCSP), planificación con puntos de parada, abogado del diablo con su catálogo de objeciones.
6. **Días 12–14 · Entregables y paquete:** Excel, BC3, capa QGIS, plan de evidencias; empaquetado sin conexión.

### Piloto

El piloto mide si la arquitectura encuentra sola lo que ya encontramos a mano:

- **Prueba de memoria:** pasar el 0317 y el DCO de Valencia de principio a fin sin ayuda. El objetivo es que salgan los hallazgos conocidos: timonerías, nocturno, calefactor, cable del túnel, malla, pilotos y enclavamientos.
- **Prueba a ciegas:** pasar un proyecto que nadie ha mirado a fondo (por ejemplo, el 0020 o el 0422) y revisar tú los hallazgos uno a uno: cuáles son buenos, cuáles sobran y qué se escapó.
- **Prueba sin red:** repetir el análisis en un portátil desconectado y comprobar que da el mismo resultado.

Lo que se escape en el piloto se convierte en reglas nuevas, y así empieza a crecer la base.
