import { hex, rand } from "../../core/index.js";

export const meta = {
  name: "Health loss",
  desc: "A hit on a health bar: what was lost flashes white with a burst of sparks, stays there pale for a moment, and then burns away toward what's left. Its origin is where the health ends now, in the middle of the bar's height.",
  tags: ["ui", "health", "hit", "once"],
  size: [80, 48], origin: [23, 24], duration: 0.95, loop: false, fps: 20, bg: "dark",
  options: { palette: ["#ffffff", "#ffe08a", "#ff8a3c", "#dfe4f5", "#8d95b8"], wide: 34, high: 6, seed: 3 },
};
const FLASH = 0.15, HOLD = 0.32, GONE = 0.8;

export function draw(p, t, o) {
  const [WHITE, PALE, ORANGE, LOST, SHADE] = o.palette.map(hex), S = o.seed, top = -o.high / 2;
  const box = (x0, y0, x1, y1, c, a = 1) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) p.blend(x, y, c, a); };
  // what's left of what was lost: it waits, then runs out faster and faster
  const u = Math.max(0, Math.min(1, (t - HOLD) / (GONE - HOLD))), left = Math.round(o.wide * (1 - u ** 1.6));
  if (left > 0) {
    if (t < FLASH) {
      box(-1, top - 1, o.wide + 1, top + o.high + 1, PALE);
      box(0, top, o.wide, top + o.high, WHITE);
    } else {
      box(0, top, left, top + o.high, LOST);
      box(0, top, left, top + 1, WHITE);
      box(0, top + o.high - 1, left, top + o.high, SHADE);
      if (u > 0) box(Math.max(0, left - 2), top, left, top + o.high, ORANGE); // the edge that burns down
    }
  }
  // the hit: sparks that shoot out over the frame, and fall
  for (let n = 0; n < 14; n++) {
    const age = t / (0.28 + rand(S, n, 1) * 0.25);
    if (age >= 1) continue;
    const from = 4 + rand(S, n, 2) * (o.wide - 8), up = n % 3 ? -1 : 1, far = (rand(S, n, 3) - 0.35) * 26, high = 7 + rand(S, n, 4) * 11;
    const at = (a) => [from + far * a, up * (2 + high * (1 - (1 - a) ** 2)) + 7 * a * a];
    const [x0, y0] = at(Math.max(0, age - 0.22)), [x1, y1] = at(age);
    p.line(x0, y0, x1, y1, age < 0.35 ? WHITE : age < 0.65 ? PALE : ORANGE);
  }
  // embers off the edge as it drains
  for (let n = 0; n < 8; n++) {
    const born = HOLD + 0.03 + (n / 8) * (GONE - HOLD - 0.05), age = (t - born) / 0.2;
    if (age < 0 || age >= 1) continue;
    const v = (born - HOLD) / (GONE - HOLD), x = o.wide * (1 - v ** 1.6) + (1 + rand(S, n, 6) * 5) * age, y = -2 - (4 + rand(S, n, 7) * 6) * age;
    p.blend(x, y, age < 0.5 ? PALE : ORANGE, 1);
  }
}
