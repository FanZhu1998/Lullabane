// Renderer: one lighting model for everything, moon shadows, a true mirror for wet floors, lit air, bloom from what glows, a film grade, and the Requiem "engraving" look.
import * as THREE from '../lib/three.module.min.js';
import { cube, GL_CUBE } from './grade.js';
import { Air } from './air.js';
export { THREE };
const V3 = THREE.Vector3,
  C = (r, g, b) => new THREE.Vector3(r, g, b),
  V4 = (...a) => new THREE.Vector4(...a),
  many = (n, f) => Array.from({ length: n }, f);
export const MAXP = 6,
  BEAMS = 3;
const dot = (T, ...a) => {
  const t = new T(new Uint8Array([0, 0, 0, 255]), ...a);
  t.needsUpdate = true;
  return t;
};
export const BLANK = { flat: dot(THREE.DataTexture, 1, 1), stack: dot(THREE.DataArrayTexture, 1, 1, 1) };
/** four soft noises in one small picture that repeats: 8, 33, 112 and 20 lumps across */
function lumps(n = 256) {
  const d = new Uint8Array(n * n * 4),
    r = (x, y, s) => {
      let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 974711)) | 0;
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
    };
  [8, 33, 112, 20].forEach((m, c) => {
    for (let y = 0, o = c; y < n; y++) {
      const v = (y / n) * m,
        j = Math.floor(v),
        g = v - j,
        G = g * g * (3 - 2 * g);
      for (let x = 0; x < n; x++, o += 4) {
        const u = (x / n) * m,
          i = Math.floor(u),
          f = u - i,
          F = f * f * (3 - 2 * f),
          a = r(i, j, c),
          b = r((i + 1) % m, j, c),
          e = r(i, (j + 1) % m, c),
          k = r((i + 1) % m, (j + 1) % m, c);
        d[o] = ((a + (b - a) * F) * (1 - G) + (e + (k - e) * F) * G) * 255;
      }
    }
  });
  const t = new THREE.DataTexture(d, n, n);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}
