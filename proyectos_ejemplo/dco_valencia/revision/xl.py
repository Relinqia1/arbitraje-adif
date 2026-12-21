import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
M=json.load(open('matrix.json')); items=json.load(open('items.json'))
info={l.split()[0]:l.split() for l in open('/tmp/dco/ps.txt')}
H=[
("H1","Presupuesto/diferencias","CII120 Jornada de corte de carreteras","El texto y el pliego dicen 'corte de carreteras durante una jornada', pero el descompuesto (Anejo 4) solo paga 17,66 h de titulado superior y 17,63 h de titulado medio. No hay señalización, balizamiento, señalistas, vehículos ni tasas o permisos del titular de la vía. Además se mide 1 jornada por paso, cuando el montaje del DCO (CIA010ab) tiene 35,7 h de equipo nocturno (varias noches), y 41 pasos sobre caminos no tienen ningún corte.","56 ud × 1.002,10 € = 56.117,60 € medidos; el déficit depende del precio contradictorio (pendiente de BPA de señalización de obra)","Alta","Pliego art. 02.02.02.01; Anejo 4 CII120; CIA010ab (35,7 h nocturno); mediciones 02.02.02"),
("H2","Alcance","Formación por paso superior","La Memoria (2.4.2.5) y el Pliego dicen 'una unidad de Formación para cada Paso Superior', pero el presupuesto no tiene ninguna partida de formación. Adif dirá que está dentro de CMD020a (Documentación, 930,17 €/PS, cuyo texto incluye 'cursillos técnicos'), pero ese precio solo tiene 33,4 h de técnicos por paso para documentación y formación juntas.","95 ud × precio BPA de formación (pendiente)","Media-baja","Memoria 2.4.2.5; Pliego 2.4.5; CMD020a"),
("H3","Normativa","ET 03.365.405.4 Detector de caída de objetos","El proyecto (abril 2025) está hecho con la 2ª edición. Adif publicó la 3ª edición en junio de 2025 y derogó la 2ª. Si en obra se exige la 3ª, cualquier cambio de requisitos es un cambio de alcance. Hay que leer la 3ª edición para valorarlo.","Pendiente de leer la ET 3ª ed.","Media (depende del contenido)","Memoria 1.1.2; actualización normativa Adif jun-2025"),
("H4","Normativa","Normas citadas con edición antigua o derogada","NRS 03.432.310 (tendido subterráneo de cables) figura como derogada en la normativa de Adif; NAP 2-0-0.4 se cita en 2ª ed.+M1 y ET 03.305.001.4 en 1ª ed.+M1, y hay ediciones posteriores en la carpeta de normativa. Falta comprobar las fechas para saber si ya estaban en vigor en abril de 2025.","Sin valorar","Baja-media","Memoria 1.1.2; catálogo de normas de la base"),
("H5","Normativa/seguridad","AsBo con un cambio declarado no significativo","El formato F6 (26-abr-2024) declara el cambio 'repercute en la seguridad y no es significativo' (Reg. 402/2013), así que no hace falta AsBo. Aun así, el presupuesto mete CMA020aaaa 'Evaluación independiente de informe AsBo' (91 h, 2.650,04 €) y el pliego dice que 'el AsBo incluye el cierre del expediente tras la puesta en servicio'. O sobra la partida, o, si Adif pide AsBo de verdad, 91 h no llegan.","2.650,04 € (o déficit si se exige un AsBo completo)","Media","F6 Declaración de significatividad; CMA020aaaa; Pliego"),
("H6","Presupuesto/diferencias","CIAW000006 doble paso con trámex: el Cuadro de Precios 2 no cuadra","El CP2 descompone la partida con DOS líneas de 'Panel metálico pivotante' (29.686,36 € cada una) y la suma de sus líneas da 77.652,53 €, pero el total es 47.966,17 €. El Anejo 4 solo tiene 22 paneles. Los planos (24 y 26 paneles por pareja) cuadran con lo medido, así que no faltan paneles: es una contradicción entre documentos contractuales.","Sin efecto económico directo; útil como argumento","Baja","CP2 partida 0021; Anejo 4 02.02.01.12; planos 05.03 hojas 14-15 y 64-65"),
("H7","Alcance (a favor de Adif)","CIA060a Integración en servidor: 97 en lugar de 95","Todas las partidas por DCO se miden 95 veces (armario, pruebas, documentación, ingeniería). La integración se mide 97, porque cuenta los pasos PS-027,53 y PS-136,25, que comparten DCO con su pareja.","2 × 2.220,27 = 4.440,54 € de más (Adif puede descontarlo)","Alta","Mediciones 02.02.01"),
("H8","Alcance/riesgo","Energía en los edificios técnicos sin estudiar","La Memoria da por hecho que hay potencia suficiente en las 18 dependencias para el armario evaluador (64.622,53 €/ud) y no prevé ninguna actuación de energía.","Riesgo de partida nueva","Baja (riesgo)","Memoria 2.4.2.5"),
("H9","Alcance/riesgo","Trabajos sobre el paso, de noche y junto a catenaria a 3 kV","El montaje del DCO es nocturno (35,7 h por paso), pero no se indica la banda de mantenimiento ni el corte de tensión. El Anejo 19 solo valora pilotos y encargados, sin hablar de pasos superiores ni de bandas.","Riesgo de rendimiento (más noches)","Media (riesgo)","Anejo 4 CIA010ab; Anejo 19"),
]
wb=Workbook(); ws=wb.active; ws.title='Hallazgos'
hdr=['Id','Agente','Partida / tema','Qué pasa','Importe','Solidez','Evidencia']
ws.append(hdr)
for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F3864')
for h in H: ws.append(list(h))
for col,w in zip('ABCDEFG',[5,20,32,90,30,14,40]): ws.column_dimensions[col].width=w
for r in ws.iter_rows(min_row=2):
    for c in r: c.alignment=Alignment(wrap_text=True,vertical='top')
