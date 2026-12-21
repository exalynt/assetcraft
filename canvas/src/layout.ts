/*
 * Where things are on the canvas. It's all in the game's own pixels, and none of
 * it knows about React or the page, so it can be tested by itself.
 *
 * What's put on the canvas has a place there. Any of it can be opened, to show what it's made of on branches beside
 * it: a scene its objects, an object its states and assets, and a state its pieces. What's on a branch is a card, which
 * can be opened too, as far as someone wants to go. It has no place of its own, so the same thing can be on several.
 */
import type { Asset, AssetType, Entry, Game, GameObject, Mode, Lead, Ref, Scene, State, Stood, Thing, Whole } from "./types.ts";
import type { Lined } from "./tree.ts";

export type Pos = { x: number; y: number };
export type Size = { w: number; h: number };
export type Box = Pos & Size;
export type Heading = Pos & { id: string; name: string; type?: "scene" | "object" | "set"; ids: string[] };
/* An open one: how far down it moved what was in the way of its branches. */
export type Opened = { moved: Record<string, number> };
/* What the objects are grouped by: nothing, or "collection". */
export type By = string;

export type Layout = {
  /* Where each thing is. Whatever isn't here isn't on the canvas. */
  pos: Record<string, Pos>;
  /* The versions that aren't on it, of an asset that has others there. One in neither is new, and goes beside those. */
  off: Record<string, true>;
  /* By the thing's path: its ID, after those of all that it's in. */
  opened: Record<string, Opened>;
  /* Only Tidy makes these, and each is only there for as long as there are several things under it. */
  heads: Heading[];
  by: By;
  /* Which version of each asset the scenes and the states show. */
  mode: Mode;
};

export const LABEL = 14; // the room for a name under each thing
export const HEAD: Size = { w: 70, h: 14 };
export const SOUND: Size = { w: 96, h: 22 };
export const TILE = 38; // one of the few assets that stand for an object without a look of its own
/* A scene, an object or a state is in a box, with its picture at its true size and its name under that. */
const BOX = { side: 10, name: 28, least: 120 };
/* The button beside it that opens it, where the lines to its branches start, and the room for that. */
const TURN = 40;
const AFTER = 36;
/* The cards on the branches: how high each is and the picture on it, and how far it is from the next. They're made to be read from 1x. */
const CARDS = { object: { h: 62, pic: 54, gap: 10 }, state: { h: 46, pic: 40, gap: 5 }, part: { h: 40, pic: 34, gap: 5 } };
const REACH = 86; // from a card to those it opens to, with the button that does it between them
const NARROW = 170; // a card, at least
const WIDE = 290; // and at most
/* The order that the types of assets are in, wherever they're listed. */
export const ROWS: AssetType[] = ["sprite", "animation", "effect", "ui", "sfx", "music", "voice", "backdrop"];
const UNSIZED: [number, number] = [160, 90]; // a scene that doesn't say how big it is
const BIG = 400; // a picture larger than this isn't at its true size yet, so it's shown smaller

export const empty = (by: By = ""): Layout => ({ pos: {}, off: {}, opened: {}, heads: [], by, mode: "newest" });

/* A thing on a branch goes by its path, which starts with what's on the canvas itself. */
const IN = ">";
export const pathIn = (path: string, id: string) => `${path}${IN}${id}`;
export const idAt = (path: string) => path.slice(path.lastIndexOf(IN) + 1);
export const rootOf = (path: string) => path.split(IN)[0];
export const isInside = (path: string) => path.includes(IN);
export const parentOf = (path: string) => path.slice(0, Math.max(0, path.lastIndexOf(IN)));
export const isWithin = (path: string, other: string) => path === other || path.startsWith(other + IN);
/* What an object has that's in none of its states is on one branch together, which goes by this. */
export const REST = ":rest";

/* The same layout once something has another ID, wherever it is on it. */
export function called(l: Layout, from: string, to: string): Layout {
  const name = (path: string) =>
    path
      .split(IN)
      .map((id) => (id === from ? to : id))
      .join(IN);
  const names = <T>(all: Record<string, T>) => Object.fromEntries(Object.entries(all).map(([path, one]) => [name(path), one]));
  const opened = Object.fromEntries(Object.entries(names(l.opened)).map(([path, one]) => [path, { ...one, moved: names(one.moved) }]));
  return { ...l, pos: names(l.pos), opened, heads: l.heads.map((h) => ({ ...h, ids: h.ids.map(name) })) };
}

// ---------------------------------------------------------------- what there is

export function entriesOf(game: Game): Entry[] {
  const objects = new Map(game.objects.map((o) => [o.id, o]));
  return game.assets.flatMap((asset) =>
    asset.items.map((item) => {
      const { w, h } = item.picture ?? SOUND;
      const k = item.picture && asset.type !== "backdrop" && asset.type !== "ui" ? Math.ceil(Math.max(w, h) / BIG) : 1;
      return { id: item.id, item, asset, object: objects.get(asset.object)!, w: Math.round(w / k), h: Math.round(h / k) };
    }),
  );
}

/* Whether it's the reference of what can be played on the canvas: a scene, or a state of an object. */
export const canPlay = (id: string): id is Ref => id.startsWith("scene:") || (id.startsWith("object:") && id.includes("#"));
export const isState = (s: Scene | State): s is State => "object" in s;

