import { describe, expect, it } from "vitest";
import { asset, CROAK, game, IMP, MENU, scene, showing, state, thingsOf, TOAD } from "./bog.ts";
import {
  bounds,
  called,
  changesOf,
  compares,
  countOf,
  empty,
  followed,
  forgotten,
  freePlace,
  headsHere,
  here,
  hits,
  inBox,
  isScene,
  isUnder,
  isWhole,
  laid,
  letGo,
  movedTo,
  LABEL,
  levelsOf,
  nameOf,
  openTo,
  openUp,
  partsOf,
  put,
  putAt,
  REST,
  shut,
  takeOff,
  tidied,
  treeOf,
  twinsOf,
  wayTo,
  type Box,
  type Layout,
} from "./layout.ts";
import { toReview } from "./review.ts";
import { lined } from "./tree.ts";
import type { Game, Thing } from "./types.ts";

const VIEW = { x: 0, y: 0, w: 600, h: 400 };
const POND = asset("menu", "pond", "backdrop", ["published"], 200);
const STEP = asset("imp", "step", "effect", ["published"], 32, 4);
/* A toad that croaks, with a step of the imp's in it, and a scene with both. */
const BOG = game([TOAD, CROAK, IMP, STEP, MENU], { states: [state("toad", "croaking", CROAK, STEP)], scenes: [showing("meeting", TOAD, IMP)] });

const all = (things: Thing[], l = empty()) => put(things, l, things, VIEW, 500);
const find = (things: Thing[], id: string) => things.find((e) => e.id === id)!;
/* The room each thing on the canvas takes, with all of its branches. */
const boxes = (things: Thing[], l: Layout): Box[] => here(things, l).map((e) => treeOf(things, l, e) ?? { ...l.pos[e.id], w: e.w, h: e.h + LABEL });
const apart = (list: Box[]) => list.every((a, i) => list.slice(i + 1).every((b) => !hits(a, b)));

describe("the canvas", () => {
  const things = thingsOf(BOG);
  it("has nothing on it until something is put there", () => {
    expect(here(things, followed(things, empty(), VIEW))).toEqual([]);
  });
  it("puts many on in rows, over nothing else", () => {
    const l = all(things, put(things, empty(), [find(things, "object:toad")], VIEW, 500));
    expect(here(things, l)).toHaveLength(things.length);
    expect(apart(boxes(things, l))).toBe(true);
  });
  it("puts one more where there's room, and moves nothing", () => {
    const before = put(things, empty(), [find(things, "object:toad")], VIEW, 500);
    const l = put(things, before, [find(things, "object:imp")], VIEW, 500);
    expect(l.pos).toMatchObject(before.pos);
    expect(apart(boxes(things, l))).toBe(true);
  });
  it("puts one that's dropped where it's dropped", () => {
    const l = put(things, empty(), [find(things, IMP.items[0].id)], VIEW, 500, { x: 300, y: 200 });
    expect(hits({ x: 290, y: 190, w: 20, h: 20 }, boxes(things, l)[0])).toBe(true);
  });
});

describe("something with another ID", () => {
  it("stays where it was, on the canvas and on every branch", () => {
    const things = thingsOf(BOG);
    const before = openUp(things, all(things), "object:toad");
    const l = called(openUp(things, before, "object:toad>object:toad#croaking"), "object:toad#croaking", "object:toad#singing");
    expect(l.pos["object:toad#singing"]).toEqual(before.pos["object:toad#croaking"]);
    expect(Object.keys(l.opened)).toEqual(["object:toad", "object:toad>object:toad#singing"]);
  });
});

