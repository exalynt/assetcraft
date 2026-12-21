/*
 * What a scene shows at a moment, and what's at a place in it. It's all in the game's own pixels, and
 * none of it knows about React or the page. assetcraft/scenes/preview.py shows the same tracks in Python.
 */
import { placesOf, putAt, turned, viewedAt, type Area } from "./moving.ts";
import type { Asset, Entry, Piece, Played, Script, Track } from "./types.ts";

export type { Area };
/* `x` and `y` are of its left top corner, which it's turned around. */
export type Cell = { track: Track; cell: number; x: number; y: number; turn?: number };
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

/* Everything that's there at this moment, back to front. */
export function cellsAt(tracks: Track[], t: number): Cell[] {
  return tracks.flatMap((track) => {
    const cell = cellAt(track, t);
    return cell === null ? [] : placesOf(track, t).map((put) => ({ track, cell, ...put }));
  });
}

export const covers = ({ track, x, y, turn }: Cell, [w, h]: [number, number]) =>
  !turn && y <= 0 && y + track.h >= h && (!!track.repeats || (x <= 0 && x + track.w >= w));

/* The pixel of its own picture that's at this place. */
const pixelAt = (c: Cell, x: number, y: number) => (c.turn ? turned(x + 0.5 - c.x, y + 0.5 - c.y, -c.turn).map(Math.floor) : [x - c.x, y - c.y]);

/*
 * What's at a place that's pointed at, the likeliest first: those with a pixel there from front to back, and then those that it's only inside the
 * outlines of, since a small sprite is hard to hit. What fills the scene, such as its background or the rain, only comes after all of those.
 */
export function pointed(cells: Cell[], size: [number, number], x: number, y: number, solid: (c: Cell) => Solid): Cell[] {
  const front = cells.toReversed();
  const near = front.filter((c) => !covers(c, size));
  const on = (c: Cell) => {
    const [px, py] = pixelAt(c, x, y);
    return solid(c).at(px, py);
  };
  const within = (c: Cell) => {
    const { area } = solid(c);
    const [px, py] = pixelAt(c, x, y);
    return !!area && px >= area.x && px < area.x + area.w && py >= area.y && py < area.y + area.h;
  };
  const hit = near.filter(on);
  return [...hit, ...near.filter((c) => !hit.includes(c) && within(c)), ...front.filter((c) => !near.includes(c) && on(c))];
}

/*
 * What a track is a layer of: in a scene one of its objects, with all that it wears, or else what comes on by itself. In a state it's one of its
 * pieces, and the first has no key.
 */
export const layerOf = (track: Track, scene: boolean) => (scene ? (track.owner ?? `+${track.asset}`) : (track.piece ?? ""));

export type Layer = { key: string; tracks: Track[] };

/* All that's ever in the picture, with the front one first. */
export function layersOf(tracks: Track[], scene: boolean): Layer[] {
  const found = Map.groupBy(tracks.toReversed(), (track) => layerOf(track, scene));
  return [...found].map(([key, list]) => ({ key, tracks: list.toReversed() }));
}

/* The one of these that a click is for. Another click where the picked one is goes to the one behind it, and after the last to the front one again. */
export function nextOf(keys: string[], picked: string | null): string | null {
  const at = picked === null ? -1 : keys.indexOf(picked);
  return keys.length ? keys[(at + 1) % keys.length] : null;
}

/*
 * Where one of a state's pieces is at a moment, by the pixel that its place is of, and where that's counted from: the first piece's frame, or the spot
 * that it follows. Both are in the picture. While a piece isn't there, it's where it comes on.
 */
export function placeAt({ pieces = [], script }: Played, key: string, t: number): { zero: [number, number]; point: [number, number] | null } {
  const find = (piece: Piece | undefined, first: boolean): [number, number] | null => {
    const mine = (script?.tracks ?? []).filter((track) => (first ? !track.piece : track.piece === piece?.key));
    const track = mine.find((one) => cellAt(one, t) !== null) ?? mine[0];
    if (!track) return null;
    const { x, y } = putAt(track, t, piece?.by);
    return [Math.round(x), Math.round(y)];
  };
  const piece = pieces.slice(1).find((p) => p.key === key);
  const point = piece ? find(piece, false) : null;
  const [right, down] = piece?.offset ?? [0, 0];
  if (point && piece?.follows) return { zero: [point[0] - right, point[1] - down], point };
  return { zero: find(pieces[0], true) ?? [0, 0], point };
}

/*
 * Where a scene's places are counted from in the picture, and where this one is in it, once the view has moved. Without a key, that's as it is for what
 * scrolls with the view.
 */
