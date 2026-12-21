/* The same places as in tests/unit/test_moving.py, since the canvas and the command line have to show the same. */
import { describe, expect, it } from "vitest";
import { boundsOf, placesOf, putAt, sweptBy } from "./moving.ts";
import { changeFrom, covers, pointed, seenFrom, type Solid } from "./player.ts";
import type { Ease, Move, Track } from "./types.ts";

const track = (more: Partial<Track> = {}): Track => ({
  ...{ owner: "toad", object: "toad", asset: "toad/idle/animation", w: 64, h: 64, cols: 1, flip: false, hold: true, steps: [] },
  ...{ at: 0, until: null, from: 0, every: null, points: [[0, 18, 36]] },
  ...more,
});
const turning = (degrees: number, around: [number, number]): Move => ({ turns: [[0, 0, degrees, degrees, null]], around: [[0, ...around]] });
const near = ({ x, y, turn }: ReturnType<typeof putAt>) => [x, y, turn].map((n) => Math.round(n * 1000) / 1000 + 0);

describe("the view", () => {
  const seen = (scroll: number, ease: Ease | null = null): Move => ({ view: [[0, 1000, 0, 0, -40 * scroll, 0, ease]] });
  it("moves everything by how much it scrolls", () => {
    expect([0, 500, 1050].map((t) => putAt(track({ moves: [seen(1)] }), t).x)).toEqual([18, -2, -22]);
    expect([0, 500, 1050].map((t) => putAt(track({ moves: [seen(0.25)] }), t).x)).toEqual([18, 13, 8]);
  });
  it("can start slowly and end slowly", () => {
    expect((["in", "out", "both"] as const).map((ease) => putAt(track({ moves: [seen(1, ease)] }), 500).x)).toEqual([8, -12, -2]);
  });
  it("has one that repeats there as often as the picture is wide", () => {
    const hill = track({ w: 80, points: [[0, 10, 20]], repeats: [80, 200], moves: [{ view: [[0, 1000, 0, 0, -100, 0, null]] }] });
    expect(placesOf(hill, 0).map((put) => put.x)).toEqual([-70, 10, 90, 170]);
    expect(placesOf(hill, 1005).map((put) => put.x)).toEqual([-10, 70, 150]);
    expect(covers({ track: { ...hill, h: 100 }, cell: 0, x: 10, y: 0 }, [200, 100])).toBe(true);
  });
  it("has the scene's places counted from where it went", () => {
    const script = { length: 2000, steps: [], says: [], sounds: [], tracks: [track({ moves: [seen(0.5)] })], view: seen(1).view };
    const played = { wrong: [], notes: [], script };
    expect(seenFrom(played, null, 1000, null)).toEqual({ zero: [-40, 0], point: null });
    expect(seenFrom(played, "toad", 1000, [50, 100])).toEqual({ zero: [-20, 0], point: [30, 100] });
    expect(seenFrom(played, "toad", null, [50, 100]).zero).toEqual([0, 0]);
  });
});

describe("what sways", () => {
  const sway: Move = { sway: { by: [3, 2], turn: 0, ms: 400, after: 100 } };
  it("goes to one side and then to the other, by whole pixels", () => {
    expect([100, 200, 300, 400, 600].map((t) => near(putAt(track({ moves: [sway] }), t)).slice(0, 2))).toEqual([
      [18, 36],
      [21, 38],
      [18, 36],
      [15, 34],
      [21, 38],
    ]);
  });
  it("takes the room that it ever needs", () => {
    expect(sweptBy(track({ points: [[0, 0, 0]], moves: [sway] }), { x: 0, y: 0, w: 10, h: 10 })).toEqual({ x: -3, y: -2, w: 16, h: 14 });
  });
  it("has the next change where it's a pixel further", () => {
    const next = changeFrom([track({ moves: [sway] })], 100, 1, 5000);
    expect(next).toBeGreaterThan(100);
    expect(next).toBeLessThan(130);
    expect(changeFrom([track()], 100, 1, 5000)).toBe(4999);
  });
});

describe("what's turned", () => {
  it("is around where it stands, or its pivot", () => {
    expect(near(putAt(track({ moves: [turning(90, [50, 100])] }), 0))).toEqual([114, 68, 90]);
    expect(near(putAt(track({ moves: [turning(90, [50, 68])] }), 0))).toEqual([82, 36, 90]);
  });
  it("turns by itself, and then with its object", () => {
    const hand = track({ moves: [turning(90, [50, 68]), turning(90, [50, 100])] });
    expect(near(putAt(hand, 0))).toEqual([114, 132, 180]);
  });
  it("takes the room of its corners, and is clicked where it's seen", () => {
    const flat = track({ w: 4, h: 2 });
    expect(boundsOf({ x: 10, y: 20, turn: 90 }, { x: 0, y: 0, w: 4, h: 2 })).toEqual({ x: 8, y: 20, w: 2, h: 4 });
    const solid = (): Solid => ({ area: { x: 0, y: 0, w: 4, h: 2 }, at: (x, y) => x === 3 && y === 0 });
    const cells = [{ track: flat, cell: 0, x: 10, y: 20, turn: 90 }];
    expect(pointed(cells, [200, 100], 9, 23, solid)).toHaveLength(1);
    expect(pointed(cells, [200, 100], 11, 23, solid)).toHaveLength(0);
  });
});