/* The states and the scenes, which are shown and played in the same way. */
export function scenesOf(game: Game): Stood[] {
  const assets = new Map(game.assets.map((a) => [a.id, a]));
  return [...game.states, ...game.scenes].map((scene) => {
    const [w, h] = scene.newest.size ?? UNSIZED;
    const all = [...(scene.newest.still ?? []), ...(scene.newest.script?.tracks ?? []), ...(scene.newest.script?.sounds ?? [])];
    const uses = [...new Set(all.map((t) => t.asset))].flatMap((id) => assets.get(id) ?? []);
    return {
      id: scene.ref,
      scene,
      ...boxed({ w, h }, scene.name),
      hasDrafts: uses.some((a) => a.hasDrafts),
      published: uses.some((a) => a.items.some((i) => !i.draft)),
    };
  });
}

/* Whether something has drafts, or has anything that does, and whether any of it is published. A version is only that one. */
export type Changes = { hasDrafts: boolean; published: boolean };
export function changesOf(one: Thing | Asset): Changes {
  if ("status" in one) return { hasDrafts: one.hasDrafts, published: one.status === "published" };
  return isEntry(one) ? { hasDrafts: one.item.draft, published: one.asset.status === "published" } : one;
}

/* Whether the newest of it can be compared with what's published. While only that's shown, it's also how to get back to the newest. */
export function compares(thing: Thing, mode: Mode): boolean {
  const { hasDrafts, published } = changesOf(isEntry(thing) ? thing.asset : thing);
  return hasDrafts && (published || mode === "published");
}

/* The objects. Each looks like its first state, or else its sprite, or else a few of its assets. */
export function wholesOf(game: Game, entries: Entry[], scenes: Stood[]): Whole[] {
  return game.objects.flatMap((object) => {
    const mine = entries.filter((e) => e.object === object);
    const set = isSet(game, object);
    const states = scenes.filter((s) => isState(s.scene) && s.scene.object === object.id);
    // One without a doc has only files that nothing can be shown of.
    if (!mine.length && !states.length && !object.doc) return [];
    const lead = { newest: leadOf(mine, states, "newest", set), published: leadOf(mine, states, "published", set) };
    const [a, b] = [sizeOf(lead.newest), sizeOf(lead.published)];
    // A state can have another object's assets in it.
    const all = [...game.assets.filter((a) => a.object === object.id), ...states];
    const about = { hasDrafts: all.some((one) => one.hasDrafts), published: mine.some((e) => !e.item.draft) };
    return [{ id: `object:${object.id}`, object, set, lead, ...boxed({ w: Math.max(a.w, b.w), h: Math.max(a.h, b.h) }, object.name), ...about }];
  });
}

const LOOKS: AssetType[] = ["sprite", "backdrop", "animation"];

/*
 * Every asset is in an object, so some are only there to keep assets together that belong to nothing: the music, the interface, or hits that anyone
 * can use. Such a set has no states, and has pieces of an interface, or nothing in it that can stand somewhere.
 */
export function isSet(game: Game, object: GameObject): boolean {
  const types = game.assets.filter((a) => a.object === object.id).map((a) => a.type);
  return types.length > 0 && !game.states.some((s) => s.object === object.id) && (types.includes("ui") || !types.some((t) => LOOKS.includes(t)));
}

function leadOf(entries: Entry[], states: Stood[], mode: Mode, set: boolean): Lead {
  const state = states.find((s) => mode === "newest" || s.published);
  if (state) return state;
  const one = [...Map.groupBy(entries, (e) => e.asset).values()].flatMap((versions) => versionFor(versions, mode) ?? []);
  return (!set && LOOKS.map((t) => one.find((e) => e.asset.type === t)).find((e) => !!e)) || one.slice(0, 4);
}

export function sizeOf(lead: Lead): Size {
  if (!Array.isArray(lead)) return isScene(lead) ? lead.art : { w: lead.w, h: lead.h };
  return { w: lead.length > 1 ? 2 * TILE : TILE, h: lead.length > 2 ? 2 * TILE : TILE };
}

/* The one of these versions that a state or a scene would show. */
export const versionFor = (versions: Entry[], mode: Mode) =>
  mode === "published" ? versions.find((e) => !e.item.draft) : (versions.find((e) => e.item.draft) ?? versions[0]);

const boxed = (art: Size, name: string) => ({
  art,
  w: Math.max(BOX.least, art.w + 2 * BOX.side, Math.ceil(46 + name.length * 8.2)),
  h: BOX.side + art.h + BOX.name,
});
/* Where a picture of this size goes in the box, by whole pixels: in the middle, and at the bottom, just over the name. */
export const inBox = (box: Size, { w, h }: Size): Box => ({ x: Math.floor((box.w - w) / 2), y: box.h - BOX.name - h, w, h });

