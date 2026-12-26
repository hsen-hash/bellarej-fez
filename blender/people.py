# People of the medina: MakeHuman bodies (CC0), a gait from joint-angle curves, and a cloth-simulated djellaba.
# python3 people.py <variant> -> out/<variant>.npz (rest mesh, per-frame positions) and a preview render
import os; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK = os.environ.get('WORK', ROOT + '/work')
import bpy, sys, os, math, numpy as np, addon_utils, time, bmesh
from mathutils import Matrix, Vector, Quaternion
from skimage import measure
S=WORK; MH=S+'/mh/x/usr/share/makehuman/data'; OUT=S+'/people'; os.makedirs(OUT,exist_ok=True)
VAR={ # gender 1 male; hood up/down; skin; cap
 'man':dict(g=1,age=.55,w=.5,m=.55,h=.55,hood=True,skin='middleage_lightskinned_male_diffuse2',tone=(.80,.66,.56)),
 'elder':dict(g=1,age=.86,w=.55,m=.4,h=.45,hood=False,cap=True,skin='old_lightskinned_male_diffuse',tone=(.82,.70,.60)),
 'woman':dict(g=0,age=.5,w=.52,m=.45,h=.5,hood=True,scarf=True,skin='young_lightskinned_female_diffuse2',tone=(.86,.72,.62))}
name=sys.argv[1]; V=VAR[name]; t0=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
addon_utils.extensions_refresh(); addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,persistent=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
mac=TargetService.get_default_macro_info_dict(); mac.update(gender=V['g'],age=V['age'],weight=V['w'],muscle=V['m'],height=V['h']); mac['race']=dict(asian=.0,caucasian=.72,african=.28)
body=HumanService.create_human(macro_detail_dict=mac); rig=HumanService.add_builtin_rig(body,'default')
for m in list(body.modifiers):
    if m.type=='MASK': body.modifiers.remove(m)
# bake shape keys
bpy.context.view_layer.objects.active=body
if body.data.shape_keys: body.shape_key_add(name='mix',from_mix=True); co=np.array([v.co for v in body.data.shape_keys.key_blocks['mix'].data]); body.shape_key_clear(); body.data.vertices.foreach_set('co',co.ravel())
bpy.context.view_layer.update()
B={b.name:(np.array(rig.matrix_world@b.head_local),np.array(rig.matrix_world@b.tail_local)) for b in rig.data.bones}
zmin=min((body.matrix_world@v.co).z for v in body.data.vertices if v.groups and any(body.vertex_groups[g.group].name=='body' for g in v.groups)); print('zmin',zmin,'height',B['head'][1][2])
# ---------- gait: angles in degrees over one cycle, from standard normal-walking curves
N=24
cyc=lambda pts:(lambda x:np.interp(x%1,np.linspace(0,1,len(pts)),pts))
def smooth(pts):
    f=cyc(pts); x=np.arange(240)/240; y=f(x); k=np.exp(-.5*((np.arange(240)-120)/7.)**2); k/=k.sum(); y=np.real(np.fft.ifft(np.fft.fft(y)*np.fft.fft(np.roll(k,-120)))); return lambda p:np.interp((p%1)*240,np.arange(241),np.append(y,y[0]))
HIP=smooth([24,22,16,9,2,-4,-8,-7,2,14,22,26,24]); KNEE=smooth([5,14,15,10,6,5,9,26,48,52,34,10,5]); ANK=smooth([0,-4,2,5,8,10,8,-10,-13,-4,1,2,0])
rest={b.name:b.matrix_local.to_3x3() for b in rig.data.bones}
def rot(n,*ar): # rotations about world axes, applied in the parent's moved frame
    R=Matrix.Identity(3)
    for ax,d in ar: R=Matrix.Rotation(math.radians(d),3,ax)@R
    pb=rig.pose.bones[n]; pb.rotation_mode='QUATERNION'; M=rest[n]; pb.rotation_quaternion=(M.inverted()@R@M).to_quaternion()
