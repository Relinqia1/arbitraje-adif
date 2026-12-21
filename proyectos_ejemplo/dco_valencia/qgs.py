import os
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import QSize
app=QgsApplication([],False); app.initQgis()
OUT='/tmp/out'; gpkg=OUT+'/dco_valencia_l600.gpkg'
P=QgsProject.instance(); utm=QgsCoordinateReferenceSystem('EPSG:25830'); P.setCrs(utm)
P.setTitle('DCO L600 Alboraya - L\'Ametlla de Mar: facilidad de ejecución por entorno')
root=P.layerTreeRoot()
def vl(name,title,subset=None):
    l=QgsVectorLayer(gpkg+'|layername='+name+('|subset='+subset if subset else ''),title,'ogr'); assert l.isValid(),name
    P.addMapLayer(l,False); return l
def lab(l,expr,size=8,maxscale=None,color='#111',bold=False):
    s=QgsPalLayerSettings(); s.fieldName=expr; s.isExpression=True
    t=QgsTextFormat(); f=QFont('Arial'); f.setBold(bold); t.setFont(f); t.setSize(size); t.setColor(QColor(color))
    b=QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.8); b.setColor(QColor('white')); t.setBuffer(b); s.setFormat(t)
    s.placement=Qgis.LabelPlacement.OrderedPositionsAroundPoint if hasattr(Qgis,'LabelPlacement') else QgsPalLayerSettings.OrderedPositionsAroundPoint
    if maxscale: s.scaleVisibility=True; s.maximumScale=0; s.minimumScale=maxscale
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)
TIP=('<b>[% "paso_superior" %]</b> (PK [% "pk_proyecto" %], ET [% "edificio_tecnico" %])<br>'
 '<b>Facilidad:</b> [% "facilidad" %] - [% "puntuacion" %]/100<br>'
 '<b>Vía sobre el paso:</b> [% "tipo_via_PS" %] [% coalesce(\'(\' || "nombre_via" || \')\',\'\') %]<br>'
 '<b>Entorno:</b> [% "entorno" %] ([% "edif_250m" %] edificios a 250 m)<br>'
 '<b>Camino paralelo a la vía (±200 m):</b> [% "camino_paralelo_m" %] m<br>'
 '<b>Pendiente media 100 m:</b> [% "pendiente_media_pct" %] %, desnivel [% "desnivel_100m" %] m<br>'
 '<b>Tipo PS:</b> [% "tipo" %], armario [% "armario" %], lado [% "lado" %]<br>'
 '<b>Puntos:</b> vía [% "p_via" %]/40, entorno [% "p_entorno" %]/15, acceso [% "p_acceso_via" %]/15, orografía [% "p_orografia" %]/10, tipo [% "p_tipo_PS" %]/10, armario [% "p_armario" %]/5, fuera estación [% "p_estacion" %]/5<br>'
 '<a href="[% "google_maps" %]">Abrir en Google Maps</a>')
COL={'Fácil':'#1a9641','Media':'#f5a300','Difícil':'#d7191c'}
def style_dco(l,size=4.2):
    cats=[QgsRendererCategory(k,QgsMarkerSymbol.createSimple({'name':'circle','color':c,'size':str(size),'outline_color':'#000','outline_width':'0.4'}),k) for k,c in COL.items()]
    l.setRenderer(QgsCategorizedSymbolRenderer('facilidad',cats))
    lab(l,"\"paso_superior\" || ' (' || \"puntuacion\" || ')'",8,250000,'#111',True)
    l.setMapTipTemplate(TIP); l.setDisplayExpression('"paso_superior"')
g0=root.addGroup('0. DCO por facilidad de ejecución')
d=vl('dco_pasos_superiores','Todos los DCO (verde fácil, ámbar media, rojo difícil)'); style_dco(d); g0.addLayer(d)
for k in ['Fácil','Media','Difícil']:
    f=vl('dco_pasos_superiores',f'Solo DCO {k.lower()}es' if k!='Fácil' else 'Solo DCO fáciles',f"\"facilidad\"='{k}'")
    if k=='Media': f.setName('Solo DCO de dificultad media')
    style_dco(f,5); n=g0.addLayer(f); n.setItemVisibilityChecked(False)
