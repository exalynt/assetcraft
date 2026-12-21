import { describe, expect, it } from "vitest";
import { asset, CROAK, game, IMP, MENU, scene, showing, state, thingsOf, TOAD } from "./bog.ts";
import {
  bounds,
  empty,
  followed,
  forgotten,
  frameOf,
  freePlace,
  here,
  hits,
  isUnder,
  isWhole,
  laid,
  LABEL,
  nameOf,
  openUp,
  partsOf,
  put,
  putAt,
  shut,
  takeOff,
  tidied,
  type Box,
  type Layout,
} from "./layout.ts";
import { lined } from "./tree.ts";
import type { Game, Thing } from "./types.ts";

const VIEW = { x: 0, y: 0, w: 600, h: 400 };
const POND = asset("menu", "pond", "backdrop", ["published"], 200);
const STEP = asset("imp", "step", "effect", ["published"], 32, 4);
/* A toad that croaks, with a step of the imp's in it, and a scene with both. */
const BOG = game([TOAD, CROAK, IMP, STEP, MENU], { states: [state("toad", "croaking", CROAK, STEP)], scenes: [showing("meeting", TOAD, IMP)] });

const all = (things: Thing[], l = empty()) => put(things, l, things, VIEW, 500);
const find = (things: Thing[], id: string) => things.find((e) => e.id === id)!;
/* The room each thing on the canvas takes, and each frame. */
const boxes = (things: Thing[], l: Layout): Box[] =>
  here(things, l).flatMap((e) => [{ ...l.pos[e.id], w: e.w, h: e.h + LABEL }, frameOf(things, l, e) ?? []].flat());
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

describe("tidy", () => {
  const things = thingsOf(BOG);
  const tidy = (l: Layout) => tidied(things, l, lined(BOG, l.by), 500);
  it("has everything that's on under a heading once, and nothing over anything else", () => {
    for (const by of ["", "kind:level"]) {
      const l = tidy({ ...all(things), by });
      expect(l.heads.flatMap((h) => h.ids).toSorted()).toEqual(things.map((e) => e.id).toSorted());
      expect(apart(boxes(things, l))).toBe(true);
    }
  });
  it("keeps what's open so, with room for it", () => {
    let l = all(things);
    for (const id of ["scene:meeting", "scene:meeting>object:toad", CROAK.items[0].id]) l = openUp(things, l, id);
    l = tidy(l);
    expect(Object.keys(l.opened)).toHaveLength(3);
    expect(apart(boxes(things, l))).toBe(true);
  });
  it("puts what isn't shown now below the rest, so it's in nobody's way later", () => {
    const l = tidy({ ...all(things), show: "drafts" });
    expect(apart(boxes(things, { ...l, show: "all" }))).toBe(true);
  });
});

describe("what a thing is made of", () => {
  const things = thingsOf(BOG);
  const parts = (id: string, show: Layout["show"] = "all") => partsOf(things, find(things, id), show).map((e) => e.id);
  it("is its objects for a scene, and its states and its other assets for an object", () => {
    expect(parts("scene:meeting")).toEqual(["object:toad", "object:imp"]);
    expect(parts("object:toad")).toEqual(["object:toad#croaking", TOAD.items[0].id]);
  });
  it("is the version of each piece that's shown, for a state", () => {
    expect(parts("object:toad#croaking")).toEqual([CROAK.items[1].id, STEP.items[0].id]);
    expect(parts("object:toad#croaking", "published")).toEqual([CROAK.items[0].id, STEP.items[0].id]);
  });
  it("is in its frame, with the frames of what's open in there, and nothing over anything else", () => {
    let l = put(things, empty(), [find(things, "scene:meeting")], VIEW, 500);
    const toad = "scene:meeting>object:toad";
    for (const path of ["scene:meeting", toad, `${toad}>object:toad#croaking`, `${toad}>object:toad#croaking>${CROAK.items[1].id}`])
      l = openUp(things, l, path);
    const { things: seen, frames } = laid(things, l);
    expect(frames.map((f) => f.depth).toSorted()).toEqual([0, 1, 2, 3]);
    for (const f of frames) {
      const mine = seen.filter((one) => one.path.startsWith(`${f.path}>`) && one.depth === f.depth + 1);
      expect(apart(mine.map((one) => ({ ...one, h: one.h + LABEL })))).toBe(true);
      for (const one of mine) expect(one.x >= f.x && one.y >= f.y && one.x + one.w <= f.x + f.w && one.y + one.h + LABEL <= f.y + f.h).toBe(true);
    }
    expect(frames.at(-1)!.sheet?.id ?? frames.find((f) => f.sheet)!.sheet!.id).toBe(CROAK.items[1].id);
  });
  it("can be on the canvas by itself too, which is where it's found then", () => {
    let l = openUp(things, put(things, empty(), [find(things, "object:toad")], VIEW, 500), "object:toad");
    expect(laid(things, l).paths.get("object:toad#croaking")).toBe("object:toad>object:toad#croaking");
    l = putAt(things, l, { "object:toad#croaking": { x: 900, y: 0 } });
    expect(laid(things, l).paths.get("object:toad#croaking")).toBe("object:toad#croaking");
    expect(laid(things, l).things.filter((one) => one.thing.id === "object:toad#croaking")).toHaveLength(2);
  });
});

