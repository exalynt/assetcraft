import { beforeEach, describe, expect, it, vi } from "vitest";
import { game, IMP, showing, state, thingsOf, TOAD } from "./bog.ts";
import { isScene } from "./layout.ts";
import type { Said } from "./api.ts";
import type { Game } from "./types.ts";

const api = vi.hoisted(() => ({ place: vi.fn(), tune: vi.fn(), getGame: vi.fn(), trying: vi.fn(), tryingState: vi.fn() }));
vi.mock("./api.ts", () => api);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
const { canMove, drag, drop, nudge, tryOut, undo, useScene } = await import("./scene.ts");
const { set, useCanvas } = await import("./store.ts");

/* The toad stands here in the pond's file. */
const pond = (x: number): Game => {
  const scene = showing("pond", TOAD, IMP);
  scene.newest.objects![0].at = [x, 0];
  return game([TOAD, IMP], { scenes: [scene], states: [state("toad", "sitting", TOAD, IMP)] });
};
const POND = "scene:pond";
const now = useCanvas.getState;
const done = () => vi.runAllTimersAsync();

beforeEach(() => {
  vi.useFakeTimers({ now: Date.now() + 10_000 });
  let file = 0;
  api.place.mockReset().mockImplementation((_: string, at: Record<string, [number, number]>): Promise<Said> => {
    file = at.toad[0];
    return Promise.resolve({ ok: true, said: "" });
  });
  api.tune.mockReset().mockResolvedValue({ ok: true, said: "" });
  api.getGame.mockImplementation(() => Promise.resolve(pond(file)));
  const things = thingsOf(pond(0));
  set({ game: pond(0), things, scenes: things.filter(isScene), over: {}, past: [], editing: null });
});

describe("a change to a scene or a state", () => {
  it("is written once it's let go of, and Undo writes what was there", async () => {
    void tryOut(POND, "toad", { at: [40, 0] });
    expect(now().over).toEqual({ [POND]: { toad: { at: [40, 0] } } });
    await done();
    expect(now().over).toEqual({});
    undo();
    await done();
    expect(api.place.mock.calls).toEqual([
      [POND, { toad: [40, 0] }],
      [POND, { toad: [0, 0] }],
    ]);
    expect(now().past).toEqual([]);
  });
  it("is one write and one Undo when it's many small steps", async () => {
    for (const x of [1, 2, 3]) void tryOut(POND, "toad", { at: [x, 0] }, true);
    await done();
    undo();
    await done();
    expect(api.place.mock.calls.map(([, at]) => at)).toEqual([{ toad: [3, 0] }, { toad: [0, 0] }]);
  });
  it("is never written when it's only another look", async () => {
    void tryOut(POND, "toad", { flip: true });
    await done();
    expect(api.place).not.toHaveBeenCalled();
    expect(now().over).toEqual({ [POND]: { toad: { flip: true } } });
    undo();
    expect(now().over).toEqual({});
  });
  it("is put back, with nothing to undo, when it can't be written", async () => {
    api.place.mockResolvedValue({ ok: false, said: "It's far outside of any scene." });
    void tryOut(POND, "toad", { at: [9999, 0] });
    await done();
    expect([now().over, now().past]).toEqual([{}, []]);
  });
  it("is taken out of a state's file again when that had no such setting", async () => {
    const id = "object:toad#sitting";
    void tryOut(id, "imp", { volume: 0.5 });
    await done();
    undo();
    await done();
    expect(api.tune.mock.calls).toEqual([
      [id, { imp: { volume: 0.5 } }],
      [id, { imp: { volume: null } }],
    ]);
  });
  it("is the only thing Undo takes back in the editor, and only of what's open there", async () => {
    void tryOut(POND, "toad", { at: [40, 0] });
    set({ editing: { scene: null, object: "toad", shows: null, from: null } });
    undo();
    await done();
    expect(api.place).toHaveBeenCalledTimes(1);
    set({ editing: { scene: POND, object: null, shows: null, from: null } });
    undo();
    await done();
    expect(api.place).toHaveBeenLastCalledWith(POND, { toad: [0, 0] });
  });
});

describe("moving a state's piece", () => {
  const SITTING = "object:toad#sitting";
  const piece = { shows: "", asset: "imp/imp/sprite", sound: false, comes: 0, ms: null };
  const has = (more: object) => {
    const pieces = [{ ...piece, key: "toad" }, { ...piece, key: "imp", ...more }]; // prettier-ignore
    const picked = { key: "toad", object: "toad", asset: piece.asset, piece: "imp" };
    useScene.setState({ id: SITTING, picked, tried: { [SITTING]: { wrong: [], notes: [], pieces } } });
  };
  const right = (shiftKey = false) => nudge({ key: "ArrowRight", shiftKey });

  it("goes by its place, and for one that follows a spot, by how far it is from that", async () => {
    has({ place: [10, 5] });
    expect(right()).toBe(true);
    await done();
    has({ place: [10, 5], follows: "mouth", offset: [4, -2] });
    expect(right(true)).toBe(true);
    await done();
    expect(api.tune.mock.calls).toEqual([
      [SITTING, { imp: { at: [11, 5] } }],
      [SITTING, { imp: { offset: [12, -2] } }],
    ]);
  });
  it("is one change when it's dragged, and Undo has it on its spot again", async () => {
    has({ place: [10, 5], follows: "mouth" });
    for (const x of [1, 2, 3]) drag(SITTING, "imp", x, -1);
    void drop();
    await done();
    expect(useScene.getState().shift).toBeNull();
    undo();
    await done();
    expect(api.tune.mock.calls.map(([, what]) => what)).toEqual([{ imp: { offset: [3, -1] } }, { imp: { offset: null } }]);
  });
  it("can't be done to a sound, or to what leads it", () => {
    has({ sound: true });
    expect([canMove(SITTING, "imp"), canMove(SITTING, "toad"), right()]).toEqual([false, false, false]);
  });
});
