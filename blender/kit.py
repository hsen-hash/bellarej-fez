# The building kit of the medina: every piece is real geometry with scanned materials and baked contact shading.
# x along the wall, y up, z out into the lane; z<0 is inside the wall. python3 kit.py -> site/kit.json, preview renders
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import numpy as np, math, json, base64, sys, time
import bpy
from mathutils import Vector; from mathutils.bvhtree import BVHTree; from mathutils.geometry import tessellate_polygon
MAT={n:i for i,n in enumerate('ochre white grey ruin cobble marble planks light cedar zelA zelB stucco leather linen reed gtile brass iron pise rugA rugB clay scrollB scrollG scale script leaf bloom glaze'.split())}
W=(1,1,1); rng=np.random.default_rng(7); lin=lambda h:tuple(((int(h[i:i+2],16)/255)**2.2) for i in (1,3,5))
class Kit:
    def __init__(s,q=0): s.q=q; s.V=[]; s.N=[]; s.U=[]; s.C=[]; s.L=[]; s.F=[]; s.k=0; s.T=[np.eye(4)]
    def push(s,x=0,y=0,z=0,ry=0,rx=0,rz=0,sc=1):
        c,q=math.cos(ry),math.sin(ry); A=np.array([[c,0,q,0],[0,1,0,0],[-q,0,c,0],[0,0,0,1.]]); c,q=math.cos(rx),math.sin(rx); B=np.array([[1,0,0,0],[0,c,-q,0],[0,q,c,0],[0,0,0,1.]]); c,q=math.cos(rz),math.sin(rz); D=np.array([[c,-q,0,0],[q,c,0,0],[0,0,1,0],[0,0,0,1.]]); M=A@B@D; M[:3,:3]*=sc; M[:3,3]=(x,y,z); s.T.append(s.T[-1]@M); return s
    def pop(s): s.T.pop()
    def add(s,P,uv,m,c=W,N=None,g=0,F=None):
        M=s.T[-1]; P=np.asarray(P,float)@M[:3,:3].T+M[:3,3]; n=len(P)
        F=F or [(0,i,i+1) for i in range(1,n-1)]
        if N is None:
            nn=np.zeros(3)
            for a,b,d in F: nn+=np.cross(P[b]-P[a],P[d]-P[a])
            N=np.tile(nn/max(np.linalg.norm(nn),1e-12),(n,1))
        else: N=np.asarray(N,float)@M[:3,:3].T; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        s.V.append(P); s.N.append(N); s.U.append(np.asarray(uv,float)); s.C.append(np.tile((*c,g),(n,1))); s.L.append(np.full(n,MAT[m])); s.F+=[(a+s.k,b+s.k,d+s.k) for a,b,d in F]; s.k+=n
    def quad(s,a,b,c,d,m,col=W,uv=None,g=0,sub=1.1):
        P=[np.array(q,float) for q in (a,b,c,d)]; L=np.linalg.norm(P[1]-P[0]); H=np.linalg.norm(P[3]-P[0]); nx=max(1,int(L/sub)) if s.q==0 else 1; ny=max(1,int(H/sub)) if s.q==0 else 1
        if uv is None:
            n=np.abs(np.cross(P[1]-P[0],P[3]-P[0])); ax=int(np.argmax(n)); ix=[(2,1),(0,2),(0,1)][ax]; uv=[(p[ix[0]],p[ix[1]]) for p in P]
        uv=[np.array(q,float) for q in uv]
        if nx*ny==1: return s.add(P,uv,m,col,g=g)
        bl=lambda A,u,v:(A[0]*(1-u)+A[1]*u)*(1-v)+(A[3]*(1-u)+A[2]*u)*v
        pt=[bl(P,i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]; ut=[bl(uv,i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]; F=[]
        for j in range(ny):
            for i in range(nx): q=j*(nx+1)+i; F+=[(q,q+1,q+nx+2),(q,q+nx+2,q+nx+1)]
        s.add(pt,ut,m,col,F=F,g=g)
    def box(s,x0,x1,y0,y1,z0,z1,m,col=W,skip='',swap=False,g=0):
        A=lambda *q:s.quad(*q,m,col,g=g) if not swap else s.quad(*q,m,col,uv=[(p[1],p[0]+p[2]) for p in q],g=g)
        if 'f' not in skip: A((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))
        if 'b' not in skip: A((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0))
        if 'r' not in skip: A((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1))
        if 'l' not in skip: A((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0))
        if 't' not in skip: A((x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0))
        if 'd' not in skip: A((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1))
    def lathe(s,prof,m,col=W,seg=14,cap=True,g=0,sx=1,sz=1,cols=None,a0=0,a1=2*math.pi):
        seg=max(4,[seg,seg*5//9,seg//3][s.q]); prof=[p for i,p in enumerate(prof)] if s.q<2 or len(prof)<5 else prof[::2]+([prof[-1]] if len(prof)%2==0 else [])
        cs=cols; P=np.array(prof,float); d=np.gradient(P,axis=0) if len(P)>1 else P
        for j in range(len(P)-1):
            r0,y0=P[j]; r1,y1=P[j+1]; pts=[];uv=[];nr=[]
            for i in range(seg+1):
                a=a0+(a1-a0)*i/seg; c,q=math.cos(a),math.sin(a)
                for (r,y,t) in ((r0,y0,d[j]),(r1,y1,d[j+1])): pts.append((r*c*sx,y,r*q*sz)); uv.append((a*max(r0,r1,.05),y+r*.5)); nr.append((t[1]*c,-t[0],t[1]*q))
            F=[]
            for i in range(seg): k=i*2; F+=[(k,k+1,k+3),(k,k+3,k+2)]
            s.add(pts,uv,m,cs[j] if cs else col,N=nr,F=F,g=g)
    def poly(s,outer,z,m,col=W,holes=(),back=False,uv=None):
        L=[[Vector((x,y,0)) for x,y in outer]]+[[Vector((x,y,0)) for x,y in h] for h in holes]; T=tessellate_polygon(L); P=[(v.x,v.y,z) for l in L for v in l]; F=[]
        for a,b,c in T:
            A,B,C=P[a],P[b],P[c]; o=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]); F.append((a,b,c) if (o>0)!=back else (a,c,b))
        s.add(P,uv or [(p[0],p[1]) for p in P],m,col,F=F,N=[(0,0,-1 if back else 1)]*len(P))
    def strip(s,A,B,m,col=W,flip=False,smooth=True,g=0,vs=1): # surface between two equal-length 3-D polylines
        A=np.array(A,float);B=np.array(B,float); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))]); w=np.linalg.norm(A-B,axis=1).mean()
        P=np.empty((len(A)*2,3)); P[0::2]=A;P[1::2]=B; uv=[q for t in l for q in ((t,0),(t,w*vs))]; F=[]
        for i in range(len(A)-1): k=2*i; F+=[(k,k+2,k+3),(k,k+3,k+1)] if not flip else [(k,k+3,k+2),(k,k+1,k+3)]
        N=np.zeros_like(P)
        for a,b,c in F: n=np.cross(P[b]-P[a],P[c]-P[a]); N[[a,b,c]]+=n
        if smooth: s.add(P,uv,m,col,N=N,F=F,g=g)
        else:
            for a,b in zip(F[::2],F[1::2]): ids=[a[0],a[1],a[2],b[2]] if not flip else [a[0],b[1],a[1],a[2]]; s.add(P[ids],[uv[i] for i in ids],m,col,g=g)
    def tube(s,pts,r,m,col=W,seg=6):
        if s.q==2: seg=3
        elif s.q==1: seg=4
        pts=np.array(pts,float); R=[]
        for i,p in enumerate(pts):
            t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; t/=np.linalg.norm(t); u=np.cross(t,(0,0,1.) if abs(t[2])<.9 else (0,1.,0)); u/=np.linalg.norm(u); v=np.cross(t,u); rr=r[i] if hasattr(r,'__len__') else r; R.append([p+rr*(math.cos(a)*u+math.sin(a)*v) for a in np.linspace(0,2*math.pi,seg+1)])
        for i in range(len(R)-1): s.strip(R[i],R[i+1],m,col,flip=True)
    def bake(s,ground=True,rays=40,dist=1.2):
        V=np.concatenate(s.V);N=np.concatenate(s.N); C=np.concatenate(s.C); F=[tuple(map(int,f)) for f in s.F]; n0=len(V); VV=[Vector(p) for p in V]
        if ground: VV+=[Vector(p) for p in ((-20,-.002,-20),(20,-.002,-20),(20,-.002,20),(-20,-.002,20))]; F=F+[(n0,n0+1,n0+2),(n0,n0+2,n0+3)]
        T=BVHTree.FromPolygons(VV,F); D=np.random.default_rng(1).normal(size=(rays,3)); D/=np.linalg.norm(D,axis=1,keepdims=True); ao=np.ones(n0); key={}
        for i in range(n0):
            k=(tuple(np.round(V[i],3)),tuple(np.round(N[i],1)))
            if k in key: ao[i]=key[k]; continue
            o=Vector(V[i]+N[i]*.004); w=h=0
            for d in D:
                c=float(d@N[i]); q=d
                if c<0: q=-d; c=-c
                if c<.08: continue
                r=T.ray_cast(o,Vector(q),dist)[3]; w+=c; h+=c*(0 if r is None else 1-(r/dist)**1.5)
            ao[i]=key[k]=1-h/w if w else 1
        FF=np.array(s.F); ar=np.linalg.norm(np.cross(V[FF[:,1]]-V[FF[:,0]],V[FF[:,2]]-V[FF[:,0]]),axis=1)/2; BIG=np.zeros(n0,bool); BIG[FF[(ar>.12)&(np.abs(N[FF[:,0]]).max(1)>.99)].ravel()]=1; BIG&=np.concatenate(s.C)[:,3]<.01; ao[BIG]=np.maximum(ao[BIG],1-(1-ao[BIG])*.5)
        return V,N,np.concatenate(s.U),C,np.concatenate(s.L),np.array(s.F),np.clip(ao,0,1)
# ---------------- shapes
def arch(xc,y0,w,h,n=22,kind='shoe'): # open polyline from the left foot, over the crown, to the right foot
    r=w*.5*(1.13 if kind=='shoe' else 1.0); cy=y0+h-r*(1.12 if kind=='shoe' else 1.18); a0=math.acos(min(1,w*.5/r)); L=[(xc-w/2,y0)]
    for i in range(n+1):
        a=math.pi+a0-(math.pi+2*a0)*i/n; x=math.cos(a)*r; y=math.sin(a)*r; pt=(1.12 if kind=='shoe' else 1.18) if y>0 else 1; L.append((xc+x,cy+y*(1+(pt-1)*max(0,1-abs(x)/r)**.8)))
    return L+[(xc+w/2,y0)]
def off(L,xc,yc,d): # offset outwards from a centre line
    o=[]
    for i,(x,y) in enumerate(L):
        a=L[max(i-1,0)];b=L[min(i+1,len(L)-1)]; tx,ty=b[0]-a[0],b[1]-a[1]; l=math.hypot(tx,ty) or 1; o.append((x-ty/l*d,y+tx/l*d))
    o[0]=(L[0][0]-d,L[0][1]); o[-1]=(L[-1][0]+d,L[-1][1]); return o
