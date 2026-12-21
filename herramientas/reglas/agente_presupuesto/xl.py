import json,openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
R=json.load(open('res.json')); IMP=json.load(open('imp.json')); P=json.load(open('/tmp/an/prices.json'))
items={i['code']:i for i in json.load(open('/tmp/an/items.json'))}
wb=openpyxl.Workbook()
H=Font(bold=True,color="FFFFFF"); HF=PatternFill("solid",fgColor="1F3A5F")
def head(ws,w):
    for c in ws[1]: c.font=H; c.fill=HF; c.alignment=Alignment(wrap_text=True,vertical="center")
    for i,x in enumerate(w): ws.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width=x
    for r in ws.iter_rows(min_row=2):
        for c in r: c.alignment=Alignment(wrap_text=True,vertical="top")
    ws.freeze_panes="B2"
a=wb.active; a.title="Agente presupuesto"
a.append(["Regla","Qué comprueba","Datos que necesita","Resultado en el DCO","€ PEM (orden)","Para qué sirve","Fuerza"])
rules=[
("R01","Edición de la BPA usada frente a la vigente al redactar, licitar y ejecutar","Anejo 4 (cita de la BPA) + ediciones de la BPA","El proyecto (abril 2025) está valorado con la BPA de ENERO 2023 (BPA_ENERO23_V2), cuando ya existían la 2024 y la 2025","+230 k€ a precios 2025; +486 k€ a precios 2026 (+4,1 %)","Saber cuánto 'vale de verdad' hoy lo que se paga a precio de 2023. Argumento para precios nuevos y para no aceptar contradictorios a precio 2023","Alta como dato; la vía de cobro depende de la NAG 9-0-0.0 y del PCAP"),
("R02","Subida de mano de obra, material y maquinaria por recurso","Descompuestos + precios de cada edición","Mano de obra +16,3 % (2,88 → 3,35 M€); material ≈0 %; maquinaria ≈0 %. Los equipos nocturnos suben de 104,93 a 122,73 €/h","+470 k€ solo en mano de obra","Las partidas con mucha mano de obra nocturna (pruebas, montaje DCO, tendidos) son las que peor pagan hoy","Alta"),
("R03","Opciones de una familia que Adif cambió después","Familias paramétricas por edición","CIA010$ (el DCO de campo) pierde en 2025 el 'suplemento circulación' y gana BANDA DE MANTENIMIENTO (2026: x1,2 / x1,4 / x1,8 sobre la mano de obra). El proyecto paga CIA010ab 'N/-/-', sin banda","+104 k€ (banda ≥5 h) / +207 k€ (3–5 h) / +415 k€ (<3 h), sobre 93 DCO a precios 2026","Adif ya reconoce en su propia BPA que montar el DCO en una banda corta cuesta más","Alta"),
("R04","Banda de mantenimiento y trabajo nocturno sin coeficiente","Texto de la partida + descompuesto + BPA vigente","Las pruebas (PBD130acb, 616 k€, 95 ud) son nocturnas sin banda; CMS solo tiene banda en el 6 % de sus familias","Por valorar (pieza N01)","Pieza nueva 'suplemento por banda' en CMS","Media-alta"),
("R05","Familias o recursos dados de baja después","Altas y bajas por edición","PBE070c (carga de datos en inventario) es de una familia que Adif dio de baja en 2025; la sustituye PBF010 (41,86 €)","Pequeño","Evitar que pidan entregar algo con un código que ya no existe; actualizar al nuevo","Baja"),
("R06","Familias de la BPA que existen y el proyecto no usa","Catálogo de familias de la BPA + alcance","CIA050$ 'Módulo de cerramiento antivandálico 1940x2500 mm' está en el propio subcapítulo de DCO de la BPA y el proyecto no lo usa para los pasos sin malla","Da precio BPA al extra E06 (125–200 k€)","El extra de la malla deja de ser un precio a negociar: tiene precio de Adif","Alta"),
("R07","Familias nuevas (2025–2026) que cubren trabajos que la obra tendrá","Altas de familias por edición","CIA070$ puesto de mantenimiento DCO (2025); CAC170 firewall de enclavamiento (6.885,21 €); TFH030$ firewall de telecom (2026); PBF020$/PBF040$ toma y carga de datos GIS en SIGTYE (2026); TCJ070 almacenamiento de cable de FO (32,45 €); TCJ080$ protección de cable en arqueta; EPN010$ premantenimiento (energía)","Por valorar; ciberseguridad y SIGTYE son los más claros","Piezas que hoy faltan y que Adif ya sabe valorar: ciberseguridad (N12), carga en SIGTYE (N13, encaja con el gestor QGIS), premantenimiento (N07)","Media-alta"),
("R08","Precios que Adif corrigió después por estar mal","Cambios de precio grandes por recurso","Estación de trabajo MN19000514: 4.052 → 7.772 € (+92 % en 2026); tarjeta de 8 salidas vitales MN19000991 +16 %; interfaz con el campo MN19000650 −23 %","Pequeño","Señala recursos mal valorados en la BPA del proyecto","Baja"),
("R09","Precios W (no BPA): que tengan descompuesto y justificación","Códigos con W en el 4º carácter","CIAW000001–06, CODW000001, OECW000001, PNAW000007–09, GBCW. CIAW000005 es una partida alzada a justificar (23.470,70 €) sin descompuesto; las PNAW (BIM) tampoco tienen descompuesto en el Anejo 4","—","Los W son los primeros que Adif discute; comprobar que cumplen la NAG 9-0-0.0","Media"),
("R10","Coherencia texto–descompuesto","Título, texto, ud y recursos","Sin incoherencias de nocturno/diurno. Errata: el material de la partida de cable TKT está descrito como 'PKP' aunque el código es el correcto","—","Errores que Adif usa para no pagar o que delatan copias","Baja"),
("R11","Medición frente a la regla del propio proyecto","Mediciones + geometría (PK)","FO: 2,40 x recorrido; Moncófar 1,39 (E15)","51–142 k€","Ya en el registro de extras","Media"),
("R12","Obligación de la norma sin partida","Normas citadas, obligación por obligación","Estudio de la malla, refuerzos, VLD, pilotos, RAMS… (E01–E19)","1,49–2,46 M€","Ya en el registro de extras","Alta"),
]
for r in rules: a.append(list(r))
head(a,[6,38,30,60,26,48,22])
a.append([]); a.append(["Cómo se usa el agente en cada proyecto: 1) leer el presupuesto (BC3 o Anejo 4), 2) identificar la edición de la BPA, 3) cruzar cada recurso y cada familia con las ediciones posteriores (base de evolución de la BPA), 4) aplicar R01–R12, 5) volcar cada hallazgo al registro de extras con su € y su vía LCSP."])
b=wb.create_sheet("Recursos 2023-2026")
b.append(["Código","Descripción","Ud","Precio proyecto (BPA 2023)","BPA 2025","BPA 2026","Variación 2023→2026","Clase","Nº partidas que lo usan"])
for k,e in sorted(R.items()):
    p26=e['p26'] if isinstance(e['p26'],(int,float)) else None; p25=e['p25'] if isinstance(e['p25'],(int,float)) else None
    cl='Mano de obra' if k.startswith('MO') else 'Maquinaria' if k.startswith('MQ') else 'Material / auxiliar'
    b.append([k,e['desc'],e['ud'],e['p23'],p25,p26,(p26/e['p23']-1) if p26 and e['p23'] else None,cl,len(e['uses'])])
