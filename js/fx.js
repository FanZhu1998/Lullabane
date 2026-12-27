// Everything that flashes, falls, tears or sings: particles, blade ribbons drawn as a musical stave, ground sigils, rings, lights.
import { THREE, U, material, MAXP } from './gfx.js';
import { v, q, clamp, lerp, rnd, TAU, smooth } from './mathx.js';
import { quad } from './level.js';
import { Marks } from './marks.js';
export const T = {
  GLOW: 0,
  SPARK: 1,
  PETAL: 2,
  PAGE: 3,
  NOTE: 4,
  INK: 5,
  SHARD: 6,
  MOTH: 7,
  SMOKE: 8,
  STAR: 9,
  FERM: 10,
  DROP: 11,
  FEATHER: 12,
  LEAF: 13,
  GEAR: 14,
  SPRING: 15,
};
const N = 1100;
export class FX {
  constructor(gfx, tex) {
    this.g = gfx;
    this.tex = tex;
    this.mk = new Marks(this, T);
    this.mk.bind(tex);
    for (const k of ['contact', 'rose', 'lance', 'chord', 'clash', 'wound', 'gust', 'debris', 'touch']) this[k] = (...a) => this.mk[k](...a);
    const s = gfx.scene;
    this.p = [];
    this.free = [];
    for (let i = 0; i < N; i++) {
      this.p.push({ on: false });
      this.free.push(N - 1 - i);
    }
    const g = quad();
    this.A = new Float32Array(N * 4);
    this.B = new Float32Array(N * 4);
    this.C = new Float32Array(N * 4);
    this.D = new Float32Array(N * 4);
    for (const [n, a] of [
      ['iA', this.A],
      ['iB', this.B],
      ['iC', this.C],
      ['iD', this.D],
    ]) {
      const b = new THREE.InstancedBufferAttribute(a, 4);
      b.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(n, b);
    }
    g.instanceCount = 0;
    this.geo = g;
    const m = material(
      `in vec4 iA,iB,iC,iD;out vec2 q_;out vec4 col;flat out int ty;out float L,seed;flat out vec2 dr;uniform float uTime;
     void main(){ty=int(iB.y+.5);q_=position.xy;col=vec4(iC.rgb,iB.z);L=iC.w;seed=iB.w;vec4 c=viewMatrix*vec4(iA.xyz,1.);vec2 p=position.xy;float a=iB.x;dr=vec2(0,1);
      if(ty==1){vec3 vv=mat3(viewMatrix)*iD.xyz;vec2 d=vv.xy;float l=length(d);d=l>1e-3?d/l:vec2(0,1);p=d*position.y*iA.w*(1.+iD.w*length(vv)*.09)+vec2(d.y,-d.x)*position.x*iA.w*.16;}
      else if(ty==11){vec3 vv=mat3(viewMatrix)*iD.xyz;vec2 d=vv.xy;float l=length(d);dr=d=l>1e-3?d/l:vec2(0,1);p=d*position.y*iA.w*(1.+iD.w*min(length(vv),9.)*.22)+vec2(d.y,-d.x)*position.x*iA.w;}
      else if(ty==2||ty==3||ty==6||ty>11){float t=uTime*(2.+seed*3.)+seed*40.;vec3 X=vec3(cos(a),sin(a)*.8,sin(t)*.6),Y=vec3(-sin(a),cos(a)*cos(t*.7),sin(t*.7));p=(X.xy*position.x+Y.xy*position.y)*iA.w;L=.45+.55*abs(cos(t*.7));}
      else if(ty==7){float f=abs(sin(uTime*24.+seed*50.))*.85+.15;p=vec2(p.x*f,p.y);float s=sin(a),k=cos(a);p=vec2(k*p.x-s*p.y,s*p.x+k*p.y)*iA.w;}
      else{float s=sin(a),k=cos(a);p=vec2(k*p.x-s*p.y,s*p.x+k*p.y)*iA.w;}
      c.xy+=p;col.a*=smoothstep(.6,2.4,-c.z)*(ty==10?smoothstep(2.5,6.,-c.z):1.);c.z+=ty==5||ty==8?0.:.15;gl_Position=projectionMatrix*c;}`,
      `
     in vec2 q_;in vec4 col;flat in int ty;in float L,seed;flat in vec2 dr;uniform sampler2D uFx;
     vec4 cell(float i,vec2 q){return texture(uFx,vec2(.75,.5)+(vec2(mod(i,4.),floor(i*.25))+clamp(vec2(q.x,-q.y)*.5+.5,.01,.99))*vec2(.0625,.125));}
     float cov(float b){float w=clamp(fwidth(b)*.75,.01,.3);return smoothstep(.5-w,.5+w,b);}
     float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.));}
     void main(){float r=length(q_);vec3 c=col.rgb;float a=0.,add=1.;
      if(ty==0){a=exp(-r*r*4.5)*smoothstep(1.,.7,r);}
      else if(ty==1){a=exp(-q_.x*q_.x*5.)*smoothstep(1.,.2,abs(q_.y));c=mix(c,vec3(3.),a*a*.5);}
      else if(ty==2){vec4 t=cell(seed<.5?8.:9.,q_);a=cov(t.b);if(a<.02)discard;add=0.;c*=(.28+.90*t.a)*(.45+.65*L)*(1.-.35*t.r)*(.42+uAmbT*4.+uSunC*.34);}
      else if(ty==3){vec4 t=cell(12.,seed<.5?q_:-q_.yx);a=cov(t.b);if(a<.02)discard;add=0.;c=mix(vec3(.90,.82,.66)*t.a*1.12,vec3(.09,.06,.07),t.r*.92)*(.25+.75*L)*(.35+uAmbT*3.+uSunC*.38)*col.rgb;}
      else if(ty==4){float i=seed<.36?1.:seed<.60?2.:seed<.80?0.:seed<.90?5.:6.;vec4 t=cell(i,q_);float k=cov(t.b);a=k+smoothstep(0.,.5,t.b)*(1.-k)*.42+exp(-r*r*3.6)*.10*smoothstep(1.,.6,r);c=mix(c,vec3(2.6,2.4,2.1),k*.42);}
      else if(ty==5){float n=vn(q_*3.+seed*60.)*.5+vn(q_*7.+seed*30.)*.25;a=smoothstep(.72,.55,r+n*.5);add=0.;}
      else if(ty==6){vec2 p=q_;float d=max(max(p.y*.9-.55+p.x*.3,-p.y*.8-.5+abs(p.x)*.6),abs(p.x)-.62+p.y*.35);if(d>0.)discard;a=1.;add=0.;c*=(.25+.95*L)*(.35+uAmbT*3.5+uSunC*.4);}
      else if(ty==7){vec4 t=cell(15.,q_*.98);a=cov(t.b);float lm=dot(c,vec3(.33));c=c*(.30+1.0*t.a)*(1.-t.r*.55)+mix(vec3(1.5,.35,.12),vec3(1.4,1.2,1.),smoothstep(.6,1.2,lm))*t.r*smoothstep(.20,.42,abs(q_.x))*(.22+.35*lm);float g=exp(-r*r*5.)*.22*smoothstep(.5,1.,lm);a=max(a,g);add=mix(add*0.,1.,step(a,g));}
      else if(ty==8){float n=fbm(q_*1.7+seed*40.+uTime*.12);a=smoothstep(1.,.1,r)*smoothstep(.22,.75,n)*.6;add=0.;}
      else if(ty==9){vec2 e=abs(q_);float s=exp(-e.x*16.)*smoothstep(1.,.1,e.y)+exp(-e.y*22.)*smoothstep(1.,.0,e.x);a=s*.9+exp(-r*r*18.)*1.6;c=mix(c,vec3(3.),exp(-r*r*30.));}
      else if(ty==10){vec4 t=cell(7.,q_);float k=cov(t.b);a=k+smoothstep(0.,.5,t.b)*(1.-k)*.5;c=mix(c,vec3(2.6),k*.3);}
      else if(ty==11){float e=dot(q_,q_);if(e>1.)discard;vec3 n=vec3(q_.x*vec2(dr.y,-dr.x)+q_.y*dr,sqrt(1.-e));n=normalize((vec4(n,0.)*viewMatrix).xyz);vec3 V=normalize((vec4(0.,0.,1.,0.)*viewMatrix).xyz),H=normalize(V+uSun);float fr=.05+.8*pow(1.-clamp(dot(n,V),0.,1.),4.);
       c=c*(uSunC*(max(0.,dot(n,uSun))*.8+.2)+uAmbT*1.5+vec3(.05))+textureLod(uEnvA,reflect(-V,n),1.).rgb*uEnvK*fr*1.5+uSunC*pow(max(0.,dot(n,H)),60.)*4.*fr*3.+col.rgb*step(.5,col.r)*vec3(1.,.5,.2)*.35;a=smoothstep(1.,.75,e);add=0.;}
      else if(ty<14){vec4 t=cell(ty==12?11.:10.,q_);a=cov(t.b);if(a<.02)discard;add=0.;c=c*(.35+.95*t.a)*(.5+.6*L)*(.5+uAmbT*5.+uSunC*.42)+vec3(.55,.62,.8)*t.r*(ty==12?.10:.05)*L*(uSunC+uAmbT*3.);}
      else{vec4 t=cell(float(ty-1),q_);a=cov(t.b);if(a<.02)discard;add=0.;c=c*(.30+1.2*t.a)*(.35+uAmbT*3.+uSunC*.5)*(.4+.7*L)+c*t.r*(uSunC+uAmbT*4.)*1.6*L;}
      a*=col.a;c*=1.-uReq*.25;outC=vec4(c*a,a*(1.-add));}`,
      { uFx: { value: tex } },
      {
        transparent: true,
        depthWrite: false,
        blending: THREE.CustomBlending,
        blendSrc: THREE.OneFactor,
        blendDst: THREE.OneMinusSrcAlphaFactor,
        side: THREE.DoubleSide,
      },
    );
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 9;
    s.add(this.mesh);
    // ground sigils
    const D = (this.dN = 26),
      dg = quad();
    this.dA = new Float32Array(D * 4);
    this.dB = new Float32Array(D * 4);
    this.dC = new Float32Array(D * 4);
    for (const [n, a] of [
      ['iA', this.dA],
      ['iB', this.dB],
      ['iC', this.dC],
    ]) {
      const b = new THREE.InstancedBufferAttribute(a, 4);
      b.setUsage(THREE.DynamicDrawUsage);
      dg.setAttribute(n, b);
    }
    this.dgeo = dg;
    dg.instanceCount = 0;
    this.dec = [];
    this.dmesh = new THREE.Mesh(
      dg,
      material(
        `in vec4 iA,iB,iC;out vec2 q_;out vec4 B,C_;void main(){q_=position.xy;B=iB;C_=iC;float s=sin(iA.w),c=cos(iA.w);vec2 p=vec2(position.x*iB.x,position.y*iB.y);if(iB.z>1.5&&iB.z<2.5)p.y+=iB.y;vec3 w=iA.xyz+vec3(c*p.x+s*p.y,0.,-s*p.x+c*p.y);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
        `
     in vec2 q_;in vec4 B,C_;void main(){float k=B.z,t=B.w;vec2 m=q_*B.xy;float a=0.,r=length(q_);float px=.045;
      if(k<.5){float R=B.x*r;float ed=smoothstep(px*2.,0.,abs(R-B.x*.965))+smoothstep(px,0.,abs(R-B.x*.90))*.6;float an=atan(q_.y,q_.x+1e-7);float w=smoothstep(.05,.0,abs(fract(an*12./6.283+uTime*.05)-.5)-.40)*step(.79,r)*step(r,.88);float f=step(r,t)*(.20+.45*pow(r/max(t,.01),6.));a=(ed+w*.35+f*.75)*step(r,1.);}
      else if(k<1.5){float R=r*B.x,c=t*B.x;float w=abs(R-c);a=smoothstep(.42,.0,w)*1.1+smoothstep(.07,0.,w)*2.+smoothstep(1.6,0.,c-R)*step(R,c)*.22;}
      else if(k<2.5){vec2 e=abs(q_);float ex=smoothstep(px*2./B.x,0.,abs(e.x-.96));float ey=smoothstep(px*2./B.y,0.,abs(e.y-.985));float st=0.;for(int i=-2;i<=2;i++)st+=smoothstep(px*.8/B.x,0.,abs(q_.x-float(i)*.30));float f=step(q_.y*.5+.5,t)*(.22+.4*pow(clamp((q_.y*.5+.5)/max(t,.01),0.,1.),8.));a=(ex+ey+st*.38+f)*step(max(e.x,e.y),1.);}
      else {float an=abs(atan(q_.x,q_.y+1e-7));float w=C_.w;float R=r*B.x;float in_=step(an,w)*step(r,1.);a=in_*(smoothstep(px*2.,0.,abs(R-B.x*.97))+smoothstep(px*1.5,0.,(w-an)*R)+step(r,t)*(.2+.4*pow(r/max(t,.01),6.)));}
      float al=k>2.5?1.:C_.w;outC=vec4(C_.rgb*a*al*(1.+uReq),1.);}`,
        {},
        {
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          polygonOffset: true,
          polygonOffsetFactor: -4,
          polygonOffsetUnits: -8,
        },
      ),
    );
    this.dmesh.frustumCulled = false;
    this.dmesh.renderOrder = 3;
    s.add(this.dmesh);
    // standing rings
    this.rings = [];
    const rg = new THREE.CylinderGeometry(1, 1, 1, 48, 1, true);
    rg.translate(0, 0.5, 0);
    for (let i = 0; i < 8; i++) {
      const u = { uC: { value: new THREE.Vector3() }, uA: { value: 0 } },
        m = new THREE.Mesh(
          rg,
          material(
            `out vec2 q_;void main(){q_=uv;gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`,
            `in vec2 q_;uniform vec3 uC;uniform float uA;void main(){float n=fbm(vec2(q_.x*34.,q_.y*2.-uTime*3.));float y=clamp(q_.y,0.,1.);float a=pow(clamp(1.-y,0.,1.),2.2)*(.35+1.1*n)*uA;float l=0.;for(int i=0;i<5;i++)l+=smoothstep(.02,.0,abs(q_.y-.08-float(i)*.11));outC=vec4(uC*(a+l*uA*.35*(1.-y)),1.);}`,
            u,
            { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending },
          ),
        );
      m.visible = false;
      m.renderOrder = 8;
      m.userData.u = u;
      s.add(m);
      this.rings.push(m);
    }
    this.lights = [];
    this.trails = [];
    this.arcs = [];
    this.time = 0;
    this.shake = 0;
    this.stop = 0;
    this.home = null;
  }
  add(o) {
    const i = this.free.pop();
    if (i === undefined) return null;
    const p = this.p[i];
    p.on = true;
    p.t = 0;
    p.x = o.p[0];
    p.y = o.p[1];
    p.z = o.p[2];
    const w = o.v || [0, 0, 0];
    p.vx = w[0];
    p.vy = w[1];
    p.vz = w[2];
    p.l = o.l || 1;
    p.s = o.s || 0.1;
    p.gr = o.gr || 0;
    p.r = o.r ?? rnd(TAU);
    p.sp = o.sp || 0;
    p.g = o.g || 0;
    p.d = o.d || 0;
    p.c = o.c || [1, 1, 1];
    p.ty = o.ty || 0;
    p.a = o.a ?? 1;
    p.st = o.st ?? 1;
    p.sd = Math.random();
    p.h = o.h || 0;
    p.fi = o.fi || 0.06;
    p.sw = o.sw || 0;
    p.fl = o.fl;
    p.cb = o.cb;
    return p;
  }
  update(dt) {
    this.time += dt;
    const A = this.A,
      B = this.B,
      C = this.C,
      D = this.D;
    let n = 0;
    const H = this.home;
    for (let i = 0; i < N; i++) {
      const p = this.p[i];
      if (!p.on) continue;
      p.t += dt;
      let k = p.t / p.l;
      if (k >= 1) {
        p.on = false;
        this.free.push(i);
        if (p.cb) p.cb(p);
        continue;
      }
      if (p.h && H && p.t > p.h) {
        const dx = H[0] - p.x,
          dy = H[1] + 1.05 - p.y,
          dz = H[2] - p.z,
          l = Math.hypot(dx, dy, dz),
          f = 16 * (1 + (p.t - p.h) * 6) * dt;
        p.vx += (dx / l) * f;
        p.vy += (dy / l) * f;
        p.vz += (dz / l) * f;
        const dd = Math.exp(-3.5 * dt);
        p.vx *= dd;
        p.vy *= dd;
        p.vz *= dd;
        if (l < 0.45) {
          p.on = false;
          this.free.push(i);
          if (p.cb) p.cb(p, true);
          continue;
        }
      } else {
        p.vy -= p.g * dt;
        if (p.d) {
          const e = Math.exp(-p.d * dt);
          p.vx *= e;
          p.vy *= e;
          p.vz *= e;
        }
        if (p.sw) {
          const w = p.t * 5 + p.sd * 40;
          p.vx += Math.sin(w) * p.sw * dt;
          p.vz += Math.cos(w * 0.8) * p.sw * dt;
          p.vy += Math.sin(w * 1.7) * p.sw * 0.4 * dt;
        }
      }
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.z += p.vz * dt;
      if (p.fl !== undefined && p.y < p.fl) {
        p.y = p.fl;
        p.vy *= -0.25;
        p.vx *= 0.5;
        p.vz *= 0.5;
        p.sp *= 0.4;
      }
      p.r += p.sp * dt;
      p.s += p.gr * dt;
      const o = n * 4;
      A[o] = p.x;
      A[o + 1] = p.y;
      A[o + 2] = p.z;
      A[o + 3] = Math.max(0, p.s);
      B[o] = p.r;
      B[o + 1] = p.ty;
      B[o + 2] = p.a * Math.min(1, p.t / p.fi) * (k < 0.55 ? 1 : 1 - (k - 0.55) / 0.45);
      B[o + 3] = p.sd;
      C[o] = p.c[0];
      C[o + 1] = p.c[1];
      C[o + 2] = p.c[2];
      C[o + 3] = k;
      D[o] = p.vx;
      D[o + 1] = p.vy;
      D[o + 2] = p.vz;
      D[o + 3] = p.st;
      n++;
    }
    this.geo.instanceCount = n;
    for (const k of ['iA', 'iB', 'iC', 'iD']) {
      const a = this.geo.attributes[k];
      a.clearUpdateRanges();
      a.addUpdateRange(0, n * 4);
      a.needsUpdate = true;
    }
    let m = 0;
    for (let i = this.dec.length - 1; i >= 0; i--) {
      const d = this.dec[i];
      d.t += dt;
      if (d.t > d.l + d.o) this.dec.splice(i, 1);
    }
    for (const d of this.dec) {
      if (m >= this.dN) break;
      const o = m * 4,
        k = clamp(d.t / d.l);
      this.dA[o] = d.p[0];
      this.dA[o + 1] = d.p[1] + 0.04 + m * 0.0015;
      this.dA[o + 2] = d.p[2];
      this.dA[o + 3] = d.yaw || 0;
      this.dB[o] = d.w;
      this.dB[o + 1] = d.h ?? d.w;
      this.dB[o + 2] = d.k;
      this.dB[o + 3] = d.k === 1 ? k : k;
      const f = Math.min(1, d.t / 0.12) * (d.t > d.l ? 1 - (d.t - d.l) / d.o : 1) * (d.k === 1 ? 1 - 0.55 * k : 1);
      this.dC[o] = d.c[0] * f;
      this.dC[o + 1] = d.c[1] * f;
      this.dC[o + 2] = d.c[2] * f;
      this.dC[o + 3] = d.k === 3 ? d.ang : 1;
      m++;
    }
    this.dgeo.instanceCount = m;
    for (const k of ['iA', 'iB', 'iC']) this.dgeo.attributes[k].needsUpdate = true;
    for (const r of this.rings)
      if (r.visible) {
        const u = r.userData;
        u.t += dt;
        const k = u.t / u.l;
        if (k >= 1) {
          r.visible = false;
          continue;
        }
        const e = 1 - Math.pow(1 - k, 2.2),
          R = lerp(u.r0, u.r1, u.lin ? k : e);
        r.scale.set(R, u.h * (1 - k * 0.6), R);
        u.u.uA.value = (1 - k) * u.a;
        r.updateMatrix();
      }
    for (let i = this.lights.length - 1; i >= 0; i--) {
      const l = this.lights[i];
      if (l.dur) {
        l.t = (l.t || 0) + dt;
        if (l.t >= l.dur) this.lights.splice(i, 1);
      }
    }
    this.shake = Math.max(0, this.shake - dt * 2.6);
    for (const e of this.arcs) if (e.on) this.arcStep(e, dt);
    for (const t of this.trails) t.update(dt);
    this.mk.update(dt);
  }
  /** choose the lights that matter most near the camera focus */
  bindLights(f) {
    const L = this.lights
      .map(l => {
        const k = l.dur ? 1 - (l.t || 0) / l.dur : 1;
        const d = (l.p[0] - f[0]) ** 2 + (l.p[1] - f[1]) ** 2 + (l.p[2] - f[2]) ** 2;
        return [l, k, (l.i * k * l.r) / (1 + d * 0.02)];
      })
      .sort((a, b) => b[2] - a[2]);
    for (let i = 0; i < MAXP; i++) {
      const e = L[i],
        a = U.uPL.value[i],
        b = U.uPC.value[i];
      if (e) {
        a.set(e[0].p[0], e[0].p[1], e[0].p[2], e[0].r);
        b.set(e[0].c[0] * e[0].i * e[1], e[0].c[1] * e[0].i * e[1], e[0].c[2] * e[0].i * e[1]);
      } else {
        a.set(0, -999, 0, 1);
        b.set(0, 0, 0);
      }
    }
  }
  light(p, c, i, r, dur) {
    const l = { p: p.slice(), c, i, r, dur };
    this.lights.push(l);
    return l;
  }
  unlight(l) {
    const i = this.lights.indexOf(l);
    if (i >= 0) this.lights.splice(i, 1);
  }
  sigil(k, p, w, h, l, o = {}) {
    const d = { k, p: p.slice(), w, h, l, o: o.o ?? 0.18, t: 0, yaw: o.yaw || 0, c: o.c || [1.5, 0.06, 0.1], ang: o.ang };
    this.dec.push(d);
    return d;
  }
  ring(p, r0, r1, h, l, c, a = 1, lin) {
    const r = this.rings.find(x => !x.visible) || this.rings[0],
      u = r.userData;
    r.visible = true;
    r.position.set(p[0], p[1], p[2]);
    u.t = 0;
    u.l = l;
    u.r0 = r0;
    u.r1 = r1;
    u.h = h;
    u.a = a;
    u.lin = lin;
    u.u.uC.value.set(...c);
    return r;
  }
  /** a blow of theirs: the same stave, in their colour, swung about p from angle a0 to a1 between radii r0 and r1, falling from y0 to y1 */
  arc(o) {
    let e = this.arcs.find(x => !x.on);
    if (!e) {
      if (this.arcs.length > 7) return;
      e = { tr: new Trail(this, 72) };
      this.arcs.push(e);
    }
    e.on = true;
    e.t = 0;
    e.o = { t: 0.13, life: 0.3, c: [2.0, 0.34, 0.4], c2: [1.6, 0.05, 0.1], ...o, p: o.p.slice() };
    e.tr.life = e.o.life;
    e.tr.pts.length = 0;
    e.tr.u.uC.value.set(...e.o.c);
    e.tr.u.uC2.value.set(...e.o.c2);
  }
  arcStep(e, dt) {
    const o = e.o,
      t0 = e.t;
    e.t += dt;
    if (t0 < o.t) {
      const t1 = Math.min(o.t, e.t),
        n = Math.max(1, Math.ceil((t1 - t0) / 0.005));
      for (let k = 1; k <= n; k++) {
        const u = lerp(t0, t1, k / n) / o.t,
          a = lerp(o.a0, o.a1, 1 - Math.pow(1 - u, 1.6)),
          y = lerp(o.y0, o.y1, u),
          s = Math.sin(a),
          c = Math.cos(a);
        e.tr.push([o.p[0] + s * o.r0, o.p[1] + y + 0.12, o.p[2] + c * o.r0], [o.p[0] + s * o.r1, o.p[1] + y, o.p[2] + c * o.r1], t0 === 0 && k === 1);
      }
    }
    if (e.t > o.t + o.life + 0.05) e.on = false;
  }
  // ---- composed effects
  /** an enemy comes apart. e: who, d: the way the last blow went */
  burst(p, e, d, k = 1) {
    const mat = e.mat,
      up = [d[0] * 0.5, 0.9, d[2] * 0.5],
      fl = e.p[1] + 0.02;
    for (let i = 0; i < 2 + k; i++)
      this.debris(mat, [p[0] + rnd(-0.25, 0.25) * k, p[1] + rnd(-0.5, 0.6) * e.hh, p[2] + rnd(-0.25, 0.25) * k], up, d, 1, fl, e);
    for (let i = 0; i < 12 * k; i++) {
      const a = rnd(TAU),
        s = rnd(1, 4.5);
      this.add({
        ty: T.MOTH,
        p: [p[0] + rnd(-0.3, 0.3), p[1] + rnd(-0.5, 0.5), p[2] + rnd(-0.3, 0.3)],
        v: [Math.cos(a) * s, rnd(1, 5), Math.sin(a) * s],
        l: rnd(0.9, 2.1),
        s: rnd(0.08, 0.16),
        c: [0.42, 0.36, 0.44],
        d: 1.4,
        sw: 18,
        sp: rnd(-3, 3),
        a: 0.95,
      });
    }
    for (let i = 0; i < 4; i++)
      this.add({
        ty: T.SMOKE,
        p: [p[0] + rnd(-0.3, 0.3), p[1], p[2] + rnd(-0.3, 0.3)],
        v: [rnd(-0.5, 0.5), rnd(0.4, 1.2), rnd(-0.5, 0.5)],
        l: rnd(0.9, 1.5),
        s: 0.6,
        gr: 1.1,
        c: [0.035, 0.03, 0.045],
        sp: rnd(-0.6, 0.6),
      });
    this.ring([p[0], fl, p[2]], 0.2, 2.2, 0.7, 0.4, [0.7, 0.8, 1.3], 0.8);
    this.light(p, [0.7, 0.7, 1], 4, 8, 0.3);
  }
  pages(p, n = 12, vy = 1) {
    for (let i = 0; i < n; i++) {
      const a = rnd(TAU),
        s = rnd(1, 4);
      this.add({
        ty: T.PAGE,
        p: [p[0] + rnd(-0.3, 0.3), p[1] + rnd(0.2, 1.6), p[2] + rnd(-0.3, 0.3)],
        v: [Math.cos(a) * s, rnd(-0.2, 2.6) * vy, Math.sin(a) * s],
        l: rnd(0.5, 1.25),
        s: rnd(0.08, 0.19),
        c: [1, 1, 1],
        d: 2.4,
        g: 0.8,
        sw: 9,
        sp: rnd(-5, 5),
      });
    }
  }
  puff(p, n = 6, s = 1, c = [0.2, 0.22, 0.28]) {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU + rnd(0.5);
      this.add({
        ty: T.SMOKE,
        p: [p[0] + Math.cos(a) * 0.2, p[1] + 0.1, p[2] + Math.sin(a) * 0.2],
        v: [Math.cos(a) * 1.6 * s, 0.35, Math.sin(a) * 1.6 * s],
        l: rnd(0.4, 0.8),
        s: 0.25 * s,
        gr: 0.8 * s,
        d: 2.6,
        c,
        a: 0.5,
      });
    }
  }
  splash(p, n = 8, s = 1) {
    for (let i = 0; i < n; i++) {
      const a = rnd(TAU),
        r = rnd(0.8, 2.6) * s;
      this.add({
        ty: T.SPARK,
        p: [p[0] + Math.cos(a) * 0.2, p[1] + 0.05, p[2] + Math.sin(a) * 0.2],
        v: [Math.cos(a) * r, rnd(1.4, 4) * s, Math.sin(a) * r],
        l: rnd(0.3, 0.6),
        s: rnd(0.03, 0.07),
        c: [0.45, 0.75, 0.85],
        g: 11,
      });
    }
  }
  petals(p, n = 10, s = 1) {
    for (let i = 0; i < n; i++) {
      const a = rnd(TAU),
        r = rnd(1, 4) * s;
      this.add({
        ty: T.PETAL,
        p: [p[0], p[1] + rnd(0, 1), p[2]],
        v: [Math.cos(a) * r, rnd(0.5, 4) * s, Math.sin(a) * r],
        l: rnd(1, 2.4),
        s: rnd(0.05, 0.11),
        c: [1.2, 0.04, 0.08],
        d: 1.5,
        g: 1.8,
        sw: 7,
      });
    }
  }
  drops(p, n, cb, col = [1.8, 1.5, 0.8]) {
    for (let i = 0; i < n; i++) {
      const a = rnd(TAU),
        s = rnd(1.5, 4);
      this.add({
        ty: T.NOTE,
        p,
        v: [Math.cos(a) * s, rnd(2, 5), Math.sin(a) * s],
        l: 4,
        s: 0.17,
        r: rnd(-0.3, 0.3),
        c: col,
        g: 9,
        d: 0.8,
        h: rnd(0.35, 0.7),
        cb,
      });
    }
  }
}
/** ribbon swept by the blade: five strings with notes on them, a bright edge, torn by age */
export class Trail {
  constructor(fx, n = 128, col = [1.3, 1.7, 2.7]) {
    this.n = n;
    this.pts = [];
    const g = new THREE.BufferGeometry();
    this.P = new Float32Array(n * 6);
    this.Uv = new Float32Array(n * 6);
    const a = new THREE.BufferAttribute(this.P, 3),
      b = new THREE.BufferAttribute(this.Uv, 3);
    a.setUsage(THREE.DynamicDrawUsage);
    b.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', a);
    g.setAttribute('k', b);
    const I = new Uint16Array((n - 1) * 6);
    g.setIndex(new THREE.BufferAttribute(I, 1).setUsage(THREE.DynamicDrawUsage));
    g.setDrawRange(0, 0);
    this.g = g;
    this.life = 0.3;
    this.s = 0;
    this.u = {
      uC: { value: new THREE.Vector3(...col) },
      uC2: { value: new THREE.Vector3(1.8, 0.1, 0.16) },
      uW: { value: 1 },
      uFx: { value: fx.tex },
    };
    this.m = new THREE.Mesh(
      g,
      material(
        `in vec3 k;out vec3 K;void main(){K=k;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
        `in vec3 K;uniform vec3 uC,uC2;uniform float uW;uniform sampler2D uFx;
     vec4 cell(float i,vec2 q){return texture(uFx,vec2(.75,.5)+(vec2(mod(i,4.),floor(i*.25))+clamp(q,.02,.98))*vec2(.0625,.125));}
     void main(){float x=clamp(K.x,0.,1.),age=clamp(K.y,0.,1.),s=K.z,f=1.-age;float n=fbm(vec2(s*3.2,x*5.)+7.),e=smoothstep(age*1.25-.12,age*1.25+.16,n*.9+.25*x),st=0.,bow=.014*sin(s*9.)*sin(x*3.14);
      for(int i=0;i<5;i++){float y=.38+float(i)*.115+bow*(float(i)-2.)*.8,w=fwidth(x)*.8;st+=smoothstep(.009+w,.004,abs(x-y))*(.6+.4*sin(s*23.+float(i)*2.1));}
      float u=s*1.55,c=floor(u),h=h12(vec2(c,3.)),y=(x-(.42+floor(h*7.)*.0575))/.42;vec4 t=cell(h<.34?1.:h<.6?2.:h<.85?0.:5.,vec2(fract(u)*1.05,1.-(y+.18)));float nt=smoothstep(.44,.56,t.b)*step(-.18,y)*step(y,.82)*step(.14,fract(h*7.31));
      float edge=smoothstep(.90,1.,x)*smoothstep(1.02,.985,x),body=pow(x,2.6)*f,ink=smoothstep(.25,.75,n)*smoothstep(.2,.8,x)*f;
      vec3 q=uC*(body*.24+st*.72*f)+mix(uC2,uC,.25)*edge*2.7*f+uC2*pow(max(0.,1.-abs(x-.5)*2.),2.)*.30*body+(uC*.8+vec3(.7))*nt*f*f*1.5;outC=vec4(q*e*uW,ink*e*.42);}`,
        this.u,
        {
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.CustomBlending,
          blendSrc: THREE.OneFactor,
          blendDst: THREE.OneMinusSrcAlphaFactor,
        },
      ),
    );
    this.m.frustumCulled = false;
    this.m.renderOrder = 10;
    fx.g.scene.add(this.m);
    fx.trails.push(this);
  }
  push(a, b, brk) {
    const l = this.pts[0];
    if (l && !brk) this.s += v.dist(b, l.b) * 0.5;
    this.pts.unshift({ a, b, t: 0, s: this.s, brk: !!brk });
    if (this.pts.length > this.n) this.pts.pop();
  }
  update(dt) {
    for (const p of this.pts) p.t += dt;
    while (this.pts.length && this.pts[this.pts.length - 1].t > this.life) this.pts.pop();
    let i = 0,
      c = 0;
    const I = this.g.index.array,
      n = this.pts.length;
    for (const p of this.pts) {
      const o = i * 6,
        k = p.t / this.life;
      this.P.set(p.a, o);
      this.P.set(p.b, o + 3);
      this.Uv.set([0, k, p.s, 1, k, p.s], o);
      if (i < n - 1 && !p.brk) {
        const j = i * 2;
        I[c++] = j;
        I[c++] = j + 1;
        I[c++] = j + 2;
        I[c++] = j + 1;
        I[c++] = j + 3;
        I[c++] = j + 2;
      }
      i++;
    }
    this.g.setDrawRange(0, c);
    this.m.visible = c > 0;
    if (c) {
      this.g.attributes.position.needsUpdate = true;
      this.g.attributes.k.needsUpdate = true;
      this.g.index.needsUpdate = true;
    }
  }
}