def arm_down(s):
    a=np.array(B[f'upperarm01.{s}'][0]); b=np.array(B[f'lowerarm01.{s}'][0]); d=b-a; return math.degrees(math.atan2(abs(d[0]),-d[2]))
AD=arm_down('L')
def pose(p,amt=1,drop=1):
    for s,o,sg in (('L',0,1),('R',.5,-1)):
        q=p+o; rot(f'upperleg01.{s}',('X',-HIP(q)*amt)); rot(f'lowerleg01.{s}',('X',KNEE(q)*amt)); rot(f'foot.{s}',('X',-ANK(q)*amt))
        sw=math.cos(2*math.pi*q); rot(f'upperarm01.{s}',('Y',sg*(AD-11)*drop),('X',(10*sw+3)*amt)); rot(f'lowerarm01.{s}',('X',-(13-6*sw)*amt*drop)); rot(f'clavicle.{s}',('Y',0))
    c=math.cos(2*math.pi*p); s=math.sin(2*math.pi*p); rot('spine05',('Z',3.5*c*amt),('Y',1.6*s*amt)); rot('spine02',('Z',-6*c*amt),('X',2)); rot('neck01',('Z',2.5*c*amt))
    r=rig.pose.bones['root']; r.location=(0,0,0); bpy.context.view_layer.update()
    lo=min((rig.matrix_world@rig.pose.bones[n].tail).z for n in ('toe2-1.L','toe2-1.R')); lo=min(lo,min((rig.matrix_world@rig.pose.bones[n].head).z-(B[n][0][2]-zmin)+.0 for n in ('foot.L','foot.R'))); 
    M=rest['root']; dz=-(lo-min(zmin+.0,B['toe2-1.L'][1][2])); r.location=M.inverted()@Vector((0,0,dz*.85))
PRE=30; REST=26; WALK=PRE+N*3; TOT=WALK+REST; sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=TOT+1
for f in range(1,TOT+2):
    k=min(1,(f-1)/PRE); k=k*k*(3-2*k); u=max(0,min(1,(f-WALK-2)/12)); pose((f-1-PRE)/N,k*(1-u*u*(3-2*u)),k)
    for pb in rig.pose.bones:
        if pb.rotation_mode=='QUATERNION' and pb.name in ('spine05','spine02','neck01') or any(pb.name.startswith(x) for x in ('upperleg01','lowerleg01','foot','upperarm01','lowerarm01')): pb.keyframe_insert('rotation_quaternion',frame=f)
    rig.pose.bones['root'].keyframe_insert('location',frame=f)
# ---------- the djellaba: a signed-distance shell round the resting body, opened at hem, cuffs and face
h=.021; hd=B['head']; top=hd[1][2]; sh=[B[f'upperarm01.{s}'][0] for s in 'LR']; sw=abs(sh[0][0]); shz=sh[0][2]; hz=B['upperleg01.L'][0][2]; cy=(B['spine03'][0][1]+B['upperleg01.L'][0][1])/2
nk=B['neck01'][0]; HC=np.array([0,(hd[0][1]+hd[1][1])/2-.012,top-.105]) ; print('hd',hd,'sh',shz,sw,'nk',nk)
xs=np.arange(-.98,.98,h); ys=np.arange(-.42,.42,h); zs=np.arange(zmin-.3,top+.2,h); X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij')
smin=lambda a,b,k:(lambda q:np.minimum(a,b)-q*q*k*.25)(np.maximum(k-np.abs(a-b),0)/k)
def cone(a,b,ra,rb,sy=1):
    a,b=np.array(a),np.array(b); d=b-a; px,py,pz=X-a[0],(Y-a[1])/sy,Z-a[2]; t=np.clip((px*d[0]+py*d[1]+pz*d[2])/(d@d),0,1); return np.sqrt((px-d[0]*t)**2+(py-d[1]*t)**2+(pz-d[2]*t)**2)-(ra+(rb-ra)*t)
