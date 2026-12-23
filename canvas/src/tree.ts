/*
 * What the sidebar lists, and in what order Tidy lines things up: the scenes, and the objects with their states and assets.
 * None of it knows about React or the page, so it can be tested by itself.
 */
import { baseOf, isEntry, isSet, isState, ROWS, type By } from "./layout.ts";
import type { Asset, AssetType, Entry, Game, GameObject, Scene, State, Thing } from "./types.ts";

export const TYPES: AssetType[] = ["sprite", "animation", "effect", "backdrop", "ui", "sfx", "music", "voice"];

/* `kind` is what's in it, unless it's a collection. */
export type Section = { id: string; name: string; kind?: "scene" | "object" | "set"; scenes: Scene[]; objects: GameObject[] };

/* Whether something is in this collection. A scene is in the one that all it's about is in. */
function isIn(game: Game, id: string): (one: Scene | GameObject) => boolean {
  const inside = new Set(game.objects.filter((o) => o.collections.includes(id)).map((o) => o.id));
  return (one) => {
    if (!("uses" in one)) return inside.has(one.id);
    const about = aboutOf(game, one);
    return about.length > 0 && about.every((o) => inside.has(o));
  };
}

/* The scenes, the objects, and the sets of assets that belong to none, or the collections that they're in. No ID has a colon, so none is used twice. */
export function sections(game: Game, by: By): Section[] {
  const [sets, whole] = [game.objects.filter((o) => isSet(game, o)), game.objects.filter((o) => !isSet(game, o))];
  const rest = (left: (one: Scene | GameObject) => boolean): Section[] => [
    { id: ":scenes", name: "Scenes", kind: "scene", scenes: game.scenes.filter(left), objects: [] },
    { id: ":objects", name: by ? "No collection" : "Objects", kind: "object", scenes: [], objects: whole.filter(left) },
    { id: ":sets", name: "Other assets", kind: "set", scenes: [], objects: sets.filter(left) },
  ];
  if (!by) return rest(() => true).filter(some);
  const found = game.collections.map((c) => ({
    ...{ id: c.id, name: c.name },
    scenes: game.scenes.filter(isIn(game, c.id)),
    objects: [...whole, ...sets].filter(isIn(game, c.id)),
  }));
  const placed = new Set<Scene | GameObject>(found.flatMap((s) => [...s.scenes, ...s.objects]));
  const [scenes, ...others] = rest((one) => !placed.has(one));
  return [scenes, ...found, ...others].filter(some);
}
const some = (s: Section) => s.scenes.length + s.objects.length > 0;

/* A sound is only heard, and a backdrop or the weather is only where it is. */
const STANDS: AssetType[] = ["sprite", "animation", "ui"];

/* The objects that a scene is about: those that stand in it, or else all of them. */
export function aboutOf(game: Game, scene: Scene): string[] {
  const type = new Map(game.assets.map((a) => [a.id, a.type]));
  const all = scene.newest.objects ?? [];
  const stands = all.filter((o) => STANDS.includes(type.get(o.shows)!));
  const found = [...new Set((stands.length ? stands : all).map((o) => o.object))];
  return found.length ? found : scene.uses;
}

const inRows = (assets: Asset[]) => ROWS.flatMap((t) => assets.filter((a) => a.type === t));

/* What goes under one heading on the canvas, by what each is a version of. */
export type Lined = { id: string; name: string; type?: Section["kind"]; bases: string[] };

/* The order for Tidy. When nothing's grouped, what's on by itself of an object is under its name. */
export function lined(game: Game, by: By): Lined[] {
  const loose = (o: GameObject) => [
    ...game.states.filter((s) => s.object === o.id).map((s) => s.ref),
    ...inRows(game.assets.filter((a) => a.object === o.id)).map((a) => a.id),
  ];
  const parts = sections(game, by);
  if (by)
    return parts.map((s) => ({
      id: s.id,
      name: s.name,
      bases: [...s.scenes.map((one) => one.ref), ...s.objects.flatMap((o) => [`object:${o.id}`, ...loose(o)])],
    }));
  return [
    ...parts.map((s): Lined => ({
      ...{ id: s.id, name: s.name, type: s.kind },
      bases: [...s.scenes.map((one) => one.ref), ...s.objects.map((o) => `object:${o.id}`)],
    })),
    ...game.objects.map((o): Lined => ({ id: o.id, name: o.name, type: isSet(game, o) ? "set" : "object", bases: loose(o) })),
  ];
}

