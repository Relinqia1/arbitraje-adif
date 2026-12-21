import pyarrow.dataset as ds, pyarrow.fs as pafs, os, urllib.parse
p=urllib.parse.urlparse(os.environ['HTTPS_PROXY'])
fs=pafs.S3FileSystem(anonymous=True, region='us-west-2', proxy_options={'scheme':p.scheme,'host':p.hostname,'port':p.port})
REL='overturemaps-us-west-2/release/2026-12-16.0/'
def bbox_filter(xmin,ymin,xmax,ymax):
    f=ds.field
    return (f('bbox','xmin')<xmax)&(f('bbox','xmax')>xmin)&(f('bbox','ymin')<ymax)&(f('bbox','ymax')>ymin)
def get(theme,typ,box,extra=None,cols=None):
    d=ds.dataset(REL+f'theme={theme}/type={typ}/',filesystem=fs,format='parquet')
    flt=bbox_filter(*box)
    if extra is not None: flt=flt&extra
    return d.to_table(filter=flt,columns=cols)
