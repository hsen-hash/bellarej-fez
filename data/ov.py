import sys,time,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow.parquet as pq,os
rel,theme,typ=sys.argv[1:]
u=os.environ.get('HTTPS_PROXY'); 
f=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=u) if u else fs.S3FileSystem(anonymous=True,region='us-west-2')
d=ds.dataset(f'overturemaps-us-west-2/{rel}/theme={theme}/type={typ}/',filesystem=f,format='parquet')
b=lambda x:pc.field('bbox',x)
t=time.time()
T=d.to_table(filter=(b('xmin')<-4.960)&(b('xmax')>-5.000)&(b('ymin')<34.075)&(b('ymax')>34.050))
pq.write_table(T,f'ov/{typ}.parquet'); print(typ,T.num_rows,round(time.time()-t),'s')
