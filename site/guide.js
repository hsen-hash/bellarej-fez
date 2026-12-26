// The stories in the city: where each one waits, the gold star that marks it, where the cat arrives, and the walk down Talaa Kebira.
import * as T from './vendor/three.module.min.js';
import { TALES, of } from './tales.js';
import { ground } from './world.js';
const { hypot, cos, sin, atan2, PI, abs } = Math;
export function guide(scene, J, marks, H, read, wet) {
  const floor = (x, z, y) => H(x, z, (y ?? ground(x, z)) + 1.5);
  // is there room to stand here, level all round and open above the head
  const open = (x, z, y, r) => { const h = floor(x, z, y); if (abs(h - (y ?? h)) > .5) return null; for (let i = 0; i < 12; i++) { const a = i * PI / 6; for (const q of [r * .5, r]) if (wet(x + cos(a) * q, z + sin(a) * q) || abs(floor(x + cos(a) * q, z + sin(a) * q, y ?? h - .01) - h) > .24) return null; } return h; };
  const settle = (x, z, y, r = .5) => { for (const q of [r, r * .7, r * .5]) for (let d = 0; d < 7; d += .3) for (let i = 0, n = d ? Math.ceil(d * 12) : 1; i < n; i++) { const a = i / n * 2 * PI, X = x + cos(a) * d, Z = z + sin(a) * d, h = open(X, Z, y, q); if (h !== null) return [X, h, Z]; } return [x, floor(x, z, y), z]; };
  const at = (o, u, w) => [o.x + cos(o.a) * u * o.u - sin(o.a) * w * o.w, o.z + sin(o.a) * u * o.u + cos(o.a) * w * o.w], SPOT = [[.62, -.6], [-.05, .72], [-.7, -.55]], VAT = [[.2, -.62], [.05, .1], [-.5, 0]], WAY = [[.5, 0], [1.2, .7], [-1.1, -.7]];
  // Talaa Kebira, from the blue gate down to the perfumers
  const way = J.roads.filter((r) => /Kbira/.test(r[2])).map((r) => r.slice(3).map((v) => v / 10)).sort((a, b) => b.at(-2) - a.at(-2))[0], S = [0]; for (let i = 2; i < way.length; i += 2) S.push(S.at(-1) + hypot(way[i] - way[i - 2], way[i + 1] - way[i - 1]));
  const on = (s) => { let i = 1; while (i < S.length - 1 && S[i] < s) i++; const t = Math.max(0, Math.min(1, (s - S[i - 1]) / (S[i] - S[i - 1] || 1))), k = i * 2; return [way[k - 2] + (way[k] - way[k - 2]) * t, way[k - 1] + (way[k + 1] - way[k - 1]) * t]; };
  const along = (x, z) => { let b = 1e9, s = 0; for (let i = 0; i + 3 < way.length; i += 2) { const dx = way[i + 2] - way[i], dz = way[i + 3] - way[i + 1], t = Math.max(0, Math.min(1, ((x - way[i]) * dx + (z - way[i + 1]) * dz) / (dx * dx + dz * dz || 1))), d = hypot(way[i] + dx * t - x, way[i + 1] + dz * t - z); if (d < b) { b = d; s = S[i / 2] + t * hypot(dx, dz); } } return [s, b]; };
  // an eight-pointed star of brass, turning in its own light
  const sh = new T.Shape(); for (let i = 0; i < 16; i++) { const a = i * PI / 8, r = i % 2 ? .122 : .16; sh[i ? 'lineTo' : 'moveTo'](sin(a) * r, cos(a) * r); } const hole = new T.Path(); hole.absarc(0, 0, .055, 0, 2 * PI, true); sh.holes.push(hole);
  const geo = new T.ExtrudeGeometry(sh, { depth: .03, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 2, curveSegments: 16 }).center(), gold = new T.MeshStandardMaterial({ color: '#e0a640', metalness: .5, roughness: .3, emissive: '#e8961e', emissiveIntensity: .75, fog: false }), dim = new T.MeshStandardMaterial({ color: '#fbf3df', roughness: .5, emissive: '#6f6a5c', emissiveIntensity: .3 });
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, 'rgba(255,205,110,.75)'); gr.addColorStop(.35, 'rgba(255,180,70,.22)'); gr.addColorStop(1, 'rgba(255,170,50,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const halo = new T.SpriteMaterial({ map: new T.CanvasTexture(c), blending: T.AdditiveBlending, depthWrite: false, transparent: true, fog: false });
  const all = TALES.map((t) => { const o = new T.Group(), m = new T.Mesh(geo, gold), h = new T.Sprite(halo); h.scale.setScalar(1.05); o.add(m, h); o.visible = false; scene.add(o); return { t, o, m, h, x: 0, y: 0, z: 0, s: 0 }; });
  // arrive first, then see how far the cat can walk from there, and set the stories down on that ground
  const door = {}, way2 = (id) => marks.inn[id].y === null && id !== 'chouara' && id !== 'merinids'; for (const id in marks.inn) if (of(id).length) { const o = marks.inn[id], [x, y, z] = settle(...at(o, ...(way2(id) ? [-.2, 0] : id === 'chouara' ? [-.4, -.7] : [-.6, .3])), o.y), st = .4, seen = new Map([[0, y]]), Q = [[0, 0]], far = Math.min(90, (o.u + 8) * 2 / st), F = []; door[id] = [x, y, z];
    for (let n = 0; n < Q.length; n++) { const [a, b] = Q[n], h = seen.get(a * 1000 + b), X = x + a * st, Z = z + b * st; F.push([X, h, Z]); for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (a + u) * 1000 + b + v; if (seen.has(k) || abs(a + u) > far || abs(b + v) > far) continue; const g = H(X + u * st, Z + v * st, h + .5), m = H(X + u * st / 2, Z + v * st / 2, h + .5); if (abs(g - h) < .29 && abs(m - h) < .25 && !wet(X + u * st, Z + v * st)) { seen.set(k, g); Q.push([a + u, b + v]); } } }
    const got = []; for (const q of all) if (q.t.place === id) { const [X, Z] = at(o, ...(way2(id) ? WAY : id === 'chouara' ? VAT : SPOT)[(q.t.n - 1) % 3]), l = F.filter((f) => got.every((g) => hypot(g[0] - f[0], g[2] - f[2]) > 3.2) && hypot(f[0] - x, f[2] - z) > 2.2).map((f) => [hypot(f[0] - X, f[2] - Z), f]).sort((a, b) => a[0] - b[0]), p = (l.find(([, f]) => open(f[0], f[2], f[1] - .01, .4) !== null) || l[0] || [0, [x, y, z]])[1]; [q.x, q.y, q.z] = p; got.push(p); } }
  for (const q of all) if (q.t.at) { q.s = along(...q.t.at)[0]; [q.x, q.y, q.z] = settle(...on(q.s), null, .4); }
  const stops = all.filter((q) => q.t.at).sort((a, b) => a.s - b.s); let clock = 0;
  return { all, stops, settle, way, along, on, length: S.at(-1),
    // where the cat stands on arrival: inside, looking at the first story still to read
    enter(id) { const [x, y, z] = door[id], q = this.next(id) || all.find((v) => v.t.place === id); return [x, z, atan2(-(q.x - x), -(q.z - z)), y + 1]; },
    next: (id) => all.find((q) => q.t.place === id && !read.has(q.t.id)),
    here(p) { let b = null, d = 75; for (const q of all) { const e = hypot(q.x - p.x, q.z - p.z); if (e < d) { d = e; b = q.t.place; } } return b; },
    near(p, r) { return all.find((q) => q.o.visible && abs(q.y - p.y) < 1.2 && hypot(q.x - p.x, q.z - p.z) < r); },
    update(p, cat, dt) { clock += dt; for (const q of all) { q.o.visible = cat && hypot(q.x - p.x, q.z - p.z) < 90; if (!q.o.visible) continue; const got = read.has(q.t.id); q.m.material = got ? dim : gold; q.h.visible = !got; q.o.position.set(q.x, q.y + .42 + sin(clock * 1.6 + q.s) * .03, q.z); q.m.rotation.y = clock * .9; } } };
}
export { TALES, of };