for r in b.iter_rows(min_row=2):
    r[6].number_format='0.0%'
head(b,[13,55,6,14,11,11,12,18,10]); b.auto_filter.ref=b.dimensions
c=wb.create_sheet("Partidas a precio 2026")
c.append(["Código","Partida","Medición","Precio proyecto","Importe proyecto (€ PEM)","Variación coste a BPA 2025","Variación coste a BPA 2026","Importe a precios 2026","Diferencia (€)"])
for code,q,pr,imp,f25,f26,b_ in IMP:
    i=c.max_row+1
    c.append([code,items[code]['title'][:90],q,pr,imp,(f25-1) if f25 else None,(f26-1) if f26 else None,f"=E{i}*(1+IF(G{i}=\"\",0,G{i}))",f"=H{i}-E{i}"])
n=c.max_row
c.append(["TOTAL","","","",f"=SUM(E2:E{n})","","",f"=SUM(H2:H{n})",f"=SUM(I2:I{n})"])
for r in c.iter_rows(min_row=2):
    for x in (r[4],r[7],r[8]): x.number_format='#,##0'
    for x in (r[5],r[6]): x.number_format='0.0%'
head(c,[13,60,10,11,14,12,12,14,12]); c.auto_filter.ref=f"A1:I{n}"
d=wb.create_sheet("Extras nuevos")
d.append(["Id","Qué","Base BPA","€ PEM (orden)","Vía","Solidez"])
for r in [
("E20","Montaje del DCO en banda de mantenimiento sin coeficiente (CIA010ab 'N/-/-')","CIA010$ tiene BANDA desde 2025 (x1,2/1,4/1,8 en 2026); antes 'suplemento circulación'","104–415 k€","Precio contradictorio si las bandas reales son más cortas que las supuestas; registrar cada noche con su banda real (gestor)","Media-alta"),
("E21","Ciberseguridad del TSAD, servidor de mantenimiento y enlaces (firewall, bastionado)","CAC170 firewall de enclavamiento (6.885,21 €), TFH030$ firewall de telecom (2026)","Por valorar","Obligación de ciberseguridad de Adif + piezas BPA existentes","Media"),
("E22","Toma y carga de datos GIS del as-built en SIGTYE","PBF020$, PBF040$ (2026); PBF010 (41,86 €) sustituye a PBE070","Por valorar","Encaja con el gestor QGIS; se puede cobrar además del BIM","Media"),
("E23","Premantenimiento desde la puesta en servicio hasta la recepción","EPN010$ (energía, 2025); no hay equivalente en CMS (pieza N07)","Por valorar","Precio nuevo","Media"),
("E06*","Malla donde no la hay: ahora con precio de la BPA","CIA050$ módulo de cerramiento antivandálico 1940x2500 mm","125–200 k€ (ya contado)","Precio BPA dentro de un modificado o de un contradictorio","Alta"),
]: d.append(list(r))
head(d,[7,55,55,18,50,12])
wb.save('/mnt/project-files/dco_valencia/DCO_Valencia_contraste_BPA_y_agente_presupuesto.xlsx')
