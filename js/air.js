// Air with something in it: a low mist that rolls, moonlight cut into shafts by whatever stands in its way, a glow round every lamp, and beams through windows. Drawn small, laid over the picture.
import * as THREE from '../lib/three.module.min.js';
export const LAMPS = 10;
const V4 = (...a) => new THREE.Vector4(...a),
  V3 = (...a) => new THREE.Vector3(...a);
/** a cube of soft noise that joins up with itself on every side */
function clouds(n = 48) {
  const d = new Uint8Array(n * n * n),
    rnd = (x, y, z, s) => {
      let h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) | 0;
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
    };
  const oct = [
    [4, 0.5],
    [8, 0.3],
    [16, 0.2],
  ].map(([f, a], s) => {
    const L = new Float32Array(f * f * f);
    for (let z = 0; z < f; z++) for (let y = 0; y < f; y++) for (let x = 0; x < f; x++) L[(z * f + y) * f + x] = rnd(x, y, z, s);
    const I = [],
      F = [];
    for (let i = 0; i < n; i++) {
      const p = (i / n) * f,
        k = Math.floor(p),
        t = p - k;
      I.push([k % f, (k + 1) % f]);
      F.push(t * t * (3 - 2 * t));
    }
    return { f, a, L, I, F };
  });
  for (let z = 0, o = 0; z < n; z++)
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++, o++) {
        let s = 0;
        for (const { f, a, L, I, F } of oct) {
          const [z0, z1] = I[z],
            [y0, y1] = I[y],
            [x0, x1] = I[x],
            fx = F[x],
            fy = F[y],
            fz = F[z],
            q = (k, j) => {
              const r = (k * f + j) * f;
              return L[r + x0] * (1 - fx) + L[r + x1] * fx;
            };
          s += a * ((q(z0, y0) * (1 - fy) + q(z0, y1) * fy) * (1 - fz) + (q(z1, y0) * (1 - fy) + q(z1, y1) * fy) * fz);
        }
        d[o] = Math.max(0, Math.min(255, (s - 0.5) * 1.9 * 255 + 127.5));
      }
  const t = new THREE.Data3DTexture(d, n, n, n);
  t.format = THREE.RedFormat;
  t.type = THREE.UnsignedByteType;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}
