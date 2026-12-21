import { describe, expect, it } from "vitest";
import { asset, CROAK, game, IMP, MENU, scene, showing, state, thingsOf, TOAD } from "./bog.ts";
import type { Game } from "./types.ts";
import { foundIn, lined, lookedFor, sections, type Ask } from "./tree.ts";

const NAMES = { sprite: "Sprites", animation: "Animations", effect: "Effects", backdrop: "Backdrops", ui: "UI", sfx: "SFX", music: "Music", voice: "Voice" };
const POND = asset("menu", "pond", "backdrop", ["published"], 200);

describe("grouping", () => {
  const g = game([TOAD, CROAK, IMP, POND], { scenes: [showing("croaking", POND, CROAK), showing("meeting", TOAD, IMP)] });
  const names = (by: string) => sections(g, by).map((s) => [s.name, s.scenes.map((one) => one.id), s.objects.map((o) => o.id)]);

  it("has only the scenes and the objects without any", () => {
    expect(names("")).toEqual([
      ["Scenes", ["croaking", "meeting"], []],
      ["Objects", [], ["toad", "imp", "menu"]],
    ]);
  });
  it("puts an object under each of its collections, and one in none last", () => {
    expect(names("collection")).toEqual([
      ["The swamp", ["croaking"], ["toad"]],
      ["The mine", ["croaking", "meeting"], ["toad", "imp"]],
      ["Enemies", ["croaking"], ["toad"]],
      ["No collection", [], ["menu"]],
    ]);
  });
  it("puts a scene in a collection only when all it's about is in there", () => {
    const mixed = game([TOAD, IMP, MENU], { scenes: [showing("shop", TOAD, MENU)] });
    expect(sections(mixed, "collection").flatMap((s) => (s.scenes.length ? [s.name] : []))).toEqual(["Scenes"]);
  });
});

describe("assets that belong to no object", () => {
  const names = (g: Game) => sections(g, "").map((s) => [s.name, s.objects.map((o) => o.id)]);
  const hit = asset("imp", "hit", "effect", ["published"]);
  it("are those of an interface, and those that can't stand anywhere", () => {
    expect(names(game([TOAD, hit, MENU]))).toEqual([
      ["Objects", ["toad"]],
      ["Other assets", ["imp", "menu"]],
    ]);
  });
  it("are an object's once it has a state, or a sprite, and one with nothing yet stays an object", () => {
    expect(names(game([TOAD, hit], { states: [state("imp", "hitting", hit)] }))).toEqual([["Objects", ["toad", "imp", "menu"]]]);
    expect(names(game([TOAD, hit, IMP]))).toEqual([["Objects", ["toad", "imp", "menu"]]]);
  });
});

describe("the order for Tidy", () => {
  it("has what's on by itself of an object under its name", () => {
    const g = game([CROAK, TOAD, IMP], { states: [state("toad", "sitting", TOAD)], scenes: [scene("pond", "Pond", ["toad"])] });
    const found = lined(g, "").map((l) => [l.name, l.bases]);
    expect(found.slice(0, 3)).toEqual([
      ["Scenes", ["scene:pond"]],
      ["Objects", ["object:toad", "object:imp", "object:menu"]],
      ["toad", ["object:toad#sitting", TOAD.id, CROAK.id]],
    ]);
  });
});

