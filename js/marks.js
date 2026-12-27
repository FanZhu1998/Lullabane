// The marks a blow leaves. Painted ones come from one sheet (tex/fx.webp): pen strokes over a stave, a rose window,
// engraved rays, a score written in a circle, cracks, thrown ink. Solid ones are cut from a single prism: glass, porcelain, wax.
import { THREE, U, material } from './gfx.js';
import { v, q, clamp, lerp, rnd, TAU, smooth, pick } from './mathx.js';
import { quad } from './level.js';
export const M = { STROKE: 0, STROKE2: 1, WINDOW: 2, GLORY: 3, CIRCLE: 4, CRACK: 5, INK: 6 };
export const S = { PORCELAIN: 0, GLASS: 1, WAX: 2, WOOD: 3, BRASS: 4 };
const dyn = (g, n, a, s) => {
  const b = new THREE.InstancedBufferAttribute(a, s);
  b.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute(n, b);
  return b;
};
/** the sheet: four grey planes one above the other become the four channels of one texture */
export async function sheet(im, half) {
  const W = half ? 1024 : 2048,
    H = W / 2,
    c = document.createElement('canvas');
  c.width = W;
  c.height = H * 4;
  const x = c.getContext('2d', { willReadFrequently: true });
  x.imageSmoothingQuality = 'high';
  x.drawImage(im, 0, 0, W, H * 4);
  const d = new Uint8Array(W * H * 4);
  for (let k = 0; k < 4; k++) {
    const s = x.getImageData(0, H * k, W, H).data;
    for (let i = 0, n = W * H * 4; i < n; i += 4) d[i + k] = s[i];
  }
  const t = new THREE.DataTexture(d, W, H, THREE.RGBAFormat);
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 2;
  t.needsUpdate = true;
  t.onUpdate = () => {
    t.image.data = null;
  };
  return t;
}
/* the panes of the window, and of the glass it breaks into */
const PANE = [
    [0.16, 0.36, 1.15],
    [0.42, 0.16, 0.85],
    [1.25, 0.62, 0.16],
    [0.1, 0.55, 0.62],
    [1.2, 0.05, 0.11],
  ],
  glsl3 = a => `vec3(${a.map(x => x.toFixed(3)).join(',')})`;
