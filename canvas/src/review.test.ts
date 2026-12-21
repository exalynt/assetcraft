import { describe, expect, it } from "vitest";
import type { Done } from "./api.ts";
import { asset, game, showing, state } from "./bog.ts";
import { entriesOf, scenesOf } from "./layout.ts";
import { after, canTick, goingOf, isTicked, leftOf, rowsOf, toReview, versionsOf, type Chosen, type Of, type Steps } from "./review.ts";
import type { Asset } from "./types.ts";

const JUMP = asset("toad", "jump", "animation", ["published", "jump-sheet.webp"], 64, 8);
const SPLASH = asset("menu", "splash", "effect", ["splash.webp"], 32, 4);
const CROAK = asset("toad", "croak", "sfx", ["croak-s1", "croak-s2", "croak-s3"]);
const SKETCH: Asset = { ...asset("toad", "sketch", "sprite", ["sketch.png"]), listed: false };
const IMP = asset("imp", "imp", "sprite", ["imp.png"]);
const DONE = asset("imp", "hit", "effect", ["published"]);

const bog = game([SKETCH, JUMP, CROAK, IMP, DONE, SPLASH], {
  states: [state("toad", "jumping", JUMP, SPLASH), state("imp", "landing", DONE, SPLASH)],
  scenes: [showing("pond", IMP, DONE)],
});
const known = { game: bog, entries: entriesOf(bog), scenes: scenesOf(bog) };
const rows = (of: Of) => rowsOf(known, of);
const names = (of: Of) => rows(of).map((r) => r.asset.name);
const pick = (version: Record<string, string> = {}, on: Record<string, boolean> = {}): Chosen => ({ version, on });
const S2 = { [CROAK.id]: `${CROAK.id}@croak-s2` };

describe("what there is to review", () => {
  it("is everything with drafts, once, by its object", () => {
    expect(names(null)).toEqual(["jump", "croak", "sketch", "imp", "splash"]);
    expect(toReview(known, null)).toHaveLength(5);
  });
  it("has what an object's states use of others, after its own", () => {
    expect(names("object:toad")).toEqual(["jump", "croak", "sketch", "splash"]);
    expect(names("object:imp")).toEqual(["imp", "splash"]);
  });
  it("has only what a scene or a state shows", () => {
    expect(names("scene:pond")).toEqual(["imp"]);
    expect(names("object:toad#jumping")).toEqual(["jump", "splash"]);
  });
  it("has the spots that something in it follows, which are nothing to look at", () => {
    const spot: Asset = { ...asset("toad", "mouth", "effect", []), kind: "overlay", hasDrafts: true };
    const jumping = state("toad", "jumping", JUMP);
    const g = game([JUMP, spot], { states: [{ ...jumping, newest: { ...jumping.newest, spots: [spot.id] } }] });
    const found = rowsOf({ game: g, entries: entriesOf(g), scenes: scenesOf(g) }, "object:toad#jumping");
    expect(found.map((r) => r.asset.name)).toEqual(["jump", "mouth"]);
  });
  it("has what the game has now beside it", () => {
    const [jump, croak] = rows("object:toad");
    expect([jump.had?.item.name, croak.had]).toEqual(["published", null]);
  });
});

describe("what's ticked", () => {
  const at = (name: string) => rows(null).find((r) => r.asset.name === name)!;
  it("is all there's one version of, but for what nothing has", () => {
    expect(rows(null).filter((r) => isTicked(r, pick()))).toHaveLength(3);
    expect([isTicked(at("sketch"), pick()), canTick(at("sketch"), pick())]).toEqual([false, true]);
  });
  it("has one of several only once a version is picked", () => {
    expect(canTick(at("croak"), pick())).toBe(false);
    expect(isTicked(at("croak"), pick({}, { [CROAK.id]: true }))).toBe(false);
    expect(isTicked(at("croak"), pick(S2))).toBe(true);
    expect(isTicked(at("croak"), pick(S2, { [CROAK.id]: false }))).toBe(false);
  });
  it("is what's sent, with the version that was picked", () => {
    expect(versionsOf(rows("object:toad"), pick(S2, { [SPLASH.id]: false }))).toEqual([
      { asset: JUMP.id, item: `${JUMP.id}@jump-sheet.webp` },
      { asset: CROAK.id, item: S2[CROAK.id] },
    ]);
  });
  it("can be an overlay without anything to look at", () => {
    const spot: Asset = { ...asset("imp", "hand", "effect", []), kind: "overlay", hasDrafts: true };
    const g = game([spot]);
    const [row] = rowsOf({ game: g, entries: entriesOf(g), scenes: [] }, null);
    expect(versionsOf([row], pick())).toEqual([{ asset: spot.id, item: null }]);
  });
});

describe("while it's published", () => {
  const ticked = rows(null).filter((r) => [JUMP, IMP, SPLASH].includes(r.asset));
  const came = (a: Asset, ok: boolean): Done => ({ asset: a.id, ok, to: [], left: {}, said: "" });
  it("knows which one it's at, what came of the others, and how many are over", () => {
    let steps: Steps = after({}, { asset: IMP.id, doing: true });
    expect(goingOf(ticked, steps).past).toBe(0);
    steps = after(after(steps, came(IMP, false)), { asset: JUMP.id, doing: true });
    expect(steps).toEqual({ [IMP.id]: "failed", [JUMP.id]: "doing" });
    expect(goingOf(ticked, steps).past).toBe(1);
  });
});

describe("what's left after publishing", () => {
  const done = (a: Asset, more: Partial<Done> = {}): Done => ({ asset: a.id, ok: true, to: [`art/${a.object}/${a.name}.webp`], left: {}, said: "", ...more });
  const left = (...all: Done[]) => leftOf(rows(null), all);
  it("is only to share them when each has its copy", () => {
    expect(left(done(JUMP), done(IMP))).toHaveLength(1);
  });
  it("is a copy that stayed as it was, which can be replaced", () => {
    expect(left(done(JUMP, { to: [], left: { "art/toad/jump.webp": "changed" } })).map((l) => l.replace)).toEqual([JUMP.id, undefined]);
  });
  it("is what wasn't published, with why, and then there's nothing to share", () => {
    expect(left(done(JUMP, { ok: false, said: "No." }))).toMatchObject([{ says: "No." }]);
  });
  it("is to look again at what assetcraft never answered about, and to say where the copies go when nothing does", () => {
    expect(left(done(IMP), done(JUMP, { ok: false, unsure: true }))).toHaveLength(2);
    expect(left(done(JUMP, { to: [] }), done(IMP, { to: [] }))).toHaveLength(2);
  });
});
