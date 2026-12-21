# Flujo de agentes para reclamar errores de presupuesto Adif

Dec 19, 2026

El flujo tiene seis agentes y una regla: no se declara error de presupuesto sin una cita normativa o un dato de proyecto que lo pruebe. Probado con el motor de aguja del 0317 (La Encina–Alicante), el flujo encuentra tres contradicciones internas del proyecto, pero la normativa de la carpeta no dice si cada motor de un desvío de tres hilos lleva una o dos timonerías. Ese dato está en los planos del fabricante del desvío, que no tenemos.

## El flujo y sus agentes

Cada partida sospechosa pasa por seis agentes en orden; el tercero puede devolver el caso con una petición de dato en vez de un veredicto.

*Diagram: Solo se declara error si una norma o un dato del proyecto lo prueba (flujo de reclamación · 6 agentes, 1 punto de parada)*

| Agente | Recibe | Entrega | Herramienta o fuente |
| --- | --- | --- | --- |
| 1. Lector de proyecto | Código de partida y carpeta del proyecto | Ficha de partida: texto del cuadro nº 1, descompuesto, líneas de medición, artículo del pliego (materiales, ejecución, abono, diurno o nocturno), anejo y planos que la citan, y contradicciones internas | BC3, pliego, anejos, planos (`arbitraje_base.py` ya lee el BC3) |
| 2. Auditor BPA | Ficha de partida | Partida BPA equivalente, diferencias recurso a recurso, códigos BPA renombrados o con letra añadida, recursos eliminados en la BPA vigente | BPA .bc3, NAG 9-0-0.0 y NAG 9-0-0.1, `base.json` |
| 3. Experto normativo | Una pregunta técnica cerrada («¿cuántas timonerías por motor en un DMMDH?») y el contexto de vía | Respuesta con cita literal (norma, edición, apartado) y un grado: exige, se deduce o la norma calla. Si calla, nombra el documento que falta | Carpeta de normativa vigente, `catalogo_normas.json`, documentación de partida de vía |
| 4. Analista contractual | Discrepancia confirmada | Tipo: error de medición, unidad no prevista (precio contradictorio), error de descomposición o contradicción entre documentos; qué documento prevalece y plazo | Pliego (cap. I.3), PCAP del contrato, LCSP |
| 5. Redactor de precio | Tipo de error y partida BPA de referencia | Precio nuevo con código NAG (dígito 10 = Z), descompuesto BPA, recursos nuevos con código W y su justificación, impacto en PEM | BPA, ofertas de fabricante, `propuestas.json` |
| 6. Revisor contrario | Ficha completa | Los argumentos que usaría Adif y si la reclamación los resiste; nota de solidez (alta, media, baja) | Las mismas fuentes, leídas en contra |

La regla de parada está en el agente 3: si la norma calla, el flujo no escribe «error de presupuesto»; escribe la consulta técnica a la Dirección de Obra o pide el plano que falta.

## Piloto, paso 1: lo que dice el proyecto 0317

El proyecto se contradice a sí mismo en tres puntos sobre la partida CFAW000001 (238 ud × 9.740,26 € = 2.318.181,88 € de PEM).

| Documento | Timonerías | Trabajo | Calefactor |
| --- | --- | --- | --- |
| Texto de la unidad (cuadro de precios nº 1 y BC3) | «CON 2 TIMONERÍAS» | No lo dice | No lo dice |
| Pliego, art. III.1.5.1, lista de materiales | «1 Timonería de accionamiento eléctrico de aguja sencilla o calce» | «Este trabajo se realizará en horario nocturno» | «Incluye resistencia calefactora anti-condensación» |
| Descompuesto (BC3 y Anejo 2) | Ninguna con su nombre: el código de la timonería BPA (MN19000660) lleva una N y se llama «EDIFICIO TÉCNICO», a 600 € | Equipo diurno MOM0001000, 15,9 h a 89,66 € | Está en la lista con cantidad vacía: no se suma |

Otros datos del proyecto que el agente 1 debe pasar al agente 3:

