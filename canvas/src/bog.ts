/* A small game for the tests: a toad, an imp and a menu. */
import { entriesOf, scenesOf, wholesOf } from "./layout.ts";
import type { Asset, AssetType, Game, Item, Placed, Scene, State, Thing, Track } from "./types.ts";

export function asset(object: string, name: string, type: AssetType, versions: string[], size = 48, frames = 0): Asset {
  const id = `${object}/${name}/${type}`;
  const items = versions.map((v): Item => ({
    ...{ id: `${id}@${v}`, name: v, file: v, stamp: "1", draft: v !== "published", colors: [], off: [] },
    picture: { w: size, h: size, cols: frames || 1, rows: 1, steps: Array.from({ length: frames }, (_, i) => [i, 100]) },
  }));
  const hasDrafts = items.some((i) => i.draft);
  const about = { kind: type, listed: true, hasDrafts, cues: [], moments: {}, volume: 1, description: "", to: null, with: [], from: [] };
  return { id, object, name, type, status: versions.includes("published") ? "published" : hasDrafts ? "draft" : "not published", items, ...about };
}

/* A sound, which is published. */
export function sound(object: string, name: string, type: "sfx" | "music" | "voice" = "sfx", volume = 1): Asset {
  const one = asset(object, name, type, ["published"]);
  return { ...one, volume, items: one.items.map((item) => ({ ...item, picture: undefined, sound: { seconds: 1, wave: [0.5] } })) };
}

export function game(assets: Asset[], more: Partial<Game> = {}): Game {
  const object = (id: string, collections: string[]) => ({ id, name: id, description: "", doc: true, collections, palette: [] });
  return {
    ...{ name: "bog", stamp: "1", wrong: 0, states: [], scenes: [], assets },
    collections: [
      { id: "swamp", name: "The swamp" },
      { id: "mine", name: "The mine" },
      { id: "enemies", name: "Enemies" },
    ],
    objects: [object("toad", ["swamp", "mine", "enemies"]), object("imp", ["mine"]), object("menu", [])],
    ...more,
  };
}

export const TOAD = asset("toad", "toad", "sprite", ["published"]);
export const CROAK = asset("toad", "croak", "animation", ["published", "croak-sheet.webp"], 64, 8);
export const IMP = asset("imp", "imp", "sprite", ["published"]);
export const MENU = asset("menu", "button", "ui", ["b-s1.png", "b-s2.png"], 30);

const nothing = { wrong: [], notes: [] };
export const scene = (id: string, name: string, uses: string[], more: Partial<Scene> = {}): Scene => ({
  ...{ ref: `scene:${id}`, id, name, description: "Mud everywhere.", uses, newest: nothing, published: nothing },
  ...more,
});
const placed = (a: Asset): Placed => ({ key: a.object, object: a.object, shows: a.id, state: null, at: [0, 0], flip: false, wears: {}, sound: false });
const played = (size: [number, number], shows: Asset[]) => ({
  ...nothing,
  size,
  objects: shows.map(placed),
  still: shows.map((a) => ({ asset: a.id }) as Track),
});

/* A scene with these standing in it. */
export const showing = (id: string, ...shows: Asset[]) => scene(id, id, [...new Set(shows.map((a) => a.object))], { newest: played([320, 180], shows) });
export const state = (object: string, short: string, ...shows: Asset[]): State => ({
  ...scene(short, `${object} ${short}`, [object], { newest: played([64, 64], shows) }),
  ...{ ref: `object:${object}#${short}`, object, short, pieces: shows.map((a) => ({ shows: `object:${a.object}#${a.name}` })) },
});

export function thingsOf(g: Game): Thing[] {
  const [entries, scenes] = [entriesOf(g), scenesOf(g)];
  return [...entries, ...scenes, ...wholesOf(g, entries, scenes)];
}
