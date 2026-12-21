import { describe, expect, it } from "vitest";
import { asset, CROAK, game, IMP, MENU, state, TOAD } from "./bog.ts";
import { byObject, canLead, comesAt, freeId, idFrom, keysOf, pieceOf, withOther, withoutPiece, wrongName, type Said } from "./changing.ts";
import type { Piece } from "./types.ts";

const STEP = asset("toad", "step", "sfx", ["published"]);
const HOP = { ...asset("toad", "hop", "animation", ["published"], 64, 4), cues: ["land"] };
const JUMP = { ...asset("toad", "jump", "animation", ["published"], 64, 4), cues: ["land"] };
const BOG = game([TOAD, CROAK, STEP, IMP, MENU], { states: [state("toad", "croaking", CROAK)] });
const HOPPING: Said[] = [
  { shows: "object:toad#hop" },
  { shows: "object:toad#step", after: "hop.land - 40", volume: 0.5 },
  { shows: "object:toad#step", after: 100 },
];
const piece = (key: string, comes: number, more: Partial<Piece> = {}): Piece => ({ key, shows: "", asset: "", sound: false, comes, ms: 100, ...more });
const PLAYED = [piece("hop", 0), piece("step", 260), piece("step:2", 100)];

describe("a name", () => {
  it("has an ID that goes with it", () => {
    expect(["Fire breath!", " Émile's hat ", "2nd  try", "…"].map(idFrom)).toEqual(["fire-breath", "emiles-hat", "2nd-try", ""]);
    expect(freeId("hop", ["hop", "hop-2"])).toBe("hop-3");
  });
  it("can't be one that the object has already", () => {
    const toad = { id: "toad", name: "The toad" };
    expect(wrongName(BOG, toad, "Croaking")).toContain("has a state called croaking");
    expect(wrongName(BOG, toad, "croak")).toContain("has an asset called croak");
    expect([wrongName(BOG, toad, "croaking", "croaking"), wrongName(BOG, toad, "Asleep")]).toEqual(["", ""]);
    expect(wrongName(BOG, toad, "!")).toContain("needs a name");
  });
});

describe("a state's pieces", () => {
  it("go by their asset's ID, with a number from the second on", () => {
    expect(keysOf(HOPPING)).toEqual(["hop", "step", "step:2"]);
  });
  it("lose only the one that's taken out", () => {
    expect(withoutPiece(HOPPING, "step", PLAYED)).toEqual([HOPPING[0], HOPPING[2]]);
    expect(withoutPiece(HOPPING, "gone", PLAYED)).toBe(HOPPING);
  });
  it("still come on when they did, when what they waited for is gone", () => {
    const dust = { shows: "object:toad#dust", after: "step.end" };
    expect(withoutPiece([HOPPING[0], HOPPING[1], dust], "step", [...PLAYED.slice(0, 2), piece("dust", 300)])[1]).toEqual({ ...dust, after: 300 });
  });
  it("wait for the same cue of another animation that has it, and otherwise for the time", () => {
    expect(withOther(HOPPING, "hop", JUMP, PLAYED)[1]).toEqual({ ...HOPPING[1], after: "jump.land - 40" });
    expect(withOther(HOPPING, "hop", CROAK, PLAYED)[1]).toEqual({ ...HOPPING[1], after: 260 });
    expect(withOther(HOPPING, "step:2", { ...HOP, name: "splash" }, PLAYED)[2]).toEqual({ shows: "object:toad#splash", after: 100 });
  });
  it("no longer follow a spot of an object that doesn't lead anymore", () => {
    const flash = { shows: "object:toad#flash", follows: "mouth", offset: [3, 1] };
    const played = [piece("hop", 0), piece("flash", 0, { place: [40, 20] })];
    expect(withOther([HOPPING[0], flash], "hop", JUMP, played)[1]).toEqual(flash);
    expect(withOther([HOPPING[0], flash], "hop", IMP, played)[1]).toEqual({ shows: "object:toad#flash", at: [40, 20] });
  });
  it("come on at the moment that's shown, or with its cue", () => {
    const lead = piece("hop", 0, { cues: { land: 210 } });
    expect(comesAt(lead, { from: 0, to: 100 })).toBeUndefined();
    expect(comesAt(lead, { from: 100, to: 200 })).toBe(100);
    expect(comesAt(lead, { from: 200, to: 300 })).toBe("hop.land");
  });
  it("start out in the middle when it's an effect", () => {
    expect(pieceOf(asset("toad", "splash", "effect", []), 100, [32, 32])).toEqual({ shows: "object:toad#splash", at: [32, 32], after: 100 });
    expect(pieceOf(STEP, undefined, [32, 32])).toEqual({ shows: "object:toad#step" });
  });
});

it("has the assets to pick from by their objects, with this one's first", () => {
  const found = (query = "") => byObject(BOG, "imp", canLead, query).map((g) => [g.object.id, ...g.assets.map((a) => a.name)]);
  expect(found()).toEqual([
    ["imp", "imp"],
    ["toad", "toad", "croak"],
    ["menu", "button"],
  ]);
  expect(found("toad animation")).toEqual([["toad", "croak"]]);
});
