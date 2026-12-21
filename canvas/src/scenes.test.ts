/* What's done to a scene in the editor: what goes in its doc, and what's open and shown then. */
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Edit, Edited } from "./api.ts";
import { asset, game, IMP, scene, thingsOf, TOAD } from "./bog.ts";
import { isScene } from "./layout.ts";
import type { Game, Placed, Played, SceneDoc, StepPlayed, Track } from "./types.ts";

const api = vi.hoisted(() => ({ edit: vi.fn(), undo: vi.fn(), getGame: vi.fn(), place: vi.fn(), trying: vi.fn() }));
vi.mock("./api.ts", () => api);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
const { chooseAct, choosePlaced, editScene, openStep, toStart } = await import("./editor.ts");
const { addToStep, changeSteps, newScene, placeIn, removeAct, setAct, takeOut } = await import("./edits.ts");
const { canMove, drag, drop, nudge, pick, placeOf, settle, tryOut, undo, useScene } = await import("./scene.ts");
const { idOf, withStep } = await import("./scripting.ts");
const { set, useCanvas } = await import("./store.ts");

const SPLASH = asset("pond", "splash", "effect", ["published"], 32, 3);
const DOC: SceneDoc = {
  size: [320, 180],
  objects: [
    { shows: "object:toad#toad", at: [60, 170] },
    { shows: "object:imp#imp", at: [200, 170] },
  ],
  script: [{ toad: { to: [150, 170], ms: 900 } }, { imp: { play: "imp", ms: 500 }, add: { shows: "object:pond#splash", at: [10, 20], ms: 300 } }],
};
const PARTS: StepPlayed[] = [
  { at: 0, ends: 900, acts: [{ who: "toad", n: 0, at: 0, ms: 900, cues: {} }], adds: [] },
  { at: 900, ends: 1400, acts: [{ who: "imp", n: 0, at: 900, ms: 500, cues: {} }], adds: [{ at: 900, ms: 300 }] },
];
const placed = (key: string, at: [number, number]): Placed => ({
  ...{ key, object: key, shows: `${key}/${key}/sprite`, state: null, at, flip: false, wears: {}, sound: false },
});
const track = (more: Partial<Track>) =>
  ({ owner: null, object: "pond", asset: SPLASH.id, points: [[0, 0, 0]], w: 32, h: 32, at: 900, until: 1200, ...more }) as Track;
const bog = (doc: SceneDoc | null = DOC): Game => {
  const objects = (doc?.objects ?? []).map((o) => placed(idOf(o), o.at ?? [160, 180]));
  const still = objects.map((o) => track({ owner: o.key, object: o.object, asset: o.shows, at: 0, until: null, points: [[0, 40, 90]] }));
  const script = doc?.script && {
    length: 1400,
    steps: [0, 900],
    parts: PARTS.slice(0, doc.script.length),
    says: [],
    sounds: [],
    tracks: [track({ part: [1, 0] })],
  };
  const now: Played = { wrong: [], notes: [], size: [320, 180], objects, still, script };
  return game([TOAD, IMP, SPLASH], { scenes: [scene("pond", "Pond", ["toad"], { doc, newest: now, published: now })] });
};
const [now, playing] = [useCanvas.getState, useScene.getState];
let file = bog();
const then = (doc: SceneDoc) =>
  api.edit.mockImplementationOnce((): Promise<Edited> => {
    file = bog(doc);
    return Promise.resolve({ ok: true, said: "", undo: 7 });
  });
const said = () => (api.edit.mock.calls as [Edit][]).map(([what]) => ("says" in what ? what.says : {}));

beforeEach(() => {
  for (const one of Object.values(api)) one.mockReset();
  api.edit.mockResolvedValue({ ok: true, said: "", undo: 7 });
  api.undo.mockResolvedValue({ ok: true, said: "" });
  api.trying.mockResolvedValue(null);
  api.getGame.mockImplementation(() => Promise.resolve(file));
  file = bog();
  const things = thingsOf(file);
  set({ game: file, things, scenes: things.filter(isScene), entries: [], over: {}, past: [], editing: null, asking: null });
  useScene.setState({ tried: {} });
  editScene("scene:pond");
});

describe("what's picked", () => {
  it("is shown when it's there: at the end of its way, or just after it comes on", () => {
    chooseAct(0, { who: "toad", n: 0 });
    expect(playing()).toMatchObject({ step: 0, t: 900, picked: { key: "toad" } });
    chooseAct(1, { who: null, n: 0 });
    expect(playing()).toMatchObject({ step: 1, t: 960, picked: { key: null, asset: SPLASH.id } });
  });
  it("opens the step that added it, when it's clicked in the picture", () => {
    pick(file.scenes[0].newest.script!.tracks[0]);
    expect(playing()).toMatchObject({ step: 1, act: { who: null, n: 0 } });
  });
  it("is what it does in the step that's open, and else how it starts", () => {
    openStep(1);
    pick(track({ owner: "imp", object: "imp" }));
    expect(playing().act).toEqual({ who: "imp", n: 0 });
    pick(track({ owner: "toad", object: "toad" }));
    expect(playing()).toMatchObject({ step: 1, act: null, picked: { key: "toad" } });
  });
  it("can be moved at the start of the scene, once it's picked in the list", () => {
    openStep(1);
    choosePlaced(placed("toad", [60, 170]));
    expect(playing()).toMatchObject({ step: null, t: null });
    expect(canMove("scene:pond", "toad")).toBe(true);
  });
});