/* The versions that an asset opens to: the drafts by their names, and then what's published. With only one there's nothing to open. */
export function versionsIn(entries: Entry[], asset: Asset): Entry[] {
  const all = entries.filter((e) => e.asset.id === asset.id);
  return all.length > 1 ? [...all.filter((e) => e.item.draft), ...all.filter((e) => !e.item.draft)] : [];
}

// ---------------------------------------------------------------- looking for something

/* Whether all the words that are searched for are somewhere in what's said of it. */
export function said(query: string, about: (string | null | undefined)[]): boolean {
  const text = about.join(" ").toLowerCase();
  return query
    .toLowerCase()
    .split(/\s+/)
    .every((word) => text.includes(word));
}

/* Those of these scenes or states that are looked for, by their ID, their name and what's said of them, and by whoever is in them. */
export function lookedFor<T extends Scene>(game: Game, query: string, all: T[]): T[] {
  const names = new Map(game.objects.map((o) => [o.id, o.name]));
  const what = (s: Scene) => (isState(s) ? "object states" : "scenes");
  return all.filter((s) => said(query, [s.id, s.name, s.description, what(s), ...s.uses.flatMap((o) => [o, names.get(o)])]));
}

/* The only things that are listed, when it's not all of them. */
export type Level = "all" | "scene" | "object" | "asset";
/* What there has to be of something for it to be listed. One that's published and has newer drafts has both. */
export type Status = "" | "drafts" | "published" | "not published";
/* `collection` is the ID of the only one that's listed, or "" for all there is. */
export type Ask = { query: string; collection: string; level: Level; only: AssetType[]; status: Status; by: By };
/*
 * `assets` are in one of its states and `rest` in nobody's, or all of them are in `assets` when it has no states. `opens` when only some of it is
 * what's looked for, so that it's seen without opening it by hand. `some` when only some of what it has is listed, which is then what its plus
 * puts on, and not the object with all it has.
 */
export type FoundObject = { object: GameObject; set: boolean; states: State[]; assets: Asset[]; rest: Asset[]; opens: boolean; some: boolean };
/* When only assets are listed, each object is a section with its own. */
export type Found = Omit<Section, "objects"> & { objects: FoundObject[]; assets: Asset[] };