girth=.0 if V['g'] else .004
if not V['g']: BU=cone((-.075,cy-.075,shz-.2),(.075,cy-.075,shz-.2),.105,.105)
D=cone((0,cy,shz-.13),(0,cy,-.45),sw*.86,.345+girth,.80); D=smin(D,BU,.08) if not V['g'] else D; D=smin(D,cone((0,cy,hz+.12),(0,cy,hz-.05),.185+.05*V['w'],.2+.05*V['w'],.82),.1)
for s in 'LR':
    a=B[f'upperarm01.{s}'][0]; e=B[f'lowerarm01.{s}'][0]; w=B[f'wrist.{s}'][0]; c0=B[f'clavicle.{s}'][0]
    D=smin(D,cone((np.sign(a[0])*.05,cy+.01,shz+.0),a,.085,.082,1.0),.07); D=smin(D,cone(a,e,.09,.098),.07); D=smin(D,cone(e,w+(w-e)*.12,.095,.112),.03)
if V.get('scarf'):
    H=cone((0,HC[1]+.016,HC[2]-.015),(0,HC[1]+.026,HC[2]+.02),.108,.104,1.08); H=smin(H,cone((0,nk[1]+.012,nk[2]+.05),(0,nk[1]-.01,shz+.02),.082,.11),.06); D=smin(D,H,.03)
elif V['hood']:
    H=cone((0,HC[1]+.012,HC[2]-.02),(0,HC[1]+.02,HC[2]+.035),.118,.112,1.12); H=smin(H,cone((0,HC[1]+.06,HC[2]+.05),(0,HC[1]+.19,HC[2]+.0),.075,.02),.09); H=smin(H,cone((0,nk[1]+.015,nk[2]+.05),(0,nk[1]-.005,shz+.03),.105,.12),.07); D=smin(D,H,.05)
else:
    D=smin(D,cone((0,nk[1]+.01,nk[2]+.055),(0,nk[1],shz),.08,.1),.05); D=smin(D,cone((-.07,cy+.085,shz+.045),(.07,cy+.085,shz+.045),.038,.038),.05); D=smin(D,cone((0,cy+.105,shz+.02),(0,cy+.115,shz-.17),.05,.015),.05)
v,fc,_,_=measure.marching_cubes(D,0,spacing=(h,h,h)); v+=[xs[0],ys[0],zs[0]]; fc=fc[:,::-1] if False else fc
hem=.085+zmin
def app(o,m): bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=m)
def active(o):
    for q in bpy.data.objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
me=bpy.data.meshes.new('robe'); me.from_pydata([tuple(p) for p in v],[],[tuple(map(int,f)) for f in fc]); robe=bpy.data.objects.new('robe',me); sc.collection.objects.link(robe); active(robe)
m=robe.modifiers.new('d','DECIMATE'); m.ratio=min(1,6300/len(me.polygons)); app(robe,'d'); m=robe.modifiers.new('s','SMOOTH'); m.factor=.5; m.iterations=3; app(robe,'s')
vv=[np.array(q.co) for q in robe.data.vertices]; ff=[tuple(p.vertices) for p in robe.data.polygons]
def clip(co,no,sel): # exact half-space cut of the triangles whose corners satisfy sel; keeps the side behind the plane
    global ff
    co=np.array(co); no=np.array(no)/np.linalg.norm(no); d=[float((p-co)@no) for p in vv]; ok=[bool(sel(p)) for p in vv]; E={}; out=[]
    for t in range(len(vv)):
        if ok[t] and abs(d[t])<.006: vv[t]=vv[t]-no*d[t]; d[t]=0.
    def x(a,b):
        k=(min(a,b),max(a,b))
        if k not in E: t=d[a]/(d[a]-d[b]); vv.append(vv[a]+(vv[b]-vv[a])*t); d.append(0.); ok.append(True); E[k]=len(vv)-1
        return E[k]
    for f in ff:
        if not any(ok[a] for a in f) or all(d[a]<=0 for a in f): out.append(f); continue
        if not all(ok[a] for a in f):
            out.append(f); continue
        if all(d[a]>=0 for a in f): continue
        p=[]
        for a,b in zip(f,f[1:]+f[:1]):
            if d[a]<=0: p.append(a)
            if d[a]*d[b]<0: p.append(x(a,b))
        out+= [(p[0],p[q],p[q+1]) for q in range(1,len(p)-1)]
    ff=out
