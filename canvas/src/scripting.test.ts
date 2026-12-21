import { describe, expect, it } from "vitest";
import {
  afterAt,
  calledIn,
  changeIn,
  changePlaced,
  copyStep,
  cuesFor,
  keysIn,
  movePlaced,
  moveStep,
  pictured,
  standsAt,
  stepsOf,
  VIEW,
  waitFor,
  whatBrings,
  whatDoes,
  withAct,
  withAdded,
  without,
  withoutPlaced,
  withoutStep,
  withPlaced,
  withStep,
  withWorn,
} from "./scripting.ts";
import type { SaidStep, SceneDoc, StepPlayed } from "./types.ts";

const SLAP: SaidStep = {
  toad: { play: "slap" },
  imp: [{ play: "fall", after: "toad.hit" }, { flip: true }],
  add: { shows: "object:pond#splash", at: [10, 20], after: "toad.hit + 40" },
};
const POND: SceneDoc = {
  size: [320, 180],
  objects: [{ shows: "object:pond" }, { shows: "object:toad", at: [60, 170] }, { shows: "object:imp#sitting", at: [200, 170] }],
  script: [{ toad: { play: "walk", to: [150, 170], ms: 900 } }, SLAP, { wait: 300 }],
};
/* The slap is hit after 200 ms, and takes 500. */
const PLAYED: StepPlayed[] = [
  { at: 0, ends: 900, acts: [{ who: "toad", n: 0, at: 0, ms: 900, cues: {} }], adds: [] },
  {
    ...{ at: 900, ends: 1700 },
    acts: [
      { who: "toad", n: 0, at: 900, ms: 500, cues: { hit: 200 } },
      { who: "imp", n: 0, at: 1100, ms: 600, cues: { land: 100 } },
      { who: "imp", n: 1, at: 1700, ms: 0, cues: {} },
    ],
    adds: [{ at: 1140, ms: 300 }],
  },
  { at: 1700, ends: 2000, acts: [], adds: [] },
];
const second = (doc: SceneDoc) => stepsOf(doc)[1];

describe("what's in a scene", () => {
  it("gets an ID when there's one of its object already", () => {
    const { doc, key } = withPlaced(POND, { shows: "object:toad#sitting" });
    expect(key).toBe("toad-2");
    expect(doc.objects.at(-1)).toEqual({ id: "toad-2", shows: "object:toad#sitting" });
    expect(withPlaced(POND, { shows: "object:mud" }, true).doc.objects[0]).toEqual({ shows: "object:mud" });
  });
  it("goes in front of another, and stands somewhere else", () => {
    expect(keysIn(movePlaced(POND, "toad", 2).objects)).toEqual(["pond", "imp", "toad"]);
    expect(changePlaced(POND, "toad", { at: null, flip: true }).objects[1]).toEqual({ shows: "object:toad", flip: true });
  });
  it("is taken out with all that it does, and what waited for it still comes when it did", () => {
    const doc = withoutPlaced(POND, "toad", PLAYED);
    expect(keysIn(doc.objects)).toEqual(["pond", "imp"]);
    expect(stepsOf(doc)).toEqual([
      { wait: 900 },
      { imp: [{ play: "fall", after: 200 }, { flip: true }], add: { shows: "object:pond#splash", at: [10, 20], after: 240 } },
      { wait: 300 },
    ]);
  });
  it("is called by what tells it apart, when there are more of its object", () => {
    const bog = { objects: [{ id: "toad", name: "Toad" }] } as Parameters<typeof calledIn>[0];
    const two = [
      { key: "toad", object: "toad" },
      { key: "toad-2", object: "toad" },
      { key: "old-one", object: "toad" },
    ];
    expect(two.map(({ key }) => calledIn(bog, two, key))).toEqual(["Toad", "Toad 2", "Old one"]);
    expect(calledIn(bog, two.slice(1, 2), "toad-2")).toBe("Toad");
  });
  it("has a picture of what it shows, and not of all of its object", () => {
    const [toad, asleep] = [{ id: "object:toad" }, { id: "object:toad#asleep" }];
    const of = (shows: string, state: string | null) => pictured({ object: "toad", shows, state }, [{ id: "toad/hat" }, { id: "toad/shoe" }], [toad, asleep], (a) => (a.id === "toad/hat" ? "the hat" : undefined)); // prettier-ignore
    expect(of("toad/hat", null)).toBe("the hat");
    expect(of("toad/sleep", "asleep")).toBe(asleep);
    expect(of("toad/shoe", null)).toBe(undefined); // there are no files of it
  });
  it("wears one version, none, or what it did before", () => {
    expect(withWorn({ mud: 1 }, "hat", 2)).toEqual({ mud: 1, hat: 2 });
    expect(withWorn({ mud: 1 }, "mud", 0)).toEqual({ mud: 0 });
    expect(withWorn({ mud: 1 }, "mud", null)).toBe(null);
  });
});

