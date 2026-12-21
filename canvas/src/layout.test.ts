import { describe, expect, it } from "vitest";
import {
  bounds,
  boxOf,
  empty,
  entriesOf,
  followed,
  freePlace,
  here,
  isUnder,
  hits,
  lookedFor,
  openSheet,
  scenesOf,
  sections,
  shutSheet,
  tidied,
  waysToSort,
  type Layout,
} from "./layout.ts";
import type { Asset, AssetType, Game, Item, Scene, State, Track } from "./types.ts";

const NAMES = { sprite: "Sprites", animation: "Animations", effect: "Effects", backdrop: "Backdrops", ui: "UI", sfx: "SFX", music: "Music", voice: "Voice" };
const VIEW = { x: 0, y: 0, w: 600, h: 400 };

function asset(object: string, name: string, type: AssetType, versions: string[], size = 48, frames = 0): Asset {
  const id = `${object}/${name}/${type}`;
  const items = versions.map((v): Item => ({
    ...{ id: `${id}@${v}`, name: v, file: v, stamp: "1", draft: v !== "accepted", colors: [], off: [] },
    picture: { w: size, h: size, cols: frames || 1, rows: 1, steps: Array.from({ length: frames }, (_, i) => [i, 100]) },
  }));
  const working = items.some((i) => i.draft);
  const about = { kind: type, listed: true, working, elsewhere: false, cues: [], description: "", to: null, inGame: !working, with: [], from: [] };
  return { id, object, name, type, status: working ? "draft" : "accepted", items, ...about };
}

function game(...assets: Asset[]): Game {
  const object = (id: string, groups: string[]) => ({ id, name: id, collection: "bog", groups, palette: [] });
  return {
    ...{ name: "bog", stamp: "1", wrong: 0, states: [], scenes: [], collections: [{ id: "bog", name: "Bog" }], assets },
    groups: [
      { id: "swamp", name: "The swamp", kind: "level" },
      { id: "mine", name: "The mine", kind: "level" },
      { id: "enemies", name: "Enemies", kind: "role" },
    ],
    objects: [object("toad", ["swamp", "mine", "enemies"]), object("imp", ["mine"]), object("menu", [])],
  };
}

const TOAD = asset("toad", "toad", "sprite", ["accepted"]);
const CROAK = asset("toad", "croak", "animation", ["accepted", "croak-sheet.webp"], 64, 8);
const IMP = asset("imp", "imp", "sprite", ["accepted"]);
const MENU = asset("menu", "button", "ui", ["b-s1.png", "b-s2.png"], 30);

const assetsBy = (g: Game, by: string) => sections(g, by, NAMES).filter((s) => s.level === "asset");
const tidy = (g: Game, l: Layout) => tidied(entriesOf(g), l, sections(g, l.by, NAMES), 500);

describe("sorting", () => {
  const g = game(TOAD, CROAK, IMP, MENU);
  it("offers each kind of group there is, in the user's own words", () => {
    expect(waysToSort(g).map((w) => w.name)).toEqual(["Level", "Role", "Object", "Type", "Collection"]);
  });
  it("puts an object in two levels under both, and one in none last", () => {
    expect(assetsBy(g, "kind:level").map((s) => [s.name, s.assets.map((a) => a.name)])).toEqual([
      ["The swamp", ["toad", "croak"]],
      ["The mine", ["toad", "imp", "croak"]],
      ["No level", ["button"]],
    ]);
  });
});

describe("tidy", () => {
  const g = game(TOAD, CROAK, IMP, MENU);
  const entries = entriesOf(g);
  it("puts everything on once, and nothing over anything else", () => {
    const l = tidy(g, empty("kind:level"));
    const boxes = here(entries, l).map((e) => boxOf(l, e));
    expect(boxes).toHaveLength(6);
    for (const [i, a] of boxes.entries()) for (const b of boxes.slice(i + 1)) expect(hits(a, b)).toBe(false);
    expect(l.heads.flatMap((h) => h.ids)).toHaveLength(6);
  });
  it("leaves out what was taken off, or isn't shown", () => {
    const l = tidy(g, { ...empty("object"), off: { [IMP.items[0].id]: true }, show: "settled" });
    expect(here(entries, l).map((e) => e.id)).toEqual([TOAD.items[0].id, CROAK.items[0].id]);
  });
  it("shows the accepted one beside the versions of what's being worked on", () => {
    const l = tidy(g, { ...empty("object"), show: "working" });
    expect(here(entries, l).map((e) => e.asset.name)).toEqual(["croak", "croak", "button", "button"]);
  });
});

