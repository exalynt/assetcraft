import { rand, wrap, hex } from "../../core/index.js";
import { trips } from "../weather/_lib.js";

export const meta = {
  name: "Rain splatter",
  desc: "Raindrops that burst on something standing in the rain, such as a head or a shoulder. It follows a spot on it, and `curve` is how much its top falls off to the sides.",
  tags: ["weather", "rain", "loop"],
  size: [48, 40], origin: [24, 26], duration: 1, loop: true, fps: 15, bg: "dark",
  options: { palette: ["#6fb1dc", "#bfe9ff", "#ffffff"], wide: 7, curve: 3, drops: 4, seed: 7 },
};

export function draw(p, t, o) {
  const [LOW, MID, TOP] = o.palette.map(hex), S = o.seed;
  trips(t, meta.duration, o.drops, S, 1, 1, (u, k, m, i) => {
    const j = wrap(k, m), x = (rand(S, i, j, 1) * 2 - 1) * o.wide, y = (x / o.wide) ** 2 * o.curve + 1, FALLS = 0.25;
    if (u < FALLS) { // the last of its fall, slanted as the rain is
      const up = (1 - u / FALLS) * 14, at = (d) => [x - (up + d) * 0.3, y - up - d];
      p.line(...at(5), ...at(2), LOW); p.line(...at(2), ...at(0), MID);
      return;
    }
    const age = (u - FALLS) / 0.45; // then it bursts: a wide flash, a crown of water, and droplets that fly off and fall
    if (age > 1) return;
    if (age < 0.35) for (let d = -2; d <= 2; d++) p.blend(x + d, y + (d * d) / 4, Math.abs(d) < 2 ? TOP : MID, 1);
    if (age < 0.6) for (const side of [-1, 1]) p.line(x + side * 2, y, x + side * (3 + 2 * age), y - 1 - 3 * Math.sin(Math.PI * Math.min(1, age * 1.6)), age < 0.25 ? TOP : MID);
    for (let n = 0; n < 4; n++) {
      const side = n % 2 ? 1 : -1, far = 3 + rand(S, i, j, n + 5) * 6, high = 4 + rand(S, i, j, n + 9) * 4;
      const dx = x + side * far * age, dy = y - high * 4 * age * (1 - age) + 3 * age * age, color = age < 0.4 ? TOP : age < 0.8 ? MID : LOW;
      p.blend(dx, dy, color, 1);
    }
  });
}