describe("the box that a scene, an object or a state is in", () => {
  const things = thingsOf(BOG);
  it("has its picture at its true size, on whole pixels, with room for its name under that", () => {
    for (const e of things.filter((e) => isScene(e) || isWhole(e))) {
      const { x, y, w, h } = inBox(e, e.art);
      expect([w, h]).toEqual([e.art.w, e.art.h]);
      expect([x, y].every(Number.isInteger)).toBe(true);
      expect(x >= 10 && y >= 10 && x + w <= e.w - 10 && y + h < e.h - 20).toBe(true);
    }
  });
  it("is wider for a long name", () => {
    const long = thingsOf(game([TOAD], { scenes: [showing("the meeting of everyone in the whole bog", TOAD)] }));
    expect(find(long, "scene:the meeting of everyone in the whole bog").w).toBeGreaterThan(find(things, "scene:meeting").w);
  });
});

describe("tidy", () => {
  const things = thingsOf(BOG);
  const tidy = (l: Layout) => tidied(things, l, lined(BOG, l.by), 500);
  it("has everything that's on under one heading at most, and nothing over anything else", () => {
    for (const by of ["", "collection"]) {
      const l = tidy({ ...all(things), by });
      const under = l.heads.flatMap((h) => h.ids);
      expect(new Set(under).size).toBe(under.length);
      expect(under.length).toBeGreaterThan(things.length / 2);
      expect(apart(boxes(things, l))).toBe(true);
    }
  });
  const croaking = "object:toad#croaking";
  const [draft, published] = [CROAK.items[1].id, CROAK.items[0].id];
  const heads = (l: Layout) => headsHere(things, l).map((h) => h.name);
  const three = tidy(putAt(things, empty(), Object.fromEntries([croaking, draft, published].map((id, n) => [id, { x: 300 * n, y: 0 }]))));
  const by = (l: Layout, id: string, x: number, y: number) => letGo(things, movedTo(things, l, { [id]: { x: l.pos[id].x + x, y: l.pos[id].y + y } }), l);
  it("has no heading over only one thing", () => {
    expect(heads(tidy(putAt(things, empty(), { [croaking]: { x: 0, y: 0 } })))).toEqual([]);
    expect(heads(three)).toEqual(["toad"]);
    expect(heads(takeOff(things, three, [draft, published]))).toEqual([]);
  });
  it("has nothing under a heading that was dragged away from it", () => {
    expect(by(three, croaking, 4, 4).heads[0].ids).toContain(croaking);
    const l = by(three, croaking, 0, -900);
    expect(l.heads[0].ids.toSorted()).toEqual([published, draft].toSorted());
    expect(heads(by(l, draft, 0, 900))).toEqual([]);
  });
  it("has a heading go along with all that's under it, and the other way around", () => {
    const [head] = three.heads;
    const to = (ids: string[]) => Object.fromEntries(ids.map((id) => [id, { x: three.pos[id].x + 50, y: three.pos[id].y + 70 }]));
    const l = movedTo(things, three, to(head.ids));
    expect(l.heads[0]).toMatchObject({ x: head.x + 50, y: head.y + 70 });
    expect(movedTo(things, three, { [head.id]: { x: head.x + 50, y: head.y + 70 } }).pos).toEqual(l.pos);
  });
  it("keeps what's open so, with room for it", () => {
    let l = all(things);
    for (const id of ["scene:meeting", "scene:meeting>object:toad", "object:imp"]) l = openUp(things, l, id);
    l = tidy(l);
    expect(Object.keys(l.opened)).toHaveLength(3);
    expect(apart(boxes(things, l))).toBe(true);
  });
});

