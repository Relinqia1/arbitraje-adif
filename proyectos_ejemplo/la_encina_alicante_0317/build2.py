import sys,json,os,math,re,collections,unicodedata
from qgis.core import *
from qgis.PyQt.QtCore import QVariant,QSize
from qgis.PyQt.QtGui import QColor,QFont
OUT=sys.argv[1]; R=json.load(open(sys.argv[2]))
app=QgsApplication([],False); app.initQgis()
# ---------- track & PK
P=[tuple(map(float,p.split())) for p in open('/home/user/build/track.txt').read().strip().split(',')]
def dm(a,b):
    k=math.cos(math.radians(a[1])); return math.hypot((b[0]-a[0])*111320*k,(b[1]-a[1])*110540)
CH=[0]
for i in range(1,len(P)): CH.append(CH[-1]+dm(P[i-1],P[i]))
def proj(q):
    best=(1e9,0)
    for i in range(1,len(P)):
        a,b=P[i-1],P[i];k=math.cos(math.radians(a[1]))
        ax,ay=(b[0]-a[0])*111320*k,(b[1]-a[1])*110540; px,py=(q[0]-a[0])*111320*k,(q[1]-a[1])*110540
        L2=ax*ax+ay*ay; t=max(0,min(1,(px*ax+py*ay)/L2)) if L2 else 0
        dd=math.hypot(px-t*ax,py-t*ay)
        if dd<best[0]: best=(dd,CH[i-1]+t*math.sqrt(L2))
    return best[1]
ANC=[((-0.95385,38.76545),376.382),((-0.95956,38.71627),383.100),((-0.86795,38.63227),396.114),((-0.79876,38.49705),412.716),((-0.79856,38.49267),413.201),((-0.80107,38.48493),414.145),((-0.69512,38.40637),432.068),((-0.53473,38.39776),446.720),((-0.51841,38.35089),452.587),((-0.50360,38.34688),453.957)]
ANC=[(pk,proj(q)) for q,pk in ANC]
def pk2ch(pk):
    if pk<=ANC[0][0]: return ANC[0][1]+(pk-ANC[0][0])*1000
    for (p0,c0),(p1,c1) in zip(ANC,ANC[1:]):
        if pk<=p1: return c0+(pk-p0)/(p1-p0)*(c1-c0)
    return ANC[-1][1]+(pk-ANC[-1][0])*1000
def ch2pk(c):
    for (p0,c0),(p1,c1) in zip(ANC,ANC[1:]):
        if c<=c1: return p0+(c-c0)/(c1-c0)*(p1-p0)
    return ANC[-1][0]+(c-ANC[-1][1])/1000
def at(c):
    c=max(0,min(CH[-1],c))
    for i in range(1,len(P)):
        if CH[i]>=c:
            t=(c-CH[i-1])/((CH[i]-CH[i-1]) or 1); a,b=P[i-1],P[i]; return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
    return P[-1]
def seg(c0,c1):
    c0,c1=sorted((max(0,c0),min(CH[-1],c1)))
    pts=[at(c0)]+[P[i] for i in range(len(P)) if c0<CH[i]<c1]+[at(c1)]
    return pts
# ---------- locations
LOC={'LA_ENCINA':('La Encina',(-0.95385,38.76545)),'BIF':('Bif. La Encina',(-0.92647,38.75918)),'CAUDETE':('Caudete',(-0.95956,38.71627)),
 'VILLENA':('Villena',(-0.86795,38.63227)),'SUB_VILLENA':('Subestación Villena (aprox.)',None),'SAX':('Sax',(-0.81419,38.54472)),
 'TUN_ELDA':('Túnel de Elda',None),'ELDA':('Elda-Petrer',(-0.80107,38.48493)),'SUB_ELDA':('Subestación Elda (aprox.)',None),
 'MONOVAR':('Monóvar',(-0.81644,38.44127)),'NOVELDA':('Novelda-Aspe',(-0.77755,38.40726)),'PUENTE_VINALOPO':('Puentes Vinalopó (aprox.)',None),
 'MONFORTE':('Monforte del Cid',(-0.69512,38.40637)),'SUB_MONFORTE':('Subestación Monforte (aprox.)',None),'AGOST':('Agost (P.I.)',(-0.61469,38.40728)),
 'SANT_VICENT':('Sant Vicent del Raspeig',(-0.53473,38.39776)),'TUN_ALICANTE':('Túnel de Alicante',None),'TRAMO':('Todo el tramo',None),'GLOBAL':('Sin ubicación (global)',(-0.70,38.62))}