- **Tipo de aparato.** La documentación de partida (Anejo 1) usa desvíos DMMDH-G-60-500-0,071-CM/CR-TC: mixtos de tres hilos, carril 60 kg, radio 500 y corazón obtuso de puntas móviles.
- **Motores por desvío.** El Anejo 12, apartado 2.8, dice que «todos los desvíos estarán provistos de 4 motores», salvo la aguja 5b de Bifurcación La Encina (3), y 8 accionamientos por cambiador de hilo. Las líneas de medición del BC3 cuadran: 4 por desvío, 16 por pareja CH1-CH2.
- **Cerrojos.** CFAW000002 se mide igual que el motor (238 ud): un cerrojo por punto de accionamiento. Su pliego incluye «4 piezas planas, 4 cajas, 4 apéndices y 2 piezas de unión», un juego de piezas especiales que el descompuesto no paga.
- **Plano de montaje.** El único plano del motor (3.2.6) es el de un desvío de dos hilos de 1.668 mm con planos tipo S 03.20xx. No hay plano de montaje para tres hilos.

Según el pliego (I.3.11), si pliego y planos se contradicen prevalece el pliego. Qué prevalece entre el pliego y el cuadro de precios nº 1 lo dirá el PCAP, que no tenemos.

## Piloto, paso 2: lo que dice la normativa vigente

Ninguna norma de la carpeta dice cuántas timonerías lleva cada motor de un desvío de tres hilos; lo que sí fijan es que la timonería depende del aparato de vía y que la BPA paga una por motor.

| Norma (edición) | Qué dice | Qué aporta al caso |
| --- | --- | --- |
| ET 03.365.401.3, 4ª ed. (dic. 2025), accionamientos | Define «timonería» como todos los elementos que transmiten el movimiento a las partes móviles, y el «cambiador de hilo» de vía de ancho mixto | Nada sobre número de timonerías por motor |
| NAV 3-6-0.0, ap. 6.2, desvíos mixtos | Los cambios pueden aprovechar los de desvíos sencillos, «será necesario añadir un conjunto de aguja y contraaguja del mismo tipo» | En tres hilos hay más agujas que en dos hilos, así que hay más elementos que mover |
| NAV 3-6-0.1, ap. 5.5 | La proximidad de los hilos 1 y 3 «dificulta la instalación del semicambio y de su enclavamiento» | Reconoce que el enclavamiento en tres hilos es especial |
| NAV 3-6-4.8, 2ª ed. (ene. 2024), ap. 5.3.3 y 6 | En desvíos mixtos con corazón obtuso de puntas móviles, «tanto los barrones como las timonerías se depositarán en el interior de su correspondiente traviesa cajón»; las barras del tercer hilo se marcan D2/D3, C3 a C5 | Es exactamente el tipo DMMDH-…-CM/CR del 0317. Las timonerías llegan con el desvío |
| ET 03.361.120.3, ap. 2.3.12 | Transmisiones, tirantes, barras de mando y bastidores «tendrán la forma, dimensiones y calidades indicadas en los planos del pedido» | El número y forma de las timonerías lo fija el plano del fabricante del desvío |
| NAS 105, 135, 141, 146, 148 | Montaje y regulación en desvíos sencillos A, B, C, V, P, AV y en travesías de unión doble B1 | No hay NAS para desvíos de tres hilos |
| NAG 9-0-0.1, ed. 2026 | La BPA 2026 elimina MN19000658, 661 y 662: «juego de timonería, accionamiento eléctrico aguja, en desvío con 2, 3 y 4 cerrojos de uña» | Existió un precio de timonería para un motor que mueve varios cerrojos. Hoy no hay código BPA para ello |
| BPA (CFA010cea y CFA010cfa en el 0020) | Desvío de 3 y 4 motores: una timonería MN19000660 por motor | Para la BPA, cada motor lleva una timonería |

Veredicto del agente 3: **la norma calla.** Con lo que hay no se puede afirmar que cada motor necesite dos timonerías. Para cerrarlo hace falta el plano del pedido del desvío DMMDH (fabricante) o una consulta a la Dirección de Obra.

El revisor contrario añade un riesgo: si las timonerías vienen con el desvío (NAV 3-6-4.8 y ET 03.361.120.3), Adif puede decir que se pagan en el proyecto de vía, no en el de instalaciones de seguridad.

## Piloto, paso 3: partida adecuada y precio

La partida BPA adecuada es CFA010aab, motor eléctrico de aguja sencilla en trabajo nocturno (9.930,91 € en el BC3 de 2025 del 0422), porque el pliego del 0317 exige trabajo nocturno. Con una timonería bien pagada, la diferencia es de 562,59 € por motor; con dos, de 1.248,87 €.

