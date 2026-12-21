/*
 * What the editor has under the picture: a state's pieces by the frames of its first one, and a scene by its seconds.
 * None of it knows about React or the page, so it can be tested by itself.
 */
import type { Heard, Piece, Played, Track } from "./types.ts";

// ---------------------------------------------------------------- a state, by its frames

/*
 * What a state's pieces are lined up with: the frames of the first one, each as wide as any other however long it's shown. What has no frames,
 * such as a still picture or a sound, goes by equal parts of its time. `ends` is where the last one does.
 */
export type Columns = { starts: number[]; ends: number; frames: boolean };

const MOST = 60; // parts that something without frames has

export function columnsOf(lead: Piece, length: number, steps: [number, number][] = []): Columns {
  if (lead.starts && lead.starts.length > 1) {
    const ends = lead.starts.at(-1)! + (steps.at(-1)?.[1] ?? (lead.ms ?? length) - lead.starts.at(-1)!);
    return { starts: lead.starts, ends, frames: true };
  }
  const each = Math.ceil(length / MOST / 100) * 100;
  const n = Math.max(1, Math.ceil(length / each));
  return { starts: Array.from({ length: n }, (_, i) => i * each), ends: n * each, frames: false };
}

/* What comes after the last frame goes on in steps as long as the frames are on average. */
const mean = ({ starts, ends }: Columns) => ends / starts.length;

/* What a state that's played is lined up with, and the track of what leads it. */
export function linesOf({ pieces, script }: Played): { columns: Columns; track?: Track } | null {
  if (!pieces?.[0] || !script) return null;
  const track = script.tracks.find((t) => t.asset === pieces[0].asset && !t.piece);
  return { columns: columnsOf(pieces[0], script.length, track?.steps), track };
}

/* The same moment in the first round, for what goes on and on, since they're all alike. */
export const inRound = (c: Columns, lead: Piece, t: number) => (c.frames && lead.loop ? t % c.ends : t);

/* The frame that's shown at a moment, or the column after the last of them, from its start to its end. */
export function columnOf(c: Columns, ms: number): { from: number; to: number } {
  const n = Math.floor(columnAt(c, ms) + 1e-6);
  return { from: startOf(c, n), to: startOf(c, n + 1) };
}

/* How many columns from the left a moment is. */
export function columnAt(c: Columns, ms: number): number {
  const { starts, ends } = c;
  if (ms >= ends) return starts.length + (ms - ends) / mean(c);
  const n = Math.max(
    0,
    starts.findLastIndex((at) => at <= ms),
  );
  return n + Math.max(0, ms - starts[n]) / ((starts[n + 1] ?? ends) - starts[n]);
}

/* When a column starts. */
export const startOf = (c: Columns, column: number) => {
  const n = Math.max(0, Math.round(column));
  return n < c.starts.length ? c.starts[n] : Math.round(c.ends + (n - c.starts.length) * mean(c));
};

/* The moment that's so many columns from the left, also in the middle of one. */
export function momentAt(c: Columns, column: number): number {
  const n = Math.max(0, Math.floor(column));
  return startOf(c, n) + Math.max(0, column - n) * (startOf(c, n + 1) - startOf(c, n));
}

/* The frame that's shown at a moment, from 0. */
export const frameAt = (c: Columns, ms: number) => Math.min(c.starts.length - 1, Math.floor(columnAt(c, ms)));

/* The start of the frame before this moment, or of the one after it. */
export function stepped(c: Columns, ms: number, by: 1 | -1): number {
  const at = columnAt(c, ms);
  return startOf(c, by > 0 ? Math.floor(at + 1e-6) + 1 : Math.ceil(at - 1e-6) - 1);
}

/* The start of the frame that comes before or after the one that's shown. After the last of them comes the first again. */
export function frameFrom(c: Columns, ms: number, by: 1 | -1, columns: number): number {
  const n = Math.floor(columnAt(c, ms) + 1e-6) + by;
  return startOf(c, n < 0 ? columns - 1 : n >= columns ? 0 : n);
}

/* How many columns there are to show: all the frames, and for what comes on once those are over, as much as that takes. */
export function columnsFor(c: Columns, pieces: Piece[]): number {
  const late = pieces.filter((p) => p.comes >= c.ends).map((p) => columnAt(c, p.comes + Math.min(p.ms ?? 0, 2 * c.ends)));
  return Math.ceil(Math.max(c.starts.length, ...late.map((column) => column + 0.5)));
}

/*
 * How wide a column is, in screen pixels, and of how many frames one is drawn. All of them fit when they can. A very long one shows only some of
 * its frames, but still has a column for each, and goes on past the side when those would be too narrow to hit.
 */
export function fitted(columns: number, room: number, picture: number): { wide: number; every: number } {
  const wide = Math.min(76, Math.max(12, Math.floor(room / columns)));
  return { wide, every: Math.max(1, Math.ceil(Math.min(picture, 44) / wide)) };
}

