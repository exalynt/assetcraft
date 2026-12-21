// The particle recipe (fire puffs that cool into smoke, sparks, embers) is adapted from Sprite Fusion's open-source
// explosion (https://www.spritefusion.com/pixel-art-vfx/explosion), MIT License, Copyright (c) 2026 Hugo Duprez.
import { Particles, Lights, P, PF, Rng, fit, band, flare, ease, TAU, WHITE, hex } from "../../core/index.js";

export const meta = {
  name: "Core blast",
  desc: "A robot's core goes: light is sucked in, a white flash, a fireball, a ring through the air and one along the floor `height` px below the origin, then rolling smoke.",
  tags: ["explosion", "fire", "shockwave", "one-shot"],
  size: [240, 200], origin: [120, 130], duration: 2.4, loop: false, fps: 16, bg: "ground",
  options: { palette: ["#4a1712", "#c9281f", "#f2561d", "#ff8a2a", "#ffc23d", "#fff3a6", "#ffffff"], core: ["#1474e0", "#22c8f5", "#c8f6ff"], metal: ["#2a2733", "#5d5a6b", "#a5a4b5"], height: 34, seed: 1 },
};
const T0 = 0.3; // when it goes

export function create(o) {
  const C = fit(o.palette, 7), K = fit(o.core, 3), M = o.metal.map(hex), R = new Rng(o.seed), H = o.height;
  const ps = new Particles({ rng: R, ground: () => H, sparks: [C[6], C[5], C[3], C[1]] }), lights = new Lights();
  const pull = Array.from({ length: 22 }, () => ({ a: R.range(0, TAU), d: R.range(22, 46), t: R.range(0, 0.12) }));
  let t = 0, gone = false;
  const go = () => {
    lights.add(0, 0, 100, C[3], 0.7, 0.7);
    lights.add(0, 0, 60, K[1], 0.6, 0.2);
    for (let i = 0; i < 16; i++) { const a = R.range(0, TAU), d = R.range(2, 17); ps.spawn(P.FIRE, Math.cos(a) * d, Math.sin(a) * d, Math.cos(a) * 45, Math.sin(a) * 40 - 14, R.range(0.5, 1), 0, R.range(9, 15), R.range(0, 0.05)); }
    for (let i = 0; i < 34; i++) {
      const a = R.range(0, TAU), sp = R.range(50, 260);
      ps.spawn(P.FIRE, Math.cos(a) * 6, Math.sin(a) * 6, Math.cos(a) * sp, Math.sin(a) * sp * 0.85 - 25, R.range(0.35, 0.85), 0, R.range(5, 10), R.range(0, 0.05));
    }
    for (let i = 0; i < 12; i++) ps.spawn(P.SMOKE, R.range(-14, 14), R.range(-12, 8), R.range(-45, 45), R.range(-60, -15), R.range(0.8, 1.4), 0, R.range(6, 11), R.range(0.12, 0.35), PF.BIG);
    for (let i = 0; i < 14; i++) { const s = i % 2 ? 1 : -1; ps.spawn(P.SMOKE, s * R.range(2, 12), H - R.range(1, 4), s * R.range(60, 190), -R.range(2, 10), R.range(0.6, 1.1), 0, R.range(3, 6), R.range(0, 0.08)); }
    for (let i = 0; i < 64; i++) { const a = R.range(0, TAU), sp = R.range(160, 460); ps.spawn(P.SPARK, 0, 0, Math.cos(a) * sp, Math.sin(a) * sp - 60, R.range(0.2, 0.7)); }
    for (let i = 0; i < 26; i++) { const a = -Math.PI / 2 + R.range(-1.4, 1.4), sp = R.range(110, 330); ps.spawn(P.GRIT, 0, 0, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.9, 1.6), R.pick(M), R.chance(0.6) ? 2 : 1); }
    for (let i = 0; i < 16; i++) { const a = R.range(0, TAU), sp = R.range(30, 130); ps.spawn(P.EMBER, 0, 0, Math.cos(a) * sp, Math.sin(a) * sp - 40, R.range(0.7, 1.5), C[3]); }
  };
  const floorRing = (p, near) => {
    const k = (t - T0) / 0.5;
    if (k > 0 && k < 1) band(p, 0, H, 88 * ease.outCubic(k), 0.16, Math.max(1, 4 * (1 - k)), 1.1 - k, [C[2], C[3], C[4], C[5]], (g) => near === Math.sin(g) >= 0);
  };
  return {
    update(dt) { t += dt; if (!gone && t >= T0) (gone = true), go(); if (gone) ps.update(dt), lights.update(dt); },
    drawBack(p) { floorRing(p, false); ps.draw(p, "back"); },
    draw(p) {
      if (t < T0) {
        for (const q of pull) {
          const u = (t - q.t) / (T0 - q.t);
          if (u <= 0) continue;
          const d = q.d * (1 - u * u), e = Math.min(q.d, d + 7), c = Math.cos(q.a), s = Math.sin(q.a);
          p.line(c * e, s * e, c * d, s * d, u > 0.5 ? K[2] : K[1]);
        }
        const g = 1 + 6 * (t / T0);
        p.circle(0, 0, g + 1.5, K[0]); p.circle(0, 0, g, K[1]); p.circle(0, 0, g * 0.6, WHITE);
        p.glow(0, 0, 14 + 30 * (t / T0), K[1], 0.7);
        return;
      }
      ps.draw(p, "front");
      const a = t - T0;
      if (a < 0.07) { p.circle(0, 0, 31, C[4]); p.circle(0, 0, 28, C[5]); p.circle(0, 0, 23, WHITE); flare(p, 0, 0, 62, 1, [C[3], C[4], C[5], WHITE]); }
      else if (a < 0.14) { p.circle(0, 0, 20, C[5]); p.circle(0, 0, 14, WHITE); flare(p, 0, 0, 44, 0.7, [C[2], C[3], C[4], C[5]]); }
      const k = a / 0.38;
      if (k < 1) {
        // the ring through the air stops at the floor
        const rr = 18 + 62 * ease.outCubic(k), cut = rr > H ? Math.asin(H / rr) : Math.PI / 2;
        p.arc(0, 0, rr, Math.max(1, 4.5 * (1 - k)), Math.PI - cut, TAU + cut, k < 0.35 ? WHITE : k < 0.65 ? C[5] : C[3], 1.1 - k);
      }
      floorRing(p, true);
      lights.draw(p);
    },
  };
}
