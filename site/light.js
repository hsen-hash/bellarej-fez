// Photographic light: how much sky each spot of the city sees, where the houses shade it, light bounced off sunlit walls, and air between the eye and things.
// Baked on the graphics card at load from the height map of the city; the shade is redrawn when the sun moves.
import * as T from './vendor/three.module.min.js';
const v2 = () => ({ value: new T.Vector2() }), v3 = () => ({ value: new T.Vector3() });
export const L = { lF: { value: null }, lS: { value: null }, lO: v2(), lZ: v2(), lOn: { value: 0 }, lSun: v3(), lSunC: { value: new T.Color() }, lHaze: { value: new T.Color() }, lAir: { value: .00016 }, lNear: { value: new T.Vector3(0, 0, 1e9) }, lDay: { value: 1 }, lGround: { value: 0 } };
const PARS = `uniform sampler2D lF,lS;uniform vec2 lO,lZ;uniform float lOn,lAir,lDay,lGround;uniform vec3 lSun,lSunC,lHaze,lNear;
vec3 lWorld(vec3 v){return cameraPosition-(vec4(v,0.)*viewMatrix).xyz;}
vec3 lFeel(vec3 w,vec3 n){vec2 u=(w.xz+n.xz*1.15-lO)/lZ;if(lOn<.5||u.x<0.||u.y<0.||u.x>1.||u.y>1.)return vec3(1.,0.,0.);vec4 f=texture2D(lF,u);float t=clamp((w.y-f.y)/max(f.z-f.y,1.),0.,1.);float hi=step(1.6,f.z-f.y);return vec3(mix(f.x,1.,hi*t*t*(3.-2.*t)*(n.y>.5?1.:.82)),t,1.-f.x);}
float lShade(vec3 w,vec3 n){float d=distance(w.xz,lNear.xy);if(lOn<.5||d<lNear.z*.78)return 1.;float k=smoothstep(lNear.z*.78,lNear.z*.96,d);vec2 u=(w.xz+n.xz*.7-lO)/lZ;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)return 1.;float c=texture2D(lS,u).r;return mix(1.,smoothstep(-.5,.7,w.y+.25-c),k);}
`;
const C = T.ShaderChunk;
C.lights_pars_begin = PARS + C.lights_pars_begin;
C.lights_fragment_begin = 'vec3 lW=lWorld(vViewPosition),lN=inverseTransformDirection(nonPerturbedNormal,viewMatrix);\n' + C.lights_fragment_begin.replace(/(directLight\.color \*= \( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap[^;]*;)([\s\S]*?#endif)/, '$1$2\n\t\tdirectLight.color*=lShade(lW,lN);');
C.aomap_fragment += `\n#ifdef STANDARD\n{vec3 q=lFeel(lW,lN);reflectedLight.indirectDiffuse*=mix(vec3(.94,.97,1.05),vec3(1.),q.x)*mix(.27,1.,q.x);reflectedLight.indirectSpecular*=q.x;
 float b=q.z*(.25+.75*(1.-abs(q.y-.55)))*(1.-lN.y*.25);reflectedLight.indirectDiffuse+=diffuseColor.rgb*lSunC*vec3(.95,.74,.5)*b*.06*lDay;}\n#endif\n`;
C.opaque_fragment += `\n#ifdef STANDARD\n{vec3 r=lWorld(vViewPosition)-cameraPosition;float d=length(r),h=exp(-max(0.,mix(cameraPosition.y,cameraPosition.y+r.y,.5)-lGround)/260.);float f=1.-exp(-d*lAir*(.35+.65*h));float s=max(dot(r/d,lSun),0.);gl_FragColor.rgb=mix(gl_FragColor.rgb,lHaze+lSunC*pow(s,9.)*.05*lDay,f);}\n#endif\n`;
C.fog_fragment = '';
C.tonemapping_pars_fragment = C.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\( vec3 color \) \{ return color; \}/, `vec3 filmic(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec3 CustomToneMapping(vec3 c){c*=toneMappingExposure*.62;float l=dot(c,vec3(.2126,.7152,.0722));vec3 a=filmic(c),b=c/max(l,1e-4)*filmic(vec3(l));b=mix(b,vec3(filmic(vec3(l))),smoothstep(.55,1.6,l));vec3 o=mix(a,b,.42);float g=dot(o,vec3(.2126,.7152,.0722));return clamp(mix(vec3(g),o,.94),0.,1.);}`);
// every lit material carries these uniforms
export const lit = (s) => { Object.assign(s.uniforms, L); return s; };
T.Material.prototype.onBeforeCompile = lit;

let q = null, W = 0, H = 0, tall = null, sunT = null, done = new T.Vector3();
const rest = () => new Promise((r) => setTimeout(r, 0));
// with n strips the work is handed to the card a little at a time, so no single draw can hold up the page
const run = async (R, frag, u, to, n = 1) => { const m = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: u, vertexShader: 'in vec3 position;void main(){gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'precision highp float;precision highp int;precision highp sampler2D;precision highp isampler2D;out vec4 o;' + frag }); if (!q) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); q = new T.Mesh(g); q.frustumCulled = false; } const cam = new T.Camera(), hh = to.height; for (let i = 0; i < n; i++) { if (i) await rest(); q.material = m; to.scissorTest = n > 1; const y0 = Math.floor(hh * i / n); to.scissor.set(0, y0, to.width, Math.floor(hh * (i + 1) / n) - y0); const was = R.getRenderTarget(), a = R.autoClear, sh = R.shadowMap.needsUpdate; R.shadowMap.needsUpdate = false; R.setRenderTarget(to); R.render(q, cam); if (n > 1) R.getContext().flush(); R.setRenderTarget(was); R.autoClear = a; R.shadowMap.needsUpdate = sh; } m.dispose(); };
const target = (f, k = 1, t = T.HalfFloatType) => new T.WebGLRenderTarget(Math.ceil(W / k), Math.ceil(H / k), { format: f, type: t, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, generateMipmaps: false });
export async function bake(R, cells, gw, gh, near, N, res) {
  if (!R.extensions.has('EXT_color_buffer_float') && !R.extensions.has('EXT_color_buffer_half_float')) return; W = Math.round(gw / res); H = Math.round(gh / res);
  const raw = (d, w, h) => { const t = new T.DataTexture(d, w, h, T.RedIntegerFormat, T.ShortType); t.internalFormat = 'R16I'; t.needsUpdate = true; return t; }, tc = raw(cells, gw, gh), tn = raw(near, N.w, N.h); L.lO.value.set(N.x0, N.z0); L.lZ.value.set(gw, gh); tall = target(T.RedFormat);
  await run(R, `uniform isampler2D c,n;uniform float res;uniform vec3 g;float gr(vec2 p){vec2 u=clamp(p/g.x-.5,vec2(0.),g.yz-1.001);ivec2 i=ivec2(u);vec2 f=u-vec2(i);
   #define A(a,b) float(texelFetch(n,i+ivec2(a,b),0).r)
   return mix(mix(A(0,0),A(1,0),f.x),mix(A(0,1),A(1,1),f.x),f.y)*.1;}
   void main(){vec2 p=gl_FragCoord.xy*res;ivec2 a=ivec2(p);float h=-999.;int k=res>1.6?1:0;for(int y=0;y<=k;y++)for(int x=0;x<=k;x++){int v=texelFetch(c,clamp(a+ivec2(x,y)-k/2,ivec2(0),textureSize(c,0)-1),0).r;h=max(h,v==-32768?gr(p):float(v)*.1);}o=vec4(h);}`, { c: { value: tc }, n: { value: tn }, res: { value: res }, g: { value: new T.Vector3(N.s, N.w, N.h) } }, tall, 2); tc.dispose(); tn.dispose();
  const half = res < 2 ? 2 : 1, ao = target(T.RedFormat, half), low = target(T.RedFormat), F = target(T.RGBAFormat), px = { value: new T.Vector2(1 / W, 1 / H) }, U = { h: { value: tall.texture }, a: { value: ao.texture }, l: { value: low.texture }, px, res: { value: res }, z: { value: half } }, S = half > 1 ? 8 : 4;
  // open sky, at half the detail: it is blurred afterwards anyway
  await run(R, `uniform sampler2D h;uniform vec2 px;uniform float res,z;void main(){vec2 u=gl_FragCoord.xy*px*z;float y=texture(h,u).r+.3,s=0.;for(int i=0;i<12;i++){float a=float(i)*.5235988+.2;vec2 d=vec2(cos(a),sin(a))*px/res;float m=0.;float r=1.3;for(int k=0;k<6;k++){m=max(m,(texture(h,u+d*r).r-y)/r);r*=1.62;}s+=1.-m/sqrt(1.+m*m);}o=vec4(s/12.);}`, U, ao, S);
  const line = (d) => `uniform sampler2D ${d ? 'l' : 'h'};uniform vec2 px;uniform float res;void main(){vec2 u=gl_FragCoord.xy*px;float m=1e9;for(int i=-3;i<=3;i++)m=min(m,texture(${d ? 'l' : 'h'},u+vec2(${d ? '0.,i' : 'i,0.'})*px*1.1/res).r);o=vec4(m);}`, tmp = target(T.RedFormat);
  await run(R, line(0), U, tmp, 2); await run(R, line(1), { ...U, l: { value: tmp.texture } }, low, 2); tmp.dispose(); // the floor nearby
  await run(R, `uniform sampler2D h,a,l;uniform vec2 px;uniform float res;void main(){vec2 u=gl_FragCoord.xy*px;float lo=texture(l,u).r,s=0.,w=0.,hi=0.,n=0.;for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){float e=float(x*x+y*y);if(e>10.5)continue;vec2 q=u+vec2(x,y)*px*1.4/res;float v=texture(h,q).r,k=exp(-e*.3);if(v<lo+1.4){s+=texture(a,q).r*k;w+=k;}}for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){float v=texture(h,u+vec2(x,y)*px*3.4/res).r;if(v>lo+1.6){hi+=v;n+=1.;}}hi=n>1.5?hi/n:lo;o=vec4(w>0.?s/w:texture(a,u).r,lo,hi,1.);}`, U, F, S);
  low.dispose();
  ao.dispose(); sunT = target(T.RedFormat); L.lF.value = F.texture; L.lS.value = sunT.texture; L.lOn.value = 1; done.set(0, 0, 0);
}
export function sun(R, s) { // height below which each spot lies in shade
  if (!sunT || done.distanceTo(s) < .035) return; done.copy(s); const k = Math.hypot(s.x, s.z) || 1e-3; run(R, `uniform sampler2D h;uniform vec2 px,d;uniform float t,res;void main(){vec2 u=gl_FragCoord.xy*px;float c=-999.,r=res*1.1;for(int i=0;i<34;i++){c=max(c,texture(h,u+d*r*px/res).r-r*t);r+=res*.75+r*.045;}o=vec4(c);}`, { h: { value: tall.texture }, px: { value: new T.Vector2(1 / W, 1 / H) }, res: L.lRes ||= { value: L.lZ.value.x / W }, d: { value: new T.Vector2(s.x / k, s.z / k) }, t: { value: s.y / k } }, sunT);
}
