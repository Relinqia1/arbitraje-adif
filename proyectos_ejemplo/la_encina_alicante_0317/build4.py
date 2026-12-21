import os,math,collections
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import QSize
app=QgsApplication([],False); app.initQgis()
OUT='/home/user/out'; gpkg=os.path.join(OUT,'capitulos_0317_la_encina_alicante.gpkg')
P=QgsProject.instance(); utm=QgsCoordinateReferenceSystem('EPSG:25830'); P.setCrs(utm); P.setTitle('325 27507 0317 La Encina-Alicante: alcance por capítulos')
root=P.layerTreeRoot()
def vl(name,title):
    l=QgsVectorLayer(gpkg+'|layername='+name,title,'ogr'); assert l.isValid(),name; P.addMapLayer(l,False); return l
def lab(l,expr,size=8,maxscale=None,color='#111',bold=False,placement=None):
    s=QgsPalLayerSettings(); s.fieldName=expr; s.isExpression=True
    t=QgsTextFormat(); f=QFont('Arial'); f.setBold(bold); t.setFont(f); t.setSize(size); t.setColor(QColor(color))
    b=QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.8); b.setColor(QColor('white')); t.setBuffer(b); s.setFormat(t)
    if placement is not None: s.placement=placement
    if maxscale: s.scaleVisibility=True; s.maximumScale=0; s.minimumScale=maxscale
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)
COLS=['#1f77b4','#d62728','#9467bd','#17becf','#8c564b','#7f7f7f','#ff7f0e','#2ca02c','#bcbd22','#e377c2','#393b79','#637939','#843c39','#7b4173']
gH=root.addGroup('0. Hallazgos (revisar)')
gC=root.addGroup('1. Capítulos: piezas por estación (tamaño = importe)')
gL=root.addGroup('2. Elementos lineales (cables, canaletas, energía)')
gS=root.addGroup('3. Señales situadas por PK')
gR=root.addGroup('4. Referencia: eje L330, PK, túneles, estaciones')
gD=root.addGroup('5. Detalle de partidas (tabla completa)')
gB=root.addGroup('Cartografía base')
# Hallazgos
hl=vl('hallazgos_lineales','Hallazgos en tramos')
cats=[]
for g,c,w in [('ALTA','#e0001b',5),('MEDIA','#ff8c00',4)]:
    s=QgsLineSymbol.createSimple({'color':c,'width':str(w*0.6),'line_style':'solid','capstyle':'round'}); s.setOpacity(0.75)
    cats.append(QgsRendererCategory(g,s,g))
hl.setRenderer(QgsCategorizedSymbolRenderer('gravedad',cats)); lab(hl,"\"id\" || ' ' || \"titulo\"",9,None,'#a00000',True)
hp=vl('hallazgos_puntuales','Hallazgos puntuales')
cats=[]
for g,c in [('MEDIA','#ff8c00'),('BAJA','#f2c200'),('INFO','#3a7bd5')]:
    cats.append(QgsRendererCategory(g,QgsMarkerSymbol.createSimple({'name':'triangle','color':c,'size':'6','outline_color':'#000','outline_width':'0.4'}),g))
hp.setRenderer(QgsCategorizedSymbolRenderer('gravedad',cats)); lab(hp,"\"id\" || ' ' || \"titulo\"",9,None,'#7a3b00',True)
for l in (hl,hp):
    l.setMapTipTemplate('<b>[% "id" %] [% "titulo" %]</b><br><b>Qué pasa:</b> [% "que_pasa" %]<br><b>Norma:</b> [% "norma" %]<br><b>Consecuencia:</b> [% "consecuencia" %]')
    gH.addLayer(l)
# Capitulos
import sqlite3
con=sqlite3.connect(gpkg); caps=[r[0] for r in con.execute("select table_name from gpkg_contents where table_name like 'cap_%'")]; con.close()
caps.sort()
con=sqlite3.connect(gpkg)
maxi=max(con.execute(f'select max(importe) from "{c}"').fetchone()[0] for c in caps)
CT={c:con.execute(f'select sum(importe), max(cap_titulo) from "{c}"').fetchone() for c in caps}
con.close()
for i,c in enumerate(caps):
    tot,tit=CT[c]; tit=tit.capitalize()
    l=vl(c,f"{c[4:]} {tit} ({tot/1e6:,.2f} M€)".replace(',','X').replace('.',',').replace('X','.'))
    sym=QgsMarkerSymbol.createSimple({'name':'square','color':COLS[i%14],'outline_color':'#222','outline_width':'0.3'})
    sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertySize,QgsProperty.fromExpression(f'2 + 7*sqrt("importe"/{maxi})'))
    l.setRenderer(QgsSingleSymbolRenderer(sym))
    lab(l,"\"capitulo\" || ': ' || format_number(\"importe\"/1000,0) || ' k€'",7,60000,COLS[i%14])
    l.setMapTipTemplate('<b>Cap. [% "capitulo" %] [% "cap_titulo" %]</b><br>[% "ubicacion" %]: [% format_number("importe",2) %] € ([% "pct_capitulo" %]% del capítulo), [% "n_partidas" %] partidas<pre style="font-size:9px">[% "partidas" %]</pre>')
    n=gC.addLayer(l)
