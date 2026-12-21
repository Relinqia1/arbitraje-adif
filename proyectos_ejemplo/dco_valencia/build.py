import json, numpy as np, shapely, pyproj, pyarrow.parquet as pq, geopandas as gpd, pandas as pd, rasterio
from shapely.geometry import Point
tr=pyproj.Transformer.from_crs(4326,25830,always_xy=True).transform
L=shapely.from_wkt(open('axis.wkt').read())
P=json.load(open('dco_match.json'))
# roads
R=pq.read_table('roads_raw.parquet').to_pandas().drop_duplicates('id')
geo=[shapely.transform(shapely.from_wkb(g), lambda c: np.array(tr(c[:,0],c[:,1])).T) for g in R.geometry]
R=gpd.GeoDataFrame(dict(id=R.id.values,clase=R['class'].values,subclase=R.subclass.values,
   nombre=[(n or {}).get('primary') for n in R.names],
   puente=[any('is_bridge' in f['values'] for f in (rf if rf is not None else [])) for rf in R.road_flags],
   firme=[ (s[0]['value'] if s is not None and len(s) else None) for s in R.road_surface]),geometry=geo,crs=25830)
R=R[R.intersects(L.buffer(1000))].copy()
R['geometry']=R.intersection(L.buffer(1000))
minor={'track','unclassified','service','residential','living_street'}
sidx=R.sindex
# buildings
B=pq.read_table('/tmp/ov/bld.parquet').to_pandas().drop_duplicates('id')
bc=[shapely.transform(shapely.from_wkb(g).centroid, lambda c: np.array(tr(c[:,0],c[:,1])).T) for g in B.geometry]
Bg=gpd.GeoDataFrame(geometry=bc,crs=25830); bidx=Bg.sindex
dem=np.load('/tmp/dem/dem.npy'); sl=np.load('/tmp/dem/slope_pct.npy')
a,b,c,d,e,f=eval(open('/tmp/dem/tf.txt').read())
def win(arr,x,y,r):
    col=int((x-c)/a); row=int((y-f)/e); k=int(r/abs(a))
    w=arr[max(0,row-k):row+k+1,max(0,col-k):col+k+1]
    return w[~np.isnan(w)]
# ET
ets=[("Alboraya",12.285),("Massalfassar",19.293),("Puçol",26.642),("Sagunt",33.383),("Almenara",42.687),("Moncófar",52.066),("Vila-real",66.343),("Les Palmes",75.470),("Benicassim",82.103),("Orpesa",90.764),("Torreblanca",105.529),("Alcalá de Chivert",119.495),("Santa Magdalena de Pulpis",127.515),("Benicarló-Peñíscola",140.784),("Vinarós",146.757),("Ulldecona-Alcanar-La Senia",162.186),("L'Aldea-Amposta-Tortosa",185.180),("L'Ametlla de Mar",207.332)]
etpk=dict(ets)
pairs=np.array(sorted((p['pk'],p['ch']/1000) for p in P))
def pk2ch(pk):
    return np.interp(pk,pairs[:,0],pairs[:,1],left=pk-(pairs[0,0]-pairs[0,1]),right=pk-(pairs[-1,0]-pairs[-1,1]))
rows=[]
for p in P:
    pt=Point(p['x'],p['y'])
    nb=Bg.iloc[list(bidx.query(pt.buffer(250)))]; nbld=int(nb.within(pt.buffer(250)).sum())
    cand=R.iloc[list(sidx.query(pt.buffer(500)))]
    m=cand[cand.clase.isin(minor)]
    red500=float(m.intersection(pt.buffer(500)).length.sum())
    par=m[~m.intersects(L)] if len(m) else m
    paral=float(par.intersection(pt.buffer(200)).intersection(L.buffer(40)).length.sum()) if len(par) else 0.0
    w=win(sl,p['x'],p['y'],100); z=win(dem,p['x'],p['y'],100)
    pend=float(np.mean(w)) if len(w) else None; desn=float(z.max()-z.min()) if len(z) else None
    rows.append(dict(p, edif_250m=nbld, red_caminos_500m=round(red500), camino_paralelo_m=round(paral),
        pendiente_media_pct=round(pend,1), desnivel_100m=round(desn,1), dist_ET_km=round(abs(p['pk']-etpk.get(p['et'],np.nan)),2)))