export const isScene = (e: Thing): e is Stood => "scene" in e;
export const isEntry = (e: Thing): e is Entry => "item" in e;
export const isWhole = (e: Thing): e is Whole => "lead" in e;
/* On its object's branch, a state goes by its name without that object's. */
export const shortOf = (e: Thing) => (isScene(e) && isState(e.scene) ? e.scene.short : nameOf(e));
export const nameOf = (e: Thing) => (isScene(e) ? e.scene.name : isWhole(e) ? e.object.name : e.item.name);
/* What a thing is a version of. Only an asset has versions, so the others are only themselves. */
export const baseOf = (e: Thing) => (isEntry(e) ? e.asset.id : e.id);

export const moves = (e: Thing): e is Entry => isEntry(e) && !!e.item.picture && e.item.picture.steps.length > 0;
/* The editor is for a scene or an object, and a state or an asset is seen in that of its object. */
export const hasEditor = (e: Thing) => isWhole(e) || (isScene(e) && !isState(e.scene));
/* What other things are put on, to see them there. */
export function isUnder(e: Thing): boolean {
  if (isEntry(e)) return e.asset.type === "backdrop";
  if (isWhole(e)) return !Array.isArray(e.lead.newest) && isUnder(e.lead.newest);
  return !isState(e.scene) || !!e.scene.newest.objects?.[0]?.shows.endsWith("/backdrop");
}

export const here = <T extends Thing>(things: T[], l: Layout): T[] => things.filter((e) => l.pos[e.id]);

// ---------------------------------------------------------------- what it's made of

type Index = { byId: Map<string, Thing>; versions: Map<string, Entry[]>; states: Map<string, Stood[]>; assets: Map<string, Entry[]> };
const indexes = new WeakMap<Thing[], Index>();

function indexOf(things: Thing[]): Index {
  let index = indexes.get(things);
  if (!index) {
    const entries = things.filter(isEntry);
    index = {
      byId: new Map(things.map((e) => [e.id, e])),
      versions: Map.groupBy(entries, (e) => `object:${e.asset.object}#${e.asset.name}`),
      states: Map.groupBy(things.filter(isScene), (s) => (isState(s.scene) ? s.scene.object : "")),
      assets: Map.groupBy(entries, (e) => e.asset.object),
    };
    indexes.set(things, index);
  }
  return index;
}

export const thingAt = (things: Thing[], path: string) => indexOf(things).byId.get(idAt(path));

/* The things that this one is put together from, one level down. The frames of an animation are no things: they're in the editor. */
export function partsOf(things: Thing[], e: Thing, mode: Mode): Thing[] {
  const { byId, versions, states, assets } = indexOf(things);
  if (isEntry(e)) return [];
  if (isWhole(e)) {
    const mine = states.get(e.object.id) ?? [];
    // What's in one of its states is found there.
    const inState = new Set(mine.flatMap((s) => piecesOf(s.scene)));
    const rest = (assets.get(e.object.id) ?? []).filter((a) => !inState.has(`object:${a.asset.object}#${a.asset.name}`));
    return [...mine, ...rest];
  }
  if (isState(e.scene)) return [...new Set(piecesOf(e.scene))].flatMap((ref) => versionFor(versions.get(ref) ?? [], mode) ?? []);
  return e.scene.uses.flatMap((o) => byId.get(`object:${o}`) ?? []);
}
const piecesOf = (s: Scene | State) => (isState(s) ? s.pieces.map((p) => p.shows) : []);

/* One that opens to nothing has no `count`. What's in no state has no `thing`, since that's only a place to have it. */
type Node = { path: string; thing: Thing | null; kind: Kind; name: string };

/* What a thing is: the type of an asset, or else what's put together from others, or only keeps them together. */
export type Kind = AssetType | "scene" | "object" | "set" | "state" | "rest";
export const kindOf = (e: Thing): Kind => (isEntry(e) ? e.asset.type : isWhole(e) ? (e.set ? "set" : "object") : isState(e.scene) ? "state" : "scene");

const nodeAt = (path: string, thing: Thing): Node => ({ path, thing, kind: kindOf(thing), name: isInside(path) ? shortOf(thing) : nameOf(thing) });

/* What the one that's there opens to. */
function kidsOf(things: Thing[], path: string, mode: Mode): Node[] {
  const rest = idAt(path) === REST;
  const e = thingAt(things, rest ? parentOf(path) : path);
  if (!e) return [];
  const parts = partsOf(things, e, mode);
  const kids = (list: Thing[]) => list.map((thing) => nodeAt(pathIn(path, thing.id), thing));
  if (!isWhole(e) || !parts.some(isScene)) return kids(parts);
  const loose = ROWS.flatMap((type) => parts.filter((p) => isEntry(p) && p.asset.type === type));
  if (rest) return kids(loose);
  const others: Node[] = loose.length ? [{ path: pathIn(path, REST), thing: null, kind: "rest", name: "In no state" }] : [];
  return [...kids(parts.filter(isScene)), ...others];
}

/* How many cards the one that's there opens to. With none, it can't be opened. */
export const countOf = (things: Thing[], path: string, mode: Mode): number => kidsOf(things, path, mode).length;