export class Air {
  constructor(g, U) {
    this.g = g;
    this.U = U;
    const B = U.uGA.value.length;
    this.u = {
      uTime: U.uTime,
      uSun: U.uSun,
      uSunC: U.uSunC,
      uReq: U.uReq,
      uSh: U.uSh,
      uShM: U.uShM,
      uPL: U.uPL,
      uPC: U.uPC,
      uTexC: U.uTexC,
      uGA: U.uGA,
      uGD: U.uGD,
      uGX: U.uGX,
      uGC: U.uGC,
      uGE: U.uGE,
      tD: { value: null },
      uCP: { value: V3() },
      uCR: { value: V3() },
      uCU: { value: V3() },
      uCF: { value: V3() },
      uNF: { value: new THREE.Vector2(0.15, 900) },
      uNo: { value: clouds() },
      uJ: { value: 0 },
      uNS: { value: 14 },
      uAir: { value: V4(0.004, 0.06, 0, 0.9) }, // haze everywhere; mist near the ground, its floor, how quickly it thins upward
      uGain: { value: V4(1, 1, 1, 1) }, // moonlight, lamps, beams, how much it hides
      uMist: { value: V3(0.02, 0.03, 0.05) }, // the mist's own light
      uReach: { value: 46 },
      uVL: { value: Array.from({ length: LAMPS }, () => V4(0, -999, 0, 1)) },
      uVC: { value: Array.from({ length: LAMPS }, () => V3()) },
    };
    this.m = g.pm(
      `precision highp sampler2DShadow;precision highp sampler2DArray;
     uniform sampler2D tD;uniform sampler3D uNo;uniform sampler2DShadow uSh;uniform sampler2DArray uTexC;uniform mat4 uShM;uniform vec3 uCP,uCR,uCU,uCF,uSun,uSunC,uMist;uniform vec2 uNF;uniform vec4 uAir,uGain;uniform float uTime,uReq,uJ,uReach;uniform int uNS;
     uniform vec4 uVL[${LAMPS}],uPL[6];uniform vec3 uVC[${LAMPS}],uPC[6];uniform vec4 uGA[${B}],uGD[${B}],uGX[${B}],uGC[${B}],uGE[${B}];
     float dens(vec3 p){float a=texture(uNo,p*vec3(.055,.10,.055)+vec3(uTime*.010,-uTime*.004,uTime*.006)).r,b=texture(uNo,p*vec3(.19,.30,.19)-vec3(uTime*.019,uTime*.006,uTime*.012)).r,h=max(0.,p.y-uAir.z);return uAir.x*(.35+1.3*a)+uAir.y*exp(-h*uAir.w)*smoothstep(.30,.80,a*.62+b*.44)*step(uAir.z-1.4,p.y);}
     float lit(vec3 p){vec3 c=(uShM*vec4(p,1.)).xyz*.5+.5;vec2 e=abs(c.xy-.5)*2.;float m=smoothstep(.98,.72,max(e.x,e.y));if(m<=0.||c.z>.999)return .55;return mix(.55,texture(uSh,vec3(c.xy,c.z-.0012)),m);}
     vec3 glow(vec3 v,float T,vec4 l,vec3 c,float soft){vec3 q=l.xyz-uCP;float b=dot(q,v),h2=max(0.,dot(q,q)-b*b),R=l.w;if(h2>R*R||b<-R)return vec3(0.);float h=sqrt(h2+soft),w=1.-h2/(R*R);return c*(atan((T-b)/h)+atan((b-min(T,2.7))/h))/h*w*w*(.45+1.1*texture(uNo,(uCP+v*clamp(b,0.,T))*.16-vec3(uTime*.02,uTime*.03,0.)).r);}
     void main(){float z=texture(tD,vUv).r,zv=uNF.x*uNF.y/(uNF.y-z*(uNF.y-uNF.x));vec3 r=uCF+uCR*(vUv.x*2.-1.)+uCU*(vUv.y*2.-1.);float L=length(r);vec3 v=r/L;float D=zv*L,T=min(D,uReach);
      float j=fract(52.9829189*fract(dot(gl_FragCoord.xy+uJ*vec2(5.588,3.1),vec2(.06711056,.00583715)))),ph=dot(v,uSun),tr=1.,n=float(uNS);ph=.30+.55*pow(max(0.,ph*.5+.5),3.)+1.6*pow(max(0.,ph),12.);vec3 s=vec3(0.);
      for(int i=0;i<uNS;i++){float a=(float(i)+j)/n,t=T*pow(a,1.55),dt=T*1.55*pow(max(a,.5/n),.55)/n;vec3 p=uCP+v*t;float d=dens(p)*smoothstep(.3,6.5,t),e=d*dt;s+=tr*e*(uSunC*ph*lit(p)*uGain.x+uMist);tr*=exp(-e*uGain.w);}
      vec3 g=vec3(0.);for(int i=0;i<${LAMPS};i++)g+=glow(v,D,uVL[i],uVC[i],.030);for(int i=0;i<6;i++)if(uPL[i].y>-900.)g+=glow(v,D,uPL[i],uPC[i]*.55,.05);s+=g*uGain.y;
      for(int i=0;i<${B};i++){if(uGE[i].y<=0.)continue; // where the line of sight passes through a widening shaft
       vec3 A=uCP-uGA[i].xyz,N=uGD[i].xyz;float H=uGD[i].w,r0=uGA[i].w,k=(uGX[i].w-r0)/H,ad=dot(v,N),pd=dot(A,N),as=uGE[i].x;vec3 X=uGX[i].xyz,Y=cross(N,X);vec2 vo=vec2(dot(v,X),dot(v,Y)/as),po=vec2(dot(A,X),dot(A,Y)/as);float R=1.35;
       float a2=dot(vo,vo)-k*k*ad*ad*R*R,b2=dot(vo,po)-k*ad*(r0+k*pd)*R*R,c2=dot(po,po)-(r0+k*pd)*(r0+k*pd)*R*R,q=b2*b2-a2*c2;float t0=0.,t1=D;if(q<=0.){if(c2>0.)continue;}else{float w=sqrt(q);if(a2>1e-6){t0=(-b2-w)/a2;t1=(-b2+w)/a2;}else if(c2>0.)continue;}
       float h0=-pd/ad,h1=(H-pd)/ad;if(abs(ad)>1e-4){t0=max(t0,min(h0,h1));t1=min(t1,max(h0,h1));}t0=max(t0,0.);t1=min(t1,D);if(t1<=t0)continue;vec3 c=vec3(0.);
       for(int m=0;m<7;m++){float t=mix(t0,t1,(float(m)+j)/7.);vec3 p=uCP+v*t;vec3 d=p-uGA[i].xyz;float h=dot(d,N)/H;vec2 u=vec2(dot(d,X),dot(d,Y)/as)/mix(r0,uGX[i].w,h);vec3 t3;if(uGC[i].w<-.5){float f=texture(uNo,vec3(u*.42,uTime*.006+float(i)*.3)).r*.62+texture(uNo,vec3(u*1.1,.5-uTime*.004)).r*.45;t3=vec3(smoothstep(.36,.74,f)*smoothstep(1.,.35,length(u)));}else t3=textureLod(uTexC,vec3(u*vec2(.5,-.5)+.5,uGC[i].w),4.3).rgb*2.2*smoothstep(1.03,.86,max(abs(u.x),abs(u.y)));
        c+=t3*(.45+1.1*texture(uNo,p*.13+vec3(uTime*.012,uTime*.02,0.)).r)*smoothstep(1.,.70,h)*smoothstep(0.,.05,h);}
       s+=uGC[i].rgb*c*(t1-t0)/7.*uGE[i].y*uGE[i].w*uGain.z*(.55+.9*pow(max(0.,.5-.5*ad),4.));}
      s*=1.-uReq*.75;tr=mix(tr,1.,uReq*.75);float ok=s.r+s.g+s.b;o=vec4(ok>=0.&&ok<1e5?s:vec3(0.),tr);}`,
      this.u,
    );
    this.mB = g.pm(
      `uniform sampler2D t,tD;uniform vec2 px,uNF;float ds(vec2 u){float z=texture(tD,u).r;return uNF.x*uNF.y/(uNF.y-z*(uNF.y-uNF.x));}void main(){float d=ds(vUv);vec4 s=texture(t,vUv)*1.2;float w=1.2;for(int i=1;i<=2;i++)for(int k=-1;k<=1;k+=2){vec2 u=vUv+px*float(i*k);float e=(i==1?1.:.62)*exp(-abs(ds(u)-d)/d*14.);s+=texture(t,u)*e;w+=e;}o=s/w;}`,
      { t: { value: null }, tD: { value: null }, px: { value: new THREE.Vector2() }, uNF: this.u.uNF },
    );
    this.on = true;
  }
  resize(w, h, rt) {
    this.a?.dispose();
    this.b?.dispose();
    this.a = rt(w, h);
    this.b = rt(w, h);
    this.W = this.a.width;
    this.H = this.a.height;
  }
  pass(depth) {
    const g = this.g,
      u = this.u,
      c = g.cam,
      e = c.matrixWorld.elements,
      ty = Math.tan((c.fov * Math.PI) / 360),
      tx = ty * c.aspect;
    u.tD.value = depth;
    u.uCP.value.set(e[12], e[13], e[14]);
    u.uCR.value.set(e[0], e[1], e[2]).multiplyScalar(tx);
    u.uCU.value.set(e[4], e[5], e[6]).multiplyScalar(ty);
    u.uCF.value.set(-e[8], -e[9], -e[10]);
    u.uNF.value.set(c.near, c.far);
    u.uJ.value = g.n % 16;
    u.uNS.value = g.eco ? 8 : g.tier.steps;
    g.pass(this.m, this.a);
    const b = this.mB.uniforms;
    b.tD.value = depth;
    b.t.value = this.a.texture;
    b.px.value.set(1 / this.W, 0);
    g.pass(this.mB, this.b);
    b.t.value = this.b.texture;
    b.px.value.set(0, 1 / this.H);
    g.pass(this.mB, this.a);
    return this.a.texture;
  }
}
