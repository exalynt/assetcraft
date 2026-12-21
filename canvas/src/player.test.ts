import { describe, expect, it } from "vitest";
import {
  cellAt,
  cellsAt,
  changeFrom,
  layersOf,
  momentOf,
  nextOf,
  onward,
  placeAt,
  pointAt,
  pointed,
  telling,
  versionsOf,
  type Cell,
  type Solid,
} from "./player.ts";
import type { Asset, Played, Script, Track } from "./types.ts";

const track = (more: Partial<Track> = {}): Track => ({
  ...{ owner: "toad", object: "toad", asset: "toad/hop/animation", file: "hop.webp", stamp: "1", w: 10, h: 10, cols: 3, flip: false, hold: false },
  ...{ at: 100, until: 1000, from: 100, every: null, points: [[100, 5, 5]] },
  steps: [
    [0, 50],
    [1, 50],
    [2, 50],
  ],
  ...more,
});
const solid = (area = { x: 2, y: 2, w: 6, h: 6 }, at = (x: number, y: number) => x === 5 && y === 5): Solid => ({ area, at });
const cell = (owner: string, more: Partial<Track> = {}, x = 0, y = 0): Cell => ({ track: track({ owner, ...more }), cell: 0, x, y });

describe("what a track shows", () => {
  it("is nothing before it's there, and once it's gone", () => {
    expect([cellAt(track(), 99), cellAt(track({ hold: true }), 1000), cellAt(track({ until: null, hold: true }), 5000)]).toEqual([null, null, 2]);
  });
  it("goes by its steps, and then it's gone or holds its last", () => {
    expect([100, 149, 150, 249].map((t) => cellAt(track(), t))).toEqual([0, 0, 1, 2]);
    expect([cellAt(track(), 250), cellAt(track({ hold: true }), 250)]).toEqual([null, 2]);
  });
  it("starts over when it goes on and on", () => {
    expect([250, 300, 400].map((t) => cellAt(track({ every: 150 }), t))).toEqual([0, 1, 0]);
  });
  it("is where it was last put", () => {
    const walks = track({
      points: [
        [100, 5, 5],
        [200, 6, 5],
      ],
    });
    expect([100, 199, 200, 900].map((t) => pointAt(walks, t)[0])).toEqual([5, 5, 6, 6]);
    expect(cellsAt([walks, track({ at: 500 })], 120)).toHaveLength(1);
  });
});

it("goes the same way round again when it has to", () => {
  const points: Track["points"] = [
    [0, 5, 5],
    [100, 6, 5],
  ];
  expect([0, 150, 200, 350].map((t) => pointAt(track({ points, round: 200 }), t)[0])).toEqual([5, 6, 5, 6]);
});

it("is told best by the moment after something comes on, or else some way in", () => {
  const script = (says: Script["says"]) => ({ length: 900, says }) as Script;
  expect([
    telling(script([[0, "hop"]])),
    telling(
      script([
        [0, "hop"],
        [300, "splash"],
      ]),
    ),
    telling(script([[890, "late"]])),
  ]).toEqual([300, 360, 899]);
});

describe("what's pointed at", () => {
  const size: [number, number] = [100, 50];
  const back = cell("arena", { w: 100, h: 50 });
  const everywhere = (c: Cell) => solid(undefined, c.track.w === 100 ? () => true : undefined);
  it("is the front one with a pixel there", () => {
    expect(pointed([back, cell("toad"), cell("frog")], size, 5, 5, everywhere)[0]?.track.owner).toBe("frog");
  });
  it("is a small one that's just missed, before the background", () => {
    expect(pointed([back, cell("toad")], size, 3, 3, everywhere)[0]?.track.owner).toBe("toad");
    expect(pointed([back, cell("toad")], size, 30, 30, everywhere)[0]?.track.owner).toBe("arena");
  });
  it("is what's behind the rain", () => {
    expect(pointed([back, cell("toad"), cell("rain", { w: 100, h: 50 })], size, 5, 5, everywhere)[0]?.track.owner).toBe("toad");
  });
});