z3=lambda L,z:[(x,y,z) for x,y in L]
def seg(k,n): return [n,max(6,n//2),max(5,n//4)][k.q]
def moulding(k,L,d0,d1,z0,z1,m,col=W): # raised band following an arch
    A=off(L,0,0,d0);B=off(L,0,0,d1); k.strip(z3(A,z1),z3(B,z1),m,col); k.strip(z3(A,z0),z3(A,z1),m,col); k.strip(z3(B,z1),z3(B,z0),m,col)
def scallops(k,L,d,r,z,m,col=W): # overlapping half-rings along an arch, as on Bab Boujloud
    if k.q==2: return moulding(k,L,d-r*.2,d+r*.9,z-.02,z+.015,m,col)
    P=np.array(off(L,0,0,d)); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); n=int(l[-1]/(r*1.55)); 
    for i in range(1,n):
        t=l[-1]*i/n; x,y=np.interp(t,l,P[:,0]),np.interp(t,l,P[:,1]); x2,y2=np.interp(t+.01,l,P[:,0]),np.interp(t+.01,l,P[:,1]); a=math.atan2(y2-y,x2-x); m2=5 if k.q==0 else 3
        for rr,w in ((r,r*.26),(r*.55,r*.2)):
            o=[(x+math.cos(a+math.pi*j/m2)*rr,y+math.sin(a+math.pi*j/m2)*rr) for j in range(m2+1)]; i_=[(x+math.cos(a+math.pi*j/m2)*(rr-w),y+math.sin(a+math.pi*j/m2)*(rr-w)) for j in range(m2+1)]; k.strip(z3(o,z+.022),z3(i_,z+.022),m,col); k.strip(z3(o,z-.01),z3(o,z+.022),m,col)
def eave(k,x0,x1,y,d=.75,col=W,ceil=True): # carved cedar corbels carrying green barrel tiles
    n=max(2,round((x1-x0)/.3)); k.box(x0,x1,y-.42,y-.34,0,.10,'cedar',(1.15,1.1,1)); 
    if k.q<2:
        for i in range(n):
            x=x0+(i+.5)*(x1-x0)/n; pr=[(0,-.34),(.13,-.30),(.18,-.19),(.32,-.17),(.38,-.07),(d*.78,-.05),(d*.84,0),(0,0)] if k.q==0 else [(0,-.34),(d*.8,-.05),(d*.8,0),(0,0)]
            for e in (-1,1): L=[(q[0],q[1]) for q in pr]; P=[(x+e*.045,y+b,a) for a,b in L]; k.add(P if e<0 else P[::-1],[(p[2],p[1]) for p in (P if e<0 else P[::-1])],'cedar',(1.3,1.2,1.1),F=[(0,j,j+1) for j in range(1,len(P)-1)]) 
            k.strip([(x+.045,y+b,a) for a,b in pr[:-1]],[(x-.045,y+b,a) for a,b in pr[:-1]],'cedar',(1.4,1.3,1.15),flip=True,smooth=False)
    else: k.quad((x0,y-.3,.02),(x1,y-.3,.02),(x1,y,d*.8),(x0,y,d*.8),'cedar',(.5,.5,.5))
    k.box(x0,x1,y,y+.06,0,d*.9,'planks'); tiles(k,x0,x1,y+.06,d+.08,y+.42,.02)
def tiles(k,x0,x1,y0,z0,y1,z1): # barrel tiles running up a slope
    n=max(1,round((x1-x0)/.17)); L=math.hypot(y1-y0,z1-z0); sl=np.array([0,(y1-y0)/L,(z1-z0)/L]); up=np.array([0,-sl[2],sl[1]]); up=up if up[1]>0 else -up
    if k.q==2: return k.quad((x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1),'gtile',uv=[(x0,0),(x1,0),(x1,L),(x0,L)])
    k.quad((x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1),'gtile',(.45,.45,.45)); m=5 if k.q==0 else 2
    for i in range(n):
        c=x0+(i+.5)*(x1-x0)/n; r=(x1-x0)/n*.42; a=[(c-math.cos(math.pi*j/m)*r,math.sin(math.pi*j/m)*r) for j in range(m+1)]; t=.82+.36*rng.random(); A=[np.array([x,y0,z0])+up*h+sl*-.03 for x,h in a];B=[np.array([x,y1,z1])+up*h*.9 for x,h in a]; k.strip(A,B,'glaze',(t,t,t))
        if k.q==0: k.add([np.array([x,y0,z0])+up*h+sl*-.03 for x,h in a],[(x,h) for x,h in a],'clay',(.45,.24,.14))
def merlons(k,x0,x1,y,z0,z1,m,col=W,w=.72,h=.62):
    n=max(1,round((x1-x0)/(w*1.55))); p=(x1-x0)/n
    for i in range(n):
        c=x0+(i+.5)*p; k.box(c-w/2,c+w/2,y,y+h*.55,z0,z1,m,col,skip='d'); k.box(c-w*.34,c+w*.34,y+h*.55,y+h*.82,z0+.02,z1-.02,m,col,skip='d'); k.add([(c-w*.34,y+h*.82,z1-.02),(c+w*.34,y+h*.82,z1-.02),(c,y+h*1.12,(z0+z1)/2)],[(0,0),(1,0),(.5,.5)],m,col); k.add([(c+w*.34,y+h*.82,z0+.02),(c-w*.34,y+h*.82,z0+.02),(c,y+h*1.12,(z0+z1)/2)],[(0,0),(1,0),(.5,.5)],m,col); k.add([(c+w*.34,y+h*.82,z1-.02),(c+w*.34,y+h*.82,z0+.02),(c,y+h*1.12,(z0+z1)/2)],[(0,0),(1,0),(.5,.5)],m,col); k.add([(c-w*.34,y+h*.82,z0+.02),(c-w*.34,y+h*.82,z1-.02),(c,y+h*1.12,(z0+z1)/2)],[(0,0),(1,0),(.5,.5)],m,col)
def column(k,x,z,y0,h,r=.13):
    k.push(x,y0,z); k.box(-r*1.5,r*1.5,0,.12,-r*1.5,r*1.5,'marble',(1.1,1.1,1.05)); k.lathe([(r*1.35,.12),(r*1.35,.18),(r*1.05,.22),(r,.3),(r*.94,h-.52),(r*1.12,h-.5),(r*1.12,h-.45),(r*.95,h-.43)],'marble',(1.15,1.12,1.05),16); k.lathe([(r*.95,h-.43),(r*1.25,h-.34),(r*1.2,h-.3),(r*1.7,h-.14),(r*1.65,h-.1)],'stucco',(1.05,1,.92),16); k.box(-r*1.8,r*1.8,h-.1,h,-r*1.8,r*1.8,'marble',(1.1,1.08,1)); k.pop()
def lantern(k,x,y,z,sc=1,g=1):
    B=(1.1,1,.9); k.push(x,y,z,sc=sc); k.tube([(0,0,0),(0,.3,0)],.006,'iron'); k.lathe([(.015,0),(.05,-.03),(.03,-.06),(.13,-.15),(.14,-.17)],'brass',B,8)
    k.lathe([(.125,-.17),(.145,-.30),(.11,-.42)],'linen',(1.,.62,.26),8,g=g); k.lathe([(.12,-.42),(.05,-.48),(.02,-.55),(.005,-.58)],'brass',B,8)
    if k.q<2:
        for i in range(8): a=i*math.pi/4; c,q=math.cos(a),math.sin(a); k.tube([(c*.13,-.17,q*.13),(c*.152,-.30,q*.152),(c*.118,-.42,q*.118)],.007,'brass',B,4)
        for yy,r in ((-.235,.142),(-.30,.151),(-.365,.136)): k.tube([(math.cos(a)*r,yy,math.sin(a)*r) for a in np.linspace(0,2*math.pi,9)],.005,'brass',B,3)
    k.pop()
def leaves(k,pts,size,m='leaf',col=W,tilt=1.):
    for p,n in pts:
        n=np.array(n,float)+rng.normal(size=3)*.55*tilt; n/=np.linalg.norm(n); u=np.cross(n,rng.normal(size=3)); u/=np.linalg.norm(u); v=np.cross(n,u); s_=size*(.7+.6*rng.random()); p=np.array(p); t=.6+.6*rng.random(); c=tuple(np.array(col)*t); a=p-u*s_*.5; k.add([p-u*s_*.5,p-v*s_*.28+n*s_*.06,p+u*s_*.5-n*s_*.1,p+v*s_*.28+n*s_*.06],[(.06,.5),(.5,.12),(.94,.5),(.5,.88)],m,c,N=[n]*4)
# ---------------- pieces
def screen(k,x0,x1,y0,y1,z,cell=.115,col=(1.2,1.1,1.0)): # turned-wood lattice
    k.box(x0,x1,y0,y0+.07,z-.04,z+.04,'cedar',col); k.box(x0,x1,y1-.07,y1,z-.04,z+.04,'cedar',col); k.box(x0,x0+.06,y0,y1,z-.04,z+.04,'cedar',col); k.box(x1-.06,x1,y0,y1,z-.04,z+.04,'cedar',col)
    if k.q==2: return k.quad((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),'cedar',(.7,.65,.6))
    if k.q==1: cell*=1.8
    w,h=x1-x0,y1-y0; t=.013
    for s_ in (1,-1):
        for i in range(-int(h/cell)-1,int(w/cell)+1):
            a=x0+i*cell if s_>0 else x1-i*cell; p=[(a+s_*u,y0+u) for u in (0,h)]; (xa,ya),(xb,yb)=p; lo,hi=x0,x1
            f=lambda X:(X-xa)/(xb-xa); t0,t1=sorted((f(lo),f(hi))); t0,t1=max(0,t0),min(1,t1)
            if t1-t0<.02: continue
            A=(xa+(xb-xa)*t0,ya+(yb-ya)*t0);B=(xa+(xb-xa)*t1,ya+(yb-ya)*t1); d=t*.72; zz=z+.012*s_
            k.quad((A[0]+d*s_,A[1]-d,zz+t),(B[0]+d*s_,B[1]-d,zz+t),(B[0]-d*s_,B[1]+d,zz+t),(A[0]-d*s_,A[1]+d,zz+t),'planks',(1.7,1.5,1.3),sub=9) if s_>0 else k.quad((B[0]-d,B[1]-d,zz+t),(A[0]-d,A[1]-d,zz+t),(A[0]+d,A[1]+d,zz+t),(B[0]+d,B[1]+d,zz+t),'planks',(1.7,1.5,1.3),sub=9)
def room(k,x0,x1,y0,y1,d,wall='ochre',floor='marble',c=(.55,.5,.45),g=0): # the inside of a recess
    k.quad((x0,y0,-d),(x1,y0,-d),(x1,y1,-d),(x0,y1,-d),wall,c,g=g); k.quad((x0,y0,0),(x0,y0,-d),(x0,y1,-d),(x0,y1,0),wall,c,g=g); k.quad((x1,y0,-d),(x1,y0,0),(x1,y1,0),(x1,y1,-d),wall,c,g=g); k.quad((x0,y0,0),(x1,y0,0),(x1,y0,-d),(x0,y0,-d),floor,c,g=g); k.quad((x0,y1,-d),(x1,y1,-d),(x1,y1,0),(x0,y1,0),'planks',c,g=g)
def leafdoor(k,x0,x1,y0,L,z,col,pan='planks'): # studded double door cut to an arch
    k.poly(L,z,pan,col)
    if k.q==2: return
    c=(x0+x1)/2; k.box(c-.02,c+.02,y0,max(p[1] for p in L)-.04,z,z+.03,pan,tuple(q*.8 for q in col)); top_=lambda x:np.interp(x,*zip(*sorted((p[0],p[1]) for p in L[1:-1] if p[1]>y0+.8))) if True else 0
    hs=[y0+.12,y0+.75,y0+1.38,y0+2.0]
    for y in hs: k.box(x0+.02,x1-.02,y-.035,y+.035,z,z+.018,'iron',(1.5,1.4,1.3),skip='b')
    st=.155 if k.q==0 else .31
    for y in np.arange(y0+.27,y0+2.6,st):
        for x in np.arange(x0+.1,x1-.04,st):
            if abs(x-c)<.05 or any(abs(y-h)<.06 for h in hs) or y>top_(x)-.08: continue
            k.push(x,y,z,rx=math.pi/2); k.lathe([(.021,0),(.017,.012),(.004,.02)],'brass',seg=5 if k.q==0 else 4); k.pop()
    for e in (-1,1):
        x=c+e*.17; k.push(x,y0+1.22,z+.02); k.push(0,.09,0,rx=math.pi/2); k.lathe([(.05,0),(.04,.02),(.015,.045)],'brass',seg=9); k.pop(); k.tube([(math.sin(a)*.085,math.cos(a)*.085,.03) for a in np.linspace(0,2*math.pi,11 if k.q==0 else 7)],.013,'brass',seg=5); k.pop()
def door(k,kind=0): # carved plaster and tile round a horseshoe opening
    w,h=1.3,2.62; col=[(1.5,1.3,1.1),(.5,1.25,.85),(.55,1.05,2.3)][kind]; n=seg(k,22); L=arch(0,.16,w,h-.16,n); out=[(-1.02,0),(1.02,0),(1.02,3.12),(-1.02,3.12)]
    k.poly(out,.07,['stucco','zelA','zelB'][kind],W,holes=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]]); k.quad((1.02,0,.07),(1.02,0,0),(1.02,3.12,0),(1.02,3.12,.07),'marble'); k.quad((-1.02,0,0),(-1.02,0,.07),(-1.02,3.12,.07),(-1.02,3.12,0),'marble')
    moulding(k,L,0,.11,.05,.10,'marble',(1.08,1.02,.92)); scallops(k,L,.13,.045,.08,'marble',(1.1,1.04,.94)); k.strip(z3(L,.07),z3(L,-.24),'stucco',(.9,.86,.78),flip=True); leafdoor(k,-w/2-.05,w/2+.05,.16,L,-.18,col,'light' if kind else 'planks')
    k.box(-1.1,1.1,0,.16,-.24,.42,'marble',(.85,.82,.76),skip='bd'); k.box(-1.12,1.12,3.06,3.2,0,.13,'cedar',(1.3,1.2,1.1)); eave(k,-1.18,1.18,3.62,.62)
