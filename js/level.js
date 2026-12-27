// A movement's world: masonry with its lamplight worked out beforehand, sky, candle flames, falling petals, and the ground you walk on.
import { THREE, U, GL_COMMON, FAR, material, unpack, loadImg, MAXP } from './gfx.js';
import { v, clamp, lerp, rnd, TAU, smooth } from './mathx.js';
const PREC = 'precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DShadow;\n',
  RAWV = PREC + 'uniform mat4 projectionMatrix,viewMatrix,modelMatrix;uniform vec3 cameraPosition;\n',
  RAWF = PREC + 'uniform mat4 viewMatrix;uniform vec3 cameraPosition;\n';
export const S_LIGHTS = 4;
U.uSL = { value: Array.from({ length: S_LIGHTS }, () => new THREE.Vector4(0, -999, 0, 1)) };
U.uSC = { value: Array.from({ length: S_LIGHTS }, () => new THREE.Vector3()) };
// ---------------------------------------------------------------- what each surface is
const LAYERS = 24,
  STONE = 0,
  WOOD = 1,
  METAL = 2,
  CLOTH = 3;
/** g: which grain lies over it close to, how many times to a tile, how strong. d: how deep its relief goes, in metres. clear: varnish. pore: how much it darkens and moulds when damp. nap: the bloom of cloth seen edge on. thin: how much light comes through from behind */
export const MADE = {
  wall: { g: [STONE, 6, 0.5], d: 0.034, pore: 1 },
  cobble: { g: [STONE, 7, 0.26], d: 0.034, pore: 0.9 },
  flag: { g: [STONE, 7, 0.46], d: 0.02, pore: 0.9 },
  marble: { g: [STONE, 5, 0.2], pore: 0.45 },
  rock: { g: [STONE, 5, 0.6], pore: 0.8 },
  slate: { g: [STONE, 6, 0.5], pore: 0.8 },
  tracery: { g: [STONE, 6, 0.4], pore: 0.7 },
  iron: { g: [METAL, 5, 0.45] },
  fence: { g: [METAL, 5, 0.4] },
  brass: { g: [METAL, 5, 0.4] },
  pewter: { g: [METAL, 5, 0.35] },
  bark: { g: [WOOD, 5, 0.7], d: 0.016, pore: 0.7 },
  petal: { g: [CLOTH, 5, 0.22], nap: 0.5, thin: 0.7 },
  leaf: { g: [CLOTH, 4, 0.2], thin: 0.5 },
  grass: { thin: 0.6 },
  parquet: { g: [WOOD, 6, 0.26], clear: 0.75 },
  panel: { g: [WOOD, 6, 0.28], clear: 0.4 },
  check: { g: [STONE, 4, 0.05], clear: 0.65 },
  paper: { g: [CLOTH, 6, 0.32] },
  paperg: { g: [CLOTH, 6, 0.32] },
  velvet: { g: [CLOTH, 7, 0.5], nap: 1.3 },
  rug: { g: [CLOTH, 7, 0.6], nap: 0.5 },
  silk: { nap: 0.5, thin: 0.5 },
  veil: { nap: 0.3, thin: 0.4 },
  books: { g: [CLOTH, 5, 0.3] },
  sheet: { thin: 0.35 },
  porcelain: { clear: 0.9 },
  clock: { clear: 0.25 },
  wax: { thin: 0.3 },
  glass: {},
  rosewin: {},
  ivory: { clear: 0.5 },
};
const worldU = {
  uCut: { value: 0 },
  uPulse: { value: 0 },
  uFine: { value: null },
  uML: { value: Array.from({ length: LAYERS }, () => new THREE.Vector4(-1, 1, 0, 0)) },
  uMK: { value: Array.from({ length: LAYERS }, () => new THREE.Vector4(0, 0, 0, 0)) },
  uDeep: { value: 1 },
  uMoss: { value: 0 },
  uEmit: { value: 1 },
  uWind: { value: new THREE.Vector4(1, 0, 0, 0) },
};
export { worldU };
export const CUTS = ['fence', 'tracery', 'grass', 'veil', 'silk', 'rosewin', 'clock'];
/** tell the shaders what this place is made of */
export function made(layers) {
  let cut = 0;
  layers.forEach((n, i) => {
    const m = MADE[n] || {},
      g = m.g || [-1, 1, 0];
    worldU.uML.value[i].set(g[0], g[1], g[2], m.d || 0);
    worldU.uMK.value[i].set(m.clear || 0, m.pore || 0, m.nap || 0, m.thin || 0);
    if (CUTS.includes(n)) cut |= 1 << i;
  });
  worldU.uCut.value = cut;
}
/** the four grains, shared by every place */
export async function grains(src) {
  const im = await loadImg(src),
    W = im.width / 4,
    c = document.createElement('canvas');
  c.width = c.height = W;
  const x = c.getContext('2d', { willReadFrequently: true }),
    d = new Uint8Array(W * W * 16);
  for (let r = 0; r < 4; r++)
    for (let k = 0; k < 4; k++) {
      x.drawImage(im, k * W, r * W, W, W, 0, 0, W, W);
      const s = x.getImageData(0, 0, W, W).data;
      for (let i = 0, o = r * W * W * 4 + k; i < s.length; i += 4, o += 4) d[o] = s[i];
    }
  const t = new THREE.DataArrayTexture(d, W, W, 4);
  t.format = THREE.RGBAFormat;
  t.type = THREE.UnsignedByteType;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 2;
  t.needsUpdate = true;
  worldU.uFine.value = t;
}
// ---------------------------------------------------------------- the shader
const WVS = /* glsl */ `
uniform vec3 uLo,uSpan,uHero; uniform vec4 uWind; uniform float uTime;
#ifdef INST
in vec4 position,skin,iA,iQ,iL,iD,iT; in vec3 normal; in vec2 uv; uniform float uReach;uniform vec4 uGrow,uTurn;
#else
in vec4 position,normal,lt,tn,dl; in vec2 uv;
#endif
out vec3 vWp,vN,vTint,vL; out vec2 vUv; out vec4 vD; out float vAo,vGlow,vSky; flat out int vLay;
vec3 unfold(vec2 e){vec3 d=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);if(d.y<0.)d.xz=(1.-abs(d.zx))*vec2(d.x>=0.?1.:-1.,d.z>=0.?1.:-1.);return normalize(d);}
vec3 turn(vec4 q,vec3 p){return p+2.*cross(q.xyz,cross(q.xyz,p)+q.w*p);}
void main(){
#ifdef INST
 vec3 r0=iA.xyz,q=position.xyz,m=normal;float far=length(r0-cameraPosition),s=iA.w*smoothstep(uReach,uReach*.72,far)*smoothstep(uTurn.z*.45,uTurn.z,far),one=fract(r0.x*3.17+r0.z*1.73);
 if(uTurn.x!=0.){float a=uTime*uTurn.x*(one<.5?-1.:1.)*(.5+one),c=cos(a),d=sin(a);q.xz=vec2(c*q.x+d*q.z,c*q.z-d*q.x);m.xz=vec2(c*m.x+d*m.z,c*m.z-d*m.x);}
 if(uTurn.y>0.){float f=.18+.80*pow(abs(sin(uTime*(.35+one*.5)+one*30.)),3.);q.y+=abs(q.x)*f*uTurn.y;q.x*=1.-.32*f;}
 vec4 Q=normalize(iQ);vec3 p=turn(Q,q*s)+r0;vN=turn(Q,m);
 float b=position.w;if(b>0.){float t=uTime;vec2 g=vec2(sin(t*1.15+r0.x*.55+r0.z*.35),cos(t*.93+r0.z*.6))*.5+vec2(sin(t*2.7+r0.x*2.1),cos(t*3.3+r0.z*1.9))*.22;p.xz+=(uWind.xz*.55+g)*b*s*uGrow.x;
  vec2 a=p.xz-uHero.xz;float d=length(a);if(abs(p.y-uHero.y)<1.6)p.xz+=a/max(d,.05)*smoothstep(.85,.15,d)*.42*b*uGrow.y;p.y-=smoothstep(.85,.1,d)*.12*b*uGrow.y;}
 if(uGrow.z>0.){float t=uTime*uGrow.w+iQ.w*9.+r0.x*3.;p+=vec3(sin(t),sin(t*1.31+1.)*.6,cos(t*.83))*uGrow.z*iA.w;}
 vLay=int(skin.x+.5);vL=pow(iL.rgb,vec3(2.2))*8.;vAo=iL.a*skin.y;vTint=mix(vec3(1.),iT.rgb*iT.rgb*1.6,skin.w)*mix(.5,1.,skin.y);vGlow=iT.a*iT.a*6.*skin.z;vD=vec4(unfold(iD.xy/127.),iD.z/127.);vSky=iD.w/127.;vWp=p;vUv=uv;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
#else
 vec3 p=uLo+position.xyz*uSpan;float s=position.w;if(s>0.){float t=uTime;p.x+=s*(sin(t*1.3+p.z*.7+p.x)*.7+sin(t*3.1+p.x*2.)*.25);p.z+=s*cos(t*1.1+p.x*.6)*.5;}
 vWp=p;vN=normal.xyz/127.;vLay=int(normal.w+.5);vUv=uv;vL=pow(lt.rgb,vec3(2.2))*8.;vAo=lt.a;vTint=tn.rgb*tn.rgb*1.6;vGlow=tn.a*tn.a*6.;vD=vec4(unfold(dl.xy/127.),dl.z/127.);
 vSky=dl.w/127.;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
#endif
}`;
/** x of the second stack: under a half, shade; over, metal and its shade */
const WFS = /* glsl */ `
uniform sampler2DArray uFine; uniform int uCut; uniform vec4 uML[${LAYERS}],uMK[${LAYERS}]; uniform float uPulse,uDeep,uMoss,uEmit; in vec3 vWp,vN,vTint,vL; in vec2 vUv; in vec4 vD; in float vAo,vGlow,vSky; flat in int vLay; out vec4 outC;
void main(){
#ifdef NEAR
 {vec3 a=uHero+vec3(0.,1.,0.)-cameraPosition,b=vWp-cameraPosition;float L=length(a),t=dot(b,a)/(L*L);float r=length(b-a*t);float nd=length(b);float k=t<.90?smoothstep(1.15,.55,r/(.55+t*.75)):0.;k=max(k,smoothstep(2.4,.9,nd));k*=smoothstep(.10,.35,vWp.y-uHero.y+.12*step(vN.y,.8)*8.);ivec2 pb=ivec2(gl_FragCoord.xy)&3;const float M[16]=float[16](.03,.53,.16,.66,.78,.28,.91,.41,.22,.72,.09,.59,.97,.47,.84,.34);if(k>.02&&k*.96>M[pb.y*4+pb.x])discard;}
#endif
 vec3 n0=normalize(vN),V=cameraPosition-vWp;float D=length(V);V/=D;
#ifdef TWO
 if(!gl_FrontFacing)n0=-n0;
#endif
 float lay=float(vLay);vec4 ml=uML[vLay],mk=uMK[vLay];vec2 uv=vUv,gx=dFdx(uv),gy=dFdy(uv);bool full=uLow<.5;
 vec3 T,B;{vec3 dx=dFdx(vWp),dy=dFdy(vWp),a=cross(dy,n0),b=cross(n0,dx);T=a*gx.x+b*gy.x;B=a*gx.y+b*gy.y;
#ifndef FAR
  if(ml.w>0.&&uDeep>0.&&full&&D<11.){ // look down into the relief: walk along the line of sight until it goes under
   float det=dot(dx,a),q=ml.w*smoothstep(11.,6.,D);vec3 W=n0*dot(V,n0)-V;vec2 st=vec2(dot(T,W),dot(B,W))/(det*max(dot(V,n0),.24))*q/8.;if(!(dot(st,st)<.004))st=vec2(0.);/* a face seen edge on has no depth to look into */float d=0.,h1=1.-textureGrad(uTexC,vec3(uv,lay),gx,gy).a,h0=h1;for(int i=0;i<8;i++){if(d>=h1)break;h0=h1;uv+=st;d+=.125;h1=1.-textureGrad(uTexC,vec3(uv,lay),gx,gy).a;}
   float o=h1-d,p=h0-d+.125;uv-=st*clamp(o/(o-p+1e-5),0.,1.);}
#endif
 }
#ifdef FAR
 gx*=9.;gy*=9.; // from far off a wall is one colour
#endif
 vec4 t=textureGrad(uTexC,vec3(uv,lay),gx,gy),m=textureGrad(uTexN,vec3(uv,lay),gx,gy);float rough=m.b,h=t.a,met=smoothstep(.46,.54,m.a),oc=clamp(m.a>.5?(m.a-.55)/.45:m.a/.45,0.,1.);vec2 sl=m.rg*2.-1.;
#ifdef CUT
 if(((uCut>>vLay)&1)==1){if(m.b<.42)discard;rough=.55;}
#endif
#ifndef FAR
 if(ml.x>=0.&&full&&D<13.){float k=ml.z*smoothstep(13.,5.,D);vec4 f=textureGrad(uFine,vec3(uv*ml.y,ml.x),gx*ml.y,gy*ml.y);sl+=(f.rg*2.-1.)*k;rough=clamp(rough+(f.b-.5)*k*1.1,.03,1.);t.rgb*=1.+(f.a-.5)*k*1.25;}
#endif
 vec3 alb=t.rgb*vTint,n=bend(n0,T,B,sl);float up=smoothstep(.84,.97,n0.y),clear=mk.x*(1.-met),sky=clamp(vSky,0.,1.);
#ifndef FAR
 if(mk.y>.3){vec4 z=texture(uNz,(vWp.xz+vWp.y*vec2(.37,.61))*.069);float a=z.r,b=z.g,c=z.b;alb*=.80+.34*a+.10*b; // weather, over many stones at once
  if(uMoss>0.){float ms=smoothstep(.50,.74,a*.42+b*.34+c*.22+max(0.,n0.y)*.12-h*.17-max(0.,.35-n0.y)*.10)*uMoss*mk.y*(1.-up*.72);if(ms>.01){alb=mix(alb,mix(vec3(.022,.034,.014),vec3(.085,.118,.040),c*.7+.3*h)*vTint,ms);rough=mix(rough,.96,ms);n=normalize(mix(n,n0,ms*.4));}}}
#endif
 Surf s=surf(alb,n,rough,met,clamp(vAo,0.,1.)*mix(1.,oc,.9));float pud=0.;
#ifdef FAR
 s.rough=1.;s.metal=0.;s.n=n0;
#endif
#ifndef FAR
 if(uWet>0.&&mk.y>.3){float w=uWet*mk.y*mix(.30,1.,up);if(up>.01){vec4 z=texture(uNz,vWp.xz*.0338+.37);float lv=(z.r*.58+z.a*.30+z.g*.12-.44)*2.5;pud=smoothstep(.0,.14,lv-h*.66)*up*uWet;w=max(w,smoothstep(-.5,.2,lv-h*.4)*uWet*up);} // water lies in the joints first, then over the lower stones
  s.alb*=mix(1.,.46,w*mk.y)*(1.-.30*pud);s.rough=mix(rough,rough*.52+.06,w);s.rough=mix(s.rough,.035,pud);vec3 rp=vec3(sin(vWp.x*7.+uTime*1.5+sin(vWp.z*5.))*.007,0.,cos(vWp.z*8.+uTime*1.2+sin(vWp.x*6.))*.007);s.n=normalize(mix(s.n,n0+rp,pud));s.clear=max(clear,w*.35*(1.-pud));s.metal*=1.-pud;}else s.clear=clear;
#endif
 s.baked=max(vL,vec3(0.))*(.965+.035*sin(uTime*9.+vWp.x*3.+vWp.z));s.from=normalize(vD.xyz);s.keen=vD.w;s.sky=sky;s.sheen=mk.z;
#if defined(INST)||defined(CUT)
 s.wrap=mk.w*.45;
#endif
 float still=0.;if(uMirP.y>.01&&up>.2&&full){still=uMirP.y*smoothstep(.20,.05,abs(vWp.y-uMirP.x))*up;if(still>.01){float ro=mix(s.rough,.13,s.clear*.8);s.pool=mirrored(vWp,mix(n0,s.n,mix(.55,1.,pud)*(1.-.75*mk.x)),ro);s.still=still;}}
 float sh;vec3 c=lightit(s,vWp,n0,sh);
#if defined(INST)||defined(CUT)
 if(mk.w>0.){float k=mk.w*(1.-met);c+=alb*k*(uSunC*sh*(pow(max(0.,dot(-V,uSun)),3.)*1.3+max(0.,-dot(n,uSun))*.55)+vL*.22);} // light coming through leaf and petal
#endif
 c+=t.rgb*vTint*vGlow*uEmit*(1.+.25*uPulse)*(1.-uReq*.3);
#ifdef FAR
 c*=.8;
#endif
 outC=vec4(fogit(c,vWp),0.);}`;
