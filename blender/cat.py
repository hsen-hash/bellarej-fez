# A cat as one smooth body: signed distance field -> marching cubes -> bone weights + ginger tabby colours. Faces -z, metres.
import numpy as np,json,base64
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
V=lambda *a:np.array(a,float)
J={'hips':(0,.235,.135),'spine':(0,.243,.03),'chest':(0,.236,-.085),'neck':(0,.262,-.15),'head':(0,.318,-.218)}
T=[(0,.252,.195),(0,.262,.245),(0,.258,.295),(0,.25,.345),(0,.252,.392),(0,.27,.432),(0,.3,.462)]
for i in range(6):J[f't{i}']=T[i]
for s,n in((-1,'L'),(1,'R')):
    J['fu'+n]=(s*.036,.205,-.115);J['fl'+n]=(s*.039,.128,-.088);J['fp'+n]=(s*.037,.04,-.108)
    J['hu'+n]=(s*.036,.215,.14);J['hl'+n]=(s*.046,.125,.098);J['hp'+n]=(s*.04,.072,.182)
PAR={'spine':'hips','chest':'spine','neck':'chest','head':'neck','t0':'hips',**{f't{i}':f't{i-1}' for i in range(1,6)}}
for n in'LR':PAR.update({'fu'+n:'chest','fl'+n:'fu'+n,'fp'+n:'fl'+n,'hu'+n:'hips','hl'+n:'hu'+n,'hp'+n:'hl'+n})
names=list(J)
h=.0051;lo=V(-.092,-.004,-.31);hi=V(.092,.4,.49);ax=[np.arange(lo[i],hi[i],h) for i in range(3)]
G=np.stack(np.meshgrid(*ax,indexing='ij'),-1)
def cap(P,a,b,r0,r1,sx=1):
    a,b=V(*a),V(*b);q=P-a;d=b-a;t=np.clip((q@d)/(d@d),0,1);e=q-t[...,None]*d;e=e*V(1/sx,1,1);return np.sqrt((e**2).sum(-1))-(r0+(r1-r0)*t)
def ell(P,c,r):
    r=V(*r);q=(P-V(*c));k0=np.sqrt(((q/r)**2).sum(-1));k1=np.sqrt(((q/r**2)**2).sum(-1))+1e-9;return k0*(k0-1)/k1
S=[] # (bone, function, blend)
A=lambda b,f,k=.02:S.append((b,f,k))
A('chest',lambda P:ell(P,(0,.226,-.085),(.054,.068,.085)));A('spine',lambda P:ell(P,(0,.226,.03),(.056,.06,.12)),.03);A('hips',lambda P:ell(P,(0,.226,.135),(.053,.064,.085)),.03)
A('neck',lambda P:cap(P,(0,.25,-.13),(0,.303,-.2),.047,.036),.03)
A('head',lambda P:ell(P,(0,.322,-.226),(.041,.037,.044)),.014)
for s in(-1,1):A('head',lambda P,s=s:ell(P,(s*.021,.309,-.243),(.021,.018,.022)),.012);A('head',lambda P,s=s:ell(P,(s*.0085,.303,-.2665),(.0115,.0095,.011)),.006)
A('head',lambda P:ell(P,(0,.294,-.261),(.012,.008,.012)),.006);A('head',lambda P:cap(P,(0,.33,-.248),(0,.313,-.273),.012,.0065),.01)
def ear(P,s):
    a,b=V(s*.025,.342,-.222),V(s*.036,.39,-.218);d=b-a;q=P-a;t=np.clip((q@d)/(d@d),0,1);e=q-t[...,None]*d;w=.0205*(1-t)**.8+.002
    front=np.sqrt((e[...,0]/1)**2+((e[...,2])/.42)**2+(e[...,1])**2)-w
    q2=P-(a+V(-s*.001,.006,-.0085));t2=np.clip((q2@d)/(d@d),0,.8);e2=q2-t2[...,None]*d;cut=np.sqrt(e2[...,0]**2+(e2[...,2]/.5)**2+e2[...,1]**2)-(.0155*(1-t2)**.8)
    return np.maximum(front,-cut)
for s in(-1,1):A('head',lambda P,s=s:ear(P,s),.005)
for s,n in((-1,'L'),(1,'R')):
    f=[J['fu'+n],J['fl'+n],J['fp'+n]];A('fu'+n,lambda P,f=f:cap(P,f[0],f[1],.034,.0215,.85),.018);A('fl'+n,lambda P,f=f:cap(P,f[1],f[2],.0195,.0128),.01)
    A('fp'+n,lambda P,f=f:cap(P,f[2],(f[2][0],.018,f[2][2]-.008),.0128,.0135),.008);A('fp'+n,lambda P,f=f:ell(P,(f[2][0],.0135,f[2][2]-.021),(.0165,.0128,.0215)),.007)
    g=[J['hu'+n],J['hl'+n],J['hp'+n]];A('hu'+n,lambda P,g=g:cap(P,g[0],g[1],.05,.029,.72),.022);A('hl'+n,lambda P,g=g:cap(P,g[1],g[2],.026,.0125),.012)
    A('hp'+n,lambda P,g=g:cap(P,g[2],(g[2][0],.02,.155),.012,.0125),.008);A('hp'+n,lambda P,g=g:ell(P,(g[2][0],.0135,.137),(.016,.0128,.024)),.007)