describe("opening something", () => {
  const things = thingsOf(BOG);
  const [croak, imp] = [CROAK.items[0].id, IMP.items[0].id];
  const start = putAt(things, empty(), { [croak]: { x: 0, y: 0 }, [imp]: { x: 100, y: 90 }, "object:imp": { x: 90, y: 10 } });
  it("moves what's in its way, and moves it back when it's shut", () => {
    const l = openUp(things, start, croak);
    expect(frameOf(things, l, find(things, croak))!.w).toBe(8 * 64);
    expect(apart(boxes(things, l))).toBe(true);
    expect(shut(things, l, croak)).toEqual(start);
  });
  it("makes more room for what's opened in it, and shuts all of that with it", () => {
    let l = openUp(things, putAt(things, start, { "object:toad": { x: 0, y: -200 } }), "object:toad");
    const before = l;
    l = openUp(things, l, "object:toad>object:toad#croaking");
    expect(apart(boxes(things, l))).toBe(true);
    expect(shut(things, l, "object:toad>object:toad#croaking").pos).toEqual(before.pos);
    expect(shut(things, l, "object:toad")).toMatchObject({ opened: {}, pos: start.pos });
  });
  it("keeps the frames of two in a row apart, whatever is opened in them, and shuts them in any order", () => {
    const row = putAt(things, empty(), { "object:toad": { x: 0, y: 0 }, [croak]: { x: 120, y: 0 }, [imp]: { x: 60, y: 90 } });
    let l = row;
    const open = ["object:toad", croak, "object:toad>object:toad#croaking", `object:toad>object:toad#croaking>${CROAK.items[1].id}`];
    for (const path of open) {
      l = openUp(things, l, path);
      expect(apart(boxes(things, l))).toBe(true);
    }
    for (const path of ["object:toad", croak]) l = shut(things, l, path);
    expect(l).toEqual(row);
  });
  it("leaves something where it was dragged to since", () => {
    const l = forgotten(openUp(things, start, croak), [imp]);
    expect(shut(things, l, croak).pos[imp]).toEqual(l.pos[imp]);
  });
  it("moves back what made room for it when it's taken off", () => {
    const l = takeOff(things, openUp(things, start, croak), [croak]);
    expect(l.pos).toEqual({ [imp]: start.pos[imp], "object:imp": start.pos["object:imp"] });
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

describe("what's shown", () => {
  const things = thingsOf({ ...game([TOAD, CROAK, IMP, POND]), scenes: [showing("croaking", POND, CROAK), showing("meeting", TOAD, IMP)] });
  const shown = (show: Layout["show"]) =>
    here(things, { ...all(things), show })
      .filter((e) => !("item" in e))
      .map((e) => e.id);
  it("is a scene or an object with a draft in it, or with something published", () => {
    expect(shown("drafts")).toEqual(["scene:croaking", "object:toad"]);
    expect(shown("published")).toHaveLength(5);
  });
  it("is the published one beside the drafts of the same asset", () => {
    const names = here(things, { ...all(things), show: "drafts" }).flatMap((e) => ("item" in e ? [e.item.name] : []));
    expect(names).toEqual(["published", "croak-sheet.webp"]);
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
  it("isn't there when there's nothing of it", () => {
    expect(find(thingsOf(game([TOAD])), "object:imp")).toBeUndefined();
  });
  it("is something that other things are put on only when it's a place, as with its states", () => {
    const g = game([TOAD, POND], { states: [state("toad", "sitting", TOAD), state("menu", "still", POND)], scenes: [scene("pond", "Pond", ["toad"])] });
    const under = thingsOf(g).filter((e) => !("item" in e) && isUnder(e));
    expect(under.map((e) => e.id)).toEqual(["object:menu#still", "scene:pond", "object:menu"]);
  });
});
