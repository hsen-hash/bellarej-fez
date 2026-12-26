# writes the film's frames with their titles, as raw RGB. Times are seconds: title, from, to, fade
import sys
from multiprocessing import Pool
from PIL import Image
S=sys.argv[1]; T=[('q1',.25,2.15,.22),('q2',2.35,4.12,.22),('f',4.4,6.55,.22),('h',9.65,11.45,.22),('i',13.9,16.05,.22),('a',16.45,21.1,.22),('m1',21.1667,22.3333,0),('m2',22.3333,23.5,0),('m3',23.5,24.6667,0),('m4',24.6667,25.8333,0),('d',26.1,99,.35)]
P={}
def go(i):
    im=Image.open(f'{S}/cut/{i:04d}.jpg').convert('RGB'); t=i/30+1e-3
    if im.size!=(1920,1080): im=im.resize((1920,1080),Image.LANCZOS)
    for k,a,b,f in T:
        if a<=t<b:
            if k not in P: P[k]=Image.open(f'{S}/ttl/t/{k}.png').convert('RGBA')
            o=1 if not f else min(1,(t-a)/f,(b-t)/f); p=P[k]; im.paste(p.convert('RGB'),(0,0),p.getchannel('A').point(lambda v:int(v*o+.5)))
    return im.tobytes()
if __name__=='__main__':
    with Pool(3) as p:
        for x in p.imap(go,range(900),8): sys.stdout.buffer.write(x)
