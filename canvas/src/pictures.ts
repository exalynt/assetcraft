/* Draws what a scene shows at a moment, in the game's own pixels. The page makes them larger, as it does with everything else on the canvas. */
import { fileUrl } from "./api.ts";
import { boundsOf, union } from "./moving.ts";
import type { Area, Cell, Solid } from "./player.ts";
import type { Track } from "./types.ts";

type Context = CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;

const images = new Map<string, HTMLImageElement>();
const solids = new Map<string, Solid>();
const EMPTY: Solid = { area: null, at: () => false };

/* A file as it is now. */
export type Sheet = Pick<Track, "file" | "stamp">;
/* Whether pictures are here: they're still on their way, all of them are, or one of them couldn't be had. */
export type Here = "waiting" | "there" | "missing";

const urlOf = (sheet: Sheet) => fileUrl({ file: sheet.file!, stamp: sheet.stamp! });

function askedFor(sheet: Sheet): HTMLImageElement {
  const url = urlOf(sheet);
  let image = images.get(url);
  if (!image) {
    image = new Image();
    image.src = url;
    images.set(url, image);
  }
  return image;
}

/* Its sheet, or null until it's there. */
export function imageOf(track: Track): HTMLImageElement | null {
  const image = askedFor(track);
  return image.complete && image.naturalWidth ? image : null;
}

export const allThere = (sheets: Sheet[]) => Promise.allSettled(sheets.filter((s) => s.file).map((s) => askedFor(s).decode()));

/* How it is with these now. It asks for none of them. */
export function hereOf(sheets: Sheet[]): Here {
  const mine = sheets.filter((s) => s.file).map((s) => images.get(urlOf(s)));
  if (mine.some((image) => image?.complete && !image.naturalWidth)) return "missing";
  return mine.every((image) => image?.complete) ? "there" : "waiting";
}

/* What couldn't be had is asked for again the next time it's needed, since assetcraft can be back. */
export function askAgain() {
  for (const [url, image] of images) if (image.complete && !image.naturalWidth) images.delete(url);
}

function drawCell(ctx: Context, image: HTMLImageElement, { track, cell }: Cell, x: number, y: number) {
  const { w, h, cols, flip } = track;
  ctx.save();
  ctx.translate(flip ? x + w : x, y);
  ctx.scale(flip ? -1 : 1, 1);
  ctx.drawImage(image, (cell % cols) * w, Math.floor(cell / cols) * h, w, h, 0, 0, w, h);
  ctx.restore();
}

/* All of it at one moment, but for what there's nothing of here. Light is added to what's behind it. */
export function draw(ctx: CanvasRenderingContext2D, cells: Cell[]) {
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.imageSmoothingEnabled = false;
  for (const c of cells) {
    const image = c.track.file && imageOf(c.track);
    if (!image) continue;
    ctx.save();
    if (c.track.light) ctx.globalCompositeOperation = "lighter";
    ctx.translate(c.x, c.y);
    if (c.turn) ctx.rotate((c.turn * Math.PI) / 180);
    drawCell(ctx, image, c, 0, 0);
    ctx.restore();
  }
}

/* Which of a frame's pixels have something on them, so that a click goes to what's seen there. */
export function solidOf(c: Cell): Solid {
  const { w, h } = c.track;
  if (!c.track.file) return { area: { x: 0, y: 0, w, h }, at: (x, y) => x >= 0 && y >= 0 && x < w && y < h };
  const image = imageOf(c.track);
  if (!image) return EMPTY;
  const key = `${image.src} ${w} ${c.cell} ${c.track.flip}`;
  let found = solids.get(key);
  if (!found) {
    const ctx = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true })!;
    drawCell(ctx, image, c, 0, 0);
    const { data } = ctx.getImageData(0, 0, w, h);
    const at = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && data[(y * w + x) * 4 + 3] > 40;
    let [left, top, right, bottom] = [w, h, -1, -1];
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) if (at(x, y)) [left, top, right, bottom] = [Math.min(left, x), Math.min(top, y), Math.max(right, x), Math.max(bottom, y)];
    found = right < 0 ? EMPTY : { area: { x: left, y: top, w: right - left + 1, h: bottom - top + 1 }, at };
    if (solids.size > 600) solids.clear();
    solids.set(key, found);
  }
  return found;
}

const used = new Map<string, Area>();

/* The part of its frame that a whole animation needs, by the pixels that have something on them in any of its frames. Null until its sheet is there. */
export function usedIn(track: Track): Area | null {
  const { w, h } = track;
  const all = { x: 0, y: 0, w, h };
  if (!track.file) return all;
  const image = imageOf(track);
  if (!image) return null;
  const key = `${image.src} ${w} ${track.flip} ${track.steps[0]?.[0]}`;
  let found = used.get(key);
  if (!found) {
    const ctx = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true })!;
    for (const cell of new Set(track.steps.length ? track.steps.map(([n]) => n) : [0])) drawCell(ctx, image, { track, cell, x: 0, y: 0 }, 0, 0);
    const { data } = ctx.getImageData(0, 0, w, h);
    let [left, top, right, bottom] = [w, h, -1, -1];
    for (let n = 3; n < data.length; n += 4) {
      if (data[n] <= 8) continue;
      const [x, y] = [(n >> 2) % w, Math.floor((n >> 2) / w)];
      [left, top, right, bottom] = [Math.min(left, x), Math.min(top, y), Math.max(right, x), Math.max(bottom, y)];
    }
    found = right < 0 ? all : { x: left, y: top, w: right - left + 1, h: bottom - top + 1 };
    used.set(key, found);
  }
  return found;
}

/* The room that all of these take together, by the pixels that have something on them. */
export function areaOf(cells: Cell[]): Area | null {
  const areas = cells.flatMap((c) => {
    const { area } = solidOf(c);
    return area ? [boundsOf(c, area)] : [];
  });
  return areas.length ? union(areas) : null;
}
