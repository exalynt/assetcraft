import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Edit } from "./api.ts";
import { game, sound, thingsOf } from "./bog.ts";
import type { Game } from "./types.ts";

const api = vi.hoisted(() => ({ edit: vi.fn(), undo: vi.fn(), getGame: vi.fn() }));
vi.mock("./api.ts", () => api);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
const { setLoud, settleLoud } = await import("./balance.ts");
const { undo } = await import("./scene.ts");
const { loudOf, nextUndo, set, useCanvas } = await import("./store.ts");

const bog = (croak: number, splash: number): Game => game([sound("toad", "croak", "sfx", croak), sound("imp", "splash", "sfx", splash)]);
const [CROAK, SPLASH] = ["toad/croak/sfx", "imp/splash/sfx"];
const open = (game: Game) => set({ game, things: thingsOf(game), loud: {}, past: [], editing: { scene: null, object: "toad", shows: null, from: null } });
const asked = () => (api.edit.mock.calls as [Edit][]).map(([what]) => what);

beforeEach(() => {
  for (const one of Object.values(api)) one.mockReset();
  api.edit.mockResolvedValue({ ok: true, said: "", undo: 3 });
  api.undo.mockResolvedValue({ ok: true, said: "" });
  open(bog(1, 0.5));
});

describe("what's moved in the sound balance", () => {
  it("is heard at once, and written as one change once it's let go of", async () => {
    setLoud({ [CROAK]: 0.9, [SPLASH]: 0.45 }, "object:toad", false);
    setLoud({ [CROAK]: 0.6, [SPLASH]: 0.3 }, "object:toad", false);
    expect([loudOf(CROAK), asked()]).toEqual([0.6, []]);
    api.getGame.mockResolvedValue(bog(0.6, 0.3));
    await settleLoud();
    expect(asked()).toEqual([{ do: "balance", volumes: { "toad/croak": 0.6, "imp/splash": 0.3 } }]);
    expect(useCanvas.getState().loud).toEqual({});
    expect(loudOf(SPLASH)).toBe(0.3);
    expect(nextUndo(useCanvas.getState())).toBe(0); // also of the sound that's another object's
  });
  it("is written after the last step with the keys", async () => {
    vi.useFakeTimers();
    api.getGame.mockResolvedValue(bog(0.98, 0.5));
    setLoud({ [CROAK]: 0.99 }, "object:toad", true);
    await vi.advanceTimersByTimeAsync(300);
    setLoud({ [CROAK]: 0.98 }, "object:toad", true);
    await vi.advanceTimersByTimeAsync(700);
    expect(asked()).toEqual([{ do: "balance", volumes: { "toad/croak": 0.98 } }]);
    vi.useRealTimers();
  });
  it("is only put back by Undo while it isn't written", async () => {
    setLoud({ [CROAK]: 0.2 }, "object:toad", false);
    undo();
    await settleLoud();
    expect([loudOf(CROAK), asked(), api.undo.mock.calls]).toEqual([1, [], []]);
  });
  it("is as it was when it's back where it started, or can't be written", async () => {
    setLoud({ [CROAK]: 1 }, "object:toad", false);
    await settleLoud();
    expect(asked()).toEqual([]);
    api.edit.mockResolvedValue({ ok: false, said: "There's no sound called toad/croak." });
    setLoud({ [CROAK]: 0.2 }, "object:toad", false);
    await settleLoud();
    expect(loudOf(CROAK)).toBe(1);
  });
});