clip((0,0,hem),(0,0,-1),lambda c:c[2]<1.15)
for s in 'LR':
    w=B[f'wrist.{s}'][0]; e=B[f'lowerarm01.{s}'][0]; d=(w-e)/np.linalg.norm(w-e); clip(w-d*.012,d,lambda c,e=e,d=d,w=w:(c-w)@d>-.16 and abs(c[0])>abs(e[0])-.02 and c[0]*e[0]>0)
if V['hood']: clip((0,HC[1]-.05,HC[2]-.02),(0,-1,.16),lambda c:c[2]>HC[2]-(.105 if V.get('scarf') else .15)-.02 and abs(c[0])<.2)
else: clip((0,nk[1]-.01,nk[2]+.012),(0,-.4,.9),lambda c:c[2]>nk[2]-.09 and abs(c[0])<.16)
us=sorted({a for f in ff for a in f}); mp={a:i for i,a in enumerate(us)}; me=bpy.data.meshes.new('robe2'); me.from_pydata([tuple(vv[a]) for a in us],[],[tuple(mp[a] for a in f) for f in ff if len(set(f))==3]); robe.data=me
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); print('robe',len(me.vertices),len(me.polygons))
# pins: shoulders and hood ride on the body, the rest hangs
rco=np.array([v.co for v in robe.data.vertices]); d2=np.maximum(0,shz-.03-rco[:,2]); pin=np.clip(1-d2/.09,0,1); pin*=np.clip(1-(np.abs(rco[:,0])-sw*.95)/.07,0,1)
if V['hood']: pin=np.maximum(pin*.9,np.clip((rco[:,2]-(HC[2]-.12))/.08,0,1)*.93)
g=robe.vertex_groups.new(name='pin')
for i,p in enumerate(pin):
    if p>.001: g.add([i],float(p),'REPLACE')
def bone_w(p):
    r={}; z,x=p[2],abs(p[0]); s='.L' if p[0]*B['upperarm01.L'][0][0]>0 else '.R'
    if z>nk[2]+.06 and x<.2: r['head']=1.
    else:
        t=float(np.clip((x-sw*.8)/(sw*.35),0,1)); r['spine01']=1-t; r['upperarm01'+s]=t
    return r
for i,p in enumerate(rco):
    for b,w in bone_w(p).items():
        if w>0: (robe.vertex_groups.get(b) or robe.vertex_groups.new(name=b)).add([i],w,'REPLACE')
a=robe.modifiers.new('arm','ARMATURE'); a.object=rig
c=robe.modifiers.new('cloth','CLOTH'); q=c.settings; q.quality=7; q.mass=.22; q.tension_stiffness=q.compression_stiffness=22; q.shear_stiffness=8; q.bending_stiffness=.35; q.tension_damping=q.compression_damping=8; q.shear_damping=6; q.bending_damping=.8; q.air_damping=1.2; q.vertex_group_mass='pin'; q.pin_stiffness=6
c.collision_settings.collision_quality=4; c.collision_settings.distance_min=.006; c.collision_settings.use_self_collision=False; c.point_cache.frame_start=1; c.point_cache.frame_end=TOT+1
# collider: body only, light
col=body.copy(); col.data=body.data.copy(); sc.collection.objects.link(col); bi=body.vertex_groups['body'].index
bm=bmesh.new(); bm.from_mesh(col.data); dl=bm.verts.layers.deform.active; bmesh.ops.delete(bm,geom=[x for x in bm.verts if bi not in x[dl]],context='VERTS'); bm.to_mesh(col.data); bm.free()
k=col.modifiers.new('col','COLLISION'); col.collision.thickness_outer=.009; col.collision.cloth_friction=4; col.collision.damping=.6
# ---------- what shows: head, hands and shins of the body; babouches, eyes and cap
def part(o,keep,ratio):
    q=o.copy(); q.data=o.data.copy(); sc.collection.objects.link(q); bm=bmesh.new(); bm.from_mesh(q.data); bmesh.ops.delete(bm,geom=[x for x in bm.verts if not keep(x.co)],context='VERTS'); bm.to_mesh(q.data); bm.free(); q.modifiers.clear(); active(q); m=q.modifiers.new('d','DECIMATE'); m.ratio=ratio; app(q,'d'); a=q.modifiers.new('arm','ARMATURE'); a.object=rig; return q