# lineales
ll=vl('tramos_lineales','Tramos lineales por capítulo')
con=sqlite3.connect(gpkg); capsL=sorted(r[0] for r in con.execute('select distinct capitulo from tramos_lineales')); con.close()
cats=[]
for j,c in enumerate(capsL):
    i=caps.index('cap_'+c) if 'cap_'+c in caps else j
    s=QgsLineSymbol.createSimple({'color':COLS[i%14],'width':'1.1','offset':str((j-len(capsL)/2)*1.6),'offset_unit':'MM'})
    cats.append(QgsRendererCategory(c,s,'Cap. '+c))
ll.setRenderer(QgsCategorizedSymbolRenderer('capitulo',cats))
ll.setMapTipTemplate('<b>[% "codigo" %]</b> [% "resumen" %]<br>[% "descripcion_linea" %]<br>PK [% "pk_ini" %] a [% "pk_fin" %] ([% "long_eje_m" %] m de eje). Medido: [% "cantidad_medida" %] [% "unidad" %]. Ratio medida/eje: [% "ratio_medida_eje" %]. Ignífugo: [% "ignifugo" %]')
gL.addLayer(ll)
li=vl('tramos_lineales','Cables NO ignífugos (resalte)'); li.setSubsetString("\"ignifugo\"='NO'")
li.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color':'#000000','width':'0.5','line_style':'dash'})))
li.setMapTipTemplate(ll.mapTipTemplate()); n=gL.addLayer(li); n.setItemVisibilityChecked(False)
# senales
sl=vl('senales','Señales (nº de señal = PK)')
rules=QgsRuleBasedRenderer(QgsMarkerSymbol.createSimple({'name':'circle'}))
r0=rules.rootRule()
for lbl,expr,col,shape in [('Con aviso de medición/PK',"\"aviso\" <> ''",'#e0001b','diamond'),('Trayecto (por PK)',"\"aviso\" = '' and \"pk\" is not null and \"ubicacion\" like 'Por PK%'",'#0050c8','circle'),('Estación (posición ilustrativa)',"ELSE",'#666666','circle')]:
    r=QgsRuleBasedRenderer.Rule(QgsMarkerSymbol.createSimple({'name':shape,'color':col,'size':'2.6','outline_color':'#fff','outline_width':'0.3'}),0,0,None if expr=='ELSE' else expr,lbl)
    if expr=='ELSE': r.setIsElse(True)
    r0.appendChild(r)
sl.setRenderer(rules); lab(sl,'"nombre"',7,25000,'#003080')
sl.setMapTipTemplate('<b>Señal [% "nombre" %]</b> ([% "estacion" %])<br>[% "tipo" %] ([% "codigo" %])<br>PK: [% "pk" %]<br>[% "ubicacion" %]<br><b>[% "aviso" %]</b>')
gS.addLayer(sl)
# referencia
e=vl('eje_via_330','Eje L330 (OSM calibrado a PK)'); e.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color':'#222222','width':'0.7'}))); gR.addLayer(e)
k=vl('pk_eje','PK cada km'); k.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name':'line','color':'#222','size':'3','angle':'90','outline_width':'0.4'}))); lab(k,'"pk"',7,120000,'#333'); gR.addLayer(k)
t=vl('tuneles','Túneles'); t.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color':'#5b3a1a','width':'3.5'}))); lab(t,"\"nombre\" || ' (' || \"longitud_m\" || ' m) - Tabla 4 Anejo 10: ' || \"en_tabla4_anejo10\"",9,None,'#5b3a1a',True); gR.addLayer(t)
s=vl('estaciones','Estaciones'); s.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name':'square','color':'#000','size':'3','outline_color':'#fff'}))); lab(s,"\"nombre\" || '  PK ' || format_number(\"pk_calibrado\",3)",9,None,'#000',True); gR.addLayer(s)
d=vl('detalle_partidas','Detalle partidas × ubicación'); d.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name':'circle','color':'#999','size':'1'}))); n=gD.addLayer(d); n.setItemVisibilityChecked(False)
def rl(uri,title,prov,vis=True):
    l=QgsRasterLayer(uri,title,prov); P.addMapLayer(l,False); n=gB.addLayer(l); n.setItemVisibilityChecked(vis)
rl('type=xyz&url=https://tile.openstreetmap.org/%7Bz%7D/%7Bx%7D/%7By%7D.png&zmax=19&zmin=0','OpenStreetMap','wms',False)
rl('contextualWMSLegend=0&crs=EPSG:25830&dpiMode=7&featureCount=10&format=image/jpeg&layers=OI.OrthoimageCoverage&styles&url=https://www.ign.es/wms-inspire/pnoa-ma','Ortofoto PNOA (IGN)','wms')
ext=QgsCoordinateTransform(QgsCoordinateReferenceSystem('EPSG:4326'),utm,P).transformBoundingBox(QgsRectangle(-0.99,38.33,-0.47,38.79))
P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext,utm))
P.setFilePathStorage(Qgis.FilePathType.Relative)
print(P.write(os.path.join(OUT,'La_Encina_Alicante_capitulos_0317.qgz')))
ms=QgsMapSettings(); lay=[hp,hl,sl]+[P.mapLayersByName(n.name())[0] for n in gC.findLayers()]+[ll,t,s,e]
ms.setLayers(lay); ms.setDestinationCrs(utm); ms.setOutputSize(QSize(1300,1500)); ms.setExtent(ext); ms.setBackgroundColor(QColor('white'))
j=QgsMapRendererSequentialJob(ms); j.start(); j.waitForFinished(); j.renderedImage().save('/home/user/build/prev_full.png')