| Escenario (precio por motor, PEM) | Precio unitario | Diferencia por motor | Total 238 ud | Diferencia total | Base |
| --- | --- | --- | --- | --- | --- |
| Proyecto, CFAW000001 tal cual | 9.740,26 € | — | 2.318.181,88 € | — | BC3 0317 |
| BPA CFA010aaa, diurno | 9.600,55 € | −139,71 € | 2.284.930,90 € | −33.250,98 € | BPA: 13,9 h y no 15,9 h |
| BPA CFA010aab, nocturno | 9.930,91 € | +190,65 € | 2.363.556,58 € | +45.374,70 € | Partida BPA de referencia |
| A. 1 timonería a precio BPA + calefactor, diurno | 9.924,99 € | +184,73 € | 2.362.147,62 € | +43.965,74 € | Corrige el descompuesto sin cambiar la unidad |
| A-N. Lo mismo, nocturno (lo que dice el pliego) | 10.302,85 € | +562,59 € | 2.452.078,30 € | +133.896,42 € | Pliego art. III.1.5.1 |
| B. 2 timonerías + calefactor, diurno | 10.611,26 € | +871,00 € | 2.525.479,88 € | +207.298,00 € | Texto de la unidad |
| B-N. 2 timonerías + calefactor, nocturno | 10.989,13 € | +1.248,87 € | 2.615.412,94 € | +297.231,06 € | Texto de la unidad + pliego |

Todos los importes son PEM, con 6 % de costes indirectos y los 15,9 h del proyecto. En contrato, al precio contradictorio se le aplica la baja de adjudicación (NAG 9-0-0.0, ap. 3.1, que remite al informe de la Abogacía del Estado de 2016).

**Propuesta de precio contradictorio (escenario B-N, condicionado a que el plano del desvío confirme dos timonerías por motor).** Código propuesto CFA010aabZ (NAG 9-0-0.0: precio nuevo sin modificado, dígito 10 = Z). Texto: «Accionamiento eléctrico para aguja de desvío mixto de tres hilos tipo DMMDH, con dos juegos de timonería, cerrojo de uña, anclajes, bastidor de palastros y resistencia calefactora, incluso rotulado. Totalmente montado y conexionado. Trabajo: nocturno.»

| Código | Ud | Descripción | Cantidad | Precio | Importe |
| --- | --- | --- | --- | --- | --- |
| MOM0001001 | h | Equipo de instalaciones de seguridad nocturno | 15,900 | 112,08 € | 1.782,07 € |
| MN19000348 | ud | Candado unificado tipo Abloy | 2 | 9,55 € | 19,10 € |
| MN19000004 | ud | Accionamiento eléctrico de aguja o calce, 220 V c.a. | 1 | 6.347,00 € | 6.347,00 € |
| MN19000329 | ud | Caja de bornas para motor de aguja | 1 | 227,81 € | 227,81 € |
| MN19000115 | ud | Bastidor de palastros | 1 | 559,32 € | 559,32 € |
| MN19000660 | ud | Juego de timonería, accionamiento eléctrico aguja sencilla o calce | 1 | 647,43 € | 647,43 € |
| MN1900W001 | ud | Segundo juego de timonería para aguja de tercer hilo (precio nuevo, código W) | 1 | 647,43 € | 647,43 € |
| MN19000300 | m | Cable flexible 4×1,5 mm² (FCA) | 5 | 2,02 € | 10,10 € |
| MN21015101 | ud | Calefactor | 1 | 126,84 € | 126,84 € |
| %CIND | % | Costes indirectos | 6 % | 10.367,10 € | 622,03 € |
|  |  | **Total** |  |  | **10.989,13 €** |

El precio de MN1900W001 es provisional: copia el de la timonería BPA hasta tener una oferta del fabricante o el último precio BPA de MN19000658 (timonería para desvío con 2 cerrojos), que está en BPA anteriores a 2026.

## Lagunas del flujo

El hueco principal es de documentos, no de agentes: al experto normativo le faltan los planos de señalización y de vía que deciden estas preguntas.

