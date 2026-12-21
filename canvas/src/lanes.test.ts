import { describe, expect, it } from "vitest";
import {
  blocksOf,
  columnAt,
  columnOf,
  columnsFor,
  columnsOf,
  fitted,
  frameAt,
  frameFrom,
  inRound,
  lanesOf,
  later,
  momentAt,
  runsOf,
  sight,
  startOf,
  stepped,
  tieOf,
  waitingFor,
} from "./lanes.ts";
import type { Piece, Track } from "./types.ts";

const piece = (key: string, comes: number, ms: number | null, more: Partial<Piece> = {}): Piece => ({
  ...{ key, shows: `object:toad#${key.split(":")[0]}`, asset: `toad/${key.split(":")[0]}/effect`, sound: false, comes, ms },
  ...more,
});
/* Four frames, the second twice as long as the others. */
const KICK = piece("kick", 0, 500, { starts: [0, 100, 300, 400], numbers: [0, 3, 4, 7], cues: { hit: 300 } });
const columns = columnsOf(KICK, 1100);

describe("a state by its frames", () => {
  it("knows from when to when the frame at a moment is shown, also after the last", () => {
    expect([150, 300, 520].map((ms) => columnOf(columns, ms))).toEqual([
      { from: 100, to: 300 },
      { from: 300, to: 400 },
      { from: columns.ends, to: startOf(columns, 5) },
    ]);
  });
  it("has all its rounds alike when it goes on and on", () => {
    expect([inRound(columns, { ...KICK, loop: true }, columns.ends + 150), inRound(columns, KICK, 650)]).toEqual([150, 650]);
  });
  it("has each frame as wide as the others, however long it's shown", () => {
    expect([0, 100, 200, 300, 450].map((ms) => columnAt(columns, ms))).toEqual([0, 1, 1.5, 2, 3.5]);
    expect([0, 1, 3].map((n) => startOf(columns, n))).toEqual([0, 100, 400]);
    expect([99, 100, 499, 900].map((ms) => frameAt(columns, ms))).toEqual([0, 1, 3, 3]);
  });
  it("goes on after the last one for what comes on then", () => {
    expect(columnsFor(columns, [piece("spark", 300, 900)])).toBe(4);
    const smoke = piece("smoke", 625, 250);
    expect(columnAt(columns, 625)).toBe(5);
    expect(columnsFor(columns, [smoke])).toBe(8);
    expect(columnAt(columns, startOf(columns, 6))).toBe(6);
  });
  it("goes from frame to frame, also from between two, and never before the first", () => {
    expect([stepped(columns, 100, 1), stepped(columns, 200, 1), stepped(columns, 200, -1), stepped(columns, 100, -1)]).toEqual([300, 300, 100, 0]);
    expect([stepped(columns, 0, -1), stepped(columns, 400, 1)]).toEqual([0, 500]);
  });
  it("takes a loop's last frame for as long as it's shown", () => {
    const walk = piece("walk", 0, null, { starts: [0, 100], loop: true });
    expect(columnsOf(walk, 3000, [[0, 100], [1, 150]])).toEqual({ starts: [0, 100], ends: 250, frames: true }); // prettier-ignore
  });
  it("goes by equal parts of the time when there are no frames", () => {
    const { starts, frames } = columnsOf(piece("sign", 0, null), 3000);
    expect([frames, starts.length, starts[1]]).toEqual([false, 30, 100]);
    expect(columnsOf(piece("song", 0, 60000), 60000).starts).toHaveLength(60);
  });
  it("fits in the room there is, and shows only some frames of a very long one", () => {
    expect(fitted(8, 900, 61)).toEqual({ wide: 76, every: 1 });
    expect(fitted(77, 900, 200)).toEqual({ wide: 12, every: 4 });
  });
  it("has each asset on a line, with every time it comes on", () => {
    const steps = [piece("step:2", 300, 500), piece("step", 100, 500), piece("glow", 0, null)];
    const [step, glow] = lanesOf(steps, columns, 4);
    expect(step.bars.map(({ piece, from, to }) => [piece.key, from, to])).toEqual([
      ["step", 1, 2],
      ["step:2", 2, 4],
    ]);
    expect(glow.bars.map(({ from, to }) => [from, to])).toEqual([[0, 4]]);
  });
});

it("goes to the frame before or after, and round at the ends", () => {
  const columns = { starts: [0, 100, 300], ends: 400, frames: true };
  expect([0, 150, 300, 399].map((t) => frameFrom(columns, t, 1, 3))).toEqual([100, 300, 0, 0]);
  expect([0, 100, 350].map((t) => frameFrom(columns, t, -1, 3))).toEqual([300, 0, 100]);
});

