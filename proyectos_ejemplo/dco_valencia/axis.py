import pyarrow.parquet as pq, shapely, networkx as nx, numpy as np, pyproj, json
from shapely.ops import transform, linemerge
tr=pyproj.Transformer.from_crs(4326,25830,always_xy=True).transform
t=pq.read_table('rail.parquet').to_pylist()
G=nx.Graph()
for r in t:
    if r['class'] not in ('standard_gauge','unknown'): continue
    g=transform(tr,shapely.from_wkb(r['geometry']))
    c=[tuple(np.round(p,0)) for p in g.coords]
    for a,b in zip(c[:-1],c[1:]):
        if a!=b: G.add_edge(a,b,w=float(np.hypot(a[0]-b[0],a[1]-b[1])))
nodes=np.array(list(G.nodes))
def near(lon,lat):
    x,y=tr(lon,lat); i=np.argmin(((nodes-[x,y])**2).sum(1)); return tuple(nodes[i]), np.sqrt(((nodes[i]-[x,y])**2).sum())
s,ds_=near(-0.3347,39.4701); e,de=near(0.87,40.985)
print('snap',ds_,de, G.number_of_components() if hasattr(G,'number_of_components') else nx.number_connected_components(G))
path=nx.shortest_path(G,s,e,weight='w')
coords=[]
for u,v in zip(path[:-1],path[1:]):
    coords+=[u] if not coords else []
    coords.append(v)
L=shapely.LineString(coords); print('len km',L.length/1000)
open('axis.wkt','w').write(L.wkt)
