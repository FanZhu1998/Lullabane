// Skinned actors: one shader for everyone, a small skeleton, two-bone IK and cloth/hair chains.
import { THREE, U, material, unpack } from './gfx.js';
import { v, q, clamp, lerp } from './mathx.js';
/* what a surface is made of; the sculpting scripts write the same numbers */
export const KINDS = {
  plain: 0,
  skin: 1,
  cloth: 2,
  silk: 3,
  hair: 4,
  metal: 5,
  eye: 6,
  lace: 7,
  wing: 8,
  blade: 9,
  porcelain: 10,
  wax: 11,
  leaf: 12,
  paper: 13,
  ember: 14,
  gaze: 15,
  tress: 16,
  paint: 17,
};
const KDEF = Object.entries(KINDS)
  .map(([k, v]) => `#define K_${k.toUpperCase()} ${v}\n`)
  .join('');
const HITS = 3;
const VS = /* glsl */ `
uniform sampler2D uBones; uniform vec3 uLo,uSpan; uniform float uOut; in vec4 mat; in vec3 tint,tang; in vec4 si; in vec4 sw;
out vec3 vWp,vN,vTint,vTan; out vec2 vUv; out float vAo,vGlow; flat out int vLay,vKind; out vec3 vRest;
void main(){ vec4 p=vec4(uLo+position*uSpan,1.);vec4 a=vec4(0),b=vec4(0),c=vec4(0);
 for(int i=0;i<4;i++){float w=sw[i];if(w<=0.)continue;int k=int(si[i]);a+=texelFetch(uBones,ivec2(0,k),0)*w;b+=texelFetch(uBones,ivec2(1,k),0)*w;c+=texelFetch(uBones,ivec2(2,k),0)*w;}
 vec2 u0=uv;int kd=int(mat.w+.5);if(kd==K_GAZE){kd=K_EYE;vec3 g=vec3(a.z,b.z,c.z);float s=length(g);g/=s;p.z-=(1.-s)*.022;int k=int(si.y);a=texelFetch(uBones,ivec2(0,k),0);b=texelFetch(uBones,ivec2(1,k),0);c=texelFetch(uBones,ivec2(2,k),0);g=vec3(dot(vec3(a.x,b.x,c.x),g),dot(vec3(a.y,b.y,c.y),g),0.);u0+=vec2(-g.x*sign(p.x),g.y)*.2100;} // eyes keep still in the lids; it is the iris that travels
 vec3 q=vec3(dot(a,p),dot(b,p),dot(c,p)),n=vec3(dot(a.xyz,normal),dot(b.xyz,normal),dot(c.xyz,normal));
 vec4 w=modelMatrix*vec4(q,1.);vN=normalize(mat3(modelMatrix)*n);vTan=mat3(modelMatrix)*vec3(dot(a.xyz,tang),dot(b.xyz,tang),dot(c.xyz,tang));w.xyz+=vN*uOut;vWp=w.xyz;vUv=u0;vLay=int(mat.x+.5);vKind=kd;vAo=mat.y/255.;vGlow=mat.z/255.*8.;vTint=tint*tint*1.2;vRest=p.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FS = /* glsl */ `
uniform sampler2DArray tC,tN; uniform float uPx;
uniform vec3 uFlash,uGlow,uEdge,uBlade; const float uGrace=.80; uniform float uDis,uFade,uRim,uHair,uGlowK; uniform vec4 uHit[${HITS}],uCutN[${HITS}];
in vec3 vWp,vN,vTint,vTan,vRest; in vec2 vUv; in float vAo,vGlow; flat in int vLay,vKind;
/* the copperplate look, laid over one figure: bone, ink and blood */
vec3 engrave(vec3 c){vec2 p=gl_FragCoord.xy*uPx;float n=vn(p*.018)*1.4+vn(p*.05)*.5,L=pow(clamp(dot(c*1.7,vec3(.34,.5,.16)),0.,1.),.42);
 float f1=.5+.5*sin((p.y+p.x*.32+n*7.)*1.22),f2=.5+.5*sin((p.x*.9-p.y*.55+n*6.)*1.18),w=.16;float k=smoothstep(-w,w,f1-(1.-L*1.75))*mix(1.,smoothstep(-w,w,f2-(1.-L*2.9)),smoothstep(.60,.42,L));
 float r=smoothstep(.50,.80,1.-max(c.g,c.b)/max(c.r,1e-3))*smoothstep(.01,.06,c.r);return mix(mix(vec3(.010,.006,.010),vec3(1.05,.96,.80),k),mix(vec3(.05,0.,.004),vec3(1.5,.045,.07),clamp(L*1.6,0.,1.)*(.5+.5*k)),r);}
