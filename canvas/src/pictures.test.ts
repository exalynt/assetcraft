import { beforeEach, expect, it, vi } from "vitest";
import { allThere, askAgain, hereOf, imageOf } from "./pictures.ts";
import type { Track } from "./types.ts";

/* A picture as the browser has it, which the test says has come or can't be had. */
class Asked {
  static all: Asked[] = [];
  src = "";
  complete = false;
  naturalWidth = 0;
  constructor() {
    Asked.all.push(this);
  }
  decode = () => Promise.resolve();
  comes = (wide = 8) => Object.assign(this, { complete: true, naturalWidth: wide });
}

let n = 0;
const sheet = () => ({ file: `toad/${n++}.webp`, stamp: "1" }) as Track;

beforeEach(() => {
  Asked.all = [];
  vi.stubGlobal("Image", Asked);
});

it("is there once every picture has come", () => {
  const [toad, imp] = [sheet(), sheet()];
  expect(hereOf([toad, imp])).toBe("waiting");
  void allThere([toad, imp]);
  Asked.all[0].comes();
  expect(hereOf([toad, imp])).toBe("waiting");
  Asked.all[1].comes();
  expect(hereOf([toad, imp])).toBe("there");
});

it("asks for nothing by only looking", () => {
  hereOf([sheet()]);
  expect(Asked.all).toHaveLength(0);
});

it("waits for nothing when there's no picture to have", () => {
  expect(hereOf([{ todo: "toad/croak" } as Track])).toBe("there");
});

it("asks again only for what couldn't be had", () => {
  const [toad, imp] = [sheet(), sheet()];
  void allThere([toad, imp]);
  Asked.all[0].comes();
  Asked.all[1].comes(0);
  expect(hereOf([toad, imp])).toBe("missing");
  askAgain();
  imageOf(toad);
  imageOf(imp);
  expect(Asked.all).toHaveLength(3);
  expect(hereOf([toad, imp])).toBe("waiting");
  Asked.all[2].comes();
  expect(hereOf([toad, imp])).toBe("there");
});
