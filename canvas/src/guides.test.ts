import { describe, expect, it } from "vitest";
import { shared } from "./guides.ts";

describe("how much of the editor the lines have", () => {
  it("goes by how far they're dragged", () => {
    expect(shared(400, 400, 100, 1000)).toBe(50);
    expect(shared(400, 400, -100, 1000)).toBe(30);
  });
  it("leaves some room for the picture, and for the lines", () => {
    expect(shared(400, 400, 900, 1000)).toBe(68);
    expect(shared(400, 400, -900, 1000)).toBe(8.4);
  });
});