LOC['TUN_ELDA']=(LOC['TUN_ELDA'][0],at(pk2ch(412.96)))
LOC['TUN_ALICANTE']=(LOC['TUN_ALICANTE'][0],at(pk2ch(453.27)))
LOC['SUB_VILLENA']=(LOC['SUB_VILLENA'][0],at(pk2ch(397.2)))
LOC['SUB_ELDA']=(LOC['SUB_ELDA'][0],at(pk2ch(415.2)))
LOC['SUB_MONFORTE']=(LOC['SUB_MONFORTE'][0],at(pk2ch(433.1)))
LOC['PUENTE_VINALOPO']=(LOC['PUENTE_VINALOPO'][0],at(pk2ch(420.0)))
LOC['TRAMO']=(LOC['TRAMO'][0],at(pk2ch(420.0)))
STPK={k:ch2pk(proj(v[1])) for k,v in LOC.items() if v[1]}
# ---------- CRS
wgs=QgsCoordinateReferenceSystem('EPSG:4326'); utm=QgsCoordinateReferenceSystem('EPSG:25830')
TR=QgsCoordinateTransform(wgs,utm,QgsProject.instance())
def U(xy):
    p=TR.transform(QgsPointXY(*xy)); return (p.x(),p.y())
gpkg=os.path.join(OUT,'capitulos_0317_la_encina_alicante.gpkg')
if os.path.exists(gpkg): os.remove(gpkg)
def writer(name,fields,gt):
    fl=QgsFields()
    for n,t in fields: fl.append(QgsField(n,t))
    o=QgsVectorFileWriter.SaveVectorOptions(); o.driverName='GPKG'; o.layerName=name
    o.actionOnExistingFile=QgsVectorFileWriter.CreateOrOverwriteLayer if os.path.exists(gpkg) else QgsVectorFileWriter.CreateOrOverwriteFile
    return QgsVectorFileWriter.create(gpkg,fl,gt,utm,QgsCoordinateTransformContext(),o),fl
S,D,I=QVariant.String,QVariant.Double,QVariant.Int
def ptg(xy): return QgsGeometry.fromPointXY(QgsPointXY(*U(xy)))
def lng(pts): return QgsGeometry.fromPolylineXY([QgsPointXY(*U(p)) for p in pts])
# ---------- chapters
CAPS=collections.OrderedDict()
for r in R: CAPS.setdefault(r['cap'],r['cap_t'])
COLS=['#1f77b4','#d62728','#9467bd','#17becf','#8c564b','#7f7f7f','#ff7f0e','#2ca02c','#bcbd22','#e377c2','#393b79','#637939','#843c39','#7b4173']
CAPCOL={c:COLS[i%len(COLS)] for i,c in enumerate(CAPS)}
def ring(loc,ci):
    x,y=U(LOC[loc][1]); ang=2*math.pi*ci/len(CAPS); r=260
    return (x+r*math.cos(ang),y+r*math.sin(ang))
# linear detection
PKRE=re.compile(r'P\.?K\.?\s*(\d{3})\+(\d{3})')
def norm(s): return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
STN=[('BIF',r'bif\.? ?la encina'),('LA_ENCINA',r'(?<!bif\. )(?<!bif )la encina|\bencina'),('CAUDETE','caudete'),('VILLENA','villena'),('SAX','sax'),('NOVELDA','novelda'),('ELDA',r'\belda'),('MONFORTE','monforte'),('AGOST','agost'),('SANT_VICENT',r's[ae]n[t]? vi[n]?cen')]
def lin_of(com):
    pks=[int(a)+int(b)/1000 for a,b in PKRE.findall(com)]
    if len(pks)>=2: return pks[0],pks[-1],'PK del texto'
    c=norm(com)
    if len(pks)==1 and (' a ' in c or ' - ' in c):
        for k,p in STN:
            m=re.search(p,c)
            if m and k in STPK and m.start()<c.find('p.k'): return STPK[k],pks[0],'Estación + PK del texto'
    if ' a ' in c or ' - ' in c:
        if 'viejo' in c or 'nuevo' in c: return None
        found=[]
        for k,p in STN:
            m=re.search(p,c)
            if m: found.append((m.start(),k))
        found=sorted(found)
        if len(found)>=2 and found[0][1]!=found[-1][1] and found[0][1] in STPK and found[-1][1] in STPK:
            return STPK[found[0][1]],STPK[found[-1][1]],'Entre estaciones'
    return None
def lqty(l):
    v=None
    for k in ('n','l','a','h'):
        x=l[k].strip()
        if x:
            try: f=float(x)
            except: continue
            v=f if v is None else v*f
    return v or 0.0
# ---------- write per-chapter aggregated layers + detail + linear
agg=collections.defaultdict(lambda: collections.defaultdict(list))
for r in R:
    for loc,q in r['reparto'].items(): agg[r['cap']][loc].append((r,q))
