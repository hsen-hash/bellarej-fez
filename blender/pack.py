# out/<variant>.pkl -> site/people.json (3 meshes, animation as per-vertex mean + amplitude x int8) and skin JPEGs
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import pickle, numpy as np, json, base64, sys
from PIL import Image, ImageFilter
import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
S=WORK; MH=S+'/mh/x/usr/share/makehuman/data'; SITE=ROOT+'/site/'
b64=lambda a:base64.b64encode(a.tobytes()).decode(); out={}
def raster(img,U,P,fn):
    H,W=img.shape[:2]
    for u,p in zip(U,P):
        x=u[:,0]*W-.5; y=(1-u[:,1])*H-.5; x0,x1=int(max(0,np.floor(x.min()))),int(min(W-1,np.ceil(x.max()))); y0,y1=int(max(0,np.floor(y.min()))),int(min(H-1,np.ceil(y.max())))
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d)<1e-9: continue
        a=((y[1]-y[2])*(X-x[2])+(x[2]-x[1])*(Y-y[2]))/d; b=((y[2]-y[0])*(X-x[2])+(x[0]-x[2])*(Y-y[2]))/d; c=1-a-b; m=(a>-.02)&(b>-.02)&(c>-.02)
        if m.any(): q=a[m][:,None]*p[0]+b[m][:,None]*p[1]+c[m][:,None]*p[2]; img[Y[m],X[m]]=fn(q,img[Y[m],X[m]])
sm=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
rng=np.random.default_rng(3); NG=rng.random((64,64,64)).astype(np.float32)
def noise(p,s):
    q=(p*s)%64; i=q.astype(int); f=q-i; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+NG[(i[:,0]+a)%64,(i[:,1]+b)%64,(i[:,2]+c)%64]*(f[:,0] if a else 1-f[:,0])*(f[:,1] if b else 1-f[:,1])*(f[:,2] if c else 1-f[:,2])
    return r