describe("what a thing is made of", () => {
  const things = thingsOf(BOG);
  const MET = "scene:meeting>object:toad";
  const parts = (id: string, mode: Layout["mode"] = "newest") => partsOf(things, find(things, id), mode).map((e) => e.id);
  it("is its objects for a scene, and its states and its other assets for an object", () => {
    expect(parts("scene:meeting")).toEqual(["object:toad", "object:imp"]);
    expect(parts("object:toad")).toEqual(["object:toad#croaking", TOAD.items[0].id]);
  });
  it("is the version of each piece that's shown, for a state", () => {
    expect(parts("object:toad#croaking")).toEqual([CROAK.items[1].id, STEP.items[0].id]);
    expect(parts("object:toad#croaking", "published")).toEqual([CROAK.items[0].id, STEP.items[0].id]);
  });
  it("is beside it on cards, each in a column with what's as far in, and none over another", () => {
    let l = putAt(things, empty(), { "scene:meeting": { x: 40, y: 40 } });
    for (const path of ["scene:meeting", MET, `${MET}>object:toad#croaking`]) l = openUp(things, l, path);
    const { things: seen, trees } = laid(things, l);
    expect(seen.map((one) => one.depth).toSorted()).toEqual([0, 1, 1, 2, 2, 3, 3]);
    expect(apart(seen)).toBe(true);
    for (const depth of [1, 2, 3]) expect(new Set(seen.filter((one) => one.depth === depth).map((one) => one.x)).size).toBe(1);
    const [tree] = trees;
    for (const one of seen) expect(one.x >= tree.x && one.y >= tree.y && one.x + one.w <= tree.x + tree.w && one.y + one.h <= tree.y + tree.h).toBe(true);
  });
  it("has a line to each card from what it's a part of", () => {
    let l = putAt(things, empty(), { "scene:meeting": { x: 40, y: 40 } });
    for (const path of ["scene:meeting", MET]) l = openUp(things, l, path);
    const { things: seen, trees } = laid(things, l);
    const at = (path: string) => seen.find((one) => one.path === path)!;
    expect(trees[0].ways).toHaveLength(seen.length - 1);
    for (const { path, from, to } of trees[0].ways) {
      const [one, in_] = [at(path), at(path.slice(0, path.lastIndexOf(">")))];
      expect(Math.abs(to.x + 40 - one.x) + Math.abs(to.y + 40 - (one.y + one.h / 2))).toBeLessThan(2);
      // From the canvas itself, it starts after the button.
      const after = in_.depth ? 0 : 36;
      expect(Math.abs(from.x + 40 - after - (in_.x + in_.w)) + Math.abs(from.y + 40 - (in_.y + in_.h / 2))).toBeLessThan(2);
    }
  });
  it("is on a branch of its own for what's in none of an object's states", () => {
    let l = openUp(things, putAt(things, empty(), { "object:toad": { x: 0, y: 0 } }), "object:toad");
    const rest = `object:toad>${REST}`;
    expect(laid(things, l).things.map((one) => one.name)).toEqual(["toad", "croaking", "In no state"]);
    expect(countOf(things, rest, "newest")).toBe(1);
    l = openUp(things, l, rest);
    expect(laid(things, l).things.some((one) => one.path === `${rest}>${TOAD.items[0].id}`)).toBe(true);
    expect(countOf(things, "object:imp", "newest")).toBe(2);
  });
  it("ends at the assets, which open to nothing", () => {
    expect(countOf(things, CROAK.items[0].id, "newest")).toBe(0);
    const on = putAt(things, empty(), { [CROAK.items[0].id]: { x: 0, y: 0 } });
    expect(laid(things, openUp(things, on, CROAK.items[0].id)).trees).toEqual([]);
  });
  it("can be on the canvas by itself too, which is where it's found then", () => {
    let l = openUp(things, put(things, empty(), [find(things, "object:toad")], VIEW, 500), "object:toad");
    expect(laid(things, l).paths.get("object:toad#croaking")).toBe("object:toad>object:toad#croaking");
    l = putAt(things, l, { "object:toad#croaking": { x: 900, y: 0 } });
    expect(laid(things, l).paths.get("object:toad#croaking")).toBe("object:toad#croaking");
    expect(laid(things, l).things.filter((one) => one.thing?.id === "object:toad#croaking")).toHaveLength(2);
  });
});