const PAL = `vec3 pane(float h){return h<.2?${glsl3(PANE[0])}:h<.4?${glsl3(PANE[1])}:h<.6?${glsl3(PANE[2])}:h<.8?${glsl3(PANE[3])}:${glsl3(PANE[4])};}`;
export class Stamps {
  constructor(gfx, tex, n = 72) {
    this.n = n;
    this.l = [];
    const g = quad();
    this.b = ['iA', 'iB', 'iC', 'iD', 'iE'].map(k => dyn(g, k, new Float32Array(n * 4), 4));
    g.instanceCount = 0;
    this.g = g;
    this.u = { uFx: { value: tex } };
    const cells = [
      [0, 0, 0.5, 0.25],
      [0, 0.25, 0.5, 0.25],
      [0.5, 0, 0.25, 0.5],
      [0.75, 0, 0.25, 0.5],
      [0, 0.5, 0.25, 0.5],
      [0.25, 0.5, 0.25, 0.5],
      [0.5, 0.5, 0.125, 0.25],
      [0.625, 0.5, 0.125, 0.25],
      [0.5, 0.75, 0.125, 0.25],
      [0.625, 0.75, 0.125, 0.25],
    ];
    const m = material(
      `in vec4 iA,iB,iC,iD,iE;out vec2 q_,uv_;out vec4 A_,B_;out float al;flat out int k_;const vec4 CELL[10]=vec4[10](${cells.map(c => `vec4(${c.map(x => x.toFixed(4)).join(',')})`).join(',')});
     void main(){int m=int(iE.w+.5);k_=int(iB.z+.5);vec4 R=CELL[k_];q_=position.xy;uv_=R.xy+(vec2(q_.x,-q_.y)*.494+.5)*R.zw;A_=iC;B_=iD;al=iB.w;float s=sin(iA.w),c=cos(iA.w);vec2 p=q_*iB.xy;p=vec2(c*p.x-s*p.y,s*p.x+c*p.y);
      if(m==0){vec4 w=viewMatrix*vec4(iA.xyz,1.);w.xy+=p;w.z+=.35;gl_Position=projectionMatrix*w;}
      else{vec3 w=iA.xyz;if(m==1){vec3 V=normalize(cameraPosition-w),a=normalize(iE.xyz+V*1e-3);a=normalize(a-V*dot(a,V)*.62);vec3 b=normalize(cross(V,a));w+=a*p.x+b*p.y+V*.35;}else w+=vec3(p.x,0.,p.y);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}}`,
      `
     uniform sampler2D uFx;in vec2 q_,uv_;in vec4 A_,B_;in float al;flat in int k_;${PAL}
     void main(){vec4 t=texture(uFx,uv_);float rv=A_.w,er=B_.w,seen=smoothstep(rv,rv-.10,t.g),front=smoothstep(.16,0.,abs(t.g-rv))*step(rv,1.15);vec3 c=vec3(0.);float a=0.;
      if(k_<2){float th=.5+er*.52,b=smoothstep(th-.05,th+.05,t.b)*seen,rim=smoothstep(.075,.0,abs(t.b-th-.015))*seen*step(.03,t.b),l=t.r*seen*smoothstep(er*1.2-.2,er*1.2,t.g+.001);
       a=b*.93;c=vec3(.010,.007,.014)*a+B_.rgb*(rim*.75+t.a*b*.16)*(1.-er*.6)+A_.rgb*(l*1.35+front*b*1.6);}
      else if(k_==2){float lead=t.r,on=seen*(1.-er);vec3 g=pane(t.a)*(t.b*t.b)*(1.-lead);front*=step(.3,t.b)+lead*step(.05,t.b);a=(lead*.95+(1.-lead)*.42*step(.02,t.b))*on;c=g*A_.rgb*(1.+front*2.2)*on+vec3(.02,.016,.022)*lead*on+B_.rgb*front*(.25+lead)*.8;}
      else if(k_<6){float l=t.r*seen*smoothstep(er*1.25-.25,er*1.25,t.g+.001);a=k_==5?l*.35:0.;c=A_.rgb*(l+t.b*.16*seen*(1.-er))+B_.rgb*front*(l*2.+t.b*.35);if(k_==5)c+=B_.rgb*t.a*t.a*front*.25;}
      else{float th=.5+er*.5,b=smoothstep(th-.07,th+.07,t.b)*seen;a=b*.96;c=B_.rgb*b+A_.rgb*(t.r*1.5+t.a*.32+smoothstep(.14,0.,abs(t.b-th))*.10)*b;}
      outC=vec4(c*al,a*al);}`,
      this.u,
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
    this.mesh.renderOrder = 11;
    gfx.scene.add(this.mesh);
  }
  /** c cell; p where; s [half length, half height]; ax axis it runs along (else it faces the lens; flat: lies on the ground);
   *  A light, B edge; rv seconds to draw itself; hold seconds before it starts to go; l life; from starting share of its size */
  add(o) {
    const L = this.l;
    if (L.length >= this.n) L.shift();
    const e = {
      z: o.c >= M.INK ? 0 : o.c < 2 ? 1 : o.c === M.WINDOW ? 2 : 3,
      t: -(o.wait || 0),
      r: 0,
      l: 0.4,
      rv: 0.07,
      hold: 0.15,
      from: 0.7,
      gt: 0.1,
      a: 1,
      A: [1, 1, 1],
      B: [1, 1, 1],
      ...o,
      p: o.p.slice(),
    };
    let i = L.length;
    while (i > 0 && L[i - 1].z > e.z) i--;
    L.splice(i, 0, e);
    return e;
  }
  update(dt) {
    const L = this.l;
    let n = 0;
    const [A, B, C, D, E] = this.b.map(x => x.array);
    for (let i = L.length - 1; i >= 0; i--) {
      const e = L[i];
      e.t += dt;
      if (e.t >= e.l) {
        if (e.end) e.end(e);
        L.splice(i, 1);
      }
    }
    for (const e of L) {
      if (e.t < 0) continue;
      const o = n * 4,
        k = 1 - Math.pow(1 - clamp(e.t / e.gt), 3),
        z = lerp(e.from, 1, k) * (1 + (e.gr || 0) * e.t);
      if (e.v) for (let j = 0; j < 3; j++) e.p[j] += e.v[j] * dt;
      A[o] = e.p[0];
      A[o + 1] = e.p[1];
      A[o + 2] = e.p[2];
      A[o + 3] = e.r + (e.sp || 0) * e.t;
      B[o] = e.s[0] * (e.ax ? 1 : z);
      B[o + 1] = e.s[1] * z;
      B[o + 2] = e.c;
      B[o + 3] = e.a * (1 - smooth(e.fade ?? e.l * 0.75, e.l, e.t));
      C[o] = e.A[0];
      C[o + 1] = e.A[1];
      C[o + 2] = e.A[2];
      C[o + 3] = 1.2 * (1 - Math.pow(1 - clamp(e.t / e.rv), 1.6));
      D[o] = e.B[0];
      D[o + 1] = e.B[1];
      D[o + 2] = e.B[2];
      D[o + 3] = smooth(e.hold, e.l, e.t);
      const x = e.ax || [0, 0, 0];
      E[o] = x[0];
      E[o + 1] = x[1];
      E[o + 2] = x[2];
      E[o + 3] = e.ax ? 1 : e.flat ? 2 : 0;
      n++;
    }
    this.g.instanceCount = n;
    this.mesh.visible = n > 0;
    if (n)
      for (const b of this.b) {
        b.clearUpdateRanges();
        b.addUpdateRange(0, n * 4);
        b.needsUpdate = true;
      }
  }
}
/** pieces with weight. Every piece is the same six-sided prism; its seed gives it an outline of its own */
export class Shards {
  constructor(gfx, n = 150) {
    const P = [],
      N = [],
      I = [],
      ring = 6;
    for (const s of [1, -1]) {
      const b = P.length / 3;
      P.push(0, 0, s);
      N.push(0, 0, s);
      for (let i = 0; i < ring; i++) {
        P.push(i, 1, s);
        N.push(0, 0, s);
      }
      for (let i = 0; i < ring; i++) {
        const a = b + 1 + i,
          c = b + 1 + ((i + 1) % ring);
        I.push(b, s > 0 ? a : c, s > 0 ? c : a);
      }
    }
    {
      const b = P.length / 3;
      for (let i = 0; i < ring; i++)
        for (const s of [1, -1]) {
          P.push(i, 1, s);
          N.push(1, 0, 0);
        }
      for (let i = 0; i < ring; i++) {
        const a = b + i * 2,
          c = b + ((i + 1) % ring) * 2;
        I.push(a, a + 1, c, a + 1, c + 1, c);
      }
    }
    const vs = `in vec4 iP,iQ,iC,iS;out vec3 w,n,o_;out vec4 C;out float rr;flat out int K;vec3 rq(vec4 q,vec3 p){vec3 t=2.*cross(q.xyz,p);return p+q.w*t+cross(q.xyz,t);}float h1(float x){return fract(sin(x*91.345)*47453.5);}
     void main(){K=int(iS.y+.5);C=iC;float sd=iS.x*97.,i=position.x,a=(i+.75*h1(sd+i))*1.0472,r=position.y*(.50+.50*h1(sd*3.1+i));vec2 e=vec2(cos(a)*iS.z,sin(a)/iS.z)*r;float cv=K==0?.34:K==2?.10:K==1?.0:.06,th=K==1?.035:K==0?.07:K==2?.24:.13;vec3 p=vec3(e,position.z*th*(K==2?1.-.4*position.y:1.)+cv*dot(e,e));
      vec3 m=normal.z!=0.?normalize(vec3(-2.*cv*e*normal.z,normal.z)):normalize(vec3(cos(a),sin(a),0.));o_=p;rr=position.y;w=iP.xyz+rq(iQ,p)*iP.w;n=rq(iQ,m);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
    const fs = `in vec3 w,n,o_;in vec4 C;in float rr;flat in int K;
     void main(){vec3 N=normalize(n),V=normalize(cameraPosition-w);if(dot(N,V)<0.)N=-N;float nv=clamp(dot(N,V),.05,1.),fr=pow(1.-nv,5.);vec3 al=C.rgb,dif=uSunC*(max(0.,dot(N,uSun))*.8+.15)+mix(uAmbB,uAmbT,N.y*.5+.5)*1.6,sp=vec3(0.);vec3 H=normalize(V+uSun);float g=K==0?90.:K==1?140.:K==2?24.:K==4?50.:18.;sp=uSunC*pow(max(0.,dot(N,H)),g)*(K==3?.4:K==1?9.:5.);
      for(int i=0;i<3;i++){vec3 L=uPL[i].xyz-w;float r=uPL[i].w,q=dot(L,L);if(q>r*r)continue;float k=1.-q/(r*r);k*=k;L*=inversesqrt(q);vec3 c=uPC[i]*k/(1.+q*.35);dif+=c*(max(0.,dot(N,L))*.8+.2);sp+=c*pow(max(0.,dot(N,normalize(V+L))),g*.6)*(K==3?.3:4.);}
      vec3 rf=textureLod(uEnvA,reflect(-V,N),K==1?0.:K==0?1.:2.5).rgb*uEnvK,c;float a=1.;
      if(K==0){float ln=smoothstep(.10,.03,abs(vn(o_.xy*3.4+C.a*31.)-.5))*step(.35,vn(o_.xy*1.3+C.a*7.));al=mix(al,vec3(.05,.10,.34),ln*.8*step(0.,o_.z-.2*dot(o_.xy,o_.xy)));c=al*dif+rf*(.05+.7*fr)*1.4+sp*.5;}
      else if(K==1){float ld=smoothstep(.84,.90,rr);c=mix(C.rgb*(.30+dif*.75)+rf*(.10+.9*fr)*1.6+sp,vec3(.02,.018,.022)+sp*.3+rf*.10,ld);a=mix(.55,1.,ld);}
      else if(K==2)c=al*(dif+vec3(1.,.55,.22)*.18)+sp*.25;
      else if(K==4)c=al*(dif*.35+rf*1.9)+al*sp;
      else c=al*dif+sp*.2+rf*.03;
      c*=1.-uReq*.15;a*=clamp(C.a*4.,0.,1.);outC=vec4(fogit(c,w)*a,a);}`;
    this.sets = [0, 1].map(k => {
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
      g.setIndex(I);
      const b = ['iP', 'iQ', 'iC', 'iS'].map(x => dyn(g, x, new Float32Array(n * 4), 4));
      g.instanceCount = 0;
      const m = new THREE.Mesh(
        g,
        material(
          vs,
          fs,
          {},
          {
            side: THREE.DoubleSide,
            transparent: !!k,
            depthWrite: !k,
            blending: k ? THREE.CustomBlending : THREE.NoBlending,
            blendSrc: THREE.OneFactor,
            blendDst: THREE.OneMinusSrcAlphaFactor,
          },
        ),
      );
      m.frustumCulled = false;
      m.renderOrder = k ? 8 : 2;
      gfx.scene.add(m);
      return { g, b, m };
    });
    this.n = n;
    this.l = [];
  }
  add(o) {
    if (this.l.length >= this.n) this.l.shift();
    const e = {
      t: 0,
      l: 1.1,
      s: 0.08,
      k: 0,
      c: [1, 1, 1],
      g: 13,
      d: 0.4,
      as: rnd(0.8, 1.3),
      sd: Math.random(),
      Q: q.axis(v.norm([rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)]), rnd(TAU)),
      w: [rnd(-9, 9), rnd(-9, 9), rnd(-9, 9)],
      ...o,
      p: o.p.slice(),
      v: (o.v || [0, 0, 0]).slice(),
    };
    this.l.push(e);
    return e;
  }
  update(dt) {
    const L = this.l;
    for (let i = L.length - 1; i >= 0; i--) {
      const e = L[i];
      e.t += dt;
      if (e.t >= e.l) L.splice(i, 1);
    }
    const n = [0, 0];
    const f = Math.exp(-dt);
    for (const e of L) {
      if (!e.still) {
        const d = Math.pow(f, e.d);
        e.v[0] *= d;
        e.v[2] *= d;
        e.v[1] = e.v[1] * d - e.g * dt;
        for (let j = 0; j < 3; j++) e.p[j] += e.v[j] * dt;
        const W = Math.hypot(e.w[0], e.w[1], e.w[2]);
        if (W > 0.1) e.Q = q.mul(q.axis([e.w[0] / W, e.w[1] / W, e.w[2] / W], W * dt), e.Q);
        if (e.fl !== undefined && e.p[1] < e.fl + e.s * 0.3) {
          e.p[1] = e.fl + e.s * 0.3;
          if (e.v[1] < -1.2) {
            e.v[1] *= -0.34;
            e.v[0] *= 0.55;
            e.v[2] *= 0.55;
            for (let j = 0; j < 3; j++) e.w[j] *= 0.5;
            if (e.tick) {
              e.tick(e);
              e.tick = null;
            }
          } else {
            e.v[1] = 0;
            e.v[0] *= 0.8;
            e.v[2] *= 0.8;
            for (let j = 0; j < 3; j++) e.w[j] *= 0.7;
            if (Math.hypot(...e.v) < 0.1) e.still = true;
          }
        }
      }
      const z = e.k === 1 ? 1 : 0,
        S_ = this.sets[z],
        o = n[z]++ * 4,
        k = e.t / e.l,
        sz = e.s * Math.min(1, e.t / 0.03 + 0.3) * (k > 0.72 && z === 0 ? 1 - (k - 0.72) / 0.28 : 1),
        a = z ? clamp((1 - k) * 2.2) : e.sd;
      S_.b[0].array.set([e.p[0], e.p[1], e.p[2], sz], o);
      S_.b[1].array.set(e.Q, o);
      S_.b[2].array.set([e.c[0], e.c[1], e.c[2], z ? a : 0.25 + a * 0.75], o);
      S_.b[3].array.set([e.sd, e.k, e.as, 0], o);
    }
    this.sets.forEach((s, z) => {
      s.g.instanceCount = n[z];
      s.m.visible = n[z] > 0;
      if (n[z])
        for (const b of s.b) {
          b.clearUpdateRanges();
          b.addUpdateRange(0, n[z] * 4);
          b.needsUpdate = true;
        }
    });
  }
}
// ---------------------------------------------------------------- what a blow looks like
const MOON = { line: [1.35, 1.7, 2.5], edge: [1.9, 0.05, 0.11], glow: [0.62, 0.78, 1.5], lt: [0.6, 0.75, 1.2] },
  BLOOD = { line: [3.4, 0.5, 0.5], edge: [2.6, 0.05, 0.1], glow: [1.6, 0.12, 0.16], lt: [1.3, 0.2, 0.24] };
const across = (d, a) => {
    const s = Math.sin(a),
      c = Math.cos(a);
    return [d[0] * c + d[2] * s, d[1], -d[0] * s + d[2] * c];
  },
  jig = (p, k) => [p[0] + rnd(-k, k), p[1] + rnd(-k, k), p[2] + rnd(-k, k)];
/** spray: a direction near d, opened by k */
const spray = (d, k, s, up = 0) => {
  const a = v.norm([d[0] + rnd(-k, k), d[1] + rnd(-k, k), d[2] + rnd(-k, k)]);
  return [a[0] * s, a[1] * s + up, a[2] * s];
};
export class Marks {
  constructor(fx, T) {
    this.fx = fx;
    this.T = T;
  }
  bind(tex) {
    this.st = new Stamps(this.fx.g, tex);
    this.sh = new Shards(this.fx.g);
  }
  update(dt) {
    this.st?.update(dt);
    this.sh?.update(dt);
  }
  clear() {
    if (this.st) {
      this.st.l.length = 0;
      this.sh.l.length = 0;
    }
  }
  /** edge meets body. at where, sw the way the edge travelled, d the way the body is thrown, mat what it is made of, k 0 light 1 heavy */
  contact(o) {
    const { fx, st, T } = this,
      { at, sw, d, k, mat, red, dead, thrust, n = 0 } = o;
    if (!st) return;
    const C = red ? BLOOD : MOON,
      big = k || dead,
      z = k ? 1.35 : 1,
      fl = o.fl ?? at[1] - 1.2;
    // the stroke: a line of music written across the wound, then eaten away
    const flip = Math.random() < 0.5 ? -1 : 1;
    if (thrust) {
    } else
      st.add({
        c: k ? M.STROKE2 : M.STROKE,
        p: v.add(at, v.mul(sw, 0.3 * z)),
        ax: v.norm(v.add(sw, [0, rnd(-0.12, 0.12), 0])),
        s: [1.22 * z, 0.34 * z * flip],
        l: k ? 0.54 : 0.34,
        rv: k ? 0.085 : 0.06,
        hold: k ? 0.17 : 0.1,
        A: k ? v.mul(C.line, 0.7) : C.line,
        B: C.edge,
        from: 0.5,
        gt: 0.07,
      });
    // light: engraved rays for a cut, a rose window for the blow that ends a phrase
    if (big) this.rose(at, z * (o.boss ? 1.25 : 1) * (dead && !k ? 0.8 : 1), v.add(v.mul(sw, 2.4), v.mul(d, 1.6)), red);
    st.add({
      c: M.GLORY,
      p: at,
      s: [0.62 * z * (thrust ? 1.25 : 1), 0.62 * z * (thrust ? 1.25 : 1)],
      r: rnd(TAU),
      l: 0.24 + 0.1 * k,
      rv: 0.05,
      hold: 0.07,
      A: v.mul(C.glow, big ? 0.8 : 1.0),
      B: v.mul(C.line, 0.45),
      from: 0.35,
      gt: 0.12,
      sp: rnd(-0.8, 0.8),
    });
    fx.add({ ty: T.GLOW, p: at, s: 0.34 * z, l: 0.09, c: v.mul(C.glow, 1.3), a: 0.7, fi: 0.01, gr: 2 });
    fx.light(at, C.lt, big ? 6.5 : 3.4, big ? 8.5 : 6.5, big ? 0.26 : 0.17);
    // ink, thrown the way the edge was going
    for (let i = 0; i < (big ? 3 : 2); i++) {
      const a = across(sw, rnd(-0.6, 0.6)),
        s = rnd(0.42, 0.66) * z;
      st.add({
        c: M.INK + ((Math.random() * 4) | 0),
        p: v.add(at, v.mul(a, s * 0.82)),
        ax: a,
        s: [s, s * (Math.random() < 0.5 ? 1 : -1)],
        l: rnd(0.42, 0.62),
        rv: 0.1,
        hold: 0.16,
        A: i ? [0.55, 0.68, 1.15] : [1.5, 0.16, 0.22],
        B: i ? [0.012, 0.009, 0.016] : [0.11, 0.002, 0.008],
        from: 0.8,
        v: [a[0] * 1.5, -0.5, a[2] * 1.5],
      });
    }
    for (let i = 0; i < (big ? 12 : 6); i++)
      fx.add({
        ty: T.DROP,
        p: jig(at, 0.06),
        v: spray(sw, 0.7, rnd(3, 9), rnd(0.5, 2.4)),
        l: rnd(0.35, 0.75),
        s: rnd(0.012, 0.036) * z,
        c: i % 3 ? [0.02, 0.015, 0.028] : [0.3, 0.006, 0.02],
        g: 13,
        d: 0.6,
        st: 1.2,
        fl,
      });
    // sparks along the line, notes shaken loose
    for (let i = 0; i < (big ? 14 : 7); i++)
      fx.add({
        ty: T.SPARK,
        p: at,
        v: spray(sw, 0.8, rnd(5, 13) * z, 1),
        l: rnd(0.12, 0.3),
        s: rnd(0.035, 0.08),
        c: i % 4 ? C.line : C.edge,
        g: 7,
        d: 3.2,
        fi: 0.01,
      });
    for (let i = 0; i < (big ? 5 : 2); i++)
      fx.add({
        ty: T.NOTE,
        p: jig(at, 0.18),
        v: v.add(spray(sw, 0.8, rnd(1, 3)), [0, rnd(1.2, 2.6), 0]),
        l: rnd(0.7, 1.2),
        s: rnd(0.12, 0.2) * z,
        r: rnd(-0.5, 0.5),
        sp: rnd(-1.5, 1.5),
        c: C.glow.map(x => x * 1.5),
        d: 2.2,
        g: -0.6,
      });
    this.debris(mat, at, sw, d, big ? 1 : 0, fl, o);
  }
  /** what comes off it */
  debris(mat, at, sw, d, k, fl, o = {}) {
    const { fx, st, sh, T } = this,
      dir = v.norm(v.add(v.mul(sw, 0.7), d)),
      n = k ? 2 : 1;
    if (mat === 'porcelain') {
      st.add({
        c: M.CRACK,
        p: at,
        s: [0.5 + 0.22 * k, 0.5 + 0.22 * k],
        r: rnd(TAU),
        l: 0.34,
        rv: 0.07,
        hold: 0.12,
        A: [1.5, 1.45, 1.4],
        B: [1.6, 1.9, 2.6],
        from: 0.6,
      });
      for (let i = 0; i < 6 * n; i++)
        sh.add({
          p: jig(at, 0.1),
          v: spray(dir, 0.8, rnd(1.5, 5.5), rnd(1, 3.4)),
          s: rnd(0.035, 0.1),
          k: S.PORCELAIN,
          c: [0.86, 0.84, 0.82],
          l: rnd(0.9, 1.6),
          fl,
        });
      for (let i = 0; i < 2 * n; i++)
        fx.add({
          ty: T.PETAL,
          p: jig(at, 0.15),
          v: spray(dir, 0.9, rnd(1, 3), 1.4),
          l: rnd(0.8, 1.5),
          s: rnd(0.05, 0.085),
          c: [0.1, 0.06, 0.12],
          g: 2.4,
          d: 1.8,
          sw: 5,
          sp: rnd(-4, 4),
        });
    } else if (mat === 'wax') {
      for (let i = 0; i < 9 * n; i++)
        fx.add({
          ty: T.DROP,
          p: jig(at, 0.08),
          v: spray(dir, 0.9, rnd(1.5, 5), rnd(1, 3.6)),
          l: rnd(0.5, 1.0),
          s: rnd(0.018, 0.048),
          c: [0.95, 0.72, 0.42],
          g: 12,
          d: 0.5,
          st: 0.9,
          fl,
          hot: 1,
        });
      for (let i = 0; i < 3 * n; i++)
        sh.add({
          p: jig(at, 0.1),
          v: spray(dir, 0.8, rnd(1.5, 4.5), rnd(1, 3)),
          s: rnd(0.035, 0.075),
          k: S.WAX,
          c: [0.92, 0.76, 0.5],
          l: rnd(0.8, 1.4),
          fl,
        });
      for (let i = 0; i < 5 * n; i++)
        fx.add({
          ty: T.SPARK,
          p: jig(at, 0.1),
          v: spray(dir, 1, rnd(1, 4), rnd(1, 3)),
          l: rnd(0.4, 0.9),
          s: rnd(0.03, 0.06),
          c: [3.2, 1.3, 0.35],
          g: -1,
          d: 2,
          sw: 8,
        });
      fx.add({ ty: T.GLOW, p: at, l: 0.28, s: 0.5, c: [1.3, 0.5, 0.14], a: 0.8, fi: 0.01 });
    } else if (mat === 'paper') {
      for (let i = 0; i < 4 * n; i++)
        fx.add({
          ty: T.PAGE,
          p: jig(at, 0.15),
          v: spray(dir, 1, rnd(1.5, 4.5), rnd(0.5, 2.5)),
          l: rnd(0.8, 1.7),
          s: rnd(0.07, 0.15),
          c: [1, 1, 1],
          d: 2.4,
          g: 1.2,
          sw: 7,
          sp: rnd(-6, 6),
        });
      for (let i = 0; i < 4 * n; i++)
        fx.add({
          ty: T.FEATHER,
          p: jig(at, 0.15),
          v: spray(dir, 1, rnd(1.5, 4), rnd(0.5, 2.5)),
          l: rnd(1, 2),
          s: rnd(0.08, 0.15),
          c: [0.1, 0.1, 0.14],
          d: 2.6,
          g: 1.1,
          sw: 7,
          sp: rnd(-3, 3),
        });
    } else if (mat === 'wood') {
      for (let i = 0; i < 6 * n; i++)
        fx.add({
          ty: T.LEAF,
          p: jig(at, 0.2),
          v: spray(dir, 1, rnd(2, 5), rnd(0.5, 3)),
          l: rnd(0.9, 1.7),
          s: rnd(0.06, 0.12),
          c: [0.1, 0.15, 0.1],
          d: 1.9,
          g: 2.2,
          sw: 6,
          sp: rnd(-6, 6),
        });
      for (let i = 0; i < 7 * n; i++)
        fx.add({
          ty: T.PETAL,
          p: jig(at, 0.2),
          v: spray(dir, 1, rnd(2, 5), rnd(0.5, 3)),
          l: rnd(0.9, 1.8),
          s: rnd(0.06, 0.1),
          c: [1.3, 0.03, 0.08],
          d: 1.8,
          g: 2,
          sw: 6,
          sp: rnd(-5, 5),
        });
      for (let i = 0; i < 4 * n; i++)
        sh.add({
          p: jig(at, 0.12),
          v: spray(dir, 0.8, rnd(2, 6), rnd(1, 3)),
          s: rnd(0.04, 0.1),
          as: rnd(1.9, 2.8),
          k: S.WOOD,
          c: [0.085, 0.055, 0.05],
          l: rnd(0.8, 1.3),
          fl,
        });
    } else {
      for (let i = 0; i < 8 * n; i++)
        fx.add({
          ty: T.DROP,
          p: jig(at, 0.1),
          v: spray(dir, 0.9, rnd(1.5, 5.5), rnd(1, 3.4)),
          l: rnd(0.5, 0.95),
          s: rnd(0.018, 0.045),
          c: [0.012, 0.016, 0.028],
          g: 12,
          d: 0.5,
          st: 0.8,
          fl,
        });
      for (let i = 0; i < 3 * n; i++)
        fx.add({
          ty: T.PETAL,
          p: jig(at, 0.15),
          v: spray(dir, 1, rnd(1.5, 4), rnd(0.5, 2.5)),
          l: rnd(0.9, 1.6),
          s: rnd(0.05, 0.09),
          c: [1.2, 0.03, 0.07],
          d: 1.8,
          g: 2,
          sw: 6,
          sp: rnd(-5, 5),
        });
    }
    if (o.bits === 'clock') {
      for (let i = 0; i < 2 * n; i++)
        fx.add({
          ty: T.GEAR,
          p: jig(at, 0.12),
          v: spray(dir, 0.9, rnd(2, 5), rnd(1.5, 3.5)),
          l: rnd(0.9, 1.5),
          s: rnd(0.05, 0.11),
          c: [0.62, 0.42, 0.2],
          g: 11,
          d: 0.5,
          sp: rnd(-9, 9),
          fl,
        });
      fx.add({
        ty: T.SPRING,
        p: at,
        v: spray(dir, 0.9, rnd(2, 4), 3),
        l: 1.1,
        s: rnd(0.07, 0.11),
        c: [0.55, 0.52, 0.5],
        g: 9,
        d: 0.6,
        sp: rnd(-8, 8),
        fl,
      });
    }
    if (o.bits === 'pipe')
      for (let i = 0; i < 2 * n; i++)
        sh.add({
          p: jig(at, 0.12),
          v: spray(dir, 0.9, rnd(2, 5), rnd(1, 3)),
          s: rnd(0.03, 0.07),
          as: rnd(1.3, 2),
          k: S.BRASS,
          c: [0.78, 0.56, 0.28],
          l: rnd(0.9, 1.4),
          fl,
        });
    if (o.bits === 'moth')
      for (let i = 0; i < 3 * n; i++)
        fx.add({
          ty: T.MOTH,
          p: jig(at, 0.2),
          v: spray(dir, 1, rnd(1, 3), rnd(1, 3)),
          l: rnd(0.9, 1.8),
          s: rnd(0.06, 0.11),
          c: [0.55, 0.52, 0.6],
          d: 1.6,
          sw: 14,
        });
  }
  /** a window lights for an instant and breaks: its panes fly on as glass */
  rose(p, z = 1, push = [0, 0, 0], red) {
    const { st, sh, fx, T } = this,
      R = 0.8 * z,
      r0 = rnd(TAU),
      A = red ? [1.5, 0.35, 0.4] : [1, 1, 1],
      g = fx.g.cam;
    st.add({
      c: M.WINDOW,
      p,
      s: [R, R],
      r: r0,
      l: 0.17,
      rv: 0.1,
      hold: 0.15,
      fade: 0.15,
      from: 0.55,
      gt: 0.1,
      A: v.mul(A, 1.7),
      B: [1.6, 1.7, 2.2],
      end: () => {
        fx.snd?.('glass' + (z > 1.2 ? 1 : 2), { vol: Math.min(0.8, 0.34 * z), rate: rnd(0.94, 1.1) / Math.pow(z, 0.15) });
        const m = g.matrixWorld.elements,
          X = [m[0], m[1], m[2]],
          Y = [m[4], m[5], m[6]],
          Z = [m[8], m[9], m[10]],
          put = (r, a, s, c) => {
            const x = Math.cos(a + r0) * r,
              y = Math.sin(a + r0) * r,
              o = v.add(v.mul(X, x), v.mul(Y, y)),
              out = v.mul(o, 1 / Math.max(0.1, r));
            sh.add({
              p: v.add(v.add(p, o), v.mul(Z, 0.3)),
              v: v.add(v.add(v.mul(out, rnd(1.2, 3.4)), v.mul(push, rnd(0.4, 1))), v.add(v.mul(Z, rnd(-0.5, 1.4)), [0, rnd(0.4, 2), 0])),
              s,
              k: S.GLASS,
              c: v.mul(PANE[c], red ? 1.2 : 1.5),
              l: rnd(0.55, 1.05),
              g: 8,
              d: 1.4,
              fl: undefined,
              w: [rnd(-11, 11), rnd(-11, 11), rnd(-11, 11)],
            });
          };
        for (let i = 0; i < 12; i++) {
          const a = ((i + 0.5) / 12) * TAU;
          put(R * 0.6, a, R * 0.14, i % 2 ? 2 : 4);
          if (i % 2) put(R * 0.8, a + 0.26, R * 0.13, i % 4 === 1 ? 4 : 0);
          else put(R * 0.42, a, R * 0.12, 1);
        }
        put(0, 0, R * 0.16, 4);
        for (let i = 0; i < 10; i++)
          fx.add({
            ty: T.SPARK,
            p,
            v: v.add(v.add(v.mul(X, rnd(-6, 6)), v.mul(Y, rnd(-6, 6))), push),
            l: rnd(0.15, 0.35),
            s: rnd(0.04, 0.08),
            c: red ? BLOOD.line : MOON.line,
            d: 3,
            g: 5,
          });
      },
    });
  }
  /** a thrust: five strings drawn to a point */
  lance(p, d, len, red) {
    const C = red ? BLOOD : MOON;
    for (const s of [1, -1])
      this.st.add({
        c: M.STROKE,
        p,
        ax: d,
        s: [len / 2, 0.17 * s],
        l: 0.22,
        rv: 0.045,
        hold: 0.06,
        A: v.mul(C.line, 0.42),
        B: v.mul(C.edge, 0.6),
        from: 1.6,
        gt: 0.1,
      });
  }
  /** the last chord brought down on the floor: a score writes itself in a ring, the ground cracks, the page lifts */
  chord(p, yaw, red, z = 1) {
    const { fx, st, T } = this,
      C = red ? BLOOD : MOON,
      g = [p[0], p[1] + 0.06, p[2]];
    st.add({
      c: M.CIRCLE,
      p: g,
      s: [2.15 * z, 2.15 * z],
      flat: true,
      r: rnd(TAU),
      l: 1.05,
      rv: 0.3,
      hold: 0.5,
      A: v.mul(C.glow, 1.25),
      B: C.line,
      from: 0.72,
      gt: 0.32,
      sp: 0.25,
    });
    st.add({
      c: M.CRACK,
      p: [g[0], g[1] + 0.01, g[2]],
      s: [1.75 * z, 1.75 * z],
      flat: true,
      r: rnd(TAU),
      l: 1.2,
      rv: 0.1,
      hold: 0.35,
      A: red ? [2.4, 0.12, 0.16] : [1.5, 0.1, 0.16],
      B: C.line,
      from: 0.8,
    });
    fx.ring(p, 0.25, 2.7 * z, 0.95 * z, 0.42, C.glow, 1.25);
    fx.puff(p, 10, 1.15 * z);
    fx.light(v.add(p, [0, 0.8, 0]), C.lt, 6, 9 * z, 0.32);
    for (let i = 0; i < 11 * z; i++) {
      const a = (i / 11) * TAU + rnd(0.3),
        r = rnd(0.5, 1.7) * z;
      fx.add({
        ty: i % 3 ? T.NOTE : T.PAGE,
        p: [p[0] + Math.cos(a) * r, p[1] + 0.1, p[2] + Math.sin(a) * r],
        v: [Math.cos(a) * rnd(0.2, 1.2), rnd(2, 4.6), Math.sin(a) * rnd(0.2, 1.2)],
        l: rnd(0.7, 1.3),
        s: rnd(0.11, 0.2),
        r: rnd(-0.4, 0.4),
        sp: rnd(-2, 2),
        c: i % 3 ? C.glow.map(x => x * 1.3) : [1, 1, 1],
        d: 2,
        g: 1.5,
        wait: 0,
      });
    }
    for (let i = 0; i < 9; i++) {
      const a = rnd(TAU),
        s = rnd(2, 5) * z;
      fx.add({
        ty: T.PETAL,
        p: [p[0] + Math.cos(a) * 0.4, p[1] + 0.1, p[2] + Math.sin(a) * 0.4],
        v: [Math.cos(a) * s, rnd(1, 3.5), Math.sin(a) * s],
        l: rnd(1, 1.8),
        s: rnd(0.05, 0.09),
        c: [1.2, 0.04, 0.08],
        d: 2,
        g: 2,
        sw: 6,
        sp: rnd(-4, 4),
      });
    }
  }
  /** a moth, or a note cut out of the air: a small bright flower */
  touch(p, c = [0.62, 0.78, 1.5], s = 0.34) {
    const { fx, st, T } = this;
    st.add({ c: M.GLORY, p, s: [s, s], r: rnd(TAU), l: 0.26, rv: 0.05, hold: 0.08, A: c, B: v.mul(c, 0.8), from: 0.3, sp: rnd(-1, 1) });
    for (let i = 0; i < 3; i++)
      fx.add({
        ty: T.NOTE,
        p: jig(p, 0.1),
        v: [rnd(-1.4, 1.4), rnd(0.6, 2.4), rnd(-1.4, 1.4)],
        l: rnd(0.5, 0.9),
        s: rnd(0.08, 0.13),
        r: rnd(-0.5, 0.5),
        sp: rnd(-2, 2),
        c: v.mul(c, 1.4),
        d: 2,
        g: -0.4,
      });
    fx.light(p, c, 1.8, 4, 0.14);
  }
  /** steel on something that will not be cut */
  clash(p, d) {
    const { fx, st, T } = this;
    st.add({ c: M.GLORY, p, s: [0.55, 0.55], r: rnd(TAU), l: 0.24, rv: 0.04, hold: 0.06, A: [2.4, 1.6, 0.7], B: [3, 2.6, 1.8], from: 0.3 });
    fx.add({ ty: T.STAR, p, s: 0.7, l: 0.14, c: [3, 2.2, 1] });
    for (let i = 0; i < 14; i++)
      fx.add({ ty: T.SPARK, p, v: spray(v.mul(d, -1), 1.2, rnd(4, 10), 2), l: rnd(0.2, 0.45), s: rnd(0.04, 0.08), c: [3, 1.9, 0.8], g: 10, d: 1 });
    fx.light(p, [1.2, 0.85, 0.4], 4, 6, 0.16);
  }
  /** she is hurt: a string snaps */
  wound(p, d) {
    const { fx, st, T } = this;
    for (let i = 0; i < 3; i++) {
      const a = across(d, rnd(-0.7, 0.7)),
        s = rnd(0.45, 0.7);
      st.add({
        c: M.INK + ((Math.random() * 4) | 0),
        p: v.add(p, v.mul(a, s * 0.8)),
        ax: a,
        s: [s, s],
        l: 0.6,
        rv: 0.1,
        hold: 0.16,
        A: [1.3, 0.2, 0.24],
        B: [0.2, 0.004, 0.012],
        v: [a[0] * 1.4, -0.6, a[2] * 1.4],
      });
    }
    const sd = v.norm([-d[2], rnd(-0.5, 0.5), d[0]]);
    st.add({ c: M.STROKE, p, ax: sd, s: [1.15, 0.34], l: 0.42, rv: 0.05, hold: 0.1, A: [2.6, 0.5, 0.5], B: [2.2, 0.05, 0.1] });
    fx.petals(p, 14, 0.9);
    for (let i = 0; i < 9; i++)
      fx.add({ ty: T.DROP, p, v: spray(d, 0.7, rnd(2, 6), rnd(1, 3)), l: rnd(0.4, 0.8), s: rnd(0.015, 0.04), c: [0.28, 0.005, 0.018], g: 12, st: 1 });
  }
  /** air moved by a step or a swing */
  gust(p, yaw, k = 1) {
    const { fx, T } = this,
      f = [Math.sin(yaw), 0, Math.cos(yaw)];
    for (let i = 0; i < 3; i++)
      fx.add({
        ty: T.PETAL,
        p: [p[0] + rnd(-0.5, 0.5), p[1] + 0.08, p[2] + rnd(-0.5, 0.5)],
        v: [f[0] * rnd(1, 4) * k + rnd(-1, 1), rnd(0.6, 2) * k, f[2] * rnd(1, 4) * k + rnd(-1, 1)],
        l: rnd(0.7, 1.3),
        s: rnd(0.04, 0.07),
        c: [1.0, 0.03, 0.06],
        d: 2.2,
        g: 1.8,
        sw: 6,
        sp: rnd(-4, 4),
      });
    fx.puff([p[0] - f[0] * 0.3, p[1], p[2] - f[2] * 0.3], 3, 0.45 * k, [0.12, 0.13, 0.17]);
  }
}