describe("the steps", () => {
  it("can be added, moved, copied and taken out", () => {
    expect(stepsOf(withStep(POND, 1))[1]).toEqual({ wait: 500 });
    expect(stepsOf(moveStep(POND, 2, 0))[0]).toEqual({ wait: 300 });
    expect(stepsOf(copyStep(POND, 1))[2]).toEqual(SLAP);
    expect(stepsOf(withoutStep(POND, 0))).toEqual([SLAP, { wait: 300 }]);
    expect(stepsOf(POND)).toHaveLength(3);
  });
  it("last for so long at least, and a pause always has to", () => {
    expect(second(waitFor(POND, 1, 900)).wait).toBe(900);
    expect("wait" in second(waitFor(waitFor(POND, 1, 900), 1, 0))).toBe(false);
    expect(stepsOf(waitFor(POND, 2, 0))[2]).toEqual({ wait: 300 });
  });
  it("aren't a pause anymore with something in them, but keep a wait that somebody chose", () => {
    const fresh = withStep(POND, 3);
    expect(stepsOf(withAct(fresh, 3, "toad", { play: "slap" }).doc)[3]).toEqual({ toad: { play: "slap" } });
    expect(stepsOf(withAct(POND, 2, "toad", { play: "slap" }).doc)[2]).toEqual({ wait: 300, toad: { play: "slap" } });
  });
});

describe("what's in a step", () => {
  it("comes after what that one does already", () => {
    const { doc, spot } = withAct(POND, 1, "toad", { flip: true });
    expect(spot).toEqual({ who: "toad", n: 1 });
    expect(second(doc).toad).toEqual([{ play: "slap" }, { flip: true }]);
    expect(withAdded(POND, 1, { shows: "object:pond#ring" }).spot).toEqual({ who: null, n: 1 });
  });
  it("changes by itself, and what's null is taken out", () => {
    const doc = changeIn(POND, 1, { who: null, n: 0 }, { follows: "imp", at: null });
    expect(second(doc)).toEqual({ ...SLAP, add: { shows: "object:pond#splash", after: "toad.hit + 40", follows: "imp" } });
  });
  it("lets go of what waits for a cue that's gone with it", () => {
    const rest = { toad: { play: "sit", ms: 500 }, imp: [{ play: "fall", after: 200 }, { flip: true }] };
    expect(second(changeIn(POND, 1, { who: "toad", n: 0 }, { play: "sit", ms: 500 }, PLAYED[1], []))).toMatchObject({ ...rest, add: { after: 240 } });
    expect(second(changeIn(POND, 1, { who: "toad", n: 0 }, { play: "kick" }, PLAYED[1], ["hit"])).add).toEqual(SLAP.add);
    expect(second(without(POND, 1, { who: "toad", n: 0 }, PLAYED[1]))).toMatchObject({ imp: [{ after: 200 }, {}], add: { after: 240 } });
  });
  it("leaves a pause as long as it was, once there's nothing left", () => {
    expect(stepsOf(without(POND, 0, { who: "toad", n: 0 }, PLAYED[0]))[0]).toEqual({ wait: 900 });
  });
});

describe("the view", () => {
  const moved = withAct(POND, 1, VIEW, { to: [200, 0], ms: 900 });
  it("is moved in a step as an object does something", () => {
    expect(moved.spot).toEqual({ who: "view", n: 0 });
    expect(second(moved.doc)).toMatchObject({ view: { to: [200, 0], ms: 900 }, toad: { play: "slap" } });
    expect(standsAt(moved.doc, VIEW, [0, 0], 2, 0)).toEqual([200, 0]);
    expect(second(without(moved.doc, 1, moved.spot, PLAYED[1]))).toEqual(second(POND));
  });
  it("has a name of its own, which no object can have", () => {
    expect(calledIn({ objects: [] }, [], VIEW)).toBe("The view");
    expect(withPlaced(POND, { shows: "object:view#open" }).key).not.toBe("view");
  });
});

describe("finding things", () => {
  it("knows which cues something can wait for, and which one is shown", () => {
    expect(cuesFor(PLAYED[1], { who: "imp", n: 0 }).map(({ to, at }) => [to, at])).toEqual([["toad.hit", 1100]]);
    expect(afterAt(PLAYED[1], 1100)).toBe("toad.hit");
    expect(afterAt(PLAYED[1], 1254)).toBe(350);
    expect(afterAt(PLAYED[1], 900)).toBe(undefined);
  });
  it("finds the step of what's shown at a moment", () => {
    expect(whatDoes(PLAYED, "imp", 1100)).toEqual({ step: 1, act: { who: "imp", n: 0 } });
    expect(whatDoes(PLAYED, "toad", 1500)).toEqual({ step: 1, act: null });
    expect(whatBrings(POND, PLAYED, "object:pond#splash", 1140)).toEqual({ step: 1, act: { who: null, n: 0 } });
    expect(whatBrings(POND, PLAYED, "object:toad#slap-sound", 950)).toEqual({ step: 1, act: { who: "toad", n: 0 } });
  });
  it("knows where one stands by then", () => {
    expect(standsAt(POND, "toad", [60, 170], 0, 0)).toEqual([60, 170]);
    expect(standsAt(POND, "toad", [60, 170], 1, 0)).toEqual([150, 170]);
  });
});
