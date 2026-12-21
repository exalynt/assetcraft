/*
 * What the sidebar lists, and in what order Tidy lines things up: the scenes, and the objects with their states and assets.
 * None of it knows about React or the page, so it can be tested by itself.
 */
import { baseOf, isShown, isState, type By, type Show } from "./layout.ts";
import type { Asset, AssetType, Game, GameObject, Scene, State, Thing } from "./types.ts";

const ROWS: AssetType[] = ["sprite", "animation", "effect", "ui", "sfx", "music", "voice", "backdrop"];
export const TYPES: AssetType[] = ["sprite", "animation", "effect", "backdrop", "ui", "sfx", "music", "voice"];

/* The game's own ways to group its objects, in the user's own words. Most games start with none. */
export function waysToGroup(game: Game): { by: By; name: string }[] {
  const kinds = [...new Set(game.groups.map((g) => g.kind))];
  return [
    ...(game.collections.length > 1 ? [{ by: "collection", name: "Collection" }] : []),
    ...kinds.map((k) => ({ by: `kind:${k}`, name: k[0].toUpperCase() + k.slice(1) })),
  ];
}

export type Section = { id: string; name: string; scenes: Scene[]; objects: GameObject[] };

/* The scenes and the objects, or the groups that they're in. No ID has a colon, so none is used twice. */
export function sections(game: Game, by: By): Section[] {
  const [scenes, objects] = [
    { id: ":scenes", name: "Scenes", scenes: game.scenes, objects: [] },
    { id: ":objects", name: "Objects", scenes: [], objects: game.objects },
  ];
  if (!by) return [scenes, objects].filter(some);
  const kind = by.startsWith("kind:") ? by.slice(5) : null;
  const groups = new Map(game.objects.map((o) => [o.id, o.groups]));
  /* A scene is in the group that all it's about is in. */
  const all = (s: Scene, group: string) => aboutOf(game, s).length > 0 && aboutOf(game, s).every((o) => groups.get(o)?.includes(group));
  const found = kind
    ? game.groups
        .filter((g) => g.kind === kind)
        .map((g) => ({ id: g.id, name: g.name, scenes: game.scenes.filter((s) => all(s, g.id)), objects: game.objects.filter((o) => o.groups.includes(g.id)) }))
    : game.collections.map((c) => ({
        ...{ id: c.id, name: c.name },
        scenes: game.scenes.filter((s) => s.collection === c.id),
        objects: game.objects.filter((o) => o.collection === c.id),
      }));
  const placed = new Set<Scene | GameObject>(found.flatMap((s) => [...s.scenes, ...s.objects]));
  return [
    { ...scenes, scenes: game.scenes.filter((s) => !placed.has(s)) },
    ...found,
    { ...objects, name: kind ? `No ${kind}` : "No collection", objects: game.objects.filter((o) => !placed.has(o)) },
  ].filter(some);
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
export type Lined = { id: string; name: string; type?: "scene" | "object"; bases: string[] };

/* The order for Tidy. Without groups, what's on by itself of an object is under its name. */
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
      ...{ id: s.id, name: s.name, type: s.scenes.length ? "scene" : "object" },
      bases: [...s.scenes.map((one) => one.ref), ...s.objects.map((o) => `object:${o.id}`)],
    })),
    ...game.objects.map((o): Lined => ({ id: o.id, name: o.name, type: "object", bases: loose(o) })),
  ];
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
  const within = (s: Scene) => game.collections.find((c) => c.id === s.collection)?.name;
  const what = (s: Scene) => (isState(s) ? "object states" : "scenes");
  return all.filter((s) => said(query, [s.id, s.name, s.description, what(s), within(s), ...s.uses.flatMap((o) => [o, names.get(o)])]));
}

export type Ask = { query: string; only: AssetType[]; show: Show; by: By };
/* `opens` when only some of it is what's looked for, so that it's seen without opening it by hand. */
export type FoundObject = { object: GameObject; states: State[]; assets: Asset[]; opens: boolean };
export type Found = { id: string; name: string; scenes: Scene[]; objects: FoundObject[] };

/* All that the sidebar lists. `names` has what each type is called. The drafts are there again, first, since new ones don't go on the canvas by themselves. */
export function foundIn(game: Game, things: Thing[], names: Record<AssetType, string>, { query, only, show, by }: Ask): { drafts: Asset[]; sections: Found[] } {
  const seen = new Set(things.filter((e) => isShown(e, show)).map(baseOf));
  const shown = (id: string) => show === "all" || seen.has(id);
  const collections = new Map(game.collections.map((c) => [c.id, c.name]));
  const groups = new Map(game.groups.map((g) => [g.id, g.name]));
  const aboutObject = (o: GameObject) => [o.name, o.id, collections.get(o.collection ?? ""), ...o.groups.map((g) => groups.get(g))];
  const objects = new Map(game.objects.map((o) => [o.id, aboutObject(o)]));
  const ofType = (a: Asset) => !only.length || only.includes(a.type);
  const fits = (a: Asset) => said(query, [a.name, a.type, names[a.type], a.status, a.description, ...(objects.get(a.object) ?? [])]);
  const looked = new Set<Scene>(only.length ? [] : lookedFor(game, query, [...game.scenes, ...game.states]).filter((s) => shown(s.ref)));

  const within = (object: GameObject): FoundObject[] => {
    const itself = said(query, aboutObject(object));
    const states = game.states.filter((s) => s.object === object.id && (itself ? !only.length && shown(s.ref) : looked.has(s)));
    const assets = inRows(game.assets.filter((a) => a.object === object.id && ofType(a) && shown(a.id) && (itself || fits(a))));
    if (!states.length && !assets.length && !(itself && !only.length && shown(`object:${object.id}`))) return [];
    return [{ object, states, assets, opens: only.length > 0 || !itself }];
  };
  return {
    drafts: show === "all" ? game.assets.filter((a) => a.hasDrafts && ofType(a) && fits(a)) : [],
    sections: sections(game, by)
      .map((s) => ({ ...s, scenes: s.scenes.filter((one) => looked.has(one)), objects: s.objects.flatMap(within) }))
      .filter((s) => s.scenes.length + s.objects.length > 0),
  };
}