/* `from` and `to` are in columns. */
export type Bar = { piece: Piece; from: number; to: number };
export type Lane = { asset: string; name: string; sound: boolean; bars: Bar[] };

/* Each asset on a line of its own, with every time that it comes on. */
export function lanesOf(pieces: Piece[], c: Columns, columns: number): Lane[] {
  return [...Map.groupBy(pieces, (p) => p.asset)].map(([asset, list]) => {
    const inOrder = list.toSorted((a, b) => a.comes - b.comes);
    const bars = inOrder.map((piece, n): Bar => {
      const from = columnAt(c, piece.comes);
      const until = piece.ms === null ? columns : columnAt(c, piece.comes + piece.ms);
      const next = inOrder[n + 1] ? columnAt(c, inOrder[n + 1].comes) : columns;
      return { piece, from, to: Math.max(from, Math.min(until, next, columns)) };
    });
    return { asset, name: asset.split("/")[1], sound: list[0].sound, bars };
  });
}

const TIED = /^(.+?)(?: ([+-]) (\d+))?$/;

/* What a piece waits for, such as kick.hit, and how many ms after that it comes on. Null when it only waits for some time. */
export function tieOf(after: Piece["after"] | null): { to: string; off: number } | null {
  if (typeof after !== "string") return null;
  const [, to, sign, ms] = TIED.exec(after)!;
  return { to, off: ms ? Number(ms) * (sign === "-" ? -1 : 1) : 0 };
}

/* What its doc has to say for a piece to come on so many ms later than it does. It still waits for the same. */
export function later(after: Piece["after"], by: number): number | string | null {
  const tie = tieOf(after);
  if (!tie) return Math.max(0, Math.round(((after as number | undefined) ?? 0) + by)) || (after === undefined ? null : 0);
  const off = Math.round(tie.off + by);
  return off ? `${tie.to} ${off < 0 ? "-" : "+"} ${Math.abs(off)}` : tie.to;
}

/* Those that wait for this cue, such as kick.hit. */
export const waitingFor = <T extends object>(pieces: T[], cue: string): T[] =>
  pieces.filter((p) => "after" in p && typeof p.after === "string" && tieOf(p.after)?.to === cue);

/*
 * How far the lines are scrolled to have this moment in sight. They stay where they are for as long as it is. While it plays, `hold` is how far from
 * the left the moment gets before they go along: where it was when it started, so that playing and pausing move nothing by themselves.
 */
export function sight(x: number, left: number, room: number, hold: number | null): { left: number; hold: number } {
  const last = room - 8;
  const seen = x >= left && (hold !== null || x <= left + last);
  const from = seen ? left : Math.max(0, Math.round(x - room * 0.4));
  if (hold === null) return { left: from, hold: Math.min(last, Math.max(room * 0.6, x - from)) };
  return { left: Math.max(from, Math.round(x - hold)), hold };
}

// ---------------------------------------------------------------- a scene, by its seconds

/* One thing that an object does: a state of it, or only an asset. */
export type Block = { state: string | null; object: string; asset: string; file?: string; track: Track; at: number; to: number };

const during = (length: number, at: number, until: number | null) => ({ at: Math.max(0, at), to: Math.min(length, until ?? length) });

/* What this one does from the start to the end. `leads` says whether a track is what it does, and not something that it only wears. */
export function blocksOf(tracks: Track[], key: string, length: number, leads: (t: Track) => boolean): Block[] {
  const out: Block[] = [];
  for (const track of tracks.filter((t) => t.owner === key && !t.piece && leads(t)).toSorted((a, b) => a.at - b.at)) {
    const { at, to } = during(length, track.at, track.until);
    const before = out.at(-1);
    // It turned around, or put something on, while it went on with the same.
    if (before && before.state === (track.state ?? null) && before.asset === track.asset && before.track.from === track.from) before.to = to;
    else if (to > at) out.push({ state: track.state ?? null, object: track.object, asset: track.asset, file: track.file, track, at, to });
  }
  return out;
}

export type Run = { asset: string; name: string; at: number; to: number; row: number };

/* What comes on in a scene, in as few rows as it takes. What's there all the time says nothing here, and one after another of the same, such as steps, are one. */
export function runsOf(list: (Pick<Heard, "asset" | "at"> & { until: number | null })[], length: number): Run[] {
  const runs: Run[] = [];
  const open = new Map<string, Run>();
  for (const one of list.toSorted((a, b) => a.at - b.at)) {
    const { at, to } = during(length, one.at, one.until);
    if (to <= at || (at <= 0 && to >= length)) continue;
    const before = open.get(one.asset);
    if (before && at <= before.to) {
      before.to = Math.max(before.to, to);
      continue;
    }
    const run = { asset: one.asset, name: one.asset.split("/")[1], at, to, row: 0 };
    open.set(one.asset, run);
    runs.push(run);
  }
  const ends: number[] = [];
  for (const run of runs) {
    const free = ends.findIndex((end) => end <= run.at);
    run.row = free < 0 ? ends.length : free;
    ends[run.row] = run.to;
  }
  return runs;
}