describe("what's moved in a step", () => {
  it("goes there, and not anywhere else at the start", async () => {
    chooseAct(0, { who: "toad", n: 0 });
    expect(placeOf("scene:pond", "toad")).toMatchObject({ field: "to", at: [150, 170] });
    drag("scene:pond", "toad", 5, -3);
    await drop();
    expect(said()).toEqual([{ script: [{ toad: { to: [155, 167], ms: 900 } }, DOC.script![1]] }]);
    expect(api.place).not.toHaveBeenCalled();
  });
  it("is one change for many steps with the arrow keys", async () => {
    chooseAct(1, { who: null, n: 0 });
    for (const shiftKey of [false, true, false]) nudge({ key: "ArrowRight", shiftKey });
    expect(playing().shift).toMatchObject({ x: 10, y: 0 });
    settle();
    await vi.waitFor(() => expect(playing().busy || playing().shift).toBeFalsy());
    expect(said()).toEqual([{ script: [DOC.script![0], { ...DOC.script![1], add: { shows: "object:pond#splash", at: [20, 20], ms: 300 } }] }]);
  });
  it("can't be moved while it's on its way", () => {
    openStep(0, 400);
    useScene.setState({ act: { who: "toad", n: 0 } });
    expect(canMove("scene:pond", "toad")).toBe(false);
  });
});

describe("what's changed", () => {
  it("is shown in the panel while it's written, and only what's different is", async () => {
    let written!: (said: Edited) => void;
    api.edit.mockReturnValue(new Promise<Edited>((done) => (written = done)));
    const saving = setAct("scene:pond", 1, { who: "imp", n: 0 }, { ms: 700 });
    await vi.waitFor(() => expect(playing().soon?.doc.script?.[1].imp).toEqual({ play: "imp", ms: 700 }));
    written({ ok: true, said: "", undo: 7 });
    await saving;
    expect(playing().soon).toBe(null);
    expect(Object.keys(said()[0])).toEqual(["script"]);
  });
  it("is picked once it's added", async () => {
    then({ ...DOC, script: [{ toad: [{ to: [150, 170], ms: 900 }, { flip: true }] }, DOC.script![1]] });
    await addToStep("scene:pond", 0, "toad", { flip: true });
    expect(playing()).toMatchObject({ step: 0, act: { who: "toad", n: 1 } });
    then({ ...DOC, objects: [...DOC.objects, { shows: "object:pond#splash" }] });
    await placeIn("scene:pond", { shows: "object:pond#splash" });
    expect(said()[1].objects).toHaveLength(3);
    expect(playing().step).toBe(null);
  });
  it("leaves nothing picked once it's taken out", async () => {
    chooseAct(1, { who: "imp", n: 0 });
    await removeAct("scene:pond", 1, { who: "imp", n: 0 });
    expect(playing()).toMatchObject({ step: 1, act: null, picked: null });
    await takeOut("scene:pond", "toad");
    expect(said()[1]).toMatchObject({ objects: [DOC.objects[1]], script: [{ wait: 900 }, DOC.script![1]] });
  });
  it("has no script anymore without steps", async () => {
    await changeSteps("scene:pond", (doc) => ({ ...doc, script: [] }), null);
    expect(said()).toEqual([{ script: null }]);
  });
  it("opens a new step, and Undo has the last one back", async () => {
    then({ ...DOC, script: [...DOC.script!, { wait: 500 }] });
    await changeSteps("scene:pond", (doc) => withStep(doc, 2), 2);
    expect(playing().step).toBe(2);
    undo();
    await vi.waitFor(() => expect(api.undo).toHaveBeenCalledWith(7));
  });
  it("isn't written at all when something in the file is wrong", async () => {
    set({ game: bog(null) });
    expect(await setAct("scene:pond", 1, { who: "imp", n: 0 }, { ms: 700 })).toBe(undefined);
    expect(api.edit).not.toHaveBeenCalled();
  });
});

it("a new scene has an ID that's free", async () => {
  const { ref } = await newScene("Pond", { description: "Mud.", size: [320, 180], objects: [] });
  expect(ref).toBe("scene:pond-2");
  expect(said()).toEqual([{ name: "Pond", description: "Mud.", size: [320, 180], objects: [] }]);
});

it("what was only tried on the canvas is gone in the editor", async () => {
  toStart();
  await tryOut("scene:pond", "toad", { flip: true });
  editScene("scene:pond");
  expect(now().over["scene:pond"] ?? {}).toEqual({});
});