| Laguna | Por qué importa | Cómo cerrarla |
| --- | --- | --- |
| Planos del pedido de los desvíos DMMDH (fabricante) | Fijan cuántas timonerías y cerrojos lleva cada punto de accionamiento (ET 03.361.120.3, ap. 2.3.12) | Pedirlos a Adif o a la Dirección de Obra; si la obra está adjudicada, al suministrador del desvío |
| Planos tipo de señalización S 03.xxxx | El plano 3.2.6 del 0317 cita 20 planos S 03.20xx y S 03.12xx; la carpeta solo tiene planos tipo de vía (PAV) | Añadir a la carpeta la serie S 03 de Adif |
| Norma de montaje de instalaciones de seguridad en desvíos de tres hilos | No hay NAS equivalente a la 148 (TUD) para tres hilos; el experto no tiene dónde mirar | Confirmar con Adif si existe una instrucción técnica; si no, tratar el caso como consulta |
| BPA 2026 en .bc3 | Solo está la fe de erratas y la guía NAG 9-0-0.1. Los precios de este documento son los de 2025 (BC3 del 0422) | Copiar el .bc3 de la BPA 2026 en la carpeta 08 |
| BPA anteriores a 2026 | Darían el último precio de MN19000658 (timonería para 2 cerrojos), referencia directa para el precio nuevo | Guardar las BPA históricas |
| PCAP de cada contrato | Decide qué prevalece entre el pliego y el cuadro de precios nº 1, y la baja | Añadirlo a cada carpeta de proyecto |
| Conocimiento de campo | Ninguna norma recoge cómo se montan hoy los desvíos de tres hilos de Adif | Un experto humano valida el veredicto del agente 3 cuando la norma calla |

Lo que ya se puede plantear sin cerrar la laguna, porque sale de los propios documentos del 0317: el descompuesto no paga el trabajo nocturno que exige el pliego, no suma el calefactor que el pliego incluye y paga la timonería con un código BPA renombrado y por debajo de su precio (escenario A-N, +133.896,42 € de PEM). La solidez es media: el agente contractual debe confirmar si un error del descompuesto se puede reclamar cuando el precio del cuadro nº 1 es contractual.

## Fuentes

Todas leídas de las carpetas de Roberto (solo lectura), salvo la base de arbitraje.

- Proyecto 325 27507 0317: BC3 del presupuesto (401007), pliego (300000, arts. I.3.11, I.3.14, III.1.5.1, III.1.5.2), Anejo 1 documentación de partida, Anejo 2 justificación de precios, Anejo 12 señalización (ap. 2.8), planos (plano 3.2.6).
- BC3 de los proyectos 325 27507 0422 y 325 06110 0020, como referencia de precios BPA.
- ET 03.365.401.3 4ª ed.; ET 03.363.001.3; ET 03.361.120.3; NAV 3-6-0.0; NAV 3-6-0.1; NAV 3-6-4.8 2ª ed.; NAV 3-6-0.9; NAS 105, 135, 141, 146 y 148; NAG 9-0-0.0 3ª ed.+M1; NAG 9-0-0.1 ed. 2026.
- Análisis previo: [Informe de reclamaciones del 0317](https://claude.ai/artifact/XbhzAV3a2mGncG1Z68rcvi) y la base de arbitraje (`/mnt/project-files/arbitraje/herramientas/`).

# Fichas de agentes

Cada agente tiene un solo trabajo, una salida con formato fijo y dos tipos de conocimiento: el que consulta **por referencia** (documentos que lee y cita, sin reescribirlos) y el que aplica **por directriz** (reglas y criterios que escribimos nosotros). Las directrices son el producto; las referencias y el motor se pueden conseguir.

Un orquestador abre un expediente por proyecto, ordena las partidas por importe por probabilidad de éxito (sale del cuadre de la base) y, al final, registra el resultado real de cada reclamación: aceptada, rechazada o negociada, y por cuánto. Ese registro alimenta los agentes 4 y 6.

## 1. Lector de proyecto

| Campo | Contenido |
| --- | --- |
| Para qué | Convertir el proyecto en hechos citables. Un hecho con documento y artículo no se discute |
| Recibe | Carpeta del proyecto (BC3, pliego, memoria, anejos, planos y PCAP si existe) y la partida o capítulo a revisar |
| Cómo | 1) Lee el BC3: texto, descompuesto y cada línea de medición. 2) Localiza el artículo del pliego de esa partida y extrae materiales, ejecución, medición y abono, y si es diurno o nocturno. 3) Busca el código y sus palabras clave en anejos y planos. 4) Cruza cantidades: texto frente a descompuesto, pliego, mediciones y anejo. 5) Lista las contradicciones |
| Entrega | Ficha de partida (JSON) y lista de contradicciones, cada una con documento, artículo o página y cita literal |
| Por referencia | El propio proyecto y el formato FIEBC-3 |
| Por directriz | Lista de comprobación por familia de partida (para un motor de aguja: timonerías, cerrojo, calefactor, bastidor, diurno o nocturno, tipo de aparato, motores por aparato) y cómo leer pliegos a dos columnas |
| Motor | Lectura del BC3 determinista (ya existe en `arbitraje_base.py`); pliego y anejos con IA |
| Control | Ninguna afirmación sin cita. Los recuentos deben cuadrar con el BC3 (238 motores = 238 líneas) |
| ¿Lo copia la contrata? | Sí, salvo las listas de comprobación por familia |