def door2(k): # low carved cedar door in a timber frame
    k.box(-.78,-.62,0,2.35,-.2,.05,'planks',(1.5,1.4,1.2)); k.box(.62,.78,0,2.35,-.2,.05,'planks',(1.5,1.4,1.2)); k.box(-.86,.86,2.2,2.42,-.2,.07,'cedar',(1.4,1.3,1.2)); k.quad((-.62,.1,-.14),(.62,.1,-.14),(.62,2.2,-.14),(-.62,2.2,-.14),'cedar',(1.7,1.5,1.3)); k.box(-.9,.9,0,.1,-.2,.28,'marble',(.75,.72,.66)); k.box(-.03,.03,.1,2.2,-.14,-.10,'planks')
    if k.q<2:
        for e in (-1,1):
            for y0,y1 in ((.22,.95),(1.08,2.08)): x0,x1=(.09,.55) if e>0 else (-.55,-.09); [k.box(*b,-.14,-.115,'planks',(1.6,1.4,1.2),skip='b') for b in ((x0,x1,y0,y0+.05),(x0,x1,y1-.05,y1),(x0,x0+.05,y0,y1),(x1-.05,x1,y0,y1))]
            k.push(e*.12,1.02,-.1); k.tube([(math.sin(a)*.06,math.cos(a)*.06,.02) for a in np.linspace(0,2*math.pi,9)],.01,'brass',seg=4); k.pop()
def portal(k): # tall monument doorway with a cedar canopy
    n=seg(k,26); L=arch(0,.2,1.9,3.5,n); k.poly([(-1.7,0),(1.7,0),(1.7,4.6),(-1.7,4.6)],.12,'stucco',(1.05,1,.94),holes=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]]); [k.box(a,b,0,1.7,.12,.16,'zelA',skip='b') for a,b in ((-1.7,-1.13),(1.13,1.7))]; [k.box(a,b,1.7,1.92,.12,.17,'script',skip='b') for a,b in ((-1.7,-1.13),(1.13,1.7))]
    for x in (-1.7,1.7): k.box(min(x,x*1.0),max(x,x*1.0)+.001,0,4.6,0,.12,'marble')
    moulding(k,L,0,.14,.1,.18,'marble'); scallops(k,L,.17,.06,.15,'marble'); k.strip(z3(L,.12),z3(L,-.45),'stucco',(.85,.8,.72),flip=True); leafdoor(k,-1.05,1.05,.2,L,-.36,(1.35,1.1,.9),'planks'); k.box(-1.9,1.9,0,.2,-.45,.6,'marble',(.85,.82,.76),skip='bd'); k.box(-1.8,1.8,4.6,5.0,0,.2,'cedar',(1.2,1.1,1)); eave(k,-1.9,1.9,5.42,1.0)
def grille(k): # deep window behind forged iron
    k.box(-.5,.5,-.04,.05,-.22,.10,'marble',(.8,.76,.7)); [k.box(a,b,.05,1.3,-.2,.03,'planks',(1.2,1.1,1),skip='b') for a,b in ((-.5,-.43),(.43,.5))]; k.box(-.5,.5,1.3,1.38,-.2,.05,'planks',(1.2,1.1,1)); k.quad((-.43,.05,-.2),(.43,.05,-.2),(.43,1.3,-.2),(-.43,1.3,-.2),'planks',(.28,.26,.25)); I=(1,1,1)
    if k.q==2: return
    for x in np.linspace(-.36,.36,6 if k.q==0 else 4): k.tube([(x,.05,0),(x,.35,.0),(x,.6,.0),(x,1.3,0)],.009,'iron',I,4)
    for y in (.24,.68,1.12): k.tube([(-.43,y,0),(.43,y,0)],.009,'iron',I,4)
    if k.q==0:
        for x in np.linspace(-.288,.288,5):
            for y in (.46,.90):
                for e in (-1,1): k.tube([(x+e*(.012+.05*math.sin(t*1.5)*(1-t/5)),y+(t-1.6)*.055,.004) for t in np.linspace(0,3.2,6)],.006,'iron',I,3)
def mash(k): # projecting lattice window
    k.box(-.62,.62,0,.1,0,.52,'cedar',(1.3,1.2,1.1)); k.box(-.62,.62,1.5,1.62,0,.56,'cedar',(1.3,1.2,1.1)); [k.box(x-.04,x+.04,.1,1.5,.42,.5,'planks',(1.5,1.35,1.2)) for x in (-.56,0,.56)]; k.box(-.6,.6,.1,.55,.42,.46,'cedar',(1.6,1.45,1.3)); screen(k,-.56,0,.55,1.5,.46,.085); screen(k,0,.56,.55,1.5,.46,.085)
    for e in (-1,1): k.push(e*.56,0,.23,ry=e*math.pi/2); k.box(-.2,.2,.1,.55,-.02,.02,'cedar',(1.5,1.4,1.2)); screen(k,-.2,.2,.55,1.5,0,.085); k.pop()
    for x in (-.45,.45): k.box(x-.05,x+.05,-.3,0,0,.12,'cedar'); k.box(x-.05,x+.05,-.14,0,.12,.34,'cedar')
    k.quad((-.55,.1,.05),(.55,.1,.05),(.55,1.5,.05),(-.55,1.5,.05),'planks',(.3,.27,.24)); tiles(k,-.7,.7,1.62,.68,1.98,.02)
# goods
SP=['#b3361c','#d07c1a','#dba521','#7c3517','#6a7426','#c0531f','#8d2c3b','#b99055','#3f2413']
CL=['#a02d22','#1f4788','#c98a24','#e6dac2','#2a6b4c','#6b4076','#b2571f','#2c2a2c','#c26b84']
def tagine(k,s=1,c='#ffffff',b='#1f4a9a',m='clay'):
    k.push(sc=s); C=lin(c);D=lin(b); k.lathe([(.09,0),(.15,.02),(.17,.065),(.165,.075)],m,cols=[C,D,C],seg=14); k.lathe([(.158,.075),(.15,.1),(.11,.15),(.065,.21),(.035,.26),(.028,.275),(.04,.295),(.035,.32),(.0,.328)],m,cols=[D,C,C,D,C,D,D,C],seg=14); k.pop()
def vase(k,s=1,c='#f1ead8',b='#1f4a9a'):
    k.push(sc=s); C=lin(c);D=lin(b); k.lathe([(.055,0),(.06,.02),(.10,.09),(.115,.15),(.10,.22),(.055,.28),(.045,.31),(.06,.345),(.052,.35)],'clay',cols=[D,C,D,C,D,C,D,C],seg=14); k.pop()
def bowl(k,s=1,c='#f1ead8',b='#1f4a9a'):
    k.push(sc=s); C=lin(c);D=lin(b); k.lathe([(.05,0),(.055,.02),(.11,.05),(.15,.10),(.155,.105),(.145,.10),(.10,.055),(.0,.03)],'clay',cols=[D,C,D,C,D,C,D],seg=16); k.pop()
def plate(k,s=1,b='#1f4a9a',c='#f1ead8',a='#c98a24'):
    k.push(sc=s); C=lin(c);D=lin(b); k.lathe([(.0,.012),(.035,.012),(.05,.013),(.08,.016),(.10,.022),(.13,.034),(.155,.044),(.165,.05),(.16,.042),(.08,.0)],'clay',cols=[lin(a),C,D,C,D,C,D,C,C],seg=18); k.pop()
def sack(k,c,s=1):
    k.push(sc=s); k.lathe([(.15,0),(.2,.04),(.215,.18),(.2,.34),(.225,.37),(.235,.40),(.21,.41),(.19,.385)],'linen',lin('#b08f5f'),14); k.lathe([(.195,.385),(.13,.47),(.06,.56),(.0,.60)],'linen',lin(c),14); k.pop()
def babouche(k,c,s=1): # a leather slipper with pointed toe, open heel
    k.push(sc=s); n=[8,5,4][k.q]; C=lin(c); t=np.linspace(0,1,n); m=[5,3,3][k.q]; ring=[]
    for u in t:
        z=-.13+.27*u; w=.043*(math.sin(min(1,u*1.25+.22)*math.pi*.5)**.7)*(1-max(0,(u-.55)/.45)**1.7*.93); h=(.012+.055*math.exp(-((u-.56)/.20)**2)) if u>.34 else .012+.014*(1-u); lift=.022*max(0,(u-.8)/.2)**2; ring.append([(math.cos(a)*w,math.sin(a)*h+lift+.004,z) for a in np.linspace(math.pi,0,m)])
    for i in range(n-1): k.strip(ring[i],ring[i+1],'leather',C if t[i]>.33 else lin('#c9a271'),flip=True)
    base=[(r[0][0],.0,r[0][2]) for r in ring]+[(r[-1][0],.0,r[-1][2]) for r in ring[::-1]]; k.strip([(r[0][0],r[0][1],r[0][2]) for r in ring],[(r[0][0],0,r[0][2]) for r in ring],'leather',lin('#6d4526')); k.strip([(r[-1][0],r[-1][1],r[-1][2]) for r in ring],[(r[-1][0],0,r[-1][2]) for r in ring],'leather',lin('#6d4526'),flip=True); k.pop()
def bag(k,c,s=1):
    k.push(sc=s); C=lin(c); D=tuple(q*.72 for q in C); k.lathe([(.0,0),(.15,.0),(.165,.03),(.155,.17),(.13,.23),(.10,.25),(0,.255)],'leather',C,12,sz=.42); L=[(-.15,.10),(.15,.10),(.14,.235),(-.14,.235)]; k.poly([(math.cos(a)*.13,.17+math.sin(a)*.085) for a in np.linspace(0,2*math.pi,12)],.066,'leather',D); k.push(0,.115,.066,rx=math.pi/2); k.lathe([(.016,0),(.012,.01),(0,.012)],'brass',seg=6); k.pop(); k.tube([(-.13,.2,0),(-.12,.36,0),(-.05,.47,0),(.05,.47,0),(.12,.36,0),(.13,.2,0)],.009,'leather',D,5); k.pop()
def pouf(k,c,s=1): k.push(sc=s); C=lin(c); D=lin('#e6dac2'); k.lathe([(.16,0),(.24,.05),(.265,.14),(.24,.24),(.12,.30),(.05,.305),(0,.30)],'leather',cols=[C,C,C,D,C,D],seg=16); k.pop()
def teapot(k,s=1,m='brass',c=(1,1,1)):
    k.push(sc=s); k.lathe([(.05,0),(.055,.015),(.09,.06),(.095,.10),(.07,.155),(.05,.17),(.055,.18),(.045,.21),(.015,.235),(.02,.25),(.0,.265)],m,c,14); k.tube([(.085,.08,0),(.13,.10,0),(.15,.16,0),(.175,.18,0)],[.018,.014,.010,.008],m,c,6); k.tube([(-.085,.14,0),(-.14,.15,0),(-.145,.09,0),(-.09,.05,0)],.008,m,c,5); k.pop()