wr=B['wrist.L'][0]; ax=abs(wr[0])-.05; ank=B['foot.L'][0][2]
skin=[part(col,lambda c:c.z>nk[2]-.05 and abs(c.x)<.14,.42),part(col,lambda c:abs(c.x)>ax,.2),part(col,lambda c:zmin+.04<c.z<B['lowerleg01.L'][0][2] and abs(c.x)<.35,.22)]
def solid(D,bone,n,nm):
    v,f,_,_=measure.marching_cubes(D,0,spacing=(.012,)*3); return v,f
def grid(c,r):
    c=np.array(c); a=[np.arange(c[i]-r[i],c[i]+r[i],.012) for i in range(3)]; return np.meshgrid(*a,indexing='ij'),[q[0] for q in a]
def prop(D,o0,n,wt,nm,cutz=None):
    v,f,_,_=measure.marching_cubes(D,0,spacing=(.012,)*3); v+=o0; me=bpy.data.meshes.new(nm); me.from_pydata([tuple(p) for p in v],[],[tuple(map(int,q)) for q in f]); o=bpy.data.objects.new(nm,me); sc.collection.objects.link(o); active(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=min(1,n/len(me.polygons)); app(o,'d'); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for i,vv in enumerate(o.data.vertices):
        for b,w in wt(vv.co): (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i],w,'REPLACE')
    a=o.modifiers.new('arm','ARMATURE'); a.object=rig; return o
props=[]
for s_ in 'LR':
    fo=B[f'foot.{s_}'][0]; to=B[f'toe2-1.{s_}'][1]; sg=np.sign(fo[0]); (X,Y,Z),o0=grid(((fo[0]+to[0])/2,(fo[1]+to[1])/2,zmin+.03),(.12,.24,.09))
    D=smin(cone((fo[0],fo[1]+.035,zmin+.036),(to[0]*.6+fo[0]*.4,to[1]+.05,zmin+.03),.043,.049),cone((to[0],to[1]+.03,zmin+.026),(to[0]-sg*.012,to[1]-.035,zmin+.024),.036,.012),.03); D=np.maximum(D,-(Z-zmin-.002)); D=np.maximum(D,-np.maximum(cone((fo[0],fo[1]+.03,zmin+.05),(fo[0],fo[1]-.03,zmin+.09),.034,.05),-(Z-zmin-.028)))
    props.append(('shoe',prop(D,o0,420,lambda c,n=f'foot.{s_}':[(n,1.)],'shoe')))
eg=[body.vertex_groups[f'helper-{k}-eye'].index for k in 'lr']
for gi in eg:
    P=np.array([v.co for v in body.data.vertices if any(g.group==gi for g in v.groups)]); c=P.mean(0) if len(P) else None; r=(P.max(0)-P.min(0)).max()/2; print('eye',c,r)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=10,radius=r*.985,location=(0,0,0),rotation=(0,0,0)); o=bpy.context.object; o.data.transform(Matrix.Translation(Vector(c))@Matrix.Rotation(math.pi/2,4,'X')); g=o.vertex_groups.new(name='head'); g.add(list(range(len(o.data.vertices))),1,'REPLACE'); a=o.modifiers.new('arm','ARMATURE'); a.object=rig; o['c']=[float(q) for q in c]; o['r']=float(r); props.append(('eye',o))
