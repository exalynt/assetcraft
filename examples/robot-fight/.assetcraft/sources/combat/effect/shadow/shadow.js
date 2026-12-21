import { hex } from "../../core/index.js";

export const meta = {
  name: "Floor shadow",
  desc: "A soft, flat shadow under a robot's feet, darkest in the middle, so that it stands on the wet floor instead of in front of it.",
  tags: ["shadow", "floor", "loop"],
  size: [80, 16], origin: [40, 8], duration: 1, loop: true, fps: 1, bg: "ground",
  options: { color: "#0a0720", wide: 34, high: 5 },
};

export function draw(p, t, o) {
  const c = hex(o.color);
  // three flat steps and not a gradient, as pixel art would have it
  for (const [size, a] of [[1, 0.28], [0.8, 0.3], [0.55, 0.35]]) {
    const w = o.wide * size, h = o.high * size;
    for (let y = -Math.ceil(h); y < h; y++) for (let x = -Math.ceil(w); x < w; x++)
      if (((x + 0.5) / w) ** 2 + ((y + 0.5) / h) ** 2 <= 1) p.blend(x, y, c, a);
  }
}
