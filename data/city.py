# Overture/OSM vectors -> compact city.json (integers, decimetres; x east, z south)
import numpy as np,json,math,random,pyarrow.parquet as pq,time
from shapely import wkb,Polygon,Point,LineString,box,STRtree,affinity,unary_union,make_valid,prepare,contains_xy
from shapely.ops import transform
from scipy.ndimage import gaussian_filter,map_coordinates
random.seed(7);rng=np.random.default_rng(7);t0=time.time()
LA,LO=34.0635,-4.9765
import pyproj
P=pyproj.Transformer.from_crs(4326,f'+proj=tmerc +lat_0={LA} +lon_0={LO} +datum=WGS84',always_xy=True)
def loc(g): return transform(lambda x,y:P.transform(x,y),g)
R=lambda t:[dict(r,g=loc(wkb.loads(r['geometry']))) for r in pq.read_table(f'ov/{t}.parquet').to_pylist()]
nm=lambda r:(r.get('names')or{}).get('primary') or ''
S=np.load('sat.npz'); near=S['near']; X0,Y0,X1,Y1=map(float,near)
dem=gaussian_filter(S['near_dem'],2.2); ndvi=S['ndvi']
def samp(a,x,y): return map_coordinates(a,[[(Y0-y)/10-.5],[(x-X0)/10-.5]],order=1,mode='nearest')[0]
ll=lambda p:Polygon([P.transform(*q) for q in p])
BALI=ll([(-4.9862,34.0605),(-4.9861,34.0626),(-4.984,34.0647),(-4.9818,34.0655),(-4.9812,34.067),(-4.979,34.0676),(-4.9775,34.0687),(-4.9733,34.0699),(-4.9712,34.0689),(-4.9705,34.0665),(-4.9677,34.0677),(-4.9675,34.0693),(-4.966,34.069),(-4.9658,34.0668),(-4.9633,34.0648),(-4.9617,34.0636),(-4.9632,34.0610),(-4.967,34.0588),(-4.9705,34.057),(-4.9735,34.0557),(-4.9755,34.0561),(-4.9758,34.0573),(-4.9795,34.0573),(-4.9822,34.0584),(-4.9858,34.0579)])
JDID=unary_union([ll([(-4.9905,34.0583),(-4.9867,34.0572),(-4.9864,34.055),(-4.9892,34.0541),(-4.9888,34.0532),(-4.9925,34.0507),(-4.9943,34.0514),(-4.9932,34.0538),(-4.9912,34.0548),(-4.9907,34.0565)]),ll([(-4.9957,34.0580),(-4.9912,34.0580),(-4.9917,34.0570),(-4.9958,34.0562)])])
MED=unary_union([BALI,JDID]); area=box(X0+30,Y1+30,X1-30,Y0-30)
B=[r for r in R('building') if r['g'].within(area)]; SEG=[r for r in R('segment') if r['g'].intersects(area) and r['subtype']=='road']
INF=R('infrastructure');LU=[r for r in R('land_use') if r['g'].intersects(area)];W=[r for r in R('water') if r['g'].intersects(area)]
WID={'primary':11,'secondary':10,'tertiary':8,'residential':5,'unclassified':5,'living_street':4,'service':4,'pedestrian':3.4,'footway':2.3,'steps':2.3,'path':2,'unknown':3,'track':3,'trunk':12}
LM={"Mosquée al-Quaraouiyine":'qarawiyyin',"Mausolée Moulay Idriss II":'idriss',"Mosquée Bou Inania":'inania',"Médersa Cherratine":'cherratine',"Médersa Seffarine":'seffarine',"Fondouk el-Nejjarine":'nejjarine',"Mosquée R'cif":'rcif',"Mosquée Al Andalous":'andalus',"Borj Nord":'borjnord',"Borj Sud":'borjsud',"Masjid Bab Guissa":'guissam',"Mausolée Sidi Ahmed Tijani":'tijani',"Mosquée Abi al Jonoud":'jonoud',"Grand Mosque of Fes el-Jdid":'jdidm',"Mosquée Moulay Abdellah":'abdellah',"Jamaa Alhambra":'hamra',"باب بوجلود":'boujloud',"Mosque El Bestounia":'bestounia',"Bab Mahrouk":'babmahrouk',"Bab Guissa":'babguissa',"Bab Samarine":'babsemmarine',"Ansar mosque":'ansar'}
lm={};keep=[];ml=[]
for r in B:
    if r['g'].geom_type!='Polygon' : 
        r['g']=max(r['g'].geoms,key=lambda g:g.area) if r['g'].geom_type=='MultiPolygon' else None
        if r['g'] is None: continue
    k=next((v for a,v in LM.items() if nm(r).startswith(a)),None)
    if k: lm[k]=r['g'];continue
    (keep if r['sources'][0]['dataset']=='OpenStreetMap' else ml).append(r)