/* Ottilie's hair: a mass of fine strands. it shines along them in two soft bands, one pale and one red, lets light through where it is thin, and is dark inside */
float sq(float x){return x*x;} const vec3 uGraceH=vec3(.62,.60,.60);
vec3 tress(vec3 V,vec3 n,vec3 T,vec3 alb,float g,float ao){
 vec3 lit=vec3(0.),shine=vec3(0.),deep=pow(alb,vec3(.62));float sv=dot(T,V),cv=sqrt(max(1.-sv*sv,1e-3)),nv=dot(n,V),jog=(g-.70)*.55,thin=smoothstep(.75,.05,nv),sh=shadow(vWp+uSun*.30,n);vec3 Rt=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),Up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);
 for(int i=-2;i<6;i++){vec3 L,C;if(i==-2){L=normalize(V*.55+Up*.95-Rt*.40);C=uGraceH;}else if(i<0){L=uSun;C=uSunC*sh;}else{L=uPL[i].xyz-vWp;float r=uPL[i].w,q=dot(L,L);if(q>r*r)continue;float w=1.-q/(r*r);w*=w;L*=inversesqrt(q);C=uPC[i]*w/(1.+q*.35);}
  float sl=dot(T,L),cl=sqrt(max(1.-sl*sl,0.)),cp=clamp((dot(L,V)-sl*sv)/max(cl*cv,1e-3),-1.,1.),m=sl+sv+jog,d=clamp(dot(n,L)*.62+.38,0.,1.);
  lit+=C*d*cl;
  vec3 s1=C*d*(exp(-sq((m+.10)/.24))*sqrt(.5+.5*cp)*vec3(.105,.098,.100)+exp(-sq((m-.16)/.36))*(.35+.65*max(cp,0.))*deep*.34);if(i==-2)s1*=1.12/(1.+5.*s1.g);shine+=s1;
  shine+=C*deep*exp(-sq(m/.45))*pow(max(-cp,0.),3.)*thin*.55*(i<0?.6:1.);}
 lit+=beams(vWp,n,.35)*.8;
 vec3 amb=env(n,1.)*.85+mix(uAmbB,uAmbT,n.y*.5+.5)*.55+(uAmbT*.62+uAmbB*.40)*.5,np=normalize(n-T*dot(T,n)+1e-5);
 lit=lit*mix(ao,1.,.30)+amb*ao;float y=dot(lit,vec3(.3,.58,.12)),k=min(pow(.50/max(y,.03),.34),2.6);
 lit=mix(lit,y*vec3(1.05,.985,.955),.30)*k*(1.+.5*smoothstep(2.6,6.5,length(cameraPosition-vWp)));
 vec3 c=alb*lit+(shine*mix(ao,1.,.1)+env(np*cv-T*sv,.38)*mix(vec3(.040),deep,.50)*ao*ao*.6)*mix(1.,k,.5)+env(-V,.5)*deep*pow(clamp(1.-abs(nv),0.,1.),6.)*.6*uRim;y=dot(c,vec3(.32,.54,.14));return mix(c,y*vec3(1.24,.92,.80),.05+.25*smoothstep(.10,.60,y)+.55*smoothstep(.16,.02,y)*smoothstep(.16,.05,vTint.r));} // wine, not fire
