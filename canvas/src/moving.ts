/*
 * Where a track's picture is at a moment, with all that sways, turns and scrolls. assetcraft/scenes/moving.py does the same in Python, and timeline.py says
 * what each of a track's `moves` is.
 */
import type { Ease, Move, Track } from "./types.ts";

export type Area = { x: number; y: number; w: number; h: number };
/* Where a left top corner is, and how many degrees all of it is turned to the right around that. */
export type Put = { x: number; y: number; turn: number };

const EASES: Record<Ease, (f: number) => number> = {
  in: (f) => f * f,
  out: (f) => 1 - (1 - f) ** 2,
  both: (f) => (f < 0.5 ? 2 * f * f : 1 - 2 * (1 - f) ** 2),
};

type Going = [number, number, ...number[], Ease | null];

/* What goes from one value or place to another. Each part has when it starts, for how long, from where to where, and its ease. */
function valueAt(parts: Going[], t: number): number[] {
  const [at, ms, ...rest] = parts.findLast(([at]) => at <= t) ?? parts[0];
  const ease = rest.at(-1) as Ease | null;
  const values = rest.slice(0, -1) as number[];
  const f = ms ? Math.min(1, Math.max(0, (t - at) / ms)) : 1;
  const come = ease ? EASES[ease](f) : f;
  const half = values.length / 2;
  return values.slice(0, half).map((from, n) => from + (values[half + n] - from) * come);
}

const pointIn = (points: Track["points"], t: number) => points.findLast(([at]) => at <= t) ?? points[0];

/* A place after it's turned to the right around another. */
export function turned(x: number, y: number, degrees: number, [ax, ay]: [number, number] = [0, 0]): [number, number] {
  if (!degrees) return [x, y];
  const [sin, cos] = [Math.sin((degrees * Math.PI) / 180), Math.cos((degrees * Math.PI) / 180)];
  return [ax + (x - ax) * cos - (y - ay) * sin, ay + (x - ax) * sin + (y - ay) * cos];
}

/* How far the view has something moved at this moment. */
export const viewedAt = (view: Move["view"], t: number) => (view ? valueAt(view, t).map(Math.round) : [0, 0]) as [number, number];

function movedBy({ view, turns, sway }: Move, t: number): Put {
  const [right, down] = viewedAt(view, t);
  const turn = turns ? valueAt(turns, t)[0] : 0;
  if (!sway) return { x: right, y: down, turn };
  const out = Math.sin((2 * Math.PI * (t - sway.after)) / sway.ms);
  return { x: right + Math.round(sway.by[0] * out), y: down + Math.round(sway.by[1] * out), turn: turn + sway.turn * out };
}

/* Where its picture is, or with `off`, the place that's so far from the corner of it. */
export function putAt(track: Track, t: number, off: [number, number] = [0, 0]): Put {
  const at = track.round ? t % track.round : t;
  const [, left, top] = pointIn(track.points, at);
  let [x, y, turn] = [left + off[0], top + off[1], 0];
  for (const move of track.moves ?? []) {
    const by = movedBy(move, t);
    if (by.turn) {
      const [, ax, ay] = pointIn(move.around!, at);
      [x, y] = turned(x, y, by.turn, [ax, ay]);
    }
    [x, y, turn] = [x + by.x, y + by.y, turn + by.turn];
  }
  return { x, y, turn };
}

/* The room that a part of its picture takes there. */
export function boundsOf({ x, y, turn = 0 }: { x: number; y: number; turn?: number }, area: Area): Area {
  if (!turn) return { ...area, x: x + area.x, y: y + area.y };
  const places = [0, area.w].flatMap((dx) => [0, area.h].map((dy) => turned(area.x + dx, area.y + dy, turn)));
  const [xs, ys] = [places.map(([px]) => x + px), places.map(([, py]) => y + py)];
  const [left, top] = [Math.floor(Math.min(...xs)), Math.floor(Math.min(...ys))];
  return { x: left, y: top, w: Math.ceil(Math.max(...xs)) - left, h: Math.ceil(Math.max(...ys)) - top };
}

/* The same as `putAt`, once for each time that it's there in the picture. */
export function placesOf(track: Track, t: number): Put[] {
  const put = putAt(track, t);
  if (!track.repeats) return [put];
  const [every, wide] = track.repeats;
  const { x, w } = boundsOf(put, { x: 0, y: 0, w: track.w, h: track.h });
  const first = Math.floor(-(x + w) / every) + 1;
  return Array.from({ length: Math.max(0, Math.ceil((wide - x) / every) - first) }, (_, n) => ({ ...put, x: put.x + (first + n) * every }));
}

export const union = (areas: Area[]): Area => {
  const [x, y] = [Math.min(...areas.map((a) => a.x)), Math.min(...areas.map((a) => a.y))];
  return { x, y, w: Math.max(...areas.map((a) => a.x + a.w)) - x, h: Math.max(...areas.map((a) => a.y + a.h)) - y };
};

const SEEN = 48; // moments in its longest sway

/* The room that a part of its picture ever takes while it only sways where it is. */
export function sweptBy(track: Track, area: Area): Area {
  const round = Math.max(0, ...(track.moves ?? []).map((move) => move.sway?.ms ?? 0));
  return union(Array.from({ length: round ? SEEN : 1 }, (_, n) => boundsOf(putAt(track, (n * round) / SEEN), area)));
}
