import { expect, it } from "vitest";
import { spot } from "./spot.ts";

const ROOM = { w: 1000, h: 600 };
const TIP = { w: 200, h: 40 };
const at = (left: number, top: number) => ({ left, right: left + 40, top, bottom: top + 40 });

it("is in the middle under what it's about, and over it at the bottom of the window", () => {
  expect(spot(at(400, 100), TIP, ROOM)).toEqual({ x: 320, y: 148 });
  expect(spot(at(400, 550), TIP, ROOM)).toEqual({ x: 320, y: 502 });
});
it("stays in the window at its sides", () => {
  expect([spot(at(0, 100), TIP, ROOM).x, spot(at(960, 100), TIP, ROOM).x]).toEqual([8, 792]);
});
it("goes beside a list, unless there's no room there", () => {
  expect(spot(at(20, 100), TIP, ROOM, 312)).toEqual({ x: 320, y: 100 });
  expect(spot(at(20, 100), TIP, { w: 400, h: 600 }, 312)).toEqual({ x: 8, y: 148 });
});