for name in sys.argv[1:] or ['man','elder','woman']:
    D=pickle.load(open(f'{S}/people/{name}.pkl','rb')); V=D['V']; eyes=[p for p in D['parts'] if p['kind']=='eye']; ec=np.array(eyes[0]['meta']['c']); er=eyes[0]['meta']['r']; ex,ey,ez=abs(ec[0]),ec[1],ec[2]; nk,HC=D['nk'],D['HC']
    im=np.asarray(Image.open(f'{MH}/skins/textures/{V["skin"]}.png').convert('RGB').resize((2048,2048),Image.LANCZOS)).astype(np.float32)/255
    hair=np.array((.055,.04,.035) if name!='elder' else (.62,.60,.57)); male=V['g']
    im=np.clip(im**1.08*np.array(V['tone'])*1.06,0,1)
    HV=D['hv']; tr=[];tu=[]
    for f,u in zip(D['hf'],D['hu']):
        for q in range(1,len(f)-1): tr.append(HV[[f[0],f[q],f[q+1]]]); tu.append(np.array([u[0],u[q],u[q+1]]))
    k=[i for i,p in enumerate(tr) if p[:,2].min()>nk[2]-.02 and abs(p[:,0]).max()<.13]
    front=HC[1]; mouth=ez-.066
    def paint(p,c):
        x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]; n=noise(p,900.)*.6+noise(p,2200.)*.4
        arch=ez+.0225+.0055*np.sin(np.clip((x-.012)/.045,0,1)*2.6)-.05*np.maximum(0,x-.048); th=.0042*np.clip((.064-x)/.03,.25,1)*(1 if male else .72)
        brow=sm(1.35,.5,np.abs(z-arch)/th)*sm(.009,.015,x)*sm(.062,.05,x)*(y<HC[1]-.03)*(.55+.6*n)
        lash=sm(1.32,1.12,np.hypot(x-ex,(z-ez)*1.25)/er)*(y<ey+.004)*sm(-.004,.003,z-ez)*(.55 if male else .85)
        w=np.maximum(brow,lash*.8)
        if male:
            jaw=sm(mouth+.030,mouth-.004,z)*(y<HC[1]+.022)*sm(nk[2]-.004,nk[2]+.02,z); must=sm(.0,.006,z-(mouth+.004))*sm(.026,.018,z-mouth)*sm(.036,.026,x); lips=sm(1.25,.8,np.hypot(x/.027,(z-mouth)/.0085)); side=sm(.052,.062,x)*sm(ez+.01,ez-.02,z)*(y<HC[1]+.02)
            be=np.maximum(np.maximum(jaw*sm(mouth-.012,mouth-.022,z),jaw*sm(.024,.034,x)),np.maximum(must,side*.8))*(1-lips); w=np.maximum(w,be*(.50 if name=='man' else .8)*(.45+.9*n))
        scalp=np.maximum(sm(ez+.066,ez+.078,z+.12*(y-HC[1]+.06)),sm(HC[1]+.01,HC[1]+.03,y)*sm(ez-.055,ez-.035,z)); ear=(x>.071)&(np.abs(z-ez+.012)<.036)&(y<HC[1]+.035); w=np.maximum(w,scalp*(~ear)*(.86+.3*n))
        w=np.clip(w,0,1)[:,None]; r=c*(1-w)+hair*(.7+.6*n)[:,None]*w
        if not male: l=sm(1.2,.75,np.hypot(x/.025,(z-mouth)/.008))[:,None]*(y<HC[1]-.03)[:,None]; r=r*(1-l*.55)+np.array((.46,.17,.15))*l*.55
        return r
    raster(im,[tu[i] for i in k],[tr[i] for i in k],paint)
    # one vertex buffer: weld (part, vertex, uv)
    PA=[]; K=[]; UV=[]; COL=[]; FR=[]; REST=[]; IDX=[]; base=0; boxes=[]
    for d in D['parts']:
        F,U,kd=d['F'],d['U'],d['kind']; key={}; vi=[]; uu=[]; fi=[]
        head=kd=='skin' and d['rest'][:,2].min()>nk[2]-.08
        for f,u in zip(F,U):
            r=[]
            if head and (u[:,0].min()<.62 or u[:,1].min()<.17): continue
            if kd=='skin' and not head and d['rest'][:,2].max()>.6 and u[:,1].max()>.21: continue
            for a,q in zip(f,u):
                kk=(int(a),round(q[0],4),round(q[1],4)) if kd=='skin' else int(a)
                if kk not in key: key[kk]=len(vi); vi.append(int(a)); uu.append(q)
                r.append(key[kk])
            fi.append(r)
        vi=np.array(vi); re=d['rest'][vi]; n=len(vi); col=np.full((n,3),1.); kn=np.zeros(n)
        if kd=='robe': kn[:]=1; 
        if kd=='robe' and V.get('scarf'): kn[re[:,2]>nk[2]-.028]=2
        if kd=='shoe': kn[:]=3
        if kd=='cap': kn[:]=4; col[:]=(.93,.92,.88)
        if kd=='eye':
            kn[:]=4; c=np.array(d['meta']['c']); q=(re-c)/d['meta']['r']; a=np.degrees(np.arccos(np.clip(-q[:,1],-1,1))); col[:]=(.80,.77,.73); col[a<32]=(.16,.085,.045); col[a<10]=(.01,.01,.01)
        REST.append(re); UV.append(np.array(uu)); COL.append(col); K.append(kn); FR.append(d['fr'][:,vi]); IDX.append(np.array(fi)+base); base+=n
    P=np.concatenate(FR,1); RE=np.concatenate(REST); UV=np.concatenate(UV); COL=np.concatenate(COL); K=np.concatenate(K); IDX=np.concatenate(IDX)
    P=np.concatenate([np.array([P[int(q)]*(1-q%1)+P[int(q)+1]*(q%1) for q in np.arange(16)*1.5]),P[24:]]); N=16; walk=P[:N].copy(); drift=P[N]-P[0]
    for f in range(N): walk[f]-=drift*(f/N-.5)
    P=np.concatenate([walk,P[-1:]]); P[:,:,2]-=D['zmin']
    # to y-up, facing -z
    cv=lambda q:np.stack([-q[...,0]*-1,q[...,2],q[...,1]],-1)   # (x, z, y): Blender -Y front becomes -Z
    P=cv(P); RE[:,2]-=D['zmin']; RE=cv(RE)
    nrm=[]
    pid=np.round(np.concatenate([RE,K[:,None]*0+np.repeat(np.arange(len(FR)),[f.shape[1] for f in FR])[:,None]],1),5); _,inv=np.unique(pid,axis=0,return_inverse=True); inv=inv.ravel()
    e1,e2,e3=IDX.T
    for f in range(len(P)):
        fn=np.cross(P[f][e2]-P[f][e1],P[f][e3]-P[f][e1]); a=np.zeros((inv.max()+1,3)); [np.add.at(a,inv[e],fn) for e in (e1,e2,e3)]; q=a[inv]; nrm.append(q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9))
    nrm=np.array(nrm)
    # ensure triangles face outward (cv is a reflection or not): check with the robe volume
    vol=np.einsum('ij,ij->i',P[-1][e1],np.cross(P[-1][e2],P[-1][e3])).sum(); 
    if vol<0: IDX=IDX[:,::-1]; nrm=-nrm
    # contact shading
    ao=np.zeros(len(RE)); dirs=rng.normal(size=(40,3)); dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
    for fr in (0,5,10,16):
        T=BVHTree.FromPolygons([Vector(p) for p in P[fr]],[tuple(map(int,t)) for t in IDX])
        for i in range(len(RE)):
            n=nrm[fr][i]; o=P[fr][i]+n*.006; h=w=0
            for d in dirs:
                c=d@n
                if c<=.05: continue
                w+=c; h+=c*(T.ray_cast(Vector(o),Vector(d),.35)[0] is not None)
            ao[i]+=1-h/max(w,1e-6)
    ao=np.clip(ao/4,0,1)**.85
    # texture crop: head island + hands
    sk=K==0; u=UV[sk]; hz=RE[sk][:,1]>nk[2]-D['zmin']-.08; boxs=[]; W,H=1024,1024; canvas=np.zeros((H,W,3)); place=[(0,0,1024,768),(0,768,1024,256)]; UV2=UV.copy()
    lower=RE[:,1]<.5
    for (px,py,pw,ph),m in zip(place,[sk&(RE[:,1]>nk[2]-D['zmin']-.08),sk&(RE[:,1]<=nk[2]-D['zmin']-.08)&~lower]):
        a=np.clip(UV[m].min(0)-.004,0,1); b=np.clip(UV[m].max(0)+.004,0,1); print(name,'uvbox',a,b); crop=im[int((1-b[1])*2048):int((1-a[1])*2048),int(a[0]*2048):int(b[0]*2048)]
        canvas[py:py+ph,px:px+pw]=np.asarray(Image.fromarray((np.clip(crop,0,1)*255).astype(np.uint8)).resize((pw,ph),Image.LANCZOS))/255; UV2[m,0]=(px+(UV[m,0]-a[0])/(b[0]-a[0])*pw)/W; UV2[m,1]=1-(py+(b[1]-UV[m,1])/(b[1]-a[1])*ph)/H
    m=sk&lower; K[m]=4; COL[m]=(.86,.83,.76)
    Image.fromarray((np.clip(canvas,0,1)*255).astype(np.uint8)).save(f'{SITE}skin-{name}.jpg',quality=82)
    sh=[f for f,q in zip(np.split(np.arange(len(RE)),np.cumsum([g.shape[1] for g in FR])[:-1]),D['parts']) if q['kind']=='shoe'][0]; z=P[:16][:,sh,2].mean(1); yy=P[:16][:,sh,1].min(1); dz=np.roll(z,-1)-z; st=np.argsort(yy)[:7]; stride=float(np.median(dz[st])*16); print(name,'stride',stride,np.round(yy,3))
    mean=(P.max(0)+P.min(0))/2; amp=np.maximum(np.abs(P-mean).max(0),1e-5); an=np.round((P-mean)/amp*127).astype(np.int8)
    oct_=nrm/np.abs(nrm).sum(-1,keepdims=True); ox,oz=oct_[...,0].copy(),oct_[...,2].copy(); neg=oct_[...,1]<0; sx,sz=np.where(ox>=0,1,-1),np.where(oz>=0,1,-1); ox,oz=np.where(neg,(1-abs(oz))*sx,ox),np.where(neg,(1-abs(ox))*sz,oz); no=np.round(np.stack([ox,oz],-1)*127).astype(np.int8)
    # far version: cluster onto existing vertices
    def lod(cell):
        q=np.floor(RE/cell).astype(int); keyc=np.concatenate([q,K[:,None].astype(int)],1); _,iv=np.unique(keyc,axis=0,return_inverse=True); iv=iv.ravel(); rep=np.full(iv.max()+1,-1); ce=np.zeros((iv.max()+1,3)); cn=np.zeros(iv.max()+1); np.add.at(ce,iv,RE); np.add.at(cn,iv,1); ce/=cn[:,None]; dd=np.linalg.norm(RE-ce[iv],axis=1); o=np.argsort(-dd); rep[iv[o]]=o; t=rep[iv[IDX]]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; return np.unique(t,axis=0)
    l1,l2=lod(.055),lod(.12); print(name,'verts',len(RE),'tris',len(IDX),len(l1),len(l2),'height',P[-1][:,1].max(),'front',P[-1][K==0][:,2].min())
    out[name]=dict(n=len(RE),f=len(P),rest=b64(np.round(RE*4000).astype(np.int16)),mean=b64(np.round(mean*4000).astype(np.int16)),amp=b64(np.round(amp*20000).astype(np.uint16)),an=b64(an),no=b64(no),uv=b64(np.round(np.clip(UV2,0,1)*65535).astype(np.uint16)),col=b64(np.round(np.concatenate([np.clip(COL,0,1)**1.0,ao[:,None]],1)*255).astype(np.uint8)),k=b64(K.astype(np.uint8)),i0=b64(IDX.astype(np.uint16)),i1=b64(l1.astype(np.uint16)),i2=b64(l2.astype(np.uint16)),stride=abs(stride),neck=float(nk[2]-D['zmin']),hem=float(D['hem']-D['zmin']),sw=float(D['sw']))
    json.dump(out[name],open(f'{SITE}person-{name}.json','w'),separators=(',',':'))