D=pd.DataFrame(rows)
# scoring
def s_via(v):
    return {'track':40,'unclassified':40,'residential':30,'service':40,'living_street':30,'tertiary':25,'secondary':15,'primary':8,'trunk':3,'motorway':0}.get(v,15)
def s_ent(n): return 15 if n<15 else (8 if n<80 else 0)
def s_acc(m): return 15 if m>=100 else (8 if m>=30 else 0)
def s_oro(s): return 10 if s<6 else (5 if s<12 else 0)
def s_tipo(t): return {'C1':10,'C2':7,'C3':5,'C4':3,'C5':2,'C6':0}.get(t.rstrip('b'),5)
D['p_via']=D.via.map(s_via); D['p_entorno']=D.edif_250m.map(s_ent); D['p_acceso_via']=D.camino_paralelo_m.map(s_acc)
D['p_orografia']=D.pendiente_media_pct.map(s_oro); D['p_tipo_PS']=D.tipo.map(s_tipo)
D['p_armario']=np.where(D.armario=='Pilar',5,0); D['p_estacion']=np.where(D.tipo.str.endswith('b'),0,5)
D['puntuacion']=D[['p_via','p_entorno','p_acceso_via','p_orografia','p_tipo_PS','p_armario','p_estacion']].sum(1)
D['facilidad']=pd.cut(D.puntuacion,[-1,59,79,101],labels=['Difícil','Media','Fácil']).astype(str)
D['entorno']=pd.cut(D.edif_250m,[-1,14,79,1e9],labels=['Rural','Periurbano','Urbano']).astype(str)
vianame={'track':'Camino agrícola','unclassified':'Camino/vía local','residential':'Calle','service':'Vía de servicio','tertiary':'Carretera local','secondary':'Carretera autonómica','primary':'Carretera principal','trunk':'Carretera nacional/autovía','motorway':'Autopista/autovía'}
D['tipo_via_PS']=D.via.map(vianame)
D['provincia']=D.pk.map(lambda k:'Valencia' if k<38 else ('Castellón' if k<153 else 'Tarragona'))
inv=pyproj.Transformer.from_crs(25830,4326,always_xy=True)
D['lon'],D['lat']=inv.transform(D.x.values,D.y.values)
D['google_maps']=[f"https://www.google.com/maps?q={la:.6f},{lo:.6f}" for lo,la in zip(D.lon,D.lat)]
D['n_dco']=D.groupby('pk').ps.transform('count')
G=gpd.GeoDataFrame(D.drop(columns=['ch']),geometry=gpd.points_from_xy(D.x,D.y),crs=25830)
G['pk_eje_km']=(D.ch/1000).round(3)
G=G.rename(columns={'ps':'paso_superior','pk':'pk_proyecto','et':'edificio_tecnico','via':'clase_via_osm'})
out='/tmp/out/dco_valencia_l600.gpkg'
import os; os.path.exists(out) and os.remove(out)
G.to_file(out,layer='dco_pasos_superiores',driver='GPKG')
gpd.GeoDataFrame(dict(nombre=['L600 Valencia Nord - La Boella (eje OSM)']),geometry=[L],crs=25830).to_file(out,layer='eje_l600',driver='GPKG')
E=gpd.GeoDataFrame(dict(nombre=[n for n,_ in ets],pk=[k for _,k in ets]),geometry=[L.interpolate(pk2ch(k)*1000) for _,k in ets],crs=25830)
E.to_file(out,layer='edificios_tecnicos',driver='GPKG')
R2=R[~R.clase.isin(['footway','cycleway','steps','path','pedestrian','bridleway'])]
R2.to_file(out,layer='caminos_y_carreteras_1km',driver='GPKG')
G.drop(columns='geometry').to_csv('/tmp/out/dco_valencia_l600.csv',index=False,encoding='utf-8-sig')
print(G.facilidad.value_counts()); print(G.entorno.value_counts()); print(G.clase_via_osm.value_counts())
print(G.sort_values('puntuacion',ascending=False)[['paso_superior','tipo_via_PS','nombre_via','entorno','camino_paralelo_m','pendiente_media_pct','tipo','armario','puntuacion']].to_string())
