import { expect, it } from "vitest";
import { fitted, heldIn, movedBy, nextStep, stepFrom, wheelSteps, zoomedTo } from "./zoom.ts";

it("starts with all of it, by a whole step", () => {
  expect(fitted({ x: 10, y: 20, w: 100, h: 50 }, [448, 448]).zoom).toBe(4);
  expect(fitted({ x: 0, y: 0, w: 1000, h: 100 }, [448, 448]).zoom).toBe(1 / 3);
});

it("goes in and out by small steps, and out only a little further than all of it", () => {
  expect([stepFrom(1.1, 1, 6), stepFrom(1.9, -1, 6)]).toEqual([1.2, 1.8]);
  expect([stepFrom(6, 1, 6), stepFrom(16, 1, 6)]).toEqual([6.5, null]);
  expect([stepFrom(1.1, -1, 6), stepFrom(1, -1, 6)]).toEqual([1, null]);
  expect([stepFrom(1 / 3, 1, 1 / 3), stepFrom(1 / 3, -1, 1 / 3)]).toEqual([0.35, 0.3]);
});

it("stops at the ends that it's given", () => {
  expect([nextStep(7.5, 1, 0.125, 8), nextStep(8, 1, 0.125, 8), nextStep(0.125, -1, 0.125, 8)]).toEqual([8, null, null]);
});

it("goes one step for each notch of the wheel, and only adds up the small moves of a trackpad", () => {
  const turned = (turns: [deltaY: number, timeStamp: number, deltaMode?: number][]) => {
    const stepOf = wheelSteps();
    return turns.map(([deltaY, timeStamp, deltaMode = 0]) => stepOf({ deltaY, timeStamp, deltaMode }));
  };
  expect(turned([[-100, 0], [-100, 60], [100, 120], [3, 180, 1]])).toEqual([1, 1, -1, -1]); // prettier-ignore
  expect(turned([[-3, 0], [-3, 16], [-3, 32], [-3, 48]])).toEqual([0, 0, 1, 0]); // prettier-ignore
  expect(turned([[-6, 0], [6, 16], [6, 32]])).toEqual([0, 0, -1]); // prettier-ignore
});

it("keeps what's under the pointer there", () => {
  const under = ({ zoom, x }: { zoom: number; x: number }) => x + 120 / zoom;
  const before = { zoom: 4, x: 50, y: 50 };
  expect(under(zoomedTo(before, 8, [120, 0]))).toBe(under(before));
});

it("is never moved out of sight", () => {
  const { x, y } = heldIn(movedBy({ zoom: 4, x: 50, y: 50 }, 4000, -8000), { x: 0, y: 0, w: 100, h: 60 });
  expect(x >= 0 && x <= 100 && y >= 0 && y <= 60).toBe(true);
});
