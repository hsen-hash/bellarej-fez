# Material layers (512 px, tiling): scanned CC0 surfaces from Poly Haven plus relief patterns drawn from geometry.
# -> site/mat-c.jpg, site/mat-n.jpg : one column of N layers each (colour; normal xy + roughness in blue)
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import numpy as np, math
import scipy.ndimage as nd
from PIL import Image, ImageDraw, ImageFilter
R=WORK+'/ref/tex/'; Q=512; L=[]
lin=lambda a:(a/255.)**2.2; srgb=lambda a:np.clip(a,0,1)**(1/2.2)*255
def scan(n,tone=None,gain=1,sat=1,nk=1,crop=1,rot=0,flat=0):
    o=[]
    for s in 'dnr':
        im=Image.open(f'{R}{n}_{s}.jpg').convert('RGB'); w=im.width; im=im.crop((0,0,int(w*crop),int(w*crop))) if crop<1 else im; o.append(np.asarray(im.resize((Q,Q),Image.LANCZOS)).astype(float))
    d,nn,r=o
    if rot: d,nn,r=[np.rot90(q) for q in (d,nn,r)]; nn=np.stack([255-nn[...,1],nn[...,0],nn[...,2]],-1)
    c=lin(d)
    if flat: b=np.stack([np.asarray(nd.gaussian_filter(c[...,i],70,mode='wrap')) for i in range(3)],-1); c=c/np.maximum(b,.01)*c.mean((0,1))
    g=c.mean(-1,keepdims=True); c=g+(c-g)*sat
    if tone is not None: c=c/c.mean((0,1))*np.array(tone)
    c*=gain; nx=((nn[...,0]-127.5)*nk+127.5); ny=((nn[...,1]-127.5)*nk+127.5); return srgb(c),np.stack([nx,ny,r[...,1]],-1)
def fromh(h,col,rough,k):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*k; n=np.sqrt(gx*gx+gy*gy+1); return col,np.stack([127.5-127.5*gx/n,127.5+127.5*gy/n,np.broadcast_to(rough,h.shape)],-1)
blur=lambda a,r:nd.gaussian_filter(np.asarray(a,float),r,mode='wrap')
rng=np.random.default_rng(1)
def fbm(o=5,b=4):
    a=np.zeros((Q,Q))
    for i in range(o):
        n=b*2**i; g=rng.random((n,n)); g=np.pad(g,((0,1),(0,1)),'wrap'); x=np.linspace(0,n,Q,endpoint=False); i0=x.astype(int); f=x-i0; f=f*f*(3-2*f); A=g[i0][:,i0]*(1-f)[None]+g[i0][:,i0+1]*f[None]; B=g[i0+1][:,i0]*(1-f)[None]+g[i0+1][:,i0+1]*f[None]; a+=(A*(1-f)[:,None]+B*f[:,None])/2**i
    a-=a.min(); return a/a.max()
