// Touch and desktop input. Left half: a floating joystick that appears
// under the thumb. Right half: drag to look, with gentle inertia.
// Pinch to zoom. A short tap (no drag) is reported for UI use.
import {clamp} from '../core/random.js';

export class Controls {
  constructor(element, {onTap, onDoubleTap, onActivity} = {}) {
    this.el = element;
    this.move = {x: 0, y: 0};          // x right, y forward, -1..1
    this.look = {dx: 0, dy: 0};        // accumulated radians since last read
    this.lookVel = {x: 0, y: 0};
    this.zoom = 1;                      // multiplier applied to the field of view
    this.running = false;
    this.keys = new Set();
    this.touches = new Map();
    this.stick = null;                  // {id, ox, oy, x, y}
    this.onTap = onTap; this.onDoubleTap = onDoubleTap; this.onActivity = onActivity || (() => {});
    this.lastTap = 0;
    this.sensitivity = 1;
    this.enabled = true;
    this.stickEl = document.getElementById('stick');
    this.knobEl = document.getElementById('stick-knob');
    this.pinch = null;
    this.mouse = null;
    this.bind();
  }

  bind() {
    const el = this.el, opt = {passive: false};
    el.addEventListener('touchstart', e => this.touchStart(e), opt);
    el.addEventListener('touchmove', e => this.touchMove(e), opt);
    el.addEventListener('touchend', e => this.touchEnd(e), opt);
    el.addEventListener('touchcancel', e => this.touchEnd(e), opt);
    el.addEventListener('mousedown', e => { if (e.button !== 0) return; this.mouse = {x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, t: performance.now()}; this.onActivity(); });
    window.addEventListener('mousemove', e => {
      if (!this.mouse || !this.enabled) return;
      const dx = e.clientX - this.mouse.x, dy = e.clientY - this.mouse.y;
      this.mouse.x = e.clientX; this.mouse.y = e.clientY;
      this.addLook(dx, dy);
    });
    window.addEventListener('mouseup', e => {
      if (!this.mouse) return;
      const m = this.mouse; this.mouse = null;
      if (Math.hypot(e.clientX - m.sx, e.clientY - m.sy) < 6 && performance.now() - m.t < 350) this.tap(e.clientX, e.clientY);
    });
    el.addEventListener('wheel', e => { e.preventDefault(); this.zoom = clamp(this.zoom * Math.exp(e.deltaY * 0.001), 0.45, 1.25); }, opt);
    window.addEventListener('keydown', e => { if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return; this.keys.add(e.code); this.onActivity(); });
    window.addEventListener('keyup', e => this.keys.delete(e.code));
    window.addEventListener('blur', () => { this.keys.clear(); this.releaseStick(); });
  }

  addLook(dxPx, dyPx) {
    const k = 0.0042 * this.sensitivity * this.zoom;
    this.look.dx -= dxPx * k; this.look.dy -= dyPx * k;
    // Inertia keeps a fraction of the drag velocity after release.
    this.lookVel.x = this.lookVel.x * 0.5 + (-dxPx * k) * 0.5 * 60;
    this.lookVel.y = this.lookVel.y * 0.5 + (-dyPx * k) * 0.5 * 60;
  }

  touchStart(e) {
    e.preventDefault();
    if (!this.enabled) return;
    this.onActivity();
    const w = window.innerWidth;
    for (const t of e.changedTouches) {
      const rec = {id: t.identifier, x: t.clientX, y: t.clientY, sx: t.clientX, sy: t.clientY, t: performance.now(), moved: 0, role: 'look'};
      if (t.clientX < w * 0.45 && !this.stick) {
        rec.role = 'stick';
        this.stick = {id: t.identifier, ox: t.clientX, oy: t.clientY, x: t.clientX, y: t.clientY};
        this.showStick();
      }
      this.touches.set(t.identifier, rec);
    }
    const looks = [...this.touches.values()].filter(r => r.role === 'look');
    if (looks.length >= 2) {
      const [a, b] = looks;
      this.pinch = {d: Math.hypot(a.x - b.x, a.y - b.y), zoom: this.zoom};
    }
    this.lookVel.x = this.lookVel.y = 0;
  }

