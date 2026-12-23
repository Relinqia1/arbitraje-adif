# Motor de arbitraje · esqueleto (días 1–2 de la arquitectura v2)

Funciona sin red. Python 3.10+, `pypdfium2` o `pdfplumber` para PDF.

```
python -m motor.cli analizar proyecto.bc3 memoria.pdf anejo_16.pdf --codigo 0317 --salida 0317.sqlite
python -m pytest motor/tests
```

## Piezas

| Pieza | Fichero | Qué hace |
| --- | --- | --- |
| Registro común | `registro.py` | Hallazgo con los 14 campos, estados (abierto/completo/descartado), pregunta abierta, devolución a otro bloque. SQLite con la ficha completa (partidas, recursos, mediciones, elementos, actividades, vínculos, requisitos, normas). |
| Ficha del proyecto | `modelo.py` | Alcance, Partida/Recurso/Medición, Elemento, Actividad, Vínculo, Requisito, NormaCitada. Cada dato lleva su fuente (documento + página o partida del BC3). |
| Lector BC3 | `lector/bc3.py` | FIEBDC-3: ~V ~C ~D ~Y ~T ~M. Capítulos, descompuesto, precio calculado si falta, mediciones con PK/ubicación, códigos no BPA (W/Z). |
| Lector PDF | `lector/pdf.py` | Texto por página; tipo de documento; avisa de páginas escaneadas. |
| Lector unificado | `lector/ficha.py` | 1) alcance: líneas, tramos, fronteras de PK; 2) lo que se monta, desde el BC3 y desde los documentos (lo que nadie paga queda «SIN PARTIDA»); 3) cadena verbo → recursos → requisitos. |
| Conocimiento | `conocimiento/*.json` | Catálogo de elementos y descomposiciones de actividades (capa N, ampliable por el curador). |
| Orquestador | `orquestador.py` | Bloques en orden, agentes de un bloque en paralelo, devoluciones a bloques anteriores. |
| Precios de la BPA | `precios/` | Ejecuta los programas ~P de los cuadros de Adif (BC3 o `.men`) y da el descompuesto y el precio de un código con opciones, como CIA010abd. Si falta un dato, da error: no rellena huecos. |
| Agentes | `agentes/` | `lector` (bloque 0) y `cadena` (bloque 1), el primero que escribe hallazgos. |

## La cadena proyecto → presupuesto → norma

```
memoria: «el armario se atornillará a la bancada»
  └─ actividad: atornillar (elemento: armario E003, partida UAR003W030)
       ├─ recursos esperados: tornillo ✔ pagado · arandela ✘ · tuerca ✘      → hallazgo C…
       └─ requisitos: ATO-CALC cálculo del tornillo · ATO-POS posición en el armario …
            veredicto «calla» hasta que el experto normativo lo ate a norma/edición/apartado → hallazgo N… (bloque 2)
```

Además, `componentes.json` recoge lo que el texto de una partida dice que **incluye** («con 2 timonerías,
anclajes y bastidor»). El lector ata cada artículo del pliego a su partida por el código («ARTÍCULO III.1.5.1.
CFAW000001 …») y compara con el descompuesto. Un recurso con rendimiento 0 cuenta como no pagado.
En el 0317 real esto saca solo el caso de las timonerías de CFAW000001 (hallazgo T).

Estados del vínculo: `pagado` (en el descompuesto), `solo_texto` (el texto de la partida lo nombra
pero el descompuesto no lo paga: Adif dirá «incluido en el precio»), `no_encontrado`, `pendiente` (no hay BC3).

## Límites conocidos

- Los requisitos de `descomposiciones.json` son plantillas de criterio: falta atarlos a la norma vigente (días 5–7).
- El PK suelto «123+456» sin prefijo PK puede dar falsos positivos en textos normativos.
- Sin OCR: las páginas escaneadas se listan como aviso.
- Las pruebas del repo usan un proyecto sintético. El 0317 real se ha pasado fuera del repo (los datos de cliente no entran).
- La cadena por verbos («conexionar», «poner a tierra») es ruidosa con descompuestos BPA, que pagan conjuntos y no tornillería: falta el criterio de qué material compuesto cubre qué.
- Las líneas y tramos salen de memoria y anejos; el pliego no se usa para el alcance porque trae texto genérico de otras líneas.
- `precios/`: 12 de las 3.062 familias del cuadro 2026 tienen errores de escritura en su programa y no se calculan.