export function seenFrom({ script }: Played, key: string | null, t: number | null, at: [number, number] | null): ReturnType<typeof placeAt> {
  const track = key === null ? undefined : script?.tracks.find((one) => layerOf(one, true) === key && cellAt(one, t ?? 0) !== null);
  const zero: [number, number] = t === null ? [0, 0] : viewedAt(track ? track.moves?.at(-1)?.view : script?.view, t);
  return { zero, point: at && [at[0] + zero[0], at[1] + zero[1]] };
}

/* The nearest moment before or after this one that anything in the picture is different. */
export function changeFrom(tracks: Track[], t: number, by: 1 | -1, length: number): number {
  const moments = tracks.flatMap((track) => {
    const { at, until, from, every, steps, points } = track;
    const lasts = steps.reduce((sum, [, ms]) => sum + ms, 0);
    const round = every ? Math.floor((t - from) / every) : 0;
    const starts = steps.map((_, n) => steps.slice(0, n).reduce((sum, [, ms]) => sum + ms, 0));
    const rounds = every && lasts ? [round - 1, round, round + 1] : [0];
    const cells = rounds.flatMap((n) => starts.map((start) => from + n * (every ?? 0) + start));
    return [at, ...(until === null ? [] : [until]), ...[...cells, ...points.map(([since]) => since)].filter((ms) => ms > at && (until === null || ms < until))];
  });
  const other = moments.filter((ms) => (by > 0 ? ms > t : ms < t) && ms >= 0 && ms < length);
  const next = by > 0 ? Math.min(length - 1, ...other) : Math.max(0, ...other);
  // What sways, turns or scrolls says nothing of when it's a pixel further, so that's looked for.
  const moving = tracks.filter((track) => track.moves && cellAt(track, t) !== null);
  const looks = (ms: number) => moving.map((track) => Object.values(putAt(track, ms)).map(Math.round).join(" ")).join();
  if (!moving.length) return next;
  const now = looks(t);
  for (let ms = t + by * LOOKS; by > 0 ? ms < next : ms > next; ms += by * LOOKS) if (looks(ms) !== now) return ms;
  return next;
}
const LOOKS = 10; // ms between two looks at it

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

/* A picture or an animation as a track of its own, over and over. */
export function trackOf({ item, asset }: Entry): Track {
  const { w, h, cols, steps } = item.picture!;
  const every = steps.reduce((sum, [, ms]) => sum + ms, 0) || null;
  const when = { at: 0, until: null, from: 0, every, hold: true, steps, points: [[0, 0, 0]] as Track["points"] };
  return { ...when, owner: asset.object, object: asset.object, asset: asset.id, file: item.file, stamp: item.stamp, w, h, cols, flip: false };
}

const alone = new WeakMap<Entry, Played>();

/* An asset as if it were a state with only that, so that it plays in the same way. assetcraft works out the real ones. */
export function aloneOf(entry: Entry): Played {
  let found = alone.get(entry);
  if (found) return found;
  const { item, asset } = entry;
  const { picture, sound } = item;
  const steps = picture?.steps ?? [];
  const length = sound ? Math.round(sound.seconds * 1000) : steps.reduce((sum, [, ms]) => sum + ms, 0) || 1000;
  const { file, stamp, numbers = [], cues = {} } = item;
  const piece: Piece = {
    ...{ key: asset.name, shows: `object:${asset.object}#${asset.name}`, asset: asset.id, sound: !!sound, comes: 0, ms: length, file, draft: item.draft },
    ...(steps.length ? { starts: steps.map((_, n) => steps.slice(0, n).reduce((sum, [, ms]) => sum + ms, 0)), numbers, cues, loop: !!picture!.loop } : {}),
  };
  const heard = { object: asset.object, asset: asset.id, name: asset.name, file, stamp, at: 0, until: length, loop: false, volume: 1 };
  const tracks = picture ? [trackOf(entry)] : [];
  found = {
    ...{ wrong: [], notes: [], repeat: !!picture?.loop, objects: [], still: tracks, pieces: [piece] },
    ...(picture ? { size: [picture.w, picture.h] } : {}),
    script: { length, steps: [], says: [], sounds: sound ? [heard] : [], tracks },
  };
  alone.set(entry, found);
  return found;
}

export const clock = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
/* The same in the editor, where a frame can be shorter than a tenth of a second. */
export const exactly = (ms: number) => `${(ms / 1000).toFixed(2)} s`;
/* A moment of a sound, as a player says it. One that's short needs its tenths. */
export const momentOf = (s: number, lasts: number) =>
  lasts < 10 ? `${s.toFixed(1)} s` : `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