def tray(k,s=1,c=(1,1,1)): k.push(sc=s); k.lathe([(0,.004),(.05,.006),(.06,.010),(.16,.008),(.17,.012),(.2,.014),(.215,.03),(.21,.026),(.1,0)],'brass',c,20); k.pop()
def shelfwall(k,w,hs,d,x0=None): [k.box(-w/2,w/2,y-.03,y,-d,-d+.28,'planks',(1.4,1.25,1.1)) for y in hs]
def awning(k,w,d,y,c1,c2='#e6dac2'): # cloth that sags between its poles
    nx,nz=[(16,6),(8,3),(8,1)][k.q]; f=lambda u,v:((u-.5)*w,y-.55*v-.16*math.sin(math.pi*u)*math.sin(math.pi*min(1,v*.9))-.03*math.sin(u*31)*v,d*v)
    for i in range(nx):
        c=lin(c1) if (i*8//nx)%2 else lin(c2); u0,u1=i/nx,(i+1)/nx
        for r in range(2): A=[f(u0,j/nz) for j in range(nz+1)];B=[f(u1,j/nz) for j in range(nz+1)]; k.strip(A if r else B,B if r else A,'linen',c,flip=True)
        a,b=f(u0,1),f(u1,1); s_=.16+.03*math.sin(i*2.1); m=((a[0]+b[0])/2,a[1]-s_*1.15,a[2]+.01); k.add([(a[0],a[1]-s_*.8,a[2]),m,(b[0],b[1]-s_*.8,b[2]),b,a],[(p[0],p[1]) for p in (a,m,b,b,a)],'linen',c)
    for e in (-1,1): k.tube([(e*w*.49,y-.02,0),(e*w*.49,y-.55,d)],.016,'planks',(1.5,1.4,1.2)); 
    k.tube([(-w*.5,y-.55,d),(w*.5,y-.55,d)],.016,'planks',(1.5,1.4,1.2))
def stall(k,kind): # a shop is a real room sunk into the wall, with goods on shelves, counter and pegs
    w,y0,y1,d=2.5,.62,2.75,1.25; G=.10; c=(.8,.7,.58); 
    k.push(); room(k,-w/2,w/2,y0,y1,d,'planks' if kind in (1,3) else 'ochre','planks',c,g=G); [k.box(a,b,0,y1+.05,-.12,.10,'planks',(1.6,1.45,1.25),swap=False) for a,b in ((-w/2-.13,-w/2),(w/2,w/2+.13))]; k.box(-w/2-.2,w/2+.2,y1,y1+.24,-.12,.14,'cedar',(1.4,1.3,1.15)); k.box(-w/2,w/2,0,y0,-.1,.36,'light' if kind%2 else 'planks',[(1.5,1.35,1.1),(.55,1.05,.8),(1.3,1.15,1),(1,.8,.62),(1.2,1.1,1),(1.3,1.2,1),(.7,1,.85)][kind],skip='b'); k.box(-w/2-.02,w/2+.02,y0,y0+.045,-.12,.40,'planks',(1.7,1.5,1.3))
    for e in (-1,1): # shutters folded back
        k.push(e*(w/2+.13),0,.1,ry=e*-1.15); a,b=(0,.36) if e>0 else (-.36,0); k.box(a,b,y0+.05,y1,0,.045,'light',[(1.3,1.1,.9),(.45,.95,.7),(.5,.8,1.35),(1.3,1.1,.9),(.45,.95,.7),(1.2,1,.8),(.5,.8,1.35)][kind]); [k.box(a+.04,b-.04,y,y+.09,.045,.065,'light',(.9,.8,.7),skip='b') for y in ((y0+.25,1.9,y1-.3) if k.q<2 else ())]; k.pop()
    Y=y0+.045; k.push(0,0,0)
    if kind==0: # spices
        for i in range(6): k.push(-1.05+i*.42,Y,.13); sack(k,SP[i],.78); k.pop()
        for i in range(5): k.push(-.85+i*.42,Y,-.32); sack(k,SP[(i+4)%9],.85); k.pop()
        shelfwall(k,w,[1.45,1.85,2.25],d); 
        for r,y in enumerate((1.45,1.85,2.25)):
            n=[11,8,5][k.q]
            for i in range(n): c=SP[(i*5+r*2)%9]; k.push(-1.13+i*2.26/(n-1),y,-d+.15); k.lathe([(.075,0),(.08,.01),(.08,.17)],'clay',tuple(q*.8 for q in lin(c)),9); k.lathe([(.08,.17),(.08,.225),(.055,.245)],'clay',(.55,.6,.58),9); k.lathe([(.06,.24),(.06,.275),(0,.28)],'planks',(1.6,1.4,1.2),8); k.pop()
    if kind==1: # babouches
        n=[12,8,5][k.q]
        for r in range(6):
            y=1.0+r*.29; k.push(0,y,-d+.05,rx=1.12)
            for i in range(n): x=-1.13+i*2.26/(n-1); c=['#d9a81c','#e8dfcc','#a82a20','#2a4f8a','#c77a92','#2a6b4c','#d0702a','#4a2a18'][(i//2+r*3)%8]; [(k.push(x+e*.047,.0,.12),babouche(k,c,.93),k.pop()) for e in (-1,1)]
            k.pop()
        for i in range(8 if k.q==0 else 5):
            for j in range(2): k.push(-1.05+i*(.3 if k.q==0 else .5),Y+.0,.02+j*.24,ry=.1*math.sin(i*3+j)); [(k.push(e*.05,0,0),babouche(k,['#d9a81c','#e8dfcc','#a82a20','#2a4f8a','#d0702a','#2a6b4c','#c77a92','#4a2a18'][(i*3+j)%8],1.),k.pop()) for e in (-1,1)]; k.pop()
    if kind==2: # blue Fez ceramics
        for r in range(4):
            for i in range(6): 
                if (r+i)%5==4: continue
                k.push(-1.02+i*.41,1.25+r*.38,-d+.02,rx=math.pi/2); plate(k,1.08 if (r+i)%2 else .92,['#1d4796','#1d4796','#23704f','#1d4796'][(i+r)%4]); k.pop()
        for i in range(6): k.push(-1.03+i*.41,Y,.16); [tagine,vase,bowl][i%3](k,[1.05,1.0,1.1][i%3],'#f1ead8' if i%4 else '#1f4a9a','#1d4796' if i%4 else '#f1ead8'); k.pop()
        for i in range(6): k.push(-1.0+i*.4,Y,-.3); [vase,tagine,vase][i%3](k,1.35,'#f1ead8' if i%2 else '#23704f','#1d4796' if i%2 else '#f1ead8'); k.pop()
        for j in range(3): k.push(1.0,Y+j*.05,-.02); bowl(k,1.0); k.pop()
    if kind==3: # leather
        for r in range(3):
            for i in range(6): k.push(-1.03+i*.41,1.0+r*.56,-d+.12); bag(k,['#8a4a20','#a9682f','#5a2d16','#b98238','#7a2a1c','#c8a064'][(i*2+r)%6],1.0); k.pop()
        for i in range(5): k.push(-.98+i*.49,Y,.10); pouf(k,['#8a4a20','#a82a20','#c98a24','#5a2d16','#2a6b4c'][i],.78); k.pop()
        for i in range(4): k.push(-1.0+i*.66,y1-.62,.02); bag(k,['#b98238','#5a2d16','#a9682f','#7a2a1c'][i],.9); k.pop()
    if kind==4: # brass and lamps
        for i in range(7): k.push(-1.05+i*.35,0,0); lantern(k,0,y1-.18-(i%3)*.12,-.28-.35*(i%2),1.0+.25*(i%2)); k.pop()
        shelfwall(k,w,[1.35,1.75],d)
        for r,y in enumerate((1.35,1.75)):
            for i in range(6): k.push(-1.0+i*.4,y,-d+.15,ry=i*.7); teapot(k,1.0,'brass',(1,1,1) if (i+r)%2 else (1.2,1.25,1.5)); k.pop()
        for i in range(5): k.push(-1.0+i*.5,Y,.13,ry=i); (teapot(k,1.15,'brass',(1.1,.7,.55) if i%2 else (1,1,1)) if i%2 else (tray(k,.95),k.push(0,.02,0),teapot(k,.8,'brass',(1.2,1.25,1.5)),k.pop())); k.pop()
        for i in range(4): k.push(-.9+i*.6,2.2,-d+.03,rx=math.pi/2-.05); tray(k,1.15); k.pop()
    if kind==5: # carpets
        for i in range(3): k.quad((-1.2+i*.82,.9,-d+.03),(-.44+i*.82,.9,-d+.03),(-.44+i*.82,2.6,-d+.03),(-1.2+i*.82,2.6,-d+.03),'rugA' if i%2 else 'rugB',(1.1,1.05,1),uv=[(0,0),(1,0),(1,1),(0,1)])
        for i in range(9): c=CL[i%9]; x=-1.0+(i%5)*.48+(.24 if i>4 else 0); k.push(x,Y+.115+(.2 if i>4 else 0),.12,rx=math.pi/2); k.push(0,-.42,0); k.lathe([(0,0),(.05,.0),(.115,.004),(.115,.62),(.05,.625),(0,.625)],'linen',cols=[lin('#e6dac2'),lin(c),lin(c),lin(c),lin('#e6dac2')],seg=12); k.pop(); k.pop()
        [k.box(-1.15+j*.02,-.35-j*.02,Y+j*.05,Y+.045+j*.05,-.9,-.4,'linen',lin(CL[(j*2)%9])) for j in range(9)]; [k.box(.35+j*.02,1.15-j*.02,Y+j*.05,Y+.045+j*.05,-.9,-.4,'linen',lin(CL[(j*2+3)%9])) for j in range(7)]
    if kind==6: # olives, dates, oranges and mint
        def heap(c,r,h,n,sz,cc=None):
            k.lathe([(r*1.02,0),(r*1.06,.09),(r*.98,.10)],'reed',(.9,.85,.7),12); k.lathe([(r*.96,.09),(r*.7,.09+h*.55),(r*.3,.09+h*.92),(0,.09+h)],'linen',tuple(q*.5 for q in lin(c)),12)
            for i in range([n//2,n//6,0][k.q]): a=i*2.39996; t=math.sqrt((i+.5)/n); rr=t*r*.94; yy=.09+h*(1-t**1.6); k.push(math.cos(a)*rr,yy,math.sin(a)*rr); k.lathe([(0,-sz*.9),(sz*.8,-sz*.5),(sz,0),(sz*.75,sz*.6),(0,sz*.95)],'leather',tuple(np.array(lin(c))*(.75+.5*rng.random())),5 if n>40 else 7); k.pop()
        for i,(c,sz,n) in enumerate((('#d8781a',.043,34),('#3a2414',.02,80),('#6d7a2a',.02,80),('#a5651f',.021,80),('#7d2318',.04,34))): k.push(-1.0+i*.5,Y,.13); heap(c,.2,.14,n,sz); k.pop()
        for i,(c,sz,n) in enumerate((('#20160f',.021,70),('#c9a03a',.042,30),('#7a8a30',.022,70),('#8a3a1a',.022,70),('#d8781a',.043,30))): k.push(-1.0+i*.5,Y+.18,-.38); heap(c,.21,.16,n,sz); k.pop()
        shelfwall(k,w,[1.6,2.05],d); [(k.push(-1.05+i*.35,y,-d+.15),k.lathe([(.07,0),(.085,.02),(.085,.2),(.05,.25),(.055,.28),(0,.285)],'clay',lin(['#6d7a2a','#8d5a1c','#a5321c','#c9a03a'][(i+j)%4]),9),k.pop()) for j,y in enumerate((1.6,2.05)) for i in range([7,5,4][k.q])]
    k.pop(); lantern(k,.0,y1-.12,-.4,1.1); lantern(k,-.95,y1+.02,.24,.85); k.pop()
    for V,C in zip(k.V,k.C): z=V[:,2]; C[:,3]=np.where(C[:,3]>.5,C[:,3],.40*np.clip((.42-z)/.5,0,1)*(V[:,1]>.6)*(1-.45*np.clip((V[:,1]-1.2)/1.6,0,1)))
def fountain(k):
    n=seg(k,26); L=arch(0,.7,1.55,1.75,n); k.poly([(-1.25,0),(1.25,0),(1.25,2.85),(-1.25,2.85)],.12,'zelA',holes=[[(L[0][0],.7)]+L[1:-1]+[(L[-1][0],.7)]]); [k.box(a,b,0,2.85,0,.15,'marble',skip='b') for a,b in ((-1.32,-1.22),(1.22,1.32))]; moulding(k,L,0,.12,.1,.18,'stucco',(1.1,1.05,1)); scallops(k,L,.14,.05,.15,'marble'); k.strip(z3(L,.12),z3(L,-.22),'stucco',(.9,.86,.8),flip=True); k.poly(L,-.22,'zelB'); k.box(-1.25,1.25,2.58,2.85,.12,.15,'script',skip='b')
    k.box(-1.2,1.2,0,.62,.12,.20,'zelB',skip='b'); k.box(-1.2,1.2,0,.62,.74,.88,'zelB',skip='b'); [k.box(a,b,0,.62,.2,.88,'zelB') for a,b in ((-1.2,-1.08),(1.08,1.2))]; k.quad((-1.08,.62,.88),(1.08,.62,.88),(1.08,.62,.74),(-1.08,.62,.74),'marble'); k.box(-1.26,1.26,.62,.69,.72,.94,'marble',(1.1,1.08,1)); [k.box(a,b,.62,.69,.12,.72,'marble',(1.1,1.08,1)) for a,b in ((-1.26,-1.05),(1.05,1.26))]; k.quad((-1.08,.56,.74),(1.08,.56,.74),(1.08,.56,.16),(-1.08,.56,.16),'clay',lin('#3f7d80'))
    for x in (-.4,.4): k.push(x,1.02,-.2); k.push(0,0,0,rx=math.pi/2); k.lathe([(.07,0),(.05,.02),(.02,.03)],'brass',seg=10); k.pop(); k.tube([(0,0,0),(0,.03,.12),(0,0,.2),(0,-.05,.22)],.018,'brass',seg=6); k.tube([(0,-.05,.22),(0,-.2,.25),(0,-.46,.27)],[.009,.008,.012],'clay',(.75,.88,.92),5); k.pop()
    k.box(-1.42,1.42,2.85,3.05,0,.2,'cedar',(1.3,1.2,1.1)); eave(k,-1.45,1.45,3.46,.8)
def bench(k): k.box(-.8,.8,.36,.42,0,.42,'marble',(.9,.86,.8)); k.box(-.76,.76,0,.36,0,.38,'zelA',skip='bd')
def plant(k,kind=0):
    k.lathe([(.13,0),(.15,.02),(.2,.26),(.235,.30),(.235,.35),(.205,.35),(.19,.30)],'clay',lin('#a8522b') if not kind else lin('#24509a'),14); k.lathe([(.19,.31),(0,.33)],'clay',(.05,.035,.02),10); n=[300,110,30][k.q]; P=[]
    for i in range(6): a=i*1.05; k.tube([(0,.3,0),(math.cos(a)*.08,.55,math.sin(a)*.08),(math.cos(a)*.2,.85,math.sin(a)*.2)],[.012,.009,.005],'planks',(1.2,1.1,.8),4)
    for i in range(n): a=rng.random()*6.283; t=rng.random()*2-1; r=.36*rng.random()**.33; q=math.sqrt(1-t*t); P.append(((math.cos(a)*q*r,.82+t*r*.95,math.sin(a)*q*r),(math.cos(a)*q,t+.4,math.sin(a)*q)))
    s_=[.13,.21,.36][k.q]; m=int(len(P)*(.4 if kind else 0)); leaves(k,P[m:],s_); leaves(k,P[:m],s_*.8,'bloom')
def vine(k): # bougainvillea spilling over a wall top
    P=[];Q=[]; n=[900,300,80][k.q]
    for i in range(7): x=(i-3)*.28; L=(.5+1.9*max(0,1-abs(i-3)/2.6))*(.8+.3*rng.random()); k.tube([(x*.4,.25,.05),(x,.1,.22),(x+.1*math.sin(i),-L*.5,.18),(x+.18*math.sin(i*2),-L,.14)],[.016,.012,.008,.004],'planks',(1.1,1,.8),4)
    for i in range(n): t=rng.random()**1.35; s_=(rng.random()-.5)*2; y=.35-3.1*t*(.55+.45*math.cos(s_*3)); x=s_*(1.15-.55*t)+.12*math.sin(y*4); z=.12+.26*rng.random()*(1-t*.6); (P if rng.random()<.42 else Q).append(((x,y,z),(s_*.4,.35,1)))
    s_=[.16,.26,.42][k.q]; leaves(k,P,s_); leaves(k,Q,s_*.86,'bloom')
def lampwall(k): k.push(0,0,0,rx=math.pi/2); k.lathe([(.06,0),(.05,.015),(.02,.02)],'iron',seg=8); k.pop(); k.tube([(0,0,0),(0,.02,.2),(0,.09,.38),(0,.03,.45)],.011,'iron',seg=5); k.tube([(0,-.16,.0),(0,-.1,.14),(0,.02,.2)],.008,'iron',seg=4); lantern(k,0,-.18,.45,1.15); k.tube([(0,.03,.45),(0,.12,.45)],.006,'iron',seg=4)
def rug(k,m='rugA'): k.tube([(-.62,.02,.05),(.62,.02,.05)],.018,'planks',(1.5,1.3,1.1)); n=[10,4,1][k.q]; [k.quad((-.55,-1.75+j*1.75/n,.05+.025*math.sin(j*1.3)),(.55,-1.75+j*1.75/n,.05+.025*math.sin(j*1.3+.6)),(.55,-1.75+(j+1)*1.75/n,.05+.025*math.sin(j*1.3+1.9)),(-.55,-1.75+(j+1)*1.75/n,.05+.025*math.sin(j*1.3+1.3)),m,uv=[(0,j/n),(1,j/n),(1,(j+1)/n),(0,(j+1)/n)]) for j in range(n)]
def reed(k): # one bay of the souk roof: beams and split reeds, 3.4 m long, unit width scaled by the caller
    [k.box(-.5,.5,-.09,.07,z-.07,z+.07,'planks',(1.3,1.15,1)) for z in (-1.1,1.1)]; n=[44,16,4][k.q]
    for i in range(n):
        if rng.random()<.1: continue
        x=-.39+.78*(i+.5)/n; y=.10+.02*rng.random(); w=.39/n*(.8+.5*rng.random()); a=(rng.random()-.5)*.012; c=.7+.6*rng.random(); k.quad((x-w+a,y,1.72),(x+w+a,y,1.72),(x+w-a,y,-1.72),(x-w-a,y,-1.72),'reed',(c,c*.95,c*.85),sub=9); k.quad((x+w+a,y-.012,1.72),(x-w+a,y-.012,1.72),(x-w-a,y-.012,-1.72),(x+w-a,y-.012,-1.72),'reed',(c*.6,c*.55,c*.45),sub=9)
# ---------------- monuments (bay by bay, from the photographs)
def inania(k): # Bou Inania courtyard bay, 3.2 m wide, 9.6 m to the eave
    w=1.6; k.box(-w,-w+.42,0,1.95,-.5,0,'zelA',skip='b'); k.box(w-.42,w,0,1.95,-.5,0,'zelA',skip='b'); [k.box(a,b,1.95,2.25,-.5,.012,'script',skip='b') for a,b in ((-w,-w+.42),(w-.42,w))]; [k.box(a,b,2.25,3.35,-.5,0,'stucco',skip='b') for a,b in ((-w,-w+.42),(w-.42,w))]; [k.box(a,b,0,.12,0,.03,'gtile',skip='b') for a,b in ((-w,-w+.42),(w-.42,w))]
    screen(k,-w+.42,w-.42,.1,1.72,-.18,.105); 
    if k.q<2: merlons(k,-w+.42,w-.42,1.72,-.2,-.16,'cedar',(1.3,1.2,1.1),.2,.17)
    room(k,-w+.42,w-.42,.1,3.35,2.2,'stucco','marble',(.42,.38,.33)); k.poly(arch(0,.1,1.1,2.4,seg(k,16)),-2.19,'planks',(.2,.17,.15)); lantern(k,0,3.0,-1.2,1.3)
    k.box(-w,w,3.35,3.72,-.4,.05,'cedar',(1.15,1.05,.95)); 
    for e in (-1,1): # lintel brackets
        for j in range(4 if k.q==0 else 2): t=j/(4 if k.q==0 else 2); k.box(*sorted((e*(w-.42),e*(w-.42-.55*(1-t*.75)))),3.35-.12*(j+1),3.35-.12*j,-.38,.02,'cedar',(1.3-.1*j,1.2-.1*j,1.05))
    N=[(-1.05,3.95),(1.05,3.95),(1.05,6.35),(-1.05,6.35)]; k.poly([(-w,3.72),(w,3.72),(w,7.0),(-w,7.0)],0,'stucco',holes=[N]); k.strip([(p[0],p[1],0) for p in N+N[:1]],[(p[0],p[1],-.26) for p in N+N[:1]],'stucco',(.85,.8,.74),smooth=False); L=arch(0,4.15,.62,1.2,seg(k,14),'p'); k.poly(N,-.26,'stucco',(.92,.88,.8),holes=[L]); k.strip(z3(L,-.26),z3(L,-.5),'cedar',flip=True); k.poly(L,-.5,'planks',(.22,.19,.16)); moulding(k,L,0,.07,-.27,-.22,'cedar',(1.5,1.35,1.2)); screen(k,-.31,.31,4.15,4.62,-.3,.07)
    # muqarnas curtain over the niche
    rows=[6,3,0][k.q]
    for r in range(rows):
        n=13; y=6.35-r*(2.4/6*.42 if k.q==0 else .33); dep=-.02-.036*r*(1 if k.q==0 else 2)
        for i in range(n):
            x=-1.05+(i+.5)*2.1/n; lim=6.35-.98*abs(x/1.05)**1.8-.10
            if y-.17<lim-(.0): 
                if abs(x)<1.05*(1-(r/rows))**.5+.02: pass
                elif abs(x)>.62+.07*r or r==0: pass
                else: continue
            if abs(x)<.98*(r/rows)**.62: continue
            q=.075; k.add([(x-q,y,dep),(x-q*.9,y-.13,dep-.0),(x,y-.20,dep-.05),(x+q*.9,y-.13,dep),(x+q,y,dep)],[(p*.1,p*.1) for p in range(5)],'stucco',(1.12,1.05,.95)); k.add([(x-q,y-.0,dep-.12),(x,y-.2,dep-.05),(x-q*.9,y-.13,dep)],[(0,0),(.1,0),(0,.1)],'stucco',(.7,.66,.6)); k.add([(x+q*.9,y-.13,dep),(x,y-.2,dep-.05),(x+q,y,dep-.12)],[(0,0),(.1,0),(0,.1)],'stucco',(.7,.66,.6))
    k.box(-w,-w+.1,3.72,7,0,.04,'stucco',(1.1,1.05,1),skip='b'); k.box(w-.1,w,3.72,7,0,.04,'stucco',(1.1,1.05,1),skip='b'); k.box(-w,w,7.0,7.28,-.1,.05,'script',(1,1,1),skip='b'); k.box(-w,w,7.28,8.55,-.1,.08,'cedar',(1.0,.92,.82),skip='b'); k.box(-w,w,8.5,8.62,-.1,.14,'cedar',(1.3,1.2,1.1)); 
    for i in range([9,5,0][k.q]): n=[9,5][k.q]; x=-w+(i+.5)*2*w/n; k.box(x-.075,x+.075,8.62,9.3,.0,.16,'cedar',(1.3,1.2,1.05)); k.box(x-.07,x+.07,8.9,9.3,.16,.42,'cedar',(1.3,1.2,1.05)); k.box(x-.065,x+.065,9.12,9.3,.42,.72,'cedar',(1.4,1.3,1.1))
    if k.q==2: k.quad((-w,8.62,.1),(w,8.62,.1),(w,9.3,.75),(-w,9.3,.75),'cedar',(.45,.4,.36))
    k.quad((-w,8.62,.0),(w,8.62,.0),(w,9.3,.0),(-w,9.3,.0),'cedar',(.5,.45,.4)); k.box(-w,w,9.3,9.38,-.1,.82,'planks',(1.2,1.1,1)); tiles(k,-w,w,9.38,.95,9.8,.0)
def arcade(k,h=5.6,m='white',d=3.2): # mosque court: horseshoe arches on piers with a dim aisle behind
    w=1.75; n=seg(k,28); L=arch(0,0,2.5,h*.76,n); k.poly([(-w,0),(w,0),(w,h),(-w,h)],0,m,(1.2,1.18,1.12),holes=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]]); k.strip(z3(L,0),z3(L,-.55),m,(1.05,1.02,.96),flip=True); moulding(k,L,.0,.10,0,.045,'stucco',(1.2,1.16,1.08)); moulding(k,L,.17,.21,0,.03,m,(1.3,1.27,1.2)); k.poly([(-w,0),(w,0),(w,h),(-w,h)],-.55,m,(.6,.58,.54),holes=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]],back=True)
    [k.box(a,b,0,1.35,0,.02,'zelA',skip='b') for a,b in ((-w,-1.25),(1.25,w))]; [k.quad((e*1.25,0,-.55 if e>0 else 0),(e*1.25,0,0 if e>0 else -.55),(e*1.25,1.35,0 if e>0 else -.55),(e*1.25,1.35,-.55 if e>0 else 0),'zelA') for e in ()]; k.box(-w,w,h*.86,h*.9,0,.06,'stucco',(1.15,1.1,1)); k.box(-w,w,h*.9,h,0,.09,'cedar',(1.1,1.02,.92)); 
    k.quad((-w,.0,-.55),(w,.0,-.55),(w,0,-d-1.6),(-w,0,-d-1.6),'marble',(.62,.6,.55)); k.quad((-w,h*.86,-d-1.6),(w,h*.86,-d-1.6),(w,h*.86,-.55),(-w,h*.86,-.55),'planks',(.5,.45,.4)); k.poly([(-w,0),(w,0),(w,h*.86),(-w,h*.86)],-d,m,(.62,.6,.56),holes=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]]); k.strip(z3(L,-d),z3(L,-d-.5),m,(.5,.48,.45),flip=True); k.quad((-w,0,-d-1.6),(w,0,-d-1.6),(w,h*.86,-d-1.6),(-w,h*.86,-d-1.6),'ochre',(.13,.115,.1)); lantern(k,0,h*.72,-1.8,1.9); eave(k,-w,w,h+.42,.9)
    k.box(-w,w,0,.06,-.55,.0,'marble',(.9,.88,.8),skip='bd')
