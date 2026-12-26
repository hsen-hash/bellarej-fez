# The white stork, life size in metres, facing -z: lofted body, about 400 separate feathers, a skeleton with one joint for every
# finger feather. Plumage painted from scratch in numpy. -> site/stork.json, site/stork-c.webp, site/stork-n.webp
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import numpy as np, json, base64, math
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d
V=lambda *a:np.array(a,float); rng=np.random.default_rng(7); T=2048; OUT=ROOT+'/site/'
S=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((np.asarray(t,float)-a)/(b-a),0,1))
unit=lambda v:v/(np.linalg.norm(v)+1e-12)
hexa=lambda h:V(*[int(h[i:i+2],16)/255 for i in (1,3,5)])
# ---------------- body outline: z, half width, top, bottom (nose end first)
B=np.array([(-.622,.009,.030,.006),(-.612,.0150,.0365,-.001),(-.597,.0205,.0435,-.0065),(-.578,.0255,.0495,-.0105),(-.555,.0280,.0525,-.0125),(-.530,.0278,.0520,-.0120),(-.505,.0252,.0470,-.0100),(-.480,.0232,.0410,-.0100),(-.440,.0225,.0370,-.0120),(-.390,.0238,.0350,-.0160),(-.335,.0285,.0350,-.0240),(-.285,.0385,.0400,-.0370),(-.240,.0530,.0500,-.0580),(-.190,.0690,.0620,-.0800),(-.130,.0820,.0710,-.0935),(-.050,.0860,.0740,-.0930),(.050,.0800,.0690,-.0770),(.130,.0660,.0580,-.0500),(.200,.0480,.0450,-.0220),(.250,.0310,.0360,.0000),(.285,.0120,.0280,.0120)])
Z0,Z1=B[0,0],B[-1,0]
def prof(z): z=np.asarray(z,float); return [np.interp(z,ZS,q) for q in PS]
ZS=np.linspace(Z0,Z1,900); PS=[gaussian_filter1d(np.interp(ZS,B[:,0],B[:,i]),13,mode='nearest') for i in (1,2,3)]
def surf(u,z): # u 0..1 round the body, .5 along the back
    w,t,b=prof(z); a=(np.asarray(u)-.5)*2*math.pi; c=b+(t-b)*.52; s,k=np.sin(a),np.cos(a); return np.stack([w*np.sign(s)*np.abs(s)**.94,np.where(k>0,c+(t-c)*k,c+(c-b)*k),np.broadcast_to(z,np.broadcast(a,z).shape)],-1)
def girth(z): p=surf(np.linspace(0,1,64),np.full(64,z)); return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
def nor(u,z): e=1e-3; a=surf(u+e,z)-surf(u-e,z); b=surf(u,z+e)-surf(u,z-e); return unit(np.cross(b,a))
# ---------------- paint: colour, height -> normals
C=np.ones((T,T,4)); C[...,:3]=hexa('#efe8db'); HT=np.zeros((T,T)); HB=T//2
def noise1(n,s): return gaussian_filter1d(rng.normal(size=n),s,mode='wrap')*math.sqrt(s*3.5)
Nz=gaussian_filter(rng.normal(size=(512,512)),1.2,mode='wrap'); Nz/=Nz.std(); Nb=gaussian_filter(rng.normal(size=(512,512)),9,mode='wrap'); Nb/=Nb.std()
cream,white=hexa('#ece0c8'),hexa('#f6f2ea')
# body plumage: rows of overlapping feathers laid from the tail forwards
KX=T/(Z1-Z0); stamps=[]; z=Z1
while z>Z0+.012:
    g=girth(z); L=float(np.interp(z,[-.60,-.54,-.45,-.30,-.20,-.05,.28],[.010,.015,.034,.046,.052,.054,.060])); Wd=float(np.interp(z,[-.60,-.54,-.45,-.30,-.20,-.05,.28],[.0045,.006,.0065,.011,.022,.029,.030])); n=max(8,int(g/(Wd*.62))); o=rng.random()
    for i in range(n): stamps.append((z+rng.normal()*L*.10,(i+o+rng.normal()*.14)/n,L*(1+rng.normal()*.10),Wd*(1+rng.normal()*.10),g))
    z-=L*(.27 if z>-.3 else .20)