for i in range(6):A(f't{i}',lambda P,i=i:cap(P,T[i],T[i+1],.0185-.0014*i,.0171-.0014*i),.012)
def field(P,each=False):
    d=None;D=[]
    for b,f,k in S:
        v=f(P);D.append(v)
        if d is None:d=v
        else:q=np.clip(.5+.5*(d-v)/k,0,1);d=d+(v-d)*q-k*q*(1-q)
    return (d,np.stack(D,-1)) if each else d
F=field(G);v,f,_,_=marching_cubes(F,0,spacing=(h,)*3);v+=lo
# drop slivers, take smooth normals from the field
e=8e-4;n=np.stack([field(v+e*np.eye(3)[i])-field(v-e*np.eye(3)[i]) for i in range(3)],-1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];fl=(np.cross(b-a,c-a)*n[f[:,0]]).sum(1)<0;f[fl]=f[fl][:,::-1]
_,D=field(v,True);bw=np.zeros((len(v),len(names)));w=np.exp(-np.maximum(D,-.012)/.0085)
for i,(bn,_,_) in enumerate(S):bw[:,names.index(bn)]=np.maximum(bw[:,names.index(bn)],w[:,i])
x,y,z=v.T
for i,nm in enumerate(names): # legs never pull the other side
    if nm[-1]=='L' and nm[0] in'fh':bw[x>.004,i]=0
    if nm[-1]=='R' and nm[0] in'fh':bw[x<-.004,i]=0
ix=np.argsort(-bw,1)[:,:4];wt=np.take_along_axis(bw,ix,1);wt/=wt.sum(1)[:,None]
# coat
rng=np.random.default_rng(3);N=gaussian_filter(rng.normal(size=(64,64,96)),2.2);N/=N.std()
from scipy.ndimage import map_coordinates
ns=lambda s,o=0:map_coordinates(N,[(x*s+o)%60,(y*s+o*2)%60,(z*s+40)%90],order=1)
sm=lambda e0,e1,t:(lambda q:q*q*(3-2*q))(np.clip((t-e0)/(e1-e0),0,1))
base,dark,cream,pink=V(201,138,84),V(128,72,36),V(246,232,210),V(222,150,135)
main=np.array([names[i][:2] for i in ix[:,0]])
st=np.sin(z*165+ns(70)*1.5+np.abs(x)*30-y*14);body=np.isin(main,['hi','sp','ch','hu','fu','ne'])
S1=np.where(body,sm(.1,.75,st)*sm(.165,.215,y),0)
S1=np.maximum(S1,np.where(body,sm(.012,.004,np.abs(x+.002*ns(60)))*sm(.27,.283,y),0)) # dorsal line
legs=np.isin(main,['fu','fl','hu','hl']);S1=np.maximum(S1,np.where(legs,sm(.35,.85,np.sin(y*260+ns(50)*1.2))*.8*sm(.17,.14,y),0))
tl=np.array([m[0]=='t' for m in main]);S1=np.where(tl,sm(0,.6,np.sin(np.hypot(y-.25,z-.2)*150+ns(40)*.5))*.95,S1);S1=np.where(tl&(z>.44),1,S1)
hd=main=='he';S1=np.where(hd,np.maximum(sm(.2,.8,np.sin(np.abs(x)*430+ns(50)*.6))*sm(.334,.345,y)*sm(-.262,-.235,z)*.9,sm(.3,.8,np.sin((y+np.abs(x)*.5)*330))*sm(.022,.034,np.abs(x))*.75),S1)
col=base*(1+.07*ns(90,5))[:,None];col=col+(dark-col)*np.clip(S1,0,1)[:,None]
W=np.maximum.reduce([sm(.178,.16,y+.006*ns(50,9))*body*(1-legs),np.where(np.isin(main,['fp','hp']),1,0)*sm(.062,.035,y),np.where(hd,sm(.313,.303,y+.35*np.abs(x))*sm(-.225,-.25,z),0),np.where(np.isin(main,['ne','ch']),sm(-.11,-.145,z)*sm(.245,.215,y),0)])
col=col+(cream-col)*np.clip(W,0,1)[:,None]
ei=hd&(y>.349)&(n[:,2]<-.1)&(np.abs(x)>.012);col[ei]=pink*.95
no=(np.abs(x)<.0062)&(y>.3055)&(y<.3155)&(z<-.2715);col[no]=V(205,120,112)
fur=np.ones(len(v))*.8;fur[hd]=.42;fur[hd&(z<-.262)]=.14;fur[ei]=.1;fur[no]=0;fur[np.isin(main,['fp','hp'])]=.3;fur[legs]=np.minimum(fur[legs],.55);fur[tl]=1.;fur[(y<.2)&body]=1.
Q=lambda a,t:base64.b64encode(np.ascontiguousarray(a).astype(t).tobytes()).decode()
print(len(v),'verts',len(f),'tris',v.min(0),v.max(0))
json.dump(dict(names=names,parent=[names.index(PAR[k]) if k in PAR else -1 for k in names],joints=[list(J[k]) for k in names],
 pos=Q(np.round(v*20000),'<i2'),nor=Q(np.round(n*127),'i1'),col=Q(np.c_[np.clip(col,0,255),fur*255],'u1'),si=Q(ix,'u1'),sw=Q(np.round(wt*255),'u1'),idx=Q(f,'<u2')),open('../site/cat.json','w'),separators=(',',':'))
