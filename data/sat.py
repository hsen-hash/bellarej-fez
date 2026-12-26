# Crops: Copernicus DEM + Sentinel-2 (13 March 2026 colour, 3 June 2026 vegetation) -> local metric grids. x east, z south, metres from ORIGIN
import numpy as np,rasterio,math,sys
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from concurrent.futures import ThreadPoolExecutor as T
LA,LO=34.0635,-4.9765
crs=f'+proj=tmerc +lat_0={LA} +lon_0={LO} +k=1 +x_0=0 +y_0=0 +datum=WGS84'
near=(-2200,1300,1550,-1550); far=(-13000,13000,13000,-13000)
S='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/30/S/UC/2026/3/S2C_30SUC_20260313_0_L2A/'
V='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/30/S/UC/2026/6/S2A_30SUC_20260603_0_L2A/'
D='https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{0}_00_{1}_00_DEM/Copernicus_DSM_COG_10_{0}_00_{1}_00_DEM.tif'
def warp(src,b,res,bands=1,how=Resampling.cubic):
    w,h=int((b[2]-b[0])/res),int((b[1]-b[3])/res); out=np.zeros((bands,h,w),'f4')
    with rasterio.open(src) as s:
        for k in range(bands): reproject(rasterio.band(s,k+1),out[k],dst_transform=from_origin(b[0],b[1],res,res),dst_crs=crs,resampling=how,dst_nodata=0)
    return out
jobs={}
with T(9) as p:
    for n,(b,r) in {'near':(near,10),'far':(far,100)}.items():
        for q in [('N34','W005'),('N34','W006'),('N33','W005'),('N33','W006')]: jobs[n,'dem',q]=p.submit(warp,D.format(*q),b,r)
        jobs[n,'tci']=p.submit(warp,S+'TCI.tif',b,5 if n=='near' else 25,3)
    for k in('B04','B08'): jobs[k]=p.submit(warp,V+k+'.tif',near,10)
R={k:v.result() for k,v in jobs.items()}
o={'near':near,'far':far}
for n in('near','far'):
    o[n+'_dem']=np.max([R[k][0] for k in R if k[0]==n and k[1]=='dem'],0); o[n+'_tci']=R[n,'tci']
o['ndvi']=(R['B08'][0]-R['B04'][0])/(R['B08'][0]+R['B04'][0]+1)
np.savez('sat.npz',**o)
from PIL import Image
for n in('near','far'): Image.fromarray(o[n+'_tci'].transpose(1,2,0).clip(0,255).astype('u1')).save(n+'_raw.jpg'); print(n,o[n+'_dem'].min(),o[n+'_dem'].max(),o[n+'_tci'].mean())

for n,z in(('near',(1500,1140)),('far',(1040,1040))): Image.open(n+'_raw.jpg').resize(z,Image.LANCZOS).save(f'../site/{n}.jpg',quality=82)
print('ndvi pct',np.percentile(o['ndvi'],[10,50,75,90,97]))
