import { beforeEach, expect, it, vi } from "vitest";
import { CROAK, game, showing, sound, thingsOf, TOAD } from "./bog.ts";
import { isEntry, isScene } from "./layout.ts";

const sounds = vi.hoisted(() => ({ ready: vi.fn(), hush: vi.fn(), soundFrom: vi.fn(), balanced: vi.fn() }));
vi.mock("./sounds.ts", () => sounds);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("requestAnimationFrame", () => 0);
vi.stubGlobal("cancelAnimationFrame", () => {});
vi.stubGlobal("matchMedia", () => ({ matches: false }));
const { have, pause, play, playAt, scrub, seek, useScene } = await import("./scene.ts");
const { show } = await import("./editor.ts");
const { set } = await import("./store.ts");

let come = () => {};
const is = () => {
  const { starting, playing } = useScene.getState();
  return starting ? "starting" : playing ? "playing" : "still";
};

beforeEach(() => {
  sounds.ready.mockReset().mockImplementation(() => new Promise<void>((done) => (come = done)));
  const pond = showing("pond", TOAD);
  pond.newest.script = { length: 1000, steps: [], says: [], sounds: [], tracks: [] };
  const things = thingsOf(game([TOAD], { scenes: [pond] }));
  set({ things, scenes: things.filter(isScene) });
  have("scene:pond", null);
});

it("only plays once its sounds are there, and says so until then", async () => {
  const played = play();
  expect(is()).toBe("starting");
  void play(); // asking again changes nothing
  expect(sounds.ready).toHaveBeenCalledTimes(1);
  come();
  await played;
  expect(is()).toBe("playing");
});

it("stays still when it was stopped before they came", async () => {
  for (const stops of [pause, () => scrub(300)]) {
    const played = play();
    stops();
    come();
    await played;
    expect(is()).toBe("still");
  }
});

it("goes on from another moment when it's playing, with its sounds, and else only shows it", async () => {
  sounds.ready.mockResolvedValue(undefined);
  seek(300);
  expect([is(), useScene.getState().t]).toEqual(["still", 300]);
  await play();
  sounds.soundFrom.mockClear();
  seek(700);
  expect([is(), useScene.getState().t]).toEqual(["playing", 700]);
  expect(sounds.soundFrom.mock.calls[0][1]).toBe(700);
  seek(5000);
  expect(useScene.getState().t).toBe(999);
});

it("begins where it was put while its sounds were on their way", async () => {
  const played = play();
  seek(600);
  come();
  await played;
  expect([is(), useScene.getState().t]).toEqual(["playing", 600]);
});

it("plays from a moment, and stops for a sound that's heard by itself", async () => {
  sounds.ready.mockResolvedValue(undefined);
  playAt(400);
  await vi.waitFor(() => expect(is()).toBe("playing"));
  expect(useScene.getState().t).toBe(400);
  set({ playing: "toad/croak/sfx@published" });
  expect(is()).toBe("still");
  set({ playing: null });
});

it("plays what moves once it's opened in the editor, over and over, and leaves a picture and a sound still", async () => {
  sounds.ready.mockResolvedValue(undefined);
  const entries = thingsOf(game([TOAD, CROAK, sound("toad", "ribbit")])).filter(isEntry);
  set({ entries });
  const opened = entries.map((e) => {
    show(e.id);
    return [e.asset.name, is()];
  });
  expect(Object.fromEntries(opened)).toEqual({ toad: "still", croak: "starting", ribbit: "still" });
  show(entries.find((e) => e.asset === CROAK)!.id);
  await vi.waitFor(() => expect(is()).toBe("playing"));
  expect(useScene.getState().again).toBe(true);
});
