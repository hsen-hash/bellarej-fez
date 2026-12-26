// Terrain, houses, walls and greenery, built from city.json (OpenStreetMap / Overture) and the elevation grids.
import * as T from './vendor/three.module.min.js';
import { lit } from './light.js'; import { TEX, GL } from './kit.js';
export const N = { x0: -2200, z0: -1300, w: 375, h: 285, s: 10 }, FAR = { x0: -13000, z0: -13000, w: 260, h: 260, s: 100 };
export const U = { gate: { value: new T.Vector3(0, -1e4, 0) }, night: { value: 0 }, time: { value: 0 } };
let near, far, img; const GW = 3750, GH = 2850; export const cells = new Int16Array(GW * GH).fill(-32768);
const bil = (a, g, x, z) => { let u = (x - g.x0) / g.s - .5, v = (z - g.z0) / g.s - .5; u = Math.max(0, Math.min(g.w - 1.001, u)); v = Math.max(0, Math.min(g.h - 1.001, v)); const i = u | 0, j = v | 0, f = u - i, k = v - j, p = j * g.w + i; return ((a[p] * (1 - f) + a[p + 1] * f) * (1 - k) + (a[p + g.w] * (1 - f) + a[p + g.w + 1] * f) * k) / 10; };
const inside = (x, z, m = 0) => x > N.x0 + m && x < N.x0 + N.w * N.s - m && z > N.z0 + m && z < N.z0 + N.h * N.s - m;
export const ground = (x, z) => inside(x, z, 6) ? bil(near, N, x, z) : bil(far, FAR, x, z);
export function top(x, z) { const g = ground(x, z), i = Math.floor(x - N.x0), j = Math.floor(z - N.z0); if (i < 0 || j < 0 || i >= GW || j >= GH) return g; const c = cells[j * GW + i]; return c === -32768 ? g : c / 10; }
export const edges = [];
export const hash = (a, b = 0) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

// Every footprint again as exact outlines on an 8 m grid: the cat walks on these, not on the 1 m raster
const PG = new Map(), pk = (i, j) => (i + 4096) * 8192 + j + 4096, note = (r, y, force, ceil) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (let i = 0; i < r.length; i += 2) { a = Math.min(a, r[i]); b = Math.max(b, r[i]); c = Math.min(c, r[i + 1]); d = Math.max(d, r[i + 1]); } const o = { r, y, force: !!force, ceil, a, b, c, d, lip: 0 }; for (let i = Math.floor(a / 8); i <= Math.floor(b / 8); i++) for (let j = Math.floor(c / 8); j <= Math.floor(d / 8); j++) { const k = pk(i, j); (PG.get(k) || PG.set(k, []).get(k)).push(o); } return o; };
// a space under a roof: floor height y for whoever is below ceil
export const room = (r, y, ceil) => note(r, y, true, ceil);
let lastPoly = null; export const parapet = (h) => { if (lastPoly) lastPoly.lip = h; };
const has = (r, x, z) => { let c = false; for (let n = r.length, i = 0, j = n - 2; i < n; j = i, i += 2) { const a = r[i + 1], b = r[j + 1]; if ((a > z) !== (b > z) && x < (r[j] - r[i]) * (z - a) / (b - a) + r[i]) c = !c; } return c; };
const rim = (r, x, z, w) => { for (let n = r.length, i = 0, j = n - 2; i < n; j = i, i += 2) { const ex = r[i] - r[j], ez = r[i + 1] - r[j + 1], t = Math.max(0, Math.min(1, ((x - r[j]) * ex + (z - r[j + 1]) * ez) / (ex * ex + ez * ez || 1))), dx = x - r[j] - ex * t, dz = z - r[j + 1] - ez * t; if (dx * dx + dz * dz < w * w) return true; } return false; };
export function exact(x, z, y = 1e9) { const l = PG.get(pk(Math.floor(x / 8), Math.floor(z / 8))), g = ground(x, z); let h = -1e9, under = null; if (l) for (const o of l) if (x >= o.a && x <= o.b && z >= o.c && z <= o.d && has(o.r, x, z)) { if (o.ceil !== undefined) { if (y < o.ceil) under = o.y ?? g; } else { const q = o.lip && y > o.y - 1 && rim(o.r, x, z, .14) ? o.y + o.lip : o.y; h = o.force ? q : Math.max(h, q); } } return under !== null ? under : h === -1e9 ? g : h; }
export function fill(r, y, force) { // scanline fill of a ring [x,z,...] with a surface height
  let a = 1e9, b = -1e9; for (let i = 1; i < r.length; i += 2) { a = Math.min(a, r[i]); b = Math.max(b, r[i]); }
  const n = r.length / 2, v = Math.round(y * 10); lastPoly = note(r, y, force);
  for (let j = Math.max(0, Math.floor(a - N.z0)); j <= Math.min(GH - 1, Math.floor(b - N.z0)); j++) {
    const z = j + N.z0 + .5, X = [];
    for (let i = 0, k = n - 1; i < n; k = i++) { const z1 = r[i * 2 + 1], z2 = r[k * 2 + 1]; if ((z1 > z) !== (z2 > z)) X.push(r[i * 2] + (z - z1) / (z2 - z1) * (r[k * 2] - r[i * 2])); }
    X.sort((p, q) => p - q);
    for (let q = 0; q + 1 < X.length; q += 2) for (let i = Math.max(0, Math.round(X[q] - N.x0)); i < Math.min(GW, Math.round(X[q + 1] - N.x0)); i++) { const p = j * GW + i; if (force || cells[p] < v) cells[p] = v; }
  }
}
// a ring pulled inwards by d, or null where it is too tight
const inset = (r, d) => { const n = r.length / 2, o = []; for (let i = 0; i < n; i++) { const p = (i + n - 1) % n, k = (i + 1) % n, ax = r[i * 2] - r[p * 2], az = r[i * 2 + 1] - r[p * 2 + 1], bx = r[k * 2] - r[i * 2], bz = r[k * 2 + 1] - r[i * 2 + 1], A = Math.hypot(ax, az), B = Math.hypot(bx, bz); if (A < .6 || B < .6) return null; const nx = az / A + bz / B, nz = -ax / A - bx / B, c = 1 + (ax * bx + az * bz) / A / B; if (c < .25) return null; o.push(r[i * 2] + nx * d / c, r[i * 2 + 1] + nz * d / c); } return has(o, r[0], r[1]) ? null : o; }, cap = (c) => c.map((v) => v * .86);
export const orient = (r) => { let a = 0; const n = r.length; for (let i = 0; i < n; i += 2) { const k = (i + 2) % n; a += r[i] * r[k + 1] - r[k] * r[i + 1]; } if (a < 0) return r; const o = []; for (let i = n - 2; i >= 0; i -= 2) o.push(r[i], r[i + 1]); return o; };

