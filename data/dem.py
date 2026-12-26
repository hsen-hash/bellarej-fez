import rasterio
s=rasterio.open('dem/f.tif'); a=s.read(1)
P={'Qarawiyyin':(34.0648,-4.9733),'Bab Bou Jeloud':(34.0617,-4.9840),'Royal Palace':(34.0560,-4.9905),'Merinid Tombs':(34.0695,-4.9765),'Borj Sud':(34.0585,-4.9680)}
for k,(la,lo) in P.items():
    r,c=s.index(lo,la); print(k,round(float(a[r,c]),1))
r0,c0=s.index(-5.0,34.075); r1,c1=s.index(-4.96,34.05); w=a[r0:r1,c0:c1]; print('window',w.shape,w.min(),w.max())