def cloister(k): # fondouk Nejjarine: three timber galleries, 2.8 m bay
    w=1.4; 
    for f in range(3):
        y=f*3.9; H=3.9; k.quad((-w,y+.02,0),(w,y+.02,0),(w,y+.02,-2.0),(-w,y+.02,-2.0),'marble' if not f else 'planks',(.75,.7,.62)); k.quad((-w,y,-2.0),(w,y,-2.0),(w,y+H,-2.0),(-w,y+H,-2.0),'white',(.62,.6,.55)); k.quad((-w,y+H-.3,-2),(w,y+H-.3,-2),(w,y+H-.3,0),(-w,y+H-.3,0),'planks',(.6,.52,.45)); L=arch(0,y+.02,.9,2.1,seg(k,14)); k.poly(L,-1.97,'cedar',(1.0,.92,.82)); moulding(k,L,0,.09,-2,-1.94,'stucco')
        k.box(-w,-w+.2,y,y+H-.3,-.4,0,'white',(1.1,1.08,1)); k.box(w-.2,w,y,y+H-.3,-.4,0,'white',(1.1,1.08,1)); k.box(-w,w,y+H-.62,y+H,-.42,.06,'cedar',(1.15,1.05,.95)); 
        for e in (-1,1): [k.box(*sorted((e*(w-.2),e*(w-.2-.62*(1-j*.3)))),y+H-.62-.13*(j+1),y+H-.62-.13*j,-.36,.0,'cedar',(1.35-.1*j,1.25-.1*j,1.1)) for j in range(3 if k.q<2 else 1)]
        if f: screen(k,-w+.2,w-.2,y,y+1.05,-.12,.1); k.box(-w+.2,w-.2,y+1.05,y+1.12,-.18,-.04,'planks',(1.5,1.35,1.2))
    eave(k,-w,w,12.1,.8)