// once a buffer is on the graphics card its copy in memory is dropped (a lost context reloads the page, see main.js)
const spent = (g) => { for (const a of [...Object.values(g.attributes), g.index]) a.onUpload(function () { this.array = null; }); return g; };
export class Batch {
  constructor() { this.p = []; this.n = []; this.c = []; this.u = []; this.i = []; this.k = 0; }
  v(x, y, z, nx, ny, nz, c, a, u, w) { this.p.push(x, y, z); this.n.push(nx * 127, ny * 127, nz * 127, 0); this.c.push(c[0], c[1], c[2], a); this.u.push(u, w); return this.k++; }
  quad(P, c, a = 0, uv) { // four corners, counter-clockwise from outside
    const [A, B, C, D] = P, e = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], f = [D[0] - A[0], D[1] - A[1], D[2] - A[2]];
    let n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]; const l = Math.hypot(...n) || 1; n = n.map((q) => q / l);
    const L = Math.hypot(...e), M = Math.hypot(...f); uv = uv || [0, 0, L, 0, L, M, 0, M]; const s = this.k;
    P.forEach((q, i) => this.v(q[0], q[1], q[2], n[0], n[1], n[2], c, a, uv[i * 2], uv[i * 2 + 1])); this.i.push(s, s + 1, s + 2, s, s + 2, s + 3);
  }
  tri(A, B, C, c, a = 0) { this.quad([A, B, C, C], c, a); this.i.length -= 3; }
  wall(x1, z1, x2, z2, y0, y1, c, a = 0, u0 = 0) { const L = Math.hypot(x2 - x1, z2 - z1); this.last = { b: this, k: this.k, i: this.i.length, y0, y1, u0, c, a }; if (L < .05) return; this.quad([[x1, y0, z1], [x2, y0, z2], [x2, y1, z2], [x1, y1, z1]], c, a, [u0, 0, u0 + L, 0, u0 + L, y1 - y0, u0, y1 - y0]); }
  flat(r, y, c, a = 0, holes = []) { // horizontal polygon facing up
    const V = (q) => { const o = []; for (let i = 0; i < q.length; i += 2) o.push(new T.Vector2(q[i], -q[i + 1])); return o; }, pts = V(r), H = holes.map(V), s = this.k;
    [...pts, ...H.flat()].forEach((q) => this.v(q.x, y, -q.y, 0, 1, 0, c, a, q.x, -q.y)); for (const t of T.ShapeUtils.triangulateShape(pts, H)) { const all = [...pts, ...H.flat()], [A, B, C] = t.map((i) => all[i]); const up = (B.x - A.x) * (C.y - A.y) - (B.y - A.y) * (C.x - A.x) > 0; this.i.push(s + t[0], s + t[up ? 1 : 2], s + t[up ? 2 : 1]); }
  }
  prism(r, y0, y1, c, roof = c, a = 0, holes = [], lip = 0, open = false) { const n = r.length, W = []; for (let i = 0; i < n; i += 2) { const k = (i + 2) % n; this.wall(r[i], r[i + 1], r[k], r[k + 1], y0, y1 + lip, c, a, i * 7); W.push(this.last); } if (!open) for (const h of holes) for (let i = 0; i < h.length; i += 2) { const k = (i + 2) % h.length; this.wall(h[k], h[k + 1], h[i], h[i + 1], y0, y1, c, a, i * 5); } this.flat(r, y1, roof, a, holes); return W; }
  box(x, y, z, sx, sy, sz, ang, c, a = 0, roof) { const q = Math.cos(ang), s = Math.sin(ang), P = (u, w) => [x + u * q - w * s, z + u * s + w * q]; this.prism(orient([...P(-sx / 2, -sz / 2), ...P(sx / 2, -sz / 2), ...P(sx / 2, sz / 2), ...P(-sx / 2, sz / 2)]), y, y + sy, c, roof || c, a); }
  // cut rectangular openings [u0,u1,y0,y1,depth] out of a wall made by wall(): strips around them, a dark plug behind
  static cut(e, holes) { const w = e[6], b = w.b, L = Math.hypot(e[2] - e[0], e[3] - e[1]), ex = (e[2] - e[0]) / L, ez = (e[3] - e[1]) / L; for (let i = 0; i < 6; i++) b.i[w.i + i] = w.k; const H = holes.map((h) => [Math.max(.02, h[0]), Math.min(L - .02, h[1]), Math.max(w.y0, h[2]), Math.min(w.y1 - .05, h[3]), h[4]]).filter((h) => h[1] - h[0] > .1 && h[3] > h[2]).sort((p, q) => p[0] - q[0]), Q = (u0, u1, y0, y1, d = 0, c = w.c, a = w.a) => { if (u1 - u0 < .01 || y1 - y0 < .01) return; const P = (u, y) => [e[0] + ex * u + ez * d, y, e[1] + ez * u - ex * d], U = (u, y) => [w.u0 + u, y - w.y0]; b.quad([P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1)], c, a, [...U(u0, y0), ...U(u1, y0), ...U(u1, y1), ...U(u0, y1)]); }; let x = 0; for (const h of H) { if (h[0] < x) continue; Q(x, h[0], w.y0, w.y1); Q(h[0], h[1], w.y0, h[2]); Q(h[0], h[1], h[3], w.y1); Q(h[0] - .1, h[1] + .1, h[2] - .1, h[3] + .1, h[4] + .06, [26, 17, 10], 0); x = h[1]; } Q(x, L, w.y0, w.y1); }
  geo() { const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(this.p), 3)); g.setAttribute('normal', new T.BufferAttribute(new Int8Array(this.n), 4, true)); g.setAttribute('color', new T.BufferAttribute(new Uint8Array(this.c), 4, true)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(this.u), 2)); g.setIndex(new T.BufferAttribute(new Uint32Array(this.i), 1)); g.computeBoundingSphere(); g.computeBoundingSphere(); this.p = this.n = this.c = this.u = this.i = null; return spent(g); }
  mesh(m) { const o = new T.Mesh(this.geo(), m); o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false; return o; }
}
export const rgb = (h) => { const c = new T.Color(h); return [c.r * 255, c.g * 255, c.b * 255]; }; // linear, as the shader expects