const SFS =
  'uniform sampler2DArray uTexN;uniform int uCut;in vec3 vWp,vN,vTint,vL;in vec2 vUv;in vec4 vD;in float vAo,vGlow,vSky;flat in int vLay;out vec4 o;void main(){if(((uCut>>vLay)&1)==1&&texture(uTexN,vec3(vUv,float(vLay))).b<.42)discard;o=vec4(1.);}';
export function worldMat(u, def, side) {
  const m = new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3,
    vertexShader: def + RAWV + WVS,
    fragmentShader: def + RAWF + GL_COMMON + WFS,
    side,
  });
  m.uniforms = { ...U, ...worldU, ...u };
  return m;
}
export function worldShadow(u, def = '') {
  const m = new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3,
    vertexShader: def + RAWV + WVS,
    fragmentShader: RAWF + SFS,
    side: THREE.DoubleSide,
  });
  m.uniforms = { ...U, ...worldU, ...u };
  return m;
}
export function buildChunks(meta, data, parent, o = {}) {
  const a = unpack(meta, data),
    out = [];
  for (const c of meta.chunks) {
    const g = new THREE.BufferGeometry(),
      at = (n, x, k, norm) => g.setAttribute(n, new THREE.BufferAttribute(x, k, norm));
    at('position', a[c.k + 'p'], 4, true);
    at('normal', a[c.k + 'n'], 4, false);
    const uf = new THREE.Float16BufferAttribute(a[c.k + 'u'], 2);
    uf.array = a[c.k + 'u'];
    g.setAttribute('uv', uf);
    at('lt', a[c.k + 'l'], 4, true);
    at('dl', a[c.k + 'd'], 4, false);
    at('tn', a[c.k + 't'], 4, true);
    g.setIndex(new THREE.BufferAttribute(a[c.k + 'i'], 1));
    const lo = new THREE.Vector3(...c.lo),
      hi = new THREE.Vector3(...c.hi),
      u = { uLo: { value: lo }, uSpan: { value: hi.clone().sub(lo) } };
    g.boundingSphere = new THREE.Sphere(lo.clone().add(hi).multiplyScalar(0.5), hi.distanceTo(lo) / 2);
    g.boundingBox = new THREE.Box3(lo, hi);
    const cut = c.cut ? '#define CUT\n#define TWO\n' : '',
      side = c.cut ? THREE.DoubleSide : THREE.FrontSide,
      m = new THREE.Mesh(g, worldMat(u, cut + (c.far ? '#define FAR\n' : ''), side));
    if (!c.far && !o.noshadow) m.userData.sm = worldShadow(u);
    if (!c.far) {
      m.userData.far = m.material;
      m.userData.near = worldMat(u, '#define NEAR\n' + cut, side);
    }
    m.matrixAutoUpdate = false;
    m.renderOrder = c.cut ? 1 : 0;
    m.userData.chunk = c;
    parent.add(m);
    out.push(m);
  }
  return out;
}
// ---------------------------------------------------------------- sky
const SKY_VS = `out vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`;
const V3u = (...a) => ({ value: new THREE.Vector3(...a) });
const SKIES = {
  // under the house: no sky at all, only the dial of something very large, turning
  void: [
    `in vec3 d;uniform vec3 uTop,uMid,uHor,uAx;
   float dial(vec2 q,float r,float w){return smoothstep(w,0.,abs(length(q)-r));}
   float ticks(vec2 q,float n,float r0,float r1,float w){float r=length(q),a=atan(q.x,q.y)/6.2832*n;float f=abs(fract(a+.5)-.5)/n*6.2832*r;return smoothstep(w,w*.3,f)*step(r0,r)*step(r,r1);}
   vec2 rot(vec2 q,float a){float s=sin(a),c=cos(a);return vec2(c*q.x-s*q.y,s*q.x+c*q.y);}
   void main(){vec3 v=normalize(d);float y=v.y;vec3 c=mix(uHor,uMid,smoothstep(-.35,.22,y));c=mix(c,uTop,smoothstep(.15,.9,y));
    vec2 cp=v.xz/(abs(y)+.35);float n=fbm(cp*1.3+vec2(uTime*.012,-uTime*.007)),n2=fbm(cp*3.1+n*2.4);c+=vec3(.030,.0085,.012)*smoothstep(.40,.85,n*.7+n2*.4);c*=.55+.75*n2;
    vec3 M=normalize(uAx);float a=dot(v,M);if(a>0.){vec3 X=normalize(cross(vec3(0,1,0),M)),Y=cross(M,X);vec2 q=vec2(dot(v,X),dot(v,Y))/a;float r=length(q),t=uTime;float l=0.;
     l+=dial(q,.62,.010)+dial(q,.59,.004)*.7+dial(q,.44,.004)*.8+dial(q,.26,.006);l+=ticks(rot(q,t*.010),60.,.555,.585,.0035)*.8+ticks(rot(q,t*.010),12.,.46,.555,.0085);l+=ticks(rot(q,-t*.021),24.,.27,.31,.004)*.8;
     vec2 h1=rot(q,-t*.05),h2=rot(q,-t*.6*.05-1.9);l+=smoothstep(.010,.003,abs(h1.x))*step(0.,h1.y)*step(h1.y,.53)*1.2+smoothstep(.016,.006,abs(h2.x)*(1.+h2.y))*step(0.,h2.y)*step(h2.y,.36)*1.2;
     float br=.35+.65*fbm(q*4.+3.);float halo=exp(-r*r*4.5);c+=vec3(.36,.17,.09)*halo*halo*.26;c+=vec3(1.,.64,.31)*l*br*.46*smoothstep(1.4,.2,r);c+=vec3(1.,.70,.38)*exp(-r*r*140.)*1.6;}
    float s=step(.9984,h12(floor(v.xy*190.+v.z*110.)));c+=s*vec3(1.,.66,.36)*(.35+.45*sin(uTime*1.6+v.x*700.))*smoothstep(-.4,.1,y);outC=vec4(mix(c,uFogC*1.2,smoothstep(.0,-.45,y)*.7),1.);}`,
    { uTop: V3u(0.003, 0.0022, 0.006), uMid: V3u(0.0095, 0.0044, 0.009), uHor: V3u(0.015, 0.0068, 0.0105), uAx: V3u(0.1, 0.34, 1) },
  ],
  // under the lake: a moon seen from below the surface
  deep: [
    `in vec3 d;uniform vec3 uTop,uMid,uHor,uMoon,uDawn;
   float ca(vec2 p,float t){float s=0.;for(int i=0;i<3;i++){p+=vec2(sin(p.y*1.7+t),cos(p.x*1.5-t*.8))*.55;s+=1./(1.+abs(sin(p.x+t*.3)*cos(p.y))*9.);p*=1.35;}return s*.33;}
   void main(){vec3 v=normalize(d);float dn=step(v.y,0.);v.y=abs(v.y);float y=v.y;vec3 c=mix(uHor,uMid,smoothstep(-.08,.30,y));c=mix(c,uTop,smoothstep(.25,.95,y));vec3 M=normalize(uMoon);
    vec2 cp=v.xz/(max(y,.02)+.10);float k=ca(cp*1.6,uTime*.35);float w=ca(cp*.7+4.,uTime*.22);
    vec3 X=normalize(cross(vec3(0,1,0),M)),Y=cross(M,X);float a=dot(v,M);vec2 q=vec2(dot(v,X),dot(v,Y))/.16;q+=vec2(sin(q.y*5.+uTime*.7)*.10+sin(q.y*11.-uTime*1.1)*.05,cos(q.x*4.+uTime*.5)*.08);float r=length(q);
    float m=a>0.?smoothstep(1.15,.55,r):0.;c+=vec3(.62,.92,.86)*m*(.55+.9*k)*1.15;c+=vec3(.12,.36,.40)*pow(max(0.,a),18.)*.42;c+=vec3(.022,.075,.092)*pow(max(0.,a),4.)*.42;
    c+=vec3(.07,.20,.23)*pow(k,2.4)*smoothstep(.05,.6,y)*.34;c+=vec3(.012,.040,.050)*w*smoothstep(-.05,.35,y)*.34;
    float an=atan(dot(v,X),dot(v,Y));float ry=pow(vn(vec2(an*5.,uTime*.10))*.6+vn(vec2(an*13.,uTime*.17))*.4,3.);c+=vec3(.16,.38,.40)*ry*smoothstep(.98,.55,a)*smoothstep(-.1,.75,a)*.42;c=mix(c,c.g*vec3(1.5,1.0,.55)+mix(vec3(.62,.36,.17),vec3(.20,.17,.19),smoothstep(-.05,.60,y))*uDawn.y,uDawn.x);outC=vec4(mix(mix(c,uFogC,smoothstep(.10,-.12,y)),uFogC*.6,dn*.35),1.);}`,
    {
      uTop: V3u(0.0012, 0.005, 0.0085),
      uMid: V3u(0.0026, 0.0105, 0.0155),
      uHor: V3u(0.005, 0.0175, 0.0235),
      uMoon: V3u(0, 0.46, 1),
      uDawn: V3u(0, 0.8, 0),
    },
  ],
};
export function skyDome(kind) {
  if (SKIES[kind]) {
    const [fs, u0] = SKIES[kind],
      u = Object.fromEntries(Object.entries(u0).map(([k, x]) => [k, { value: x.value.clone() }])),
      s = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), material(SKY_VS, fs, u, { side: THREE.BackSide, depthWrite: false }));
    s.frustumCulled = false;
    s.renderOrder = -10;
    return s;
  }
  const m = material(
    `out vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`,
    `
  in vec3 d;uniform vec3 uTop,uMid,uHor,uMoon;uniform float uMoonR,uStars;uniform vec2 uCl;
  void main(){vec3 v=normalize(d);float y=v.y;vec3 c=mix(uHor,uMid,smoothstep(-.06,.28,y));c=mix(c,uTop,smoothstep(.2,.85,y));
   vec3 M=normalize(uMoon);float a=dot(v,M);vec3 X=normalize(cross(vec3(0,1,0),M)),Y=cross(M,X);vec2 q=vec2(dot(v,X),dot(v,Y))/uMoonR;float r=length(q);
   vec2 cp=v.xz/(abs(y)+.16);float n=fbm(cp*1.15+vec2(uTime*.010,uTime*.004)),n2=fbm(cp*2.6+n*2.2-vec2(uTime*.016,0.));float cl=smoothstep(uCl.x,uCl.y,n*.68+n2*.42)*smoothstep(-.02,.16,y);
   float halo=pow(max(0.,a),900.*.02/uMoonR)*.30+pow(max(0.,a),60.)*.15+pow(max(0.,a),9.)*.055;vec3 mc=vec3(.95,.93,.86);
   if(uMoonR>0.){if(r<1.02&&a>0.){float z=sqrt(max(0.,1.-r*r));vec3 sp=vec3(q,z);float k=fbm(q*2.1+3.)*.55+fbm(q*5.5+9.)*.3+fbm(q*13.)*.15;float cr=0.;for(int i=0;i<5;i++){vec2 o=vec2(h12(vec2(float(i),1.))-.5,h12(vec2(float(i),7.))-.5)*1.5;float s=.10+.16*h12(vec2(float(i),3.));float e=length(q-o)/s;cr+=smoothstep(1.2,1.,e)*smoothstep(.70,1.,e)*.09-smoothstep(1.,.1,e)*.09;}
     float lum=(.58+.62*smoothstep(.28,.70,k)+cr)*(.45+.55*pow(z,.35));float ed=smoothstep(1.02,.985,r);c=mix(c,mc*pow(lum,1.45)*1.42,ed);}
    c+=mc*halo*vec3(.55,.68,1.)*(1.-.35*cl);}
   float st=step(.9975,h12(floor(v.xy*340.+v.z*170.)))*uStars*smoothstep(.1,.5,y)*(1.-cl)*step(1.,r);c+=st*vec3(.7,.8,1.)*(.4+.6*sin(uTime*2.+v.x*900.));
   vec3 lit=mix(uHor*1.05+vec3(.006,.009,.014),vec3(.25,.33,.50),pow(max(0.,a),6.)*.9+.03)+vec3(.42,.50,.62)*pow(max(0.,a),40.)*smoothstep(.0,.35,cl)*smoothstep(.75,.30,cl)*.9;vec3 dk=uTop*.55;float edge=smoothstep(.15,.95,cl)*(1.-n2*.55);c=mix(c,mix(lit,dk,edge*.8),cl*.86);
   c=mix(c,uFogC,smoothstep(.10,-.10,y));outC=vec4(c,1.);}`,
    {
      uTop: { value: new THREE.Vector3(0.004, 0.008, 0.022) },
      uMid: { value: new THREE.Vector3(0.013, 0.025, 0.056) },
      uHor: { value: new THREE.Vector3(0.04, 0.062, 0.108) },
      uMoon: { value: new THREE.Vector3(0.0, 0.34, 1) },
      uMoonR: { value: 0.13 },
      uStars: { value: 0.8 },
      uCl: { value: new THREE.Vector2(0.5, 0.78) },
    },
    { side: THREE.BackSide, depthWrite: false, depthTest: true },
  );
  const s = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), m);
  s.frustumCulled = false;
  s.renderOrder = -10;
  return s;
}
// ---------------------------------------------------------------- light that is only light
const quad = () => {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  return g;
};
export { quad };
const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
export function flames(list, col = [1, 0.52, 0.2]) {
  const g = quad();
  g.instanceCount = list.length;
  g.setAttribute('ip', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(f => [f[0], f[1], f[2], f[3]])), 4));
  g.setAttribute('ik', new THREE.InstancedBufferAttribute(new Float32Array(list.map(f => f[4])), 1));
  const m = new THREE.Mesh(
    g,
    material(
      `in vec4 ip;in float ik;out vec2 q;out float K,F,N;uniform float uTime;void main(){q=uv*2.-1.;K=ik;float s=ip.w;float f=sin(uTime*11.+ip.x*7.)*.5+sin(uTime*23.+ip.z*5.)*.3+sin(uTime*5.+ip.y*9.)*.4;F=f;vec4 c=viewMatrix*vec4(ip.xyz,1.);float b=ik<.5?s*3.2:s*4.6;N=smoothstep(1.2,5.5,-c.z)*.999+.001;c.xy+=position.xy*b*(1.+.05*f);c.z+=.12;gl_Position=projectionMatrix*c;}`,
      `in vec2 q;in float K,F,N;uniform vec3 uC;void main(){float r=length(q);float halo=exp(-r*r*6.)*.10*smoothstep(1.,.6,r);vec3 c=uC*halo*(1.+.18*F)*N;if(K<.5){vec2 p=q*3.2;p.x+=sin(p.y*3.+uTime*9.)*.05*(p.y+1.)*.8+F*.05*(p.y+.6);float h=p.y+.55;float w=.30*pow(max(0.,1.-h/1.75),.75)*smoothstep(-.05,.28,h);float f=smoothstep(w,w*.35,abs(p.x))*step(0.,h)*step(h,1.75);float core=smoothstep(w*.75,w*.1,abs(p.x))*smoothstep(1.25,.25,h)*step(0.,h);c+=mix(uC*3.2,vec3(5.,4.1,2.7),core)*f;c+=vec3(.05,.12,.6)*smoothstep(.22,.0,abs(h-.05))*smoothstep(.22,.05,abs(p.x));}outC=vec4(c*(1.-uReq*.5)*mix(.30,1.,N),1.);}`,
      { uC: { value: new THREE.Vector3(...col) } },
      ADD,
    ),
  );
  m.frustumCulled = false;
  m.renderOrder = 6;
  return m;
}
/** things that fall or float around the player: petals, ash, torn pages, dust */
export function drift(n, kind, cols) {
  const g = quad(),
    r = [];
  for (let i = 0; i < n; i++) r.push(Math.random(), Math.random(), Math.random(), Math.random());
  g.instanceCount = n;
  g.setAttribute('ir', new THREE.InstancedBufferAttribute(new Float32Array(r), 4));
  const m = new THREE.Mesh(
    g,
    material(
      `in vec4 ir;out vec2 q;out float K,sh,fa;uniform vec3 uHero,uBox;uniform float uTime,uSz,uFall,uKind;
   void main(){q=position.xy;K=ir.w;vec3 v=vec3(.35+ir.w*.3,-uFall*(.6+ir.w*.8),-.25+ir.x*.3);vec3 p=ir.xyz*uBox+v*uTime;p.x+=sin(uTime*(.6+ir.y)+ir.z*20.)*.6;p.z+=cos(uTime*(.5+ir.z)+ir.x*20.)*.5;vec3 o=uHero-uBox*.5+vec3(0.,uBox.y*.28,2.);p=mod(p-o,uBox)+o;vec3 e=(p-o)/uBox;fa=smoothstep(1.3,3.6,length(cameraPosition-p))*smoothstep(0.,.12,e.x)*smoothstep(1.,.88,e.x)*smoothstep(0.,.1,e.y)*smoothstep(1.,.85,e.y)*smoothstep(0.,.1,e.z)*smoothstep(1.,.88,e.z);
    float a=uTime*(1.2+ir.x*2.)+ir.y*30.,b=uTime*(.9+ir.z*1.6)+ir.x*30.;vec3 X=vec3(cos(a),sin(a)*.4,sin(a)*.9),Y=normalize(cross(vec3(sin(b)*.6,cos(b),.5),X));X=normalize(X);float s=uSz*(.55+ir.w*.9);vec3 w=p+(X*position.x*(uKind>1.5?.72:1.)+Y*position.y)*s;if(uKind<.5||uKind>2.5){vec4 c=viewMatrix*vec4(p,1.);c.xy+=position.xy*s;gl_Position=projectionMatrix*c;sh=1.;}else{sh=abs(dot(normalize(cross(X,Y)),normalize(cameraPosition-p)));gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}}`,
      `in vec2 q;in float K,sh,fa;uniform vec3 uA,uB;uniform float uKind;void main(){float r=length(q);if(uKind<.5){float a=exp(-r*r*5.)*fa;outC=vec4(mix(uA,uB,K),a*.55);}else if(uKind<1.5){vec2 p=q;float d=length(p*vec2(1.,.78)+vec2(0.,p.x*p.x*.35))+.25*max(0.,p.y)*step(abs(p.x),.12);if(d>.82||fa<.02)discard;outC=vec4(mix(uA,uB,K)*(.35+.75*sh)*(.7+.4*q.y)*(uAmbT*6.+uSunC*.35),fa);}else if(uKind<2.5){float l=step(.86,fract(q.y*6.))*step(abs(q.x),.86);vec3 c=mix(vec3(.80,.72,.58),vec3(.10,.07,.07),l*.8);if(abs(q.x)>.97-.10*vn(q*7.+K*40.)||abs(q.y)>.98-.10*vn(q*7.+K*70.))discard;outC=vec4(c*(.25+.75*sh)*(uAmbT*5.+uSunC*.4+.03),fa);}else{float a=exp(-r*r*7.);outC=vec4(mix(uA,uB,K)*(1.6+sin(uTime*7.+K*50.)),a*fa);}}`,
      {
        uA: { value: new THREE.Vector3(...cols[0]) },
        uB: { value: new THREE.Vector3(...cols[1]) },
        uKind: { value: kind },
        uSz: { value: [0.028, 0.085, 0.15, 0.035][kind] },
        uFall: { value: [-0.1, 0.75, 0.55, -0.55][kind] },
        uBox: { value: new THREE.Vector3(26, 13, 26) },
      },
      {
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: kind === 0 || kind === 3 ? THREE.AdditiveBlending : THREE.NormalBlending,
      },
    ),
  );
  m.frustumCulled = false;
  m.renderOrder = 7;
  return m;
}
export function moths(list, n = 3) {
  const d = [],
    k = [];
  for (const f of list)
    for (let i = 0; i < n; i++) {
      d.push(f[0], f[1], f[2], Math.random() * 100);
      k.push(rnd(0.25, 0.9));
    }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute(
    'position',
    new THREE.BufferAttribute(
      new Float32Array([0, 0, -0.5, 0, 0, 0.5, 1, 0, -0.75, 0.8, 0, 0.55, 0, 0, -0.5, 0, 0, 0.5, -1, 0, -0.75, -0.8, 0, 0.55]),
      3,
    ),
  );
  g.setIndex([0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6]);
  g.instanceCount = k.length;
  g.setAttribute('ip', new THREE.InstancedBufferAttribute(new Float32Array(d), 4));
  g.setAttribute('ir', new THREE.InstancedBufferAttribute(new Float32Array(k), 1));
  const m = new THREE.Mesh(
    g,
    material(
      `in vec4 ip;in float ir;uniform float uTime;out vec2 q;void main(){q=position.xz;float t=uTime*(.9+ir*.5)+ip.w;vec3 c=ip.xyz+vec3(sin(t*1.7)*cos(t*.6),sin(t*2.3+1.)*.45,cos(t*1.3)*sin(t*.8+2.))*ir*1.25;float h=t*1.9;float f=sin(uTime*26.+ip.w*9.)*.95;vec3 p=position*.085;float s=sign(position.x);p=vec3(cos(f)*p.x,sin(f)*abs(p.x),p.z);float a=cos(h),b=sin(h);p=vec3(a*p.x+b*p.z,p.y,-b*p.x+a*p.z);gl_Position=projectionMatrix*viewMatrix*vec4(c+p,1.);}`,
      `in vec2 q;void main(){float e=smoothstep(.18,.10,length(q-vec2(sign(q.x)*.5,-.12)));vec3 c=mix(vec3(.30,.22,.20),vec3(.05,.03,.04),smoothstep(.55,1.,abs(q.x)));c=mix(c,vec3(.6,.10,.08),e);outC=vec4(c*(uAmbT*4.+vec3(.55,.32,.16)),1.);}`,
      {},
      { side: THREE.DoubleSide },
    ),
  );
  m.frustumCulled = false;
  return m;
}
// ---------------------------------------------------------------- ground and walls
export class Ground {
  constructor(m) {
    this.f = m.floors.map(f => ({ ...f, c: Math.cos(f.yaw || 0), s: Math.sin(f.yaw || 0) }));
    this.w = m.walls.map(f => ({ ...f, c: Math.cos(f.yaw || 0), s: Math.sin(f.yaw || 0) }));
    this.dyn = [];
    this.gates = [];
  }
  on(f, x, z, pad = 0) {
    const dx = x - f.x,
      dz = z - f.z;
    if (f.t === 'd') return dx * dx + dz * dz <= (f.r + pad) * (f.r + pad) ? f.y : null;
    const lx = dx * f.c - dz * f.s,
      lz = dx * f.s + dz * f.c;
    if (Math.abs(lx) > f.hx + pad || Math.abs(lz) > f.hz + pad) return null;
    return f.y1 === undefined ? f.y : lerp(f.y, f.y1, clamp((lz + f.hz) / (2 * f.hz)));
  }
  /** highest floor at or below y+step */
  height(x, z, y, step = 0.55, pad = 0.12) {
    let b = -1e9,
      w = null;
    for (const L of [this.f, this.dyn])
      for (const f of L) {
        if (f.off) continue;
        const h = this.on(f, x, z, pad);
        if (h !== null && h <= y + step && h > b) {
          b = h;
          w = f;
        }
      }
    this.hit = w;
    return b;
  }
  /** the point of floor f nearest to x,z, at least pad inside its rim (or its middle, where it is smaller than that): [x, y, z] */
  onto(f, x, z, pad = 0) {
    const dx = x - f.x,
      dz = z - f.z;
    let q;
    if (f.t === 'd') {
      const d = Math.hypot(dx, dz),
        k = Math.min(1, Math.max(0, f.r - pad) / Math.max(d, 1e-6));
      q = [f.x + dx * k, 0, f.z + dz * k];
    } else {
      const hx = Math.max(0, f.hx - pad),
        hz = Math.max(0, f.hz - pad),
        lx = clamp(dx * f.c - dz * f.s, -hx, hx),
        lz = clamp(dx * f.s + dz * f.c, -hz, hz);
      q = [f.x + lx * f.c + lz * f.s, 0, f.z - lx * f.s + lz * f.c];
    }
    q[1] = this.on(f, q[0], q[2], 0.01) ?? f.y;
    return q;
  }
  /** every floor whose rim is within R, with how far off it is */
  about(x, z, R) {
    const o = [];
    for (const L of [this.f, this.dyn])
      for (const f of L) {
        if (f.off) continue;
        const q = this.onto(f, x, z),
          d = Math.hypot(q[0] - x, q[2] - z);
        if (d <= R) o.push({ f, d, y: q[1] });
      }
    return o;
  }
  push(p, r) {
    // slide a circle out of every wall
    for (let k = 0; k < 2; k++)
      for (const L of [this.w, this.gates])
        for (const w of L) {
          if (w.off || p[1] > w.y + w.h || p[1] + 1.6 < w.y) continue;
          const dx = p[0] - w.x,
            dz = p[2] - w.z;
          if (w.t === 'c') {
            const R = r + w.r,
              d = dx * dx + dz * dz;
            if (d < R * R && d > 1e-8) {
              const l = Math.sqrt(d),
                m = (R - l) / l;
              p[0] += dx * m;
              p[2] += dz * m;
            }
          } else {
            const lx = dx * w.c - dz * w.s,
              lz = dx * w.s + dz * w.c,
              ax = w.hx + r - Math.abs(lx),
              az = w.hz + r - Math.abs(lz);
            if (ax > 0 && az > 0) {
              let ox = 0,
                oz = 0;
              if (ax < az) ox = ax * Math.sign(lx || 1);
              else oz = az * Math.sign(lz || 1);
              p[0] += ox * w.c + oz * w.s;
              p[2] += -ox * w.s + oz * w.c;
            }
          }
        }
  }
}