def boujloud(k,g=0): # Bab Boujloud, drawn from the frontal photographs: 17 x 13 m face
    X,H=8.5,11.6; m='white'; c=(1.2,1.08,.80); n=seg(k,34); T='scrollG' if g else 'scrollB'
    C=arch(0,0,4.5,7.0,n); S1=arch(-4.55,0,1.85,4.6,n); S2=arch(4.55,0,1.85,4.6,n); hl=lambda L:[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]
    k.poly([(-X,0),(X,0),(X,H),(-X,H)],0,m,c,holes=[hl(C),hl(S1),hl(S2)]) if False else None
    A=[hl(C),hl(S1),hl(S2)]; y0=3.0; clip=lambda L:[(x,max(y,y0)) for x,y in L]
    # plain skin, with the arches cut out; then the raised tile field laid over it
    k.poly([(-X,0),(-5.475,0)]+S1[1:-1]+[(-3.625,0),(-2.25,0)]+C[1:-1]+[(2.25,0),(3.625,0)]+S2[1:-1]+[(5.475,0),(X,0),(X,H),(-X,H)],0,m,c)
    F0,F1,FT=-6.35,6.35,9.0; 
    def field(z,L3,off_): return None
    ring=lambda L,d:[p for p in off(L,0,0,d)]
    top_=[(F0,3.35),(F0,FT),(F1,FT),(F1,3.35)]
    k.push(0,0,0); o=[(F0,3.35)]
    a=[p for p in ring(S1,.52) if p[1]>3.35]; b=[p for p in ring(C,.92) if p[1]>3.35]; d=[p for p in ring(S2,.52) if p[1]>3.35]
    body=[(F0,FT),(F0,3.35)]+[p for p in a if p[0]>F0 and p[0]<b[0][0]]+[p for p in b if p[1]>3.6]+[p for p in d if p[0]<F1 and p[0]>b[-1][0]]+[(F1,3.35),(F1,FT)]
    k.poly(body,.05,T); k.pop()
    for L,wd,r in ((C,.74,.17),(S1,.36,.12),(S2,.36,.12)): moulding(k,L,0,wd,-.02,.12,'white',(1.42,1.3,1.02)); scallops(k,L,wd+.03,r,.10,'white',(1.5,1.4,1.2)); 
    for x0,x1,y_,y2 in ((F0-.95,F0-.3,3.1,FT+.95),(F1+.3,F1+.95,3.1,FT+.95),(F0-.3,F1+.3,FT+.3,FT+.95)): k.box(x0,x1,y_,y2,0,.05,'scale',(1,1,1) if not g else (.7,1.15,.75),skip='b')
    for x0,x1,y_,y2 in ((F0-.3,F0,3.35,FT+.3),(F1,F1+.3,3.35,FT+.3),(F0,F1,FT,FT+.3)): k.box(x0,x1,y_,y2,0,.09,'white',(1.36,1.22,.92),skip='b')
    for x in (-4.95,4.95): L=arch(x,6.3,1.0,2.1,seg(k,14),'p'); k.poly(L,.07,'scale',(1.1,1.1,1.1)); moulding(k,L,0,.07,.05,.11,'white',(1.4,1.35,1.25))
    ny=26 if k.q==0 else 13
    if k.q<2: [k.box(x-.13,x+.13,10.25,10.95,0,.10+.12*(j%2),'white',(1.36,1.22,.92),skip='b') for j,x in enumerate(np.linspace(-X+.4,X-.4,ny*2))]
    k.box(-X,X,10.95,11.2,0,.26,m,(1.36,1.22,.92)); k.box(-X,X,11.2,11.34,0,.38,m,(1.42,1.3,1.02)); k.box(-X,X,11.34,H,0,.2,m,c); k.box(-X,X,0,1.35,0,.03,'planks',(1.3,1.1,.9),skip='b') if False else [k.box(a,b,0,1.3,0,.04,'planks',(1.25,1.05,.85),skip='b') for a,b in ((-X,-5.8),(-3.3,-3.05),(3.05,3.3),(5.8,X))]
def stub(k): # a length of ruined rampart, 6 m long, worn to a ragged top
    m=[40,20,9][k.q]; X=np.linspace(-3,3,m); f=lambda x:2.5+.5*math.sin(x*1.1+.4)-.9*max(0,abs(x)-1.7)**1.3+.13*math.sin(x*5.1)+.08*math.sin(x*11.3)+.05*math.sin(x*23); T=[(x,max(.25,f(x))) for x in X]; g=lambda y,s:s*(.62-.07*y)
    for s_ in (1,-1):
        A=[(x,-1.2,g(0,s_)+.05*s_*math.sin(x*3)) for x,y in T]; M=[(x,y*.55,g(y*.55,s_)+.04*s_*math.sin(x*4+1)) for x,y in T]; B=[(x,y,g(y,s_)) for x,y in T]
        for P,Q,c in ((A,M,(1,.92,.84)),(M,B,(1.15,1.06,.97))): k.strip(P if s_>0 else P[::-1],Q if s_>0 else Q[::-1],'pise',c)
    k.strip([(x,y,g(y,1)) for x,y in T],[(x,y,g(y,-1)) for x,y in T],'ruin',(1.1,1.03,.95))
    for e in (-1,1): y=T[0 if e<0 else -1][1]; q=[(e*3,-1.2,-.62*e),(e*3,-1.2,.62*e),(e*3,y,g(y,1)*e),(e*3,y,-g(y,1)*e)]; k.quad(*q[::-1],'pise')
def nejfount(k): # the wall fountain on Place Nejjarine: tiled trough and niche, carved plaster, cedar corbels, a hipped green roof
    W2,D,H=1.55,1.5,3.75; n=seg(k,26); st=(1.08,1.04,.98)
    for e in (-1,1): a=[(e*W2,0,0),(e*W2,0,D),(e*W2,H,D),(e*W2,H,0)]; k.quad(*(a if e<0 else a[::-1]),'stucco',st); k.box(min(e*W2,e*(W2+.04)),max(e*W2,e*(W2+.04)),0,1.5,0,D+.04,'zelA',skip='b')
    k.push(0,0,D); L=arch(0,.95,1.9,2.1,n); k.poly([(-W2,0),(W2,0),(W2,H),(-W2,H)],0,'stucco',st,holes=[[(L[0][0],.95)]+L[1:-1]+[(L[-1][0],.95)]]); moulding(k,L,0,.13,-.02,.07,'white',(1.4,1.33,1.18)); scallops(k,L,.16,.055,.04,'white',(1.4,1.33,1.18)); k.strip(z3(L,0),z3(L,-.3),'zelA',flip=True); k.poly(L,-.3,'zelB',(1.1,1.1,1.1))
    for x in (-1.42,1.42): k.push(x,0,0); column(k,0,.1,.86,1.75,.075); k.pop()
    k.box(-W2,W2,3.05,3.35,0,.05,'script',skip='b'); k.box(-W2,W2,3.42,H,0,.06,'scale',(1.0,.98,.92),skip='b')
    k.box(-W2,W2,0,.8,0,.62,'zelB',(1.05,1.05,1.05),skip='b'); k.box(-W2-.05,W2+.05,.8,.88,0,.68,'marble',(1.15,1.12,1.05),skip='b'); k.quad((-1.3,.885,.58),(1.3,.885,.58),(1.3,.885,.1),(-1.3,.885,.1),'clay',lin('#3f7d80'))
    for x in (-.45,0,.45): k.push(x,1.45,-.28); k.lathe([(.05,0),(.03,.03)],'brass',seg=8); k.tube([(0,0,0),(0,.03,.14),(0,-.03,.24)],.02,'brass',seg=6); k.pop()
    k.pop(); k.box(-W2-.06,W2+.06,H,H+.22,0,D+.08,'cedar',(1.3,1.2,1.1),skip='b'); y=H+.6
    k.push(0,0,D+.06); eave(k,-W2-.55,W2+.55,y,.7); k.pop()
    for e in (-1,1): k.push(e*(W2+.05),0,0,ry=e*math.pi/2); eave(k,*((-D-.6,0) if e>0 else (0,D+.6)),y,.7); k.pop()
    R0=y+.42; k.push(0,0,0); a=[(-W2-.05,R0-.02,D+.08),(W2+.05,R0-.02,D+.08),(W2-.6,R0+.85,.3),(-W2+.6,R0+.85,.3)]; tiles(k,-W2-.05,W2+.05,R0-.03,D+.1,R0+.8,.05)
    for e in (-1,1): k.add([(e*(W2+.05),R0-.05,D+.08),(e*(W2+.05),R0-.05,0),(e*(W2+.05),R0+.82,0)][::e],[(0,0),(1,0),(1,.8)],'stucco',st)
    k.pop()