print({k:round(v.area) for k,v in lm.items()},len(keep),len(ml))
lmU=unary_union(list(lm.values()))
dup=lambda r:r['g'].intersection(lmU).area>.25*r['g'].area
print('duplicates dropped',sum(map(dup,keep)),sum(map(dup,ml)))
keep=[r for r in keep if not dup(r)];ml=[r for r in ml if not dup(r)]
att=Point(*P.transform(-4.97364,34.06522)); print('attarine to qarawiyyin m',att.distance(lm['qarawiyyin']))
roads=unary_union([r['g'].buffer(WID.get(r['class'],3)/2+(.5 if r['class'] in('footway','steps') and nm(r) else 0),cap_style=2,quad_segs=2) for r in SEG])
opens=unary_union([make_valid(r['g']) for r in LU if r['g'].geom_type in('Polygon','MultiPolygon') and r['class'] in('cemetery','park','garden','pitch','plaza','pedestrian','commercial','golf_course','grass','recreation_ground')])
wat=unary_union([r['g'] if 'Poly' in r['g'].geom_type else r['g'].buffer(3) for r in W if r['subtype']!='canal' and 'Boukrareb' not in nm(r) or r['class']=='river'])
walls=[r['g'] for r in INF if r['class']=='city_wall' and r['g'].intersects(area)]
wallL=[]
for g in walls:
    g=g.intersection(area)
    for q in getattr(g,'geoms',[g]):
        if q.geom_type=='Polygon':q=LineString(q.exterior.coords)
        if q.geom_type=='LineString' and q.length>4:wallL.append(q.simplify(.4))
wallU=unary_union([q.buffer(2.2) for q in wallL])
done=unary_union([g.buffer(1.2) for g in lm.values()]+[r['g'].buffer(.4) for r in keep]+[att.buffer(15,cap_style=3),lm['boujloud'].centroid.buffer(27)])
det=STRtree([r['g'] for r in ml+keep])
def near_det(p,d): return len(det.query(p,predicate='dwithin',distance=d))>0
blocks=MED.difference(unary_union([roads,opens,wat,done,wallU]))
out=[]
def split(p):
    a=p.area
    if a<18:return
    tgt=random.choice([130,170,220,280,360])
    m=p.minimum_rotated_rectangle
    if m.geom_type!='Polygon':return
    c=np.array(m.exterior.coords);e0,e1=c[1]-c[0],c[2]-c[1];l0,l1=np.hypot(*e0),np.hypot(*e1)
    if l1>l0:e0,e1,l0,l1=e1,e0,l1,l0;c=np.roll(c[:-1],-1,0)
    if (a<tgt and l0/l1<2.6 and a/m.area>.55) or a<70:
        q=p.buffer(-.06,join_style=2).simplify(.7)
        if q.geom_type=='Polygon' and q.area>12 and len(q.exterior.coords)>3:out.append(Polygon(q.exterior))
        return
    f=random.uniform(.4,.6);u=e0/l0;v=e1/l1;o=c[0]+e0*f;ln=lambda s:Polygon([o-v*900,o+v*900,o+v*900+s*u*1800,o-v*900+s*u*1800])
    for s in(1,-1):
        g=p.intersection(ln(s))
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='Polygon':split(q)
for b in getattr(blocks,'geoms',[blocks]): split(b)
n0=len(out)
def green(q): c=q.centroid; return samp(ndvi,c.x,c.y)
out=[q for q in out if near_det(q,9) or green(q)<.27]
print('lots',n0,'kept',len(out),round(time.time()-t0),'s')
H=[]
D=lambda v:int(round(v*10))
def ring(g): c=list(g.exterior.coords)[:-1]; c=c if g.exterior.is_ccw else c[::-1]; return [w for x,y in c for w in(D(x),D(-y))]
def base(g): return min(samp(dem,x,y) for x,y in list(g.exterior.coords)[:-1])
Z=299.
def add(g,h,k):
    c=g.centroid; H.append([D(base(g)-Z-.6),D(samp(dem,c.x,c.y)-Z+h),k]+ring(g))
for q in out: add(q,random.choice([6.6,7.2,8,8.8,9.6,10.4,11.6])+random.uniform(-.5,.5),1)
for r in keep:
    if r['g'].distance(att)<9 or r['g'].distance(lm['boujloud'].centroid)<9: continue
    if r['g'].area>14 and not wallU.contains(r['g']): add(r['g'].simplify(.5),(r['height'] or (r['num_floors'] or random.choice([2,2,3]))*3.2+.6),2)
rp=roads.buffer(-.8);prepare(rp);PM=MED.buffer(3);prepare(PM)
for r in ml:
    if not PM.intersects(r['g']) and not rp.contains(r['g'].centroid): add(r['g'].simplify(.6),random.choice([4,6.8,7,9.8,10,13]) if r['g'].area>45 else 3.4,3)