describe("when a piece comes on", () => {
  it("is so long after a cue, or only after some time", () => {
    expect(tieOf("kick.hit - 40")).toEqual({ to: "kick.hit", off: -40 });
    expect(tieOf("kick.hit")).toEqual({ to: "kick.hit", off: 0 });
    expect([tieOf(300), tieOf(undefined)]).toEqual([null, null]);
  });
  it("still waits for the same once it's moved", () => {
    expect([later("kick.hit", 100), later("kick.hit - 40", 40), later("kick.hit + 40", -100)]).toEqual(["kick.hit + 100", "kick.hit", "kick.hit - 60"]);
    expect([later(300, 100), later(300, -400), later(undefined, 100), later(undefined, 0)]).toEqual([400, 0, 100, null]);
  });
  it("tells which wait for a cue", () => {
    const pieces = [piece("spark", 0, 1, { after: "kick.hit + 40" }), piece("smoke", 0, 1, { after: "kick.hits" }), piece("dust", 0, 1, { after: 40 })];
    expect(waitingFor(pieces, "kick.hit").map((p) => p.key)).toEqual(["spark"]);
  });
});

describe("a scene by its seconds", () => {
  const track = (asset: string, at: number, until: number | null, more: Partial<Track> = {}): Track => ({
    ...{ owner: "toad", object: "toad", asset, w: 1, h: 1, cols: 1, steps: [], from: at, every: null, hold: true, flip: false, points: [] },
    ...{ at, until },
    ...more,
  });
  it("has what an object does, one after the other", () => {
    const tracks = [
      track("toad/hop/animation", 0, 400, { state: "hopping" }),
      track("toad/hop/animation", 400, 600, { state: "hopping", from: 0, flip: true }), // it turned around
      track("toad/hop/animation", 600, 900, { state: "hopping" }), // once more
      track("toad/hop/animation", 900, 1000, { state: "leaping" }),
      track("toad/mud/animation", 0, 1000),
      track("toad/splash/effect", 100, 300, { piece: "splash" }),
      track("frog/idle/animation", 0, null, { owner: "frog" }),
    ];
    const blocks = blocksOf(tracks, "toad", 1000, (t) => !t.asset.includes("mud"));
    expect(blocks.map((b) => [b.state, b.at, b.to])).toEqual([
      ["hopping", 0, 600],
      ["hopping", 600, 900],
      ["leaping", 900, 1000],
    ]);
  });
  it("has what comes on in as few rows as it takes, steps as one, and nothing that's there all the time", () => {
    const heard = (asset: string, at: number, until: number | null) => ({ asset: `toad/${asset}/sfx`, at, until });
    const runs = runsOf(
      [heard("rain", 0, 5000), heard("step", 0, 400), heard("step", 300, 700), heard("step", 900, 1200), heard("hit", 600, 700), heard("hit", 700, 800)],
      5000,
    );
    expect(runs.map((r) => [r.name, r.at, r.to, r.row])).toEqual([
      ["step", 0, 700, 0],
      ["hit", 600, 800, 1],
      ["step", 900, 1200, 0],
    ]);
  });
});

it("finds the moment at any place between the frames, and after the last", () => {
  const c = { starts: [0, 100, 400], ends: 500, frames: true };
  expect([0, 0.5, 1.5, 2.5, -1].map((column) => momentAt(c, column))).toEqual([0, 50, 250, 450, 0]);
  for (const ms of [30, 250, 480, 900]) expect(momentAt(c, columnAt(c, ms))).toBeCloseTo(ms, -1);
});

describe("keeping the moment in sight", () => {
  it("moves nothing when it starts or stops playing", () => {
    for (const x of [0, 300, 700, 990]) {
      const { left, hold } = sight(x, 0, 1000, null);
      expect(left).toBe(0);
      expect(sight(x, left, 1000, hold).left).toBe(0);
    }
  });

  it("goes along bit by bit while it plays, and back when it starts over", () => {
    const { hold } = sight(700, 0, 1000, null);
    expect(sight(702, 0, 1000, hold)).toEqual({ left: 2, hold });
    expect(sight(0, 900, 1000, hold).left).toBe(0);
  });

  it("goes to a moment that's out of sight", () => {
    expect(sight(3000, 0, 1000, null).left).toBe(2600);
    expect(sight(500, 2600, 1000, null).left).toBe(100);
  });
});
