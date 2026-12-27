// Touch, keyboard, mouse and gamepad, all reduced to one small state.
import { clamp } from './mathx.js';
export class Input {
  constructor(el, ui) {
    this.x = 0;
    this.y = 0;
    this.lookX = 0;
    this.lookY = 0;
    this.held = {};
    this.hit = {};
    this.keys = {};
    this.touch = false;
    this.ui = ui;
    this.on = false;
    this.stick = null;
    this.look = null;
    const K = {
      KeyW: 'up',
      ArrowUp: 'up',
      KeyS: 'down',
      ArrowDown: 'down',
      KeyA: 'left',
      ArrowLeft: 'left',
      KeyD: 'right',
      ArrowRight: 'right',
      Space: 'jump',
      KeyJ: 'atk',
      KeyX: 'atk',
      KeyK: 'moth',
      KeyC: 'moth',
      ShiftLeft: 'dodge',
      ShiftRight: 'dodge',
      KeyL: 'dodge',
      KeyQ: 'req',
      KeyR: 'req',
      KeyI: 'req',
      KeyE: 'use',
      Enter: 'use',
      Escape: 'pause',
      KeyP: 'pause',
    };
    addEventListener('keydown', e => {
      const k = K[e.code];
      if (!k || e.metaKey || e.ctrlKey) return;
      if (this.on) e.preventDefault();
      if (!e.repeat) this.press(k);
      this.keys[k] = 1;
      this.setTouch(false);
    });
    addEventListener('keyup', e => {
      const k = K[e.code];
      if (k) {
        this.keys[k] = 0;
        this.release(k);
      }
    });
    addEventListener('blur', () => {
      this.keys = {};
      this.held = {};
      this.stick = null;
      this.x = this.y = 0;
    });
    el.addEventListener('mousedown', e => {
      if (!this.on) return;
      this.setTouch(false);
      if (e.button === 0) this.press('atk');
      else if (e.button === 2) this.press('moth');
      else this.md = [e.clientX, e.clientY];
    });
    addEventListener('mouseup', e => {
      if (e.button === 0) this.release('atk');
      if (e.button === 2) this.release('moth');
      this.md = null;
    });
    addEventListener('mousemove', e => {
      if (this.md) {
        this.lookX += e.movementX * 0.005;
        this.lookY += e.movementY * 0.004;
      }
    });
    el.addEventListener('contextmenu', e => e.preventDefault());
    const opt = { passive: false };
    el.addEventListener(
      'touchstart',
      e => {
        this.setTouch(true);
        if (!this.on) return;
        e.preventDefault();
        for (const t of e.changedTouches) {
          if (t.clientX < innerWidth * 0.46 && !this.stick) {
            this.stick = { id: t.identifier, x: t.clientX, y: t.clientY };
            this.ui.stick(t.clientX, t.clientY, 0, 0, true);
          } else if (!this.look) this.look = { id: t.identifier, x: t.clientX, y: t.clientY };
        }
      },
      opt,
    );
    addEventListener(
      'touchmove',
      e => {
        for (const t of e.changedTouches) {
          if (this.stick && t.identifier === this.stick.id) {
            if (e.cancelable) e.preventDefault();
            let dx = t.clientX - this.stick.x,
              dy = t.clientY - this.stick.y;
            const R = 52,
              l = Math.hypot(dx, dy);
            if (l > R) {
              this.stick.x += dx * (1 - R / l);
              this.stick.y += dy * (1 - R / l);
              dx *= R / l;
              dy *= R / l;
            }
            const m = clamp((Math.hypot(dx, dy) - 7) / (R - 12)),
              a = Math.atan2(dy, dx);
            this.x = Math.cos(a) * m;
            this.y = -Math.sin(a) * m;
            this.ui.stick(this.stick.x, this.stick.y, dx, dy, true);
          } else if (this.look && t.identifier === this.look.id) {
            if (e.cancelable) e.preventDefault();
            this.lookX += (t.clientX - this.look.x) * 0.0075;
            this.lookY += (t.clientY - this.look.y) * 0.005;
            this.look.x = t.clientX;
            this.look.y = t.clientY;
          }
        }
      },
      opt,
    );
    const end = e => {
      for (const t of e.changedTouches) {
        if (this.stick && t.identifier === this.stick.id) {
          this.stick = null;
          this.x = this.y = 0;
          this.ui.stick(0, 0, 0, 0, false);
        }
        if (this.look && t.identifier === this.look.id) this.look = null;
      }
    };
    addEventListener('touchend', end);
    addEventListener('touchcancel', end);
  }
  setTouch(t) {
    if (this.touch !== t) {
      this.touch = t;
      document.body.classList.toggle('touch', t);
    }
  }
  bindButton(el, name) {
    const dn = e => {
        e.preventDefault();
        e.stopPropagation();
        this.setTouch(e.type === 'touchstart' ? true : this.touch);
        this.press(name);
        el.classList.add('dn');
      },
      up = e => {
        e.preventDefault();
        this.release(name);
        el.classList.remove('dn');
      };
    el.addEventListener('touchstart', dn, { passive: false });
    el.addEventListener('touchend', up);
    el.addEventListener('touchcancel', up);
    el.addEventListener('mousedown', dn);
    el.addEventListener('mouseup', up);
    el.addEventListener('mouseleave', up);
  }
  press(k) {
    this.held[k] = 1;
    this.hit[k] = performance.now();
  }
  release(k) {
    this.held[k] = 0;
  }
  /** was it pressed within the last ms? consumes it */
  take(k, ms = 160) {
    const t = this.hit[k];
    if (t && performance.now() - t < ms) {
      this.hit[k] = 0;
      return true;
    }
    return false;
  }
  clear() {
    this.hit = {};
  }
  poll() {
    if (!this.stick) {
      const k = this.keys;
      let x = (k.right ? 1 : 0) - (k.left ? 1 : 0),
        y = (k.up ? 1 : 0) - (k.down ? 1 : 0);
      const l = Math.hypot(x, y);
      if (l > 1) {
        x /= l;
        y /= l;
      }
      this.x = x;
      this.y = y;
    }
    const gp = navigator.getGamepads ? [...navigator.getGamepads()].find(g => g && g.connected && g.mapping === 'standard') : null;
    if (gp) {
      const dz = v => (Math.abs(v) < 0.18 ? 0 : v),
        ax = dz(gp.axes[0]),
        ay = dz(gp.axes[1]);
      if (ax || ay) {
        this.x = ax;
        this.y = -ay;
        this.setTouch(false);
      }
      this.lookX += dz(gp.axes[2]) * 0.05;
      this.lookY += dz(gp.axes[3]) * 0.03;
      const B = { 0: 'jump', 1: 'dodge', 2: 'atk', 3: 'moth', 5: 'dodge', 7: 'req', 6: 'moth', 4: 'req', 9: 'pause' };
      this.gb = this.gb || {};
      for (const i in B) {
        const p = gp.buttons[i] && gp.buttons[i].pressed;
        if (p && !this.gb[i]) this.press(B[i]);
        if (!p && this.gb[i]) this.release(B[i]);
        this.gb[i] = p;
      }
    }
  }
}