## 2. Auditor BPA

| Campo | Contenido |
| --- | --- |
| Para qué | Fijar contra qué precio oficial se compara y dónde se separa el proyecto |
| Recibe | Ficha de partida, BPA del año del proyecto y BPA vigente (.bc3), base acumulativa |
| Cómo | 1) Asigna la partida a su familia BPA por código, texto y recursos. 2) Elige la variante por trabajo (D, N, DE, NE), banda y condición, según el pliego y no según el título. 3) Compara recurso a recurso: código, cantidad y precio. 4) Busca patrones: código BPA con letra añadida, recurso renombrado, precio redondo, cantidad vacía, rendimiento distinto. 5) Consulta en NAG 9-0-0.1 los recursos eliminados o cambiados. 6) Compara con el mismo código en los demás proyectos de la base |
| Entrega | Partida BPA de referencia y tabla de desviaciones con importe por unidad y total |
| Por referencia | BPA por año (.bc3), NAG 9-0-0.0 y NAG 9-0-0.1, base acumulativa |
| Por directriz | Reglas de detección de patrones, umbral mínimo para informar, criterio para elegir variante |
| Motor | Casi todo determinista |
| Control | Recalcular el precio del proyecto desde su descompuesto y cuadrar al céntimo (9.740,26 €) |
| ¿Lo copia la contrata? | El motor sí. Las BPA de años anteriores y la base de varios proyectos, no |

## 3. Experto normativo (uno por disciplina: agujas, señales, cables, energía, vía)

| Campo | Contenido |
| --- | --- |
| Para qué | Convertir «lo que debería ser» en una cita, o reconocer que no la hay |
| Recibe | Una pregunta cerrada generada desde las contradicciones del agente 1 y el contexto: tipo de aparato, ancho, línea, fecha de licitación |
| Cómo | 1) Traduce la pregunta a elemento, aparato y disciplina. 2) Selecciona normas del catálogo, vigentes a la fecha de licitación y hoy. 3) Busca en el texto y en el control de cambios entre ediciones. 4) Da un grado: exige, se deduce o calla. 5) Si calla, consulta las fichas de criterio; si tampoco hay, redacta la petición de dato. 6) Anota los argumentos normativos en contra |
| Entrega | Dictamen: grado, citas literales (norma, edición, apartado), edición aplicable y, si calla, el documento que falta |
| Por referencia | Normativa vigente y derogada con ediciones y fechas, planos tipo, ETI, fichas de fabricante, planos del pedido |
| Por directriz | Mapa elemento → normas por disciplina; regla de edición aplicable (licitación o ejecución); regla de parada; fichas de criterio |
| Motor | IA con búsqueda en el corpus. Una persona experta valida todo dictamen «se deduce» o «calla» |
| Control | El dictamen se puede rehacer leyendo solo las citas |
| ¿Lo copia la contrata? | Puede preguntar a una IA, pero sin catálogo con historial de ediciones ni fichas de criterio obtiene respuestas sin fecha ni grado |

## 4. Analista contractual

| Campo | Contenido |
| --- | --- |
| Para qué | Decidir si la discrepancia se cobra, por qué vía y antes de cuándo |
| Recibe | Discrepancia confirmada y dictamen; PCAP, pliego (capítulo I), PCAG de Adif, LCSP |
| Cómo | 1) Clasifica: error de medición, unidad no prevista, error de descomposición, contradicción entre documentos o cambio normativo posterior. 2) Aplica el orden de prevalencia del PCAP. 3) Elige vía: precio contradictorio, reclamación de medición, modificado o liquidación. 4) Fija el plazo (el pliego del 0317, I.3.14, exige el precio antes de ejecutar). 5) Aplica baja y coeficientes |
| Entrega | Vía, fundamento, plazo y solidez preliminar |
| Por referencia | LCSP, RGLCAP, PCAG de Adif, PCAP del contrato |
| Por directriz | Matriz tipo de error × vía × solidez, calibrada con resultados reales |
| Motor | IA con matriz; revisión jurídica en los casos de importe alto |
| ¿Lo copia la contrata? | Tiene asesoría jurídica, pero no una matriz calibrada con muchos resultados |