  touchMove(e) {
    e.preventDefault();
    if (!this.enabled) return;
    for (const t of e.changedTouches) {
      const rec = this.touches.get(t.identifier);
      if (!rec) continue;
      const dx = t.clientX - rec.x, dy = t.clientY - rec.y;
      rec.x = t.clientX; rec.y = t.clientY;
      rec.moved = Math.max(rec.moved, Math.hypot(rec.x - rec.sx, rec.y - rec.sy));
      if (rec.role === 'stick' && this.stick && this.stick.id === t.identifier) {
        this.stick.x = t.clientX; this.stick.y = t.clientY;
        // The base drifts after the thumb so it never runs out of travel.
        const R = 58, ox = this.stick.x - this.stick.ox, oy = this.stick.y - this.stick.oy, l = Math.hypot(ox, oy);
        if (l > R) { this.stick.ox += ox * (1 - R / l); this.stick.oy += oy * (1 - R / l); }
        this.showStick();
      } else if (rec.role === 'look' && !this.pinch) this.addLook(dx, dy);
    }
    if (this.pinch) {
      const looks = [...this.touches.values()].filter(r => r.role === 'look');
      if (looks.length >= 2) {
        const d = Math.hypot(looks[0].x - looks[1].x, looks[0].y - looks[1].y);
        this.zoom = clamp(this.pinch.zoom * this.pinch.d / Math.max(d, 1), 0.45, 1.25);
      }
    }
    this.onActivity();
  }

  touchEnd(e) {
    e.preventDefault();
    for (const t of e.changedTouches) {
      const rec = this.touches.get(t.identifier);
      this.touches.delete(t.identifier);
      if (!rec) continue;
      if (this.stick && this.stick.id === t.identifier) this.releaseStick();
      if (rec.role === 'look' && rec.moved < 10 && performance.now() - rec.t < 300 && !this.pinch) this.tap(rec.x, rec.y);
    }
    if ([...this.touches.values()].filter(r => r.role === 'look').length < 2) this.pinch = null;
  }

  tap(x, y) {
    const now = performance.now();
    if (now - this.lastTap < 320) { this.lastTap = 0; this.onDoubleTap && this.onDoubleTap(x, y); return; }
    this.lastTap = now;
    this.onTap && this.onTap(x, y);
  }

  releaseStick() {
    this.stick = null;
    if (this.stickEl) this.stickEl.classList.remove('on');
  }

  showStick() {
    if (!this.stickEl || !this.stick) return;
    const s = this.stick;
    this.stickEl.classList.add('on');
    this.stickEl.style.transform = `translate(${s.ox - 60}px, ${s.oy - 60}px)`;
    const dx = clamp(s.x - s.ox, -58, 58), dy = clamp(s.y - s.oy, -58, 58);
    this.knobEl.style.transform = `translate(${dx}px, ${dy}px)`;
  }

  // Called once per frame; returns smoothed movement and consumes look.
  update(dt) {
    let mx = 0, my = 0;
    if (this.stick) {
      const dx = this.stick.x - this.stick.ox, dy = this.stick.y - this.stick.oy;
      const l = Math.hypot(dx, dy), R = 58;
      if (l > 6) {
        // A dead zone, then a gentle curve: small pushes stroll, full pushes stride.
        const m = clamp((l - 6) / (R - 6), 0, 1);
        const curve = m * m * (3 - 2 * m) * 0.35 + m * 0.65;
        mx = dx / l * curve; my = -dy / l * curve;
      }
      this.running = l > R * 0.98;
    } else this.running = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) my += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) my -= 1;
    if (this.keys.has('KeyA')) mx -= 1;
    if (this.keys.has('KeyD')) mx += 1;
    if (this.keys.has('ArrowLeft')) this.look.dx += 1.6 * dt;
    if (this.keys.has('ArrowRight')) this.look.dx -= 1.6 * dt;
    const l = Math.hypot(mx, my);
    if (l > 1) { mx /= l; my /= l; }
    this.move.x = mx; this.move.y = my;
    // Look inertia after a released drag.
    const dragging = [...this.touches.values()].some(r => r.role === 'look') || !!this.mouse;
    if (!dragging) {
      this.look.dx += this.lookVel.x * dt * 0.35; this.look.dy += this.lookVel.y * dt * 0.35;
      const decay = Math.exp(-dt * 7);
      this.lookVel.x *= decay; this.lookVel.y *= decay;
    }
    const out = {dx: this.look.dx, dy: this.look.dy};
    this.look.dx = this.look.dy = 0;
    return out;
  }
}