gR=root.addGroup('1. Referencia: eje L600 y edificios técnicos')
e=vl('eje_l600','Eje L600 (OSM)'); e.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color':'#222','width':'1.0'}))); gR.addLayer(e)
t=vl('edificios_tecnicos','Edificios técnicos (dependencias)'); t.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name':'square','color':'#3b3bd1','size':'3.5','outline_color':'#fff'})))
lab(t,"\"nombre\" || '  PK ' || format_number(\"pk\",3)",9,None,'#22228a',True); gR.addLayer(t)
gC=root.addGroup('2. Contexto: accesos, orografía')
r=vl('caminos_y_carreteras_1km','Caminos y carreteras (1 km a cada lado)')
rc=[('motorway','Autopista/autovía','#c0392b',1.6,'solid'),('trunk','Nacional/autovía','#e67e22',1.4,'solid'),('primary','Carretera principal','#f1c40f',1.1,'solid'),('secondary','Carretera autonómica','#f7dc6f',0.9,'solid'),('tertiary','Carretera local','#bbbbbb',0.8,'solid'),('unclassified','Camino/vía local','#8d6e63',0.6,'solid'),('track','Camino agrícola','#a1887f',0.5,'dash'),('service','Vía de servicio','#9e9e9e',0.4,'solid'),('residential','Calle','#cfcfcf',0.4,'solid')]
cats=[QgsRendererCategory(k,QgsLineSymbol.createSimple({'color':c,'width':str(w),'line_style':s}),lbl) for k,lbl,c,w,s in rc]
cats.append(QgsRendererCategory(None,QgsLineSymbol.createSimple({'color':'#dddddd','width':'0.3'}),'Otras'))
r.setRenderer(QgsCategorizedSymbolRenderer('clase',cats)); gC.addLayer(r)
def rast(fn,title,vis=True):
    l=QgsRasterLayer(os.path.join(OUT,fn),title); assert l.isValid(); P.addMapLayer(l,False); n=gC.addLayer(l); n.setItemVisibilityChecked(vis); return l
p=rast('pendiente_pct_corredor.tif','Pendiente del terreno (%)',False)
sh=QgsColorRampShader(); sh.setColorRampType(QgsColorRampShader.Interpolated)
sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(0,QColor('#ffffcc'),'0 %'),QgsColorRampShader.ColorRampItem(6,QColor('#a1dab4'),'6 %'),QgsColorRampShader.ColorRampItem(12,QColor('#fdae61'),'12 %'),QgsColorRampShader.ColorRampItem(30,QColor('#d7191c'),'30 % o más')])
rs=QgsRasterShader(); rs.setRasterShaderFunction(sh); ren=QgsSingleBandPseudoColorRenderer(p.dataProvider(),1,rs); ren.setOpacity(0.6); p.setRenderer(ren)
h=rast('sombreado_corredor.tif','Relieve sombreado (MDT Copernicus 30 m)',False); h.renderer().setOpacity(0.45) if h.renderer() else None
m=rast('mdt_corredor_25m.tif','Altitud MDT (m)',False)
gB=root.addGroup('Cartografía base')
def rl(uri,title,vis=True):
    l=QgsRasterLayer(uri,title,'wms'); P.addMapLayer(l,False); n=gB.addLayer(l); n.setItemVisibilityChecked(vis)
rl('contextualWMSLegend=0&crs=EPSG:25830&dpiMode=7&featureCount=10&format=image/jpeg&layers=OI.OrthoimageCoverage&styles&url=https://www.ign.es/wms-inspire/pnoa-ma','Ortofoto PNOA (IGN)')
rl('type=xyz&url=https://tile.openstreetmap.org/%7Bz%7D/%7Bx%7D/%7By%7D.png&zmax=19&zmin=0','OpenStreetMap',False)
rl('contextualWMSLegend=0&crs=EPSG:25830&dpiMode=7&featureCount=10&format=image/png&layers=IGNBaseTodo&styles&url=https://www.ign.es/wms-inspire/ign-base','Mapa base IGN',False)
ext=e.extent(); ext.grow(4000)
P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext,utm))
P.setFilePathStorage(Qgis.FilePathType.Relative)
print(P.write(os.path.join(OUT,'DCO_Valencia_L600_facilidad.qgz')))
ms=QgsMapSettings(); ms.setLayers([d,t,e,r,h]); ms.setDestinationCrs(utm); ms.setOutputSize(QSize(1100,1500)); ms.setExtent(ext); ms.setBackgroundColor(QColor('white'))
j=QgsMapRendererSequentialJob(ms); j.start(); j.waitForFinished(); j.renderedImage().save('/tmp/build/prev.png')