## 5. Redactor de precio

| Campo | Contenido |
| --- | --- |
| Para qué | Entregar el precio listo para presentar a la Dirección de Obra |
| Recibe | Partida BPA de referencia, vía y dictamen |
| Cómo | 1) Parte del descompuesto BPA de la variante correcta. 2) Añade o sustituye recursos con código W y su justificación (oferta, BPA anterior). 3) Codifica según NAG 9-0-0.0 (dígito 10: Z, M, F o L). 4) Redacta la unidad citando la norma. 5) Calcula impacto en PEM y PEC con baja. 6) Exporta a BC3 y ficha |
| Entrega | Precio en BC3, ficha justificativa e impacto económico |
| Por referencia | BPA, ofertas de fabricantes |
| Por directriz | Plantilla de redacción, reglas NAG, banco de precios de recursos no BPA |
| Motor | Cálculo determinista; texto con IA |
| ¿Lo copia la contrata? | El formato sí; el banco de precios no BPA normalizado, no |

## 6. Revisor contrario

| Campo | Contenido |
| --- | --- |
| Para qué | Que la reclamación aguante la primera respuesta de Adif |
| Recibe | Ficha completa |
| Cómo | Prueba cada objeción del catálogo: el precio del cuadro nº 1 es contractual; está incluido en otra partida u otro proyecto (vía); la oferta lo aceptó; se ejecutó sin precio previo; la edición de la norma no aplica. Puntúa |
| Entrega | Solidez alta, media o baja, con cada objeción y su respuesta |
| Por directriz | Catálogo de objeciones de Adif y respuestas que han funcionado |
| ¿Lo copia la contrata? | No, si el catálogo se alimenta de resultados reales |

# Ventaja y conocimiento a aportar

Una contrata puede montar estos seis agentes en semanas: leer un BC3 o preguntar a una IA por una norma ya no es una ventaja. Lo que no puede copiar rápido es lo que los alimenta: una base de muchos proyectos, la normativa con su historial de ediciones, las fichas de criterio de un experto y el registro de cómo han acabado las reclamaciones. El producto es esa combinación, no los agentes.

## Qué puede hacer la contrata mañana y qué no

| Elemento | ¿Lo hace la contrata mañana? | Por qué | Cómo lo protegemos |
| --- | --- | --- | --- |
| Leer BC3, pliego y anejos con IA | Sí | Presto, Arquímedes y cualquier IA general lo hacen | No es el producto. Es la puerta de entrada |
| Comparar con la BPA vigente | En parte | La BPA vigente se consulta en el visor de Adif; el .bc3 está en la intranet de Adif | BPA de todos los años en .bc3, con los recursos eliminados (como la timonería MN19000658) |
| Base de varios proyectos | No | Una contrata solo ve sus propios contratos. El patrón «mismo código BPA renombrado en varios proyectos del mismo redactor» solo aparece al juntar muchos | Cada proyecto nuevo se suma a la base (hoy 9) |
| Normativa con ediciones, fechas y cambios | Difícil | Adif publica lo vigente; lo derogado y las fechas de cambio exigen un archivo propio | Mantener el catálogo y el control de cambios (`catalogo_normas.json`, `control_cambios.json`) |
| Fichas de criterio para cuando la norma calla | No | Es conocimiento de campo; en el piloto, cuántas timonerías lleva un DMMDH | Las escribe y firma un experto, con versión y fecha |
| Matriz de reclamabilidad (tipo de error × vía × solidez) | No | Solo se calibra con resultados de reclamaciones | Registrar cada resultado en el expediente |
| Catálogo de objeciones de Adif y respuestas | No | Se aprende reclamando | Igual: viene del registro de resultados |
| Banco de precios de recursos no BPA | Difícil | Cada contrata tiene ofertas, pero sueltas | Normalizar ofertas con código W, fecha y fuente |

Dos riesgos honestos. Una contrata grande con oficina técnica podría construir algo parecido en 6 a 12 meses si decide invertir. Y lo que se le entregue como herramienta se puede copiar; lo que se entregue como resultado, no.

## Conocimiento que aportamos por referencia