describe("the same thing in several places", () => {
  const things = thingsOf(BOG);
  const croaking = "object:toad>object:toad#croaking";
  const [draft, published] = [CROAK.items[1].id, CROAK.items[0].id];
  let l = putAt(things, empty(), {
    "scene:meeting": { x: 0, y: 0 },
    "object:toad": { x: 0, y: 400 },
    [draft]: { x: 0, y: 800 },
    [published]: { x: 99, y: 800 },
  });
  for (const path of ["scene:meeting", "object:toad", croaking]) l = openUp(things, l, path);
  const twins = (path: string) => twinsOf(things, laid(things, l).things, [path]);
  it("is found by itself and on every branch that's open", () => {
    expect(twins("object:toad")).toEqual(["scene:meeting>object:toad"]);
    expect(twins("scene:meeting>object:toad")).toEqual(["object:toad"]);
    expect(twins(croaking)).toEqual([]);
  });
  it("is found on a branch that shows another version of it, but not in one that's beside it", () => {
    expect(twins(published)).toEqual([`${croaking}>${draft}`]);
    expect(twins(draft)).toEqual([`${croaking}>${draft}`]);
  });
});

describe("opening something", () => {
  const things = thingsOf(BOG);
  const imp = IMP.items[0].id;
  const start = putAt(things, empty(), { "object:toad": { x: 0, y: 0 }, [imp]: { x: 160, y: 10 }, "object:imp": { x: 0, y: 130 } });
  const croaking = "object:toad>object:toad#croaking";
  it("moves what's in its way, and moves it back when it's shut", () => {
    const l = openUp(things, start, "object:toad");
    expect(l.pos["object:toad"]).toEqual(start.pos["object:toad"]);
    expect(apart(boxes(things, l))).toBe(true);
    expect(l.pos[imp].x).toBe(160);
    expect(shut(things, l, "object:toad")).toEqual(start);
  });
  it("makes more room for what's opened in it, and shuts all of that with it", () => {
    const before = openUp(things, start, "object:toad");
    const l = openUp(things, before, croaking);
    expect(apart(boxes(things, l))).toBe(true);
    expect(shut(things, l, croaking).pos).toEqual(before.pos);
    expect(shut(things, l, "object:toad")).toEqual(start);
  });
  it("shuts nothing beside it, so that two can be compared", () => {
    let l = putAt(things, empty(), { "scene:meeting": { x: 0, y: 0 } });
    for (const path of ["scene:meeting", "scene:meeting>object:toad", "scene:meeting>object:imp"]) l = openUp(things, l, path);
    expect(Object.keys(l.opened)).toHaveLength(3);
    expect(apart(laid(things, l).things)).toBe(true);
  });
  it("keeps two in a row apart, whatever is opened in them, and shuts them in any order", () => {
    const row = putAt(things, empty(), { "object:toad": { x: 0, y: 0 }, "object:imp": { x: 180, y: 0 }, [imp]: { x: 60, y: 130 } });
    let l = row;
    for (const path of ["object:toad", "object:imp", croaking]) {
      l = openUp(things, l, path);
      expect(apart(boxes(things, l))).toBe(true);
    }
    for (const path of ["object:toad", "object:imp"]) l = shut(things, l, path);
    expect(l).toEqual(row);
  });
  it("leaves something where it was dragged to since", () => {
    const l = forgotten(openUp(things, start, "object:toad"), [imp]);
    expect(shut(things, l, "object:toad").pos[imp]).toEqual(l.pos[imp]);
  });
  it("moves back what made room for it when it's taken off", () => {
    const l = takeOff(things, openUp(things, start, "object:toad"), ["object:toad"]);
    expect(l.pos).toEqual({ [imp]: start.pos[imp], "object:imp": start.pos["object:imp"] });
  });
  it("goes as far as it's asked to for everything at once, and back", () => {
    const on = putAt(things, empty(), { "scene:meeting": { x: 0, y: 0 }, "object:toad": { x: 0, y: 260 } });
    const deepest = (l: Layout) => Math.max(...laid(things, l).things.map((one) => one.depth));
    expect(levelsOf(things, on)).toEqual({ levels: ["scene", "object", "state", "part"], at: "scene" });
    for (const [n, level] of (["scene", "object", "state", "part"] as const).entries()) {
      const l = openTo(things, on, level);
      expect([deepest(l), levelsOf(things, l).at]).toEqual([n, level]);
      expect(apart(boxes(things, l))).toBe(true);
    }
    expect(openTo(things, openTo(things, on, "part"), "scene")).toEqual(on);
    expect(levelsOf(things, openUp(things, openTo(things, on, "object"), "scene:meeting>object:toad")).at).toBe(null);
  });
  it("starts from what there is, and says nothing of what can't be opened", () => {
    expect(levelsOf(things, putAt(things, empty(), { "object:toad": { x: 0, y: 0 }, [imp]: { x: 200, y: 0 } })).levels).toEqual(["object", "state", "part"]);
    expect(levelsOf(things, putAt(things, empty(), { [imp]: { x: 0, y: 0 } })).levels).toEqual([]);
  });
});

