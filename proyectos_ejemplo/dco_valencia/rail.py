import sys; sys.path.insert(0,'/tmp/ov')
from common import *; import time, pyarrow.parquet as pq
t=time.time()
tb=get('transportation','segment',(-0.42,39.45,0.92,41.0),ds.field('subtype')=='rail',
  cols=['id','class','names','rail_flags','level_rules','geometry','bbox'])
print(tb.num_rows,time.time()-t); pq.write_table(tb,'rail.parquet')
