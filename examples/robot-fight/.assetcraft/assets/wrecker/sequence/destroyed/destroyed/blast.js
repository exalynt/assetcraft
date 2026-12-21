// The particle recipe (fire puffs that cool into smoke, sparks, embers) is adapted from Sprite Fusion's open-source
// explosion (https://www.spritefusion.com/pixel-art-vfx/explosion), MIT License, Copyright (c) 2026 Hugo Duprez.
import { Particles, Lights, P, PF, Rng, fit, TAU, WHITE, hex } from "../../core/index.js";

export const meta = {
  name: "Small blast",
  desc: "A burst sized for a robot 64 px tall, in the air: a white pop, a ring, a ball of fire that cools to a little smoke, sparks and bits of plate.",
  tags: ["explosion", "fire", "debris", "one-shot"],
  size: [112, 112], origin: [56, 60], duration: 1.1, loop: false, fps: 16, bg: "dark",
  options: { palette: ["#4a1712", "#c9281f", "#f2561d", "#ff8a2a", "#ffc23d", "#fff3a6", "#ffffff"], metal: ["#2a2733", "#5d5a6b", "#a5a4b5"], size: 1, floor: 60, seed: 1 },
};

export function create(o) {
  const C = fit(o.palette, 7), M = o.metal.map(hex), R = new Rng(o.seed), S = o.size, r = 9 * S;
  const ps = new Particles({ rng: R, ground: () => o.floor, sparks: [C[6], C[5], C[3], C[1]] }), lights = new Lights();
  lights.add(0, 0, r * 3.6, C[3], 0.7, 0.35);
  // the fireball itself, which stays together while it cools, with smaller flames thrown out of it
  for (let i = 0; i < 11; i++) {
    const a = R.range(0, TAU), d = r * R.range(0.1, 0.75);
    ps.spawn(P.FIRE, Math.cos(a) * d, Math.sin(a) * d, Math.cos(a) * 34 * S, Math.sin(a) * 34 * S - 6, R.range(0.42, 0.72), 0, r * R.range(0.5, 0.78), R.range(0, 0.03));
  }
  for (let i = 0; i < 13; i++) {
    const a = (i / 13) * TAU + R.range(-0.2, 0.2), sp = R.range(50, 135) * S;
    ps.spawn(P.FIRE, Math.cos(a) * r * 0.3, Math.sin(a) * r * 0.3, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.22, 0.5), 0, r * R.range(0.26, 0.5), 0);
  }
  for (let i = 0; i < 5; i++) ps.spawn(P.SMOKE, R.range(-5, 5) * S, R.range(-5, 3) * S, R.range(-18, 18), R.range(-38, -12), R.range(0.45, 0.8), 0, r * R.range(0.35, 0.55), R.range(0.1, 0.22));
  for (let i = 0; i < 20; i++) {
    const a = R.range(0, TAU), sp = R.range(130, 330) * Math.sqrt(S);
    ps.spawn(P.SPARK, 0, 0, Math.cos(a) * sp, Math.sin(a) * sp - 40, R.range(0.15, 0.45));
  }
  for (let i = 0; i < 9; i++) {
    const a = -Math.PI / 2 + R.range(-1.5, 1.5), sp = R.range(70, 190) * Math.sqrt(S);
    ps.spawn(P.GRIT, 0, 0, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.45, 0.8), R.pick(M), R.chance(0.5) ? 2 : 1);
  }
  let t = 0;
  return {
    update(dt) { t += dt; ps.update(dt); lights.update(dt); },
    drawBack(p) { ps.draw(p, "back"); },
    draw(p) {
      ps.draw(p, "front");
      if (t < 0.07) { p.circle(0, 0, r * 1.15, C[3]); p.circle(0, 0, r * 0.95, C[5]); p.circle(0, 0, r * 0.65, WHITE); }
      const k = (t - 0.03) / 0.22;
      if (k > 0 && k < 1) p.ring(0, 0, r * (0.9 + 1.5 * (1 - (1 - k) ** 2)), Math.max(1, 2.6 * (1 - k)), k < 0.4 ? C[5] : C[3], 1 - k * 0.6);
      lights.draw(p);
    },
  };
}
