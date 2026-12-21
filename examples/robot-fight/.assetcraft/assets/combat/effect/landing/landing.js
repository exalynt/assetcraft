import { Particles, P, Rng, band, ease, hex } from "../../core/index.js";

export const meta = {
  name: "Landing dust",
  desc: "A robot comes down: a flat ring shoots out along the floor, two rolls of dust spread from its feet, and grit hops.",
  tags: ["impact", "dust", "ground", "one-shot"],
  size: [144, 56], origin: [72, 46], duration: 0.9, loop: false, fps: 16, bg: "ground",
  options: { palette: ["#4a4658", "#77718a", "#a9a3b8", "#e6e2ee"], size: 1, seed: 3 },
};

export function create(o) {
  const C = o.palette.map(hex), R = new Rng(o.seed), S = o.size, ps = new Particles({ rng: R, ground: () => 0 });
  for (let i = 0; i < 22; i++) { const s = i % 2 ? 1 : -1; ps.spawn(P.DUST, s * R.range(8, 18) * S, -R.range(1, 3), s * R.range(60, 215) * S, -R.range(4, 30), R.range(0.4, 0.8), R.pick([C[0], C[1], C[1], C[2]]), R.range(2, 4.4) * S, R.range(0, 0.05)); }
  for (let i = 0; i < 14; i++) { const s = R.sign(); ps.spawn(P.GRIT, s * R.range(8, 20) * S, -1, s * R.range(20, 90), -R.range(50, 150), R.range(0.35, 0.7), R.pick(C), R.chance(0.4) ? 2 : 1); }
  let t = 0;
  const ring = (p, near) => { const k = t / 0.3; if (k < 1) band(p, 0, 0, (14 + 44 * ease.outCubic(k)) * S, 0.14, Math.max(1, 3 * (1 - k)), 1.1 - k, [C[0], C[1], C[2]], (g) => near === Math.sin(g) >= 0); };
  return {
    update(dt) { t += dt; ps.update(dt); },
    drawBack(p) { ring(p, false); },
    draw(p) { ps.draw(p); ring(p, true); },
  };
}
