import { describe, expect, it } from "vitest";
import { asset, CROAK, game, IMP, MENU, scene, showing, state, thingsOf, TOAD } from "./bog.ts";
import { foundIn, lined, lookedFor, sections, waysToGroup, type Ask } from "./tree.ts";

const NAMES = { sprite: "Sprites", animation: "Animations", effect: "Effects", backdrop: "Backdrops", ui: "UI", sfx: "SFX", music: "Music", voice: "Voice" };
const POND = asset("menu", "pond", "backdrop", ["published"], 200);

describe("grouping", () => {
  const g = game([TOAD, CROAK, IMP, POND], { scenes: [showing("croaking", POND, CROAK), showing("meeting", TOAD, IMP)] });
  const names = (by: string) => sections(g, by).map((s) => [s.name, s.scenes.map((one) => one.id), s.objects.map((o) => o.id)]);

  it("offers each kind of group there is, in the user's own words", () => {
    expect(waysToGroup(g).map((w) => w.name)).toEqual(["Level", "Role"]);
  });
  it("has only the scenes and the objects without any", () => {
    expect(names("")).toEqual([
      ["Scenes", ["croaking", "meeting"], []],
      ["Objects", [], ["toad", "imp", "menu"]],
    ]);
  });
  it("puts an object in two levels under both, and one in none last", () => {
    expect(names("kind:level")).toEqual([
      ["The swamp", ["croaking"], ["toad"]],
      ["The mine", ["croaking", "meeting"], ["toad", "imp"]],
      ["No level", [], ["menu"]],
    ]);
  });
  it("puts a scene in a group only when all it's about is in there", () => {
    expect(names("kind:role")[0]).toEqual(["Scenes", ["meeting"], []]);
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
    const { drafts, sections } = foundIn(g, thingsOf(g), NAMES, { query: "", only: [], show: "all", by: "", ...ask });
    const objects = sections.flatMap((s) => s.objects);
    return {
      drafts: drafts.map((a) => a.name),
      scenes: sections.flatMap((s) => s.scenes.map((one) => one.id)),
      objects: Object.fromEntries(objects.map((o) => [o.object.id, [...o.states.map((s) => s.short), ...o.assets.map((a) => a.name)]])),
      open: objects.filter((o) => o.opens).map((o) => o.object.id),
    };
  };
  it("is all there is, with the objects folded and the drafts once more by themselves", () => {
    expect(find({})).toEqual({
      drafts: ["croak", "button"],
      scenes: ["pond"],
      objects: { toad: ["croaking", "toad", "croak"], imp: ["imp"], menu: ["button"] },
      open: [],
    });
  });
  it("keeps an object folded that's looked for itself, and opens one that something in it is found of", () => {
    expect(find({ query: "toad" })).toMatchObject({ objects: { toad: ["croaking", "toad", "croak"] }, open: [] });
    expect(find({ query: "toad croak" })).toMatchObject({ objects: { toad: ["croaking", "croak"] }, open: ["toad"] });
  });
  it("has only assets when it's narrowed down to a type", () => {
    expect(find({ only: ["animation"] })).toEqual({ drafts: ["croak"], scenes: [], objects: { toad: ["croak"] }, open: ["toad"] });
  });
  it("has no drafts apart when only those are shown, or none", () => {
    expect(find({ show: "drafts" })).toMatchObject({ drafts: [], objects: { toad: ["croaking", "croak"], menu: ["button"] } });
    expect(find({ show: "published" })).toMatchObject({ drafts: [], objects: { toad: ["croaking", "toad", "croak"], imp: ["imp"] } });
  });
  it("has an object that there's nothing of yet", () => {
    const bare = game([TOAD]);
    const { sections } = foundIn(bare, thingsOf(bare), NAMES, { query: "", only: [], show: "all", by: "" });
    expect(sections.flatMap((s) => s.objects.map((o) => o.object.id))).toEqual(["toad", "imp", "menu"]);
  });
});

describe("looking for scenes", () => {
  const g = game([TOAD, IMP], { scenes: [scene("pond-fight", "Trouble at the pond", ["toad", "menu"]), scene("mine-start", "Into the dark", ["imp"])] });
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