const NOISE = `float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}`;
const PAVE = { value: null };
const patch = (m, frag, emis = '') => { m.onBeforeCompile = (s) => { lit(s); Object.assign(s.uniforms, { uNight: U.night, uTime: U.time, uC: TEX.c, uM: TEX.n, uP: PAVE });
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;varying vec3 vN;varying vec2 vM;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position;vN=normal;vM=uv;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + GL + 'uniform float uNight,uTime;uniform sampler2D uP;varying vec3 vW;varying vec3 vN;varying vec2 vM;vec3 glow=vec3(0.);vec2 tu=vec2(0.);vec4 tn=vec4(.5,.5,.9,0.);float tk=1.;' + NOISE).replace('#include <color_fragment>', '#include <color_fragment>\n' + frag).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughness,clamp(tn.b,.2,1.),tk);').replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nif(tk>0.)normal=tilt(normal,-vViewPosition,tu,(tn.xy*2.-1.)*tk);').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=glow;' + emis); }; m.customProgramCacheKey = () => frag; return m; };
const lay = (l, k = '1.') => `tu=vM/SZ[${l}]*${k};tn=texture(uM,vec3(tu,${l}.));vec3 tx=texture(uC,vec3(tu,${l}.)).rgb;`;
const LITE = matchMedia('(pointer:coarse)').matches || Math.min(screen.width, screen.height) < 600; // phones sample each wall once
export const MAT = {
  // Plaster: scanned limewash, earth and flaking render, one kind per house; windows set back in the wall by parallax; lamplight at night.
  // vColor.a is the house seed; 0 means a monument, with no windows.
  plaster: patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .95, side: T.DoubleSide }), `
    float sd=floor(vColor.a*255.+.5)/255.; float far=fwidth(vM.x)+fwidth(vM.y); float pk=fract(sd*37.7);
    int ly=sd<.02?0:abs(vN.y)>.5?2:pk<.42?0:pk<.68?1:pk<.86?2:3; vec3 mean=ly==0?vec3(.49,.39,.235):ly==1?vec3(.60,.55,.46):ly==2?vec3(.40,.335,.25):vec3(.38,.28,.20);
    tu=vM/SZ[ly]+sd*9.; vec3 bc=texture(uC,vec3(tu,float(ly))).rgb; tn=texture(uM,vec3(tu,float(ly))); ${LITE ? '' : 'bc=mix(bc,texture(uC,vec3(vec2(-tu.x,tu.y)*.77+vec2(.37,.61),float(ly))).rgb,smoothstep(.36,.64,vn(vM*.62+sd*70.)));'} bc/=mean; diffuseColor.rgb*=mix(vec3(1.),bc,.92*(1.-.6*smoothstep(.03,.2,far))); tn.xy=mix(vec2(.5),tn.xy,.62*(1.-smoothstep(.1,.22,far)));
    if(abs(vN.y)<.5){
      float st=vn(vec2(vM.x*.9+sd*90.,vM.y*.22))*.6+vn(vW.xz*1.7+vM.yy*1.3)*.4; diffuseColor.rgb*=.8+.34*st; diffuseColor.rgb*=mix(.66,1.,smoothstep(0.,5.,vM.y));
      glow+=vec3(1.,.5,.17)*uNight*.16*exp(-vM.y*.3)*step(.02,sd); if(sd>.02){ vec2 c=vec2(vM.x/3.3+sd*17.,(vM.y-1.2)/3.1),id=floor(c),f=fract(c); float r=h21(id+sd*31.); float vis=1.-smoothstep(.25,.9,far);
        float op=step(.5,id.y)*step(id.y>1.5?.42:.6,r); vec2 g=(f-vec2(.5,.55))*vec2(3.3,3.1); float w=.27+.24*fract(r*7.),hh=.5+.25*fract(r*13.); float ar=step(.5,fract(r*17.));
        #define HOLE(p) (step(abs((p).x),w)*step(-hh,(p).y)*mix(step((p).y,hh),1.-step(w,length(vec2((p).x,max(0.,(p).y-hh+w)))),ar))
        vec3 V=normalize(vW-cameraPosition),Tn=normalize(vec3(vN.z,0.,-vN.x)); float into=max(.12,-dot(V,vN)); vec2 sl=vec2(dot(V,Tn),V.y)/into; float ed=1.-smoothstep(.03,.12,far);
        float wi=HOLE(g)*op, bk=HOLE(g+sl*.26*ed); vec2 fa=abs(g)-vec2(w,hh); float fr=op*(1.-wi)*step(max(fa.x,fa.y),.1);
        vec3 wood=fract(r*29.)>.72?vec3(.05,.17,.12):fract(r*29.)>.5?vec3(.05,.11,.24):vec3(.13,.07,.035); vec2 g2=g+sl*.26*ed,g1=g+sl*.07*ed;
        vec3 leaf=wood*(.55+.7*step(.06,abs(fract(g2.x*5.)-.5)))*(.6+.5*step(.025,abs(g2.x))); vec3 rev=diffuseColor.rgb*(.42+.35*step(g.y,-hh+.1+abs(sl.y)*.3)); vec3 inn=mix(rev,leaf*(.35+.4*smoothstep(hh,-hh,g2.y)),bk);
        float gn=1.-smoothstep(.012,.045,far); float gr=max(step(.43,abs(fract(g1.x*6.5)-.5)),step(.45,abs(fract(g1.y*3.4+.5*sin(g1.x*20.4)*.16)-.5)))*gn; inn=mix(inn,vec3(.03,.026,.022)*(1.+1.4*step(.47,abs(fract(g1.x*6.5)-.5))),gr*.94);
        diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*1.16,fr*vis*ed); diffuseColor.rgb=mix(diffuseColor.rgb,inn,wi*vis); tk*=1.-wi*vis;
        float on=step(.45,fract(r*53.)); glow+=vec3(1.,.55,.2)*uNight*mix(.035*step(1.2,vM.y),wi*on*(bk*.9+.2)*(1.-gr)*1.6,vis);
        float dx=abs(fract(vM.x/6.7+sd*5.)-.5)*6.7,dr=smoothstep(.07,.16,far)*step(dx,.55)*step(vM.y,2.6)*step(.6,h21(vec2(floor(vM.x/6.7+sd*5.),sd)));
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.10,.055,.03),dr*vis); }
    } else { float st=vn(vW.xz*.55+sd*50.)*.5+vn(vW.xz*2.1)*.3+vn(vW.xz*7.)*.2,dk=smoothstep(.62,.8,vn(vW.xz*.33+sd*20.)); diffuseColor.rgb*=(.72+.5*st)*(1.-.22*dk); tk*=1.-smoothstep(.02,.12,far); }`),
  // Green glazed roof tiles
  tile: patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .6, side: T.DoubleSide }), lay(15) + `diffuseColor.rgb=tx*(.8+.5*vn(vW.xz*.9+vM*.4));`),
  // Rammed earth, with the square putlog holes of the scaffolding
  wall: patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: T.DoubleSide }), lay(18) + `diffuseColor.rgb*=tx/vec3(.47,.31,.18);
    float st=vn(vec2(vM.x*.35,vM.y*.9)); diffuseColor.rgb*=.78+.4*st; diffuseColor.rgb*=mix(.7,1.,abs(vN.y)>.5?1.:smoothstep(0.,4.,vM.y)); if(abs(vN.y)<.5){vec2 g=(fract(vec2(vM.x/2.2,vM.y/1.5))-.5)*vec2(2.2,1.5);float d=max(abs(g.x),abs(g.y));diffuseColor.rgb*=mix(1.,.3,(1.-smoothstep(.06,.075,d))*(1.-smoothstep(.1,.3,fwidth(vM.x))));diffuseColor.rgb*=1.-.18*smoothstep(.70,.74,abs(g.y))*(1.-smoothstep(.1,.4,fwidth(vM.x)));}
    glow+=vec3(1.,.5,.16)*uNight*.34*(abs(vN.y)<.5?exp(-max(vM.y,0.)*.28):0.);`),
};

