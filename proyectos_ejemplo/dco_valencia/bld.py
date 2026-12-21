import sys; sys.path.insert(0,'/tmp/ov')
from common import *
import json, pyproj, shapely, time, pyarrow as pa, pyarrow.parquet as pq
inv=pyproj.Transformer.from_crs(25830,4326,always_xy=True).transform
P=json.load(open('dco_match.json'))
d=ds.dataset(REL+'theme=buildings/type=building/',filesystem=fs,format='parquet')
# cluster points
pts=sorted({(round(p['x']),round(p['y'])) for p in P})
groups=[]
for x,y in pts:
    if groups and abs(groups[-1][-1][0]-x)<2500 and abs(groups[-1][-1][1]-y)<2500: groups[-1].append((x,y))
    else: groups.append([(x,y)])
print(len(groups)); t=time.time(); tabs=[]
for g in groups:
    xs=[p[0] for p in g]; ys=[p[1] for p in g]
    a=inv(min(xs)-500,min(ys)-500); b=inv(max(xs)+500,max(ys)+500)
    tb=d.to_table(filter=bbox_filter(a[0],a[1],b[0],b[1]),columns=['id','subtype','class','height','geometry'])
    tabs.append(tb); print(len(tabs),tb.num_rows,round(time.time()-t),flush=True)
pq.write_table(pa.concat_tables(tabs),'bld.parquet')
