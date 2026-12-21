import rasterio, numpy as np, shapely, glob
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling, calculate_default_transform
from rasterio.features import geometry_mask
L=shapely.from_wkt(open('/tmp/ov/axis.wkt').read())
srcs=[rasterio.open(f) for f in glob.glob('*.tif') if 'Copernicus' in f]
mos,tf=merge(srcs)
x0,y0,x1,y1=L.buffer(2500).bounds
res=25
W=int((x1-x0)/res); H=int((y1-y0)/res)
dst_tf=rasterio.transform.from_origin(x0,y1,res,res)
dem=np.full((H,W),np.nan,'float32')
reproject(mos[0],dem,src_transform=tf,src_crs='EPSG:4326',dst_transform=dst_tf,dst_crs='EPSG:25830',resampling=Resampling.bilinear,dst_nodata=np.nan)
mask=geometry_mask([L.buffer(2500)],(H,W),dst_tf,invert=True)
gy,gx=np.gradient(dem,res)
slope=np.degrees(np.arctan(np.hypot(gx,gy)))
slope_pct=np.tan(np.radians(slope))*100
az,alt=np.radians(315),np.radians(45)
aspect=np.arctan2(-gx,gy)
hs=np.sin(alt)*np.cos(np.radians(slope))+np.cos(alt)*np.sin(np.radians(slope))*np.cos(az-aspect)
hs=np.clip(hs*255,1,255).astype('uint8')
np.save('dem.npy',dem); np.save('slope_pct.npy',slope_pct.astype('float32'))
open('tf.txt','w').write(repr(tuple(dst_tf)[:6]))
prof=dict(driver='GTiff',width=W,height=H,crs='EPSG:25830',transform=dst_tf,compress='deflate',tiled=True)
d16=np.where(mask&~np.isnan(dem),np.round(dem),-9999).astype('int16')
with rasterio.open('mdt_corredor_25m.tif','w',count=1,dtype='int16',nodata=-9999,predictor=2,**prof) as o: o.write(d16,1)
with rasterio.open('sombreado_corredor.tif','w',count=1,dtype='uint8',nodata=0,**prof) as o: o.write(np.where(mask,hs,0),1)
sp=np.where(mask&~np.isnan(slope_pct),np.clip(slope_pct,0,254),255).astype('uint8')
with rasterio.open('pendiente_pct_corredor.tif','w',count=1,dtype='uint8',nodata=255,**prof) as o: o.write(sp,1)
print(W,H)
