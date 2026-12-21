/*
 * What a scene shows at a moment, and what's at a place in it. It's all in the game's own pixels, and
 * none of it knows about React or the page. assetcraft/scenes/preview.py shows the same tracks in Python.
 */
import type { Asset, Script, Track } from "./types.ts";

export type Cell = { track: Track; cell: number; x: number; y: number };
export type Area = { x: number; y: number; w: number; h: number };
/* Which pixels of a frame have something on them. */
export type Solid = { area: Area | null; at: (x: number, y: number) => boolean };

/* Which of its frames a track shows, or null when it shows nothing. */
export function cellAt(track: Track, t: number): number | null {
  if (t < track.at || (track.until !== null && t >= track.until)) return null;
  if (!track.steps.length) return 0;
  let since = t - track.from;
  if (track.every) since %= track.every;
  for (const [cell, ms] of track.steps) {
    if (since < ms) return cell;
    since -= ms;
  }
  return track.hold ? track.steps.at(-1)![0] : null;
}

export function pointAt(track: Track, t: number): [number, number] {
  const at = track.round ? t % track.round : t;
  const [, x, y] = track.points.findLast((p) => p[0] <= at) ?? track.points[0];
  return [x, y];
}

/* Everything that's there at this moment, back to front. */
export function cellsAt(tracks: Track[], t: number): Cell[] {
  return tracks.flatMap((track) => {
    const cell = cellAt(track, t);
    if (cell === null) return [];
    const [x, y] = pointAt(track, t);
    return [{ track, cell, x, y }];
  });
}

export const covers = ({ track, x, y }: Cell, [w, h]: [number, number]) => x <= 0 && y <= 0 && x + track.w >= w && y + track.h >= h;

/*
 * What's meant by a place that's pointed at: the front one with a pixel there, or else the one that it's inside the outlines of, since a small
 * sprite is hard to hit. What fills the scene, such as its background or the rain, only comes after all of those.
 */
export function pointed(cells: Cell[], size: [number, number], x: number, y: number, solid: (c: Cell) => Solid): Cell | null {
  const front = cells.toReversed();
  const near = front.filter((c) => !covers(c, size));
  const on = (c: Cell) => solid(c).at(x - c.x, y - c.y);
  const within = (c: Cell) => {
    const { area } = solid(c);
    return !!area && x >= c.x + area.x && x < c.x + area.x + area.w && y >= c.y + area.y && y < c.y + area.y + area.h;
  };
  return near.find(on) ?? near.find(within) ?? front.filter((c) => !near.includes(c)).find(on) ?? null;
}

/* Where it is after so many ms more, whether it started over, and whether that's the end of it. */
export function onward(t: number, ms: number, length: number, repeat: boolean): { t: number; again: boolean; over: boolean } {
  const to = t + ms;
  if (to < length) return { t: to, again: false, over: false };
  return repeat ? { t: to % length, again: true, over: false } : { t: length - 1, again: false, over: true };
}

/* A moment that says the most of it by itself: just after something comes on in it, or else some way in. */
export function telling({ length, says }: Script): number {
  const first = says.find(([at]) => at > 0)?.[0];
  return first === undefined ? length / 3 : Math.min(first + 60, length - 1);
}

/* How many versions an overlay has: they're one under the other in its sheets. */
export function versionsOf(asset: Asset): number {
  const p = asset.items.find((i) => i.on && i.picture)?.picture;
  if (!p) return 0;
  const frames = Math.max(0, ...p.steps.map(([cell]) => cell)) + 1;
  return Math.max(1, Math.floor(p.rows / Math.ceil(frames / p.cols)));
}

export const clock = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