DET_FIELDS=([('capitulo',S),('cap_titulo',S),('subcap',S),('codigo',S),('unidad',S),('resumen',S),('ubicacion',S),('cantidad',D),('precio',D),('importe',D),('lineas_medicion',S),('texto',S)])
det_f=QgsFields()
for n,t in DET_FIELDS: det_f.append(QgsField(n,t))
DETF=[]
capw={}
for ci,(cap,ct) in enumerate(CAPS.items()):
    w,fl=writer(f'cap_{cap}',[('capitulo',S),('cap_titulo',S),('ubicacion',S),('n_partidas',I),('importe',D),('pct_capitulo',D),('partidas',S)],QgsWkbTypes.Point)
    totc=sum(r['price']*q for loc in agg[cap] for r,q in agg[cap][loc])
    for loc,items in agg[cap].items():
        imp=sum(r['price']*q for r,q in items)
        f=QgsFeature(fl); xy=ring(loc,ci); f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*xy)))
        txt='\n'.join(f"{r['code']}  {q:g} {r['unit']} x {r['price']:.2f} = {r['price']*q:,.0f} €  {r['res'][:70]}" for r,q in sorted(items,key=lambda t:-t[0]['price']*t[1]))
        f.setAttributes([cap,ct,LOC[loc][0],len(items),round(imp,2),round(100*imp/totc,2) if totc else 0,txt]); w.addFeature(f)
        for r,q in items:
            g=QgsFeature(det_f); g.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*xy)))
            lines='; '.join(f"{l['com']} [{lqty(l):g}]" for l in r['lines'] if lqty(l) and (r['detalle'].get(loc) and l['com'] in r['detalle'][loc]))
            g.setAttributes([cap,ct,r['sub'],r['code'],r['unit'],r['res'],LOC[loc][0],q,r['price'],round(q*r['price'],2),lines[:2000],r['texto'][:1500]]); DETF.append(g)
    del w
det_w,_=writer('detalle_partidas',list(DET_FIELDS),QgsWkbTypes.Point)
for g in DETF: det_w.addFeature(g)
del det_w
# linear
lw,lf=writer('tramos_lineales',[('capitulo',S),('cap_titulo',S),('codigo',S),('unidad',S),('resumen',S),('descripcion_linea',S),('pk_ini',D),('pk_fin',D),('long_eje_m',D),('cantidad_medida',D),('ratio_medida_eje',D),('origen',S),('ignifugo',S)],QgsWkbTypes.LineString)
LIN=[]
def ign(res):
    u=res.upper()
    if 'CCTSST' in u or 'B2CA' in u or 'TKT' in u or 'EATSST' in u or 'IGNÍFUGO' in u or 'IGNIFUGO' in u: return 'SI'
    if 'CCPSSP' in u or 'FCA' in u or 'PKP' in u or 'EAPSSP' in u: return 'NO'
    return ''
for r in R:
    for l in r['lines']:
        q=lqty(l); x=lin_of(l['com'])
        if not x or not q: continue
        p0,p1,orig=x
        if abs(p1-p0)<0.01: continue
        c0,c1=pk2ch(min(p0,p1)),pk2ch(max(p0,p1)); L=abs(p1-p0)*1000
        f=QgsFeature(lf); f.setGeometry(lng(seg(c0,c1)))
        f.setAttributes([r['cap'],r['cap_t'],r['code'],r['unit'],r['res'],l['com'],round(min(p0,p1),3),round(max(p0,p1),3),round(L),q,round(q/L,3) if r['unit']=='m' else None,orig,ign(r['res'])]); lw.addFeature(f)
        LIN.append((r,l,min(p0,p1),max(p0,p1),q))
# canaleta Caudete E'2 379+274..379+482 and tunnel perchas
for r in R:
    if r['code']=='OEA050ibba':
        f=QgsFeature(lf); f.setGeometry(lng(seg(pk2ch(379.274),pk2ch(379.482))))
        f.setAttributes([r['cap'],r['cap_t'],r['code'],'m',r['res'],"Caudete: señal E'2 (P.K. 379+274) a P.K. 379+482 (Anejo 10)",379.274,379.482,208,208,1.0,'PK del anejo 10','']); lw.addFeature(f)
    if r['code'] in ('OEC090baba','OEC090aaba'):
        a,b=(412.716,413.201) if r['code']=='OEC090baba' else (452.587,453.957)
        f=QgsFeature(lf); f.setGeometry(lng(seg(pk2ch(a),pk2ch(b))))
        f.setAttributes([r['cap'],r['cap_t'],r['code'],r['unit'],r['res'],'Perchas en túnel',a,b,round((b-a)*1000),r['qty'],None,'PK de túnel','']); lw.addFeature(f)
    if r['code'] in ('CEA080fbfbb','CEA060facbb','CEA030fbbbb','CEA080fbhbb','CEA060fadbb','TCJ010beaaa','TCJ020bdebb','COC090badbb'):
        f=QgsFeature(lf); f.setGeometry(lng(seg(pk2ch(412.716),pk2ch(413.201))))
        f.setAttributes([r['cap'],r['cap_t'],r['code'],r['unit'],r['res'],'Túnel de Elda (medición: '+'; '.join(l['com'] for l in r['lines'] if lqty(l))+')',412.716,413.201,485,r['qty'],round(r['qty']/485,2) if r['unit']=='m' else None,'Asignado al túnel de Elda',ign(r['res'])]); lw.addFeature(f)
