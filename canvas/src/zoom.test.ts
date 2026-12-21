import { expect, it } from "vitest";
import { fitted, heldIn, movedBy, stepFrom, zoomedTo } from "./zoom.ts";

it("starts with all of it in the middle, by a whole step", () => {
  expect(fitted({ x: 10, y: 20, w: 100, h: 50 }, [448, 448])).toEqual({ zoom: 4, x: 60, y: 45 });
  expect(fitted({ x: 0, y: 0, w: 1000, h: 100 }, [448, 448]).zoom).toBe(1 / 3);
});

it("goes in and out by whole steps, and out only a little further than all of it", () => {
  expect([stepFrom(6, 1, 6), stepFrom(16, 1, 6)]).toEqual([8, null]);
  expect([stepFrom(2, -1, 6), stepFrom(1, -1, 6)]).toEqual([1, null]);
  expect([stepFrom(1 / 3, 1, 1 / 3), stepFrom(1 / 3, -1, 1 / 3)]).toEqual([0.5, 0.25]);
});

it("keeps what's under the pointer there", () => {
  const under = ({ zoom, x }: { zoom: number; x: number }) => x + 120 / zoom;
  const before = { zoom: 4, x: 50, y: 50 };
  expect(under(zoomedTo(before, 8, [120, 0]))).toBe(under(before));
});

it("moves as far as the pointer does, but never out of sight", () => {
  const moved = movedBy({ zoom: 4, x: 50, y: 50 }, 40, -80);
  expect(moved).toEqual({ zoom: 4, x: 40, y: 70 });
  expect(heldIn(moved, { x: 0, y: 0, w: 100, h: 60 })).toEqual({ zoom: 4, x: 40, y: 60 });
});
