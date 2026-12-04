// Touch and desktop input. Left side: a floating stick under the thumb.
// Right side: drag to look. Up and Down buttons to fly. Desktop: WASD or
// arrows, drag the mouse to look, E/Space up, Q/C down, Shift for speed.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export class Controls {
  constructor(el) {
    this.move = {x: 0, y: 0};
    this.look = {dx: 0, dy: 0};
    this.vel = {x: 0, y: 0};
    this.running = false;
    this.keys = new Set();
    this.touches = new Map();
    this.stick = null;
    this.mouse = null;
    this.activity = 0;
    this.rise = 0;
    this.held = {rise: false, sink: false};
    for (const id of ['rise', 'sink']) {
      const b = document.getElementById(id);
      if (!b) continue;
      const set = on => e => { e.preventDefault(); this.held[id] = on; b.classList.toggle('held', on); this.activity++; };
      b.addEventListener('touchstart', set(true), {passive: false});
      b.addEventListener('touchend', set(false), {passive: false});
      b.addEventListener('touchcancel', set(false), {passive: false});
      b.addEventListener('mousedown', set(true));
      b.addEventListener('mouseup', set(false));
      b.addEventListener('mouseleave', set(false));
    }
    this.stickEl = document.getElementById('stick');
    this.knobEl = document.getElementById('knob');
    const opt = {passive: false};
    el.addEventListener('touchstart', e => this.start(e), opt);
    el.addEventListener('touchmove', e => this.moveTouch(e), opt);
    el.addEventListener('touchend', e => this.end(e), opt);
    el.addEventListener('touchcancel', e => this.end(e), opt);
    el.addEventListener('mousedown', e => { this.mouse = {x: e.clientX, y: e.clientY}; this.activity++; });
    window.addEventListener('mousemove', e => {
      if (!this.mouse) return;
      this.drag(e.clientX - this.mouse.x, e.clientY - this.mouse.y);
      this.mouse.x = e.clientX; this.mouse.y = e.clientY;
    });
    window.addEventListener('mouseup', () => { this.mouse = null; });
    window.addEventListener('keydown', e => { this.keys.add(e.code); this.activity++; });
    window.addEventListener('keyup', e => this.keys.delete(e.code));
    window.addEventListener('blur', () => { this.keys.clear(); this.release(); this.held.rise = this.held.sink = false; });
  }

  drag(dx, dy) {
    const k = 0.0044;
    this.look.dx -= dx * k; this.look.dy -= dy * k;
    this.vel.x = this.vel.x * 0.5 - dx * k * 30; this.vel.y = this.vel.y * 0.5 - dy * k * 30;
  }

  start(e) {
    e.preventDefault();
    this.activity++;
    for (const t of e.changedTouches) {
      const rec = {x: t.clientX, y: t.clientY, role: 'look'};
      if (t.clientX < window.innerWidth * 0.45 && !this.stick) {
        rec.role = 'stick';
        this.stick = {id: t.identifier, ox: t.clientX, oy: t.clientY, x: t.clientX, y: t.clientY};
        this.showStick();
      }
      this.touches.set(t.identifier, rec);
    }
    this.vel.x = this.vel.y = 0;
  }

  moveTouch(e) {
    e.preventDefault();
    for (const t of e.changedTouches) {
      const rec = this.touches.get(t.identifier);
      if (!rec) continue;
      const dx = t.clientX - rec.x, dy = t.clientY - rec.y;
      rec.x = t.clientX; rec.y = t.clientY;
      if (rec.role === 'stick' && this.stick && this.stick.id === t.identifier) {
        const s = this.stick;
        s.x = t.clientX; s.y = t.clientY;
        const R = 56, ox = s.x - s.ox, oy = s.y - s.oy, l = Math.hypot(ox, oy);
        if (l > R) { s.ox += ox * (1 - R / l); s.oy += oy * (1 - R / l); }
        this.showStick();
      } else if (rec.role === 'look') this.drag(dx, dy);
    }
  }

  end(e) {
    e.preventDefault();
    for (const t of e.changedTouches) {
      this.touches.delete(t.identifier);
      if (this.stick && this.stick.id === t.identifier) this.release();
    }
  }

  release() {
    this.stick = null;
    if (this.stickEl) this.stickEl.classList.remove('on');
  }

  showStick() {
    const s = this.stick;
    if (!s || !this.stickEl) return;
    this.stickEl.classList.add('on');
    this.stickEl.style.transform = `translate(${s.ox - 56}px, ${s.oy - 56}px)`;
    this.knobEl.style.transform = `translate(${clamp(s.x - s.ox, -56, 56)}px, ${clamp(s.y - s.oy, -56, 56)}px)`;
  }

  update(dt) {
    let mx = 0, my = 0;
    if (this.stick) {
      const dx = this.stick.x - this.stick.ox, dy = this.stick.y - this.stick.oy, l = Math.hypot(dx, dy);
      if (l > 6) {
        const m = clamp((l - 6) / 50, 0, 1);
        mx = dx / l * m; my = -dy / l * m;
      }
    }
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) my += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) my -= 1;
    if (this.keys.has('KeyA')) mx -= 1;
    if (this.keys.has('KeyD')) mx += 1;
    if (this.keys.has('ArrowLeft')) this.look.dx += 1.5 * dt;
    if (this.keys.has('ArrowRight')) this.look.dx -= 1.5 * dt;
    const l = Math.hypot(mx, my);
    if (l > 1) { mx /= l; my /= l; }
    this.move.x = mx; this.move.y = my;
    this.running = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
    this.rise = (this.held.rise || this.keys.has('KeyE') || this.keys.has('Space') ? 1 : 0)
      - (this.held.sink || this.keys.has('KeyQ') || this.keys.has('KeyC') ? 1 : 0);
    const dragging = [...this.touches.values()].some(r => r.role === 'look') || !!this.mouse;
    if (!dragging) {
      this.look.dx += this.vel.x * dt; this.look.dy += this.vel.y * dt;
      const decay = Math.exp(-dt * 8);
      this.vel.x *= decay; this.vel.y *= decay;
    }
    const out = {dx: this.look.dx, dy: this.look.dy};
    this.look.dx = this.look.dy = 0;
    return out;
  }
}
