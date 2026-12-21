import { describe, expect, it } from "vitest";
import { backFrom, bothBack, differs, forDoc, without, withTried } from "./saving.ts";
import { asset, CROAK, IMP, showing, state, TOAD } from "./bog.ts";
import type { State } from "./types.ts";

const STEP = asset("toad", "step", "sfx", ["published"]);
const LEAD = { key: "croak", shows: "object:toad#croak", asset: CROAK.id, sound: false, comes: 0, ms: 800 };
const made = state("toad", "croaking", CROAK, STEP, STEP);
/* Its sheet leaves frames out, so its doc calls the third one 4. */
const CROAKING: State = {
  ...made,
  pieces: [made.pieces[0], { ...made.pieces[1], after: "croak.puff - 40", volume: 0.5 }, made.pieces[2]],
  newest: { ...made.newest, pieces: [{ ...LEAD, starts: [0, 100, 200], numbers: [0, 2, 4], cues: { puff: 100, gulp: 200 } }] },
};
const POND = showing("pond", TOAD, IMP);

describe("what goes in a doc by itself", () => {
  it("is all of a state's pieces, and only where a scene's objects start", () => {
    expect(forDoc(CROAKING.ref, { step: { volume: null, after: 40 } })).toEqual({ step: { volume: null, after: 40 } });
    expect(forDoc(POND.ref, { toad: { at: [4, 5], flip: true }, imp: { shows: "imp" } })).toEqual({ toad: { at: [4, 5] } });
  });
  it("is no longer shown apart once it's in there, but for what was changed since", () => {
    expect(without({ toad: { at: [4, 5], flip: true } }, { toad: { at: [4, 5] } })).toEqual({ toad: { flip: true } });
    expect(without({ toad: { at: [6, 5] }, imp: { at: [1, 1] } }, { toad: { at: [4, 5] }, imp: { at: [1, 1] } })).toEqual({ toad: { at: [6, 5] } });
  });
});

describe("what Undo puts back", () => {
  const back = (key: string, what: Parameters<typeof backFrom>[4], over = {}) => backFrom(CROAKING, "newest", over, key, what);
  it("is what the doc has of a piece, or nothing when it hasn't", () => {
    expect(back("step", { after: 200, volume: 1 })).toEqual({ after: "croak.puff - 40", volume: 0.5 });
    expect(back("step:2", { after: 200, volume: 1 })).toEqual({ after: null, volume: null });
  });
  it("is the change before it when that isn't in the doc yet", () => {
    expect(back("step", { volume: 1 }, { step: { volume: 0.8 } })).toEqual({ volume: 0.8 });
    expect(back("croak", { cues: { puff: 4 } }, { croak: { cues: { puff: 0 } } })).toEqual({ cues: { puff: 0 } });
  });
  it("is the number of a cue's frame, and not its place in the sheet", () => {
    expect(back("croak", { cues: { gulp: 0 } })).toEqual({ cues: { gulp: 4 } });
  });
  it("is where an object started in a scene, and no longer trying what isn't in the doc", () => {
    expect(backFrom(POND, "newest", {}, "toad", { at: [9, 9], flip: true })).toEqual({ at: [0, 0], flip: undefined });
    expect(withTried({ toad: { flip: true } }, { toad: { at: [0, 0], flip: undefined } })).toEqual({ toad: { at: [0, 0] } });
  });
  it("is how it was before the first of many small steps", () => {
    const first = { toad: { at: [0, 0] as [number, number] } };
    expect(bothBack(first, { toad: { at: [1, 0] }, imp: { at: [3, 3] } })).toEqual({ toad: { at: [0, 0] }, imp: { at: [3, 3] } });
    expect(bothBack({ croak: { cues: { puff: 2 } } }, { croak: { cues: { puff: 3, gulp: 4 } } })).toEqual({ croak: { cues: { puff: 2, gulp: 4 } } });
  });
  it("takes out what wasn't there of how it sways, and all of it when it didn't", () => {
    const [first, ...rest] = CROAKING.pieces;
    const swaying = { ...CROAKING, pieces: [{ ...first, sways: { by: [0, 2], ms: 900 } }, ...rest] };
    const undone = (what: Parameters<typeof backFrom>[4], over = {}) => backFrom(swaying, "newest", over, "croak", what);
    expect(undone({ sways: { ms: 500, turn: 4 } })).toEqual({ sways: { ms: 900, turn: null } });
    expect(undone({ sways: { ms: 400 } }, { croak: { sways: { ms: 500 } } })).toEqual({ sways: { ms: 500 } });
    expect(undone({ sways: null })).toEqual({ sways: { by: [0, 2], ms: 900 } });
    expect(back("step", { sways: { by: [0, 2], ms: 900 } })).toEqual({ sways: null });
    expect(withTried({ croak: { sways: { ms: 500 } } }, { croak: { sways: { turn: 4 } } })).toEqual({ croak: { sways: { ms: 500, turn: 4 } } });
  });
  it("is nothing when nothing changed", () => {
    expect(differs({ volume: 0.5 }, back("step", { volume: 0.5 }))).toBe(false);
    expect(differs({ volume: 0.6 }, back("step", { volume: 0.6 }))).toBe(true);
  });
});
