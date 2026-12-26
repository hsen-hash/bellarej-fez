// The white stork: skinned body with separate feathers (stork.json, made by blender/stork.py) and a wingbeat worked joint by joint.
import * as T from './vendor/three.module.min.js'; import { lit } from './light.js';
const un = (t, A) => { const b = atob(t), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new A(u.buffer); };
const KEEP = { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.ZeroFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor }; // coverage only: leave the alpha of the picture alone
const SIZE = 1.25, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
async function picture(url, small, aniso, color) {
  const r = await fetch(url); if (!r.ok) throw Error(url + ' ' + r.status); const blob = await r.blob(); let im;
  try { im = await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(small ? { resizeWidth: 1024, resizeHeight: 1024, resizeQuality: 'high' } : {}) }); } catch { im = new Image(); im.src = URL.createObjectURL(blob); await im.decode(); }
  const t = new T.Texture(im); t.flipY = false; t.anisotropy = aniso; if (color) t.colorSpace = T.SRGBColorSpace; t.needsUpdate = true; return t;
}
const time = { value: 0 };
export async function storks(small, aniso) {
  const [J, map, nm] = await Promise.all([fetch('stork.json').then((r) => { if (!r.ok) throw Error('stork.json ' + r.status); return r.json(); }), picture('stork-c.webp', small, aniso, true), picture('stork-n.webp', small, aniso, false)]);
  const G = J.lod.map(([p, n, u, c, si, sw, a, f]) => { const g = new T.BufferGeometry(), k = new T.Color(), C = un(c, Uint8Array), col = new Float32Array(C.length); for (let i = 0; i < C.length; i += 3) { k.setRGB(C[i] / 255, C[i + 1] / 255, C[i + 2] / 255, T.SRGBColorSpace); col.set([k.r, k.g, k.b], i); }
    g.setAttribute('position', new T.BufferAttribute(Float32Array.from(un(p, Int16Array), (v) => v / 27000), 3)); g.setAttribute('normal', new T.BufferAttribute(Float32Array.from(un(n, Int8Array), (v) => v / 127), 3)); g.setAttribute('uv', new T.BufferAttribute(un(u, Uint16Array), 2, true)); g.setAttribute('color', new T.BufferAttribute(col, 3)); g.setAttribute('skinIndex', new T.BufferAttribute(un(si, Uint8Array), 4)); g.setAttribute('skinWeight', new T.BufferAttribute(un(sw, Uint8Array), 4, true)); g.setAttribute('ax', new T.BufferAttribute(Float32Array.from(un(a, Int8Array), (v) => v / 127), 2)); g.setIndex(new T.BufferAttribute(un(f, Uint16Array), 1)); return g; });
  const at = J.joints.map((q) => new T.Vector3(...q)), sphere = new T.Sphere(new T.Vector3(), 1.25);
  const make = (lod = 0) => {
    const B = J.names.map((q) => { const b = new T.Bone(); b.name = q; b.rotation.order = 'ZYX'; return b; }), root = new T.Group(); J.parent.forEach((p, i) => { B[i].position.copy(at[i]); if (p < 0) root.add(B[i]); else { B[i].position.sub(at[p]); B[p].add(B[i]); } }); root.updateMatrixWorld(true);
    const sk = new T.Skeleton(B), H = Object.fromEntries(B.map((b) => [b.name, b])), flex = { value: .05 }, buzz = { value: 0 }, m = new T.MeshStandardMaterial({ map, normalMap: nm, normalScale: new T.Vector2(.85, .85), vertexColors: true, side: T.DoubleSide, alphaToCoverage: true, ...KEEP });
    m.onBeforeCompile = (q) => { lit(q); Object.assign(q.uniforms, { flex, buzz, tm: time, lOn: { value: 0 } }); // high above the roofs: open sky all round, no light from the lanes
      q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 ax;uniform float flex,buzz,tm;varying vec2 vX;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvX=ax;transformed.y+=ax.x*(flex*(.8+.4*fract(ax.y*7.))+buzz*sin(tm*(21.+ax.y*9.)+ax.y*40.));');
      q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vX;')
        .replace('#include <map_fragment>', `vec4 tx=texture2D(map,vMapUv);float cov=clamp((tx.a-.42)/max(fwidth(tx.a),.08)+.5,0.,1.);if(cov<.05)discard;float lum=dot(tx.rgb,vec3(.3,.6,.1));
          if(!gl_FrontFacing)tx.rgb=mix(vec3(.021,.019,.020)+tx.rgb*.16,tx.rgb,smoothstep(.45,.62,lum)); // the silver bloom is on the upper side only
          diffuseColor.rgb*=tx.rgb;diffuseColor.a=cov;`)
        .replace('#include <roughnessmap_fragment>', 'float red=step(diffuseColor.g*2.2,diffuseColor.r)*step(.03,diffuseColor.r);float roughnessFactor=vX.y<-.5?.05:mix(mix(.60,.88,smoothstep(.05,.5,lum)),.40,red);')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          if(vX.y>-.5)reflectedLight.directSpecular*=mix(.30,1.,red); // feathers scatter light, they do not shine like plastic
          reflectedLight.indirectDiffuse=mix(vec3(dot(reflectedLight.indirectDiffuse,vec3(.3,.5,.2)))*vec3(1.02,1.,.97),reflectedLight.indirectDiffuse,.35+red*.65)*1.12;
          #if NUM_DIR_LIGHTS>0
          {float nl=dot(normal,directionalLights[0].direction),thin=vX.y>0.?.42:.10;reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.,.95,.86)*directionalLights[0].color*RECIPROCAL_PI*(max(-nl,0.)*thin+.10*(1.-abs(nl)))*smoothstep(.1,.5,lum);} // light through thin white feathers
          #endif`)
        .replace('#include <opaque_fragment>', 'float rim=pow(1.-abs(dot(normalize(vNormal),normalize(vViewPosition))),3.);outgoingLight+=reflectedLight.indirectDiffuse*rim*.30*(1.-red);\n#include <opaque_fragment>'); }; m.customProgramCacheKey = () => 'stork';
    const e = new T.SkinnedMesh(G[Math.min(lod, G.length - 1)], m); e.bind(sk, new T.Matrix4()); e.boundingSphere = sphere; e.castShadow = !lod;
    const g = new T.Group(); g.add(root, e); const o = new T.Group(); o.add(g); o.scale.setScalar(SIZE * (lod ? .95 + Math.random() * .09 : 1));
    const W = [['R', 1], ['L', -1]].map(([k, s]) => ({ s, sh: H['sh' + k], el: H['el' + k], wr: H['wr' + k], p: [...Array(11).keys()].map((i) => { const a = [9, 15, 21, 28, 36, 44, 52, 60, 68, 75, 81][i] * Math.PI / 180; return { b: H['p' + i + k], a, d: new T.Vector3(s * Math.sin(a), 0, Math.cos(a)) }; }) }));
    let ph = Math.random() * 6, amp = 0, t = Math.random() * 50, roll = 0, turn = 0, legs = 0, lv = 0, pp = 0, gx = 0, gy = 0, hx = 0, hy = 0, next = 2; const Y = new T.Vector3(0, 1, 0), qa = new T.Quaternion();
    // power 0..1 how hard it beats, tuck 0..1 how far the wings are drawn in, P roll and pitch of the bird
    o.pose = (dt, power, tuck, P) => {
      t += dt; if (!lod) time.value = t; const w = (a, b, k) => mix(a, b, 1 - Math.exp(-k * dt)); amp = w(amp, power > .04 ? .16 + .84 * power : 0, 3.2); ph += dt * (9 + 5.5 * amp) * (Math.sin(ph) > 0 ? .92 : 1.12);
      const R = P ? P.roll : o.rotation.z, pt = P ? P.pitch : o.rotation.x, dr = dt > 0 ? clamp((R - roll) / dt, -2, 2) : 0; roll = R; turn = w(turn, dr, 6); const c = Math.cos(ph), sn = Math.sin(ph), dn = Math.max(0, sn) * amp, u = Math.max(0, -sn), up = u * u * (3 - 2 * u) * amp, k = tuck * tuck * (3 - 2 * tuck), n = Math.sin(t * .9) * .5 + Math.sin(t * 2.3 + 1) * .3;
      for (const { s, sh, el, wr, p } of W) {
        const side = turn * s * .10, f = Math.min(1.1, k + up * .42 + Math.max(0, side) * .5), S = (b, x, y, z) => b.rotation.set(x, y * s, z * s);
        S(sh, -.05 - dn * .16 + up * .30 + side * .5 + n * .008, -.62 * k - .22 * up + .06 * dn, .17 + amp * (.08 + .60 * c) - .10 * k + n * .012 + side * .25);
        S(el, -dn * .05 + up * .10, .98 * k + .55 * up, -.03 + amp * .26 * Math.cos(ph - .75) - .10 * up + .02 * k);
        S(wr, -dn * .06 + up * .22 + side * .6, -1.05 * k - .72 * up, -.035 + amp * .34 * Math.cos(ph - 1.25) + .05 * k);
        p.forEach((q, i) => { const e = i / 10; q.b.quaternion.setFromAxisAngle(q.d, s * (-.05 - dn * .22 * e + up * .55 * e)).premultiply(qa.setFromAxisAngle(Y, s * (-(q.a - .12) * clamp(f * .72, 0, .9) + side * .15 * e + Math.sin(t * 1.7 + i * 1.9) * .006))); });
      }
      const load = P && P.v ? clamp(P.v / 19, .5, 1.7) : 1; flex.value = w(flex.value, (.070 + Math.abs(R) * .035) * load * (1 - .75 * k) + dn * .15 - up * .05, 14); buzz.value = .0015 + k * .006 + dn * .003;
      g.position.y = -c * amp * .045; H.body.rotation.x = -c * amp * .035;
      // the head stays level and looks where it goes; now and then it glances aside
      if (t > next) { next = t + 1.5 + Math.random() * 4; gx = Math.random() < .5 ? 0 : (Math.random() - .5) * .7; gy = (Math.random() - .6) * .25; } hx = w(hx, clamp(gx * (1 - k) - R * .22, -.5, .5), 5); hy = w(hy, gy * (1 - k), 5);
      const lev = c * amp * .035 - clamp(pt, -.5, .4) * .30; H.n1.rotation.set(-.05 + lev * .4 - g.position.y * .8, hx * .22, 0); H.n2.rotation.set(-.02 + lev * .2 + g.position.y * 1.1, hx * .30, -R * .12); H.head.rotation.set(.07 + lev * .4 + hy - g.position.y * .5, hx * .5, -R * .34); H.jaw.rotation.x = -.012;
      const dp = dt > 0 ? clamp((pt - pp) / dt, -2, 2) : 0; pp = pt; lv += (-(legs) * 40 - lv * 7 - dp * 6) * dt; legs = clamp(legs + lv * dt, -.2, .2); for (const [q, s] of [['L', -1], ['R', 1]]) { H['leg' + q].rotation.set(.035 + legs * .6 + n * .008 + c * amp * .03, s * .012, 0); H['foot' + q].rotation.x = .10 + Math.sin(t * 1.3 + s) * .03; }
      H.tail.rotation.set(.02 - clamp(turn * 0 + pt, -.4, .4) * .18 + up * .05, 0, -turn * .16 - R * .10);
      o.updateMatrixWorld(true); sk.update(); // or the feathers would be drawn one frame behind the camera
    };
    o.pose(0, 0, 0); return o;
  }; return make;
}