Documentos que los agentes leen y citan tal cual. Su valor está en tenerlos completos, ordenados y con fecha.

| Referencia | Estado hoy | Prioridad |
| --- | --- | --- |
| Normativa Adif vigente y derogada, con edición y fecha | En la carpeta; faltan fechas de derogación | Alta |
| BPA en .bc3 de cada año (2017 a 2026) | Falta la de 2026 y las históricas | Alta |
| Proyectos históricos completos (BC3, pliego, anejos, planos, PCAP) | 9 proyectos, 5 con BC3, ningún PCAP | Alta |
| Planos tipo de señalización (serie S 03) y de vía (PAV) | Solo PAV | Alta |
| PCAG de Adif, LCSP, RGLCAP | No están | Media |
| Planos del pedido y fichas de fabricante de aparatos de vía y accionamientos | No están | Media |
| Precios contradictorios y modificados aprobados (publicados en la Plataforma de Contratación cuando existan) | No están | Media |

## Conocimiento que aportamos por directriz

Reglas y criterios que escribimos nosotros. Esto es el producto y no se entrega como herramienta.

1. **Listas de comprobación por familia de partida.** Qué mirar en cada familia (motores de aguja, cerrojos, comprobadores, señales, cables, balizas, energía). Ejemplo: motor de aguja → timonerías, cerrojo, calefactor, bastidor, diurno o nocturno, tipo de aparato, motores por aparato.
2. **Reglas de detección frente a la BPA.** Código BPA con letra añadida, recurso renombrado, precio redondo, cantidad vacía, variante D/N que no cuadra con el pliego, recurso eliminado en la BPA vigente.
3. **Mapa elemento → normas por disciplina**, con la regla de qué edición aplica (licitación o ejecución).
4. **Grados del dictamen y regla de parada.** Exige, se deduce o calla; si calla, no hay error, hay petición de dato.
5. **Fichas de criterio.** Una por pregunta que la norma no resuelve, firmada por un experto: pregunta, respuesta, fuente (plano de fabricante, práctica de obra), fecha.
6. **Matriz de reclamabilidad.** Tipo de error × vía × solidez, empezando por criterio experto y ajustada con resultados.
7. **Catálogo de objeciones de Adif** con la respuesta que mejor ha funcionado.
8. **Plantillas de precio nuevo** conformes a NAG 9-0-0.0 (códigos W y Z, texto, justificación, impacto con baja).

## Cómo convertirlo en producto

- **Vender resultados, no la herramienta.** El cliente recibe fichas de reclamación y precios listos; las directrices y la base se quedan en nuestro lado.
- **Dos momentos de venta.** En licitación, para ajustar la oferta sabiendo qué partidas están mal pagadas; en ejecución, para reclamar antes de ejecutar la unidad (el precio contradictorio se fija antes, pliego I.3.14). La contrata suele mirarlo tarde, ya en obra.
- **Cada encargo mejora el siguiente.** Cada proyecto suma a la base y cada resultado calibra la matriz y el catálogo de objeciones; eso es lo que un competidor que empieza hoy no tiene.

Siguiente paso propuesto: escribir las tres primeras directrices (lista de comprobación de la familia CFA de agujas, matriz de reclamabilidad inicial y fichas de criterio del 0317) y probarlas con otro proyecto de la base.

# Producto propio

El producto es una aplicación nuestra que entra y sale por los formatos que el cliente ya usa: BC3 para Menfis o Presto, capas para QGIS, Word o PDF para la Dirección de Obra. Lo que no se puede copiar se queda en nuestro servidor: la base de proyectos y modificados, las directrices y los resultados. El modelo de IA es una pieza que se puede cambiar, desplegada en la UE o en local.

## Arquitectura en cuatro capas

| Capa | Qué hace | Dónde corre | Qué ve el cliente |
| --- | --- | --- | --- |
| Entrada | Lee BC3, PDF de pliego y anejos, planos y PCAP | En el equipo o servidor del cliente | Arrastra la carpeta del proyecto |
| Motor | Lectura determinista del BC3, reglas BPA, cálculo de precios e impacto. Los seis agentes se encadenan aquí | Servidor nuestro o del cliente | Nada: solo un estado de avance |
| Núcleo de conocimiento | Base de proyectos y modificados, normativa con historial de ediciones, BPA de todos los años, directrices, fichas de criterio, registro de resultados | Solo en nuestro servidor, cifrado | Nada. Las directrices y las instrucciones a la IA nunca salen |
| Salida | BC3 con los precios contradictorios (importable en Menfis o Presto), proyecto QGIS con las incidencias por PK, informe en Word o PDF, Excel | Se entrega al cliente | El resultado, listo para presentar |

