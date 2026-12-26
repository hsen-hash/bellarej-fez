# original score for the demo film: plucked strings in Hijaz, frame drum, wind, and a bell when the star is found
import numpy as np, sys, wave
SR=44100; T=float(sys.argv[2]); star=float(sys.argv[3]); mont=float(sys.argv[4]); end=float(sys.argv[5]); n=int(T*SR); R=np.random.default_rng(7); L=np.zeros(n+SR*6); Rr=np.zeros(n+SR*6)
def put(x,t,v,pan=0):
    i=int(t*SR)
    if i<0 or i>=n: return
    x=x[:len(L)-i]; L[i:i+len(x)]+=x*v*np.sqrt((1-pan)/2); Rr[i:i+len(x)]+=x*v*np.sqrt((1+pan)/2)
def pluck(f,d=2.6,br=.5,damp=.996): # a string: noise burst round a delay line, with a wooden body
    N=int(SR/f); fr=SR/f-N; b=R.uniform(-1,1,N); k=np.ones(5)/5; b=np.convolve(np.r_[b,b,b],k,'same')[N:2*N]*(1-br)+b*br; b-=b.mean(); m=int(d*SR); o=np.empty(m); o[:N]=b
    i=N
    while i<m:
        j=min(m,i+N); s=o[i-N:j-N]; p=np.r_[o[i-N-1] if i>N else 0,s[:-1]]; o[i:j]=damp*((.5+fr*.0)*s+.5*p); i=j
    o*=np.exp(-np.arange(m)/SR*1.1); F=np.fft.rfft(o); q=np.fft.rfftfreq(m,1/SR); F*=.35+1.5*np.exp(-((q-210)/120)**2)+.8*np.exp(-((q-430)/200)**2)+.25*(q>900); o=np.fft.irfft(F,m); o[-400:]*=np.linspace(1,0,400); return o/np.abs(o).max()
def drum(f=78,d=.5,sn=.25): t=np.arange(int(d*SR))/SR; x=np.sin(2*np.pi*(f*t+14*(1-np.exp(-t*30))/30))*np.exp(-t*9)+sn*R.normal(size=len(t))*np.exp(-t*38); return x/np.abs(x).max()
def tak(): t=np.arange(int(.12*SR))/SR; x=R.normal(size=len(t)); x=np.diff(np.r_[0,x])*np.exp(-t*60)+.5*np.sin(2*np.pi*410*t)*np.exp(-t*45); return x/np.abs(x).max()
def bell(f,d=3.5): t=np.arange(int(d*SR))/SR; return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in ((1,1,1.4),(2.01,.5,2.2),(3.02,.25,3.4),(4.2,.12,5)))
D=146.83; H=[0,1,4,5,7,8,10]; note=lambda k:D*2**((H[k%7]+12*(k//7))/12)
beat=.58333; cache={}
def P(k,t,v,pan=0,**a):
    if k not in cache: cache[k]=pluck(note(k),**a)
    put(cache[k],t+R.normal()*.006,v*(1+R.normal()*.08),pan)
def lick(ns,t,s,v,pan=.12):
    for k,l in ns:
        if k is not None: P(k,t,v,pan)
        if k is not None and l>=2: P(k,t+s*1.5,v*.35,pan)
        t+=l*s
    return t
# free opening over a low drone
P(0,.15,.5,-.2); P(-7,.15,.55,-.2); lick([(4,2),(3,1),(2,1),(3,1),(2,1),(1,1),(0,3)],.7,beat*.5,.42)
S0=beat*7; bar=beat*4; A=[(0,1),(1,1),(2,1),(1,1),(2,1),(3,1),(4,2)]; B=[(5,1),(4,1),(3,1),(2,1),(3,1),(2,1),(1,2)]; C=[(4,1),(4,1),(5,1),(4,1),(3,1),(2,1),(1,1),(0,1)]; E=[(7,1),(6,1),(5,1),(4,1),(5,1),(4,1),(3,1),(2,1)]
t=S0; i=0
while t<star-bar*.6: lick([A,B,C,B][i%4],t,beat*.5,.4); t+=bar; i+=1
P(-7,star,.7,-.2); P(0,star+.02,.5,-.1); lick([(4,2),(5,1),(4,1),(2,2),(1,1),(0,4)],star+beat*1.5,beat*.75,.36)
t=mont; i=0
while t<end-.2: lick([E,A,E,C][i%4],t,beat*.5,.46); t+=bar; i+=1
P(-7,end,.8,-.2); P(0,end+.03,.6); P(4,end+.08,.5,.1); lick([(2,2),(1,1),(0,1),(1,1),(0,5)],end+beat*1.5,beat,.34)
for a,b,v in ((S0,star-.1,.8),(mont,end,1.05)):
    t=a
    while t<b-.05:
        for q,k,w in ((0,'d',1),(.5,'t',.35),(1,'t',.6),(2,'d',.75),(2.5,'d',.4),(3,'t',.65),(3.5,'t',.3)):
            u=t+q*beat
            if u<b: put(drum() if k=='d' else tak(),u,(.5 if k=='d' else .13)*w*v,-.1 if k=='d' else .3)
        if t+bar<b+bar: P(-7,t,.42,-.25)
        t+=bar
put(drum(60,1.2,.05),end,.7)
for j,f in enumerate((587.33,739.99,880,1174.66)): put(bell(f),star+j*.11,.11,(-.4,.3,-.1,.4)[j])
for j,f in enumerate((587.33,880,1174.66)): put(bell(f),end+.3+j*.16,.06,.2*j-.2)
# air: slow filtered noise, louder in flight
m=len(L); w=R.normal(size=m); F=np.fft.rfft(w); q=np.fft.rfftfreq(m,1/SR); F*=np.exp(-((np.log(np.maximum(q,1)/420))/.75)**2); w=np.fft.irfft(F,m); w/=w.std(); tt=np.arange(m)/SR; env=.045*np.exp(-((tt-4)/3.6)**4)+.012+.03*(tt>end); env=np.convolve(env,np.ones(4000)/4000,'same')*(1+.35*np.sin(tt*.9)); L+=w*env; Rr+=np.roll(w,900)*env
# a tiled court's worth of echo
ir=R.normal(size=(2,int(1.7*SR)))*np.exp(-np.arange(int(1.7*SR))/SR*3.6); Z=1<<int(np.ceil(np.log2(m+ir.shape[1]))); out=[]
for x,h in ((L,ir[0]),(Rr,ir[1])): h=h/np.sqrt((h**2).sum()); y=np.fft.irfft(np.fft.rfft(x,Z)*np.fft.rfft(h,Z),Z)[:m]; out.append(x+.22*y)
o=np.stack(out,1)[:n]; o=np.tanh(o/np.percentile(np.abs(o),99.9)*.95)*.82; f=int(1.6*SR); o[-f:]*=np.linspace(1,0,f)[:,None]**1.3; o[:800]*=np.linspace(0,1,800)[:,None]
W=wave.open(sys.argv[1],'wb'); W.setnchannels(2); W.setsampwidth(2); W.setframerate(SR); W.writeframes((o*32767).astype('<i2').tobytes()); W.close(); print('peak',np.abs(o).max().round(2),'rms per 3 s',[round(float(np.sqrt((o[int(k*SR):int((k+3)*SR)]**2).mean())),3) for k in range(0,int(T)-1,3)])