// ---------------------------------------------------------------- black water
const RIP = 10;
U.uRip = { value: Array.from({ length: RIP }, () => new THREE.Vector4(0, 0, -99, 0)) };
export class Water {
  /** round: [x, z, r], for a basin instead of a lake */
  constructor(parent, y, col, round) {
    this.y = y;
    this.i = 0;
    const g = round ? new THREE.CircleGeometry(round[2], 40) : new THREE.PlaneGeometry(360, 460, 1, 1);
    g.rotateX(-Math.PI / 2);
    this.u = { uCol: { value: new THREE.Vector3(...col) } };
    const m = (this.m = new THREE.Mesh(
      g,
      material(
        `out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,
        `
     in vec3 w;uniform vec3 uCol;uniform vec4 uRip[${RIP}];uniform vec4 uSL[${S_LIGHTS}];uniform vec3 uSC[${S_LIGHTS}];
     float hgt(vec2 p){float h=vn(p*.55+vec2(uTime*.10,uTime*.07))*.60+vn(p*1.35-vec2(uTime*.17,-uTime*.09))*.28+vn(p*3.3+vec2(-uTime*.25,uTime*.21))*.10;for(int i=0;i<${RIP};i++){float t=uTime-uRip[i].z;if(t<0.||t>3.2)continue;float d=length(p-uRip[i].xy);float r=t*2.1;h+=sin((d-r)*9.)*exp(-abs(d-r)*2.6)*exp(-t*1.25)*uRip[i].w*.55;}return h;}
     void main(){vec3 V=cameraPosition-w;float D=length(V);V/=D;float e=.035+D*.0035;vec2 p=w.xz;float h0=hgt(p),hx=hgt(p+vec2(e,0.)),hz=hgt(p+vec2(0.,e));float k=.15/(1.+D*.030);vec3 n=normalize(vec3(-(hx-h0)/e*k,1.,-(hz-h0)/e*k));
      float nv=clamp(dot(n,V),0.,1.),F=.035+.965*pow(1.-nv,4.2);F=clamp(F*1.15+.17,0.,1.);vec3 R=reflect(-V,n);
      float off=abs(w.y-uMirP.x);vec3 r=uMirP.y>.01&&off<.8?mix(mix(uFogC*1.4,uFogM,pow(max(0.,R.y),.6)),mirrored(off<.05?w:w+R*7.,n,.02+.10*smoothstep(8.,70.,D)),uMirP.y):mix(uFogC*1.4,env(R,.12),.6);
      vec3 c=uCol*(1.-F)+r*F;c+=beams(w,vec3(0.,1.,0.),0.)*vec3(.030,.044,.050); // what little the depths give back of a window's light
      for(int i=0;i<${S_LIGHTS};i++){vec3 L=uSL[i].xyz-w;float q=dot(L,L);if(q>420.)continue;L*=inversesqrt(q);c+=uSC[i]*pow(max(0.,dot(R,L)),220.)*.30/(1.+q*.02);}
      for(int i=0;i<${MAXP};i++){vec3 L=uPL[i].xyz-w;float r=uPL[i].w;float q=dot(L,L);if(q>r*r)continue;float at=1.-q/(r*r);L*=inversesqrt(q);c+=uPC[i]*at*at*(pow(max(0.,dot(R,L)),60.)*.7+.02)/(1.+q*.12);}
      float gl=smoothstep(.80,.95,h0+.25*vn(p*7.))*.04;c+=(uAmbT*3.+uFogM)*gl*exp(-D*.05);outC=vec4(fogit(c,w),1.);}`,
        this.u,
        {},
      ),
    ));
    m.position.set(round ? round[0] : 0, y, round ? round[1] : 130);
    m.renderOrder = 2;
    if (!round) {
      m.layers.set(FAR);
      m.frustumCulled = false;
    }
    parent.add(m);
  }
  ripple(x, z, a = 1) {
    U.uRip.value[(this.i = (this.i + 1) % RIP)].set(x, z, U.uTime.value, a);
  }
}