# checklist
ck=wb.create_sheet('Check debe existir')
rows=[('Elemento','¿Está?','Dónde / comentario'),
('Análisis de significatividad (Reg. 402/2013, CSM-RA)','Sí','Formatos EPS F5, F6 y Acta 1: no significativo (abr-2024)'),
('AsBo','Partida sí (CMA020aaaa); no exigible al ser no significativo','Incoherencia H5'),
('ISA (evaluación independiente de seguridad CENELEC)','Sí','CMA010daaa, 546 h, 15.900,36 €'),
('NoBo / DVI (interoperabilidad)','Sí, para el diseño','DVI v2 de CERTIFER (26-mar-2025), solo subsistema Infraestructura. La verificación final en obra no está en el presupuesto del contratista (suele ir aparte; confirmar en el PCAP).'),
('DeBo (normas nacionales)','No aparece','Ni partida ni referencia. Confirmar si Adif lo contrata aparte.'),
('Informe de interoperabilidad / AESF','Sí','Documento informativo AESF 110 y 6.1; puesta en conocimiento a Agencia y Ministerio'),
('Pruebas y puesta en servicio por DCO','Sí','PBD130acb, 95 ud'),
('Formación del personal de mantenimiento','No (solo dentro de la documentación)','H2'),
('Documentación por DCO','Sí','CMD020a, 95 ud'),
('Repuestos / mantenimiento / garantía','No aparece','Revisar si la ET 3ª ed. o el PCAP los exigen'),
('Permisos y cortes de los titulares de carretera (AP-7, N-340, CV)','Solo como horas de técnico','H1'),
('Corte de tensión / banda de mantenimiento','No definido','H9'),
('Estudio de energía en las ET','No','H8'),
('Estudio de Seguridad y Salud','Sí','Anejo 8 + informe ESS rev05'),
('Gestión de residuos','Sí','Cap. 08'),
('BIM','Sí','PNAW000007-9'),
('Integración con el telemando (TSAD)','Sí','CLD010g, CIIW000001'),
('Repercusión en la señalización (ENCE)','Fuera de alcance','La Memoria lo excluye; el interfaz CIAW000003 está medido en 18 ud. Riesgo de interfaz.'),
]
for r in rows: ck.append(list(r))
for c in ck[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F3864')
ck.column_dimensions['A'].width=55; ck.column_dimensions['B'].width=38; ck.column_dimensions['C'].width=90
for r in ck.iter_rows(min_row=2):
    for c in r: c.alignment=Alignment(wrap_text=True,vertical='top')
# matriz
mx=wb.create_sheet('Matriz partidas x paso')
codes=[it['code'] for it in items if any(l[0].startswith('PS-') for l in it['lines'])]
mx.append(['Paso','Tipo','Armario','ET']+codes)
for c in mx[1]: c.font=Font(bold=True)
for p,t in info.items(): mx.append([p,t[-2],t[-1],' '.join(t[2:-3])]+[M[p].get(c) for c in codes])
mx.freeze_panes='E2'
wb.save('/mnt/project-files/dco_valencia/DCO_Valencia_revision_por_agentes.xlsx')