if V.get('cap'):
    (X,Y,Z),o0=grid((0,HC[1]+.01,HC[2]+.03),(.13,.15,.12)); D=cone((0,HC[1]+.008,HC[2]-.01),(0,HC[1]+.012,HC[2]+.036),.094,.09,1.17); D=np.maximum(D,-(Z-(HC[2]+.02)-(HC[1]+.01-Y)*.16)); props.append(('cap',prop(D,o0,420,lambda c:[('head',1.)],'cap')))
print('setup',time.time()-t0)
parts=[('robe',robe)]+[('skin',o) for o in skin]+props; fr=[[] for _ in parts]
def grab():
    dg=bpy.context.evaluated_depsgraph_get()
    for k,(n,o) in enumerate(parts):
        e=o.evaluated_get(dg); p=np.empty(len(e.data.vertices)*3); e.data.vertices.foreach_get('co',p); fr[k].append(p.reshape(-1,3))
for f in range(1,TOT+1):
    sc.frame_set(f)
    if WALK-N<f<=WALK+1 or f==TOT: grab()
print('sim',time.time()-t0)
import pickle; out=[]
for k,(n,o) in enumerate(parts):
    me=o.data; uv=me.uv_layers.active.data if n=='skin' else None; F=[]; U=[]
    for p in me.polygons:
        l=list(p.loop_indices); v_=list(p.vertices)
        for q in range(1,len(l)-1): F.append((v_[0],v_[q],v_[q+1])); U.append([tuple(uv[l[z]].uv) if uv else (0,0) for z in (0,q,q+1)])
    out.append(dict(kind=n,F=np.array(F),U=np.array(U),rest=np.array([v.co for v in me.vertices]),fr=np.array(fr[k],np.float32),meta={q:list(o[q]) if q=='c' else o[q] for q in o.keys() if q in 'cr'}))
print([(d['kind'],len(d['F'])) for d in out])
hb=[(list(p.vertices),[tuple(body.data.uv_layers.active.data[l].uv) for l in p.loop_indices]) for p in col.data.polygons]
pickle.dump(dict(parts=out,V=V,zmin=zmin,HC=HC,nk=nk,shz=shz,hem=hem,sw=sw,hv=np.array([v.co for v in col.data.vertices]),hf=[list(p.vertices) for p in col.data.polygons],hu=[[tuple(col.data.uv_layers.active.data[l].uv) for l in p.loop_indices] for p in col.data.polygons]),open(f'{OUT}/{name}.pkl','wb'))
# preview
sc.frame_set(WALK-N+3); mt=bpy.data.materials.new('r'); mt.use_nodes=True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.42,.28,.15,1); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9; robe.data.materials.append(mt); [setattr(p,'use_smooth',True) for p in robe.data.polygons]
sk=bpy.data.materials.new('s'); sk.use_nodes=True; im=sk.node_tree.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'{MH}/skins/textures/{V["skin"]}.png'); sk.node_tree.links.new(im.outputs[0],sk.node_tree.nodes['Principled BSDF'].inputs['Base Color']); col.hide_render=True; body.hide_render=True; [(o.data.materials.clear(),o.data.materials.append(sk),[setattr(p,'use_smooth',True) or setattr(p,'material_index',0) for p in o.data.polygons]) for o in skin]; col.data.materials.clear(); col.data.materials.append(sk); [setattr(p,'use_smooth',True) for p in col.data.polygons]; [setattr(p,'material_index',0) for p in col.data.polygons]; body.hide_render=True
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=False; sc.render.resolution_x=390; sc.render.resolution_y=680
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.7,.9,1); sc.world=w; l=bpy.data.objects.new('l',bpy.data.lights.new('l','SUN')); l.data.energy=3.2; l.rotation_euler=(.8,.25,-.5); sc.collection.objects.link(l)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=62
for i,an in enumerate((-.6,1.5)):
    cam.location=(math.sin(an)*4.2,-math.cos(an)*4.2,1.15); cam.rotation_euler=(Vector((0,0,.92))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=f'{OUT}/{name}{i}.png'; bpy.ops.render.render(write_still=True)
print('done',time.time()-t0)