describe("what's behind the front one", () => {
  const size: [number, number] = [100, 50];
  it("is all that's at that place, each reached by another click, and then the front one again", () => {
    const cells = [cell("arena", { w: 100, h: 50 }), cell("toad"), cell("frog")];
    const found = pointed(cells, size, 5, 5, () => solid(undefined, () => true)).map((c) => c.track.owner!);
    expect(found).toEqual(["frog", "toad", "arena"]);
    expect([null, "frog", "arena", "newt"].map((picked) => nextOf(found, picked))).toEqual(["frog", "toad", "frog", "frog"]);
    expect(nextOf([], "toad")).toBeNull();
  });
  it("is in a list with the front one first, once however often it comes on", () => {
    const hop = track();
    const splash = track({ piece: "splash", asset: "pond/splash/effect" });
    expect(layersOf([hop, splash, { ...splash, at: 500 }], false).map((l) => [l.key, l.tracks.length])).toEqual([["splash", 2], ["", 1]]); // prettier-ignore
    expect(layersOf([hop, track({ owner: null, asset: "pond/rain/effect" })], true).map((l) => l.key)).toEqual(["+pond/rain/effect", "toad"]);
  });
});

it("finds a piece's place in the picture, also before it's there", () => {
  const hop = track({ at: 0, from: 0, hold: true, points: [[0, 20, 30]] });
  const flash = track({ piece: "flash", at: 100, points: [[100, 40, 30], [150, 42, 30]] }); // prettier-ignore
  const piece = { shows: "", asset: "", sound: false, comes: 0, ms: null };
  const played = {
    pieces: [{ ...piece, key: "hop", by: [2, 3] }, { ...piece, key: "flash", by: [5, 5] }], // prettier-ignore
    script: { tracks: [hop, flash] },
  } as unknown as Played;
  expect(placeAt(played, "flash", 0)).toEqual({ zero: [22, 33], point: [45, 35] });
  expect(placeAt(played, "flash", 160).point).toEqual([47, 35]);
  expect(placeAt(played, "hop", 0).point).toBeNull();
  Object.assign(played.pieces![1], { follows: "mouth", offset: [4, -2] });
  expect(placeAt(played, "flash", 0)).toEqual({ zero: [41, 37], point: [45, 35] });
});

it("goes from one change in the picture to the next", () => {
  const tracks = [track({ every: 150, until: 420 }), track({ steps: [], at: 0, from: 0, until: null, points: [[0, 1, 1]] })];
  const all = (from: number, by: 1 | -1) => {
    const seen = [from];
    while (seen.length < 20 && changeFrom(tracks, seen.at(-1)!, by, 1000) !== seen.at(-1)) seen.push(changeFrom(tracks, seen.at(-1)!, by, 1000));
    return seen;
  };
  expect(all(0, 1)).toEqual([0, 100, 150, 200, 250, 300, 350, 400, 420, 999]);
  expect(all(999, -1)).toEqual([999, 420, 400, 350, 300, 250, 200, 150, 100, 0]);
});

describe("going on", () => {
  it("starts over, or stops on its last moment", () => {
    expect(onward(50, 20, 100, false)).toEqual({ t: 70, again: false, over: false });
    expect(onward(90, 20, 100, true)).toEqual({ t: 10, again: true, over: false });
    expect(onward(90, 20, 100, false)).toEqual({ t: 99, again: false, over: true });
  });
});

it("counts an overlay's versions by the rows that one takes", () => {
  const sheet = (rows: number, steps: [number, number][]) => ({ items: [{ on: "hop", picture: { w: 10, h: 10, cols: 2, rows, steps } }] }) as unknown as Asset;
  const four = [0, 1, 2, 3].map((n): [number, number] => [n, 100]);
  expect([versionsOf(sheet(6, four)), versionsOf(sheet(3, four.slice(0, 2))), versionsOf({ items: [] } as unknown as Asset)]).toEqual([3, 3, 0]);
});

it("says a sound's moment in minutes and seconds, and a short one's in tenths", () => {
  expect([momentOf(12.9, 110), momentOf(59.99, 110), momentOf(110.04, 110.04), momentOf(0.42, 2)]).toEqual(["0:12", "0:59", "1:50", "0.4 s"]);
});