/* How far something is from a whole scene. Whatever can be on the canvas is on one of these levels. */
export type Level = "scene" | "object" | "state" | "part";
export const LEVELS: Level[] = ["scene", "object", "state", "part"];
export const levelOf = (kind: Kind): Level => {
  if (kind === "scene" || kind === "state") return kind;
  return kind === "object" || kind === "set" ? "object" : kind === "rest" ? "state" : "part";
};
const cardOf = (kind: Kind) => CARDS[levelOf(kind) === "object" ? "object" : levelOf(kind) === "part" ? "part" : "state"];
/* How large the picture on a card can be. */
export const picOf = (kind: Kind) => cardOf(kind).pic;

/* Something that's seen on the canvas. With a `depth`, it's a card on a branch. */
export type Laid = Box & Node & { depth: number; count: number; open: boolean };
/* From a thing to one that's on a branch of it, whose path this is. */
export type Way = { path: string; from: Pos; to: Pos };
/* All the branches of an open one, and the room they take together with it. */
export type Tree = Box & { path: string; ways: Way[] };
/* Places are from the corner of what's open. */
type Grown = Size & { cards: Laid[]; ways: Way[] };

/* As wide as its name needs, with room for what edits and deletes it. */
const cardWidth = ({ kind, name }: Node) => {
  const { pic } = cardOf(kind);
  return Math.min(WIDE, Math.max(NARROW, Math.ceil((levelOf(kind) === "object" ? 136 : 100) + pic + name.length * 7.6)));
};

function grown(things: Thing[], l: Layout, e: Thing): Grown | null {
  if (!l.opened[e.id]) return null;
  type Twig = Node & { depth: number; count: number; kids: Twig[] };
  const wide: number[] = [];
  const grow = (node: Node, depth: number): Twig => {
    const kids = kidsOf(things, node.path, l.mode);
    if (depth) wide[depth] = Math.max(wide[depth] ?? 0, cardWidth(node));
    return { ...node, depth, count: kids.length, kids: l.opened[node.path] ? kids.map((kid) => grow(kid, depth + 1)) : [] };
  };
  const root = grow(nodeAt(e.id, e), 0);
  if (!root.kids.length) return null;
  const across = [0];
  for (let depth = 1; depth < wide.length; depth++) across[depth] = (depth > 1 ? across[depth - 1] + wide[depth - 1] : e.w) + REACH;

  const cards: Laid[] = [];
  const ways: Way[] = [];
  const middle = new Map<Twig, number>();
  /* Put this one and all it's open to from here down. Returns where that ends. */
  const place = (one: Twig, y: number): number => {
    const { h } = cardOf(one.kind);
    const end = stack(one.kids, y);
    const mid = Math.max(y + h / 2, one.kids.length ? between(one.kids) : 0);
    middle.set(one, mid);
    const { path, thing, kind, name, depth, count } = one;
    cards.push({ path, thing, kind, name, depth, count, open: one.kids.length > 0, x: across[depth], y: Math.round(mid - h / 2), w: wide[depth], h });
    return Math.max(end, Math.round(mid + h / 2));
  };
  const stack = (list: Twig[], y: number) => {
    let next = y;
    for (const one of list) next = place(one, next) + cardOf(one.kind).gap;
    return list.length ? next - cardOf(list.at(-1)!.kind).gap : y;
  };
  const between = (list: Twig[]) => (middle.get(list[0])! + middle.get(list.at(-1)!)!) / 2;
  const high = stack(root.kids, 0);
  // Fewer than it's high are beside its middle, and more start where it does, so that all that's open is under one line.
  const down = Math.max(0, Math.round((e.h - high) / 2));
  middle.set(root, e.h / 2 - down);
  const join = (one: Twig) => {
    const from = { x: one.depth ? across[one.depth] + wide[one.depth] : e.w + AFTER, y: middle.get(one)! + down };
    for (const kid of one.kids) {
      ways.push({ path: kid.path, from, to: { x: across[kid.depth], y: middle.get(kid)! + down } });
      join(kid);
    }
  };
  join(root);
  const last = wide.length - 1;
  const more = cards.some((one) => one.depth === last && one.count) ? REACH / 2 : 0;
  return { w: across[last] + wide[last] + more, h: Math.max(e.h + LABEL, high + down), cards: cards.map((one) => ({ ...one, y: one.y + down })), ways };
}

type All = { things: Laid[]; trees: Tree[]; paths: Map<string, string> };

let last: { things: Thing[]; layout: Layout; all: All } | null = null;

/* Everything that's seen on the canvas and where, with what's on branches. `paths` finds a thing by its ID, by itself before on a branch. */
export function laid(things: Thing[], l: Layout): All {
  if (last?.things === things && last.layout === l) return last.all;
  const all: All = { things: [], trees: [], paths: new Map() };
  for (const e of here(things, l)) {
    const at = l.pos[e.id];
    const tree = grown(things, l, e);
    all.things.push({ ...at, w: e.w, h: e.h, ...nodeAt(e.id, e), depth: 0, count: countOf(things, e.id, l.mode), open: !!tree });
    if (!tree) continue;
    const from = (p: Pos): Pos => ({ x: at.x + p.x, y: at.y + p.y });
    all.things.push(...tree.cards.map((one) => ({ ...one, ...from(one) })));
    all.trees.push({ ...at, w: tree.w, h: tree.h, path: e.id, ways: tree.ways });
  }
  for (const { thing, path } of all.things.toSorted((a, b) => a.depth - b.depth)) if (thing && !all.paths.has(thing.id)) all.paths.set(thing.id, path);
  last = { things, layout: l, all };
  return all;
}

