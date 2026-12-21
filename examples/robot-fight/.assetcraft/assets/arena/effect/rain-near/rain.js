// The rain (streaks with lit heads, splashes that throw droplets) is adapted from Sprite Fusion's open-source
// lightning and rain (https://www.spritefusion.com/pixel-art-vfx/rain), MIT License, Copyright (c) 2026 Hugo Duprez.
import { fit, rand, wrap, WHITE } from "../../core/index.js";
import { clip, trips, splash } from "../weather/_lib.js";

export const meta = {
  name: "Arena rain",
  desc: "Slanted rain over a whole 427x240 arena, with nothing behind it: `near` 0 is thin and goes behind the fighters, 1 is long, goes in front, and splashes on the floor.",
  tags: ["weather", "rain", "ambient", "loop"],
  size: [427, 240], origin: [213, 200], duration: 1, loop: true, fps: 15, bg: "dark",
  options: { palette: ["#3a6ea8", "#6fb1dc", "#bfe9ff", "#ffffff"], near: 0, density: 1, seed: 4 },
};
const SLANT = 0.3, N = Math.hypot(SLANT, 1), UX = SLANT / N, UY = 1 / N;

export function draw(p, t, o) {
  const q = clip(p, meta), C = fit(o.palette, 4), S = o.seed + (o.near ? 50 : 0), D = meta.duration;
  if (!o.near) {
    trips(t, D, Math.round(210 * o.density), S, 2, 3, (u, k, m, i) => {
      const j = wrap(k, m), end = -70 + rand(S, i, j, 1) * 85, y = -206 + (end + 206) * u, x = -260 + rand(S, i, j, 2) * 520 - (end - y) * SLANT, L = 4 + rand(S, i, j, 3) * 4;
      q.line(x - UX * L, y - UY * L, x - UX * L * 0.4, y - UY * L * 0.4, C[0]);
      q.line(x - UX * L * 0.4, y - UY * L * 0.4, x, y, C[1]);
    });
    return;
  }
  trips(t, D, Math.round(44 * o.density), S, 2, 3, (u, k, m, i) => {
    const land = (n) => [-255 + rand(S, i, n, 2) * 510, 2 + rand(S, i, n, 1) * 34];
    const [x1, z] = land(wrap(k, m)), y = -216 + (z + 216) * u, x = x1 - (z - y) * SLANT, L = 13 + rand(S, i, wrap(k, m), 3) * 8;
    q.line(x - UX * L, y - UY * L, x - UX * L * 0.5, y - UY * L * 0.5, C[0]);
    q.line(x - UX * L * 0.5, y - UY * L * 0.5, x - UX * 2, y - UY * 2, C[1]);
    q.line(x - UX * 2, y - UY * 2, x, y, C[2]);
    const [xp, zp] = land(wrap(k - 1, m)), age = (u * D) / m;
    if (age < 0.33) splash(q, xp, zp, age, 0.45 + zp / 55, { hot: WHITE, cool: C[1] }, rand(S, i, wrap(k - 1, m), 4));
  });
}