describe("the way to something", () => {
  it("has it, and all that it's in", () => {
    expect([...wayTo(["object:toad>object:toad#croaking", "scene:meeting"])]).toEqual(["object:toad", "object:toad>object:toad#croaking", "scene:meeting"]);
  });
});

describe("following the game", () => {
  const [one, two] = MENU.items.map((i) => i.id);
  const on = (g: Game) =>
    put(
      thingsOf(g),
      empty(),
      thingsOf(g).filter((e) => "item" in e),
      VIEW,
      500,
    );
  const before = on(game([TOAD, MENU]));
  it("has the published one take the place of the version it was", () => {
    const l = followed(thingsOf(game([TOAD, asset("menu", "button", "ui", ["published"], 30)])), before, VIEW);
    expect(l.pos["menu/button/ui@published"]).toEqual(before.pos[one]);
    expect(Object.keys(l.pos)).toHaveLength(2);
  });
  it("puts a new version beside the others, and moves nothing", () => {
    const things = thingsOf(game([TOAD, asset("menu", "button", "ui", ["b-s1.png", "b-s2.png", "b-s3.png"], 30)]));
    const l = followed(things, before, VIEW);
    expect(l.pos).toMatchObject(before.pos);
    expect(apart(boxes(things, l))).toBe(true);
    expect(Math.abs(l.pos["menu/button/ui@b-s3.png"].y - l.pos[two].y)).toBeLessThan(80);
  });
  it("puts on nothing of what isn't there, nor a version that was taken off", () => {
    const things = thingsOf(game([TOAD, MENU, IMP]));
    const l = followed(things, takeOff(things, before, [two]), VIEW);
    expect(Object.keys(l.pos).toSorted()).toEqual([one, TOAD.items[0].id].toSorted());
  });
  it("shows the published one again when the only draft that was on is thrown away", () => {
    const draft = asset("menu", "button", "ui", ["published", "b-s2.png"], 30);
    const l = putAt(thingsOf(game([draft])), empty(), { [two]: { x: 5, y: 6 } });
    const after = followed(thingsOf(game([asset("menu", "button", "ui", ["published"], 30)])), l, VIEW);
    expect(after.pos).toEqual({ "menu/button/ui@published": { x: 5, y: 6 } });
  });
  it("forgets what was open of something that's gone", () => {
    const things = thingsOf(BOG);
    const l = openUp(things, openUp(things, put(things, empty(), [find(things, "object:toad")], VIEW, 500), "object:toad"), "object:toad>object:toad#croaking");
    expect(Object.keys(followed(thingsOf({ ...BOG, states: [] }), l, VIEW).opened)).toEqual(["object:toad"]);
  });
});

