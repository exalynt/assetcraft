import { hex, mix, rand, clamp, seg } from "../../core/index.js";

export const meta = {
  name: "Fight title",
  desc: "A word as big as the screen, in beveled steel letters on a dark band: it slams in with a flash, a ring of sparks and a shake, a shine goes over it, and it tears apart sideways. `small` is a line over it, `hold` how long it stays, and `size` how large the letters are.",
  tags: ["ui", "title", "text", "once"],
  size: [427, 120], origin: [213, 60], duration: 3, loop: false, fps: 20, bg: "dark",
  options: { word: "FIGHT!", small: "", hold: 0.8, size: 4, face: ["#fffbe0", "#ffd23c", "#ff8a1e", "#c22a18"], ink: "#12081e", glow: "#ffb030", seed: 1 },
};

// Each letter is 14 high, as outlines: a point is in it when it's inside an odd number of them. The first number is how wide it is.
const O = [[2, 0, 8, 0, 10, 2, 10, 12, 8, 14, 2, 14, 0, 12, 0, 2], [4, 3, 6, 3, 7, 4, 7, 10, 6, 11, 4, 11, 3, 10, 3, 4]];
const GLYPHS = {
  A: [10, [2, 0, 8, 0, 10, 2, 10, 14, 7, 14, 7, 9.5, 3, 9.5, 3, 14, 0, 14, 0, 2], [4, 3, 6, 3, 7, 4, 7, 6.8, 3, 6.8, 3, 4]],
  C: [10, [2, 0, 8, 0, 10, 2, 10, 5, 7, 5, 7, 4, 6, 3, 4, 3, 3, 4, 3, 10, 4, 11, 6, 11, 7, 10, 7, 9, 10, 9, 10, 12, 8, 14, 2, 14, 0, 12, 0, 2]],
  D: [10, [0, 0, 8, 0, 10, 2, 10, 12, 8, 14, 0, 14], [3, 3, 6, 3, 7, 4, 7, 10, 6, 11, 3, 11]],
  E: [9, [0, 0, 9, 0, 9, 3, 3, 3, 3, 5.5, 8, 5.5, 8, 8.5, 3, 8.5, 3, 11, 9, 11, 9, 14, 0, 14]],
  F: [9, [0, 0, 9, 0, 9, 3, 3, 3, 3, 6, 8, 6, 8, 9, 3, 9, 3, 14, 0, 14]],
  G: [10, [2, 0, 10, 0, 10, 3, 4, 3, 3, 4, 3, 10, 4, 11, 7, 11, 7, 9, 5, 9, 5, 6.5, 10, 6.5, 10, 14, 2, 14, 0, 12, 0, 2]],
  H: [10, [0, 0, 3, 0, 3, 5.5, 7, 5.5, 7, 0, 10, 0, 10, 14, 7, 14, 7, 8.5, 3, 8.5, 3, 14, 0, 14]],
  I: [3, [0, 0, 3, 0, 3, 14, 0, 14]],
  K: [10, [0, 0, 3, 0, 3, 5, 6.3, 0, 10, 0, 6, 6.7, 10, 14, 6.3, 14, 3, 8.6, 3, 14, 0, 14]],
  L: [9, [0, 0, 3, 0, 3, 11, 9, 11, 9, 14, 0, 14]],
  N: [10, [0, 0, 3, 0, 7, 7.5, 7, 0, 10, 0, 10, 14, 7, 14, 3, 6.5, 3, 14, 0, 14]],
  O: [10, ...O],
  R: [10, [0, 0, 8, 0, 10, 2, 10, 7, 8.4, 8.7, 10, 14, 6.7, 14, 5.3, 9, 3, 9, 3, 14, 0, 14], [3, 3, 6, 3, 7, 4, 7, 5.2, 6, 6.2, 3, 6.2]],
  S: [10, [2, 0, 10, 0, 10, 3, 4, 3, 3, 4, 3, 5, 4, 5.5, 8, 5.5, 10, 7.5, 10, 12, 8, 14, 0, 14, 0, 11, 6, 11, 7, 10, 7, 9, 6, 8.5, 2, 8.5, 0, 6.5, 0, 2]],
  T: [10, [0, 0, 10, 0, 10, 3, 6.5, 3, 6.5, 14, 3.5, 14, 3.5, 3, 0, 3]],
  U: [10, [0, 0, 3, 0, 3, 10, 4, 11, 6, 11, 7, 10, 7, 0, 10, 0, 10, 12, 8, 14, 2, 14, 0, 12]],
  V: [10, [0, 0, 3.2, 0, 5, 9, 6.8, 0, 10, 0, 6.6, 14, 3.4, 14]],
  W: [14, [0, 0, 3, 0, 4, 8.5, 5.7, 3, 8.3, 3, 10, 8.5, 11, 0, 14, 0, 11.8, 14, 8.8, 14, 7, 8, 5.2, 14, 2.2, 14]],
  1: [8, [2, 0, 6, 0, 6, 11, 8, 11, 8, 14, 0, 14, 0, 11, 3, 11, 3, 4.5, 0, 4.5, 0, 2]],
  2: [10, [0, 0, 8, 0, 10, 2, 10, 6.5, 8, 8.5, 4, 8.5, 3, 9.5, 3, 11, 10, 11, 10, 14, 0, 14, 0, 7.5, 2, 5.5, 6, 5.5, 7, 4.8, 7, 4, 6, 3, 0, 3]],
  3: [10, [0, 0, 8, 0, 10, 2, 10, 6, 9, 7, 10, 8, 10, 12, 8, 14, 0, 14, 0, 11, 6, 11, 7, 10, 7, 9, 6.5, 8.5, 3, 8.5, 3, 5.5, 6.5, 5.5, 7, 5, 7, 4, 6, 3, 0, 3]],
  "!": [3.5, [0, 0, 3.5, 0, 3, 9, 0.5, 9], [0.2, 11, 3.3, 11, 3.3, 14, 0.2, 14]],
  ".": [3, [0, 11, 3, 11, 3, 14, 0, 14]],
  " ": [5],
};
const GAP = 1.6, SKEW = 0.16;
const within = (g, x, y) => {
  let odd = false;
  for (let s = 1; s < g.length; s++) for (let q = g[s], i = 0, j = q.length - 2; i < q.length; j = i, i += 2)
    if (q[i + 1] > y !== q[j + 1] > y && x < ((q[j] - q[i]) * (y - q[i + 1])) / (q[j + 1] - q[i + 1]) + q[i]) odd = !odd;
  return odd;
};

