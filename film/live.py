# puts the recording in its window, with pointer, clicks and slow zooms; writes raw RGB
import sys, json
from multiprocessing import Pool
from PIL import Image, ImageDraw
S=sys.argv[1]; ONLY=[int(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else None
SEG=[]; 
for k in 'abcd':
    L=json.load(open(f'{S}/live/{k}/log.json')); SEG+=[(k,i,l) for i,l in enumerate(L) if k!='c' or i>=218]
SEG=SEG[:900]; N=len(SEG); PX,PY=96,138; HOT={'arrow':(3,2),'hand':(11.8,3),'cross':(16,16)}
start={k:next(i for i,s in enumerate(SEG) if s[0]==k) for k in 'abcd'}
def ease(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
# camera: frame, zoom, page point (css px) kept in view
clicks=[i for i in range(N) if SEG[i][2]['down'] and not (i and SEG[i-1][2]['down'])]
a_pin=[c for c in clicks if c<start['b']][-1]; read_b=next(i for i in range(start['b'],N) if SEG[i][2]['read']>0)
K=[(0,1,576,300),(a_pin-48,1,576,300),(a_pin-22,1.62,900,150),(start['b'],1.62,900,150),(start['b'],1,576,300),(read_b+4,1,576,300),(read_b+34,1.42,330,400),(start['c']-12,1.42,330,400),(start['c']+10,1,576,300),(N-62,1,576,300),(N-26,1.5,None,None),(N,1.5,None,None)]
def cam(i):
    for a,b in zip(K,K[1:]):
        if a[0]<=i<b[0]:
            e=ease((i-a[0])/(b[0]-a[0])); P=lambda q:(620,80) if q[2] is None else (PX+q[2]*1.5,PY+q[3]*1.5); (x,y),(u,v)=P(a),P(b); return a[1]+(b[1]-a[1])*e, x+(u-x)*e, y+(v-y)*e
    return 1,960,540
W={}
def go(i):
    if not W:
        W['w']=Image.open(f'{S}/win/win.png').convert('RGB'); W['m']=Image.new('L',(3456,1800),255); d=ImageDraw.Draw(W['m']); r=32; d.rectangle((0,1800-r,3456,1800),fill=0); d.rounded_rectangle((0,1600,3455,1799),r,fill=255)
        for k in HOT: W[k]=Image.open(f'{S}/win/{k}.png').convert('RGBA')
        W['w1']=W['w'].resize((1920,1080),Image.LANCZOS); W['m1']=W['m'].resize((1728,900),Image.LANCZOS)
    k,n,l=SEG[i]; z,cx,cy=cam(i); g=Image.open(f'{S}/live/{k}/{n:04d}.jpg').convert('RGB'); q=1 if z<1.001 else 2
    f=W['w1' if q==1 else 'w'].copy(); f.paste(g if q==1 else g.resize((3456,1800),Image.BICUBIC),(PX*q,PY*q),W['m1' if q==1 else 'm']); X,Y=(PX+l['x']*1.5)*q,(PY+l['y']*1.5)*q
    for c in clicks: # a ring spreads from each click
        t=(i-c)/14
        if 0<=t<1 and SEG[c][0]==k:
            o=Image.new('RGBA',f.size,(0,0,0,0)) if q==1 else None; r=(10+34*t)*q; al=int(230*(1-t)); box=(int(X-60*q),int(Y-60*q)); p=Image.new('RGBA',(120*q,120*q),(0,0,0,0)); ImageDraw.Draw(p).ellipse((60*q-r,60*q-r,60*q+r,60*q+r),outline=(255,200,97,al),width=5*q); f.paste(p,box,p)
    s={'pointer':'hand','crosshair':'cross'}.get(l['c'],'arrow'); c=W[s]; hx,hy=HOT[s]; sc=q*.5*(.88 if l['down'] else 1); c=c.resize((round(c.width*sc),round(c.height*sc)),Image.LANCZOS); f.paste(c,(round(X-hx*46/32*2*sc),round(Y-hy*46/32*2*sc)),c)
    if q==2: w,h=3840/z,2160/z; x=max(0,min(3840-w,cx*2-w/2)); y=max(0,min(2160-h,cy*2-h/2)); f=f.resize((1920,1080),Image.LANCZOS,box=(x,y,x+w,y+h))
    return f.tobytes()
if __name__=='__main__':
    if ONLY:
        for i in ONLY: Image.frombytes('RGB',(1920,1080),go(min(i,N-1))).save(f'{S}/win/t{i}.jpg',quality=92)
        print('frames',N,'segments',start,'clicks',clicks,'read',read_b); sys.exit()
    with Pool(3) as p:
        for x in p.imap(go,range(N),6): sys.stdout.buffer.write(x)