describe("following the game", () => {
  it("has the accepted one take the place of the version it was", () => {
    const before = { ...tidy(game(TOAD, MENU), empty("object")), tidy: false };
    const l = followed(entriesOf(game(TOAD, asset("menu", "button", "ui", ["accepted"], 30))), before, VIEW);
    expect(l.pos["menu/button/ui@accepted"]).toEqual(before.pos["menu/button/ui@b-s1.png"]);
    expect(Object.keys(l.pos)).toHaveLength(2);
    expect(l.heads.find((h) => h.name === "menu assets")!.ids).toEqual(["menu/button/ui@accepted"]);
  });
  it("puts a new version beside the others, and moves nothing", () => {
    const before = { ...tidy(game(TOAD, MENU), empty("object")), tidy: false };
    const entries = entriesOf(game(TOAD, asset("menu", "button", "ui", ["b-s1.png", "b-s2.png", "b-s3.png"], 30)));
    const l = followed(entries, before, VIEW);
    expect(l.pos).toMatchObject(before.pos);
    const mine = entries.find((e) => e.id.endsWith("b-s3.png"))!;
    expect(here(entries, l).filter((e) => e !== mine && hits(boxOf(l, e), boxOf(l, mine)))).toEqual([]);
    expect(Math.abs(l.pos[mine.id].y - l.pos["menu/button/ui@b-s2.png"].y)).toBeLessThan(80);
  });
  it("leaves off what was taken off", () => {
    const before = { ...tidy(game(TOAD, IMP), empty("object")), off: { [IMP.items[0].id]: true as const } };
    expect(here(entriesOf(game(TOAD, IMP)), followed(entriesOf(game(TOAD, IMP)), before, VIEW))).toHaveLength(1);
  });
});

describe("a sprite sheet", () => {
  const g = game(CROAK, IMP);
  const entries = entriesOf(g);
  const [croak, , imp] = entries;
  const start: Layout = { ...empty("object"), tidy: false, pos: { [croak.id]: { x: 0, y: 0 }, [imp.id]: { x: 100, y: 90 } } };
  it("moves what's below it out of the way, and back", () => {
    const open = openSheet(entries, start, croak);
    expect(hits(boxOf(open, croak), boxOf(open, imp))).toBe(false);
    expect(boxOf(open, croak).w).toBe(8 * 64);
    expect(shutSheet(entries, open, croak)).toEqual(start);
  });
});

describe("a free place", () => {
  const g = game(TOAD, IMP);
  const [toad, imp] = entriesOf(g);
  it("is the nearest that's empty", () => {
    const l = { ...empty("object"), pos: { [toad.id]: { x: 100, y: 100 } } };
    const at = freePlace([toad, imp], l, imp, VIEW, { x: 100, y: 100 });
    expect(hits({ ...at, w: imp.w, h: imp.h }, boxOf(l, toad))).toBe(false);
    expect(Math.hypot(at.x - 100, at.y - 100)).toBeLessThan(80);
  });
  it("is below everything when the view is full", () => {
    const l = { ...empty("object"), pos: { [toad.id]: { x: 0, y: 0 } } };
    expect(freePlace([toad, imp], l, imp, { x: 0, y: 0, w: 60, h: 60 }, { x: 0, y: 0 }).y).toBeGreaterThan(bounds([toad], l)!.h);
  });
});

const nothing = { wrong: [], notes: [] };
const scene = (id: string, name: string, uses: string[], more: Partial<Scene> = {}): Scene => ({
  ...{ ref: `scene:${id}`, id, name, description: "Mud everywhere.", collection: "bog", uses, newest: nothing, accepted: nothing },
  ...more,
});

const state = (object: string, short: string, shows: Asset): State => ({
  ...scene(short, `${object} ${short}`, [object], { newest: { ...nothing, size: [64, 64], still: [{ asset: shows.id } as Track], objects: [placed(shows)] } }),
  ...{ ref: `object:${object}#${short}`, object, short, pieces: [] },
});
const placed = (a: Asset) => ({
  ...{ key: a.object, object: a.object, shows: a.id, state: null, at: [0, 0] as [number, number], flip: false, wears: {}, sound: false },
});