/** Which pixels a word covers at so many pixels to a unit, leaning a little, as { w, h, has }. */
const kept = new Map();
function drawn(word, k) {
  const key = word + k;
  if (kept.has(key)) return kept.get(key);
  const long = [...word].reduce((sum, ch) => sum + GLYPHS[ch][0] + GAP, -GAP), h = Math.round(14 * k), lean = SKEW * h, w = Math.ceil(long * k + lean), bits = new Uint8Array(w * h);
  let left = 0;
  for (const ch of word) {
    const g = GLYPHS[ch];
    for (let y = 0; y < h; y++) {
      const from = left * k + (1 - (y + 0.5) / h) * lean;
      for (let x = Math.max(0, Math.floor(from)); x < Math.min(w, from + g[0] * k + 1); x++) if (within(g, (x + 0.5 - from) / k, (y + 0.5) / k)) bits[y * w + x] = 1;
    }
    left += g[0] + GAP;
  }
  const out = { w, h, has: (x, y) => x >= 0 && y >= 0 && x < w && y < h && bits[y * w + x] === 1 };
  kept.set(key, out);
  return out;
}

export function draw(p, t, o) {
  const FACE = o.face.map(hex), INK = hex(o.ink), GLOW = hex(o.glow), WHITE = hex("#ffffff"), S = o.seed;
  const HIT = 0.15, OUT = HIT + o.hold, END = OUT + 0.25;
  if (t >= END + 0.1) return;
  const gone = seg(t, OUT, END), since = t - HIT;
  // the band behind it, that opens from the middle and closes to a line
  const open = Math.round((o.small ? 40 : 34) * (t < HIT ? t / HIT : 1 - gone) * (o.size / 4 + 0.15));
  for (let y = -open; y < open; y++) {
    const edge = y === -open || y === open - 1, x0 = -213, x1 = 214;
    for (let x = x0; x < x1; x++) {
      const far = 1 - Math.abs(x) / 214;
      p.blend(x, y, edge ? GLOW : INK, clamp(far * 2.2) * (edge ? 0.9 : 0.62));
    }
  }
  const shake = since >= 0 && since < 0.25 ? Math.round((1 - since / 0.25) * 4) * (Math.floor(t * 20) % 2 ? 1 : -1) : 0;
  const write = (word, k, cy, flash, dir) => {
    const m = drawn(word, k), left = -Math.round(m.w / 2), top = Math.round(cy - m.h / 2), deep = Math.max(2, Math.round(k));
    const shine = ((t - HIT - 0.2) / 0.35) * (m.w + 60) - 30;
    // when it goes, its rows are torn off to both sides
    const move = (y) => (gone > 0 ? Math.round((Math.floor(y / 4) % 2 ? 1 : -1) * gone ** 2 * 260) : 0) + dir;
    const show = (y) => gone < 0.55 || rand(S, Math.floor(y / 4), 5) > gone;
    for (let y = -2; y < m.h + deep + 2; y++) {
      if (!show(y)) continue;
      const dx = left + move(y);
      for (let x = -2; x < m.w + deep + 2; x++) {
        if (m.has(x, y)) continue;
        let near = false;
        for (let d = 0; d <= deep && !near; d++) for (let a = -2; a <= 2 && !near; a++) for (let b = -2; b <= 2 && !near; b++) if (a * a + b * b <= 5) near = m.has(x - a, y - b - d);
        if (near) p.blend(dx + x, top + y, INK, 1);
      }
      for (let x = 0; x < m.w; x++) {
        let side = false;
        if (!m.has(x, y)) { // how thick the letters are, under them
          for (let d = 1; d <= deep && !side; d++) side = m.has(x, y - d);
          if (side) p.blend(dx + x, top + y, mix(FACE[3], INK, 0.45), 1);
          continue;
        }
        const v = y / m.h, light = !m.has(x, y - 1) || !m.has(x - 1, y), dark = !m.has(x, y + 1) || !m.has(x + 1, y);
        let c = v < 0.3 ? FACE[1] : v < 0.5 ? mix(FACE[1], FACE[0], 0.55) : v < 0.56 ? FACE[3] : v < 0.8 ? FACE[2] : mix(FACE[2], FACE[1], 0.5);
        if (light) c = FACE[0]; else if (dark) c = FACE[3];
        const s = x + y * 0.5 - shine;
        if (flash || (s > 0 && s < 9) || (s > 13 && s < 16)) c = WHITE;
        p.blend(dx + x, top + y, c, 1);
      }
    }
  };
  const main = o.small ? 12 : 0;
  // it comes in far too large, and is at its size when it hits
  if (since < 0) { const u = t / HIT; if (t > 0.04) write(o.word, o.size * (1.9 - 0.9 * u), main, true, 0); }
  else if (t < END) write(o.word, o.size, main + shake * 0.5, since < 0.09, shake);
  if (o.small && since > 0.05 && t < END) write(o.small, Math.max(1.4, o.size * 0.42), -28 + Math.round(Math.max(0, 0.15 - since) * -100), since < 0.12, 0);
  if (since < 0) return;
  // the hit: speed lines and sparks that fly out from behind it
  const half = drawn(o.word, o.size).w / 2;
  for (let n = 0; n < 34; n++) {
    const age = since / (0.25 + rand(S, n, 1) * 0.3);
    if (age >= 1) continue;
    const side = n % 2 ? 1 : -1, from = half * (0.5 + rand(S, n, 2) * 0.5), y0 = (rand(S, n, 3) - 0.5) * 60 + main;
    const at = (a) => [side * (from + 130 * rand(S, n, 4) * (1 - (1 - a) ** 2) + 12 * a), y0 * (1 + 0.5 * a) + 14 * a * a];
    p.line(...at(Math.max(0, age - 0.2)), ...at(age), age < 0.3 ? WHITE : age < 0.65 ? FACE[1] : FACE[2]);
  }
}