const pic = (u) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = u; });
export async function load(progress) {
  const files = ['city.json', 'near.json', 'far.json']; let got = 0;
  const bufs = await Promise.all(files.map(async (f) => { const r = await fetch(f); if (!r.ok) throw Error(f + ' ' + r.status); const rd = r.body.getReader(), parts = []; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; progress(Math.min(.7, got / 2.4e6 * .7)); } return new Blob(parts).arrayBuffer(); }));
  const grid = (b) => Int16Array.from(JSON.parse(new TextDecoder().decode(b)).flat()); near = grid(bufs[1]); far = grid(bufs[2]); const [a, b] = await Promise.all([pic('near.jpg'), pic('far.jpg')]); img = { near: a, far: b };
  return JSON.parse(new TextDecoder().decode(bufs[0]));
}

function groundTexture(J, size, aniso) {
  const c = document.createElement('canvas'), W = N.w * N.s, H = N.h * N.s; c.width = size; c.height = Math.round(size * H / W); const g = c.getContext('2d', { willReadFrequently: false }), k = c.width / W;
  g.drawImage(img.near, 0, 0, c.width, c.height); g.globalCompositeOperation = 'screen'; g.fillStyle = '#26221a'; g.fillRect(0, 0, c.width, c.height); g.globalCompositeOperation = 'source-over';
  g.setTransform(k / 10, 0, 0, k / 10, -N.x0 * k, -N.z0 * k); g.lineCap = g.lineJoin = 'round';
  const path = (r, close) => { g.beginPath(); for (let i = 0; i < r.length; i += 2) i ? g.lineTo(r[i], r[i + 1]) : g.moveTo(r[i], r[i + 1]); if (close) g.closePath(); };
  // dusty stone under the lots so satellite roof colours do not smear onto the alleys
  g.fillStyle = '#a89a83'; g.strokeStyle = '#a89a83'; g.lineWidth = 170; for (const h of J.houses) if (h[2] === 1) { const r = h.slice(3); path(r, 1); g.fill(); g.stroke(); }
  g.fillStyle = 'rgba(74,104,48,.55)'; for (const r of J.parks) { path(r, 1); g.fill(); }
  g.fillStyle = '#c0b196'; for (const r of J.plazas) { path(r, 1); g.fill(); }
  const col = ['#a79a86', '#8d877d', '#77736d', '#66635f']; for (const cl of [0, 1, 2, 3]) for (const r of J.roads) if (r[0] === cl) { path(r.slice(3)); g.strokeStyle = cl ? '#b3a893' : col[0]; g.lineWidth = r[1] + (cl ? 26 : 8); g.stroke(); if (cl) { g.strokeStyle = col[cl]; g.lineWidth = r[1]; g.stroke(); } }
  g.strokeStyle = 'rgba(240,235,220,.65)'; g.lineWidth = 2.5; g.setLineDash([30, 40]); for (const r of J.roads) if (r[0] === 3) { path(r.slice(3)); g.stroke(); } g.setLineDash([]);
  g.strokeStyle = '#4d6350'; g.lineWidth = 40; for (const r of J.water) { path(r); g.stroke(); } g.fillStyle = '#48695f'; for (const r of J.ponds) { path(r, 1); g.fill(); }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = aniso; t.flipY = false; return t;
}
// Where the ground is paved in stone: lanes, squares and the lots between old houses
function paving(J, size) { const c = document.createElement('canvas'), W = N.w * N.s, H = N.h * N.s; c.width = size; c.height = Math.round(size * H / W); const g = c.getContext('2d'), k = size / W; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.setTransform(k / 10, 0, 0, k / 10, -N.x0 * k, -N.z0 * k); g.lineCap = g.lineJoin = 'round'; g.fillStyle = g.strokeStyle = '#fff'; const path = (r, z) => { g.beginPath(); for (let i = 0; i < r.length; i += 2) i ? g.lineTo(r[i], r[i + 1]) : g.moveTo(r[i], r[i + 1]); if (z) g.closePath(); }; g.lineWidth = 90; for (const h of J.houses) if (h[2] === 1) { path(h.slice(3), 1); g.fill(); g.stroke(); } for (const r of J.plazas) { path(r, 1); g.fill(); } for (const r of J.roads) if (!r[0]) { path(r.slice(3)); g.lineWidth = r[1] + 14; g.stroke(); } g.strokeStyle = '#000'; for (const r of J.roads) if (r[0] > 1) { path(r.slice(3)); g.lineWidth = r[1]; g.stroke(); } const t = new T.CanvasTexture(c); t.flipY = false; return t; }
function terrain(g, f, map, skip, sink, st = 1) {
  const p = new Float32Array(g.w * g.h * 3), u = new Float32Array(g.w * g.h * 2), id = [];
  for (let j = 0; j < g.h; j++) for (let i = 0; i < g.w; i++) { const q = j * g.w + i, x = g.x0 + (i + .5) * g.s, z = g.z0 + (j + .5) * g.s; p[q * 3] = x; p[q * 3 + 1] = f[q] / 10 - (sink && inside(x, z, -60) ? 6 : 0); p[q * 3 + 2] = z; u[q * 2] = (i + .5) / g.w; u[q * 2 + 1] = (j + .5) / g.h; }
  for (let j = 0; j < g.h - st; j += st) for (let i = 0; i < g.w - st; i += st) { const x = g.x0 + (i + 1) * g.s, z = g.z0 + (j + 1) * g.s; if (skip && inside(x, z, 160)) continue; const a = j * g.w + i, b = a + st, c = a + g.w * st, d = c + st; id.push(a, c, b, b, c, d); }
  const o = new T.BufferGeometry(); o.setAttribute('position', new T.BufferAttribute(p, 3)); o.setAttribute('uv', new T.BufferAttribute(u, 2)); o.setIndex(id); o.computeVertexNormals(); const TC = 64, part = new Map(); for (let i = 0; i < id.length; i += 3) { const a = Math.min(id[i], id[i + 1], id[i + 2]), k = Math.floor((a % g.w) / TC) + Math.floor(a / g.w / TC) * 100; (part.get(k) || part.set(k, []).get(k)).push(id[i], id[i + 1], id[i + 2]); }
  const mt = patch(new T.MeshStandardMaterial({ map, roughness: 1 }), sink ? `tk=0.;diffuseColor.rgb*=1.3;diffuseColor.rgb=diffuseColor.rgb/(1.+.55*diffuseColor.rgb);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(dot(diffuseColor.rgb,vec3(.33))),.12);float fw=fwidth(vW.x)+fwidth(vW.z); diffuseColor.rgb*=.66+.3*vn(vW.xz*.004)+.26*vn(vW.xz*.021)+.16*mix(.5,vn(vW.xz*.09),1.-smoothstep(4.,18.,fw));
    diffuseColor.rgb*=vec3(1.1,1.,.84);
    {vec2 q=vW.xz/19.; vec2 id=floor(q); vec2 o=vec2(h21(id),h21(id+7.3))*.5+.25; float dn=vn(vW.xz*.0031+2.)*.6+vn(vW.xz*.011)*.4+(diffuseColor.g-diffuseColor.r)*1.5; float on=step(h21(id+3.1),smoothstep(.4,.62,dn)*.8),r0=.2+.14*h21(id+1.7),d=length(fract(q)-o),k=1.-smoothstep(8.,40.,fw); float dot_=on*(1.-smoothstep(r0*.7,r0,d)); float avg=smoothstep(.4,.62,dn)*.22; vec3 leaf=vec3(.055,.068,.03)*(1.2-.6*smoothstep(0.,r0,length(fract(q)-o+vec2(.05,.05)))); diffuseColor.rgb=mix(diffuseColor.rgb,leaf,mix(avg,dot_*.9,k));}glow+=vec3(1.,.6,.25)*uNight*step(.93,h21(floor(vW.xz/38.)))*smoothstep(.16,.3,dot(diffuseColor.rgb,vec3(.33)))*.8;` : `diffuseColor.rgb=mix(diffuseColor.rgb,vec3(dot(diffuseColor.rgb,vec3(.33))),.22);float fw=fwidth(vW.x)+fwidth(vW.z),pv=smoothstep(.3,.7,texture2D(uP,vM).r),wild=(1.-pv)*smoothstep(.03,.08,max(diffuseColor.r,diffuseColor.g)-diffuseColor.b),gn=smoothstep(-.05,.035,diffuseColor.g-diffuseColor.r);
    float a1=vn(vW.xz*.045)*.5+vn(vW.xz*.13+7.)*.5,a2=.5,a3=.5; if(fw<2.)a2=mix(.5,vn(vW.xz*.55)*.6+vn(vW.xz*1.6+3.)*.4,1.-smoothstep(.5,2.,fw)); if(fw<.3)a3=mix(.5,vn(vW.xz*5.)*.55+vn(vW.xz*13.)*.45,1.-smoothstep(.06,.3,fw));
    diffuseColor.rgb*=.98*(.62+.34*a1+.3*a2+.14*a3); if(wild>.01){float gr=smoothstep(.42,.62,a1*.45+a2*.4+a3*.25+(gn-.62)*.34); float sp=.16; if(fw<1.6)sp=mix(smoothstep(.56,.70,vn(vW.xz*.8+11.)*.55+vn(vW.xz*2.7)*.45),.16,smoothstep(.4,1.6,fw)); vec3 straw=mix(vec3(.30,.245,.15),vec3(.235,.175,.11),smoothstep(.35,.7,a1)); gr=max(gr,sp*.8); vec3 tuft=vec3(.115,.135,.055); float lum=dot(diffuseColor.rgb,vec3(.33)); diffuseColor.rgb=mix(diffuseColor.rgb,mix(straw,tuft,gr)*(.55+.9*a3)*clamp(lum/.17,.75,1.5),wild*.8);}
    float cn=(1.-smoothstep(.1,.5,fw))*smoothstep(.3,.7,texture2D(uP,vM).r); mat2 rt=mat2(.92,.39,-.39,.92); tu=rt*vW.xz/SZ[4]; tn=texture(uM,vec3(tu,4.)); vec3 cb=texture(uC,vec3(tu,4.)).rgb/vec3(.198,.19,.178); float dn=(1.-smoothstep(.05,.4,fw))*(1.-cn); vec3 dt=texture(uC,vec3(vW.xz/2.6,2.)).rgb/vec3(.40,.335,.25); diffuseColor.rgb*=mix(vec3(1.),cb,cn*.9)*mix(vec3(1.),dt,dn*.75); if(cn<.5)tn=texture(uM,vec3(vW.xz/2.6,2.)); tk=max(cn,dn*.7); tn.b=max(tn.b-.12,.35); diffuseColor.rgb*=vec3(1.06,1.,.92);`), all = new T.Group(); for (const l of part.values()) { const q = new T.BufferGeometry(), v = new T.Vector3(); for (const n of ['position', 'normal', 'uv']) q.setAttribute(n, o.attributes[n]); q.setIndex(new T.BufferAttribute(new Uint32Array(l), 1)); const bx = new T.Box3(); for (const i of l) bx.expandByPoint(v.fromBufferAttribute(o.attributes.position, i)); q.boundingSphere = bx.getBoundingSphere(new T.Sphere()); const m = new T.Mesh(q, mt); m.receiveShadow = true; m.matrixAutoUpdate = false; all.add(m); } return all;
}
// Instances sorted into tiles, so only what is in view is drawn; far tiles use a coarser shape (low) or vanish (far, metres)
const TL = [], inst = (g, m, M, cols, shadow = true, { cell = 480, far = 1e9, low = null, lowAt = 260 } = {}) => { const by = new Map(), grp = new T.Group(); M.forEach((q, i) => { const k = Math.floor(q.elements[12] / cell) + ',' + Math.floor(q.elements[14] / cell); (by.get(k) || by.set(k, []).get(k)).push(i); });
  for (const l of by.values()) { const o = new T.InstancedMesh(g, m, l.length); l.forEach((i, j) => { o.setMatrixAt(j, M[i]); if (cols) o.setColorAt(j, cols[i]); }); o.castShadow = shadow; o.receiveShadow = true; o.computeBoundingSphere(); o.matrixAutoUpdate = false; grp.add(o); if (low || far < 1e8) TL.push({ o, g, low, far, lowAt, c: o.boundingSphere.center, r: o.boundingSphere.radius }); } grp.matrixAutoUpdate = false; return grp; };