describe("scenes on the canvas", () => {
  const POND = asset("menu", "pond", "backdrop", ["accepted"], 200);
  const showing = (id: string, ...shows: Asset[]) => {
    const objects = shows.map(placed);
    const still = shows.map((a) => ({ asset: a.id }) as Track);
    return scene(id, id, [...new Set(shows.map((a) => a.object))], { newest: { ...nothing, size: [320, 180], objects, still } });
  };
  const g: Game = { ...game(TOAD, CROAK, IMP, POND), scenes: [showing("croaking", POND, CROAK), showing("meeting", TOAD, IMP)] };
  const under = (by: string) =>
    Object.fromEntries(sections(g, by, NAMES).flatMap((s) => (s.level === "scene" ? [[s.name, s.scenes.map((one) => one.id)]] : [])));

  it("are by themselves, but under the group that all of whoever stands in them is in", () => {
    for (const by of ["object", "type", "collection"]) expect(under(by)).toEqual({ Scenes: ["croaking", "meeting"] });
    expect(under("kind:level")).toEqual({ "The swamp": ["croaking"], "The mine": ["croaking", "meeting"] });
    expect(under("kind:role")).toEqual({ Enemies: ["croaking"], Scenes: ["meeting"] });
  });
  it("have rows of their own, over nothing else", () => {
    const things = [...entriesOf(g), ...scenesOf(g)];
    const l = tidied(things, empty("object"), sections(g, "object", NAMES), 500);
    const boxes = here(things, l).map((e) => boxOf(l, e));
    expect(boxes).toHaveLength(7);
    for (const [i, a] of boxes.entries()) for (const b of boxes.slice(i + 1)) expect(hits(a, b)).toBe(false);
    expect(l.heads[0]).toMatchObject({ name: "Scenes", type: "scene", ids: ["scene:croaking", "scene:meeting"] });
  });
  it("are shown when something in them is being worked on, or accepted", () => {
    const things = scenesOf(g);
    const l = tidied(things, empty("object"), sections(g, "object", NAMES), 500);
    const shown = (show: Layout["show"]) => here(things, { ...l, show }).map((e) => e.scene.id);
    expect([shown("all"), shown("working"), shown("settled")]).toEqual([["croaking", "meeting"], ["croaking"], ["croaking", "meeting"]]);
  });
  it("stay where they are as the game changes", () => {
    const before = { ...empty("object"), tidy: false, pos: { "scene:meeting": { x: 900, y: 40 } } };
    expect(followed([...entriesOf(g), ...scenesOf(g)], before, VIEW).pos["scene:meeting"]).toEqual({ x: 900, y: 40 });
  });
});

describe("an object's states", () => {
  const g: Game = {
    ...game(TOAD, CROAK, IMP),
    states: [state("toad", "sitting", TOAD), state("toad", "croaking", CROAK)],
    scenes: [scene("pond", "Pond", ["toad"])],
  };
  it("are under its name, between the scenes and the assets, however those are sorted", () => {
    for (const by of ["object", "type", "kind:level"]) {
      const found = sections(g, by, NAMES);
      expect(found.map((s) => s.level).filter((l, n, all) => l !== all[n - 1])).toEqual(["scene", "object", "asset"]);
      expect(found.find((s) => s.level === "object" && s.name === "toad")!.scenes.map((s) => s.ref)).toEqual(["object:toad#sitting", "object:toad#croaking"]);
    }
  });
  it("have a heading of their own on the canvas, and an object without any has none", () => {
    const things = [...entriesOf(g), ...scenesOf(g)];
    const l = tidied(things, empty("object"), sections(g, "object", NAMES), 500);
    expect(l.heads.map((h) => [h.name, h.type])).toEqual([
      ["Scenes", "scene"],
      ["toad", "object"],
      ["toad assets", undefined],
      ["imp assets", undefined],
    ]);
    const boxes = here(things, l).map((e) => boxOf(l, e));
    for (const [i, a] of boxes.entries()) for (const b of boxes.slice(i + 1)) expect(hits(a, b)).toBe(false);
  });
  it("are something that other things are put on only when they're a place", () => {
    const POND = asset("pond", "pond", "backdrop", ["accepted"], 200);
    const [sitting, still, pond] = scenesOf({ ...g, states: [state("toad", "sitting", TOAD), state("pond", "still", POND)] });
    expect([sitting, still, pond].map(isUnder)).toEqual([false, true, true]);
  });
});

describe("looking for scenes", () => {
  const g: Game = { ...game(TOAD, IMP), scenes: [scene("pond-fight", "Trouble at the pond", ["toad", "menu"]), scene("mine-start", "Into the dark", ["imp"])] };
  const ids = (query: string) => lookedFor(g, query, g.scenes).map((s) => s.id);
  it("finds them by ID, name, description, collection, and who's in them", () => {
    expect(["pond-fight", "TROUBLE", "mud pond", "toad", "menu trouble"].map((q) => ids(q))).toEqual(Array(5).fill(["pond-fight"]));
    expect([ids(""), ids(" scene "), ids("bog"), ids("castle")]).toEqual([ids(""), ids(""), ids(""), []]);
  });
  it("finds states by their object too", () => {
    const states = [state("toad", "heavy-attack", TOAD), state("imp", "sitting", IMP)];
    expect(lookedFor(g, "toad attack", states).map((s) => s.ref)).toEqual(["object:toad#heavy-attack"]);
  });
});
