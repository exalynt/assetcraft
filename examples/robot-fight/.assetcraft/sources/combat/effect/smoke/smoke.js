import { cycle, fly, hex } from "../../core/index.js";

export const meta = {
  name: "Damage smoke",
  desc: "A thin line of dark smoke that climbs from a broken plate and leans back, for as long as it's needed.",
  tags: ["smoke", "damage", "loop"],
  size: [48, 64], origin: [28, 58], duration: 1.6, loop: true, fps: 10, bg: "ground",
  options: { palette: ["#1f1b29", "#3a3546", "#5c5566", "#857d8c"], seed: 5 },
};

export function draw(p, t, o) {
  const C = o.palette.map(hex), puffs = [];
  cycle(t, meta.duration, 20, o.seed, 1.45, (age, L, r, i) => {
    const u = age / L, [x, y] = fly(0, 0, r.range(-4, 5), r.range(-40, -30), age, 0, 0.35);
    puffs.push([u, x - 11 * u * u + Math.sin(u * 5 + i) * 1.5, y, (1.8 + 4.2 * u) * r.range(0.8, 1.1) * (u > 0.72 ? (1 - u) / 0.28 : 1)]);
  });
  puffs.sort((a, b) => b[0] - a[0]);
  for (const [u, x, y, r] of puffs) if (r > 0.5) p.circle(x, y, r, C[u < 0.3 ? 0 : 1]);
  for (const [u, x, y, r] of puffs) if (r > 1.4) p.circle(x - r * 0.25, y - r * 0.3, r * 0.55, C[u < 0.3 ? 1 : 2]);
  for (const [u, x, y, r] of puffs) if (r > 2.4 && u > 0.3) p.circle(x - r * 0.35, y - r * 0.45, r * 0.25, C[3]);
}