hx=lambda s:lin(np.array([int(s[i:i+2],16) for i in (1,3,5)]).astype(float))
# --- zellige: the classic eight-fold star-and-cross of Fez, cut tile by tile
def zellige(P,reps=2,grout='#cfc6b2'):
    K=4; W=Q*K; s=W/reps; im=Image.new('L',(W,W),0); d=ImageDraw.Draw(im); ids=[]; 
    def poly(pts,k,shrink=.0):
        c=np.mean(pts,0); p=[(c+(np.array(q)-c)*(1-shrink)) for q in pts]
        for ox in (-W,0,W):
            for oy in (-W,0,W): d.polygon([(q[0]+ox,q[1]+oy) for q in p],fill=k)
    def st(cx,cy,r,n=8,ir=.7654,rot=0): return [(cx+math.cos(rot+i*math.pi/n)*(r if i%2==0 else r*ir),cy+math.sin(rot+i*math.pi/n)*(r if i%2==0 else r*ir)) for i in range(2*n)]
    g=s*.012
    for j in range(reps):
        for i in range(reps):
            cx,cy=(i+.5)*s,(j+.5)*s; k=1+(i+j)%2
            r=s*.5; poly(st(cx,cy,r-g,8,.7654),k*20+0)            # khatam
            poly(st(cx,cy,r*.80,8,.7654),200); poly(st(cx,cy,r*.74,8,.7654),k*20+1); 
            for a in range(8): t=a*math.pi/4+math.pi/8; q=[(cx+math.cos(t+dt)*rr,cy+math.sin(t+dt)*rr) for dt,rr in ((0,r*.70),(.2,r*.48),(0,r*.30),(-.2,r*.48))]; poly(q,60+a%2)
            poly(st(cx,cy,r*.27,8,.7654),90)
            # crosses between the stars
            x,y=i*s,j*s; e=s*.5; w=s*.1464
            c=[(x,y-e+g*2),(x+w-g,y-e+w+g),(x+w-g,y-w+g),(x+e-w-g,y-w+g),(x+e-g*2,y),(x+e-w-g,y+w-g),(x+w-g,y+w-g),(x+w-g,y+e-w-g),(x,y+e-g*2),(x-w+g,y+e-w-g),(x-w+g,y+w-g),(x-e+w+g,y+w-g),(x-e+g*2,y),(x-e+w+g,y-w+g),(x-w+g,y-w+g),(x-w+g,y-e+w+g)]; poly(c,200); poly([(x+(a-x)*.86,y+(b-y)*.86) for a,b in c],110); poly(st(x,y,s*.115,8,.7654),200); poly(st(x,y,s*.095,8,.7654),120)
    I=np.asarray(im); pal={20:P[0],40:P[1],21:P[2],41:P[3],60:P[4],61:P[5],90:P[6],110:P[7],120:P[8],200:'#efe9da',0:grout}
    c=np.zeros((W,W,3)); 
    for k,v in pal.items(): c[I==k]=hx(v)
    e=(I!=np.roll(I,1,0))|(I!=np.roll(I,1,1)); e=e|np.roll(e,1,0)|np.roll(e,1,1); c[e]=hx(grout)*.8
    c=c.reshape(Q,K,Q,K,3).mean((1,3)); ed=e.reshape(Q,K,Q,K).mean((1,3)); h=1-blur(ed,1.); v=fbm(4,16); v2=fbm(3,40); c=c*(.80+.35*v+.12*v2)[...,None]; h=h*.9+blur(v2,1)*.35
    return fromh(h,srgb(c),40+90*ed+40*v,2.2)
B,G,Y,K0,WH,BR='#1f4d92','#1f6f4c','#c98f2c','#1c1d22','#efe9da','#7a3a1e'
def stucco(): # carved plaster: interlaced arabesque over a lozenge net
    y,x=np.mgrid[0:Q,0:Q]/Q*2*math.pi; h=np.zeros((Q,Q)); 
    def band(v,w): return np.clip(1-np.abs(v)/w,0,1)
    h=np.maximum(h,band(np.sin(x*2)+np.cos(y*2)*1.0,.34)*1.); h=np.maximum(h,band(np.sin(x*2)-np.cos(y*2),.34)*1.)
    r=np.sin(x*6+2.2*np.sin(y*4))*np.sin(y*6+2.2*np.sin(x*4)); h=np.maximum(h,np.clip(.55+r*.9,0,.72)); r2=np.sin(x*12+y*8+2*np.sin(x*6))*np.sin(y*12-x*8); h=h-.12*np.clip(r2,0,1)
    h=blur(np.clip(h,0,1),2.2); c=np.array(hx('#e3d3b4'))[None,None]*(.42+.62*h+.12*fbm()[...])[...,None]; return fromh(h,srgb(c),np.full((Q,Q),215.),9)
def cedar(): # carved cedar panel: stars, rosettes and a braided border
    y,x=np.mgrid[0:Q,0:Q]; u=(x/Q*2)%1-.5; v=(y/Q*2)%1-.5; r=np.hypot(u,v); a=np.arctan2(v,u); st=np.minimum(np.maximum(abs(u),abs(v)),(abs(u)+abs(v))*.7071); h=np.zeros((Q,Q))
    st8=np.minimum(np.maximum(abs(u),abs(v)),np.maximum(abs(u+v),abs(u-v))*.7071)
    h=np.where(st8<.44,.35,.95); h=np.where(np.abs(st8-.40)<.022,1,h); pet=np.cos(a*8)*.05; h=np.where(r<.27+pet,.8-r*1.4,h); h=np.where(np.abs(r-.31)<.012,.9,h); h=np.where(r<.07,1,h); h=blur(h,1.8)
    d,n=scan('dark_wood',tone=(.20,.092,.042),rot=1); c=lin(d)*(.38+.8*h)[...,None]; q=fromh(h,srgb(c),np.full((Q,Q),165.),7); return q