export const tiles = (p) => { for (const t of TL) { const d = p.distanceTo(t.c) - t.r; t.o.visible = d < t.far; if (t.low) t.o.geometry = d > t.lowAt ? t.low : t.g; } };
export { inst };
const mtx = (x, y, z, ry, sx, sy, sz) => new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), ry), new T.Vector3(sx, sy ?? sx, sz ?? sx)); export { mtx };

export function build(J, scene, q) {
  PAVE.value = paving(J, q.tex / 2);
  const tn = groundTexture(J, q.tex, q.aniso), tf = new T.Texture(img.far); tf.colorSpace = T.SRGBColorSpace; tf.flipY = false; tf.needsUpdate = true; tf.anisotropy = 4;
  scene.add(terrain(N, near, tn), terrain(FAR, far, tf, true, true, q.small ? 2 : 1));
  // Roof colours come from the satellite picture
  const sc = document.createElement('canvas'); sc.width = 750; sc.height = 570; const sg = sc.getContext('2d', { willReadFrequently: true }); sg.drawImage(img.near, 0, 0, 750, 570); const px = sg.getImageData(0, 0, 750, 570).data;
  const WALL = ['#e0cba6', '#d8bf97', '#ece1cb', '#cbb08a', '#e4d6bd', '#f0eadd', '#d9c6a5', '#efe6d4', '#c4a683', '#e8d8b8', '#d3bda0', '#f2efe6'].map(rgb), ROOF = ['#d6cbb6', '#cbb89b', '#e2dbcc', '#c4a288', '#cfc8bc', '#b7afa3', '#e9e4d8'].map(rgb), TK = [], tc = [], palms = [], trims = new Map(), chunks = new Map(), dish = [], cloth = [], cc = [], tmp = new T.Color();
  const CL = ['#c8402f', '#2456a8', '#f0ead8', '#e2a62d', '#3a7d52', '#d9789a', '#f4f1ea'].map((c) => new T.Color(c));
  J.houses.forEach((h, id) => {
    const r = h.slice(3).map((v) => v / 10), n = r.length / 2, y0 = h[0] / 10, y1 = h[1] / 10; let cx = 0, cz = 0, ar = 0; for (let i = 0; i < n; i++) { const k = (i + 1) % n, cr = r[i * 2] * r[k * 2 + 1] - r[k * 2] * r[i * 2 + 1]; ar += cr; cx += (r[i * 2] + r[k * 2]) * cr; cz += (r[i * 2 + 1] + r[k * 2 + 1]) * cr; } cx /= 3 * ar; cz /= 3 * ar; ar = Math.abs(ar / 2);
    const key = Math.floor(cx / 190) + ',' + Math.floor(cz / 190); let b = chunks.get(key); if (!b) chunks.set(key, b = new Batch());
    const s = hash(id, 3), sd = 8 + Math.floor(s * 246), w = WALL[Math.floor(hash(id, 1) * WALL.length)], rp = ROOF[Math.floor(hash(id, 2) * ROOF.length)];
    const pi = (Math.max(0, Math.min(569, Math.floor((cz - N.z0) / 5))) * 750 + Math.max(0, Math.min(749, Math.floor((cx - N.x0) / 5)))) * 4; tmp.setRGB(px[pi] / 255, px[pi + 1] / 255, px[pi + 2] / 255, T.SRGBColorSpace); const L = .42 / Math.max(.12, (tmp.r + tmp.g + tmp.b) / 3), sat = [tmp.r, tmp.g, tmp.b].map((v) => Math.min(235, v * 255 * Math.min(2.6, L)));
    const rc = sat.map((v, i) => v * .62 + rp[i] * .38);
    let star = h[2] === 1 && ar > 105; if (star) for (let i = 0; i < n; i++) { const k = (i + 1) % n; if ((r[i * 2] - cx) * (r[k * 2 + 1] - cz) - (r[k * 2] - cx) * (r[i * 2 + 1] - cz) > -1) star = false; }
    fill(r, y1); parapet(h[2] === 3 && ar < 45 && !star ? 0 : .7); let WW = [];
    if (star) { const f = .3 + .12 * s, inn = r.map((v, i) => i % 2 ? cz + (v - cz) * f : cx + (v - cx) * f), fl = Math.max(y0 + .8, y1 - 9), tile = hash(id, 9) > .5 ? rgb('#7fa39a') : rgb('#d8d2c2');
      for (let i = 0; i < n; i++) { const k = (i + 1) % n, a = [r[i * 2], r[i * 2 + 1]], c = [r[k * 2], r[k * 2 + 1]], d = [inn[k * 2], inn[k * 2 + 1]], e = [inn[i * 2], inn[i * 2 + 1]]; b.wall(...a, ...c, y0, y1 + .85, w, sd, i * 9); WW.push(b.last); b.quad([[a[0], y1, a[1]], [c[0], y1, c[1]], [d[0], y1, d[1]], [e[0], y1, e[1]]], rc, sd, [0, 0, 1, 0, 1, 1, 0, 1]); b.wall(...d, ...e, fl, y1 + .5, WALL[6], sd, i * 4); } b.flat(inn, fl, tile, sd); fill(inn, fl, true); }
    else WW = b.prism(r, y0, y1, w, rc, sd, [], h[2] === 3 && ar < 45 ? 0 : .7);
    if (h[2] !== 3) for (let i = 0; i < n; i++) { const k = (i + 1) % n; edges.push([r[i * 2], r[i * 2 + 1], r[k * 2], r[k * 2 + 1], y1, id, WW[i]]); }
    if (!q.small && h[2] !== 3) { const I = inset(r, .2) || inset(r, -.2); if (!trims.has(key)) trims.set(key, new Batch()); const tb = trims.get(key); if (I) for (let i = 0; i < n; i++) { const k = (i + 1) % n, t = y1 + (star ? .85 : .7), a = [r[i * 2], t, r[i * 2 + 1]], c = [r[k * 2], t, r[k * 2 + 1]], d = [I[k * 2], t, I[k * 2 + 1]], e = [I[i * 2], t, I[i * 2 + 1]]; tb.quad([a, c, d, e], cap(w), sd, [0, 0, 1, 0, 1, .2, 0, .2]); tb.quad([[...d], [...e], [e[0], y1, e[2]], [d[0], y1, d[2]]], w, 5, [0, 0, 1, 0, 1, .7, 0, .7]); } }
    if (star) { const m = hash(id, 31) > .82 ? 3 : hash(id, 31) > .4 ? 2 : hash(id, 31) > .12 ? 1 : 0, f = .3 + .12 * s, first = Math.floor(hash(id, 32) * n); for (let v = 0; v < m; v++) { const i = (first + v * (1 + Math.floor(hash(id, 33) * 2))) % n, k = (i + 1) % n, A = [r[i * 2], r[i * 2 + 1]], B = [r[k * 2], r[k * 2 + 1]], Q = (t, u) => { const x = A[0] + (B[0] - A[0]) * t, z = A[1] + (B[1] - A[1]) * t, p = u * (1 - f); return [x + (cx - x) * p, z + (cz - z) * p]; }, len = .45 + .55 * hash(id, 34 + v), t0 = hash(id, 37 + v) > .5 ? .012 : .988 - len, t1 = Math.min(.988, t0 + len), dep = .55 + .36 * hash(id, 40 + v), rr = orient([...Q(t0, .02), ...Q(t1, .02), ...Q(t1, dep), ...Q(t0, dep)]), hh = 2.5 + 1.1 * hash(id, 43 + v), wc = hash(id, 46 + v) > .45 ? w : WALL[Math.floor(hash(id, 49 + v) * WALL.length)], up = hash(id, 52 + v) > .86; b.prism(rr, y1, y1 + hh, wc, ROOF[Math.floor(hash(id, 55 + v) * ROOF.length)], sd, [], .4); fill(rr, y1 + hh); parapet(.4);
        if (up) { const g = orient([...Q(t0, .05), ...Q((t0 + t1) / 2, .05), ...Q((t0 + t1) / 2, dep * .9), ...Q(t0, dep * .9)]); b.prism(g, y1 + hh, y1 + hh + 2.4, wc, rc, sd, [], .3); fill(g, y1 + hh + 2.4); } const [px2, pz2] = Q((t0 + t1) / 2, dep * .5); if (hash(id, 58 + v) > .5) dish.push(mtx(px2, y1 + hh + (up ? 3.2 : .8), pz2, 0, .8 + .4 * hash(id, 60 + v))); else if (hash(id, 58 + v) > .3) { TK.push(mtx(px2, y1 + hh, pz2, hash(id, 61) * 6, 1)); tc.push(CL[[1, 2, 6][Math.floor(hash(id, 62) * 3)]]); } } if (hash(id, 64) > .955 && ar > 150) palms.push([cx, Math.max(y0 + .8, y1 - 9), cz, y1]); }
    if (h[2] !== 3 || ar > 70) { const j = Math.floor(hash(id, 5) * n), hx = cx + (r[j * 2] - cx) * .68, hz = cz + (r[j * 2 + 1] - cz) * .68, an = Math.atan2(r[(j * 2 + 3) % (2 * n)] - r[j * 2 + 1], r[(j * 2 + 2) % (2 * n)] - r[j * 2]);
      if (ar > 60 && hash(id, 6) > .42) b.box(hx, y1, hz, 2.6, 2.3, 2.1, an, w, 5, rc);
      const j2 = (j + 2) % n, dx = cx + (r[j2 * 2] - cx) * .76, dz = cz + (r[j2 * 2 + 1] - cz) * .76; if (hash(id, 7) > .5) dish.push(mtx(dx, y1 + .95, dz, 0, 1));
      if (hash(id, 8) > .9 && ar > 90) for (let t = 0; t < 4; t++) { cloth.push(mtx(dx + Math.cos(an) * (t - 1.5) * 1.15, y1 + 1.35, dz + Math.sin(an) * (t - 1.5) * 1.15, -an, 1, .8 + hash(id, t) * .5, 1)); cc.push(CL[Math.floor(hash(id, t + 20) * CL.length)]); } }
  });
  { const g = new T.CylinderGeometry(.5, .5, 1.1, 12); g.translate(0, .75, 0); scene.add(inst(g, new T.MeshStandardMaterial({ roughness: .5 }), TK, tc, true, { far: 260, cell: 240 })); }
  J.gardens = palms;
  // Dishes look south-east, to the satellites Moroccan homes use
  const pan = (a, b) => { const dg = new T.SphereGeometry(.75, a, b, 0, Math.PI * 2, 0, .85); dg.translate(0, -.75, 0); dg.rotateX(Math.PI); dg.rotateX(-.9); dg.rotateY(Math.PI * .82); return dg; }, dg = pan(16, 4); scene.add(inst(dg, new T.MeshStandardMaterial({ color: '#d9d6cf', roughness: .6, side: T.DoubleSide }), dish, null, false, { far: 300, cell: 160, low: pan(6, 1), lowAt: 45 }));
  scene.add(inst(new T.PlaneGeometry(.95, 1.2), new T.MeshStandardMaterial({ roughness: 1, side: T.DoubleSide }), cloth, cc, false, { far: 420 }));
  ramparts(J, scene); greens(J, scene, q.small);
  return () => { for (const b of chunks.values()) scene.add(b.mesh(MAT.plaster)); for (const b of trims.values()) if (b.k) { const o = b.mesh(MAT.plaster); o.castShadow = false; scene.add(o); TL.push({ o, far: 230, c: o.geometry.boundingSphere.center, r: o.geometry.boundingSphere.radius }); } }; // once the lanes have cut their doorways
}
function ramparts(J, scene) {
  const b = new Batch(), c = rgb('#c4a47a'), c2 = rgb('#b8966c'), mer = [];
  for (const l of J.walls) { const r = l.map((v) => v / 10); let acc = 20; for (let i = 0; i + 3 < r.length; i += 2) { const L = Math.hypot(r[i + 2] - r[i], r[i + 3] - r[i + 1]), n = Math.max(1, Math.ceil(L / 14)), ux = (r[i + 2] - r[i]) / L, uz = (r[i + 3] - r[i + 1]) / L, an = Math.atan2(uz, ux);
    for (let k = 0; k < n; k++) { const s = L / n, x = r[i] + ux * s * (k + .5), z = r[i + 1] + uz * s * (k + .5), g = Math.min(ground(x - ux * s / 2, z - uz * s / 2), ground(x + ux * s / 2, z + uz * s / 2), ground(x, z)), t = ground(x, z) + 7.6; b.box(x, g - 1.5, z, s + .5, t - g + 1.5, 1.7, an, c, 0); const o = orient([x - ux * s / 2 - uz, z - uz * s / 2 + ux, x + ux * s / 2 - uz, z + uz * s / 2 + ux, x + ux * s / 2 + uz, z + uz * s / 2 - ux, x - ux * s / 2 + uz, z - uz * s / 2 - ux]); fill(o, t);
      for (let m = .8; m < s; m += 1.75) for (const e of [1]) mer.push(mtx(x + ux * (m - s / 2) - uz * .5 * e, t + .5, z + uz * (m - s / 2) + ux * .5 * e, -an, 1));
      acc += s; if (acc > 42) { acc = 0; b.box(x, g - 2, z, 5.4, t - g + 4.6, 5.4, an, c2, 0); for (let a = 0; a < 4; a++) for (let m = -2; m <= 2; m += 2) { const q = an + a * Math.PI / 2; mer.push(mtx(x + Math.cos(q) * 2.4 - Math.sin(q) * m, t + 3.1, z + Math.sin(q) * 2.4 + Math.cos(q) * m, -q + Math.PI / 2, 1)); } } } } }
  scene.add(b.mesh(MAT.wall)); const g = new T.BoxGeometry(.95, 1.05, .55), p = new T.ConeGeometry(.62, .5, 4); scene.add(inst(g, new T.MeshStandardMaterial({ color: '#b98d5c', roughness: 1 }), mer, null, true, { far: 1500 })); p.rotateY(Math.PI / 4); p.scale(1, 1, .65); p.translate(0, .77, 0); scene.add(inst(p, new T.MeshStandardMaterial({ color: '#c99d69', roughness: 1 }), mer, null, false, { far: 420 }));
}
// a crown: a ball swollen into several lobes, flattened below
const clump = (d, k) => { const g = new T.IcosahedronGeometry(1, d), P = g.attributes.position, M = g.attributes.normal, v = new T.Vector3(), L = Array.from({ length: 9 }, (_, i) => new T.Vector3(Math.cos(i * 2.4) * Math.sqrt(1 - ((i + .5) / 4.5 - 1) ** 2), .15 + .8 * ((i + .5) / 4.5 - 1), Math.sin(i * 2.4) * Math.sqrt(1 - ((i + .5) / 4.5 - 1) ** 2)).normalize()); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).normalize(); let b = -1, l; for (const q of L) { const s = v.dot(q); if (s > b) { b = s; l = q; } } const r = .74 + k * Math.pow(Math.max(0, (b - .6) / .4), .6); P.setXYZ(i, v.x * r, (v.y < 0 ? .72 : .95) * v.y * r, v.z * r); v.multiplyScalar(.75).addScaledVector(l, -.0).add(l.clone().multiplyScalar(-.45)).addScaledVector(v, 1.1).normalize(); M.setXYZ(i, v.x, v.y, v.z); } return g; };
// foliage: leaves as noise in space, gaps along the edge, dark inside and below, light shining through
const leafy = () => { const m = new T.MeshStandardMaterial({ roughness: .95, side: T.DoubleSide, alphaToCoverage: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.ZeroFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor }); m.onBeforeCompile = (s) => { lit(s); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 lP;varying vec3 lQ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nlP=position;lQ=(instanceMatrix*vec4(position,1.)).xyz;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 lP;varying vec3 lQ;float hh(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hh(i),hh(i+vec3(1,0,0)),f.x),mix(hh(i+vec3(0,1,0)),hh(i+vec3(1,1,0)),f.x),f.y),mix(mix(hh(i+vec3(0,0,1)),hh(i+vec3(1,0,1)),f.x),mix(hh(i+vec3(0,1,1)),hh(i+vec3(1,1,1)),f.x),f.y),f.z);}')
    .replace('#include <color_fragment>', '#include <color_fragment>\nfloat fw=length(fwidth(lQ));float nr=1.-smoothstep(.12,.7,fw);float a=n3(lQ*2.1),b=mix(.5,n3(lQ*7.),nr),c=mix(.5,n3(lQ*17.),1.-smoothstep(.03,.18,fw));float g=abs(dot(normalize(vNormal),normalize(vViewPosition)));{float e=a*.4+b*.4+c*.3-((1.-g)*.95-.12),q=max(fwidth(e),.02);e=smoothstep(-q,q,e);if(e<.04)discard;diffuseColor.a=e;}float t=a*.45+b*.35+c*.3;diffuseColor.rgb*=mix(.32,1.55,smoothstep(.25,.85,t))*mix(.5,1.12,smoothstep(-.7,.6,lP.y));diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.35,1.12,.7),smoothstep(.6,.9,t));')
    .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal=normalize(normal+(vec3(b,c,a)-.5)*1.1);'); }; m.customProgramCacheKey = () => 'leafy'; return m; };
