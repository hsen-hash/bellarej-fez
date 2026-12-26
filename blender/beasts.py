# The pack mule as signed-distance sculpture. -> site/beasts.json (the stork is in stork.py)
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import numpy as np, json, base64, math
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter, map_coordinates
V=lambda *a:np.array(a,float); rng=np.random.default_rng(2)
def cap(P,a,b,r0,r1,sx=1): a,b=V(*a),V(*b); q=P-a; d=b-a; t=np.clip((q@d)/(d@d),0,1); e=(q-t[...,None]*d)*V(1/sx,1,1); return np.sqrt((e**2).sum(-1))-(r0+(r1-r0)*t)
def ell(P,c,r): r=V(*r); q=P-V(*c); a=np.sqrt(((q/r)**2).sum(-1)); b=np.sqrt(((q/r**2)**2).sum(-1))+1e-9; return a*(a-1)/b
def sm(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def mesh(parts,lo,hi,h,dec=None):
    ax=[np.arange(lo[i],hi[i],h) for i in range(3)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1); d=None; 
    for f,k in parts: q=f(P); d=q if d is None else sm(q,d,k)
    v,f,_,_=marching_cubes(d,0,spacing=(h,)*3); v+=V(*lo); e=h*.5; D=lambda p:map_coordinates(d,((p-V(*lo))/h).T,order=1,mode='nearest'); n=np.stack([D(v+V(*(e if i==j else 0 for j in range(3))))-D(v-V(*(e if i==j else 0 for j in range(3)))) for i in range(3)],-1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
    if (np.cross(b-a,c-a)*n[f[:,0]]).sum()<0: f=f[:,::-1]
    if dec:
        import bpy; m=bpy.data.meshes.new('m'); m.from_pydata(v.tolist(),[],f.tolist()); o=bpy.data.objects.new('o',m); bpy.context.collection.objects.link(o); mo=o.modifiers.new('d','DECIMATE'); mo.ratio=min(1,dec/len(f)); g=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); g.calc_loop_triangles(); v=np.array([x.co for x in g.vertices]); f=np.array([t.vertices for t in g.loop_triangles]); n=np.stack([D(v+V(*(e if i==j else 0 for j in range(3))))-D(v-V(*(e if i==j else 0 for j in range(3)))) for i in range(3)],-1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    return v,n,f
lin=lambda h:V(*[(int(h[i:i+2],16)/255)**2.2 for i in (1,3,5)])
S=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
N=gaussian_filter(rng.normal(size=(64,64,64)),2,mode='wrap'); N/=N.std(); ns=lambda v,s:map_coordinates(N,((v*s)%64).T,order=1,mode='wrap')
def join(L): 
    v=[];n=[];f=[];c=[];k=0
    for a,b,d,e in L: v.append(a);n.append(b);f.append(np.asarray(d)+k);c.append(np.broadcast_to(e,a.shape));k+=len(a)
    return [np.concatenate(q) for q in (v,n,f,c)]
O={}
def put(name,v,n,f,c):
    q=np.round(np.clip(c,0,1)**(1/2.2)*255).astype('u1'); B=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode(); s=np.abs(v).max(); O[name]=[round(float(s),5),B(np.round(v/s*32767).astype('<i2')),B(np.round(n*127).astype('i1')),B(q),B(f.astype('<u2'))]; print(name,len(v),len(f))
# ---- mule: faces -z, hooves at y=0
E=ell;C=cap; body=[(lambda P:E(P,(0,1.03,.0),(.27,.29,.52)),.1),(lambda P:E(P,(0,1.09,.43),(.235,.25,.29)),.14),(lambda P:E(P,(0,1.02,-.42),(.215,.27,.24)),.14),(lambda P:E(P,(0,1.20,-.30),(.09,.13,.26)),.12)]
for s in (-1,1): body+=[(lambda P,s=s:E(P,(s*.13,.90,.46),(.10,.25,.17)),.09),(lambda P,s=s:E(P,(s*.13,.86,-.44),(.085,.22,.12)),.08)]
body+=[(lambda P:C(P,(0,1.14,-.48),(0,1.46,-.80),.165,.105,.72),.12),(lambda P:C(P,(0,1.30,-.54),(0,1.60,-.80),.06,.05,.5),.07),(lambda P:E(P,(0,1.52,-.90),(.082,.105,.135)),.06),(lambda P:C(P,(0,1.50,-.94),(0,1.29,-1.18),.082,.058,.9),.05),(lambda P:E(P,(0,1.245,-1.215),(.062,.062,.062)),.04),(lambda P:C(P,(0,1.44,-.86),(0,1.30,-1.08),.07,.035,.8),.05)]
for s in (-1,1): body+=[(lambda P,s=s:E(P,(s*.074,1.535,-.95),(.024,.026,.03)),.02),(lambda P,s=s:np.maximum(C(P,(s*.055,1.60,-.84),(s*.115,1.86,-.82),.040,.008,1.0),-C(P,(s*.062,1.64,-.888),(s*.115,1.84,-.862),.026,.006)),.02),(lambda P,s=s:E(P,(s*.034,1.25,-1.262),(.018,.014,.014)),.015)]
body+=[(lambda P:C(P,(0,1.22,.69),(0,1.0,.80),.045,.032),.05),(lambda P:C(P,(0,1.0,.80),(0,.55,.80),.034,.062,.8),.03)]
v,n,f=mesh(body,(-.42,.42,-1.36),(.42,1.95,.95),.019,6200); x,y,z=v.T
hide,dk,pale=lin('#6d5340'),lin('#2c2019'),lin('#cbb59c'); c=hide*(1+.16*ns(v,14)+.12*ns(v,45))[:,None]; mx=lambda c,k,w:c+(k-c)*np.clip(w,0,1)[:,None]
c=mx(c,pale,S(.86,.74,y)*(z<.7)*(np.abs(x)<.2)*.8); c=mx(c,pale,S(-1.13,-1.19,z)*S(1.36,1.30,y)); c=mx(c,pale*.9,np.exp(-((np.abs(x)-.07)**2+(y-1.535)**2+(z+.95)**2)/.0022)*.9); mane=(np.abs(x)<.035)*S(-.38,-.5,z)*((y-1.30)-(-(z+.54))*1.1>.0); c=mx(c,dk,mane*.95); c=mx(c,dk,(z>.70)*S(1.1,.95,y)); c=mx(c,dk,((y>1.76)&(np.abs(x)>.05))*1.); c=mx(c,dk*.4,((np.abs(np.abs(x)-.09)<.014)&(np.abs(y-1.536)<.014)&(np.abs(z+.953)<.016))*1.); c=mx(c,dk*.6,((np.abs(np.abs(x)-.036)<.012)&(np.abs(y-1.252)<.01)&(z<-1.255))*1.); c=mx(c,dk,(np.abs(x)<.014)*(y>1.28)*(z>-.35)*.7)
t=((z+1.05)*.75+(y-1.39)*-.66); hal=((np.abs(t)<.013)&(z<-.95)|(np.abs((z+.86)*.9+(y-1.5)*.45)<.013)&(z<-.8)&(y<1.62)&(y>1.36)); 
head=[p for p in body[8:13]]
def hd(P):
    d=None
    for f,k in head: q=f(P); d=q if d is None else sm(q,d,k)
    return d
ao=.55+.45*S(.7,1.0,y); c=c*ao[:,None]; L=[(v,n,f,c)]
def soft(parts,lo,hi,h,col,dec,var=.12): v,n,f=mesh(parts,lo,hi,h,dec); return (v,n,f,np.asarray(col)*(1+var*ns(v,22)+var*ns(v,60))[:,None]*(.6+.4*np.clip(n[:,1]*.6+.6,0,1))[:,None])
# blanket hugging the back, two straw panniers and a tied sack
def blanket(P): d=np.minimum(E(P,(0,1.03,.0),(.292,.312,.6)),9); return np.maximum(np.maximum(np.abs(d)-.012,np.abs(P[...,2]-.02)-.36),.93-P[...,1])
b=soft([(blanket,.01)],(-.36,.88,-.40),(.36,1.42,.44),.011,lin('#8e2419'),4200); vz=b[0][:,2]; st=np.floor((vz+1)*13)%4; cc=b[3].copy(); cc[st==1]*=0; cc[st==1]+=lin('#d9b45a'); cc[st==3]=cc[st==3]*0+lin('#23355f'); L.append((b[0],b[1],b[2],cc))
for s in (-1,1): 
    p=soft([(lambda P,s=s:np.maximum(E(P,(s*.43,.97,.03),(.20,.30,.36)),P[...,1]-1.16),.02),(lambda P,s=s:np.maximum(np.abs(E(P,(s*.43,.97,.03),(.205,.31,.37)))-.016,np.abs(P[...,1]-1.155)-.02),.012),(lambda P,s=s:E(P,(s*.42,1.17,-.05),(.14,.09,.14)),.03),(lambda P,s=s:E(P,(s*.44,1.17,.16),(.13,.08,.13)),.03)],(-.70 if s<0 else .16,.6,-.42),(-.16 if s<0 else .70,1.32,.48),.017,lin('#b08f56'),1500); w=.74+.34*(np.sin(p[0][:,1]*170)*np.sign(np.sin(p[0][:,2]*70))>0); up=p[0][:,1]>1.18; q=p[3]*w[:,None]; q[up]=lin('#4d7a2c')*(1+.35*ns(p[0][up],70))[:,None]; L.append((p[0],p[1],p[2],q))
L.append(soft([(lambda P:E(P,(0,1.47,.03),(.27,.15,.33)),.03),(lambda P:E(P,(0,1.49,.36),(.07,.06,.09)),.05)],(-.32,1.28,-.34),(.32,1.66,.5),.016,lin('#d3c19c'),1300))
r=soft([(lambda P:np.maximum(np.abs(E(P,(0,1.36,.03),(.285,.262,.6)))-.009,np.minimum(np.abs(P[...,2]-.17),np.abs(P[...,2]+.11))-.011),.01)],(-.32,1.2,-.16),(.32,1.66,.22),.0095,lin('#5b4426'),900); L.append(r)
def strap(P): # noseband, cheek and crown straps lying on the skin
    a=V(0,-.21,-.24); a/=np.linalg.norm(a); t=(P-V(0,1.50,-.94))@a; n=np.abs(t-.20)-.011; k=np.abs(t+.045)-.011; ck=np.maximum(np.abs((P-V(0,1.50,-.94))@V(0,a[2],-a[1])+.012)-.010,np.maximum(-.045-t,t-.20)); return np.maximum(np.abs(hd(P)-.004)-.0055,np.minimum(np.minimum(n,k),ck))
L.append(soft([(strap,.004)],(-.16,1.18,-1.22),(.16,1.74,-.78),.0075,lin('#8a2a1c'),1500,.05))
put('mule',*(lambda q:(q[0],q[1],q[2],q[3]))(join(L)))
def leg(pts,name):
    pr=[(lambda P,a=a,b=b:C(P,a[0],b[0],a[1],b[1],.85),.022) for a,b in zip(pts,pts[1:])]; pr.append((lambda P:np.maximum(C(P,(0,-.86,pts[-1][0][2]-.012),(0,-.925,pts[-1][0][2]-.03),.044,.060),-.92-P[...,1]),.008)); v,n,f=mesh(pr,(-.13,-.93,-.2),(.13,.16,.24),.0125,900); y=v[:,1]; c=hide*(1+.16*ns(v,14))[:,None]; c=mx(c,dk,S(-.35,-.5,y)*.9); c=mx(c,lin('#17120e'),(y<-.865)*1.); put(name,v,n,f,c)
leg([((0,.05,.01),.105),((0,-.16,.0),.078),((0,-.38,-.005),.050),((0,-.43,-.008),.050),((0,-.50,-.0),.034),((0,-.74,.002),.029),((0,-.79,.0),.039),((0,-.87,-.03),.037)],'fore')
leg([((0,.05,.0),.125),((0,-.14,-.035),.10),((0,-.30,.03),.062),((0,-.42,.085),.045),((0,-.47,.088),.043),((0,-.60,.06),.032),((0,-.76,.045),.030),((0,-.80,.04),.039),((0,-.87,.01),.037)],'hind')
json.dump(O,open(ROOT+'/site/beasts.json','w'),separators=(',',':'))