def gtile(): # barrel tiles, glazed green
    y,x=np.mgrid[0:Q,0:Q]/Q; u=(x*4)%1; row=(y*3)%1; h=np.sqrt(np.clip(1-((u-.5)*2.15)**2,0,1)); h=h*(.72+.28*row); h=np.where(row<.05,h*.7,h); f=fbm(5,6); idx=(np.floor(x*4)*7+np.floor(y*3)*13).astype(int); j=rng.random(200)[idx]
    c=(hx('#1f6b49')[None,None]*(.62+.75*j[...,None]))*(.35+.75*h+.25*f)[...,None]; c=c+np.array([.10,.07,.02])*np.clip(f-.72,0,1)[...,None]*2; return fromh(blur(h,1.2),srgb(c),60+110*f,14)
def reed():
    x=np.arange(Q); im=np.zeros((Q,Q)); c=np.zeros((Q,Q,3)); y=0; f=fbm(4,8)
    while y<Q:
        w=int(rng.integers(6,11)); w=min(w,Q-y); t=(np.arange(w)+.5)/w*2-1; p=np.sqrt(1-t*t); im[y:y+w]=p[:,None]; col=np.array([.56,.40,.18])*(.6+.6*rng.random()); c[y:y+w]=col*(.25+.85*p)[:,None,None]; y+=w
    for k in range(4): X=int((k+.5)*Q/4); c[:,X-4:X+4]*=.35; im[:,X-4:X+4]+=.4
    c*=(.75+.5*f)[...,None]; return fromh(blur(im,.8),srgb(c),np.full((Q,Q),225.),4)
