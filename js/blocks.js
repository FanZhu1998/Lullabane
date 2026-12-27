// Many boxes that can each move: keys, slabs, pews. One draw call, textured from the movement's own set.
import { THREE, U, material } from './gfx.js';
export class Blocks {
  constructor(parent, n) {
    const b = new THREE.BoxGeometry(2, 2, 2, 1, 1, 1),
      g = (this.g = new THREE.InstancedBufferGeometry());
    g.index = b.index;
    for (const k of ['position', 'normal', 'uv']) g.setAttribute(k, b.attributes[k]);
    this.n = 0;
    this.max = n;
    this.A = new Float32Array(n * 4);
    this.B = new Float32Array(n * 4);
    this.C = new Float32Array(n * 4);
    this.D = new Float32Array(n * 4);
    for (const [k, a] of [
      ['iA', this.A],
      ['iB', this.B],
      ['iC', this.C],
      ['iD', this.D],
    ])
      g.setAttribute(k, new THREE.InstancedBufferAttribute(a, 4).setUsage(THREE.DynamicDrawUsage));
    g.instanceCount = 0;
    const V = `in vec4 iA,iB,iC,iD;vec3 pl(vec3 p,out vec3 nn){vec3 q=p*iB.xyz;float c=cos(iC.w),s=sin(iC.w),a=cos(iD.x),b=sin(iD.x),e=cos(iD.y),f=sin(iD.y);vec3 m=normal;q=vec3(e*q.x-f*q.y,f*q.x+e*q.y,q.z);m=vec3(e*m.x-f*m.y,f*m.x+e*m.y,m.z);q=vec3(q.x,a*q.y-b*q.z,b*q.y+a*q.z);m=vec3(m.x,a*m.y-b*m.z,b*m.y+a*m.z);nn=vec3(c*m.x+s*m.z,m.y,-s*m.x+c*m.z);return vec3(c*q.x+s*q.z,q.y,-s*q.x+c*q.z)+iA.xyz;}`;
    const m = material(
      V +
        `out vec3 w,n;out vec2 vUv;out vec3 T;flat out float L;out float G,E;void main(){w=pl(position,n);vec3 h=iB.xyz;vec3 an=abs(normal);vUv=an.y>.5?position.xz*h.xz:an.x>.5?vec2(position.z*h.z,-position.y*h.y):vec2(position.x*h.x,-position.y*h.y);vUv*=iD.z;T=iC.rgb;L=iB.w;G=iA.w;E=position.y;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
      `in vec3 w,n;in vec2 vUv;in vec3 T;flat in float L;in float G,E;void main(){vec3 g=normalize(n);vec3 t=texture(uTexC,vec3(vUv,L)).rgb;vec4 m=texture(uTexN,vec3(vUv,L));Surf s=surf(t*T,perturb(g,w,vUv,m.rg,1.),m.b*(1.-.35*uWet),smoothstep(.46,.54,m.a),.55+.45*smoothstep(-1.,1.,E));s.keen=-1.;s.clear=.45;if(uMirP.y>.01&&g.y>.9){s.still=uMirP.y*smoothstep(.22,.06,abs(w.y-uMirP.x));if(s.still>.01)s.pool=mirrored(w,mix(g,s.n,.3),.16);}float sh;vec3 c=lightit(s,w,g,sh);vec3 V=normalize(cameraPosition-w);c+=uRimC*pow(clamp(1.-dot(s.n,V),0.,1.),4.)*.35;c+=t*T*G;outC=vec4(fogit(c,w),1.);}`,
    );
    this.m = new THREE.Mesh(g, m);
    this.m.frustumCulled = false;
    this.m.userData.sm = material(
      V + `void main(){vec3 n;gl_Position=projectionMatrix*viewMatrix*vec4(pl(position,n),1.);}`,
      `void main(){outC=vec4(1.);}`,
    );
    parent.add(this.m);
    this.dirty = true;
  }
  add(o) {
    const i = this.n++;
    this.g.instanceCount = this.n;
    this.set(i, o);
    return i;
  }
  set(i, o) {
    const k = i * 4;
    if (o.p) this.A.set(o.p, k);
    if (o.glow !== undefined) this.A[k + 3] = o.glow;
    if (o.h) this.B.set(o.h, k);
    if (o.lay !== undefined) this.B[k + 3] = o.lay;
    if (o.tint) this.C.set(o.tint, k);
    if (o.yaw !== undefined) this.C[k + 3] = o.yaw;
    if (o.pitch !== undefined) this.D[k] = o.pitch;
    if (o.roll !== undefined) this.D[k + 1] = o.roll;
    if (o.uv) this.D[k + 2] = o.uv;
    else if (!this.D[k + 2]) this.D[k + 2] = 0.5;
    this.dirty = true;
  }
  flush() {
    if (!this.dirty) return;
    this.dirty = false;
    for (const k of ['iA', 'iB', 'iC', 'iD']) this.g.attributes[k].needsUpdate = true;
  }
}
