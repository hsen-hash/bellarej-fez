import json,urllib.request as u,re,rasterio,numpy as np
from concurrent.futures import ThreadPoolExecutor as T
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/'
def ls(y,m):
    x=u.urlopen(B+f'?list-type=2&prefix=sentinel-s2-l2a-cogs/30/S/UC/{y}/{m}/&delimiter=/',timeout=20).read().decode();return [(y,m,s) for s in sorted(set(re.findall(r'S2[A-D]_30SUC_\d+_\d_L2A',x)))]
def cc(a):
    y,m,s=a
    try:
        d=json.load(u.urlopen(B+f'sentinel-s2-l2a-cogs/30/S/UC/{y}/{m}/{s}/{s}.json',timeout=20))['properties'];return d.get('eo:cloud_cover',99),a
    except Exception: return 99,a
with T(24) as p:
    al=[x for l in p.map(lambda q:ls(*q),[(2026,3),(2026,4),(2026,5),(2026,6),(2025,4),(2025,5)]) for x in l]
    for c in sorted(p.map(cc,al))[:10]: print(c)