/* These, and all that they're in: the way from the canvas to each. */
export const wayTo = (paths: string[]) =>
  new Set(
    paths.flatMap((path) => {
      const ids = path.split(IN);
      return ids.map((_, n) => ids.slice(0, n + 1).join(IN));
    }),
  );

/*
 * Where else on the canvas these are, by themselves or on a branch. A card is the same asset whichever version of it that shows, but versions that
 * are side by side by themselves are there to be told apart.
 */
export function twinsOf(things: Thing[], seen: Laid[], paths: string[]): string[] {
  const picked = paths.flatMap((path) => thingAt(things, path) ?? []);
  const [ids, bases] = [new Set(picked.map((e) => e.id)), new Set(picked.map(baseOf))];
  const same = ({ thing, depth }: Laid) => !!thing && (ids.has(thing.id) || (depth > 0 && bases.has(baseOf(thing))));
  return seen.filter((one) => same(one) && !paths.includes(one.path)).map((one) => one.path);
}

// ---------------------------------------------------------------- how much room they take

export const hits = (a: Box, b: Box, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;

const bare = (l: Layout, e: Thing): Box => ({ ...l.pos[e.id], w: e.w, h: e.h });
/* What it takes with its name, and with the button that opens it. */
const named = (l: Layout, e: Thing): Box => ({ ...l.pos[e.id], w: e.w + (isEntry(e) ? 0 : TURN), h: e.h + LABEL });

/* The room it takes with all of its branches, or null when it isn't open. */
export const treeOf = (things: Thing[], l: Layout, e: Thing): Box | null => {
  const tree = l.pos[e.id] && grown(things, l, e);
  return tree ? { ...l.pos[e.id], w: tree.w, h: tree.h } : null;
};
const roomOf = (things: Thing[], l: Layout, e: Thing): Box => treeOf(things, l, e) ?? named(l, e);

/* Over only one thing, a heading would say nothing. */
export function headsHere(things: Thing[], l: Layout): Heading[] {
  const ids = new Set(here(things, l).map((e) => e.id));
  return l.heads.filter((h) => h.ids.filter((id) => ids.has(id)).length > 1);
}

/* The room that all of it takes, or only what's at these paths, each with all it's open to unless it's to be `alone`. */
export function bounds(things: Thing[], l: Layout, paths?: string[], alone = false): Box | null {
  const wanted = ({ path }: Laid) => !paths || paths.some((one) => (alone ? path === one : isWithin(path, one)));
  const boxes: Box[] = laid(things, l)
    .things.filter(wanted)
    .map((one) => ({ ...one, w: one.w + (one.count ? TURN : 0), h: one.h + (one.depth ? 0 : LABEL) }));
  if (!paths) boxes.push(...headsHere(things, l).map((h) => ({ x: h.x, y: h.y, ...HEAD })));
  if (!boxes.length) return null;
  const x = Math.min(...boxes.map((b) => b.x));
  const y = Math.min(...boxes.map((b) => b.y));
  return { x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y };
}

// ---------------------------------------------------------------- in rows

/* About how wide its name is under it at 1x. */
const nameWidth = (e: Entry) => 32 + nameOf(e).length * 7.2 + (e.item.draft ? 16 : 0);
/* `tree` is the room it takes when it's open. */
type Packed = { thing: Thing; tree: Size | null };
/* An asset has room for its name from 2x, which is the farthest away that it's shown. What's in a box has it in there, and the button beside it. */
const cellOf = ({ thing, tree }: Packed) => tree?.w ?? (isEntry(thing) ? Math.max(thing.w, Math.ceil(nameWidth(thing) / 2)) : thing.w + TURN);

/* Rows of things that stand on one line. Sounds start a row of their own, and so do backdrops, scenes and objects. */
function pack(list: Packed[], wide: number): Size & { at: Pos[] } {
  const at: Pos[] = [];
  let [x, y, w] = [0, 0, 0];
  let kindBefore = "";
  let row: { n: number; x: number }[] = [];
  const flush = () => {
    const up = Math.max(...row.map((r) => list[r.n].thing.h));
    const down = Math.max(...row.map((r) => (list[r.n].tree ? list[r.n].tree!.h - list[r.n].thing.h - LABEL + 10 : 0)));
    for (const r of row) at[r.n] = { x: r.x, y: y + up - list[r.n].thing.h };
    y += up + down + LABEL + 6;
    row = [];
    x = 0;
  };
  for (const [n, one] of list.entries()) {
    const e = one.thing;
    const cell = cellOf(one);
    const kind = isScene(e) ? "scene" : isWhole(e) ? "object" : e.item.sound ? "sound" : e.asset.type === "backdrop" ? "backdrop" : "picture";
    if (row.length && (x + cell > wide || kind !== kindBefore)) flush();
    kindBefore = kind;
    row.push({ n, x: x + (one.tree || !isEntry(e) ? 0 : Math.floor((cell - e.w) / 2)) });
    x += cell + 10;
    w = Math.max(w, x - 10);
  }
  if (row.length) flush();
  return { at, w, h: Math.max(0, y - 6) };
}

/* Everything that's on, with a heading over what there's more than one of. Something under two of them goes under the first. */
export function tidied(things: Thing[], l: Layout, parts: Lined[], wide: number): Layout {
  const opened = Object.fromEntries(Object.keys(l.opened).map((path) => [path, { moved: {} }]));
  const next: Layout = { ...l, opened, pos: { ...l.pos }, heads: [] };
  const on = things.filter((e) => l.pos[e.id]);
  const byBase = Map.groupBy(on, baseOf);
  const hold = (thing: Thing) => ({ thing, tree: grown(things, next, thing) });
  const done = new Set<Thing>();
  let y = 0;
  const line = (list: Thing[]) => {
    const { at, h } = pack(list.map(hold), wide);
    list.forEach((e, n) => {
      next.pos[e.id] = { x: at[n].x, y: at[n].y + y };
      done.add(e);
    });
    y += h + 14;
  };
  for (const { bases, ...head } of parts) {
    const list = bases.flatMap((id) => byBase.get(id) ?? []).filter((e) => !done.has(e));
    if (!list.length) continue;
    if (list.length > 1) {
      next.heads.push({ ...head, id: `heading:${head.id}`, x: 0, y, ids: list.map((e) => e.id) });
      y += 18;
    }
    line(list);
  }
  line(on.filter((e) => !done.has(e)));
  return next;
}

// ---------------------------------------------------------------- putting things on, and taking them off

/* The empty place nearest to where it's wanted, inside the view, or else below everything. */
export function freePlace(things: Thing[], l: Layout, need: Size, view: Box, near: Pos): Pos {
  const taken: Box[] = here(things, l).map((o) => roomOf(things, l, o));
  taken.push(...headsHere(things, l).map((h) => ({ x: h.x, y: h.y, ...HEAD })));
  let best: Pos | null = null;
  let far = Infinity;
  for (let y = Math.ceil(view.y); y <= view.y + view.h - need.h; y += 4)
    for (let x = Math.ceil(view.x); x <= view.x + view.w - need.w; x += 4) {
      const d = Math.hypot(x - near.x, y - near.y);
      if (d < far && !taken.some((t) => hits({ x, y, ...need }, t, 4))) {
        best = { x, y };
        far = d;
      }
    }
  if (best) return best;
  const all = bounds(things, l);
  return all ? { x: all.x, y: all.y + all.h + 16 } : { x: 0, y: 0 };
}

const without = <T>(all: Record<string, T>, drop: (key: string) => boolean): Record<string, T> =>
  Object.fromEntries(Object.entries(all).filter(([key]) => !drop(key)));

/* These are under no heading any more. */
const unheaded = (l: Layout, ids: string[]): Layout => ({ ...l, heads: l.heads.map((h) => ({ ...h, ids: h.ids.filter((id) => !ids.includes(id)) })) });

/* Which versions aren't on, of the assets that have others there. */
function marked(things: Thing[], l: Layout): Layout {
  const entries = things.filter(isEntry);
  const on = new Set(entries.filter((e) => l.pos[e.id]).map(baseOf));
  return { ...l, off: Object.fromEntries(entries.filter((e) => on.has(baseOf(e)) && !l.pos[e.id]).map((e) => [e.id, true as const])) };
}

/* Put these on, in rows when there are several: around this place, or where there's room for them in the view. */
export function put(things: Thing[], l: Layout, list: Thing[], view: Box, wide: number, at?: Pos): Layout {
  const before = unheaded(
    { ...l, pos: without(l.pos, (id) => list.some((e) => e.id === id)) },
    list.map((e) => e.id),
  );
  const block = pack(
    list.map((thing) => ({ thing, tree: null })),
    wide,
  );
  const middle = at ?? { x: view.x + view.w / 2, y: view.y + view.h / 2 };
  const near = { x: Math.round(middle.x - block.w / 2), y: Math.round(middle.y - block.h / 2) };
  const corner = at ? near : freePlace(things, before, block, view, near);
  const pos = { ...before.pos, ...Object.fromEntries(list.map((e, n) => [e.id, { x: corner.x + block.at[n].x, y: corner.y + block.at[n].y }])) };
  return marked(things, { ...before, pos });
}

/* Put each of these exactly there. */
export const putAt = (things: Thing[], l: Layout, to: Record<string, Pos>): Layout =>
  marked(things, unheaded(forgotten({ ...l, pos: { ...l.pos, ...to } }, Object.keys(to)), Object.keys(to)));

export function takeOff(things: Thing[], l: Layout, ids: string[]): Layout {
  const next = ids.reduce((now, id) => shut(things, now, id), l);
  return marked(things, unheaded({ ...next, pos: without(next.pos, (id) => ids.includes(id)) }, ids));
}

/*
 * The layout for the game as it is now. One that's published takes the place of
 * the version it was, a new version goes beside the others, and what's gone is
 * forgotten. Nothing else goes on by itself.
 */
export function followed(things: Thing[], l: Layout, view: Box): Layout {
  const have = new Set(things.map((e) => e.id));
  const left: Record<string, Pos[]> = {};
  for (const [id, at] of Object.entries(l.pos)) if (!have.has(id)) (left[id.split("@")[0]] ??= []).push(at);
  const on = new Set(Object.keys(l.pos).map((id) => id.split("@")[0]));
  const swap = (ids: string[]) => [
    ...new Set(ids.flatMap((id) => (have.has(id) ? [id] : things.filter((e) => baseOf(e) === id.split("@")[0]).map((e) => e.id)))),
  ];
  const next: Layout = {
    ...l,
    pos: without(l.pos, (id) => !have.has(id)),
    off: without(l.off, (id) => !have.has(id)) as Record<string, true>,
    opened: without(l.opened, (path) => !path.split(IN).every((id) => id === REST || have.has(id))),
    heads: l.heads.map((h) => ({ ...h, ids: swap(h.ids) })),
  };
  for (const [base, versions] of Map.groupBy(things.filter(isEntry), baseOf)) {
    if (!on.has(base)) continue;
    const fresh = versions.filter((e) => !next.pos[e.id] && !next.off[e.id]);
    // The only one of it that was on is gone, so another takes its place.
    if (!fresh.length && !versions.some((e) => next.pos[e.id])) fresh.push(versions[0]);
    for (const e of fresh) {
      const beside = versions.find((o) => next.pos[o.id]);
      const near = beside && { x: next.pos[beside.id].x + beside.w + 10, y: next.pos[beside.id].y + beside.h - e.h };
      next.pos[e.id] = left[base]?.shift() ?? freePlace(things, next, { w: e.w, h: e.h + LABEL }, near ? around(near, view) : view, near ?? view);
    }
  }
  return roomy(things, marked(things, next));
}

/* As much room as the view has, around a place that may be out of sight. */
const around = (at: Pos, view: Box): Box => ({ x: at.x - view.w / 2, y: at.y - view.h / 2, w: view.w, h: view.h });

// ---------------------------------------------------------------- opening things

/*
 * Make room for the branches of an open one. All that's in their way moves down, with all that's below, so that it stays as it was to each other.
 * What stands on a backdrop or a scene goes along with that. `because` is the one whose opening it is, so that shutting that moves it all back.
 */
function roomFor(things: Thing[], l: Layout, e: Thing, because = e.id): Layout {
  const tree = treeOf(things, l, e);
  if (!tree) return l;
  const others = here(things, l).filter((o) => o.id !== e.id && !hits(bare(l, o), bare(l, e))); // but for what stands on this one
  const drops = here(things, l).filter((o) => o.id !== e.id && isUnder(o));
  if (drops.some((d) => hits(bare(l, e), bare(l, d)))) return l; // it's over the backdrop, as it is itself

  const bottom = l.pos[e.id].y + e.h;
  const heads = headsHere(things, l).map((h) => ({ id: h.id, box: { x: h.x, y: h.y, ...HEAD } }));
  const all = [
    ...others.map((o) => {
      const on = isUnder(o) ? undefined : drops.find((d) => hits(bare(l, o), bare(l, d)));
      return { id: o.id, on: on?.id, box: roomOf(things, l, o) };
    }),
    ...heads.map((h) => ({ ...h, on: undefined })),
  ];
  const free = all.filter((one) => !one.on);
  const going = new Set(free.filter(({ box }) => box.y >= bottom || hits(tree, box, 6)));
  let room = 0;
  for (let before = -1; before !== going.size;) {
    before = going.size;
    room = Math.max(0, ...[...going].filter(({ box }) => hits(tree, box, 6)).map(({ box }) => tree.y + tree.h + 10 - box.y));
    if (!room) return l;
    // What moves could land on something that it was above, so that goes too.
    const landed = [...going].map(({ box }) => ({ ...box, y: box.y + room }));
    for (const one of free) if (!going.has(one) && landed.some((box) => hits(box, one.box) && box.y - room <= one.box.y)) going.add(one);
  }
  const ids = new Set([...going].map((one) => one.id));
  return shifted(l, because, Object.fromEntries(all.filter((one) => ids.has(one.on ?? one.id)).map((one) => [one.id, room])));
}

const lower = (l: Layout, by: Record<string, number>): Layout => ({
  ...l,
  pos: Object.fromEntries(Object.entries(l.pos).map(([id, at]) => [id, by[id] ? { x: at.x, y: at.y + by[id] } : at])),
  heads: l.heads.map((h) => (by[h.id] ? { ...h, y: h.y + by[h.id] } : h)),
});

function shifted(l: Layout, because: string, by: Record<string, number>): Layout {
  const sum = { ...l.opened[because].moved };
  for (const [id, room] of Object.entries(by)) sum[id] = (sum[id] ?? 0) + room;
  return lower({ ...l, opened: { ...l.opened, [because]: { moved: sum } } }, by);
}

/* Room for every one that's open, for when what's in them has changed. Making room for one can put something in the way of another, so it goes on until it's done. */
export function roomy(things: Thing[], l: Layout): Layout {
  const open = here(things, l).filter((e) => l.opened[e.id]);
  let now = l;
  for (let n = 0; n < 8; n++) {
    const next = open.toSorted((a, b) => now.pos[a.id].y - now.pos[b.id].y).reduce((so, e) => roomFor(things, so, e), now);
    if (next === now) break;
    now = next;
  }
  return now;
}

/* What's open beside it stays open, so that two can be compared. */
export function openUp(things: Thing[], l: Layout, path: string): Layout {
  const root = thingAt(things, rootOf(path));
  if (l.opened[path] || !root || !l.pos[root.id]) return l;
  const next = { ...l, opened: { ...l.opened, [path]: { moved: {} } } };
  return roomy(things, roomFor(things, next, root, path));
}

/* Shut it and all that's open in it, and move back what made room. */
export function shut(things: Thing[], l: Layout, path: string): Layout {
  let next = l;
  for (const [one, { moved }] of Object.entries(l.opened))
    if (isWithin(one, path)) next = lower(next, Object.fromEntries(Object.entries(moved).map(([id, room]) => [id, -room])));
  const opened = without(next.opened, (one) => isWithin(one, path));
  return Object.keys(opened).length === Object.keys(l.opened).length ? l : roomy(things, { ...next, opened });
}

/* All that has to be open for this level to be the last that's seen. */
function openFor(things: Thing[], l: Layout, level: Level): string[] {
  const goes = ({ path, kind }: Node): string[] => {
    if (LEVELS.indexOf(levelOf(kind)) >= LEVELS.indexOf(level)) return [];
    const kids = kidsOf(things, path, l.mode);
    return kids.length ? [path, ...kids.flatMap(goes)] : [];
  };
  return here(things, l).flatMap((e) => goes(nodeAt(e.id, e)));
}

/* Have everything on the canvas open so far, and no farther. */
export function openTo(things: Thing[], l: Layout, level: Level): Layout {
  const closed = Object.keys(l.opened)
    .filter((path) => !isInside(path))
    .reduce((now, path) => shut(things, now, path), l);
  return roomy(things, { ...closed, opened: Object.fromEntries(openFor(things, l, level).map((path) => [path, { moved: {} }])) });
}

/* The levels that what's on the canvas can be opened to, and the one it is at, unless some of it is open farther than the rest. */
export function levelsOf(things: Thing[], l: Layout): { levels: Level[]; at: Level | null } {
  const on = here(things, l).filter((e) => countOf(things, e.id, l.mode));
  const first = Math.min(...on.map((e) => LEVELS.indexOf(levelOf(kindOf(e)))));
  const levels = on.length ? LEVELS.slice(first) : [];
  const seen = laid(things, l)
    .things.filter((one) => one.open)
    .map((one) => one.path)
    .toSorted()
    .join("\n");
  return { levels, at: levels.find((level) => openFor(things, l, level).toSorted().join("\n") === seen) ?? null };
}

/* These were moved by hand since, so they stay there when what they made room for is shut. */
export function forgotten(l: Layout, ids: string[]): Layout {
  const opened = Object.fromEntries(Object.entries(l.opened).map(([path, o]) => [path, { moved: without(o.moved, (id) => ids.includes(id)) }]));
  return { ...l, opened };
}

// ---------------------------------------------------------------- moving by hand

/* What was moved is there now. A heading takes all that's under it along, and goes along when all of that is moved. */
export function movedTo(things: Thing[], l: Layout, to: Record<string, Pos>): Layout {
  const pos = { ...l.pos };
  const shown = new Set(headsHere(things, l).map((h) => h.id));
  const heads = l.heads.map((h): Heading => {
    const at = to[h.id];
    const mine = h.ids.filter((id) => pos[id]);
    if (at) {
      for (const id of mine) if (!to[id]) pos[id] = { x: l.pos[id].x + at.x - h.x, y: l.pos[id].y + at.y - h.y };
      return { ...h, ...at };
    }
    if (!shown.has(h.id) || !mine.every((id) => to[id])) return h;
    const [first] = mine;
    return { ...h, x: h.x + to[first].x - l.pos[first].x, y: h.y + to[first].y - l.pos[first].y };
  });
  for (const [id, at] of Object.entries(to)) if (pos[id]) pos[id] = at;
  const by = [...Object.keys(to), ...heads.flatMap((h) => (to[h.id] ? h.ids : []))];
  return forgotten({ ...l, pos, heads }, by);
}

const NEAR = 40;

/* What was moved away from the others under its heading since `before` isn't under that any more. */
export function letGo(things: Thing[], l: Layout, before: Layout): Layout {
  const byId = new Map(here(things, l).map((e) => [e.id, e]));
  const isMoved = (id: string) => l.pos[id].x !== before.pos[id]?.x || l.pos[id].y !== before.pos[id]?.y;
  const gone = headsHere(things, l).flatMap((h) => {
    const [went, stayed] = [true, false].map((so) => h.ids.filter((id) => byId.has(id) && isMoved(id) === so));
    if (!stayed.length) return [];
    const boxes = [{ x: h.x, y: h.y, ...HEAD }, ...stayed.map((id) => roomOf(things, l, byId.get(id)!))];
    const [x, y] = [Math.min(...boxes.map((b) => b.x)), Math.min(...boxes.map((b) => b.y))];
    const all = { x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y };
    return went.filter((id) => !hits(bare(l, byId.get(id)!), all, NEAR));
  });
  return gone.length ? unheaded(l, gone) : l;
}
