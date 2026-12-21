// The bolt (a branching path, a stepped leader, strokes that flicker, light along the channel) is adapted from Sprite
// Fusion's open-source lightning (https://www.spritefusion.com/pixel-art-vfx/lightning), MIT License, Copyright (c) 2026 Hugo Duprez.
import { Rng, fit, rand, WHITE } from "../../core/index.js";
import { clip, pass, tree } from "../weather/_lib.js";

export const meta = {
  name: "Arena lightning",
  desc: "A forked bolt feels its way down the sky, strikes twice down the same channel, and a thinner one answers further off. The sky flashes with each. It goes over the backdrop and behind the fighters.",
  tags: ["weather", "lightning", "storm", "one-shot"],
  size: [427, 240], origin: [213, 200], duration: 1.4, loop: false, fps: 15, bg: "dark",
  options: { palette: ["#3a2a9e", "#5a6cff", "#6fc4ff", "#d2f3ff", "#ffffff"], strikeX: 18, secondX: -50, horizon: -46, flash: 1, seed: 5 },
};
const FR = 1 / 15, T1 = 3 * FR, T2 = 7 * FR, T3 = 11 * FR, A = [1, 0.75, 0.4], B = [0.9, 0.55, 0.25], E3 = [0.65, 0.45, 0.2];
const at = (t, t0, e) => { const i = Math.floor((t - t0) / FR + 1e-3); return i >= 0 && i < e.length ? e[i] : 0; };

function channel(S, x0, x1, y1, n, w) {
  const R = new Rng(S), P = tree(R, x0, -204, x1, y1, 0.24, 0.2), pts = P[0].pts, side = R.sign();
  for (let i = 0; i < n; i++) {
    const u = 0.18 + i * 0.17, k = Math.floor(u * (pts.length - 1)), [ax, ay] = pts[k], a = Math.PI / 2 + (i % 2 ? -side : side) * R.range(0.5, 1), l = R.range(45, 75) * (1 - u * 0.5);
    P.push(...tree(R, ax, ay, ax + Math.cos(a) * l, Math.min(y1, ay + Math.sin(a) * l), 0.28, 0.5, 0.6, 1));
  }
  return P.map((p) => ({ ...p, w: p.w * w }));
}

function stroke(q, paths, k, V) {
  for (const layer of [0, 1, 2])
    for (const p of paths) {
      const trunk = p.w >= 1;
      if (!trunk && k < 0.35) continue;
      for (let i = 0; i < p.pts.length - 1; i++) {
        const [ax, ay] = p.pts[i], [bx, by] = p.pts[i + 1], l = Math.max(1, Math.hypot(bx - ax, by - ay));
        for (let d = 0; d <= l; d += 0.5) {
          const x = ax + ((bx - ax) * d) / l, y = ay + ((by - ay) * d) / l;
          if (layer === 0) { if (trunk) q.circle(x, y, k > 0.6 ? 2.6 : 1.7, V[1]); }
          else if (layer === 1) q.circle(x, y, trunk ? (k > 0.6 ? 1.6 : 1) : 0.6, V[2]);
          else if (trunk) { q.px(x, y, k > 0.3 ? WHITE : V[3]); if (k > 0.8) q.px(x + 1, y, WHITE); }
          else if (k > 0.6) q.px(x, y, V[3]);
        }
        if (layer === 0 && i % 3 === 0) q.glow(ax, ay, trunk ? 22 : 9, V[2], (trunk ? 0.5 : 0.3) * k);
      }
    }
}

export function draw(p, t, o) {
  if (t >= meta.duration) return;
  const q = clip(p, meta), V = fit(o.palette, 5), H = o.horizon, X = o.strikeX, f = Math.max(at(t, T1, A), at(t, T2, B)), g = at(t, T3, E3);
  const X3 = o.secondX, k = Math.max(f, g * 0.7) * o.flash, cx = f >= g ? X : X3;
  // the sky lights up, most around the bolt and up in the clouds
  if (k > 0.02) pass(p, meta, -200, H, (x, y, out) => {
    const near = Math.max(0, 1 - Math.abs(x - cx) / 260), high = Math.max(0, (-y - 90) / 110), low = Math.min(1, (H - y) / 50);
    out.l = V[2];
    out.k = k * low * (0.1 + 0.42 * near * near + 0.3 * high * near);
  });
  const main = channel(o.seed * 31 + 1, X + 14, X - 8, H, 4, 1);
  if (t < T1) {
    const reach = -204 + (H + 204) * (Math.floor(t / FR + 1e-3) + 1) / 3.4;
    for (const s of main) for (let i = 0; i < s.pts.length - 1 && s.pts[i + 1][1] < reach; i++) q.line(...s.pts[i], ...s.pts[i + 1], s.w >= 1 ? V[1] : V[0]);
    return;
  }
  if (f > 0) stroke(q, t >= T2 ? [main[0], ...main.slice(1).filter((_, i) => rand(o.seed, i) < 0.45)] : main, f, V);
  else if (t < T2 + 0.5) for (const [x, y] of main[0].pts) q.dot(x, y, V[0], 0.6 * (1 - (t - T1) / 0.8));
  if (f > 0) q.glow(X - 8, H, 46, V[3], 0.5 * f);
  if (g > 0) stroke(q, channel(o.seed * 31 + 9, X3, X3 + 16, H - 6, 2, 0.9).map((s, i) => ({ ...s, w: i ? s.w : 0.9 })), g, V);
}