def nejgate(k): # the great door of the fondouk: carved plaster, horseshoe door, lattice row, deep cedar canopy
    n=seg(k,30); X,H=2.9,7.4; L=arch(0,.15,2.5,4.0,n); hole=[[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0)]]; k.poly([(-X,0),(X,0),(X,H),(-X,H)],.1,'stucco',(1.0,.97,.93),holes=hole); 
    for a,b in ((-X,-1.5),(1.5,X)): k.box(a,b,0,1.75,.1,.17,'planks',(1.35,1.05,.8),skip='b'); k.box(a,b,1.75,1.98,.1,.16,'script',skip='b')
    moulding(k,L,0,.26,.08,.2,'white',(1.42,1.36,1.25)); scallops(k,L,.3,.09,.16,'white',(1.42,1.36,1.25)); moulding(k,L,.5,.58,.08,.17,'white',(1.42,1.36,1.25)); k.strip(z3(L,.1),z3(L,-.55),'stucco',(.9,.86,.8),flip=True); leafdoor(k,-1.25,1.25,.15,L,-.45,(1.6,1.15,.75),'planks')
    for x0,x1,y0,y1 in ((-2.1,-1.98,2.1,5.2),(1.98,2.1,2.1,5.2),(-2.1,2.1,5.2,5.34)): k.box(x0,x1,y0,y1,.1,.17,'white',(1.42,1.36,1.25),skip='b')
    k.box(-X,X,5.5,5.75,.1,.18,'script',skip='b')
    for i in range(7): x=-2.4+i*.8; A=arch(x,5.95,.5,.95,seg(k,10),'p'); k.poly(A,.115,'cedar',(.5,.45,.4)); moulding(k,A,0,.06,.1,.17,'white',(1.4,1.33,1.2))
    for j in range(3): k.box(-X,X,H-.32+j*.3,H-.04+j*.3,0,.28+j*.27,'cedar',(1.25-.1*j,1.15-.1*j,1.05-.1*j),skip='b')
    if k.q<2:
        for j in range(3):
            for i in range(20 if k.q==0 else 10): N_=20 if k.q==0 else 10; x=-X+(i+.5)*2*X/N_; k.box(x-.05,x+.05,H-.36+j*.3,H-.1+j*.3,.26+j*.27,.42+j*.27,'cedar',(1.4,1.25,1.1),skip='b')
    k.box(-X-.05,X+.05,H+.9,H+1.02,0,1.15,'planks'); tiles(k,-X-.1,X+.1,H+1.0,1.3,H+1.55,.02)
def boujpass(k): # its depth: intrados, sides and crown
    X,H,D=8.5,11.6,3.2; m='white'; c=(1.12,1.0,.74); n=seg(k,34)
    for L in (arch(0,0,4.5,7.0,n),arch(-4.55,0,1.85,4.6,n),arch(4.55,0,1.85,4.6,n)): k.strip(z3(L,D/2),z3(L,-D/2),m,(1.02,.92,.7),flip=True)
    for e in (-1,1):
        a=[(e*X,0,-D/2),(e*X,0,D/2),(e*X,H,D/2),(e*X,H,-D/2)]; k.quad(*(a if e<0 else a[::-1]),m,c,uv=[(p[2],p[1]) for p in (a if e<0 else a[::-1])])
    k.box(-X,X,H-.02,H+.3,-D/2,D/2,m,c); merlons(k,-X,X,H+.28,-.32,.32,m,(1.25,1.12,.84),.78,1.25)
    for x in (-3.4,3.4,-5.5,5.5)[:2]: pass
def minaret(k,kind=0): # a square Marinid tower, unit 5 m side, 20 m shaft: sebka net in relief, zellige frieze, lantern
    a=2.5; H=20; m='white'; c=(1.22,1.12,.9) if not kind else (1.55,1.6,1.75)
    for e in range(4):
        k.push(ry=e*math.pi/2); k.quad((-a,0,a),(a,0,a),(a,H,a),(-a,H,a),m,c)
        if not kind:
            for y0,y1 in ((6.6,11.6),(12.2,17.2)):
                k.box(-a+.45,a-.45,y0,y1,a-.01,a+.01,'white',(1.0,.92,.74),skip='b'); [k.box(*b,a,a+.09,'white',(1.4,1.35,1.2),skip='b') for b in ((-a+.35,a-.35,y0-.1,y0),(-a+.35,a-.35,y1,y1+.1),(-a+.35,-a+.45,y0,y1),(a-.45,a-.35,y0,y1))]
                nx=4; p=(2*a-.9)/nx; hh=p*1.25; rows=int((y1-y0)/(hh/2))
                if k.q<2:
                    for r in range(rows):
                        for i in range(nx+1):
                            x=-a+.45+(i+(.5 if r%2 else 0))*p; 
                            if x-p/2<-a+.40 or x+p/2>a-.40: continue
                            y=y0+r*hh/2; t=np.linspace(0,1,5 if k.q==0 else 3); 
                            for s_ in (-1,1): A=[(x+s_*p/2*(1-u**1.6),y+hh*(.5*u+.5*u**2.2)*.98) for u in t]; o=[(q[0]-s_*0.0-.055,q[1]) for q in A]; i_=[(q[0]+.055,q[1]) for q in A]; k.strip(z3(o,a+.07),z3(i_,a+.07),'glaze' ,(1.25,1.2,1.1),flip=True); k.strip(z3(o,a+.01),z3(o,a+.07),'white',(1.1,1,.9),flip=True); k.strip(z3(i_,a+.07),z3(i_,a+.01),'white',(1.1,1,.9),flip=True)
            k.box(-a,a,17.9,19.5,a-.02,a+.05,'zelA',skip='b'); k.box(-a,a,19.5,19.65,a,a+.1,'gtile',skip='b')
        else: [k.box(-.28,.28,y,y+1.0,a-.02,a+.03,'planks',(.35,.3,.28),skip='b') for y in (5,9.5,14)]
        L=arch(0,3.4,.7,1.7,seg(k,12)); k.poly(L,a+.015,'planks',(.25,.2,.18)); moulding(k,L,0,.1,a,a+.05,'white',(1.4,1.3,1.15)); merlons(k,-a,a,H,a-.35,a,m,c,.62,.8); k.pop()
    k.quad((-a,H,a),(a,H,a),(a,H,-a),(-a,H,-a),m,c); b=1.25
    for e in range(4): k.push(ry=e*math.pi/2); k.quad((-b,H,b),(b,H,b),(b,H+4,b),(-b,H+4,b),m,c); k.box(-b,b,H+3,H+3.8,b,b+.03,'zelA' if not kind else 'white',skip='b'); L=arch(0,H+.6,.9,2.0,seg(k,12)); k.poly(L,b+.015,'planks',(.25,.2,.18)); moulding(k,L,0,.09,b,b+.05,'white',(1.4,1.3,1.15)); merlons(k,-b,b,H+4,b-.25,b,m,c,.42,.5); k.pop()
    k.push(0,H+4,0); k.lathe([(1.15,0),(1.2,.35),(1.05,.85),(.7,1.25),(.3,1.45),(.06,1.5)],'white' if kind else 'glaze',(1.2,1.2,1.15),18); k.lathe([(.05,1.5),(.05,1.6),(.34,1.8),(.36,1.95),(.05,2.2),(.24,2.38),(.24,2.48),(.04,2.66),(.15,2.78),(.15,2.86),(.02,3.0),(.0,3.4)],'brass',(1.5,1.4,1.2),12); k.pop()
def pyramid(k): # a green pyramid roof on a unit 2x2 m square, 1.4 m high
    for e in range(4):
        k.push(ry=e*math.pi/2); n=[12,6,1][k.q]; k.add([(-1,0,1),(1,0,1),(0,1.4,0)],[(-1,0),(1,0),(0,1.7)],'gtile',(.75,.75,.75))
        if n>1:
            for i in range(n): c=-1+(i+.5)*2/n; r=.42*2/n; t=1-abs(c); mm=4 if k.q==0 else 2; A=[(c-math.cos(math.pi*j/mm)*r,.02+math.sin(math.pi*j/mm)*r*.8,1.02) for j in range(mm+1)]; B=[(p[0],p[1]+1.4*t,1.02-t) for p in A]; q=.85+.3*rng.random(); k.strip(A,B,'glaze',(q,q,q),flip=False)
        k.tube([(1,.0,1),(0,1.42,0)],.035,'glaze',(1.2,1.2,1.2),5); k.pop()
    k.push(0,1.4,0); k.lathe([(.03,0),(.03,.03),(.10,.1),(.10,.15),(.02,.22),(.065,.27),(.065,.31),(.0,.36),(0,.46)],'brass',(1.5,1.4,1.2),10); k.pop()
