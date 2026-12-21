/* Hearing a sound by itself, and going to another moment of it. */
import { beforeEach, expect, it, vi } from "vitest";
import { game, sound, thingsOf } from "./bog.ts";
import { isEntry } from "./layout.ts";

class Heard {
  static all: Heard[] = [];
  src = "";
  volume = 1;
  currentTime = 0;
  paused = true;
  onended = () => {};
  constructor() {
    Heard.all.push(this);
  }
  play = async () => void (this.paused = false);
  pause = () => void (this.paused = true);
}
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("Audio", Heard);
const fetched = vi.fn();
vi.stubGlobal("fetch", fetched);
const { play, playFrom, quiet, set, skip, useCanvas } = await import("./store.ts");

const long = (name: string, seconds: number) => {
  const one = sound("toad", name, "music");
  return { ...one, items: one.items.map((item) => ({ ...item, sound: { seconds, wave: [0.5] } })) };
};
const entries = thingsOf(game([long("song", 100), long("croak", 2)])).filter(isEntry);
const [song, croak] = ["song", "croak"].map((name) => entries.find((e) => e.asset.name === name)!);
const last = () => Heard.all.at(-1)!;
const starts = () => vi.waitFor(() => expect(useCanvas.getState().along).not.toBe(null));

beforeEach(() => {
  quiet();
  Heard.all = [];
  fetched.mockReset().mockImplementation(async () => new Response("sound"));
  set({ entries });
});

it("plays from where its wave is clicked, and goes elsewhere without starting over", async () => {
  playFrom(song, 40);
  await starts();
  expect(last()).toMatchObject({ currentTime: 40, paused: false });
  const { along } = useCanvas.getState();
  playFrom(song, 70);
  expect(useCanvas.getState().along).not.toBe(along); // so its head goes there too
  expect(Heard.all).toHaveLength(1);
  expect(last()).toMatchObject({ currentTime: 70, paused: false });
});

it("goes by the last click when there's another before it's heard", async () => {
  playFrom(song, 40);
  playFrom(song, 10);
  await starts();
  expect(last().currentTime).toBe(10);
});

it("skips 5 seconds, or a tenth of a short one, and never past its ends", async () => {
  expect(skip(1)).toBe(false);
  play(song);
  await starts();
  skip(1);
  expect(last().currentTime).toBe(5);
  skip(-1);
  skip(-1);
  expect(last().currentTime).toBe(0);
  playFrom(song, 98);
  skip(1);
  expect(last().currentTime).toBeLessThan(100);
  play(croak);
  await starts();
  skip(1);
  expect(last().currentTime).toBeCloseTo(0.2);
});

it("stops with the same button, and isn't heard when it was stopped before it came", async () => {
  play(song);
  play(song);
  await new Promise((done) => setTimeout(done));
  expect(last().paused).toBe(true);
  expect(useCanvas.getState()).toMatchObject({ playing: null, along: null });
});

it("isn't playing when its file is gone", async () => {
  fetched.mockImplementation(async () => new Response("", { status: 404 }));
  play(song);
  await vi.waitFor(() => expect(useCanvas.getState().playing).toBe(null));
});
