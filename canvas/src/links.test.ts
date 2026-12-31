import { beforeEach, describe, expect, it, vi } from "vitest";
import { CROAK, game, MENU, showing, state, thingsOf, TOAD } from "./bog.ts";
import { empty, isScene } from "./layout.ts";
import type { Game } from "./types.ts";

const api = vi.hoisted(() => ({ getGame: vi.fn() }));
vi.mock("./api.ts", () => api);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("matchMedia", () => ({ matches: true }));
const { close, editObject, goOrEdit } = await import("./editor.ts");
const { follow, goalOf } = await import("./links.ts");
const { set, useCanvas } = await import("./store.ts");
const now = useCanvas.getState;

const CROAKING = state("toad", "croaking", CROAK);
const bog = (...more: Parameters<typeof game>[0]): Game => game([TOAD, CROAK, MENU, ...more], { states: [CROAKING], scenes: [showing("pond", TOAD)] });
const things = thingsOf(bog());
const [PUBLISHED, DRAFT] = CROAK.items.map((i) => i.id);

beforeEach(() => {
  api.getGame.mockReset().mockResolvedValue(bog());
  set({ game: bog(), things, scenes: things.filter(isScene), layout: empty(), selected: [], editing: null, asking: null, missing: "", past: [] });
});

describe("what a link is to", () => {
  it("is an asset with all its versions, or one of them", () => {
    expect(goalOf(things, "toad/croak")).toEqual({ versions: [PUBLISHED, DRAFT] });
    expect(goalOf(things, "toad/croak@croak")).toEqual({ versions: [DRAFT] });
    expect(goalOf(things, "menu/button@b-s2")).toEqual({ versions: ["menu/button/ui@b-s2.png"] });
  });
  it("is the asset when that version is gone, as after publishing", () => {
    expect(goalOf(things, "menu/button@b-s9")).toEqual({ versions: MENU.items.map((i) => i.id) });
  });
  it("is an object, a state or a scene, by the names that commands take", () => {
    expect(goalOf(things, "toad")).toEqual({ object: "object:toad" });
    expect(goalOf(things, "toad/croaking")).toEqual({ play: CROAKING.ref });
    expect(goalOf(things, CROAKING.ref)).toEqual({ play: CROAKING.ref });
    expect(goalOf(things, "scene:pond")).toEqual({ play: "scene:pond" });
  });
  it("is nothing when there's no such thing", () => {
    for (const to of ["imp/croak", "newt", "scene:bog", "toad/", "%"]) expect(goalOf(things, to)).toBeNull();
  });
});

// docqet:verifies capability:show-work-on-board
describe("putting it on the board", () => {
  it("puts it on the canvas, and selects the draft", () => {
    follow(["toad/croak"]);
    expect([Object.keys(now().layout.pos), now().selected]).toEqual([[PUBLISHED, DRAFT], [DRAFT]]);
  });
  it("puts several on together, each by itself, and says which of them there's nothing of", () => {
    follow(["toad/croak", "scene:pond", "newt"]);
    expect([Object.keys(now().layout.pos), now().layout.opened, now().selected, now().missing]).toEqual([
      [PUBLISHED, DRAFT, "scene:pond"],
      {},
      [PUBLISHED, DRAFT, "scene:pond"],
      "newt",
    ]);
  });
  it("opens an object to what it has", () => {
    follow(["toad"]);
    expect(Object.keys(now().layout.opened)).toEqual(["object:toad"]);
  });
  it("leaves the editor, which would be over it", () => {
    editObject("toad");
    follow(["scene:pond"]);
    expect([now().editing, now().selected]).toEqual([null, ["scene:pond"]]);
  });
});

describe("a click in the sidebar", () => {
  it("opens it in the editor while that's open, an asset in its object's, and else goes to it on the canvas", () => {
    editObject("toad");
    goOrEdit(["scene:pond"]);
    expect(now().editing).toMatchObject({ scene: "scene:pond", object: null });
    goOrEdit([PUBLISHED, DRAFT]);
    expect(now().editing).toMatchObject({ object: "toad", shows: DRAFT });
    close();
    goOrEdit(["scene:pond"]);
    expect([now().editing, Object.keys(now().layout.pos)]).toEqual([null, ["scene:pond"]]);
  });
});