def metal(col): f=fbm(5,8); h=fbm(3,24); c=np.array(hx(col))*(.55+.8*f)[...,None]; return fromh(blur(h,2),srgb(c),70+80*f,5)
def rug(P,sd):
    r=np.random.default_rng(sd); im=Image.new('RGB',(Q,Q),P[0]); d=ImageDraw.Draw(im)
    for k in range(4): d.rectangle((14+k*20,14+k*20,Q-15-k*20,Q-15-k*20),outline=P[1+k%3],width=13)
    for k in range(24,Q-24,26): [d.polygon([(k,q-9),(k+10,q),(k,q+9),(k-10,q)],fill=P[3]) for q in (22,Q-22)]; [d.polygon([(q-9,k),(q,k+10),(q+9,k),(q,k-10)],fill=P[3]) for q in (22,Q-22)]
    for y in range(130,400,63):
        for x in range(130,400,63):
            for rr,c in ((33,P[1+(x+y)//63%3]),(22,P[0]),(12,P[3])): d.polygon([(x,y-rr),(x+rr,y),(x,y+rr),(x-rr,y)],fill=c)
    c=lin(np.asarray(im).astype(float)); y,x=np.mgrid[0:Q,0:Q]; kn=(.5+.5*np.cos(y*math.pi/2))*(.6+.4*np.cos(x*math.pi/2)); c*=(.6+.35*kn+.25*fbm())[...,None]; return fromh(kn,srgb(c),np.full((Q,Q),245.),1.2)
def scroll(bg,fg,gold,white='#e9e4d2'): # Bab Boujloud's cut-tile arabesque: tendrils and split leaves scratched through a glazed ground
    K=3;W=Q*K; im=Image.new('L',(W,W),0); d=ImageDraw.Draw(im); r=np.random.default_rng(4); n=5; s=W/n
    def P(p,k,w):
        for ox in (-W,0,W):
            for oy in (-W,0,W): d.line([(a+ox,b+oy) for a,b in p],fill=k,width=w,joint='curve')
    def leaf(x,y,a,l,k):
        pt=[(0,0),(.35,.26),(.8,.2),(1.05,-.12),(.6,-.05),(.3,-.14)]
        for ox in (-W,0,W):
            for oy in (-W,0,W): d.polygon([(x+ox+l*(u*math.cos(a)-v*math.sin(a)),y+oy+l*(u*math.sin(a)+v*math.cos(a))) for u,v in pt],fill=k)
    for j in range(n):
        for i in range(n):
            cx,cy=(i+.5)*s,(j+.5)*s; e=1 if (i+j)%2 else -1; a0=(i*2+j)*math.pi/2; pts=[]
            for t in np.linspace(0,1,46): a=a0+e*t*9.2; rr=s*(.62-.55*t); pts.append((cx+math.cos(a)*rr,cy+math.sin(a)*rr))
            P(pts,120,int(s*.045))
            for q in (4,10,16,22,29,36): x,y=pts[q]; x2,y2=pts[q+1]; a=math.atan2(y2-y,x2-x); leaf(x,y,a-e*.9,s*(.25-.004*q),200 if q%4 else 120); leaf(x,y,a+e*.75,s*(.17-.002*q),120)
            leaf(cx,cy,a0,s*.13,200)
    I=np.asarray(im); c=np.zeros((W,W,3)); c[:]=hx(bg); c[I==120]=hx(gold); c[I==200]=hx(white); c=c.reshape(Q,K,Q,K,3).mean((1,3)); e=blur((I>0).reshape(Q,K,Q,K).mean((1,3)),1.); v=fbm(4,10); gx=(np.arange(Q)%64<2)[None]|(np.arange(Q)%64<2)[:,None]; c*=(.72+.5*v)[...,None]; c[gx]*=.6
    return fromh(1-e*.7+.3*v,srgb(c),55+110*e,3)
def scale_(bg='#23479a',ln='#eae5d6'): # interlaced lozenge net (darj w ktaf) in white on blue
    y,x=np.mgrid[0:Q,0:Q]/Q*2*math.pi; a=np.cos(x*3)+np.cos(y*2)*1.; b=np.cos(x*3+math.pi)+np.cos(y*2); m=np.minimum(np.abs(a-.35*np.cos(y*4)),np.abs(b-.35*np.cos(y*4))); l=blur((m<.17)*1.,1.); v=fbm(4,10); c=hx(bg)*(1-l[...,None])+hx(ln)*l[...,None]; dot=blur(((a>1.72)|(b>1.72))*1.,1.); c=c*(1-dot[...,None])+hx('#c9973a')*dot[...,None]; c*=(.75+.45*v)[...,None]; return fromh(l+.3*v,srgb(c),60+100*l,3)
def band_(): # carved knotwork frieze
    y,x=np.mgrid[0:Q,0:Q]/Q; h=np.zeros((Q,Q)); X=x*2*math.pi
    for ph in (0,math.pi/2,math.pi,1.5*math.pi):
        for k,am in ((4,.30),(2,.36)):
            f=.5+am*np.sin(X*k+ph)*np.cos(X*2+ph)*1.0; h=np.maximum(h,np.clip(1-np.abs((y%1)-f)/.035,0,1)**.5)
    for y0 in (.05,.95): h=np.maximum(h,(np.abs(y-y0)<.03)*1.)
    h=blur(h,1.4); c=hx('#3a2a1c')*(1-h[...,None])+hx('#e6dabd')*h[...,None]; c*=(.8+.35*fbm(4,10))[...,None]; return fromh(h,srgb(c),np.full((Q,Q),190.),6)
def leaf_(a,b,rib): # one leaf blade across the tile
    y,x=np.mgrid[0:Q,0:Q]/Q; v=np.abs(y-.5); f=fbm(4,6); c=hx(a)*(1-f[...,None])+hx(b)*f[...,None]; vein=np.maximum(np.exp(-(v/.012)**2),.55*np.exp(-((((x*7-v*5)%1)-.5)/.07)**2)); c=c*(1-.5*vein[...,None])+hx(rib)*.5*vein[...,None]; return fromh(blur(vein,1.5),srgb(c),np.full((Q,Q),150.),3)
def glaze(): f=fbm(5,5); g=fbm(4,20); c=hx('#1d7049')*(.45+.95*f)[...,None]; c=c*(1-np.clip(g-.7,0,1)[...,None]*2.2)+hx('#a9814c')*np.clip(g-.7,0,1)[...,None]*2.2; return fromh(blur(g,2),srgb(c),55+90*g,3)
def carve(): # carved plaster: the arabesque cut in two depths, as on the walls of al-Attarine
    c,_=scroll('#000000',0,'#808080','#ffffff'); m=lin(c).mean(-1); a=np.roll(np.roll(m.T,37,0),61,1); h=np.clip(np.maximum(blur((m>.06)*1.,1.),.62*blur((a>.06)*1.,1.)),0,1); y,x=np.mgrid[0:Q,0:Q]/Q; net=np.minimum(np.abs(((x+y)*4)%1-.5),np.abs(((x-y)*4)%1-.5)); return np.maximum(h,blur((net<.045)*1.,1.2)*.9)
def stucco2(): h=carve(); return fromh(h,srgb(hx('#e6d6b8')*(.40+.66*blur(h,.8)+.12*fbm())[...,None]),np.full((Q,Q),220.),6)
def frieze(): # stepped merlons in black and white over a carved band
    y,x=np.mgrid[0:Q,0:Q]/Q; h=carve(); c=hx('#e2d2b3')*(.32+.7*h)[...,None]; v=1-y; u=np.abs((x*8)%1-.5); st=np.where(v<.30,(u<.42-np.floor((v-.06)/.05)*.075)*1.,0); low=v<.32; c=np.where(low[...,None],hx('#17181b')*(1-st[...,None])+hx('#ece6d6')*st[...,None],c); g=v<.06; c=np.where(g[...,None],hx('#1f7a55'),c); h=np.where(low,.5+.1*st,h); e=(np.abs(v-.36)<.02)|(v>.965); h=np.where(e,1,h); c=np.where(e[...,None],hx('#e6d9bc'),c); c=c*(.8+.35*fbm(4,10))[...,None]; return fromh(blur(h,.8),srgb(c),np.where(low,80.,210.),5)
def check(): y,x=np.mgrid[0:Q,0:Q]/Q*4; k=((np.floor(x)+np.floor(y))%2)[...,None]; e=np.minimum(np.minimum(x%1,1-x%1),np.minimum(y%1,1-y%1)); j=blur((e<.025)*1.,.8); c=(hx('#e4dfd2')*k+hx('#23262c')*(1-k))*(.7+.5*fbm(5,6))[...,None]*(1-.5*j[...,None]); return fromh(1-j,srgb(c),70+120*j,2)
soft=lambda a,k:(srgb(np.maximum(lin(a[0])*k+np.array([.60,.55,.46])*(1-k),0)),a[1])
LAY=[('ochre',scan('clay_plaster',(.50,.375,.235),nk=1.5)),('white',soft(scan('white_rough_plaster',(.60,.55,.46),sat=.6,nk=1.1),.42)),('grey',scan('grey_plaster_02',(.40,.335,.25),nk=1.4)),('ruin',scan('damaged_plaster',(.38,.28,.20),nk=1.2)),
('cobble',scan('cobblestone_floor_08',(.21,.19,.165),sat=.55,nk=1.3,flat=1)),('marble',scan('marble_01',(.56,.52,.45),sat=.5)),('planks',scan('weathered_brown_planks',(.155,.085,.045),rot=1,nk=1.4)),('light',scan('brown_planks_09',(.34,.21,.11),rot=1,nk=1.3)),
('cedar',cedar()),('zelA',zellige([B,G,WH,WH,G,B,Y,B,Y])),('zelB',zellige([K0,B,WH,WH,Y,G,K0,G,BR])),('stucco',stucco2()),('leather',scan('brown_leather',(.30,.30,.30),sat=.0,nk=1.6)),('linen',scan('rough_linen',(.62,.62,.62),sat=0,nk=1.8)),('reed',reed()),('gtile',gtile()),
('brass',metal('#b98d3e')),('iron',metal('#3a342d')),('pise',scan('medieval_wall_01',(.47,.31,.18),sat=.8,nk=1.5)),('rugA',rug(['#8e241c','#1d2a50','#d9a641','#e9dcc0'],1)),('rugB',rug(['#e3d5b8','#46281a','#a94f28','#2a4766'],2)),('clay',scan('clay_plaster',(.55,.55,.55),sat=0,nk=.7)),('scrollB',scroll('#1b3f91',0,'#c79a4a')),('scrollG',scroll('#175a3c',0,'#c9a55c')),('scale',scale_()),('script',frieze()),('leaf',leaf_('#2f5a22','#5f8a35','#a9bf72')),('bloom',leaf_('#a81b62','#d94c97','#f0a4cb')),('glaze',glaze()),('check',check())]
C=np.concatenate([a[0] for _,a in LAY]).clip(0,255).astype(np.uint8); N=np.concatenate([a[1] for _,a in LAY]).clip(0,255).astype(np.uint8)
Image.fromarray(C).save(ROOT+'/site/mat-c.jpg',quality=80); Image.fromarray(N).save(ROOT+'/site/mat-n.jpg',quality=80,subsampling=0); print({n:i for i,(n,_) in enumerate(LAY)}, C.shape)
o=Image.new('RGB',(8*260,8*260))
for i,(n,a) in enumerate(LAY):
    for k in (0,1): o.paste(Image.fromarray(a[k].clip(0,255).astype(np.uint8)).resize((256,256)),((i%8)*260,(i//8*2+k)*260))
o.save(WORK+'/ref/mats.jpg')