function greens(J, scene, small) {
  const blob = clump(2, .34);
  const cyp = new T.ConeGeometry(.42, 2.6, 7, 3), tr = new T.CylinderGeometry(.12, .2, 1, 5), A = [], B = [], C = [], ca = [], cb = [], t = J.trees;
  for (let i = 0; i < t.length; i += 3) { const x = t[i] / 10, z = t[i + 1] / 10, g = ground(x, z), h = hash(i, 1), s = 2.2 + 2.4 * h; if (h > .86) { const q = 2.6 + 2 * hash(i, 2); B.push(mtx(x, g + q * 1.3, z, h * 9, q)); cb.push(new T.Color().setHSL(.3, .3, .07 + .04 * h)); } else { A.push(mtx(x, g + s * 1.15 + .8, z, h * 40, s, s * (.8 + .3 * hash(i, 4)), s)); ca.push(new T.Color().setHSL(.2 + .08 * hash(i, 3), .32 + .12 * h, .09 + .06 * hash(i, 5))); C.push(mtx(x, g + 1, z, 0, 1.4, 3.4, 1.4)); } }
  { const q = document.createElement('canvas'); q.width = 750; q.height = 570; const g = q.getContext('2d', { willReadFrequently: true }); g.drawImage(img.near, 0, 0, 750, 570); const px = g.getImageData(0, 0, 750, 570).data, road = new Set(), key = (x, z) => Math.floor(x / 4) * 8192 + Math.floor(z / 4); for (const r of J.roads) for (let i = 3; i + 3 < r.length; i += 2) { const x = r[i] / 10, z = r[i + 1] / 10, dx = r[i + 2] / 10 - x, dz = r[i + 3] / 10 - z, n = Math.ceil(Math.hypot(dx, dz) / 2); for (let k = 0; k <= n; k++) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) road.add(key(x + dx * k / n + a * 4, z + dz * k / n + b * 4)); }
    const cand = []; for (let j = 2; j < 568; j++) for (let i = 2; i < 748; i++) { const o = (j * 750 + i) * 4, R = px[o], G = px[o + 1], B = px[o + 2], l = R + G + B; if (G < R - 6 || l > 345) continue; const id = j * 750 + i, h = hash(id, 9); if (h > .05 + Math.max(0, G - R + 4) * .012 + (345 - l) * .0009) continue; const x = N.x0 + (i + hash(id, 1)) * 5, z = N.z0 + (j + hash(id, 2)) * 5, y = ground(x, z); if (road.has(key(x, z)) || Math.max(top(x, z), top(x + 3, z), top(x - 3, z), top(x, z + 3), top(x, z - 3)) > y + .6) continue; cand.push([hash(id, 12), x, y, z, id, h]); } cand.sort((a, b) => a[0] - b[0]); for (const [, x, y, z, id, h] of cand.slice(0, 2600)) { const s = 1.5 + 1.5 * hash(id, 3); A.push(mtx(x, y + s * .95 + .5, z, h * 40, s * 1.1, s * .85, s * 1.1)); ca.push(new T.Color().setHSL(.18 + .06 * hash(id, 4), .24 + .1 * h, .085 + .05 * hash(id, 5))); C.push(mtx(x, y + .8, z, 0, 1.3, 2.4, 1.3)); } }
  for (const [x, y, z, roof] of J.gardens || []) { const s = 1.7 + hash(x, z) * .8; A.push(mtx(x, roof + .2 + s * .3, z, x, s, s * .9, s)); ca.push(new T.Color().setHSL(.25, .4, .1)); C.push(mtx(x, (y + roof) / 2, z, 0, 1, Math.max(1, roof - y), 1)); }
  const m = leafy(); const b0 = clump(small ? 0 : 1, .3); scene.add(inst(blob, m, A, ca, true, { low: b0, cell: 240, lowAt: 90 }), inst(cyp, m, B, cb, true, { low: new T.ConeGeometry(.42, 2.6, 4, 1) }), inst(tr, new T.MeshStandardMaterial({ color: '#5b4632' }), C, null, false, { far: 220, cell: 240 }));
  const tb = [], q = J.tombs; for (let i = 0; i < q.length; i += 2) { const x = q[i] / 10, z = q[i + 1] / 10, h = hash(i); tb.push(mtx(x, ground(x, z) + .2, z, .5 + (h - .5) * .3, .75, .55 + h * .4, 1.9)); } scene.add(inst(new T.BoxGeometry(1, 1, 1), new T.MeshStandardMaterial({ color: '#eee9dc', roughness: .9 }), tb, null, false, { far: 1200 }));
}

export const heights = () => [cells, GW, GH, near, N];
