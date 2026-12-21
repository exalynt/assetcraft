import { bolt, cycle, fly, flyV, rng, fit, sparkle, WHITE } from "../../core/index.js";

export const meta = {
  name: "Damage sparks",
  desc: "A torn cable shorts out: it crackles twice in a loop, throws a few sparks that fall, and is still in between.",
  tags: ["electric", "sparks", "damage", "loop"],
  size: [56, 56], origin: [28, 22], duration: 1.2, loop: true, fps: 16, bg: "dark",
  options: { palette: ["#1474e0", "#22c8f5", "#fff3a6", "#ffffff"], seed: 4 },
};
const POPS = [[0.05, 0], [0.18, 1], [0.7, 2]];

export function draw(p, t, o) {
  const C = fit(o.palette, 4);
  for (const [at, n] of POPS) {
    const a = t - at;
    if (a < 0 || a > 0.5) continue;
    if (a < 0.13) {
      const r = rng(o.seed, n, a < 0.065 ? 0 : 1);
      for (let i = 0; i < 2; i++) { const g = r.range(0, 6.28), d = r.range(6, 11), path = bolt(r, 0, 0, Math.cos(g) * d, Math.sin(g) * d, { jag: 0.35, depth: 3 }); p.polyline(path, i ? C[0] : C[1]); }
      sparkle(p, 0, 0, a < 0.065 ? 4 : 2, C[2], C[1], 0.7);
    }
    const q = rng(o.seed, n, 77);
    for (let i = 0; i < 7; i++) {
      const g = q.range(-2.7, -0.4), sp = q.range(45, 120), life = q.range(0.25, 0.48);
      const vx = Math.cos(g) * sp, vy = Math.sin(g) * sp;
      if (a > life) continue;
      const [x, y] = fly(0, 0, vx, vy, a, 420, 1), [ux, uy] = flyV(vx, vy, a, 420, 1), m = Math.hypot(ux, uy) || 1;
      p.line(x - (ux / m) * 2, y - (uy / m) * 2, x, y, a < life * 0.5 ? C[2] : C[1]);
      if (a < 0.1) p.px(x, y, WHITE);
      p.glow(x, y, 3, C[1], 0.3);
    }
  }
}
