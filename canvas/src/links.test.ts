import { beforeEach, describe, expect, it, vi } from "vitest";
import { asset, CROAK, game, MENU, showing, state, thingsOf, TOAD } from "./bog.ts";
import { empty, isScene } from "./layout.ts";
import type { Game } from "./types.ts";

const api = vi.hoisted(() => ({ getGame: vi.fn() }));
vi.mock("./api.ts", () => api);
const address = { hash: "", pathname: "/" };
const heard: Record<string, () => void> = {};
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("location", address);
vi.stubGlobal("history", { replaceState: () => (address.hash = "") });
vi.stubGlobal("addEventListener", (what: string, how: () => void) => (heard[what] = how));
vi.stubGlobal("removeEventListener", () => {});
vi.stubGlobal("matchMedia", () => ({ matches: true }));
const { editObject } = await import("./editor.ts");
const { followLinks, goalOf } = await import("./links.ts");
const { set, useCanvas } = await import("./store.ts");
const now = useCanvas.getState;

const CROAKING = state("toad", "croaking", CROAK);
const bog = (...more: Parameters<typeof game>[0]): Game => game([TOAD, CROAK, MENU, ...more], { states: [CROAKING], scenes: [showing("pond", TOAD)] });
const things = thingsOf(bog());
const [PUBLISHED, DRAFT] = CROAK.items.map((i) => i.id);

/* Open the page at this link, or have it come while the page is open. */
const opened = (to: string) => {
  address.hash = `#${to}`;
  return followLinks();
};
const comes = async (to: string) => {
  address.hash = `#${to}`;
  heard.hashchange();
  await vi.waitFor(() => expect(address.hash).toBe(""));
  await new Promise((done) => setTimeout(done));
};

beforeEach(() => {
  address.hash = "";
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
  it("is the review of any of those, but not of an asset", () => {
    const to = ["review", "review:toad", "review:toad/croaking", "review:scene:pond"].map((one) => goalOf(things, one));
    expect(to).toEqual([null, "object:toad", CROAKING.ref, "scene:pond"].map((review) => ({ review })));
    expect(goalOf(things, "review:toad/croak")).toBeNull();
  });
  it("is nothing when there's no such thing", () => {
    for (const to of ["imp/croak", "newt", "scene:bog", "toad/", "%"]) expect(goalOf(things, to)).toBeNull();
  });
});

describe("following one", () => {
  it("puts it on the canvas, selects the draft and leaves the address as it was", () => {
    expect(opened("toad/croak").linked).toBe(true);
    expect([Object.keys(now().layout.pos), now().selected, address.hash]).toEqual([[PUBLISHED, DRAFT], [DRAFT], ""]);
  });
  it("puts several on together, each by itself, and says which of them there's nothing of", () => {
    expect(opened("toad/croak,scene:pond,newt").linked).toBe(true);
    expect([Object.keys(now().layout.pos), now().layout.opened, now().selected, now().missing]).toEqual([
      [PUBLISHED, DRAFT, "scene:pond"],
      {},
      [PUBLISHED, DRAFT, "scene:pond"],
      "newt",
    ]);
  });
  it("opens an object to what it has", () => {
    opened("toad");
    expect(Object.keys(now().layout.opened)).toEqual(["object:toad"]);
  });
  it("opens a review, and the view stays where it was", () => {
    expect(opened("review:toad").linked).toBe(false);
    expect(now().asking).toEqual({ what: "review", of: "object:toad" });
  });
  it("leaves the editor, which would be over it", async () => {
    followLinks();
    editObject("toad");
    await comes("scene:pond");
    expect([now().editing, now().selected]).toEqual([null, ["scene:pond"]]);
  });
  it("finds what was only just made", async () => {
    followLinks();
    api.getGame.mockResolvedValue({ ...bog(asset("toad", "hop", "animation", ["hop-sheet.webp"], 64, 4)), stamp: "2" });
    await comes("toad/hop");
    expect([now().selected, now().missing]).toEqual([["toad/hop/animation@hop-sheet.webp"], ""]);
  });
  it("says so when there's no such thing, until something else is done", () => {
    expect(opened("toad/hop").linked).toBe(false);
    expect(now().missing).toBe("toad/hop");
    set({ selected: ["scene:pond"] });
    expect(now().missing).toBe("");
  });
  it("waits for nobody's answer: what's asked stays there", () => {
    followLinks();
    set({ asking: { what: "review", of: null } });
    address.hash = "#toad";
    heard.hashchange();
    expect([now().asking, now().selected]).toEqual([{ what: "review", of: null }, []]);
  });
});