describe("what the sidebar lists", () => {
  const g = game([TOAD, CROAK, IMP, MENU], { states: [state("toad", "croaking", CROAK)], scenes: [scene("pond", "Pond", ["toad"])] });
  const find = (ask: Partial<Ask>) => {
    const { drafts, sections } = foundIn(g, thingsOf(g), NAMES, { query: "", collection: "", level: "all", only: [], status: "", by: "", ...ask });
    const objects = sections.flatMap((s) => s.objects);
    return {
      drafts: drafts.map((a) => a.name),
      scenes: sections.flatMap((s) => s.scenes.map((one) => one.id)),
      objects: Object.fromEntries(objects.map((o) => [o.object.id, [...o.states.map((s) => s.short), ...[...o.assets, ...o.rest].map((a) => a.name)]])),
      sets: objects.filter((o) => o.set).map((o) => o.object.id),
      assets: Object.fromEntries(sections.filter((s) => s.assets.length).map((s) => [s.name, s.assets.map((a) => a.name)])),
      open: objects.filter((o) => o.opens).map((o) => o.object.id),
    };
  };
  it("is all there is, with the objects folded and the drafts once more by themselves", () => {
    expect(find({})).toEqual({
      drafts: ["croak", "button"],
      scenes: ["pond"],
      objects: { toad: ["croaking", "croak", "toad"], imp: ["imp"], menu: ["button"] },
      sets: ["menu"],
      assets: {},
      open: [],
    });
  });
  it("keeps an object folded that's looked for itself, and opens one that something in it is found of", () => {
    expect(find({ query: "toad" })).toMatchObject({ objects: { toad: ["croaking", "croak", "toad"] }, open: [] });
    expect(find({ query: "toad croak" })).toMatchObject({ objects: { toad: ["croaking", "croak"] }, open: ["toad"] });
  });
  it("has only assets when it's narrowed down to a type", () => {
    expect(find({ only: ["animation"] })).toMatchObject({ drafts: ["croak"], scenes: [], objects: { toad: ["croak"] }, open: ["toad"] });
  });
  it("has only the scenes, only the objects or only the assets when that's asked for", () => {
    expect(find({ level: "scene" })).toMatchObject({ drafts: [], scenes: ["pond"], objects: {}, assets: {} });
    expect(Object.keys(find({ level: "object" }).objects)).toEqual(["toad", "imp"]);
    expect(find({ level: "asset" })).toMatchObject({ drafts: ["croak", "button"], scenes: [], objects: {} });
    expect(find({ level: "asset" }).assets).toEqual({ toad: ["croak", "toad"], imp: ["imp"], menu: ["button"] });
    expect(find({ level: "asset", only: ["ui"] }).assets).toEqual({ menu: ["button"] });
  });
  it("says which assets are in no state, but not of an object that has none", () => {
    const { sections } = foundIn(g, thingsOf(g), NAMES, { query: "", collection: "", level: "all", only: [], status: "", by: "" });
    const rest = sections.flatMap((s) => s.objects.map((o) => [o.object.id, o.rest.map((a) => a.name)]));
    expect(rest).toEqual([
      ["toad", ["toad"]],
      ["imp", []],
      ["menu", []],
    ]);
  });
  it("has no drafts apart when only those are shown, or none", () => {
    expect(find({ status: "drafts" })).toMatchObject({ drafts: [], objects: { toad: ["croaking", "croak"], menu: ["button"] } });
    expect(find({ status: "published" })).toMatchObject({ drafts: [], objects: { toad: ["croaking", "croak", "toad"], imp: ["imp"] } });
  });
  it("has only what there's nothing of here when that's asked for, and the states that miss it", () => {
    const LEAP = asset("toad", "leap", "animation", []);
    const missing = game([TOAD, LEAP, IMP], { states: [state("toad", "leaping", LEAP), state("toad", "sitting", TOAD)] });
    const { sections } = foundIn(missing, thingsOf(missing), NAMES, { query: "", collection: "", level: "all", only: [], status: "not published", by: "" });
    const objects = sections.flatMap((s) => s.objects);
    expect(objects.map((o) => [o.object.id, o.states.map((s) => s.short), o.assets.map((a) => a.name)])).toEqual([["toad", ["leaping"], ["leap"]]]);
  });
  it("has an object that there's nothing of yet", () => {
    const bare = game([TOAD]);
    const { sections } = foundIn(bare, thingsOf(bare), NAMES, { query: "", collection: "", level: "all", only: [], status: "", by: "" });
    expect(sections.flatMap((s) => s.objects.map((o) => o.object.id))).toEqual(["toad", "imp", "menu"]);
  });
});

describe("listing one collection", () => {
  const g = game([TOAD, CROAK, IMP, MENU], { scenes: [showing("croaking", CROAK), showing("meeting", TOAD, IMP), showing("shop", TOAD, MENU)] });
  const find = (ask: Partial<Ask>) => {
    const { drafts, sections } = foundIn(g, thingsOf(g), NAMES, { query: "", collection: "", level: "all", only: [], status: "", by: "", ...ask });
    return [
      drafts.map((a) => a.name),
      ...sections.map((s) => [s.name, ...s.scenes.map((one) => one.id), ...s.objects.map((o) => o.object.id), ...s.assets.map((a) => a.name)]),
    ];
  };
  it("has only its drafts, its objects, and the scenes that are about those", () => {
    expect(find({ collection: "swamp" })).toEqual([["croak"], ["Scenes", "croaking"], ["Objects", "toad"]]);
    expect(find({ collection: "mine" })).toEqual([["croak"], ["Scenes", "croaking", "meeting"], ["Objects", "toad", "imp"]]);
  });
  it("goes with the search, the levels and the types", () => {
    expect(find({ collection: "mine", query: "imp" })).toEqual([[], ["Scenes", "meeting"], ["Objects", "imp"]]);
    expect(find({ collection: "swamp", level: "asset" })).toEqual([["croak"], ["toad", "toad", "croak"]]);
    expect(find({ collection: "mine", only: ["ui"] })).toEqual([[]]);
  });
  it("is only under its own name when it's grouped, whatever else its objects are in", () => {
    expect(find({ collection: "swamp", by: "collection" })).toEqual([["croak"], ["The swamp", "croaking", "toad"]]);
  });
});

describe("looking for scenes", () => {
  const g = game([TOAD, IMP], { scenes: [scene("pond-fight", "Trouble at the pond", ["toad", "menu"]), scene("mine-start", "Into the dark", ["imp"])] });
  const ids = (query: string) => lookedFor(g, query, g.scenes).map((s) => s.id);
  it("finds them by ID, name, description, and who's in them", () => {
    expect(["pond-fight", "TROUBLE", "mud pond", "toad", "menu trouble"].map((q) => ids(q))).toEqual(Array(5).fill(["pond-fight"]));
    expect([ids(""), ids(" scene "), ids("castle")]).toEqual([ids(""), ids(""), []]);
  });
  it("finds states by their object too", () => {
    const states = [state("toad", "heavy-attack", TOAD), state("imp", "sitting", IMP)];
    expect(lookedFor(g, "toad attack", states).map((s) => s.ref)).toEqual(["object:toad#heavy-attack"]);
  });
});