/* All that the sidebar lists. `names` has what each type is called. */
export function foundIn(game: Game, things: Thing[], names: Record<AssetType, string>, { query, collection, level, only, status, by }: Ask): Found[] {
  const missing = new Set(game.assets.filter((a) => a.status === "not published").map((a) => `object:${a.object}#${a.name}`));
  const has = (a: Asset) => !status || (status === "drafts" ? a.hasDrafts : a.status === status);
  const seen = new Set(things.filter((e) => !isEntry(e) && (status === "drafts" ? e.hasDrafts : status === "published" && e.published)).map((e) => e.id));
  const shown = (s: Scene | State) => !status || seen.has(s.ref) || (status === "not published" && isState(s) && s.pieces.some((p) => missing.has(p.shows)));
  const collections = new Map(game.collections.map((c) => [c.id, c.name]));
  const aboutObject = (o: GameObject) => [o.name, o.id, ...o.collections.map((c) => collections.get(c))];
  const objects = new Map(game.objects.map((o) => [o.id, aboutObject(o)]));
  const ofType = (a: Asset) => !only.length || only.includes(a.type);
  const fits = (a: Asset) =>
    said(query, [a.name, a.type, names[a.type], a.status, a.description, ...a.items.map((i) => i.name), ...(objects.get(a.object) ?? [])]);
  const looked = new Set<Scene>(only.length ? [] : lookedFor(game, query, [...game.scenes, ...game.states]).filter(shown));
  const inIt = collection ? isIn(game, collection) : () => true;
  const part: Game = {
    ...game,
    collections: game.collections.filter((c) => !collection || c.id === collection),
    objects: game.objects.filter(inIt),
    scenes: game.scenes.filter(inIt),
  };
  const inState = new Set(game.states.flatMap((s) => s.pieces.map((p) => p.shows)));

  const within = (object: GameObject): FoundObject[] => {
    const itself = said(query, aboutObject(object));
    const mine = game.states.filter((s) => s.object === object.id);
    const states = mine.filter((s) => (itself ? !only.length && shown(s) : looked.has(s)));
    const all = inRows(game.assets.filter((a) => a.object === object.id && ofType(a) && has(a) && (itself || fits(a))));
    if (!states.length && !all.length && !(itself && !only.length && (!status || seen.has(`object:${object.id}`)))) return [];
    const used = (a: Asset) => !mine.length || inState.has(`object:${a.object}#${a.name}`);
    const [assets, rest] = [all.filter(used), all.filter((a) => !used(a))];
    const some = states.length < mine.length || all.length < game.assets.filter((a) => a.object === object.id).length;
    return [{ object, set: isSet(game, object), states, assets, rest, opens: only.length > 0 || !itself, some }];
  };
  const parts = sections(part, by).map((s) => ({ ...s, scenes: s.scenes.filter((one) => looked.has(one)), objects: s.objects.flatMap(within), assets: [] }));
  const byObject = (): Found[] =>
    sections(part, "").flatMap((s) =>
      s.objects.flatMap(within).map(({ object, set, assets, rest }) => ({
        ...{ id: object.id, name: object.name, kind: set ? ("set" as const) : ("object" as const), scenes: [], objects: [] },
        assets: [...assets, ...rest],
      })),
    );
  const listed: Record<Level, () => Found[]> = {
    all: () => parts,
    scene: () => parts.map((s) => ({ ...s, objects: [] })),
    object: () => parts.map((s) => ({ ...s, scenes: [], objects: s.objects.filter((o) => !o.set) })),
    asset: byObject,
  };
  return listed[level]().filter((s) => s.scenes.length + s.objects.length + s.assets.length > 0);
}

// ---------------------------------------------------------------- what's folded in it

/* Something in the list that opens, by its ID there, and whether it's open when nobody has turned it. */
export type Fold = { id: string; opens: boolean };
export const foldOf = (section: Found, { object, opens }: FoundObject): Fold => ({ id: `${section.id}/${object.id}`, opens });
const heading = (section: Found): Fold => ({ id: section.id, opens: true });

/*
 * What has to be open for the row of this thing to be seen, or null when it isn't listed. A version goes by its asset, which has a row without being
 * opened. In several collections, it's where all of that is open already, or else the first.
 */
export function wayTo(found: Found[], thing: Thing, isOpen: (fold: Fold) => boolean): Fold[] | null {
  const base = baseOf(thing);
  const ways = found.flatMap((s): Fold[][] => {
    const listed = [...s.scenes.map((one) => one.ref), ...s.objects.map((o) => `object:${o.object.id}`), ...s.assets.map((a) => a.id)];
    if (listed.includes(base)) return [[heading(s)]];
    const inside = s.objects.filter((o) => [...o.states.map((one): string => one.ref), ...[...o.assets, ...o.rest].map((a) => a.id)].includes(base));
    return inside.map((o) => [heading(s), foldOf(s, o)]);
  });
  return ways.find((way) => way.every(isOpen)) ?? ways[0] ?? null;
}

/* What Fold all folds: every object, but not the headings that they're under, so that there's still a list. */
export const foldsIn = (found: Found[]): Fold[] => found.flatMap((s) => (s.assets.length ? [heading(s)] : s.objects.map((o) => foldOf(s, o))));
