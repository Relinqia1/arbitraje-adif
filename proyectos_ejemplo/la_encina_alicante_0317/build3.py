import sys,os,math,json
sys.argv=[sys.argv[0],'/home/user/out','/home/user/p317/partidas_loc.json']
exec(open('/home/user/build/build2.py').read().split('# ---------- write per-chapter')[0].replace('if os.path.exists(gpkg): os.remove(gpkg)','pass'))  # reuse geometry helpers (no writes)
from qgis.core import *
gpkg=os.path.join(OUT,'capitulos_0317_la_encina_alicante.gpkg')
def writer2(name,fields,gt):
    fl=QgsFields()
    for n,t in fields: fl.append(QgsField(n,t))
    o=QgsVectorFileWriter.SaveVectorOptions(); o.driverName='GPKG'; o.layerName=name; o.actionOnExistingFile=QgsVectorFileWriter.CreateOrOverwriteLayer
    return QgsVectorFileWriter.create(gpkg,fl,gt,utm,QgsCoordinateTransformContext(),o),fl
H=[
('H1','ALTA','Ignífugo','Túnel de Elda: cable NO ignífugo en percha',412.716,413.201,
 'CEA060facbb (7x4x1,4 CCPSSP-FCA, 2.156 m, 40.101,60 €) y CEA060fadbb (10x4x1,4 CCPSSP-FCA, 250 m, 5.575,00 €) se miden "en percha" dentro del túnel junto a los CCTSST (B2ca-s1a-a1).',
 'PPTP I.2.12.2: todos los cables en túneles con cubierta mínima B2ca,s1a,a1. El Anejo 10 (Tabla 5) declara CUMPLE.',
 'Sustituir por CCTSST equivalentes: precio contradictorio. El importe en juego es de 45.676,60 € (valorado al precio del proyecto).'),
('H2','ALTA','Alcance/ETI','Túnel de Alicante (1.370 m) fuera del inventario ETI',452.587,453.957,
 'El Anejo 10, Tabla 4, solo recoge el túnel de Elda (485 m). Pero el presupuesto mide 1.370 perchas de 6 fichas (OEC090aaba) en el túnel de Alicante, y ese túnel no tiene ningún cable medido "en percha".',
 'ETI SRT (Reg. 1303/2014): un túnel de más de 1 km tiene requisitos adicionales. PPTP I.2.12.2 exige B2ca en todo cable de túnel.',
 'Pedir que se incluya en la Tabla 4 y que se definan los cables que van por la percha (ignífugos). Posible partida nueva.'),
('H3','ALTA','Ignífugo','Energía 3/3 kV FCA atravesando el túnel de Alicante',452.587,453.200,
 'COC090bbcbb (Al 2x70 FCA) se mide de Monforte (PK 432+068) a la S/E Alicante (PK 453+200): unos 613 m quedan dentro del túnel. En Elda sí se cambia a B2ca (COC090badbb) para el tramo en túnel.',
 'PPTP I.2.12.2 (B2ca en túneles). Además, la S/E Alicante en el PK 453+200 caería dentro del túnel, lo que no es coherente.',
 'Tramo en túnel con cable B2ca (precio de COC090badbb) y revisar el PK de la S/E.'),
('H4','MEDIA','Ignífugo / medición','FO 96 PKP en túnel de Alicante y 1,2 km sin medir hasta el Parque FO',446.720,454.200,
 'TCJ010bedaa (96 FO PKP) se mide de CC Sant Vicent a "Parque FO Alicante (P.K. 453+000)". La memoria y la canaleta sitúan el Parque FO en el PK 454+200. En Elda se usa 96 FO TKT dentro del túnel (TCJ010beaaa).',
 'Anejo 10: la FO en túnel debe ser TKT o ir bajo monotubo clase B.',
 'Unos 1.200 m de FO sin medir más el tramo en túnel con cubierta TKT: medición y precio a revisar.'),
]
w,fl=writer2('hallazgos_lineales',[('id',S),('gravedad',S),('tema',S),('titulo',S),('pk_ini',D),('pk_fin',D),('que_pasa',S),('norma',S),('consecuencia',S)],QgsWkbTypes.LineString)
for h in H:
    f=QgsFeature(fl); f.setGeometry(lng(seg(pk2ch(h[4]),pk2ch(h[5])))); f.setAttributes([h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7],h[8]]); w.addFeature(f)
del w
HP=[('H5','BAJA','Medición señales','Señal "3086" en Villena: PK incoherente',LOC['VILLENA'][1],'CCA040ababb: en Villena aparece la señal 3086 (PK 308,6), a 87 km de la estación (PK 396,1). Probablemente es una errata (¿3986?).','Esquema de señalización','Comprobar con el plano: puede cambiar la posición o el tipo de señal.'),
('H6','MEDIA','Medición señales','Agost: 2 señales nombradas y 1 medida',at(pk2ch(439.15)),'CCA040ababb (señal alta 3 focos LED, 7.215,81 €/ud): la línea "4391, 4392" mide 1 ud.','Medición','Si son 2 señales, falta 1 ud: 7.215,81 € más sus partidas asociadas (ASFA, basamento, cable).'),
('H7','BAJA','Medición señales','La Encina: 5 señales bajas nombradas y 7 medidas',LOC['LA_ENCINA'][1],'CCA080bbb: la línea "S2/5, S2/7-21, S2/3, R1, R3" mide 7 ud. "S2/7-21" puede ser un rango.','Medición','Comprobarlo con el esquema de La Encina.'),
('H8','INFO','Ubicación','E\'2 de Sant Vicent en el PK 451+500',at(pk2ch(451.5)),'El PK 451+500 que Gemini asignó a la estación es la señal E\'2, unos 4,8 km después de la estación (PK 446+720). No es un error del proyecto.','—','Corregido en este mapa.')]
w,fl=writer2('hallazgos_puntuales',[('id',S),('gravedad',S),('tema',S),('titulo',S),('que_pasa',S),('norma',S),('consecuencia',S)],QgsWkbTypes.Point)
for h in HP:
    f=QgsFeature(fl); f.setGeometry(ptg(h[4])); f.setAttributes([h[0],h[1],h[2],h[3],h[5],h[6],h[7]]); w.addFeature(f)
del w
print('hallazgos ok')