export const U = {
  // shared by every material
  uTime: { value: 0 },
  uSun: { value: new V3(0.3, 0.7, -0.6).normalize() },
  uSunC: { value: C(1, 1, 1) },
  uAmbT: { value: C(0.05, 0.07, 0.12) },
  uAmbB: { value: C(0.02, 0.02, 0.03) },
  uRimC: { value: C(0.3, 0.4, 0.6) },
  uFogC: { value: C(0.02, 0.03, 0.05) },
  uFogM: { value: C(0.1, 0.13, 0.2) },
  uFogP: { value: V4(0.02, 0.12, -2, 0.96) },
  uSh: { value: null },
  uShM: { value: new THREE.Matrix4() },
  uShP: { value: V4(1 / 1536, 0.0006, 1, 0) },
  uPL: { value: many(MAXP, () => V4(0, -999, 0, 1)) },
  uPC: { value: many(MAXP, () => C(0, 0, 0)) },
  uTexC: { value: BLANK.stack },
  uTexN: { value: BLANK.stack },
  uEnvA: { value: null },
  uEnvB: { value: null },
  uEnvT: { value: 0 },
  uEnvK: { value: 1 },
  uPx: { value: 1 },
  uWet: { value: 0 },
  uReq: { value: 0 },
  uBake: { value: 1 },
  uHero: { value: new V3() },
  uNz: { value: lumps() },
  uLow: { value: 0 }, // 1 while drawing what only the mirror sees
  uMirT: { value: BLANK.flat },
  uMirM: { value: new THREE.Matrix4() },
  uMirP: { value: V4(0, 0, 5, 1) }, // the mirror: picture, matrix; its height, its strength, its softest level, gain
  uGA: { value: many(BEAMS, () => V4(0, 0, 0, 1)) },
  uGD: { value: many(BEAMS, () => V4(0, -1, 0, 1)) },
  uGX: { value: many(BEAMS, () => V4(1, 0, 0, 1)) },
  uGC: { value: many(BEAMS, () => V4(0, 0, 0, -1)) },
  uGE: { value: many(BEAMS, () => V4(1, 0, 0, 0)) }, // beams: origin and first radius; direction and length; side and last radius; colour and picture; height over width, how far on
};
export const GL_COMMON = /* glsl */ `
precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DShadow; precision highp samplerCube; precision highp sampler3D;
uniform float uTime,uWet,uReq,uBake,uEnvT,uEnvK,uLow; uniform vec3 uSun,uSunC,uAmbT,uAmbB,uRimC,uFogC,uFogM,uHero; uniform vec4 uFogP;
uniform sampler2DShadow uSh; uniform mat4 uShM; uniform vec4 uShP; uniform vec4 uPL[${MAXP}]; uniform vec3 uPC[${MAXP}];
uniform sampler2DArray uTexC,uTexN; uniform samplerCube uEnvA,uEnvB;
uniform sampler2D uMirT,uNz; uniform mat4 uMirM; uniform vec4 uMirP; uniform vec4 uGA[${BEAMS}],uGD[${BEAMS}],uGX[${BEAMS}],uGC[${BEAMS}],uGE[${BEAMS}];
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}
float shadow(vec3 wp,vec3 n){
  vec4 q=uShM*vec4(wp+n*.035,1.);vec3 c=q.xyz*.5+.5;if(any(lessThan(c.xy,vec2(.01)))||any(greaterThan(c.xy,vec2(.99)))||c.z>.999)return 1.;
  float z=c.z-uShP.y,t=uShP.x*1.25,s=0.;float a=h12(gl_FragCoord.xy)*6.283;vec2 r=vec2(cos(a),sin(a))*t,r2=vec2(-r.y,r.x);
  s=texture(uSh,vec3(c.xy+r,z))+texture(uSh,vec3(c.xy-r,z))+texture(uSh,vec3(c.xy+r2,z))+texture(uSh,vec3(c.xy-r2,z));s*=.25;
  vec2 e=abs(c.xy-.5)*2.;return mix(s,1.,smoothstep(.8,.98,max(e.x,e.y)));}
vec3 fogit(vec3 col,vec3 wp){
  vec3 d=wp-cameraPosition;float l=length(d);vec3 v=d/l;float hb=uFogP.z,k=uFogP.y;
  float a=exp(-max(0.,cameraPosition.y-hb)*k),b=exp(-max(0.,wp.y-hb)*k);float hd=(a+b)*.5;
  float f=1.-exp(-(l*uFogP.x)*(.35+1.9*hd));f=min(f,uFogP.w);float m=pow(max(0.,dot(v,uSun)*.5+.5),6.);
  col=mix(col,mix(uFogC,uFogM,m),f);return col.r+col.g+col.b<1e4?max(col,vec3(0.)):uFogM;} // nothing that is not a number gets into the picture: the mirror's soft levels would spread it wide
float ggx(float nh,float r){float a=r*r;a*=a;float d=nh*nh*(a-1.)+1.;return a/(3.1416*d*d+1e-5);}
/* how much a surface of roughness a throws from light to eye: spread times shadowing, times pi */
float lobe(float a,float nl,float nv,float nh){float a2=a*a,d=nh*nh*(a2-1.)+1.;return min(a2/(d*d+1e-6)*.5/mix(2.*nl*nv,nl+nv,a),90.);}
vec3 env(vec3 r,float ro){float l=sqrt(ro)*5.6;return mix(textureLod(uEnvA,r,l).rgb,textureLod(uEnvB,r,l).rgb,uEnvT)*uEnvK;}
/* the same, summed over a whole sky */
vec3 splitsum(vec3 f0,float r,float nv){vec4 q=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y;vec2 k=vec2(-1.04,1.04)*a+q.zw;return f0*k.x+k.y;}
/* tangents out of the picture's own slopes: how u and v change across the surface */
void slopes(vec3 n,vec3 wp,vec2 uv,out vec3 T,out vec3 B){vec3 dx=dFdx(wp),dy=dFdy(wp);vec2 ux=dFdx(uv),uy=dFdy(uv);vec3 a=cross(dy,n),b=cross(n,dx);T=a*ux.x+b*uy.x;B=a*ux.y+b*uy.y;}
vec3 bend(vec3 n,vec3 T,vec3 B,vec2 q){float k=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));return normalize(n+T*k*q.x-B*k*q.y);}
vec3 perturb(vec3 n,vec3 wp,vec2 uv,vec2 m,float s){vec3 T,B;slopes(n,wp,uv,T,B);return bend(n,T,B,(m*2.-1.)*s);}
/* what a beam carries across its width: leaves, or a window */
vec3 pane(vec4 c,vec4 e,vec2 q,float lod){if(c.w<-.5){float k=vn(q*2.3+uTime*.05)*.6+vn(q*5.1-uTime*.07)*.4;return vec3(smoothstep(.30,.66,k));}vec3 t=textureLod(uTexC,vec3(q*vec2(.5,-.5)+.5,c.w),lod).rgb;return t*2.4;}
bool within(int i,vec3 p,out vec2 q,out float h){vec3 d=p-uGA[i].xyz;h=dot(d,uGD[i].xyz)/uGD[i].w;if(h<0.||h>1.1)return false;vec3 X=uGX[i].xyz,Y=cross(uGD[i].xyz,X);q=vec2(dot(d,X),dot(d,Y)/uGE[i].x)/mix(uGA[i].w,uGX[i].w,h);return true;}
vec3 beams(vec3 p,vec3 n,float wrap){vec3 s=vec3(0.);for(int i=0;i<${BEAMS};i++){if(uGE[i].y<=0.)continue;vec2 q;float h;if(!within(i,p,q,h))continue;float e=uGC[i].w<-.5?smoothstep(1.,.45,length(q)):smoothstep(1.02,.90,max(abs(q.x),abs(q.y)));if(e<=0.)continue;s+=uGC[i].rgb*pane(uGC[i],uGE[i],q,3.6)*e*max(0.,(-dot(n,uGD[i].xyz)+wrap)/(1.+wrap))*uGE[i].z;}return s;}
/* the picture in the floor. ro: how blurred; wet stone draws a lamp out into a long streak */
vec3 mirrored(vec3 wp,vec3 n,float ro){vec4 q=uMirM*vec4(wp.x,uMirP.x,wp.z,1.);vec2 u=q.xy/q.w*.5+.5;vec3 t=mat3(viewMatrix)*vec3(n.x,0.,n.z);u+=vec2(-t.x,t.y+t.z*.5)*.16;
  float l=ro*uMirP.z,s=ro*.052+.0006;vec3 c=textureLod(uMirT,u,l).rgb*.30;c+=(textureLod(uMirT,u+vec2(0.,s),l).rgb+textureLod(uMirT,u-vec2(0.,s),l).rgb)*.22+(textureLod(uMirT,u+vec2(0.,s*2.3),l).rgb+textureLod(uMirT,u-vec2(0.,s*2.3),l).rgb)*.13;return min(c,vec3(24.));}
/* alb,rough,metal: what it is made of. baked: lamplight worked out beforehand; from: where most of it comes from; keen: how much of it comes from there. sky: how open to the sky. pool,still: a mirror picture and how far it replaces the surroundings */
struct Surf{vec3 alb;vec3 n;float rough;float metal;float ao;vec3 baked;float wrap;float sheen;vec3 from;float keen;float sky;vec3 pool;float still;float clear;};
Surf surf(vec3 alb,vec3 n,float rough,float metal,float ao){return Surf(alb,n,rough,metal,ao,vec3(0.),0.,0.,vec3(0.,1.,0.),0.,1.,vec3(0.),0.,0.);}
vec3 lightit(Surf s,vec3 wp,vec3 gn,out float sh){
  vec3 v=normalize(cameraPosition-wp);float nv=clamp(abs(dot(s.n,v)),.03,1.);
  vec3 nx=dFdx(s.n),ny=dFdy(s.n);float r2=s.rough*s.rough;float a=clamp(sqrt(r2*r2+min(.5*(dot(nx,nx)+dot(ny,ny)),.16)),.004,1.); // sparkle finer than a pixel becomes sheen
  vec3 f0=mix(vec3(.04+.02*s.clear),s.alb,s.metal),dif=vec3(0.),spec=vec3(0.);
  for(int i=-1;i<${MAXP};i++){vec3 L,c;if(i<0){L=uSun;float up=dot(gn,uSun);sh=up<-.1&&s.wrap<=0.?0.:shadow(wp,gn);c=uSunC*sh;}else{L=uPL[i].xyz-wp;float r=uPL[i].w,q=dot(L,L);if(q>r*r)continue;float w=1.-q/(r*r);w*=w;L*=inversesqrt(q);c=uPC[i]*w/(1.+q*.35);}
    float nl=dot(s.n,L);dif+=c*max(0.,(nl+s.wrap)/(1.+s.wrap));if(nl<=0.||uLow>.5)continue;vec3 h=normalize(v+L);float vh=max(0.,dot(v,h));spec+=c*nl*lobe(a,nl,nv,max(0.,dot(s.n,h)))*(f0+(1.-f0)*pow(1.-vh,5.));}
  // lamplight from beforehand still knows which way it came
  vec3 E=s.baked*uBake;if(s.keen>0.){float b=max(dot(gn,s.from),.16),nl=max(0.,dot(s.n,s.from));dif+=E*mix(1.,min(nl/b,2.4),s.keen);if(uLow<.5){vec3 h=normalize(v+s.from);float aa=max(a,.07);spec+=E*s.keen/b*nl*lobe(aa,nl+1e-3,nv,max(0.,dot(s.n,h)))*(f0+(1.-f0)*pow(1.-max(0.,dot(v,h)),5.))*.8;}}else dif+=E;
  dif+=beams(wp,s.n,s.wrap);
  vec3 amb=mix(uAmbB,uAmbT,s.n.y*.5+.5)*s.ao*mix(.55,1.,s.sky);if(s.keen<0.)amb=amb*.6+env(s.n,1.)*.85*s.ao; // things that move carry no lamplight of their own: they take it from round about
  vec3 F=splitsum(f0,s.rough,nv),rf=reflect(-v,s.n);float so=clamp(pow(max(nv+s.ao,1e-3),exp2(-12.*s.rough-1.))-1.+s.ao,0.,1.);
  vec3 en=uLow>.5?mix(uAmbB,uAmbT*1.6,smoothstep(-.4,.9,rf.y)):env(rf,s.rough)*mix(.45,1.,s.sky)+E*.35;spec+=mix(en*so,s.pool,s.still)*F*(1.+s.still*uMirP.w);
  if(s.clear>0.&&uLow<.5){float fc=(.04+.96*pow(1.-clamp(dot(gn,v),0.,1.),5.))*s.clear;vec3 rc=reflect(-v,gn);spec=spec*(1.-fc)+mix(env(rc,.10)*so,s.pool,s.still)*fc;} // varnish over it all
  return s.alb*(1.-s.metal)*(dif+amb)+spec+s.sheen*pow(1.-nv,3.)*(amb+dif*.4)*s.alb*3.;}
`;
/** alpha in the main picture says how much of a pixel a figure covers (o.figure): the lit air and the lens need to know at an outline. The world writes none, and light laid over things leaves it alone */
export function material(vs, fs, uniforms = {}, { figure, ...o } = {}) {
  if (o.transparent) {
    const B = o.blending ?? THREE.NormalBlending;
    if (B !== THREE.CustomBlending) {
      o.blendSrc = THREE.SrcAlphaFactor;
      o.blendDst = B === THREE.AdditiveBlending ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor;
    }
    o.blending = THREE.CustomBlending;
    o.blendSrcAlpha = THREE.ZeroFactor;
    o.blendDstAlpha = THREE.OneFactor;
  } else if (!figure)
    fs = '#define main main_\n#define outC outW\nvec4 outW;\n' + fs + '\n#undef main\n#undef outC\nvoid main(){main_();outC=vec4(outW.rgb,0.);}';
  const m = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3,
    vertexShader: 'precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DShadow;\n' + vs,
    fragmentShader: GL_COMMON + '\nout vec4 outC;\n' + fs,
    uniforms: {},
    ...o,
  });
  m.uniforms = { ...U, ...uniforms };
  return m;
}
// ---------------------------------------------------------------- textures
const img = url =>
  new Promise((ok, no) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = () => no(new Error('image ' + url));
    i.src = url;
  });