del lw
# ---------- signals
sw,sf=writer('senales',[('nombre',S),('tipo',S),('codigo',S),('estacion',S),('pk',D),('ubicacion',S),('aviso',S)],QgsWkbTypes.Point)
SIG=[]
for r in R:
    if not (r['code'].startswith('CCA040') or r['code'].startswith('CCA080')): continue
    ctx=None
    for l in r['lines']:
        from_loc=None
        c=norm(l['com'])
        for k,p in [('BIF','bif'),('LA_ENCINA','encina'),('CAUDETE','caudete'),('VILLENA','villena'),('SAX','sax'),('NOVELDA','novelda'),('ELDA','elda'),('MONFORTE','monforte'),('AGOST','agost'),('SANT_VICENT','vicen')]:
            if re.search(p,c): from_loc=k;break
        if from_loc: ctx=from_loc; continue
        names=[t for t in re.split(r'[,\s]+',l['com'].replace('´',"'")) if t]
        n=lqty(l)
        aviso='' if len(names)==n else f'La línea nombra {len(names)} señales y mide {n:g}'
        for j,nm in enumerate(names):
            pk=None; aviso2=aviso
            if re.fullmatch(r'\d{4}',nm):
                pk=int(nm)/10
                sp=STPK.get(ctx)
                if pk<376.382 or ctx in ('LA_ENCINA','BIF'):
                    xy=LOC[ctx][1]; ub='En estación (señal en L300/L332, fuera del eje calibrado)'
                else:
                    xy=at(pk2ch(pk)); ub='Por PK (nº de señal = PK/100 m)'
                if sp and abs(pk-sp)>8: aviso2=(aviso2+'; ' if aviso2 else '')+f'PK {pk:.1f} a {abs(pk-sp):.1f} km de la estación {LOC[ctx][0]}: ¿errata en el nº de señal?'
            else:
                c0=proj(LOC[ctx][1]); xy=at(c0+(j-len(names)/2)*35) if ctx not in ('LA_ENCINA','BIF') else LOC[ctx][1]
                ub='Señal de estación: posición ilustrativa junto a la estación'
            f=QgsFeature(sf); f.setGeometry(ptg(xy)); f.setAttributes([nm,r['res'][:80],r['code'],LOC[ctx][0] if ctx else '',pk,ub,aviso2]); sw.addFeature(f)
            SIG.append((nm,ctx,pk,aviso2,r['code']))
del sw
# ---------- reference layers: eje, estaciones, tuneles
ew,ef=writer('eje_via_330',[('nombre',S),('pk_ini',D),('pk_fin',D)],QgsWkbTypes.LineString)
f=QgsFeature(ef); f.setGeometry(lng(P)); f.setAttributes(['L330 La Encina - Alicante (eje OSM calibrado con PK del proyecto)',376.382,454.2]); ew.addFeature(f); del ew
kw,kf=writer('pk_eje',[('pk',S),('pk_num',D)],QgsWkbTypes.Point)
for km in range(377,455):
    f=QgsFeature(kf); f.setGeometry(ptg(at(pk2ch(km)))); f.setAttributes([f'{km}+000',km]); kw.addFeature(f)
del kw
tw,tf=writer('tuneles',[('nombre',S),('pk_ini',D),('pk_fin',D),('longitud_m',D),('en_tabla4_anejo10',S)],QgsWkbTypes.LineString)
for n,a,b,t4 in [('Túnel de Elda',412.716,413.201,'SI'),('Túnel de Alicante',452.587,453.957,'NO (omitido)')]:
    f=QgsFeature(tf); f.setGeometry(lng(seg(pk2ch(a),pk2ch(b)))); f.setAttributes([n,a,b,round((b-a)*1000),t4]); tw.addFeature(f)
del tw
stw,stf=writer('estaciones',[('nombre',S),('pk_calibrado',D)],QgsWkbTypes.Point)
for k,(n,xy) in LOC.items():
    if k=='TRAMO': continue
    f=QgsFeature(stf); f.setGeometry(ptg(xy)); f.setAttributes([n,round(STPK.get(k,0),3)]); stw.addFeature(f)
del stw
json.dump(dict(SIG=SIG,STPK=STPK,LIN=[(r['code'],l['com'],a,b,q) for r,l,a,b,q in LIN]),open('/home/user/build/out2.json','w'),ensure_ascii=False,default=str)
print('ok', gpkg)
