// The flash lobes are pixelfx's, adapted from Sprite Fusion's open-source muzzle-flash
// (https://www.spritefusion.com/pixel-art-vfx/muzzle-flash), MIT License, Copyright (c) 2026 Hugo Duprez.
import { Particles, Lights, P, Rng, rng, fit, WHITE } from "../../core/index.js";
import { flashShape, flash } from "../projectiles/_lib.js";

export const meta = {
  name: "Robot muzzle flash",
  desc: "One shot from a robot's gun, fired right from the origin: a spiky flash held for two drawings, a ring thrown forward, sparks and a wisp of smoke.",
  tags: ["muzzle", "flash", "directional", "one-shot"],
  size: [96, 64], origin: [30, 32], duration: 0.6, loop: false, fps: 16, bg: "dark",
  options: { palette: ["#4a1712", "#c9281f", "#f2561d", "#ff8a2a", "#ffc23d", "#fff3a6", "#ffffff"], size: 1, smoke: 4, seed: 2 },
};
const F1 = 1 / 16;

export function create(o) {
  const C = fit(o.palette, 7), R = new Rng(o.seed), shape = R.int(0, 1e6), S = o.size;
  const ps = new Particles({ rng: R, sparks: [C[6], C[5], C[3], C[1]] }), lights = new Lights();
  lights.add(6, 0, 34 * S, C[3], 0.8, 0.2);
  for (let i = 0; i < 12; i++) { const a = R.range(-0.5, 0.5), sp = R.range(130, 380); ps.spawn(P.SPARK, 4, 0, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.1, 0.3)); }
  for (let i = 0; i < o.smoke; i++) ps.spawn(P.SMOKE, 3 + i * 2, 0, R.range(15, 60), R.range(-28, -8), R.range(0.3, 0.5), 0, R.range(2, 4), 0.05 + i * 0.02);
  let t = 0;
  return {
    update(dt) { t += dt; ps.update(dt); lights.update(dt); },
    drawBack(p) { ps.draw(p, "back"); },
    draw(p) {
      if (t < 2 * F1) {
        const f = t < F1 ? 1 : 2, L = flashShape(rng(shape), f, { size: 1.25 * S, spike: [17, 25], diag: [9, 14], cross: [6, 10], back: [3, 6] });
        flash(p, 0, 0, 0, L, f === 1 ? [WHITE, C[5], C[4], C[2]] : [C[5], C[4], C[3], C[1]], f + o.seed);
      }
      const k = t / 0.2;
      if (k < 1) { const x = 8 + 22 * k, h = (3 + 8 * k) * S; for (let y = -h; y <= h; y += 0.5) p.dot(x - (y * y) / (h * 2.6), y, k < 0.5 ? C[5] : C[3], 1.2 - k); }
      ps.draw(p, "front"); lights.draw(p);
    },
  };
}
