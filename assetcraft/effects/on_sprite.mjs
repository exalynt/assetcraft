// Plays a pixelfx effect on a game's own sprite, instead of pixelfx's stand-in character, with the sprite drawn in it.
//
//   node on_sprite.mjs <pixelfx> <effect> <folder> <fps> [options as JSON]
//
// The folder has actor.json, from pixelfx.py, and gets frames.raw (RGBA, one frame after another) and frames.json.

import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [pixelfx, id, folder, fps, opts] = process.argv.slice(2);
const load = (path) => import(pathToFileURL(join(pixelfx, path)).href);
const { loadEffect } = await load("tools/lib/fxlib.mjs");
const { createFrame, clearFrame, createFx, composite, painterFor, actorAlphaOf } = await load("src/core/index.js");

const actor = JSON.parse(readFileSync(join(folder, "actor.json"), "utf8"));
actor.pixels = Uint32Array.from(actor.pixels);
actor.mask = { w: actor.w, h: actor.h, data: Uint8Array.from(actor.pixels, (c) => (c ? 1 : 0)) };

const { mod, meta } = await loadEffect(id);
const count = Math.max(1, Math.round(meta.duration * fps) + (meta.loop ? 0 : 1));

function render(margin) {
  const w = meta.size[0] + margin * 2, h = meta.size[1] + margin * 2, x = meta.origin[0] + margin, y = meta.origin[1] + margin;
  const frame = createFrame(w, h), fx = createFx(mod, { ...(opts ? JSON.parse(opts) : {}), actor, x, y }), frames = [];
  let cut = false;
  for (let i = 0; i < count; i++) {
    if (i) fx.update(1 / fps);
    clearFrame(frame);
    fx.draw(frame, "back");
    // Some effects draw the character themselves, or make it vanish. They say how much of it to show.
    const shown = actorAlphaOf(mod, meta.loop ? fx.t % meta.duration : Math.min(fx.t, meta.duration), fx.options);
    const p = painterFor(frame).place(x, y, !!fx.options.flip);
    actor.pixels.forEach((c, n) => c && p.dot(actor.x + (n % actor.w), actor.y + Math.floor(n / actor.w), c, shown));
    fx.draw(frame, "front");
    const rgba = composite(frame, new Uint8ClampedArray(w * h * 4), null);
    for (let n = 0; n < w * h && !cut; n++) if (rgba[n * 4 + 3] && (n < w || n >= w * (h - 1) || n % w === 0 || n % w === w - 1)) cut = true;
    frames.push(rgba);
  }
  return { w, h, pivot: [x, y], frames, cut };
}

// The effects were drawn for a small character, so a bigger one gets more room, until nothing reaches the edge.
let margin = Math.max(actor.w, actor.h), made = render(margin);
while (made.cut && margin < 320) made = render((margin *= 2));
writeFileSync(join(folder, "frames.raw"), Buffer.concat(made.frames.map((f) => Buffer.from(f.buffer))));
writeFileSync(join(folder, "frames.json"), JSON.stringify({ w: made.w, h: made.h, pivot: made.pivot, count, loop: !!meta.loop, cut: made.cut }));
