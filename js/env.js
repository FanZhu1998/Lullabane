// What the figures reflect: small pictures of the surroundings, taken now and then along the way, one side at a time.
import { THREE, U, FAR } from './gfx.js';
const N = 64,
  SIDES = [
    [
      [0, 1, 0],
      [1, 0, 0],
    ],
    [
      [0, 1, 0],
      [-1, 0, 0],
    ],
    [
      [0, 0, -1],
      [0, 1, 0],
    ],
    [
      [0, 0, 1],
      [0, -1, 0],
    ],
    [
      [0, 1, 0],
      [0, 0, 1],
    ],
    [
      [0, 1, 0],
      [0, 0, -1],
    ],
  ];
const target = n =>
  new THREE.WebGLCubeRenderTarget(n, {
    type: THREE.HalfFloatType,
    generateMipmaps: true,
    minFilter: THREE.LinearMipmapLinearFilter,
    magFilter: THREE.LinearFilter,
  });
const dist = (a, b) => Math.hypot(a[0] - b[0], (a[1] - b[1]) * 1.6, a[2] - b[2]);
export class Surroundings {
  constructor(gfx) {
    this.g = gfx;
    this.l = [];
    this.job = null;
    this.t = 1;
    this.dark = target(4);
    this.a = this.b = this.dark;
    this.cam = new THREE.PerspectiveCamera(-90, 1, 0.12, 160);
    this.cam.layers.enable(FAR);
    this.scene = gfx.scene;
    this.apply();
  }
  apply() {
    U.uEnvA.value = this.a.texture;
    U.uEnvB.value = this.b.texture;
    const t = this.t;
    U.uEnvT.value = t * t * (3 - 2 * t);
  }
  /** a new place: forget the old pictures and take the first at once */
  reset(stage, p) {
    for (const k of this.l) k.rt.dispose();
    this.job?.rt.dispose();
    this.l = [];
    this.job = null;
    this.stage = stage;
    this.a = this.b = this.dark;
    this.start(p);
    while (this.job) this.side();
    this.a = this.b = this.l[0].rt;
    this.t = 1;
    this.apply();
  }
  start(p) {
    let rt;
    if (this.l.length > 6) {
      const far = this.l.filter(k => k.rt !== this.a && k.rt !== this.b).sort((x, y) => dist(y.p, p) - dist(x.p, p))[0];
      this.l.splice(this.l.indexOf(far), 1);
      rt = far.rt;
    }
    this.job = { rt: rt || target(N), p: [p[0], p[1] + 1.25, p[2]], i: 0 };
  }
  side() {
    const j = this.job,
      r = this.g.r,
      c = this.cam,
      [u, d] = SIDES[j.i],
      off = [];
    for (const o of this.scene.children)
      if (o !== this.stage.grp && o.visible) {
        o.visible = false;
        off.push(o);
      }
    c.position.set(...j.p);
    c.up.set(...u);
    c.lookAt(j.p[0] + d[0], j.p[1] + d[1], j.p[2] + d[2]);
    c.updateMatrixWorld();
    c.updateProjectionMatrix();
    j.rt.texture.generateMipmaps = j.i === 5;
    const ms = U.uMirP.value.y;
    U.uMirP.value.y = 0;
    r.setRenderTarget(j.rt, j.i);
    r.setClearColor(0, 1);
    r.clear(true, true, false);
    r.render(this.scene, c);
    r.setRenderTarget(null);
    U.uMirP.value.y = ms;
    for (const o of off) o.visible = true;
    if (++j.i === 6) {
      this.l.push({ rt: j.rt, p: j.p });
      this.job = null;
    }
  }
  update(p, dt) {
    if (!this.stage) return;
    if (this.job) this.side();
    const q = [p[0], p[1] + 1.25, p[2]];
    let n = null,
      d = 1e9;
    for (const k of this.l) {
      const e = dist(k.p, q);
      if (e < d) {
        d = e;
        n = k;
      }
    }
    if (!this.job && d > 7.5) this.start(p);
    if (this.t < 1) this.t = Math.min(1, this.t + dt * 1.3);
    else if (n && n.rt !== this.b) {
      this.a = this.b;
      this.b = n.rt;
      this.t = 0;
    }
    this.apply();
  }
}
