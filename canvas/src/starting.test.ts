import { beforeEach, expect, it, vi } from "vitest";
import { game, showing, thingsOf, TOAD } from "./bog.ts";
import { isScene } from "./layout.ts";

const sounds = vi.hoisted(() => ({ ready: vi.fn(), hush: vi.fn(), soundFrom: vi.fn() }));
vi.mock("./sounds.ts", () => sounds);
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("requestAnimationFrame", () => 0);
vi.stubGlobal("cancelAnimationFrame", () => {});
const { have, pause, play, scrub, useScene } = await import("./scene.ts");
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