for z,u,L,Wd,g in stamps:
    ku=HB/g; l,w=L*KX,Wd*ku; h0,x0=u*HB,(z-Z0)*KX; hh=int(w*.62)+3; ll=int(l*1.12)+3; xs=np.arange(int(x0),min(T,int(x0)+ll)); ys=np.arange(int(h0)-hh,int(h0)+hh+1)
    if len(xs)<3: continue
    bend=rng.normal()*.10; t=(xs-x0)[None]/l; a=((ys-h0)[:,None]/w*2-bend*t*t*2); hair=float(np.interp(z,[-.5,-.25,-.12],[1,1,.45])); rag=Nz[(ys*3)[:,None]%512,int(rng.integers(512))][...,None][...,0] if False else Nz[(ys[:,None]*3+int(u*900))%512,(xs[None]//int(9+22*hair)+int(z*900))%512]
    ed=np.sqrt(np.clip(1-(np.clip(t,0,1.2)-.45)**2/.36,0,1))*(.75+.25*np.minimum(1,t*3)); m=np.clip((ed-np.abs(a)+rag*(.05+.11*hair))*w*.30/(1+1.0*hair),0,1)*S(-.02,.16,t); 
    if not m.any(): continue
    yi=ys%HB; ix=np.ix_(yi,xs); sh=np.clip((ed*1.16-np.abs(a))*w*.10,0,1)*S(.45,1.0,t)*(1-m)*.13; bar=np.sin((np.abs(a)*w*.55-(xs-x0)[None])*.95)*.5; f=(1+.030*rng.normal())*(1+.020*bar+.035*rag*(.4+hair))*(1-.045*np.exp(-(a/.10)**2)*(1-hair))*(1-.11*S(.55,1.05,t)*S(.35,1.0,np.abs(a)+t*.4)); base=cream+(white-cream)*np.clip(.62+.13*rng.normal(),0,1)
    C[ix+(slice(0,3),)]*=(1-sh)[...,None]; C[ix+(slice(0,3),)]=C[ix+(slice(0,3),)]*(1-m)[...,None]+(base*np.clip(f,0,1.08)[...,None])*m[...,None]; hz=2.6*(1-a*a*.8)+t*1.5+bar*.12+rag*.35*(.3+hair); HT[ix]=HT[ix]*(1-m)+(hz*(1-.35*hair))*m
# bare black skin round the eye, running to the bill; soft shading where it meets the feathers
zz=Z0+(np.arange(T)+.5)/KX; uu=(np.arange(HB)+.5)/HB; Pt=surf(uu[:,None],zz[None]); EYE=V(.0262,.0265,-.570)
d=np.stack([np.abs(Pt[...,0])-EYE[0],Pt[...,1]-EYE[1],Pt[...,2]-EYE[2]],-1); q=d[...,2]*math.cos(.42)+d[...,1]*math.sin(.42)*1; r=-d[...,2]*math.sin(.42)+d[...,1]*math.cos(.42); wob=Nz[(np.arange(HB)//3)[:,None]%512,(np.arange(T)//5)[None]%512]
k=np.sqrt((np.where(q>0,q/.0125,q/.021))**2+(r/np.where(q<0,.0062,.0066))**2)+wob*.05; m=(1-S(.86,1.06,k))*(np.abs(Pt[...,0])>.006)*(zz<-.52); C[:HB,:,:3]=C[:HB,:,:3]*(1-m)[...,None]+hexa('#15110f')*m[...,None]; HT[:HB]*=1-m
m=S(-.600,-.612,zz)[None]*.55*np.ones((HB,1)); C[:HB,:,:3]=C[:HB,:,:3]*(1-m)[...,None]+hexa('#a8281a')*m[...,None]
# single feathers, each in its own cell: x, y, w, h
CELL=dict(prim=(0,HB,232,1024),prim2=(232,HB,232,1024),sec=(464,HB,232,1024),sec2=(696,HB,232,1024),tail=(928,HB,240,1024),blk=(1168,HB,240,512),blk2=(1168,HB+512,240,512),wht=(1408,HB,240,512),wht2=(1408,HB+512,240,512),fluf=(1648,HB,200,512),fluf2=(1648,HB+512,200,512),skin=(1848,HB,200,512),plain=(1848,HB+512,200,512))
def feather(name,kind,seed):
    global rng; rng=np.random.default_rng(seed); x0,y0,w,h=CELL[name]; t=((np.arange(h)+.5)/h)[:,None]; x=((np.arange(w)+.5)/w)[None]; L=h/1024*(4.3 if kind!='fluff' else 5) # length in widths
    if kind=='prim': sh=.30-.10*t+.05*t*t; lo=.21*(1-.25*S(.30,.55,t)); hi=.60*(1-.50*S(.38,.60,t))
    elif kind=='sec': sh=.36-.03*t; lo=.29*np.ones_like(t); hi=.56*np.ones_like(t)
    elif kind=='tail': sh=.47+0*t; lo=.41*np.ones_like(t); hi=.46*np.ones_like(t)
    else: sh=.5+.03*np.sin(t*3); lo=.45*np.ones_like(t); hi=.45*np.ones_like(t)
    e={'prim':.10,'sec':.075,'tail':.10,'cov':.30,'fluff':.55}[kind]; tip=np.sqrt(np.clip(1-np.clip((t-(1-e))/e,0,1)**2,0,1)); r0=S(-.02,.10 if kind in('prim','sec','tail') else .30,t)*.55+.45; lo=lo*tip*r0; hi=hi*tip*r0
    a=x-sh; o=np.where(a<0,-a/np.maximum(lo,1e-4),a/np.maximum(hi,1e-4)); dist=np.abs(a)*w; slope=1.15 if kind!='fluff' else 2.6; bc=(np.arange(h)[:,None]-dist*slope); n=h*4; fine=noise1(n,.8); mid=noise1(n,5); bi=(bc+n//2).astype(int)%n; side=(a>0)*(n//3); bi=(bi+side)%n
    # splits where barbs have parted, starting at the edge
    cut=np.zeros_like(o)
    for s in range({'prim':7,'sec':4,'tail':3,'cov':6,'fluff':26}[kind]):
        c=rng.uniform(.18,1.0)*h; dp=rng.uniform(.12,.5) if kind!='fluff' else rng.uniform(.3,.9); ww=rng.uniform(2,6)*(1.8 if kind=='fluff' else 1); sd=rng.random()<.5; cut=np.maximum(cut,np.clip(1-np.abs(bc-c)/(ww*np.clip((o-1+dp)/dp,0,1)+1e-6),0,1)*(o>1-dp)*((a>0)==sd))
    soft={'prim':1.2,'sec':1.2,'tail':1.5,'cov':5,'fluff':9}[kind]; al=np.clip((1-o+fine[bi]*{'prim':.012,'sec':.015,'tail':.02,'cov':.07,'fluff':.20}[kind])*np.maximum(np.where(a<0,lo,hi)*w,1)/soft,0,1)*(1-np.clip(cut*1.6,0,1)); al=np.maximum(al,(dist<2.2*(1.3-t))*(t<.96)*1.); shaft=np.exp(-(dist/(2.6*(1.25-t)))**2)
    blk=name[:3] in('pri','sec','blk'); g=1+.055*fine[bi]+.05*mid[bi]
    if blk:
        base=hexa('#1b1a1c')*np.ones((h,w,3)); wear=hexa('#2c2725'); base=base+(wear-base)*(S(.72,1,t)*.45)[...,None]
        if kind in('prim','sec'): # the silver bloom on the outer web
            am=.95 if kind=='sec' else .50; fd=S(1.02,.70,o) if kind=='sec' else S(1.0,.55,o); bl=np.where(a<0,fd*S(.0,.22,o),S(.30,.02,o)*.42)*S(.18,.36,t)*S(.97 if kind=='sec' else .78,.74 if kind=='sec' else .50,t)*am*(1+.10*mid[bi]); base=base+(hexa('#a9a9ae')-base)*np.clip(bl,0,.92)[...,None]
        else: base=base+(hexa('#4a484a')-base)*(S(1,.4,o)*S(.2,.5,t)*S(1,.7,t)*.30)[...,None]
        col=base*g[...,None]; col=col*(1-.5*shaft[...,None])+hexa('#0d0c0c')*.5*shaft[...,None]
    else:
        col=(cream*.30+white*.70)*np.ones((h,w,3))*(1+(g-1)*.55)[...,None]*(1-.10*S(.6,1.05,o)*S(.4,1,t))[...,None]; col=col*(1-.16*shaft[...,None])*(1-.10*S(.45,.0,t))[...,None]
    C[y0:y0+h,x0:x0+w,:3]=np.clip(col,0,1); C[y0:y0+h,x0:x0+w,3]=al; HT[y0:y0+h,x0:x0+w]=(5.0*np.exp(-(dist/(w*.10))**1.0)*(kind!='fluff')+1.6*shaft*3+.55*fine[bi]+1.0*mid[bi]-cut*2)*np.minimum(1,al*2)
feather('prim','prim',1);feather('prim2','prim',2);feather('sec','sec',3);feather('sec2','sec',4);feather('tail','tail',5);feather('blk','cov',6);feather('blk2','cov',7);feather('wht','cov',8);feather('wht2','cov',9);feather('fluf','fluff',10);feather('fluf2','fluff',11)
x0,y0,w,h=CELL['skin']; yy,xx=np.mgrid[0:h,0:w]; sc=np.abs(np.sin(xx*math.pi/25+(yy//22%2)*math.pi/2))**.35*np.abs(np.sin(yy*math.pi/22))**.35; C[y0:y0+h,x0:x0+w,:3]=(.74+.26*sc)[...,None]*(1+.05*Nb[:h,:w])[...,None]; C[y0:y0+h,x0:x0+w,3]=1; HT[y0:y0+h,x0:x0+w]=sc*2.2
x0,y0,w,h=CELL['plain']; st=Nz[(yy//14)%512,(xx*2)%512]; C[y0:y0+h,x0:x0+w,:3]=(.95+.025*Nb[:h,:w]+.022*st)[...,None]; C[y0:y0+h,x0:x0+w,3]=1; HT[y0:y0+h,x0:x0+w]=st*.25
# spread colour under the transparent edges so that no pale fringe appears when the picture shrinks
for n,(x0,y0,w,h) in CELL.items():
    q=C[y0:y0+h,x0:x0+w]; a=q[...,3:]; 
    if a.min()<1:
        c=q[...,:3]*a; k=a.copy(); 
        for s in (2,6,18,50): c=c+gaussian_filter(q[...,:3]*a,(s,s,0))*1e-2**(s>2); k=k+gaussian_filter(a,(s,s,0))*1e-2**(s>2)
        q[...,:3]=np.where(a>.6,q[...,:3],c/np.maximum(k,1e-6))
gy=np.empty_like(HT); gx=np.empty_like(HT)
for sl in (slice(0,HB),slice(HB,T)): gy[sl],gx[sl]=np.gradient(gaussian_filter(HT[sl],.7))
N=np.stack([-gx*.55,-gy*.55,np.ones_like(gx)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
Image.fromarray((np.clip(C,0,1)*255+.5).astype('u1'),'RGBA').save(OUT+'stork-c.webp',quality=84,method=6,exact=True); Image.fromarray(((N*.5+.5)*255+.5).astype('u1')).save(OUT+'stork-n.webp',quality=80,method=6)
# ---------------- skeleton (rest pose: gliding)
rng=np.random.default_rng(12); BN=[];BP=[];PA=[]
def bone(n,p,par): BN.append(n);BP.append(V(*p));PA.append(BN.index(par) if par else -1)
bone('body',(0,0,0),None);bone('n1',(0,.0,-.215),'body');bone('n2',(0,.006,-.345),'n1');bone('head',(0,.015,-.500),'n2');bone('jaw',(0,.012,-.590),'head');bone('tail',(0,.030,.215),'body')
for s,k in((-1,'L'),(1,'R')): bone('leg'+k,(s*.036,-.045,.150),'body');bone('foot'+k,(s*.034,-.050,.550),'leg'+k)
SH,EL,WR,HA=V(.058,.040,-.115),V(.225,.050,-.040),V(.450,.052,-.135),V(.565,.050,-.118)
PANG=np.radians([9,15,21,28,36,44,52,60,68,75,81]); PLEN=[.285,.300,.320,.345,.372,.396,.412,.420,.412,.385,.340]
PR=[WR+(HA-WR)*(i/10)**.92+V(0,0,.012) for i in range(11)]
for s,k in((-1,'L'),(1,'R')):
    m=V(s,1,1); bone('sh'+k,SH*m,'body');bone('el'+k,EL*m,'sh'+k);bone('wr'+k,WR*m,'el'+k)
    for i in range(11): bone(f'p{i}{k}',PR[i]*m,'wr'+k)
ix=BN.index
def build(q): # q 0 for the player's bird, 1 for the flock
    P,Nn,UV,CO,SI,SW,AX,F=[],[],[],[],[],[],[],[]; cnt=[0]
    def add(p,n,uv,col,w,ax,f,mir=False):
        for s in ((1,-1) if mir else (1,)):
            M=V(s,1,1); ff=np.asarray(f); ff=ff if s>0 else ff[:,::-1]; k='R' if s>0 else 'L'; P.append(p*M);Nn.append(n*M);UV.append(uv);CO.append(np.broadcast_to(col,(len(p),3)));AX.append(ax); si=np.zeros((len(p),4),int);sw=np.zeros((len(p),4)); W=w(p) if callable(w) else w
            for j,(b,v) in enumerate(W[:4]): si[:,j]=ix(b+k if b in SIDE else b); sw[:,j]=v
            sw/=np.maximum(sw.sum(1,keepdims=True),1e-9); SI.append(si);SW.append(sw);F.append(ff+cnt[0]); cnt[0]+=len(p)
    SIDE={'sh','el','wr','leg','foot'}|{f'p{i}' for i in range(11)}
    def grid(nu,nv,wrap=False): f=[]; [f.extend([(i*nv+j,i*nv+j+1,(i+1)*nv+j),(i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j)]) for i in range(nu-1) for j in range(nv-1)]; return np.array(f)
    def fix(p,n,f): # wind faces to agree with the normals
        c=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); b=(c*(n[f[:,0]]+n[f[:,1]]+n[f[:,2]])).sum(1)<0; f=f.copy(); f[b]=f[b][:,::-1]; return f
    def bodyw(p): z=p[:,2]; h=S(-.47,-.515,z); b=S(-.31,-.385,z)*(1-h); a=S(-.17,-.265,z)*(1-b-h); return [('head',h),('n2',b),('n1',a),('body',1-a-b-h)]
    # body, neck and head
    nz,nu=([64,38],[29,19])[0][q],([64,38],[29,19])[1][q]; zs=np.interp(np.linspace(0,1,nz),[0,.30,.42,1],[Z0,-.51,-.42,Z1]); us=np.linspace(0,1,nu); p=np.array([surf(us,np.full(nu,z)) for z in zs]).reshape(-1,3); n=np.array([[nor(u,z) for u in us] for z in zs]).reshape(-1,3); uv=np.array([[((z-Z0)*KX/T),u*HB/T] for z in zs for u in us]); ao=.80+.20*S(-.09,.03,p[:,1]); ao=ao*(1-.10*S(.5,1,-n[:,1])); add(p,n,uv,np.stack([ao,ao*.985,ao*.955],1),bodyw,np.zeros((len(p),2)),fix(p,n,grid(nz,nu)))
    # tubes with any cross-section: bill, legs, toes
    def tube(cs,rx,ry,cell,col,w,ns=10,mir=False,vs=4,fl=None):
        cs=np.array(cs,float); m=len(cs); p=[];n=[];uv=[]; x0,y0,cw,ch=CELL[cell]; Ln=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(cs,axis=0),axis=1))]); Ln/=Ln[-1]
        for i in range(m):
            t=unit(cs[min(i+1,m-1)]-cs[max(i-1,0)]); sx=unit(np.cross(V(0,1,0),t)); up=np.cross(t,sx)
            for j in range(ns+1): a=j/ns*2*math.pi; c,s=math.cos(a),math.sin(a); o=sx*c*rx[i]+up*s*ry[i]*(1 if fl is None else (1 if s>0 else fl)); p.append(cs[i]+o); n.append(unit(sx*c/max(rx[i],1e-4)+up*s/max(ry[i],1e-4))); uv.append(((x0+4+(cw-8)*j/ns)/T,(y0+4+(ch-8)*((Ln[i]*vs)%1 if vs!=1 else Ln[i]))/T))
        p,n,uv=map(np.array,(p,n,uv)); col=np.asarray(col); col=np.repeat(col,ns+1,0) if col.ndim==2 else col; add(p,n,uv,col,w,np.zeros((len(p),2)),fix(p,n,grid(m,ns+1)),mir)
    lin=lambda c:np.asarray(c)**1. ; ns=(14,8)[q]; m=(12,6)[q]; t=np.linspace(0,1,m); red,dark,tipc=hexa('#cf3720'),hexa('#8e1d14'),hexa('#dd6a3a')
    zb=-.592-.192*t; top=.0400-.0265*t+.0035*np.sin(t*math.pi); gap=.0135-.0035*t; bot=-.0040+.0125*t-.0012*np.sin(t*math.pi); wd=.0138*(1-t)**.80+.0012
    cu=(top+gap)/2; cl=(gap+bot)/2; mix=lambda a,b,k:a+(b-a)*np.asarray(k)[:,None]
    tube(np.stack([0*t,cu,zb],1),wd,(top-gap)/2+.0003,'plain',mix(mix(dark*np.ones((m,1)),red,S(.0,.25,t)),tipc,S(.75,1,t)*.6),[('head',1)],ns,vs=1)
    tube(np.stack([0*t,cl-.0006,zb*.997],1),wd*.90,(gap-bot)/2-.0002,'plain',mix(mix(dark*.8*np.ones((m,1)),red*.93,S(.05,.35,t)),tipc,S(.75,1,t)*.5),[('jaw',1)],ns,vs=1)
    for s in((1,) if q else (1,)): # nostril slit
        tube([(.0098,.0305,-.612),(.0084,.0287,-.622),(.0072,.0268,-.632)],[.0012,.0022,.0010],[.0010,.0015,.0008],'plain',hexa('#3a0c08'),[('head',1)],6,True,1)
    # eye: a dark wet bead
    a=np.linspace(0,math.pi*.5,(5,3)[q]); b=np.linspace(0,2*math.pi,(13,8)[q]); ax=unit(V(1,.12,-.25)); e1=unit(np.cross(V(0,1,0),ax)); e2=np.cross(ax,e1); n=np.array([ax*math.cos(i)+(e1*math.cos(j)+e2*math.sin(j))*math.sin(i) for i in a for j in b]); c=EYE-ax*.0022-V(.0004,0,0); r=np.array([.35+1.0*(math.sin(i)>.75)*(math.sin(i)<.97) for i in a for j in b]); x0,y0,w,h=CELL['plain']; add(c+n*.0052,n,np.tile([(x0+w/2)/T,(y0+h/2)/T],(len(n),1)),hexa('#120d0a')*r[:,None]+hexa('#000000'),[('head',1)],np.stack([np.zeros(len(n)),np.full(len(n),-1.)],1),fix(n,n,grid(len(a),len(b))),True)
    # legs: feathered thigh, knobbed ankle, bundled toes
    leg=hexa('#c23a26'); pale=hexa('#d8897a'); kk=[0,.12,.24,.36,.44,.48,.52,.60,.75,.90,.97,1]; kk=kk[::(1,2)[q]] if q else kk; yl=lambda z:-.045-.012*(z-.15)/.4; lz=[.15+.41*k for k in kk]; r=[.0068+.0050*math.exp(-((k-.48)/.045)**2)+.0028*math.exp(-((k-1)/.05)**2) for k in kk]
    tube([(.036-.002*k,yl(z)-.004*math.exp(-((k-.48)/.05)**2),z) for k,z in zip(kk,lz)],r,[v*1.12 for v in r],'skin',np.array([leg+(pale-leg)*(.30+.25*math.sin(k*23)) for k in kk]),lambda p:(lambda s:[('leg',1-s),('foot',s)])(S(.52,.58,p[:,2])),(9,6)[q],True,5)
    for dx,l,dy in((-.010,.062,-.004),(.000,.072,-.007),(.010,.060,-.004),(.001,-.016,.008)): tube([(.034+dx*.3,-.058,.556),(.034+dx,-.060+dy*.5,.556+l*.5),(.034+dx*1.25,-.058+dy,.556+l)],[.0050,.0040,.0022],[.0052,.0042,.0022],'skin',np.array([leg,leg*.92,hexa('#5a2a20')]),[('foot',1)],(7,4)[q],True,2)
    v=np.array([(.032,-.059,.560),(.024,-.061,.592),(.034,-.063,.600),(.045,-.061,.592)]); n=np.tile(V(0,1,0),(4,1)); x0,y0,w,h=CELL['skin']; add(v,n,np.array([((x0+20+i*30)/T,(y0+40)/T) for i in range(4)]),leg*.85,[('foot',1)],np.zeros((4,2)),np.array([(0,1,2),(0,2,3)]),True)
    # one feather: root, direction, which way its face looks, length, width, bend along its length
    def fea(root,d,up,l,w,cell,wt,seg=4,curve=0.,roll=0.,tint=1.,flex=0.,cam=.10,seed=None,sweep=0.,flip=False,mir=True):
        d=unit(np.asarray(d,float)); up=unit(np.asarray(up,float)-d*np.dot(up,d)); sd=np.cross(up,d) # towards the inner web on the right wing
        c,s=math.cos(roll),math.sin(roll); sd,up=sd*c+up*s,up*c-sd*s; x0,y0,cw,ch=CELL[cell]; p=[];n=[];uv=[];ax=[]; seed=(.05+.95*rng.random()) if flex>.12 else 0.
        for i in range(seg+1):
            t=i/seg; m_=root+d*l*t+up*curve*l*t*t+sd*sweep*l*t*t; sl=unit(up-d*2*curve*t)
            for a in(-.5,0,.5): p.append(m_+sd*a*w-sl*cam*w*(a*a*4)*.5); n.append(unit(sl+sd*a*cam*3)); uv.append(((x0+1.5+(cw-3)*(.5+(-a if flip else a)))/T,(y0+1.5+(ch-3)*t)/T)); ax.append((flex*t*t,seed))
        p,n,uv,ax=map(np.array,(p,n,uv,ax)); f=grid(seg+1,3); add(p,n,uv,np.asarray(tint)*np.ones(3),wt,ax,fix(p,n,f),mir)
    # ---- wing
    LE=lambda x:np.interp(x,[.02,.10,.22,.34,.45,.52,.57,.603],[-.150,-.168,-.168,-.166,-.170,-.162,-.144,-.118]); xs_=np.array([.02,.10,.18,.26,.34,.42,.48,.54,.585]); top_=lambda x:.040+.010*np.sin(np.clip(x/.5,0,1)*math.pi)
    def armw(x): x=float(x); a=1-S(.185,.265,x); w_=S(.415,.485,x); b=S(.10,.035,x)*.75; return [('body',a*b),('sh',a*(1-b)),('el',max(0,1-a-w_)),('wr',w_)]
    def armv(p): x=p[:,0]; a=1-S(.185,.265,x); w_=S(.415,.485,x); b=S(.10,.035,x)*.75; return [('body',a*b),('sh',a*(1-b)),('el',np.maximum(0,1-a-w_)),('wr',w_)]
    chord=lambda x:np.interp(x,[.02,.3,.45,.56,.603],[.200,.180,.130,.066,.008]); th=lambda x:np.interp(x,[.02,.12,.3,.45,.56,.603],[.044,.034,.025,.018,.010,.001])
    nx,na=((17,17),(9,11))[q]; aa=np.linspace(0,1,na); p=[];uv=[]
    prof_=lambda c:(1.48*math.sqrt(c)-.63*c-1.76*c*c+1.42*c**3-.51*c**4)*1.0
    for x in .02+.583*np.linspace(0,1,nx)**.85:
        for a in aa: # round the aerofoil: tail edge, top, nose, underside
            c=(1-math.cos((1-a*2 if a<.5 else a*2-1)*math.pi/2)); h=prof_(c)*th(x)*(1.0 if a<.5 else -.42); p.append((x,top_(x)+h-.004,LE(x)+c*chord(x))); uv.append(((.12+(c*chord(x)+.0)*KX*1.0/T+.42),(.5+(x-.3)*.9)*HB/T))
    p,uv=np.array(p),np.array(uv); G=p.reshape(nx,na,3); n=np.cross(np.gradient(G,axis=1).reshape(-1,3),np.gradient(G,axis=0).reshape(-1,3)); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; n=n if n.reshape(nx,na,3)[nx//2,na//4,1]>0 else -n; add(p,n,uv,V(.98,.965,.935)*np.where(n[:,1]>-.2,1,.92)[:,None],armv,np.zeros((len(p),2)),fix(p,n,grid(nx,na)),True)
    seg=(9,4)[q]; up=V(0,1,0); dirz=lambda a:V(math.sin(a),0,math.cos(a))
    for i in range(18): # secondaries, the inner ones lying on top
        k=i/17; x=.075+.375*k; z0=np.interp(x,[.07,.22,.45],[-.055,-.045,-.110]); a=math.radians(-3+13*k**1.5); l=np.interp(k,[0,.15,.6,1],[.235,.262,.272,.285])*(1+rng.normal()*.012); fea(V(x,top_(x)-.006-.0022*k-.0005*i,z0),dirz(a),up,l,.058,('sec','sec2')[i%2],armw(x),seg,-.045,-.12,1+rng.normal()*.05,.45,.16)
    for i in range(5): # tertials, black, folded against the back
        fea(V(.070-.008*i,.052+.0022*i,-.060+.004*i),dirz(math.radians(-5-1.5*i)),up,.215-.012*i,.058,('blk','blk2')[i%2],[('sh',.5+.05*i),('body',.5-.05*i)],(6,3)[q],-.05,-.10,1.05,.1,.2)
    for i in range(11):
        fea(PR[i]+V(0,-.0010*i,0),dirz(PANG[i]),up,PLEN[i],.062-.0010*i,('prim','prim2')[i%2],[(f'p{i}',1)],(12,6)[q],-.02+.012*i/10,-.14,1+rng.normal()*.05,1.,.14,None,.035)
    for i in range(19): k=i/18; x=.080+.375*k; z0=np.interp(x,[.07,.22,.45],[-.062,-.058,-.112]); fea(V(x,top_(x)+.0060-.0004*i,z0),dirz(math.radians(-3+13*k**1.5)),up,.128*(1+rng.normal()*.03),.046,('blk','blk2')[i%2],armw(x),(4,2)[q],-.07,-.10,1+rng.normal()*.08,.05,.22)
    for i in range(10): r=PR[i]; w_=[('wr',.55),(f'p{i}',.45)]; fea(r+V(-.004,.0062-.0004*i,-.010),dirz(PANG[i]*.96+.02),up,.120+.003*i,.040,('blk','blk2')[i%2],w_,(4,2)[q],-.05,-.10,1+rng.normal()*.08,.05,.22)
    for i in range(3): fea(V(.462+.012*i,.0585-.001*i,-.140+.004*i),dirz(math.radians(54+6*i)),up,.115-.016*i,.026,('blk','blk2')[i%2],[('wr',1)],(4,2)[q],-.03,-.1,1.1,.0,.2)
    # white shoulder: rows from the trailing row forwards; each row overlaps the one behind
    rows=[(.50,.066,.040,.0250),(.34,.062,.036,.0235),(.19,.050,.032,.0225),(.075,.038,.027,.0205)]
    for j,(c,l,w,sp) in enumerate(rows if not q else rows[:3]):
        for x in np.arange(.035+.4*sp*(j%2),.555,sp*(1.0 if not q else 1.5)):
            xx=x+rng.normal()*.002; ck=c*chord(xx); y=top_(xx)+prof_(c)*th(xx)-.0015; hand=S(.43,.50,xx); fea(V(xx,y,LE(xx)+ck-.012),dirz(math.radians(-2+10*xx+hand*38)),V(0,1,-.10),l*(1-.38*hand)*(1+rng.normal()*.06),w*(1-.25*hand)*(1 if not q else 1.4),('wht','wht2')[int(rng.integers(2))],armw(xx),(3,2)[q],-.12-.10*(3-j)*.3,rng.normal()*.05,V(1,.985,.955)*(1+rng.normal()*.022),.0,.30)
    # underside: pale lining, then black
    for j,(c,l,w,sp) in enumerate([(.62,.086,.042,.027),(.40,.070,.038,.026),(.18,.056,.034,.025)] if not q else [(.60,.090,.055,.040),(.28,.080,.050,.040)]):
        for x in np.arange(.045+.4*sp*(j%2),.555,sp): ck=c*chord(x); hand=S(.43,.50,x); y=top_(x)-prof_(c)*th(x)*.42-.005; fea(V(x,y,LE(x)+ck-.010),dirz(math.radians(-2+10*x+hand*36)),V(0,-1,-.05),l*(1-.40*hand)*(1+rng.normal()*.06),w*(1-.2*hand),('wht','wht2')[int(rng.integers(2))],armw(x),(3,2)[q],-.05,rng.normal()*.05,V(.97,.95,.915)*(1+rng.normal()*.02),0,.3)
    for i in range(17): k=i/16; x=.085+.36*k; z0=np.interp(x,[.07,.22,.45],[-.045,-.040,-.100]); fea(V(x,top_(x)-.0135,z0),dirz(math.radians(-3+13*k**1.5)),V(0,-1,0),.110,.044,('blk','blk2')[i%2],armw(x),2,-.0,.08,.75,.05,.15)
    # shoulder feathers bridging back and wing
    for j in range(3):
        for i in range(7): z=-.150+.030*i+.012*j; u=.5+.055+.040*j; p0=surf(u,z); fea(p0+V(.002,.003+.002*(2-j),0),V(.18+.12*j,-.02,1),V(.35+.2*j,1,0),.088,.040,('wht','wht2')[(i+j)%2],[('body',.80-.22*j),('sh',.20+.22*j)],(3,2)[q],-.10,0,V(1,.985,.95)*(1+rng.normal()*.02),0,.30)
    # tail: twelve white feathers in a fan, and the loose feathers above and below its root
    for i in range(6): a=math.radians(3+4.6*i); fea(V(.004+.0045*i,.030-.0016*i,.225-.003*i),dirz(a)+V(0,-.05,0),up,.170-.003*i,.050,'tail',[('tail',1)],(6,3)[q],-.05,-.08,V(.99,.975,.945)*(1+rng.normal()*.02),.15,.18,flip=True)
    # loose body feathers lifting off the outline: long and hairy on neck and breast
    nf=(430,120)[q]
    for i in range(nf):
        z=float(np.interp(rng.random(),[0,.16,.46,.62,1],[-.505,-.42,-.20,-.10,.262])); u=rng.random(); 
        if z<-.15 and rng.random()<.55: u=(rng.normal()*.16)%1
        if -.16<z<.05 and .30<u<.70: u=(rng.normal()*.15)%1
        nk=float(1-S(-.27,-.16,z)); pp=surf(u,z); n=nor(u,z); e=1e-3; d=unit(surf(u,z+e)-surf(u,z)); l=.040+.022*rng.random()+.012*nk*(z>-.38); w=.022*(1-nk)+.0105*nk; g_=float(1-.16*S(.0,-.06,pp[1])); W_=bodyw(pp[None]); fea(pp-n*.0015,d+n*(.10+.10*rng.random())+V(0,-.10*nk*(u<.25 or u>.75),0),n,l,w*(1,1.5)[q],('fluf','fluf2')[i%2],[(b,float(v[0])) for b,v in W_] if z<.2 else [('body',.5),('tail',.5)],2,-.14,rng.normal()*.12,V(1,.982,.945)*g_*(1+rng.normal()*.025),0,.5,mir=False)
    for i in range((26,10)[q]): # feathered thighs
        z=.115+.085*rng.random(); a=rng.random()*2*math.pi; o=V(math.cos(a),math.sin(a),0); fea(V(.036,yl(z)+.002,z)+o*.016*(1-(z-.115)/.12),V(0,-.02,1)-o*.12,o,.062,.026,('fluf','fluf2')[i%2],[('leg',.8),('body',.2)],2,-.10,0,V(.95,.93,.89),0,.5)
    r=[np.concatenate(x) for x in (P,Nn,UV,CO,SI,SW,AX,F)]; print('lod',q,len(r[0]),'verts',len(r[7]),'faces'); return r
b64=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode(); J=dict(names=BN,parent=PA,joints=[[round(float(x),4) for x in p] for p in BP],lod=[])
for q in (0,1):
    p,n,uv,c,si,sw,ax,f=build(q); assert np.isfinite(p).all() and np.isfinite(n).all() and len(p)<65536 and np.abs(p).max()<1.2
    w=np.round(sw*255).astype(int); w[np.arange(len(w)),w.argmax(1)]+=255-w.sum(1); J['lod'].append([b64(np.round(p*27000).astype('<i2')),b64(np.round(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)*127).astype('i1')),b64(np.round(uv*65535).astype('<u2')),b64(np.round(np.clip(c,0,1)*255).astype('u1')),b64(si.astype('u1')),b64(w.astype('u1')),b64(np.round(ax*127).astype('i1')),b64(f.astype('<u2'))])
json.dump(J,open(OUT+'stork.json','w'),separators=(',',':'))
