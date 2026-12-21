import sys; sys.path.insert(0,'/tmp/ov')
from common import *
import shapely, shapely.ops, pyproj, pyarrow as pa, pyarrow.parquet as pq, time
inv=pyproj.Transformer.from_crs(25830,4326,always_xy=True).transform
L=shapely.from_wkt(open('axis.wkt').read())
tabs=[];seen=set();t=time.time()
d=ds.dataset(REL+'theme=transportation/type=segment/',filesystem=fs,format='parquet')
cols=['id','subtype','class','subclass','names','road_flags','road_surface','level_rules','geometry','bbox']
n=int(L.length//8000)+1
for i in range(n):
    seg=shapely.ops.substring(L,i*8000,(i+1)*8000).buffer(2000)
    x0,y0,x1,y1=seg.bounds
    a=inv(x0,y0); b=inv(x1,y1)
    tb=d.to_table(filter=bbox_filter(a[0],a[1],b[0],b[1])&(ds.field('subtype')=='road'),columns=cols)
    tabs.append(tb); print(i,tb.num_rows,round(time.time()-t),flush=True)
T=pa.concat_tables(tabs)
pq.write_table(T,'roads_raw.parquet'); print(T.num_rows)
