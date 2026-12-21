import { describe, expect, it } from "vitest";
import { CROAK, game, scene, sound, state, TOAD } from "./bog.ts";
import { movedTo, percent, pickedWith, playsIn, soundsIn, soundsOf } from "./loud.ts";

describe("moving one in the sound balance", () => {
  const from = { hit: 0.8, step: 0.4, music: 0.5, off: 0 };
  it("takes along those that are picked with it, by the same share", () => {
    expect(movedTo(from, ["hit", "step"], "hit", 0.4)).toEqual({ hit: 0.4, step: 0.2 });
    expect(movedTo(from, ["hit", "step"], "step", 0.2)).toEqual({ hit: 0.4, step: 0.2 });
  });
  it("stops once the loudest of them is at 100%, and before the balance between them would be lost", () => {
    expect(movedTo(from, ["hit", "step"], "step", 1)).toEqual({ hit: 1, step: 0.5 });
    expect(movedTo(from, ["hit", "step"], "hit", 0)).toEqual({ hit: 0.01, step: 0.005 });
  });
  it("moves only that one when it isn't picked, or by itself", () => {
    expect(movedTo(from, ["hit", "step"], "music", 0)).toEqual({ music: 0 });
    expect(movedTo(from, ["music"], "music", 1.2)).toEqual({ music: 1 });
  });
  it("moves one that's at nothing alone, since it has no share, and leaves such a one at nothing", () => {
    expect(movedTo(from, ["hit", "off"], "off", 0.5)).toEqual({ off: 0.5 });
    expect(movedTo(from, ["hit", "off"], "hit", 0.4)).toEqual({ hit: 0.4, off: 0 });
  });
});

it("picks one or all of a kind, lets go of it with another click, and with Shift adds it to the others", () => {
  expect(pickedWith([], ["hit"])).toEqual(["hit"]);
  expect(pickedWith(["hit"], ["hit"])).toEqual([]);
  expect(pickedWith(["hit", "step"], ["hit"])).toEqual(["hit"]);
  expect(pickedWith(["hit"], ["step", "land"], true)).toEqual(["hit", "step", "land"]);
  expect(pickedWith(["hit", "step"], ["hit"], true)).toEqual(["step"]);
});

const [RIBBIT, SPLASH, SONG] = [sound("toad", "ribbit", "sfx", 0.5), sound("imp", "splash"), sound("menu", "song", "music", 0.4)];
const croaking = state("toad", "croaking", CROAK, RIBBIT, SPLASH);
croaking.pieces[1].volume = 0.8;
const names = (groups: ReturnType<typeof soundsOf>) => groups.map((g) => [g.name, ...g.sounds.map((a) => a.name)]);

it("has an object's own sounds first, and then those of others that its states play", () => {
  const all = game([TOAD, CROAK, RIBBIT, SPLASH, SONG], { states: [croaking] });
  expect(names(soundsOf(all, all.objects[0]))).toEqual([
    ["toad", "ribbit"],
    ["imp, in toad’s states", "splash"],
  ]);
  expect(names(soundsOf(all, all.objects[2]))).toEqual([["menu", "song"]]);
});

describe("in a scene", () => {
  const doc = {
    size: [320, 180] as [number, number],
    objects: [{ shows: "object:toad" }, { shows: "object:menu#song", volume: 0.5 }],
    script: [{ toad: { play: "croaking" } }],
  };
  const pond = scene("pond", "The pond", ["toad", "menu"], { doc });
  const all = game([TOAD, CROAK, RIBBIT, SPLASH, SONG], { states: [croaking], scenes: [pond] });
  const placed = { object: "toad", shows: TOAD.id, state: null, at: [0, 0] as [number, number], flip: false, wears: {}, sound: false };
  const objects = [
    { ...placed, key: "toad" },
    { ...placed, key: "menu", object: "menu", shows: SONG.id, sound: true },
  ];
  it("has what's there all the time, and what its states play", () => {
    expect(names(soundsIn(all, pond, { wrong: [], notes: [], objects }))).toEqual([
      ["toad", "ribbit"],
      ["imp", "splash"],
      ["menu", "song"],
    ]);
  });
  it("says where a sound plays, and how loud it is there without the balance", () => {
    expect(playsIn(all, RIBBIT)).toEqual([{ ref: "object:toad#croaking", kind: "state", name: "croaking", volumes: [0.8] }]);
    expect(playsIn(all, SPLASH)[0].name).toBe("toad croaking");
    expect(playsIn(all, SONG)).toEqual([{ ref: "scene:pond", kind: "scene", name: "The pond", volumes: [0.5] }]);
  });
});

it("says a volume in percent", () => expect([0.333, 1, 0].map(percent)).toEqual(["33%", "100%", "0%"]));