def vat(k): # one cell of the dyers' masonry, 2.7 x 2.35 m: a round basin with a thick worn clay lip; cells join into rows
    X,Z,H,c=1.36,1.185,.95,(1.0,.80,.66); n=[36,26,18][k.q]; R=.93; w=lambda i:1+.022*math.sin(i*2*math.pi/n*3+.6)+.012*math.sin(i*2*math.pi/n*7); C=[(math.cos(-2*math.pi*i/n)*(R+.17)*w(i),math.sin(-2*math.pi*i/n)*(R+.17)*w(i)) for i in range(n)]
    k.push(0,H,0,rx=-math.pi/2); k.poly([(-X,-Z),(X,-Z),(X,Z),(-X,Z)],0,'pise',(.98,.80,.67),holes=[C]); k.pop()
    P=[(.17,-.01),(.155,.045),(.10,.085),(.04,.085),(.0,.05),(-.015,-.02),(-.02,-.6)] if k.q==0 else [(.17,-.01),(.13,.075),(.02,.07),(-.015,-.02),(-.02,-.6)]; K=[(1.25,1.06,.9),(1.4,1.2,1.02),(1.4,1.2,1.02),(1.3,1.1,.92),(1.1,.9,.74),(.7,.55,.44),(.4,.3,.24)]
    ring=lambda q:[(math.cos(2*math.pi*i/n)*(R+q[0])*w(-i),H+q[1],math.sin(2*math.pi*i/n)*(R+q[0])*w(-i)) for i in range(n+1)]
    for a in range(len(P)-1): k.strip(ring(P[a]),ring(P[a+1]),'pise',K[a if k.q==0 else min(a*3//2,6)],flip=True)
    k.box(-X,X,-1.2,H,-Z,Z,'pise',c,skip='td')
def pit(k): # a square lime pit
    X,Z,H=1.36,1.185,.42; c=(1.25,1.22,1.12); r=.95; q=.85; [k.quad(*[(x,H,z) for x,z in p],'white',c) for p in (((-X,Z),(X,Z),(r,q),(-r,q)),((X,Z),(X,-Z),(r,-q),(r,q)),((X,-Z),(-X,-Z),(-r,-q),(r,-q)),((-X,-Z),(-X,Z),(-r,q),(-r,-q)))]; [k.quad(*p,'white',(.95,.92,.84)) for p in (((-r,-.2,-q),(r,-.2,-q),(r,H,-q),(-r,H,-q)),((r,-.2,q),(-r,-.2,q),(-r,H,q),(r,H,q)),((-r,-.2,q),(-r,-.2,-q),(-r,H,-q),(-r,H,q)),((r,-.2,-q),(r,-.2,q),(r,H,q),(r,H,-q)))]; k.box(-X,X,-1.2,H,-Z,Z,'white',(1.05,1.02,.94),skip='td')
def pavilion(k): # the ablution kiosks of al-Qarawiyyin: slim marble columns under a cedar and tile roof
    for x in (-1.7,1.7):
        for z in (-1.7,1.7):
            for a,b in ((0,0),(.36,0),(0,.36)): column(k,x-math.copysign(a,x),z-math.copysign(b,z),0,2.5,.085)
    for e in range(4): k.push(ry=e*math.pi/2); L=arch(0,2.5,2.3,1.5,seg(k,18),'p'); k.poly([(-1.95,2.5),(-1.15,2.5)]+L[1:-1]+[(1.15,2.5),(1.95,2.5),(1.95,4.4),(-1.95,4.4)],1.8,'stucco',(1.15,1.1,1)); k.poly([(-1.95,2.5),(-1.15,2.5)]+L[1:-1]+[(1.15,2.5),(1.95,2.5),(1.95,4.4),(-1.95,4.4)],1.55,'stucco',(.8,.76,.7),back=True); k.strip(z3(L,1.8),z3(L,1.55),'stucco',flip=True); k.box(-1.95,1.95,4.1,4.4,1.8,1.86,'cedar',(1.2,1.1,1),skip='b'); k.push(0,0,1.8); eave(k,-2.3,2.3,4.8,.7); k.pop(); k.pop()
    k.push(0,5.15,0,sc=1.0); k.push(sc=2.0); pyramid(k); k.pop(); k.pop(); k.lathe([(.95,0),(.98,.3),(.85,.34),(.8,.18),(.12,.14),(.12,.8),(.5,.92),(.52,.98),(.1,.94)],'marble',(1.1,1.08,1),20)
def basin(k): k.lathe([(1.5,0),(1.5,.1),(1.32,.12),(1.28,.04),(0,.04)],'marble',(1.05,1.03,.98),24); k.lathe([(.12,.04),(.12,.55),(.45,.66),(.55,.75),(.5,.75),(.1,.68)],'marble',(1.15,1.12,1.05),18)
def sabat(k): # a room built over the alley: 3 m wide, scaled by the caller to fit; arches, beams, lattice windows
    w,d,y0,y1=1.5,1.9,2.75,6.4; n=seg(k,20); L=[(-w,y0)]+[(-math.cos(math.pi*i/n)*w*.93,y0+math.sin(math.pi*i/n)*.85) for i in range(n+1)]+[(w,y0)]
    for e in (0,1):
        k.push(ry=e*math.pi); out=L+[(w,y1),(-w,y1)]; k.poly(out,d,'white',(1.1,1.05,.95)); moulding(k,L[1:-1],0,.12,d-.02,d+.05,'stucco',(1.1,1.05,.95)); k.box(-.6,.6,4.2,4.28,d,d+.1,'planks',(1.4,1.2,1.1)); k.quad((-.5,4.28,d+.01),(.5,4.28,d+.01),(.5,5.4,d+.01),(-.5,5.4,d+.01),'planks',(.3,.27,.24),g=.25); screen(k,-.55,.55,4.28,5.45,d+.06,.09); k.box(-w,w,y1,y1+.12,d-.3,d+.12,'planks',(1.3,1.15,1)); k.pop()
    k.strip(z3(L,d),z3(L,-d),'ochre',(.8,.76,.7),flip=True); 
    for z in np.linspace(-d+.3,d-.3,[8,5,2][k.q]): k.box(-w,w,3.32,3.46,z-.06,z+.06,'planks',(1.3,1.15,1))
    k.quad((-w,y1,d),(w,y1,d),(w,y1,-d),(-w,y1,-d),'ochre',(1,.95,.9)); lantern(k,0,3.35,0,1.2)
def beam(k): k.box(-.5,.5,-.1,.1,-.09,.09,'planks',(1.3,1.15,1)); k.box(-.5,-.44,-.35,-.1,-.08,.08,'planks'); k.box(.44,.5,-.35,-.1,-.08,.08,'planks')
def gate(k): # a rammed-earth city gate, 10 x 10.5 m face
    X,H=5,10.4; n=seg(k,30); L=arch(0,0,3.9,6.4,n); c=(1.15,1.08,1); k.poly([(-X,0)]+[(L[0][0],0)]+L[1:-1]+[(L[-1][0],0),(X,0),(X,H),(-X,H)],0,'pise',c); k.strip(z3(L,0),z3(L,-.75),'pise',(.85,.78,.7),flip=True); [k.quad(*([(e*X,0,-.8),(e*X,0,0),(e*X,H,0),(e*X,H,-.8)][::-e]),'pise',c) for e in (-1,1)]; k.quad((-X,H,.3),(X,H,.3),(X,H,-.8),(-X,H,-.8),'pise',c)
    moulding(k,L,0,.5,-.02,.12,'ochre',(1.3,1.2,1.05)); scallops(k,L,.55,.16,.08,'ochre',(1.45,1.35,1.15)); [(k.box(*sorted((e*1.93,e*1.84)),0,4.7,-2.6,-.72,'planks',(1.1,.9,.75)),[k.box(*sorted((e*1.84,e*1.82)),y,y+.08,-2.55,-.76,'iron',(1.5,1.4,1.3)) for y in (.3,1.4,2.5,3.6,4.4)]) for e in (-1,1)]; [k.box(a,b,y,y2,0,.12,'ochre',(1.3,1.2,1.05),skip='b') for a,b,y,y2 in ((-3.6,-3.3,0,8.0),(3.3,3.6,0,8.0),(-3.6,3.6,7.7,8.0))]; k.box(-3.3,3.3,8.0,8.7,0,.1,'scale',(.9,1,.75),skip='b')
    if k.q<2: [k.box(x-.14,x+.14,9.3,9.9,0,.3,'ochre',(1.3,1.2,1.05),skip='b') for x in np.linspace(-X+.4,X-.4,14)]
    k.box(-X,X,9.9,10.4,0,.32,'pise',c); merlons(k,-X,X,10.4,-.3,.3,'pise',c,.75,.8)
def tomb(k): # one of the broken qubbas of the Marinid necropolis, 11 m a side
    a=5.5; r=np.random.default_rng(5); n=seg(k,26); m=[22,12,7][k.q]; prof=np.cumsum(r.normal(size=(4,40)),1)
    for e in range(4):
        k.push(ry=e*math.pi/2); w=4.4; h=8.2; L=arch(0,0,w,h,n); X=np.linspace(-a,a,m*2); u=lambda x:e+(x+a)/(2*a); bump=lambda t,c,q:math.exp(-(((t-c+2)%4-2)/q)**2); f=lambda x:12.6-3.1*bump(u(x),1.95,.42)-1.7*bump(u(x),3.3,.3)-.9*bump(u(x),.55,.12)+.16*math.sin(u(x)*math.pi*4.5)+.12*math.sin(u(x)*math.pi*11)+.07*math.sin(u(x)*math.pi*23)+.05*math.sin(u(x)*math.pi*41); T=[(x,min(13.6,max(9.0,f(x)))) for x in X][::-1]; out=[(-a,0),(L[0][0],0)]+L[1:-1]+[(L[-1][0],0),(a,0)]+T
        k.poly(out,a,'pise',(1.15,1.05,.95)); k.poly([(max(-a+.9,min(a-.9,x)),y) for x,y in out],a-.95,'pise',(.7,.62,.55),back=True); k.strip(z3(L,a),z3(L,a-.95),'ruin',(.85,.8,.72),flip=True); k.strip([(x,y,a) for x,y in T],[(max(-a+.9,min(a-.9,x)),y,a-.95) for x,y in T],'pise',(1.2,1.1,1),flip=False,smooth=False); moulding(k,L,.12,.42,a-.01,a+.10,'ruin',(1.2,1.1,1)); moulding(k,L,.62,.74,a-.01,a+.07,'pise',(1.3,1.2,1.05)); [k.box(b,c,.0,8.9,a,a+.10,'pise',(1.25,1.15,1.02),skip='b') for b,c in ((-3.55,-3.3),(3.3,3.55))]; k.box(-3.55,3.55,8.9,9.15,a,a+.12,'pise',(1.25,1.15,1.02),skip='b')
        if k.q<2:
            for x in (-4.4,4.4):
                for y in (1.6,3.6,5.6,7.6): k.quad((x-.09,y-.09,a+.012),(x+.09,y-.09,a+.012),(x+.09,y+.09,a+.012),(x-.09,y+.09,a+.012),'iron',(.4,.35,.3))
        k.pop()
    for i in range(14 if k.q==0 else 6): x,z=r.uniform(-4,4,2); q=.2+.35*r.random(); k.push(x,0,z,ry=r.random()*3,rz=.3*r.random()); k.box(-q,q,0,q*.9,-q*.7,q*.7,'pise',(.95,.85,.75)); k.pop()
PIECES=dict(door0=lambda k:door(k,0),door1=lambda k:door(k,1),door2=lambda k:door(k,2),cedar=door2,portal=portal,grille=grille,mash=mash,**{f'stall{i}':(lambda k,i=i:stall(k,i)) for i in range(7)},awn0=lambda k:awning(k,2.9,1.25,3.1,'#8f2f22'),awn1=lambda k:awning(k,2.9,1.25,3.1,'#2a5284'),awn2=lambda k:awning(k,2.9,1.25,3.1,'#b9863a','#cdb48a'),fountain=fountain,bench=bench,plant0=lambda k:plant(k,0),plant1=lambda k:plant(k,1),vine=vine,lamp=lampwall,rug0=lambda k:rug(k,'rugA'),rug1=lambda k:rug(k,'rugB'),reed=reed,inania=inania,arcade=arcade,cloister=cloister,boujB=lambda k:boujloud(k,0),boujG=lambda k:boujloud(k,1),boujP=boujpass,minG=lambda k:minaret(k,0),minW=lambda k:minaret(k,1),pyr=pyramid,vat=vat,pit=pit,stub=stub,nejfount=nejfount,nejgate=nejgate,sabat=sabat,beam=beam,gate=gate,tomb=tomb,pavilion=pavilion,basin=basin,eave=lambda k:eave(k,-.5,.5,0,.7),sacks=lambda k:[(k.push(x,0,z),sack(k,SP[i],1.1),k.pop()) for i,(x,z) in enumerate(((-.3,.3),(.25,.28),(0,.72)))],jars=lambda k:[(k.push(x,0,z),vase(k,s,'#a8522b','#8d3f1e'),k.pop()) for x,z,s in ((-.3,.28,2.2),(.12,.25,1.8),(.42,.3,1.4))])
b64=lambda a:base64.b64encode(a.tobytes()).decode()
def build(n):
    try: return build1(n)
    except Exception: import traceback; print('FAIL',n,traceback.format_exc()[-420:],flush=True); return n,[]
def build1(n):
    global rng
    out=[]
    for q in range(3):
        rng=np.random.default_rng(abs(hash(n))%1000 if False else sum(map(ord,n))); k=Kit(q); PIECES[n](k); big=n in('inania','arcade','cloister','boujB','boujG','boujP','minG','minW','pavilion','gate','tomb','nejgate'); V,N,U,C,L,F,ao=k.bake(rays=[48,28,18][q],dist=2.4 if big else 1.0,ground=n not in('reed','vine','lamp','rug0','rug1','awn0','awn1','awn2','grille','mash','eave','pyr','sabat','beam'))
        out.append((V,N,U,C,L,F,ao))
    return n,out
def pack(R): # quantise, weld, and write: positions int16 in the piece's box, normals octahedral, uv 1/512 m, colour sqrt-coded over 0..2 with contact shade in alpha
    J={}; 
    for n,lods in R:
        if not lods: continue
        lo=np.min([o[0].min(0) for o in lods],0); hi=np.max([o[0].max(0) for o in lods],0); sz=float(max((hi-lo).max()/2,.01)); c=(lo+hi)/2; E=[]
        for V,N,U,C,L,F,ao in lods:
            p=np.round((V-c)/sz*32767).astype(np.int16); N=N/np.maximum(np.abs(N).sum(1,keepdims=True),1e-9); o=N[:,:2].copy(); b=N[:,2]<0; o[b]=(1-np.abs(N[b][:,1::-1]))*np.where(N[b][:,:2]>=0,1,-1); o=np.round(o*127).astype(np.int8)
            uc=U.copy(); rep=np.floor(uc[F].reshape(-1,3,2).min((0,1))/1)*0; u=np.clip(np.round((uc-rep)*512),-32767,32767).astype(np.int16); q=np.concatenate([np.round(np.sqrt(np.clip(C[:,:3]/2,0,1))*255),np.round(ao*15)[:,None]*17],1).astype(np.uint8); l=np.stack([L,np.round(np.clip(C[:,3],0,1)*255)],1).astype(np.uint8)
            raw=np.concatenate([p.view(np.uint8).reshape(-1,6),o.view(np.uint8).reshape(-1,2),u.view(np.uint8).reshape(-1,4),q,l],1); _,ix,inv=np.unique(raw,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); f=inv[F]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
            od=np.full(len(ix),-1); k_=0; new=np.empty(len(ix),int); flat=f.ravel(); _,first=np.unique(flat,return_index=True); order=flat[np.sort(first)]; new[order]=np.arange(len(order)); ix=ix[order]; f=new[f].astype(np.uint16 if len(ix)<65536 else np.uint32)
            E.append([len(ix),len(f)*3,b64(p[ix].T.copy()),b64(o[ix].T.copy()),b64(u[ix].T.copy()),b64(q[ix].T.copy()),b64(l[ix].T.copy()),b64(f)])
        J[n]=dict(c=[round(float(v),4) for v in c],s=round(sz,5),r=round(float(np.linalg.norm((hi-lo)/2)),3),l=E)
    s=json.dumps(J,separators=(',',':')); open(ROOT+'/site/kit.json','w').write(s); import gzip; print('kit.json',len(s)//1024,'kB, gz',len(gzip.compress(s.encode()))//1024,{n:sum(len(x) for e in j['l'] for x in e[2:])//1024 for n,j in J.items()})
if __name__=='__main__':
    from multiprocessing import Pool
    t=time.time(); sel=[a for a in sys.argv[1:]] or list(PIECES)
    with Pool(4) as p: R=p.map(build,sel,chunksize=1)
    import pickle; pickle.dump(R,open(WORK+'/kit.pkl','wb')); print({n:[len(o[5]) for o in l] for n,l in R}, time.time()-t)
    if len(sel)==len(PIECES): pack(R)
