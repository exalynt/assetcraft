import { expect, it } from "vitest";
import { stepFor, ticksOf } from "./grid.ts";

it("has a number every 8 pixels of the art, or less often when it's small", () => {
  expect([6, 4, 1, 0.5].map(stepFor)).toEqual([8, 16, 64, 128]);
});

it("counts from where 0 is, to both sides of it", () => {
  const ticks = ticksOf(60, 6, 130);
  expect(ticks.filter((t) => t.named).map((t) => [t.value, t.at])).toEqual([[-8, 12], [0, 60], [8, 108]]); // prettier-ignore
  expect(ticks.map((t) => t.value)).toEqual([-10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10]);
});