Para el cliente, el producto es «subo el proyecto y me devuelve las reclamaciones, en mi programa de presupuestos y en el mapa». No ve las reglas que hay detrás, que son lo que tendría que reconstruir para hacerlo él.

## Integración con Menfis y QGIS

- **Menfis (Cegid).** Su página no menciona una API; sí importa y genera BC3 ([Cegid Menfis](https://www.cegid.com/ib/es/productos/programa-software-presupuestos-obra/)). La integración segura es por BC3: el producto entrega un BC3 con los precios nuevos codificados según NAG 9-0-0.0 y el cliente lo abre en Menfis. Si Cegid ofrece otra vía, hay que confirmarlo con ellos. Lo mismo vale para Presto y Arquímedes.
- **QGIS.** Un complemento propio en Python que pinta las partidas reclamables sobre el eje de la línea por PK, con su importe y su solidez, reutilizando lo ya hecho para el 0317. Es lo que más impresiona en una reunión y lo que menos se parece a «preguntar a una IA».

## Confidencialidad

El problema no es Claude en sí: es usar la versión de chat. Hay tres formas de desplegar el modelo sin que los proyectos salgan de un entorno controlado.

| Opción | Cómo | A favor | En contra |
| --- | --- | --- | --- |
| Nube privada en la UE | Claude a través de Amazon Bedrock, Google Vertex o Microsoft Foundry en región europea | Misma calidad que aquí. Según Anthropic, por defecto no usa datos de clientes comerciales para entrenar ([cumplimiento regional](https://claude.com/es/regional-compliance)) | La página marca parte de la oferta europea como «próximamente»; confirmar región y residencia por país antes de vender |
| Modelo abierto en servidor propio | Un modelo de pesos abiertos en un servidor nuestro o del cliente | Nada sale del edificio del cliente | Menos capaz en razonamiento normativo; más coste de mantenimiento |
| Mixto (recomendado) | Lectura del BC3, reglas y cálculos en local; el modelo solo recibe fragmentos sin nombre de obra, empresa ni importes totales | Lo sensible nunca sale; la calidad del modelo se mantiene | Hay que diseñar bien la anonimización |

## Modificados: la fuente que más vale

Cada modificado es una laguna confirmada: alguien ya pagó por descubrir que el proyecto estaba mal. Juntar muchos permite pasar de «este proyecto tiene un error» a «esta familia de partidas acaba en modificado X veces de cada 10», y eso no lo tiene una contrata que solo ve sus contratos.

- **Dónde están.** La ley obliga a publicar los anuncios de modificación (arts. 63.3 y 207.3 LCSP). La Oficina Independiente de Regulación y Supervisión de la Contratación revisó 553 anuncios de modificación de obras SARA en 2025; el 90 % de las modificaciones no estaban previstas en el pliego administrativo, y la causa más frecuente fueron «circunstancias imprevisibles» (36,7 %). También avisa de que la calidad de lo publicado tiene «un importante margen de mejora» ([informe de supervisión 2026, módulo 8](https://www.hacienda.gob.es/rsc/oirescon/informe-anual-supervision-2026/ias2026-modulo8.pdf)). El anuncio da la pista; el proyecto modificado completo hay que conseguirlo por contactos, por las contratas o con una solicitud de acceso a la información.
- **Qué sacar de cada uno.** Partidas del proyecto original frente a las del modificado; precios nuevos aprobados y su descompuesto; mediciones que cambiaron; causa declarada; porcentaje de variación; familia de partida; redactor del proyecto.
- **Qué produce.** Un mapa de riesgo por familia de partida y por redactor, que el agente 2 usa para priorizar y el agente 6 para anticipar objeciones. Y precios contradictorios ya aprobados por Adif, que son la mejor justificación posible para uno nuevo.

## Orden propuesto

1. Conseguir los primeros modificados y cargarlos en la base junto a su proyecto original.
2. Escribir las tres primeras directrices (agujas, matriz de reclamabilidad, fichas de criterio del 0317).
3. Separar el motor (local) del núcleo de conocimiento (servidor) y elegir el despliegue del modelo.
4. Salidas en BC3 y complemento de QGIS.
5. Piloto con un cliente sobre un proyecto en licitación.
