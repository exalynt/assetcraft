import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Edit, Edited } from "./api.ts";
import { asset, CROAK, game, showing, state, thingsOf, TOAD } from "./bog.ts";
import { isEntry, isScene } from "./layout.ts";
import type { Entry, Game, Piece, State } from "./types.ts";

const api = vi.hoisted(() => ({ edit: vi.fn(), undo: vi.fn(), getGame: vi.fn(), wouldDeleteWhole: vi.fn(), tune: vi.fn(), tryingState: vi.fn() }));
vi.mock("./api.ts", () => api);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
const { editObject } = await import("./editor.ts");
const { addPiece, deleteIt, deleteState, duplicate, moveState, newObject, removePiece, renameState, renameVersion, sayCues } = await import("./edits.ts");
const { tryOut, undo, useScene } = await import("./scene.ts");
const { nextUndo, set, useCanvas } = await import("./store.ts");

const SPLASH = asset("imp", "splash", "effect", ["published"], 32, 3);
const played = (s: State): State => {
  const pieces = s.pieces.map((p, n): Piece => ({ key: p.shows.split("#")[1], shows: p.shows, asset: "", sound: false, comes: n * 100, ms: 100 }));
  return { ...s, newest: { ...s.newest, pieces } };
};
const bog = (...states: State[]): Game => game([TOAD, CROAK, SPLASH], { states: states.map(played) });
const [SITTING, CROAKING] = [state("toad", "sitting", TOAD), state("toad", "croaking", CROAK, SPLASH)];
const [now, scene] = [useCanvas.getState, useScene.getState];

let file = bog();
/* What assetcraft has in the docs from now on, once the next change is made. */
const then = (next: Game) =>
  api.edit.mockImplementationOnce((): Promise<Edited> => {
    file = next;
    return Promise.resolve({ ok: true, said: "", undo: 7 });
  });
const asked = () => (api.edit.mock.calls as [Edit][]).map(([what]) => what);

beforeEach(() => {
  for (const one of Object.values(api)) one.mockReset();
  api.undo.mockResolvedValue({ ok: true, said: "" });
  api.tune.mockResolvedValue({ ok: true, said: "" });
  api.getGame.mockImplementation(() => Promise.resolve(file));
  file = bog(SITTING, CROAKING);
  const things = thingsOf(file);
  set({ game: file, things, scenes: things.filter(isScene), over: {}, past: [], editing: null, asking: null });
  useScene.setState({ tried: {} });
  editObject("toad", CROAKING.ref);
});

describe("what's added to a state", () => {
  it("is written with the others, and is picked then", async () => {
    then(bog(SITTING, state("toad", "croaking", CROAK, SPLASH, TOAD)));
    await addPiece(CROAKING.ref, TOAD, 300);
    const pieces = [...CROAKING.pieces, { shows: "object:toad#toad", after: 300 }];
    expect(asked()).toEqual([{ do: "change", what: CROAKING.ref, says: { pieces } }]);
    expect(scene().picked?.piece).toBe("toad");
    expect(scene().busy).toBe(false);
  });
  it("comes after what's still to be written, so that nothing of it is lost", async () => {
    const order: string[] = [];
    api.tune.mockImplementation(() => Promise.resolve({ ok: !!order.push("tune"), said: "" }));
    api.edit.mockImplementation(() => Promise.resolve({ ok: !!order.push("edit"), said: "" }));
    void tryOut(CROAKING.ref, "splash", { volume: 0.5 }, true);
    await addPiece(CROAKING.ref, TOAD);
    expect(order).toEqual(["tune", "edit"]);
  });
  it("isn't there when assetcraft refuses it, which it says", async () => {
    api.edit.mockResolvedValue({ ok: false, said: "That breaks the pond." });
    await addPiece(CROAKING.ref, TOAD);
    expect(scene().wrong).toBe("That breaks the pond.");
    expect(now().past).toEqual([]);
  });
});

it("a piece that's taken out is back with Undo", async () => {
  then(bog(SITTING, state("toad", "croaking", CROAK)));
  await removePiece(CROAKING.ref, "splash");
  expect(asked()).toEqual([{ do: "change", what: CROAKING.ref, says: { pieces: [CROAKING.pieces[0]] } }]);
  undo();
  await vi.waitFor(() => expect(api.undo).toHaveBeenCalledWith(7));
  expect(nextUndo(now())).toBe(-1);
});

