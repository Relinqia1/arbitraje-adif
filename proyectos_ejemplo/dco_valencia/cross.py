import pyarrow.parquet as pq, shapely, pyproj, numpy as np, json
tr=pyproj.Transformer.from_crs(4326,25830,always_xy=True).transform
L=shapely.from_wkt(open('axis.wkt').read())
T=pq.read_table('roads_raw.parquet').to_pylist()
seen=set(); out=[]
corr=L.buffer(60)
for r in T:
    if r['id'] in seen: continue
    seen.add(r['id'])
    g0=shapely.from_wkb(r['geometry'])
    g=shapely.transform(g0, lambda c: np.array(tr(c[:,0],c[:,1])).T)
    if not g.intersects(corr): continue
    x=g.intersection(L)
    if x.is_empty: continue
    pts=[x] if x.geom_type=='Point' else list(getattr(x,'geoms',[]))
    for p in pts:
        if p.geom_type!='Point': continue
        frac=g.project(p,normalized=True)
        br=False; tun=False
        for f in (r['road_flags'] or []):
            bt=f.get('between') or [0,1]
            if bt[0]-0.02<=frac<=bt[1]+0.02:
                if 'is_bridge' in f['values']: br=True
                if 'is_tunnel' in f['values']: tun=True
        lv=0
        for f in (r['level_rules'] or []):
            bt=f.get('between') or [0,1]
            if bt[0]-0.02<=frac<=bt[1]+0.02: lv=f['value']
        out.append(dict(id=r['id'],cls=r['class'],sub=r['subclass'],name=(r['names'] or {}).get('primary'),
            surface=None,bridge=br,tunnel=tun,level=lv,ch=L.project(p),x=p.x,y=p.y))
json.dump(out,open('crossings.json','w'))
import collections
print(len(out), collections.Counter((o['bridge'],o['tunnel'],o['level']) for o in out))
print(collections.Counter(o['cls'] for o in out if o['bridge'] or o['level']>0))