/** {u, blob, url} from the loader: three ways in, because browsers differ in what they allow */
export async function loadImg(s) {
  try {
    return await img(s.url);
  } catch (e) {
    try {
      return await createImageBitmap(s.blob);
    } catch (e2) {
      return await img(s.u);
    }
  }
}
const pause = () => new Promise(r => setTimeout(r, 0));
function stack(data, w, n, srgb, aniso) {
  const t = new THREE.DataArrayTexture(data, w, w, n);
  t.format = THREE.RGBAFormat;
  t.type = THREE.UnsignedByteType;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = aniso;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.needsUpdate = true;
  t.onUpdate = () => {
    t.image.data = null;
  };
  return t;
}
const easel = w => {
  const c = document.createElement('canvas');
  c.width = c.height = w;
  const x = c.getContext('2d', { willReadFrequently: true });
  x.imageSmoothingQuality = 'high';
  return x;
};
export async function arrayTexture(src, srgb, aniso = 4, max = 4096) {
  const im = await loadImg(src),
    W = im.width,
    w = Math.min(W, max),
    n = Math.round(im.height / W),
    x = easel(w),
    data = new Uint8Array(w * w * 4 * n);
  for (let i = 0; i < n; i++) {
    x.drawImage(im, 0, i * W, W, W, 0, 0, w, w);
    data.set(x.getImageData(0, 0, w, w).data, i * w * w * 4);
  }
  return stack(data, w, n, srgb, aniso);
}
/** the surfaces of a place. Four pictures, two tiles across: colour; slope across; slope along; roughness, height and metal-with-shade. Eight channels go into two stacks. One picture is opened at a time, to spare a phone's memory */
export async function surfaces([col, nx, ny, srf], n, aniso = 4, max = 4096) {
  let W, w, px, x, A, B;
  const each = async (src, f) => {
    const im = await loadImg(src);
    if (!x) {
      W = im.width / 2;
      w = Math.min(W, max);
      px = w * w;
      x = easel(w);
      A = new Uint8Array(px * 4 * n);
      B = new Uint8Array(px * 4 * n);
    }
    for (let i = 0; i < n; i++) {
      x.drawImage(im, (i & 1) * W, (i >> 1) * W, W, W, 0, 0, w, w);
      f(x.getImageData(0, 0, w, w).data, i * px * 4);
      if (i % 5 === 4) await pause();
    }
    im.close?.();
  };
  await each(col, (d, o) => A.set(d, o));
  await each(srf, (d, o) => {
    for (let k = 0; k < d.length; k += 4, o += 4) {
      B[o + 2] = d[k];
      A[o + 3] = d[k + 1];
      B[o + 3] = d[k + 2];
    }
  });
  for (const [s, c] of [
    [nx, 0],
    [ny, 1],
  ])
    await each(s, (d, o) => {
      for (let k = 0; k < d.length; k += 4, o += 4) B[o + c] = d[k];
    });
  return [stack(A, w, n, true, aniso), stack(B, w, n, false, aniso)];
}
const TY = {
  uint16: Uint16Array,
  int16: Int16Array,
  uint8: Uint8Array,
  int8: Int8Array,
  float32: Float32Array,
  float16: Uint16Array,
  uint32: Uint32Array,
};
/** named views into a mesh file's buffer */
export function unpack(meta, buf) {
  const o = {};
  for (const k in meta.arrays) {
    const [off, n, t] = meta.arrays[k];
    o[k] = new TY[t](buf, off, n);
  }
  return o;
}
// ---------------------------------------------------------------- renderer
const FSV = `out vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`;
export const FAR = 2; // the layer of things a mirror does not need: water, far walls
/** what each picture quality can afford. px: most pixels; dpr: finest screen scale; msaa; sh: shadow map; mir: mirror size; vol: lit-air size (a fraction of the picture) and steps; tex: surface size */
export const TIERS = [
  { px: 0.8e6, dpr: 1.15, msaa: 2, sh: 1024, mir: 0, vol: 4, steps: 8, tex: 512, grow: 0.45, lens: false },
  { px: 1.35e6, dpr: 1.5, msaa: 4, sh: 1024, mir: 0.42, vol: 3, steps: 12, tex: 768, grow: 1, lens: true },
  { px: 2.3e6, dpr: 2, msaa: 4, sh: 1536, mir: 0.5, vol: 2, steps: 18, tex: 768, grow: 1.25, lens: true },
];
export class Gfx {
  constructor(canvas) {
    this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', alpha: false, stencil: false, depth: false });
    this.r.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.r.toneMapping = THREE.NoToneMapping;
    this.r.autoClear = false;
    this.r.info.autoReset = false;
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = true;
    this.cam = new THREE.PerspectiveCamera(55, 1, 0.15, 900);
    this.cam.layers.enable(FAR);
    this.scale = 1;
    this.q = 2;
    this.eco = 0;
    this.shakeV = 0;
    this.draws = 0;
    this.n = 0;
    this.shSize = 1536;
    this.shCam = new THREE.OrthographicCamera(-15, 15, 15, -15, 1, 90);
    this.mcam = new THREE.PerspectiveCamera();
    this.mcam.matrixAutoUpdate = false;
    this.mirY = 0;
    this.mirK = 0;
    this.mirWant = null; // the mirror: its height, how much of it shows, where it should be
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    tri.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2));
    this.fsq = new THREE.Mesh(tri);
    this.fsq.frustumCulled = false;
    this.fsS = new THREE.Scene();
    this.fsS.add(this.fsq);
    this.fsC = new THREE.Camera();
    const pm = (this.pm = (fs, u) =>
      new THREE.ShaderMaterial({
        glslVersion: THREE.GLSL3,
        vertexShader: FSV,
        fragmentShader: 'precision highp float;precision highp int;precision highp sampler3D;in vec2 vUv;out vec4 o;\n' + fs,
        uniforms: u,
        depthTest: false,
        depthWrite: false,
      }));
    this.air = new Air(this, U);
    // ---- what glows, spread by the lens: only light brighter than a lit surface can be gets in
    this.mDown = pm(
      `uniform sampler2D t,v;uniform vec2 px;uniform float first,thr;
      vec3 g(vec2 d){vec3 c=texture(t,vUv+d*px).rgb;float q=c.r+c.g+c.b;return q>=0.&&q<1e6?min(c,vec3(40.)):vec3(0.);}float k(vec3 c){return 1./(1.+max(c.r,max(c.g,c.b)));}
      void main(){vec3 a=g(vec2(-1,-1)),b=g(vec2(1,-1)),c=g(vec2(-1,1)),d=g(vec2(1,1)),e=g(vec2(0.));vec3 s;
      if(first>.5){vec4 f=texture(v,vUv);a=a*f.a+f.rgb;b=b*f.a+f.rgb;c=c*f.a+f.rgb;d=d*f.a+f.rgb;e=e*f.a+f.rgb;float wa=k(a),wb=k(b),wc=k(c),wd=k(d),we=k(e)*2.;s=(a*wa+b*wb+c*wc+d*wd+e*we)/(wa+wb+wc+wd+we);
       float l=max(s.r,max(s.g,s.b)),kn=thr*.55,w=clamp(l-thr+kn,0.,2.*kn);w=max(w*w/(4.*kn+1e-4),l-thr);s*=max(w,0.)/max(l,1e-4)+.010;}
      else s=(a+b+c+d)*.16+e*.36;o=vec4(s,1.);}`,
      { t: { value: null }, v: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 }, thr: { value: 1 } },
    );
    this.mUp = pm(
      `uniform sampler2D t;uniform vec2 px;uniform vec3 k;void main(){vec3 s=texture(t,vUv).rgb*4.;
      s+=(texture(t,vUv+vec2(px.x,0)).rgb+texture(t,vUv-vec2(px.x,0)).rgb+texture(t,vUv+vec2(0,px.y)).rgb+texture(t,vUv-vec2(0,px.y)).rgb)*2.;
      s+=texture(t,vUv+px).rgb+texture(t,vUv-px).rgb+texture(t,vUv+vec2(px.x,-px.y)).rgb+texture(t,vUv+vec2(-px.x,px.y)).rgb;o=vec4(s/16.*k,1.);}`,
      { t: { value: null }, px: { value: new THREE.Vector2() }, k: { value: C(1, 1, 1) } },
    );
    this.mUp.blending = THREE.CustomBlending;
    this.mUp.blendSrc = THREE.OneFactor;
    this.mUp.blendDst = THREE.OneFactor;
    this.mUp.transparent = true;
    // the faint level streak an anamorphic lens draws through a lamp
    this.mStr = pm(
      `uniform sampler2D t;uniform vec2 px;uniform float s;void main(){vec3 c=vec3(0.);float w=0.;for(int i=-6;i<=6;i++){float a=exp(-abs(float(i))*.34);c+=texture(t,vUv+vec2(float(i)*px.x*s,0.)).rgb*a;w+=a;}o=vec4(c/w,1.);}`,
      { t: { value: null }, px: { value: new THREE.Vector2() }, s: { value: 1 } },
    );
    // ---- the lens focused near: half size, how far out of focus in alpha; then each point gathers its neighbours' discs of light
    this.lens = { value: V4(2, 0.6, 6, 0) }; // distance in focus, how much of it is sharp, how quickly it goes, how strongly
    const COC = `uniform sampler2D dp;uniform vec4 lens;uniform vec2 nf;float dist(vec2 u){float z=texture(dp,u).r;return nf.x*nf.y/(nf.y-z*(nf.y-nf.x));}float coc(float d){float e=(d-lens.x)/max(d,.05);float s=max(0.,abs(d-lens.x)-lens.y);return clamp(sign(e)*s/(s+lens.z),-1.,1.)*lens.w;}`;
    this.nf = { value: new THREE.Vector2(0.15, 900) };
    const Q = { t: { value: null }, v: { value: null }, dp: { value: null }, px: { value: new THREE.Vector2() }, lens: this.lens, nf: this.nf };
    this.mPre = pm(
      `uniform sampler2D t,v;uniform vec2 px;${COC}void main(){vec4 f=texture(v,vUv);vec3 c=vec3(0.);float w=0.;for(int i=0;i<4;i++){vec2 d=vec2(i&1,i>>1)*2.-1.;vec3 s=min(texture(t,vUv+d*px*.5).rgb,vec3(30.));float k=1./(1.+max(s.r,max(s.g,s.b))*.5);c+=s*k;w+=k;}o=vec4(c/w*f.a+f.rgb,coc(dist(vUv)));}`,
      { ...Q },
    );
    this.mLens = pm(
      `uniform sampler2D t;uniform vec2 px;uniform float R;void main(){vec4 m=texture(t,vUv);float cs=abs(m.a)*R;bool keen=abs(m.a)<.06;/* sharp things take on what is behind them here: nobody sees it but the pixels at their outline */float n=keen?.02:1.;vec3 c=m.rgb*n;float e=R*R/68.,r=sqrt(e),a=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.283;for(int i=0;i<34;i++){if(r>=R)break;vec4 s=texture(t,vUv+vec2(cos(a),sin(a))*px*r);float q=abs(s.a)*R;if(s.a>m.a&&!keen)q=min(q,cs*2.);float k=smoothstep(r-.7,r+.7,q);if(keen){c+=s.rgb*k;n+=k;}else{c+=mix(c/n,s.rgb,k);n+=1.;}a+=2.39996;r+=e/r;}o=vec4(c/n,abs(m.a));}`,
      { t: { value: null }, px: { value: new THREE.Vector2() }, R: { value: 9 } },
    );
    this.mSoft = pm(
      `uniform sampler2D t;uniform vec2 px;void main(){vec4 m=texture(t,vUv),s=m;float n=1.;for(int i=0;i<8;i++){vec2 d=vec2(cos(float(i)*.785398),sin(float(i)*.785398))*1.35;vec4 q=texture(t,vUv+d*px);float w=smoothstep(.0,.25,min(q.a,m.a))*.9+.001;s+=q*w;n+=w;}o=s/n;}`,
      { t: { value: null }, px: { value: new THREE.Vector2() } },
    );
    this.P = {
      t: { value: null },
      b: { value: null },
      v: { value: null },
      k: { value: null },
      dp: { value: null },
      d: { value: null },
      lutA: { value: null },
      lutB: { value: null },
      lutK: { value: 0 },
      lens: this.lens,
      nf: this.nf,
      vpx: { value: new THREE.Vector2() },
      uTime: U.uTime,
      asp: { value: 1 },
      res: { value: new THREE.Vector2() },
      bloom: { value: 0.9 },
      streak: { value: 0.1 },
      expo: { value: 1 },
      warm: { value: C(1, 1, 1) },
      vig: { value: 0.5 },
      grain: { value: 0.05 },
      ca: { value: 0.0016 },
      req: U.uReq,
      hurt: { value: 0 },
      fade: { value: 0 },
      fadeC: { value: C(0, 0, 0) },
      flash: { value: 0 },
      slow: { value: 0 },
      shock: { value: V4(0.5, 0.5, 9, 0) },
      bars: { value: 0 },
      plate: { value: V4(0.5, 0.5, 0.3, 0) },
    };
    this.mFin = pm(
      `uniform sampler2D t,b,v,k,d;uniform sampler3D lutA,lutB;uniform float uTime,asp,bloom,streak,expo,vig,grain,ca,req,hurt,fade,flash,slow,bars,lutK;uniform vec2 res,vpx;uniform vec3 fadeC,warm;uniform vec4 shock,plate;${COC}${GL_CUBE}
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      vec3 tm(vec3 x){x*=expo;const float a=2.51,b1=.03,c=2.43,d=.59,e=.14;x*=.62;return clamp((x*(a*x+b1))/(x*(c*x+d)+e),0.,1.);}
      vec3 sc(vec2 u){vec3 c=texture(t,u).rgb;float q=c.r+c.g+c.b;return q>=0.&&q<1e6?c:vec3(0.);}
      /* lit air is worked out small; keep its edges on the edges of things */
      vec4 as[4];float ad[4],aw[4];
      void airs(vec2 u){vec2 p=u/vpx-.5,f=fract(p),b0=(floor(p)+.5)*vpx;for(int i=0;i<4;i++){vec2 k=vec2(i&1,i>>1),q=b0+k*vpx;as[i]=texture(v,q);ad[i]=dist(q);aw[i]=mix(1.-f.x,f.x,k.x)*mix(1.-f.y,f.y,k.y)+.02;}}
      /* the air in front of something z away. Where every sample lies far behind it, as beside a strand of hair, it gets its share of their air by distance */
      vec4 air(float z){vec4 s=vec4(0.);float w=0.;for(int i=0;i<4;i++){float e=aw[i]/(.02+abs(ad[i]-z)/z),g=min(z/ad[i],1.),o=1.-as[i].a;g*=g;float a=pow(max(as[i].a,1e-3),g);s+=vec4(as[i].rgb*(o>.002?(1.-a)/o:g),a)*e;w+=e;}return s/w;}
      void main(){vec2 u=vUv,q=u-.5;vec2 a=vec2(q.x*asp,q.y);
      if(shock.w>0.){vec2 d=(u-shock.xy)*vec2(asp,1.);float l=length(d),w=l-shock.z;float k=exp(-w*w*160.)*shock.w;u-=d/max(l,1e-3)*k*.06/vec2(asp,1.);}
      float e=dot(q,q);vec2 cd=q*(ca*(1.+slow*3.+hurt*5.))*(.3+e*4.);vec3 c=vec3(sc(u+cd).r,sc(u).g,sc(u-cd).b);float z=dist(u),z0=z,z1=z,zk=z,zn=1.,cv=clamp(texture(t,u).a,0.,1.);airs(u);vec2 q1=1./res;
      for(int i=0;i<4;i++){vec2 w=u+(vec2(i&1,i>>1)*2.-1.)*q1*.8;float d=dist(w);if(cv>.004||abs(d-z)<z*.2||texture(t,w).a<.004){z0=min(z0,d);z1=max(z1,d);zk+=d;zn+=1.;}} // where no figure is, none is guessed at
      if(cv>.004&&cv<.996){for(int i=0;i<8;i++){float an=float(i)*.785398;float d=dist(u+vec2(cos(an),sin(an))*q1*2.);z0=min(z0,d);z1=max(z1,d);}cv=pow(cv,.7);}
      // at an outline the thing in front covers part of the pixel, and has only its own share of the air before it
      vec4 f=z1<z0*1.25?air(z):cv>=.996?air(z>z0*1.25?z0:z):mix(air(z1),air(z0),cv>.004?cv:clamp((z1-zk/zn)/(z1-z0),0.,1.));c=c*f.a+f.rgb;
      if(lens.w>.001){ // beside anything sharp the sharp picture stays: it alone knows how much of the pixel is covered
        float k=abs(coc(cv>.004?z0:z));if(cv<=.004)k=min(k,mix(k,min(abs(coc(z0)),abs(coc(z1))),.85));c=mix(c,texture(d,u).rgb,smoothstep(.04,.26,k));}
      c+=texture(b,u).rgb*bloom+texture(k,u).rgb*streak*vec3(.62,.78,1.);
      vec3 raw=c;c*=expo*warm;{vec3 a=cube(lutA,c);c=lutK>0.?mix(a,cube(lutB,c),lutK):a;}float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.-.55*slow);
      c=mix(c,c*vec3(.80,.90,1.10)+vec3(0.,.012,.03),slow*.7);
      if(req>.001||plate.w>.001){ // the world as a copperplate engraving, in black, bone and blood; all of it, or for an instant a round plate where a blow fell
        vec2 p=gl_FragCoord.xy*(1080./max(res.y,res.x*.6));float n=vn(p*.018)*1.4+vn(p*.05)*.5,pk=req>.5?0.:step(.001,plate.w);float L=pow(clamp(dot(tm(raw*mix(2.6,.62,pk)),vec3(.34,.5,.16)),0.,1.),.46);
        L=mix(smoothstep(.02,.98,L*1.05),min(L*1.05,.42),pk);vec3 rc=pow(tm(raw),vec3(.4545));float redk=smoothstep(.14,.46,rc.r-max(rc.g,rc.b)*1.14)*smoothstep(.02,.2,rc.r);
        float f1=.5+.5*sin((p.y*1.0+p.x*.32+n*7.)*1.22),f2=.5+.5*sin((p.x*.9-p.y*.55+n*6.)*1.18),f3=.5+.5*sin((p.x*.35+p.y*1.1-n*5.)*2.3);
        float w=.16;float k=1.;k*=smoothstep(-w,w,f1-(1.-L*1.75));k*=mix(1.,smoothstep(-w,w,f2-(1.-L*2.9)),smoothstep(.60,.42,L));k*=mix(1.,smoothstep(-w,w,f3-(1.-L*5.)),smoothstep(.32,.16,L));k*=smoothstep(.02,.09,L);
        vec3 paper=vec3(.925,.885,.80)*(.90+.10*vn(p*.4)-.05*vn(p*.09));vec3 ink=vec3(.045,.03,.04);vec3 g=mix(ink,paper,clamp(k,0.,1.));g=mix(g,mix(vec3(.16,.0,.015),vec3(.86,.035,.06),clamp(L*1.7,0.,1.)*(.55+.45*k)),redk);
        float ra=length((u-plate.xy)*vec2(asp,1.))/plate.z+(vn(p*.03)-.5)*.34+(vn(vec2(atan(u.y-plate.y,(u.x-plate.x)*asp)*9.,3.))-.5)*.30;
        c=mix(c,g,max(req>.001?smoothstep(0.,1.,req*1.9-length(a-vec2(0.,-.05))*1.0+vn(p*.02)*.3-.15*(1.-req)):0.,plate.w*smoothstep(1.,.72,ra)));}
      float v0=length(a*vec2(.82,1.));c*=mix(vec3(1.),vec3(1.-vig*.92,1.-vig*.97,1.-vig),smoothstep(.26,1.08,v0)*(1.-req*.35));
      c=mix(c,c*vec3(1.,.25,.25)+vec3(.20,0.,.01)*smoothstep(.2,.8,v0),hurt*.75*smoothstep(.12,.75,v0));
      vec2 gp=gl_FragCoord.xy+floor(fract(uTime*7.)*24.)*vec2(17.3,9.1);float gr=h(gp)+h(gp+71.7)-1.;c+=gr*grain*(.35+1.5*sqrt(clamp(l,0.,1.))*(1.-l));c=mix(c,vec3(1.,.96,.90),flash);c=mix(c,fadeC,fade);
      if(bars>0.){float bw=bars*.085;c*=smoothstep(bw-.001,bw+.001,vUv.y)*smoothstep(bw-.001,bw+.001,1.-vUv.y);}
      o=vec4(c,1.);}`,
      this.P,
    );
    this.smooth = this.trial();
    this.cubes = new Map();
    this.look({});
    this.resize();
  }
  /** some graphics drivers lose the depth of a smoothed picture when it is handed on, and the air would then lie over everything like snow. Tried once, small; where it fails the picture goes without smoothing */
  trial() {
    const r = this.r,
      half = THREE.HalfFloatType,
      d = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType),
      a = new THREE.WebGLRenderTarget(4, 4, {
        type: half,
        samples: 4,
        depthBuffer: true,
        stencilBuffer: false,
        depthTexture: d,
        generateMipmaps: false,
      }),
      b = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, generateMipmaps: false }),
      px = new Uint8Array(4);
    const m = new THREE.ShaderMaterial({
        glslVersion: THREE.GLSL3,
        vertexShader: 'void main(){gl_Position=vec4(position.xy,-.5,1.);}',
        fragmentShader: 'precision highp float;out vec4 o;void main(){o=vec4(.5);}',
      }),
      s = this.pm('uniform sampler2D t,dp;void main(){o=vec4(texture(dp,vUv).r,texture(t,vUv).r,0.,1.);}', {
        t: { value: a.texture },
        dp: { value: d },
      });
    let ok = true;
    try {
      r.setRenderTarget(a);
      r.setClearColor(0, 1);
      r.clear(true, true, false);
      this.fsq.material = m;
      r.render(this.fsS, this.fsC);
      this.pass(s, b);
      r.readRenderTargetPixels(b, 1, 1, 1, 1, px);
      ok = Math.abs(px[0] - 64) < 6 && Math.abs(px[1] - 128) < 8;
      if (!ok) console.warn('no smoothing here', px[0], px[1]);
    } catch (e) {
      console.warn('trial', e);
    }
    r.setRenderTarget(null);
    a.dispose();
    d.dispose();
    b.dispose();
    m.dispose();
    s.dispose();
    return ok;
  }
  get tier() {
    return TIERS[this.q];
  }
  /** go over to a grade, at once or little by little (k from 0 to 1 is then the caller's to move) */
  look(o, to) {
    const k = JSON.stringify(o);
    let c = this.cubes.get(k);
    if (!c) {
      if (this.cubes.size > 7) {
        for (const [n, t] of this.cubes)
          if (t !== this.P.lutA.value && t !== this.P.lutB.value) {
            t.dispose();
            this.cubes.delete(n);
            break;
          }
      }
      c = cube(o);
      this.cubes.set(k, c);
    }
    if (to) this.P.lutB.value = c;
    else {
      this.P.lutA.value = this.P.lutB.value = c;
      this.P.lutK.value = 0;
    }
  }
  setQuality(q) {
    this.q = q;
    this.shSize = TIERS[q].sh;
    if (this.sh) {
      this.sh.dispose();
      this.sh = null;
    }
    this.resize(true);
  }
  resize(force) {
    const w = innerWidth,
      h = innerHeight,
      T = this.tier,
      dpr = Math.min(devicePixelRatio || 1, T.dpr);
    const s = Math.min(dpr * this.scale, Math.sqrt(T.px / (w * h)) * Math.min(1, this.scale));
    const W = Math.max(2, Math.round(w * s)),
      H = Math.max(2, Math.round(h * s));
    this.css = [w, h];
    if (!force && this.W === W && this.H === H) return;
    this.W = W;
    this.H = H;
    this.r.setPixelRatio(1);
    this.r.setSize(W, H, false);
    const half = THREE.HalfFloatType,
      rt = (a, b, o = {}) =>
        new THREE.WebGLRenderTarget(Math.max(2, Math.round(a)), Math.max(2, Math.round(b)), {
          type: half,
          depthBuffer: false,
          generateMipmaps: false,
          ...o,
        });
    this.main?.depthTexture?.dispose();
    this.main?.dispose();
    const dt = new THREE.DepthTexture(W, H, THREE.UnsignedIntType);
    this.main = rt(W, H, { format: THREE.RGBAFormat, samples: this.smooth ? T.msaa : 0, depthBuffer: true, stencilBuffer: false, depthTexture: dt });
    this.bl?.forEach(t => t.dispose());
    this.bl = [];
    let a = W,
      b = H;
    for (let i = 0; i < 6; i++) {
      a = Math.max(2, a >> 1);
      b = Math.max(2, b >> 1);
      this.bl.push(rt(a, b));
      if (Math.min(a, b) < 10) break;
    }
    this.st?.forEach(t => t.dispose());
    this.st = [0, 1].map(() => rt(W / 8, H / 16));
    this.lz?.forEach(t => t.dispose());
    this.lz = null;
    this.mirT?.dispose();
    this.mirT = null;
    const v = this.eco ? T.vol + 1 : T.vol;
    this.air.resize(W / v, H / v, rt);
    this.P.vpx.value.set(1 / this.air.W, 1 / this.air.H);
    this.rt = rt;
    this.cam.aspect = W / H;
    U.uPx.value = 1080 / Math.max(H, W * 0.6);
    this.P.asp.value = W / H;
    this.P.res.value.set(W, H);
    this.fov(this.baseFov || 50);
  }
  fov(v) {
    // keep a sensible horizontal view on a tall phone screen
    this.baseFov = v;
    const a = this.cam.aspect,
      hmin = THREE.MathUtils.lerp(38, 46, THREE.MathUtils.clamp((a - 0.45) / 0.5, 0, 1));
    let f = v;
    if (a < 1) f = Math.max(v, (2 * Math.atan(Math.tan((hmin * Math.PI) / 360) / a) * 180) / Math.PI);
    this.cam.fov = Math.min(f, 82);
    this.cam.updateProjectionMatrix();
  }
  pass(m, t) {
    this.fsq.material = m;
    this.r.setRenderTarget(t);
    this.r.render(this.fsS, this.fsC);
  }
  shadowPass(center) {
    if (!this.sh) {
      const d = new THREE.DepthTexture(this.shSize, this.shSize, THREE.UnsignedIntType);
      d.compareFunction = THREE.LessEqualCompare;
      d.minFilter = d.magFilter = THREE.LinearFilter;
      this.sh = new THREE.WebGLRenderTarget(this.shSize, this.shSize, { depthTexture: d, depthBuffer: true, stencilBuffer: false });
      U.uSh.value = d;
      U.uShP.value.x = 1 / this.shSize;
    }
    const c = this.shCam,
      S = U.uSun.value,
      R = 15;
    const tx = (R * 2) / this.shSize; // snap to texels so edges do not crawl
    c.position.copy(center).addScaledVector(S, 45);
    c.up.set(0, 0, 1);
    if (Math.abs(S.z) > 0.95) c.up.set(0, 1, 0);
    c.lookAt(center);
    c.updateMatrixWorld();
    const X = new V3().setFromMatrixColumn(c.matrixWorld, 0),
      Y = new V3().setFromMatrixColumn(c.matrixWorld, 1);
    const w = new V3(c.position.x, c.position.y, c.position.z);
    const px = Math.round(w.dot(X) / tx) * tx - w.dot(X),
      py = Math.round(w.dot(Y) / tx) * tx - w.dot(Y);
    c.position.addScaledVector(X, px).addScaledVector(Y, py);
    c.updateMatrixWorld();
    c.updateProjectionMatrix();
    U.uShM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse);
    const keep = [],
      figs = (this.figs = []);
    this.scene.traverse(o => {
      if (o.isMesh || o.isInstancedMesh) {
        const sm = o.userData.sm;
        keep.push([o, o.material, o.visible, o.geometry]);
        if (o.visible && o.geometry.userData.sg) figs.push(o);
        if (sm && o.visible) {
          o.material = sm;
          if (o.geometry.userData.sg) o.geometry = o.geometry.userData.sg;
        } else o.visible = false;
      }
    });
    this.r.setRenderTarget(this.sh);
    this.r.clear(true, true, false);
    U.uSh.value = null;
    this.r.render(this.scene, c);
    U.uSh.value = this.sh.depthTexture;
    for (const [o, m, v, g] of keep) {
      o.material = m;
      o.visible = v;
      o.geometry = g;
    }
  }
  /** the world seen from under the floor: what a wet stone, a waxed board or still water gives back */
  mirrorPass() {
    const k = this.eco > 1 ? 0 : this.tier.mir;
    if (!k || this.mirK < 0.01 || U.uReq.value > 0.98) {
      U.uMirP.value.y = 0;
      return;
    }
    if (this.eco && this.mirT && this.n % 2) {
      U.uMirP.value.y = this.mirK;
      return;
    }
    if (!this.mirT) {
      const f = Math.sqrt(k * k * (this.eco ? 0.5 : 1));
      this.mirT = this.rt(this.W * f, this.H * f, {
        depthBuffer: true,
        generateMipmaps: true,
        minFilter: THREE.LinearMipmapLinearFilter,
        magFilter: THREE.LinearFilter,
      });
      this.mirT.texture.anisotropy = 1;
    }
    const y = this.mirY,
      c = this.cam,
      m = this.mcam,
      e = c.matrixWorld.elements,
      M = m.matrixWorld.elements;
    c.updateMatrixWorld();
    // the same lens, below the floor, upside down; its own x turned about so that it is still a right-handed camera
    M[0] = -e[0];
    M[1] = e[1];
    M[2] = -e[2];
    M[3] = 0;
    M[4] = e[4];
    M[5] = -e[5];
    M[6] = e[6];
    M[7] = 0;
    M[8] = e[8];
    M[9] = -e[9];
    M[10] = e[10];
    M[11] = 0;
    M[12] = e[12];
    M[13] = 2 * y - e[13];
    M[14] = e[14];
    M[15] = 1;
    m.matrix.copy(m.matrixWorld);
    m.matrixWorldAutoUpdate = false;
    m.matrixWorldInverse.copy(m.matrixWorld).invert();
    m.projectionMatrix.copy(c.projectionMatrix);
    {
      // the near face of its view lies in the floor, so that nothing below it gets in
      const p = new THREE.Plane(new V3(0, 1, 0), -(y - 0.012)).applyMatrix4(m.matrixWorldInverse),
        P = m.projectionMatrix.elements,
        n = p.normal,
        q = V4((Math.sign(n.x) + P[8]) / P[0], (Math.sign(n.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]),
        s = 2 / (n.x * q.x + n.y * q.y + n.z * q.z + p.constant * q.w);
      P[2] = n.x * s;
      P[6] = n.y * s;
      P[10] = n.z * s + 1;
      P[14] = p.constant * s;
    }
    m.projectionMatrixInverse.copy(m.projectionMatrix).invert();
    U.uMirM.value.multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse);
    U.uMirP.value.x = y;
    U.uMirP.value.y = 0;
    U.uMirT.value = BLANK.flat;
    U.uLow.value = 1;
    const full = this.q < 2 ? this.figs.map(o => [o, o.geometry]) : [];
    for (const [o, g] of full) o.geometry = g.userData.sg; // on a phone the figures in the floor do without their finest parts
    this.r.setRenderTarget(this.mirT);
    this.r.setClearColor(0, 1);
    this.r.clear(true, true, false);
    this.r.render(this.scene, m);
    for (const [o, g] of full) o.geometry = g;
    U.uLow.value = 0;
    U.uMirT.value = this.mirT.texture;
    U.uMirP.value.y = this.mirK;
    U.uMirP.value.z = Math.log2(Math.max(8, this.mirT.width)) - 2.2;
  }
  /** move the mirror to the floor she stands on: it dims, changes height unseen, and comes back */
  floor(y, dt) {
    if (y === null) {
      this.mirK = Math.max(0, this.mirK - dt * 4);
      return;
    }
    if (Math.abs(y - this.mirY) < 0.02) this.mirK = Math.min(1, this.mirK + dt * 2.6);
    else {
      this.mirK = Math.max(0, this.mirK - dt * 7);
      if (this.mirK <= 0) this.mirY = y;
    }
  }
  render(center, shadows = true) {
    const P = this.P,
      r = this.r,
      bl = this.bl;
    this.n++;
    r.info.reset();
    if (shadows) this.shadowPass(center);
    this.cam.updateMatrixWorld();
    this.mirrorPass();
    r.setRenderTarget(this.main);
    r.setClearColor(0x000000, 0);
    r.clear(true, true, false);
    r.render(this.scene, this.cam);
    const T = this.main.texture,
      D = this.main.depthTexture,
      V = this.air.pass(D);
    this.nf.value.set(this.cam.near, this.cam.far);
    const dn = this.mDown.uniforms;
    dn.v.value = V;
    dn.first.value = 1;
    let src = this.main;
    for (const t of bl) {
      dn.t.value = src.texture;
      dn.px.value.set(1 / src.width, 1 / src.height);
      this.pass(this.mDown, t);
      src = t;
      dn.first.value = 0;
    }
    if (P.streak.value > 0) {
      const s = this.mStr.uniforms,
        b = bl[Math.min(2, bl.length - 1)];
      s.t.value = b.texture;
      s.px.value.set(1 / b.width, 0);
      s.s.value = 1.6;
      this.pass(this.mStr, this.st[0]);
      s.t.value = this.st[0].texture;
      s.px.value.set(1 / this.st[0].width, 0);
      s.s.value = 5.5;
      this.pass(this.mStr, this.st[1]);
    }
    const up = this.mUp.uniforms;
    for (let i = bl.length - 1; i > 0; i--) {
      const t = bl[i];
      up.t.value = t.texture;
      up.px.value.set(1 / t.width, 1 / t.height);
      const w = i === bl.length - 1 ? 0.8 : 0.86;
      up.k.value.set(w, w * (i < 3 ? 0.93 : 1), w * (i < 3 ? 0.88 : 1.03));
      this.pass(this.mUp, bl[i - 1]);
    } // the nearest glow runs a little red, as in film; the widest a little blue
    P.d.value = BLANK.flat;
    if (this.lens.value.w > 0.001 && this.tier.lens) {
      if (!this.lz) this.lz = [0, 1].map(() => this.rt(this.W / 2, this.H / 2));
      const p = this.mPre.uniforms,
        l = this.mLens.uniforms,
        [a, b] = this.lz;
      p.t.value = T;
      p.v.value = V;
      p.dp.value = D;
      p.px.value.set(1 / this.W, 1 / this.H);
      this.pass(this.mPre, a);
      l.t.value = a.texture;
      l.px.value.set(1 / a.width, 1 / a.height);
      l.R.value = Math.max(5, this.H * 0.0085);
      this.pass(this.mLens, b);
      this.mSoft.uniforms.t.value = b.texture;
      this.mSoft.uniforms.px.value.set(1 / b.width, 1 / b.height);
      this.pass(this.mSoft, a);
      P.d.value = a.texture;
    } else if (this.lens.value.w > 0.001) this.lens.value.w = 0;
    P.t.value = T;
    P.v.value = V;
    P.dp.value = D;
    P.b.value = bl[0].texture;
    P.k.value = this.st[1].texture;
    this.pass(this.mFin, null);
    this.draws = r.info.render.calls;
    this.tris = r.info.render.triangles;
  }
}