describe("a free place", () => {
  const things = thingsOf(game([TOAD, IMP]));
  const toad = TOAD.items[0].id;
  const need = { w: 48, h: 48 + LABEL };
  it("is the nearest that's empty", () => {
    const l = { ...empty(), pos: { [toad]: { x: 100, y: 100 } } };
    const at = freePlace(things, l, need, VIEW, { x: 100, y: 100 });
    expect(apart([{ ...at, ...need }, ...boxes(things, l)])).toBe(true);
    expect(Math.hypot(at.x - 100, at.y - 100)).toBeLessThan(80);
  });
  it("is below everything when the view is full", () => {
    const l = { ...empty(), pos: { [toad]: { x: 0, y: 0 } } };
    expect(freePlace(things, l, need, { x: 0, y: 0, w: 60, h: 60 }, { x: 0, y: 0 }).y).toBeGreaterThan(bounds(things, l)!.h);
  });
});

describe("an object as one thing", () => {
  const looks = (g: Game, id: string) => {
    const whole = find(thingsOf(g), `object:${id}`);
    return isWhole(whole) ? [whole.lead.newest].flat().map(nameOf) : [];
  };
  it("looks like its first state, or else like its sprite, or else like a few of its assets", () => {
    expect(looks(BOG, "toad")).toEqual(["toad croaking"]);
    expect(looks(game([CROAK, TOAD]), "toad")).toEqual(["published"]);
    expect(looks(BOG, "menu")).toEqual(["b-s1.png"]);
  });
  it("is there with nothing in it yet, but not when it has no doc either", () => {
    const bog = game([TOAD]);
    expect(find(thingsOf(bog), "object:imp")).toMatchObject({ lead: { newest: [] } });
    const without = { ...bog, objects: bog.objects.map((o) => ({ ...o, doc: false })) };
    expect(find(thingsOf(without), "object:imp")).toBeUndefined();
  });
  it("is something that other things are put on only when it's a place, as with its states", () => {
    const g = game([TOAD, POND], { states: [state("toad", "sitting", TOAD), state("menu", "still", POND)], scenes: [scene("pond", "Pond", ["toad"])] });
    const under = thingsOf(g).filter((e) => !("item" in e) && isUnder(e));
    expect(under.map((e) => e.id)).toEqual(["object:menu#still", "scene:pond", "object:menu"]);
  });
});

describe("what's changed since it was published", () => {
  const LEAP = asset("imp", "leap", "animation", ["leap.webp"]);
  const g = game([TOAD, CROAK, IMP, LEAP], {
    states: [state("toad", "sitting", TOAD), state("toad", "croaking", CROAK), state("imp", "resting", IMP)],
    scenes: [showing("quiet", TOAD, IMP), showing("loud", TOAD, CROAK)],
  });
  const things = thingsOf(g);
  it("is every scene, object and state that has a draft in it, as the review of each counts", () => {
    const scenes = things.filter(isScene);
    const whole = things.filter((e) => !("item" in e));
    const dots = whole.filter((e) => changesOf(e).hasDrafts).map((e) => e.id);
    expect(dots).toEqual(["object:toad#croaking", "scene:loud", "object:toad", "object:imp"]);
    expect(dots).toEqual(whole.map((e) => e.id).filter((id) => toReview({ game: g, scenes }, id).length));
  });
  it("is an object too when only another's asset in one of its states is", () => {
    const borrowed = thingsOf(game([TOAD, IMP, LEAP], { states: [state("toad", "leaping", TOAD, LEAP)] }));
    expect(changesOf(find(borrowed, "object:toad")).hasDrafts).toBe(true);
  });
  it("can be compared only with something published, and can always be left again", () => {
    const can = (id: string) => [compares(find(things, id), "newest"), compares(find(things, id), "published")];
    expect(can("object:toad#croaking")).toEqual([true, true]);
    expect(can(LEAP.items[0].id)).toEqual([false, true]);
    expect(can("object:toad#sitting")).toEqual([false, false]);
  });
});