print('houses',len(H))
hs=STRtree([Polygon(np.array(h[3:]).reshape(-1,2)/10*[1,-1]) for h in H]+list(lm.values()))
free=lambda x,y,d:len(hs.query(Point(x,y),predicate='dwithin',distance=d))==0
prepare(roads); tr=[]
for i in range(ndvi.shape[0]):
    for j in range(ndvi.shape[1]):
        v=ndvi[i,j]
        x,y=X0+10*j+rng.uniform(0,10),Y0-10*i-rng.uniform(0,10)
        inp=contains_xy(opens,x,y) if v>.3 else False
        if v>.34 and rng.random()<((v-.28)*(1.0 if inp else .62)) and abs(x)<2100 and free(x,y,2.5) and not roads.contains(Point(x,y)): tr+= [D(x),D(-y),int(v*100)]
print('trees',len(tr)//3)
tb=[]
for r in LU:
    if r['class']!='cemetery':continue
    x0,y0,x1,y1=r['g'].bounds;n=int(r['g'].area/26);xy=rng.uniform([x0,y0],[x1,y1],(n*3,2));xy=xy[contains_xy(r['g'],xy[:,0],xy[:,1])][:n]
    tb+=[(D(x),D(-y)) for x,y in xy if not roads.contains(Point(x,y)) and free(x,y,1)]
random.shuffle(tb);tb=[w for q in tb[:9000] for w in q];print('tombs',len(tb)//2)
CL={'primary':3,'secondary':3,'trunk':3,'tertiary':2,'residential':1,'unclassified':1,'service':1}
L=lambda g:[w for x,y in g.coords for w in(D(x),D(-y))]
ls=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='LineString']
def poly(g): return [L(LineString(r.coords)) for r in [g.exterior,*g.interiors]]
J=dict(near=[X0,-Y0,X1,-Y1],houses=H,trees=tr,tombs=tb,
 roads=[[CL.get(r['class'],0),D(WID.get(r['class'],3)),nm(r)]+L(q.simplify(.4)) for r in SEG for q in ls(r['g'].intersection(area))],
 water=[L(q) for r in W for q in ls(r['g'].intersection(area)) if r['class']!='canal'],
 ponds=[poly(q)[0] for r in W if 'Poly' in r['g'].geom_type for q in getattr(r['g'].intersection(area),'geoms',[r['g'].intersection(area)]) if q.geom_type=='Polygon'],
 parks=[poly(q)[0] for r in LU if r['class'] in('park','garden','grass','golf_course') for q in getattr(r['g'],'geoms',[r['g']]) if q.geom_type=='Polygon' and q.intersects(area)],
 plazas=[poly(q)[0] for r in LU if r['class'] in('plaza','pedestrian') for q in getattr(r['g'],'geoms',[r['g']]) if q.geom_type=='Polygon'],
 walls=[L(q) for q in wallL],
 fountains=[[D(r['g'].centroid.x),D(-r['g'].centroid.y)] for r in INF if r['class'] in('fountain','drinking_water')],
 gates=[[nm(r),D(r['g'].centroid.x),D(-r['g'].centroid.y)] for r in INF if r['class'] in('gate','sally_port','entrance') and nm(r)],
 lm={k:poly(g) for k,g in lm.items()},att=[D(att.x),D(-att.y)])
for k,(la,lo) in {'chouara':(34.0660,-4.9709),'merinids':(34.06985,-4.97943)}.items(): x,y=P.transform(lo,la); J[k]=[D(x),D(-y)]
ch=next(r for r in LU if nm(r).startswith('Quartier des tanneurs'));J['chouaraP']=poly(ch['g'])[0]
json.dump(J,open('../site/city.json','w'),separators=(',',':'),ensure_ascii=False)
# terrain: int16 decimetres
fd=S['far_dem']
for n,g in(('near',dem),('far',fd)): open(f'../site/{n}.json','w').write('[\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in np.round((g-Z)*10).astype(int).tolist())+'\n]')
print(dem.shape,fd.shape,round(time.time()-t0),'s')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection as PC
f,x=plt.subplots(figsize=(15,12));x.set_facecolor('#e9e2d0')
x.add_collection(PC([np.array(h[3:]).reshape(-1,2)/10*[1,-1] for h in H],facecolors=[{1:'#c9a27c',2:'#8f5a3a',3:'#cbb9a4'}[h[2]] for h in H],lw=.1,edgecolors='#654'))
x.scatter(np.array(tr[0::3])/10,-np.array(tr[1::3])/10,s=1,c='#3a6b3a')
for q in wallL:x.plot(*q.xy,c='#b22',lw=1.6)
for k,g in lm.items():x.fill(*g.exterior.xy,c='#17694f');x.annotate(k,(g.centroid.x,g.centroid.y),fontsize=8,weight='bold')
for q in J['water']:a=np.array(q).reshape(-1,2)/10;x.plot(a[:,0],-a[:,1],c='#2a7ab0',lw=1)
x.set_xlim(-2000,1350);x.set_ylim(-1500,1000);x.set_aspect(1);plt.tight_layout();plt.savefig('map.png',dpi=90)