describe("a state", () => {
  it("stays open when it gets another name, also when that's undone", async () => {
    then(bog(SITTING, state("toad", "singing", CROAK, SPLASH)));
    await renameState(CROAKING, "Singing");
    expect(asked()).toEqual([{ do: "rename", what: CROAKING.ref, to: "object:toad#singing" }]);
    expect([now().editing?.shows, scene().id]).toEqual(["object:toad#singing", "object:toad#singing"]);
    file = bog(SITTING, CROAKING);
    undo();
    await vi.waitFor(() => expect(scene().id).toBe(CROAKING.ref));
    expect(now().editing?.shows).toBe(CROAKING.ref);
  });
  it("is moved to where another one is", async () => {
    then(bog(CROAKING, SITTING));
    await moveState(CROAKING, SITTING);
    expect(asked()).toEqual([{ do: "change", what: CROAKING.ref, says: {}, at: 1 }]);
  });
  it("has its copy right after it, under a name that's free", async () => {
    then(bog(SITTING, state("toad", "sitting-2", TOAD), CROAKING));
    await duplicate(SITTING);
    expect(asked()).toEqual([{ do: "new", what: "object:toad#sitting-2", says: { description: SITTING.description, pieces: SITTING.pieces }, at: 2 }]);
    expect(now().editing?.shows).toBe("object:toad#sitting-2");
  });
  it("isn't deleted while a scene shows it, and it says which", async () => {
    const scenes = [{ scene: "scene:pond", name: "The pond", start: false, steps: [2] }];
    api.wouldDeleteWhole.mockResolvedValue({ ok: true, scenes, uses: [], goes: [] });
    await deleteState(CROAKING);
    expect(api.edit).not.toHaveBeenCalled();
    expect(now().asking).toEqual({ what: "used", state: CROAKING, scenes });
  });
});

describe("a version of an asset", () => {
  it("is called something else, which Undo takes back", async () => {
    const draft = now().things.find((e) => isEntry(e) && e.item.draft) as Entry;
    then(file);
    await renameVersion(draft, "big ears");
    expect(asked()).toEqual([{ do: "label", asset: draft.asset.id, item: draft.item.id, to: "big ears" }]);
    undo();
    await vi.waitFor(() => expect(api.undo).toHaveBeenCalledWith(7));
  });
});

describe("what's deleted on the canvas", () => {
  const thing = (id: string) => now().things.find((one) => one.id === id)!;
  beforeEach(() => set({ editing: null }));
  it("is back where it was with Undo", async () => {
    const pos = { [CROAKING.ref]: { x: 40, y: 80 }, [SITTING.ref]: { x: 40, y: 900 } };
    set({ layout: { ...now().layout, pos, opened: { [CROAKING.ref]: { moved: {} } } } });
    const before = now().layout;
    api.wouldDeleteWhole.mockResolvedValue({ ok: true, scenes: [], uses: [], goes: [] });
    then(bog(SITTING));
    deleteIt(thing(CROAKING.ref));
    await vi.waitFor(() => expect(now().past).toHaveLength(1));
    expect(Object.keys(now().layout.pos)).toEqual([SITTING.ref]);
    file = bog(SITTING, CROAKING);
    undo();
    await vi.waitFor(() => expect(now().layout.pos).toEqual(before.pos));
    expect(now().layout.opened).toEqual(before.opened);
  });
  it("is asked about first when it has files", () => {
    deleteIt(thing("object:toad"));
    expect(now().asking).toMatchObject({ what: "delete-object", object: { id: "toad" } });
    const draft = now().entries.find((e) => e.asset === CROAK && e.item.draft)!;
    deleteIt(draft);
    expect(now().asking).toEqual({ what: "delete", asset: CROAK, item: draft.item });
    deleteIt(thingsOf(game([TOAD], { scenes: [showing("pond", TOAD)] })).find(isScene)!);
    expect(now().asking).toMatchObject({ what: "delete-scene", scene: { ref: "scene:pond" } });
    expect(api.edit).not.toHaveBeenCalled();
  });
});

it("a new object gets an ID from its name that's free", async () => {
  then(file);
  await newObject(" Imp! ", "Another one.", ["collection:swamp"]);
  expect(asked()).toEqual([{ do: "new", what: "object:imp-2", says: { name: "Imp!", description: "Another one.", collections: ["collection:swamp"] } }]);
});

it("an asset without cues left says nothing of them, and one that no doc has is put in there", async () => {
  api.edit.mockResolvedValue({ ok: true, said: "" });
  await sayCues("toad", CROAK.id, () => ({}));
  file = { ...file, assets: [{ ...CROAK, listed: false }] };
  set({ game: file });
  await sayCues("toad", CROAK.id, () => ({ hit: 3 }));
  expect(asked()).toEqual([
    { do: "change", what: "object:toad#croak", says: { cues: null } },
    { do: "new", what: "object:toad#croak", says: { type: "animation", description: "croak", cues: { hit: 3 } } },
  ]);
});