void main(){ vec3 n0=normalize(vN);bool back=!gl_FrontFacing;if(back&&vKind!=K_TRESS)n0=-n0; vec2 uv=vUv; vec3 V=normalize(cameraPosition-vWp);
 if(vKind==K_EYE){vec3 dx=dFdx(vWp),dy=dFdy(vWp);vec2 ux=dFdx(uv),uy=dFdy(uv);float dt=ux.x*uy.y-ux.y*uy.x;vec3 T=(dx*uy.y-dy*ux.y)/(dt+1e-12),B=(dy*ux.x-dx*uy.x)/(dt+1e-12);vec3 r=refract(-V,n0,.72);uv+=clamp(vec2(dot(r,T)/(dot(T,T)+1e-9),dot(r,B)/(dot(B,B)+1e-9))*.0040,-.014,.014);}
 vec3 t=texture(tC,vec3(uv,float(vLay))).rgb,m=texture(tN,vec3(uv,float(vLay))).rgb; float rough=m.b,al=1.;
 if(vKind==K_LACE||vKind==K_WING||vKind==K_HAIR){float g=max(fwidth(m.b),.02);al=clamp((m.b-.5)/g+.5,0.,1.);if(al<.02)discard;rough=vKind==K_HAIR?.42:.80;}
 if(vKind==K_TRESS){vec2 p=gl_FragCoord.xy+floor(vUv.x*8.)*vec2(17.,9.);al=clamp(m.b*1.2-.05,0.,1.);if(al<.03)discard;al=clamp(al+(fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))))-.5)*.5*al*(1.-al)*2.,0.,1.);}
 float ds=0.;if(uDis>0.){float k=vn(vRest.xy*26.+vRest.z*19.)*.6+vn(vRest.yz*61.)*.3+.1;k+=(vRest.y*.18);if(k<uDis*1.35)discard;ds=1.-smoothstep(0.,.09,k-uDis*1.35);}
 vec3 alb=t*vTint;if(vKind==K_TRESS)alb=vTint*(.16+1.20*t.g*t.g);if(vKind==K_HAIR)alb=vTint*(.10+1.05*t.g*t.g)*vec3(1.,.985,1.01); vec3 n=perturb(n0,vWp,uv,m.rg,vKind==K_EYE?0.:1.); float ao=vAo,nv=clamp(dot(n,V),.02,1.); if(back&&vKind==K_CLOTH)alb=mix(alb,vec3(.30,.012,.024)*(.5+t.g),.85);if(back&&vKind==K_SILK){alb*=.62;rough=max(rough,.72);}
 bool met=vKind==K_METAL||vKind==K_BLADE; vec3 f0=met?alb:vec3(vKind==K_SKIN?.028:vKind==K_PORCELAIN?.05:.04); vec3 wr=vec3(.10),tr=vec3(0.); float sheen=0.;
 if(vKind==K_SKIN)wr=vec3(.42,.28,.23);else if(vKind==K_WAX){wr=vec3(.95,.62,.36);tr=vec3(1.,.55,.22)*.55;}else if(vKind==K_PORCELAIN)wr=vec3(.22,.20,.24);else if(vKind==K_CLOTH)sheen=.55;else if(vKind==K_SILK)sheen=.18;else if(vKind==K_LEAF)tr=vec3(.85);else if(vKind==K_PAPER)tr=vec3(.55,.48,.36);else if(vKind==K_WING)tr=vec3(.9);else if(vKind==K_HAIR){wr=vec3(.35);}
 rough=clamp(rough,.06,1.); bool fc=vKind==K_SKIN||vKind==K_EYE||vKind==K_PAINT; float sh=shadow(fc?vWp+uSun*.30:vKind==K_HAIR?vWp+uSun*.12:vWp,n0); vec3 dif=vec3(0.),spec=vec3(0.);
 float hv=clamp(pow(max(dot(vTint,vec3(.4,.4,.2))*1.65,0.),1.6),.08,1.); // dark hair throws back less white light than silver
 vec3 T=vec3(0.,1.,0.); if(vKind==K_HAIR){vec3 dx=dFdx(vWp),dy=dFdy(vWp);vec2 ux=dFdx(uv),uy=dFdy(uv);T=normalize((dy*ux.x-dx*uy.x)*sign(ux.x*uy.y-ux.y*uy.x)+1e-7);T=normalize(T-n0*dot(T,n0));T=normalize(T+n0*(t.g-.55)*.62);}
 vec3 c;float rim=0.;if(vKind==K_TRESS){T=normalize(vTan-n0*dot(vTan,n0)+1e-6);T=normalize(T+n0*(t.g-.70)*.5);n=normalize(n0+cross(T,n0)*(m.r-.5)*.8);c=tress(V,n,T,alb,t.g,ao);}else{
 for(int i=-1;i<${6};i++){vec3 L,C;if(i<0){L=uSun;C=uSunC*sh;}else{L=uPL[i].xyz-vWp;float r=uPL[i].w,q=dot(L,L);if(q>r*r)continue;float w=1.-q/(r*r);w*=w;L*=inversesqrt(q);C=uPC[i]*w/(1.+q*.35);}
  float nl=dot(n,L);vec3 H=normalize(V+L);
  if(vKind==K_HAIR){float th=dot(T,H)-(t.g-.55)*.10,a1=th-.07,a2=th+.12,s1=sqrt(max(0.,1.-a1*a1)),s2=sqrt(max(0.,1.-a2*a2)),d=clamp(dot(n0,L)*.66+.34,0.,1.),tl=sqrt(max(0.,1.-dot(T,L)*dot(T,L))),k=smoothstep(.20,.85,ao);dif+=C*d*tl*.74;
   spec+=C*d*k*mix(.62,1.,hv)*(pow(s1,mix(70.,120.,hv))*.62*mix(alb*1.3+vec3(.030,.020,.022),vec3(1.),hv)*(.15+1.5*t.g*t.g)+pow(s2,mix(34.,22.,hv))*mix(1.5,1.05,hv)*alb);spec+=C*alb*pow(max(0.,dot(-V,L)),5.)*1.1*tl;continue;}
  dif+=C*max(vec3(0.),(vec3(nl)+wr)/((1.+wr)*(1.+wr)));if(tr.r>0.)dif+=C*tr*(max(0.,-nl)*.8+pow(max(0.,dot(-V,normalize(L+n*.35))),4.)*.7);
  if(nl>0.){float nh=clamp(dot(n,H),0.,1.),vh=clamp(dot(V,H),0.,1.);vec3 F=f0+(1.-f0)*pow(1.-vh,5.);if(sheen>.4){float s=1.-nh*nh;spec+=C*nl*alb*3.*pow(max(s,0.),1.6)*.22;}else spec+=C*nl*ggx(nh,rough)*F*(i<0?.5:.42);if(vKind==K_PORCELAIN)spec+=C*nl*ggx(nh,.10)*.05*(1.+4.*pow(1.-vh,5.));}}
 dif+=beams(vWp,vKind==K_HAIR?n0:n,.35)*(vKind==K_HAIR?.8:1.);
 vec3 rf=reflect(-V,n),amb=env(n,1.)*.85+mix(uAmbB,uAmbT,n.y*.5+.5)*.55+(uAmbT*.62+uAmbB*.40)*nv*nv; vec3 F=f0+(max(vec3(1.-rough),f0)-f0)*pow(1.-nv,5.); float so=clamp(ao*1.25-.15+pow(nv,2.)*.1,0.,1.);
 if(vKind==K_HAIR){vec3 rh=normalize(-V+T*2.*dot(T,V)*.0+n0*.9);spec+=env(rh,.34)*mix(vec3(.08*hv),alb,.6)*.42*(.3+.9*t.g)*ao*ao;}else if(vKind==K_CLOTH)spec+=amb*alb*sheen*pow(1.-nv,2.4)*2.2;else spec+=env(rf,rough)*F*so*(met?1.:1.-rough*.45);
 if(vKind==K_PORCELAIN)spec+=env(reflect(-V,normalize(mix(n,n0,.6))),.012)*(.045+.55*pow(1.-nv,5.))*so*1.3; if(vKind==K_EYE){spec+=env(reflect(-V,n0),.004)*(.05+.5*pow(1.-nv,5.))*1.4;vec3 R=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),Up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]),c1=normalize(V-R*.150+Up*.150),c2=normalize(V+R*.15-Up*.19);spec+=(uSunC*.75+amb*2.5+.22)*(smoothstep(.9966,.9986,dot(n0,c1))*.80+.05*smoothstep(.9950,.9990,dot(n0,c2)));}
 if(vKind==K_LACE)spec*=smoothstep(.0,.05,max(alb.r,max(alb.g,alb.b))); vec3 lt=dif*mix(ao,1.,.45)+amb*ao; if(fc||vKind==K_HAIR){float y=dot(lt,vec3(.3,.58,.12)),k=pow((fc?.44:.60)/max(y,.03),fc?(y<.44?.38:.26):mix(.48,.20,hv));k=min(k,fc?2.7:3.2);lt=mix(lt,y*vec3(1.05,.985,.955),fc?.52:mix(.86,.54,hv))*k;if(vKind==K_SKIN||vKind==K_PAINT){vec3 R=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),Up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);float b=clamp(dot(n,normalize(V*.9+Up*.62-R*.55))*.62+.38,0.,1.);float wm=clamp(((lt.r-lt.b)/max(y*k,.03)-.12)*1.8,0.,1.);lt=mix(lt,(.30+.52*b)*mix(vKind==K_SKIN?vec3(1.05,.90,.86):vec3(.84,.90,1.02),vec3(1.03,1.,.985),b)*mix(vec3(1.),vec3(1.12,.92,.68),wm)*mix(.45,1.,ao)*clamp(y*6.,.55,1.),uGrace);/* by lamplight it is warm */}if(!fc)lt*=1.+1.5*(1.-hv)*smoothstep(2.6,6.5,length(cameraPosition-vWp)); /* seen small, red hair has to carry */spec*=fc?mix(1.,min(k,1.4),.6):1.;}
 c=(met?vec3(0.):alb*lt)+spec*mix(ao,1.,vKind==K_SKIN?.06:.3); if(sheen>0.)c+=alb*sheen*pow(1.-nv,3.)*(dif*.35+amb)*ao*1.6;
 if(vKind==K_WING){c+=t*uBlade*.30;c+=vec3(.16,.10,.24)*pow(1.-nv,2.)*t.g*2.*(uSunC*.4+amb);}
 if(vKind==K_BLADE){float et=smoothstep(.26,.06,dot(t,vec3(.33)));c=c*.72+uBlade*(et*2.1+.04+.4*pow(1.-nv,3.));}
 if(back&&vKind==K_PAINT)c*=.5;rim=pow(1.-nv,3.2)*(.30+.70*clamp(dot(n0,normalize(uSun+vec3(0.,.35,0.)))*.5+.5,0.,1.))*smoothstep(.15,.8,ao+.2);vec3 rc=uRimC;if(vKind==K_HAIR)rc=mix(rc*.62,vec3(dot(rc,vec3(.4,.4,.2)))*.60*alb/max(max(alb.r,max(alb.g,alb.b)),1e-3),.74*(1.-hv)); /* light along the edge of red hair comes through it, and comes out red */c+=rc*rim*uRim*(vKind==K_HAIR?.55*ao*mix(.05,1.,hv):vKind==K_SKIN?.22*smoothstep(.55,.95,ao):vKind==K_EYE?0.:vKind==K_PAINT?(back?0.:.20):vKind==K_LACE?.22:vKind==K_CLOTH?.26:met?.45:vKind==K_PORCELAIN?.6:vKind==K_WAX?.35:.42);
 if(vKind==K_HAIR)c=mix(vec3(dot(c,vec3(.32,.54,.14)))*vec3(1.15,.90,1.12),c,mix(.80,1.,hv)); // wine, not fire
 }
 c+=t*vTint*vGlow*uGlowK;
 for(int i=0;i<${HITS};i++){float g=uHit[i].w;if(g>=1.)continue;vec3 d=vRest-uHit[i].xyz;float sz=uCutN[i].w,dl=length(d)/sz,nz=vn(vRest.xy*17./sz+vRest.zz*9.);
  float R=pow(g,.45)*1.5,mk=smoothstep(R,R-.30,dl+nz*.34)*(1.-smoothstep(.50,1.,g+nz*.2));if(mk>0.)c=mix(c,engrave(c*(1.+1.4*(1.-g)))*.82,mk*.88);
  float dp=abs(dot(d,uCutN[i].xyz)+(nz-.5)*.030*sz)/sz,ln=smoothstep(1.05,.2,dl)*(1.-g);c+=vec3(3.6,3.1,2.6)*smoothstep(.020,.0,dp)*ln*ln*1.8+vec3(1.5,.04,.07)*smoothstep(.075,0.,dp)*ln;}
 c+=uGlow*(.25+rim);c=mix(c,uFlash,clamp(max(uFlash.r,max(uFlash.g,uFlash.b)),0.,.86));c+=uEdge*ds*5.;outC=vec4(fogit(c,vWp),al);}`;
const SVS = VS,
  SFS_ = /* glsl */ `uniform sampler2DArray tN;uniform float uDis;in vec3 vWp,vN,vTint,vRest;in vec2 vUv;in float vAo;flat in int vLay,vKind;void main(){if((vKind==K_LACE||vKind==K_WING||vKind==K_HAIR||vKind==K_TRESS)&&texture(tN,vec3(vUv,float(vLay))).b<.42)discard;if(uDis>.55)discard;outC=vec4(1.);}`;
const geoms = new Map();
export function actorGeometry(kit) {
  if (geoms.has(kit)) return geoms.get(kit);
  const a = kit.a,
    g = new THREE.BufferGeometry(),
    at = (n, x, k, norm) => g.setAttribute(n, new THREE.BufferAttribute(x, k, norm));
  at('position', a.pos, 3, true);
  at('normal', a.nrm, 3, true);
  const uvf = new THREE.Float16BufferAttribute(a.uv, 2);
  uvf.array = a.uv;
  g.setAttribute('uv', uvf);
  at('mat', a.mat, 4, false);
  at('tint', a.tint, 3, true);
  if (a.tan) at('tang', a.tan, 3, true);
  at('si', a.si, 4, false);
  at('sw', a.sw, 4, true);
  g.setIndex(new THREE.BufferAttribute(a.idx, 1));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 4);
  if (kit.m.sh) {
    const s = new THREE.BufferGeometry();
    for (const n in g.attributes) s.setAttribute(n, g.attributes[n]);
    s.setIndex(g.index);
    s.setDrawRange(0, kit.m.sh);
    g.userData.sg = s;
  } // the first stretch of the index is enough for a shadow
  geoms.set(kit, g);
  return g;
}
/** one character's mesh and its two texture stacks, ready for any number of actors */
export const kitOf = (meta, buf, tC, tN) => ({ m: meta, a: unpack(meta, buf), tC, tN });
export function dropKit(kit) {
  geoms.get(kit)?.userData.sg?.dispose();
  geoms.get(kit)?.dispose();
  geoms.delete(kit);
  kit.tC.dispose();
  kit.tN.dispose();
}
export class Skeleton {
  constructor(bones) {
    this.names = bones.map(b => b[0]);
    this.ix = {};
    this.names.forEach((n, i) => (this.ix[n] = i));
    this.par = bones.map(b => b[1]);
    this.rest = bones.map(b => [b[2], b[3], b[4]]);
    this.n = bones.length;
    this.off = this.rest.map((p, i) => (this.par[i] < 0 ? p.slice() : v.sub(p, this.rest[this.par[i]])));
    this.loc = this.rest.map(() => q.id());
    this.R = this.rest.map(() => q.id());
    this.P = this.rest.map(p => p.slice());
    this.S = new Float32Array(this.n).fill(1);
    this.root = [0, 0, 0];
    this.data = new Float32Array(this.n * 12);
    this.tex = new THREE.DataTexture(this.data, 3, this.n, THREE.RGBAFormat, THREE.FloatType);
    this.tex.needsUpdate = true;
  }
  reset() {
    for (let i = 0; i < this.n; i++) {
      const l = this.loc[i];
      l[0] = l[1] = l[2] = 0;
      l[3] = 1;
    }
    this.root = [0, 0, 0];
  }
  setE(n, x, y, z) {
    this.loc[this.ix[n]] = q.euler(x, y, z);
  }
  fk(from = 0, to = this.n) {
    // parents always precede children
    for (let i = from; i < to; i++) {
      const p = this.par[i],
        o = this.off[i];
      if (p < 0) {
        this.R[i] = this.loc[i];
        this.P[i] = v.add(o, this.root);
      } else {
        this.R[i] = q.mul(this.R[p], this.loc[i]);
        this.P[i] = v.add(this.P[p], q.rot(this.R[p], this.S[p] === 1 ? o : v.mul(o, this.S[p])));
      }
    }
  }
  setWorld(i, R) {
    const p = this.par[i];
    this.loc[i] = p < 0 ? R : q.mul(q.inv(this.R[p]), R);
    this.R[i] = R;
  }
  /** two-bone reach: a,b,c bone names; T target, pole direction */
  ik(a, b, c, T, pole, soft = 0.985) {
    const A = this.ix[a],
      B = this.ix[b],
      Cc = this.ix[c],
      S = this.P[A],
      l1 = v.len(this.off[B]),
      l2 = v.len(this.off[Cc]);
    let d = v.sub(T, S),
      L = v.len(d);
    const mx = (l1 + l2) * soft;
    if (L > mx) {
      d = v.mul(d, mx / L);
      L = mx;
    }
    if (L < Math.abs(l1 - l2) + 0.01) L = Math.abs(l1 - l2) + 0.01;
    const D = v.norm(d);
    let pp = v.sub(pole, v.mul(D, v.dot(pole, D)));
    if (v.len(pp) < 1e-3) pp = [0, 0, -1];
    pp = v.norm(pp);
    const ca = clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1),
      sa = Math.sqrt(1 - ca * ca),
      E = v.add(S, v.add(v.mul(D, ca * l1), v.mul(pp, sa * l1))),
      W = v.add(S, v.mul(D, L));
    const rA = this.rest[A],
      rB = this.rest[B],
      rC = this.rest[Cc],
      ra = v.sub(rB, rA),
      rb = v.sub(rC, rB),
      rl = v.norm(v.sub(rC, rA));
    let rp = v.sub(ra, v.mul(rl, v.dot(ra, rl)));
    if (v.len(rp) < 0.004) rp = this.poleHint?.[a] || [0, 0, -1];
    rp = v.norm(rp);
    this.setWorld(A, q.mul(q.frame(v.sub(E, S), pp), q.inv(q.frame(ra, rp))));
    this.P[B] = v.add(S, q.rot(this.R[A], this.off[B]));
    this.setWorld(B, q.mul(q.frame(v.sub(W, E), pp), q.inv(q.frame(rb, rp))));
    this.P[Cc] = v.add(this.P[B], q.rot(this.R[B], this.off[Cc]));
    this.R[Cc] = q.mul(this.R[B], this.loc[Cc]);
  }
  upload() {
    const d = this.data;
    for (let i = 0, o = 0; i < this.n; i++, o += 12) {
      const [x, y, z, w] = this.R[i],
        r = this.rest[i],
        P = this.P[i],
        s = this.S[i];
      const m0 = (1 - 2 * (y * y + z * z)) * s,
        m1 = 2 * (x * y - z * w) * s,
        m2 = 2 * (x * z + y * w) * s,
        m4 = 2 * (x * y + z * w) * s,
        m5 = (1 - 2 * (x * x + z * z)) * s,
        m6 = 2 * (y * z - x * w) * s,
        m8 = 2 * (x * z - y * w) * s,
        m9 = 2 * (y * z + x * w) * s,
        m10 = (1 - 2 * (x * x + y * y)) * s;
      d[o] = m0;
      d[o + 1] = m1;
      d[o + 2] = m2;
      d[o + 3] = P[0] - (m0 * r[0] + m1 * r[1] + m2 * r[2]);
      d[o + 4] = m4;
      d[o + 5] = m5;
      d[o + 6] = m6;
      d[o + 7] = P[1] - (m4 * r[0] + m5 * r[1] + m6 * r[2]);
      d[o + 8] = m8;
      d[o + 9] = m9;
      d[o + 10] = m10;
      d[o + 11] = P[2] - (m8 * r[0] + m9 * r[1] + m10 * r[2]);
    }
    this.tex.needsUpdate = true;
  }
}
export class Actor {
  constructor(kit, o = {}) {
    const meta = kit.m;
    this.sk = new Skeleton(meta.bones);
    const lo = new THREE.Vector3(...meta.lo),
      sp = new THREE.Vector3(...meta.hi).sub(lo),
      V4 = f => Array.from({ length: HITS }, () => new THREE.Vector4(...f));
    this.u = {
      uBones: { value: this.sk.tex },
      uLo: { value: lo },
      uSpan: { value: sp },
      uOut: { value: 0 },
      tC: { value: kit.tC },
      tN: { value: kit.tN },
      uGlowK: { value: 1 },
      uFlash: { value: new THREE.Vector3() },
      uGlow: { value: new THREE.Vector3() },
      uEdge: { value: new THREE.Vector3(1, 0.3, 0.12) },
      uBlade: { value: new THREE.Vector3(0.5, 0.7, 1) },
      uDis: { value: 0 },
      uFade: { value: 1 },
      uRim: { value: o.rim ?? 1 },
      uHair: { value: 1 },
      uHit: { value: V4([0, 0, 0, 9]) },
      uCutN: { value: V4([0, 1, 0, 1]) },
    };
    this.mesh = new THREE.Mesh(actorGeometry(kit), material(KDEF + VS, KDEF + FS, this.u, { side: THREE.DoubleSide, figure: true }));
    this.mesh.material.alphaToCoverage = true;
    this.mesh.frustumCulled = false;
    this.mesh.userData.sm = material(KDEF + SVS, KDEF + SFS_, this.u, { side: THREE.DoubleSide });
    this.mesh.matrixAutoUpdate = false;
    this.hn = 0;
    this.pos = [0, 0, 0];
    this.yaw = 0;
    this.scale = 1;
    this.Q = q.id();
  }
  place() {
    const c = Math.cos(this.yaw) * this.scale,
      s = Math.sin(this.yaw) * this.scale,
      p = this.pos;
    this.mesh.matrix.set(c, 0, s, p[0], 0, this.scale, 0, p[1], -s, 0, c, p[2], 0, 0, 0, 1);
    this.mesh.matrixWorldNeedsUpdate = true;
    this.Q = q.axis([0, 1, 0], this.yaw);
  }
  /** a blade went in at world point p, sweeping in a plane with normal n: mark the surface there. size in metres of the figure at rest */
  mark(p, n, size = 0.9) {
    const i = this.hn++ % HITS,
      a = this.toLocal(p),
      b = v.norm(q.rot(q.inv(this.Q), n));
    this.u.uHit.value[i].set(a[0], a[1], a[2], 0);
    this.u.uCutN.value[i].set(b[0], b[1], b[2], size);
  }
  fadeMarks(dt, life = 0.45) {
    for (const h of this.u.uHit.value) if (h.w < 1) h.w = Math.min(9, h.w + dt / life);
  }
  toWorld(p) {
    return v.add(this.pos, q.rot(this.Q, v.mul(p, this.scale)));
  }
  toLocal(p) {
    return v.mul(q.rot(q.inv(this.Q), v.sub(p, this.pos)), 1 / this.scale);
  }
}
/** how a body gives when something strikes it: three springs, each slower and looser than the one beneath, so the blow travels up and out */
export class Flex {
  constructor(bones) {
    this.b = bones;
    this.k = [
      [300, 19],
      [190, 13],
      [115, 8.5],
    ];
    this.x = this.k.map(() => [0, 0, 0]);
    this.v = this.k.map(() => [0, 0, 0]);
    this.still = true;
  }
  /** d: the way the blow travels, in the body's own space; a: strength; tw: twist about the spine */
  kick(d, a, tw = 0) {
    const g = [0.75, 1, 1.15];
    for (let i = 0; i < 3; i++) {
      const w = this.v[i];
      w[0] += d[2] * a * g[i];
      w[2] -= d[0] * a * g[i];
      w[1] += tw * g[i];
    }
    this.still = false;
  }
  step(dt) {
    if (this.still) return;
    const n = Math.max(1, Math.ceil(dt / 0.009)),
      h = dt / n;
    let e = 0;
    for (let i = 0; i < 3; i++) {
      const [k, c] = this.k[i],
        x = this.x[i],
        w = this.v[i];
      for (let s = 0; s < n; s++)
        for (let j = 0; j < 3; j++) {
          w[j] += (-k * x[j] - c * w[j]) * h;
          x[j] = clamp(x[j] + w[j] * h, -1, 1);
        }
      e += Math.abs(x[0]) + Math.abs(x[1]) + Math.abs(x[2]) + (Math.abs(w[0]) + Math.abs(w[1]) + Math.abs(w[2])) * 0.05;
    }
    if (e < 0.002) {
      this.still = true;
      for (const a of [...this.x, ...this.v]) a.fill(0);
    }
  }
  apply(sk) {
    if (this.still) return;
    for (const [n, i, m] of this.b) {
      const x = this.x[i],
        l = Math.hypot(x[0], x[1], x[2]);
      if (l < 1e-4) continue;
      const j = sk.ix[n];
      sk.loc[j] = q.mul(q.axis([x[0] / l, x[1] / l, x[2] / l], l * m), sk.loc[j]);
    }
  }
}
/** hanging chains (hair, ribbons, skirts): verlet in world space, then turned back into bone rotations */
export class Chains {
  constructor(actor, defs) {
    this.a = actor;
    const sk = actor.sk;
    this.c = defs.map(d => {
      const ids = d.b.map(n => sk.ix[n]),
        rest = ids.map(i => sk.rest[i]),
        last = rest[rest.length - 1],
        pr = rest[rest.length - 2] || sk.rest[sk.par[ids[0]]];
      const tip = d.tip || v.add(last, v.mul(v.sub(last, pr), d.ext ?? 0.9));
      const R = [...rest, tip];
      return {
        ...d,
        ids,
        R,
        len: R.slice(1).map((p, i) => v.dist(p, R[i])),
        p: R.map(x => x.slice()),
        o: R.map(x => x.slice()),
        par: sk.par[ids[0]],
      };
    });
    this.first = true;
    this.acc = 0;
    this.cols = [];
    this.cols2 = [];
    this.rings = [];
    this.floor = null;
  }
  ring(names, k = 0.25) {
    const g = names.map(n => this.c.findIndex(c => c.b[0] === n));
    this.rings.push({
      g,
      k,
      d: g.map((a, i) => {
        const A = this.c[a],
          B = this.c[g[(i + 1) % g.length]];
        return A.R.map((p, j) => v.dist(p, B.R[j]));
      }),
    });
  }
  update(dt, wind) {
    const A = this.a,
      sk = A.sk; // anchors + rest targets in world space
    for (const c of this.c) {
      const Rp = sk.R[c.par],
        Pp = sk.P[c.par],
        rp = sk.rest[c.par];
      c.t = c.R.map(r => A.toWorld(v.add(Pp, q.rot(Rp, v.sub(r, rp)))));
      if (this.first) {
        c.p = c.t.map(x => x.slice());
        c.o = c.t.map(x => x.slice());
      }
    }
    if (this.first) {
      this.first = false;
    }
    const jump = v.dist(this.c[0].t[0], this.c[0].p[0]);
    if (jump > 2.5)
      for (const c of this.c) {
        c.p = c.t.map(x => x.slice());
        c.o = c.t.map(x => x.slice());
      }
    this.acc = Math.min(this.acc + dt, 0.05);
    const h = 1 / 60;
    let steps = 0;
    const W_ = k => ({ a: A.toWorld(k.a()), b: A.toWorld(k.b()), r: k.r * A.scale }),
      ws = this.cols.map(W_),
      ws2 = this.cols2.map(W_);
    while (this.acc >= h && steps < 3) {
      this.acc -= h;
      steps++;
      for (const c of this.c) {
        const n = c.p.length;
        c.p[0] = c.t[0].slice();
        for (let i = 1; i < n; i++) {
          const p = c.p[i],
            o = c.o[i],
            dr = c.drag ?? 0.965;
          const vx = (p[0] - o[0]) * dr,
            vy = (p[1] - o[1]) * dr,
            vz = (p[2] - o[2]) * dr;
          o[0] = p[0];
          o[1] = p[1];
          o[2] = p[2];
          const k = (c.k ?? 0.05) * Math.pow(c.kf ?? 0.62, i - 1),
            T = c.t[i],
            w = ((c.w ?? 1) * i) / n;
          p[0] += vx + wind[0] * h * h * w + (T[0] - p[0]) * k;
          p[1] += vy + (wind[1] * w - (c.g ?? 9)) * h * h + (T[1] - p[1]) * k;
          p[2] += vz + wind[2] * h * h * w + (T[2] - p[2]) * k;
          if (c.lim) {
            const dx = p[0] - T[0],
              dy = p[1] - T[1],
              dz = p[2] - T[2],
              l = Math.hypot(dx, dy, dz),
              m = c.lim[i] * A.scale;
            if (l > m) {
              const f = m / l;
              p[0] = T[0] + dx * f;
              p[1] = T[1] + dy * f;
              p[2] = T[2] + dz * f;
            }
          }
        }
        for (let it = 0; it < 2; it++)
          for (let i = 1; i < n; i++) {
            const a = c.p[i - 1],
              b = c.p[i],
              L = c.len[i - 1] * A.scale,
              dx = b[0] - a[0],
              dy = b[1] - a[1],
              dz = b[2] - a[2],
              l = Math.hypot(dx, dy, dz) || 1e-6,
              f = (l - L) / l;
            if (i === 1) {
              b[0] -= dx * f;
              b[1] -= dy * f;
              b[2] -= dz * f;
            } else {
              b[0] -= dx * f * 0.7;
              b[1] -= dy * f * 0.7;
              b[2] -= dz * f * 0.7;
              a[0] += dx * f * 0.3;
              a[1] += dy * f * 0.3;
              a[2] += dz * f * 0.3;
            }
          }
        if (c.col !== false)
          for (const s of c.col === 2 ? ws2 : ws)
            for (let i = 1; i < n; i++) {
              const p = c.p[i],
                ab = v.sub(s.b, s.a),
                t = clamp(v.dot(v.sub(p, s.a), ab) / (v.dot(ab, ab) || 1)),
                m = v.add(s.a, v.mul(ab, t)),
                d = v.sub(p, m),
                l = v.len(d),
                r = s.r + (c.pad ?? 0.02);
              if (l < r && l > 1e-5) {
                const f = (r - l) / l;
                p[0] += d[0] * f;
                p[1] += d[1] * f;
                p[2] += d[2] * f;
              }
            }
      }
      if (this.floor !== null && this.floor !== undefined)
        for (const c of this.c)
          for (let i = 1; i < c.p.length; i++) {
            const p = c.p[i],
              o = c.o[i],
              y = this.floor + 0.02;
            if (p[1] < y) {
              p[1] = y;
              o[1] = y;
              o[0] += (p[0] - o[0]) * 0.35;
              o[2] += (p[2] - o[2]) * 0.35;
            }
          } // cloth lies on the ground, not in it
      for (const r of this.rings)
        for (let i = 0; i < r.g.length; i++) {
          const X = this.c[r.g[i]],
            Y = this.c[r.g[(i + 1) % r.g.length]];
          for (let j = 1; j < X.p.length; j++) {
            const a = X.p[j],
              b = Y.p[j],
              dx = b[0] - a[0],
              dy = b[1] - a[1],
              dz = b[2] - a[2],
              l = Math.hypot(dx, dy, dz) || 1e-6,
              f = ((l - r.d[i][j] * A.scale) / l) * r.k * 0.5;
            a[0] += dx * f;
            a[1] += dy * f;
            a[2] += dz * f;
            b[0] -= dx * f;
            b[1] -= dy * f;
            b[2] -= dz * f;
          }
        }
    }
    const iq = q.inv(A.Q);
    for (const c of this.c) {
      let Rp = sk.R[c.par];
      for (let i = 0; i < c.ids.length; i++) {
        const id = c.ids[i],
          rd = v.norm(v.sub(c.R[i + 1], c.R[i])),
          sd = v.norm(q.rot(iq, v.sub(c.p[i + 1], c.p[i]))),
          R = q.mul(q.to(q.rot(Rp, rd), sd), Rp);
        sk.R[id] = R;
        sk.P[id] = A.toLocal(c.p[i]);
        Rp = R;
      }
    }
  }
}
