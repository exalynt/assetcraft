/*
 * Where things are on the canvas. It's all in the game's own pixels, and none of
 * it knows about React or the page, so it can be tested by itself.
 *
 * What's put on the canvas has a place there. Any of it can be opened, to show what it's made of in a frame
 * under it: a scene its objects, an object its states and assets, a state its pieces, and an animation its frames.
 * What's in a frame can be opened too. It has no place of its own, so the same thing can be in several.
 */
import type { Entry, Game, Mode, Lead, Ref, Scene, State, Stood, Thing, Whole } from "./types.ts";
import type { Lined } from "./tree.ts";

export type Pos = { x: number; y: number };
export type Size = { w: number; h: number };
export type Box = Pos & Size;
export type Heading = Pos & { id: string; name: string; type?: "scene" | "object"; ids: string[] };
/* An open one: how far under it its frame is, and how far down it moved what was in the way. */
export type Opened = { dy: number; moved: Record<string, number> };
/* What the objects are grouped by: nothing, "collection", or "kind:level" for the groups whose kind is level. */
export type By = string;
export type Show = "all" | "drafts" | "published";

export type Layout = {
  /* Where each thing is. Whatever isn't here isn't on the canvas. */
  pos: Record<string, Pos>;
  /* The versions that aren't on it, of an asset that has others there. One in neither is new, and goes beside those. */
  off: Record<string, true>;
  /* By the thing's path: its ID, after those of all that it's in. */
  opened: Record<string, Opened>;
  /* Only Tidy makes these. */
  heads: Heading[];
  by: By;
  show: Show;
};

export const LABEL = 14; // the room for a name under each thing
export const NAME = 26; // the same in a frame, where names are shown from 1x
export const HEAD: Size = { w: 70, h: 14 };
export const SOUND: Size = { w: 96, h: 22 };
export const TILE = 38; // one of the few assets that stand for an object without a look of its own
const PAD = 10; // around what's in a frame
const UNSIZED: [number, number] = [160, 90]; // a scene that doesn't say how big it is
const BIG = 400; // a picture larger than this isn't at its true size yet, so it's shown smaller

export const empty = (by: By = ""): Layout => ({ pos: {}, off: {}, opened: {}, heads: [], by, show: "all" });

/* A thing in a frame goes by its path, which starts with what's on the canvas itself. */
const IN = ">";
export const pathIn = (path: string, id: string) => `${path}${IN}${id}`;
export const idAt = (path: string) => path.slice(path.lastIndexOf(IN) + 1);
export const rootOf = (path: string) => path.split(IN)[0];
export const isInside = (path: string) => path.includes(IN);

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
    return { id: scene.ref, scene, w, h, hasDrafts: uses.some((a) => a.hasDrafts), published: uses.some((a) => a.items.some((i) => !i.draft)) };
  });
}

/* The objects that there's anything of here. Each looks like its first state, or else its sprite, or else a few of its assets. */
export function wholesOf(game: Game, entries: Entry[], scenes: Stood[]): Whole[] {
  return game.objects.flatMap((object) => {
    const mine = entries.filter((e) => e.object === object);
    const states = scenes.filter((s) => isState(s.scene) && s.scene.object === object.id);
    if (!mine.length && !states.length) return [];
    const lead = { newest: leadOf(mine, states, "newest"), published: leadOf(mine, states, "published") };
    const [a, b] = [sizeOf(lead.newest), sizeOf(lead.published)];
    const about = { hasDrafts: mine.some((e) => e.item.draft), published: mine.some((e) => !e.item.draft) };
    return [{ id: `object:${object.id}`, object, lead, w: Math.max(a.w, b.w), h: Math.max(a.h, b.h), ...about }];
  });
}

const LOOKS = ["sprite", "backdrop", "animation"] as const;

function leadOf(entries: Entry[], states: Stood[], mode: Mode): Lead {
  const state = states.find((s) => mode === "newest" || s.published);
  if (state) return state;
  const one = [...Map.groupBy(entries, (e) => e.asset).values()].flatMap((versions) => versionFor(versions, mode) ?? []);
  return LOOKS.map((t) => one.find((e) => e.asset.type === t)).find((e) => !!e) ?? one.slice(0, 4);
}

export function sizeOf(lead: Lead): Size {
  if (!Array.isArray(lead)) return { w: lead.w, h: lead.h };
  return { w: lead.length > 1 ? 2 * TILE : TILE, h: lead.length > 2 ? 2 * TILE : TILE };
}

/* The one of these versions that a state or a scene would show. */
const versionFor = (versions: Entry[], mode: Mode) =>
  mode === "published" ? versions.find((e) => !e.item.draft) : (versions.find((e) => e.item.draft) ?? versions[0]);
export const modeFor = (show: Show): Mode => (show === "published" ? "published" : "newest");

export const isScene = (e: Thing): e is Stood => "scene" in e;
export const isEntry = (e: Thing): e is Entry => "item" in e;
export const isWhole = (e: Thing): e is Whole => "lead" in e;
/* In its object's frame, a state goes by its name without that object's. */
export const shortOf = (e: Thing) => (isScene(e) && isState(e.scene) ? e.scene.short : nameOf(e));
export const nameOf = (e: Thing) => (isScene(e) ? e.scene.name : isWhole(e) ? e.object.name : e.item.name);
/* What a thing is a version of. Only an asset has versions, so the others are only themselves. */
export const baseOf = (e: Thing) => (isEntry(e) ? e.asset.id : e.id);

export const moves = (e: Thing): e is Entry => isEntry(e) && !!e.item.picture && e.item.picture.steps.length > 0;
/* What other things are put on, to see them there. */
export function isUnder(e: Thing): boolean {
  if (isEntry(e)) return e.asset.type === "backdrop";
  if (isWhole(e)) return !Array.isArray(e.lead.newest) && isUnder(e.lead.newest);
  return !isState(e.scene) || !!e.scene.newest.objects?.[0]?.shows.endsWith("/backdrop");
}

/* With "drafts", an asset that has any has its published one beside them, to compare. */
export function isShown(e: Thing, show: Show): boolean {
  if (show === "all") return true;
  if (isEntry(e)) return show === "drafts" ? e.asset.hasDrafts : !e.item.draft;
  return show === "drafts" ? e.hasDrafts : e.published;
}

export const here = <T extends Thing>(things: T[], l: Layout): T[] => things.filter((e) => l.pos[e.id] && isShown(e, l.show));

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

/* The things that this one is put together from, one level down. An animation has frames, which are no things. */
export function partsOf(things: Thing[], e: Thing, show: Show): Thing[] {
  const { byId, versions, states, assets } = indexOf(things);
  if (isEntry(e)) return [];
  if (isWhole(e)) {
    const mine = states.get(e.object.id) ?? [];
    // What's in one of its states is found there.
    const inState = new Set(mine.flatMap((s) => piecesOf(s.scene)));
    const rest = (assets.get(e.object.id) ?? []).filter((a) => !inState.has(`object:${a.asset.object}#${a.asset.name}`));
    return [...mine, ...rest].filter((p) => isShown(p, show));
  }
  if (isState(e.scene)) return [...new Set(piecesOf(e.scene))].flatMap((ref) => versionFor(versions.get(ref) ?? [], modeFor(show)) ?? []);
  return e.scene.uses.flatMap((o) => byId.get(`object:${o}`) ?? []).filter((p) => isShown(p, show));
}
const piecesOf = (s: Scene | State) => (isState(s) ? s.pieces.map((p) => p.shows) : []);

/* How many things or frames it opens to. With none, it can't be opened. */
export const countOf = (things: Thing[], e: Thing, show: Show) => (moves(e) ? e.item.picture!.steps.length : partsOf(things, e, show).length);

/* What's in the frame of an open one. Places are from the frame's own corner. */
type Inner = Size & { parts: (Pos & Held)[]; sheet: Entry | null };
type Held = { thing: Thing; path: string; inner: Inner | null };

function innerOf(things: Thing[], l: Layout, path: string, e: Thing): Inner | null {
  if (!l.opened[path]) return null;
  if (moves(e)) return { w: e.item.picture!.cols * e.w, h: e.item.picture!.rows * e.h, parts: [], sheet: e };
  const held = partsOf(things, e, l.show).map((thing): Held => {
    const at = pathIn(path, thing.id);
    return { thing, path: at, inner: innerOf(things, l, at, thing) };
  });
  if (!held.length) return null;
  const { at, w, h } = pack(held, wideFor(held), true);
  return { w: w + 2 * PAD, h: h + 2 * PAD, parts: held.map((one, n) => ({ ...one, x: at[n].x + PAD, y: at[n].y + PAD })), sheet: null };
}

export type Laid = Box & { path: string; thing: Thing; depth: number };
/* The frame of an open one, by that one's path. `up` is how far under it the frame is, and `at` where the line between them goes, from the frame's side. */
export type Frame = Box & { path: string; depth: number; sheet: Entry | null; up: number; at: number };
type All = { things: Laid[]; frames: Frame[]; paths: Map<string, string> };

let last: { things: Thing[]; layout: Layout; all: All } | null = null;

/* Everything that's seen on the canvas and where, with what's in frames. `paths` finds a thing by its ID, by itself before in a frame. */
export function laid(things: Thing[], l: Layout): All {
  if (last?.things === things && last.layout === l) return last.all;
  const all: All = { things: [], frames: [], paths: new Map() };
  const lay = (e: Thing, path: string, at: Pos, inner: Inner | null, dy: number, depth: number) => {
    all.things.push({ ...at, w: e.w, h: e.h, path, thing: e, depth });
    if (!inner) return;
    const corner = { x: at.x, y: at.y + e.h + dy };
    all.frames.push({ ...corner, w: inner.w, h: inner.h, path, depth, sheet: inner.sheet, up: dy, at: Math.min(e.w, inner.w) / 2 });
    for (const p of inner.parts) lay(p.thing, p.path, { x: corner.x + p.x, y: corner.y + p.y }, p.inner, NAME, depth + 1);
  };
  for (const e of here(things, l)) lay(e, e.id, l.pos[e.id], innerOf(things, l, e.id, e), l.opened[e.id]?.dy ?? LABEL, 0);
  for (const one of all.things.toSorted((a, b) => a.depth - b.depth)) if (!all.paths.has(one.thing.id)) all.paths.set(one.thing.id, one.path);
  last = { things, layout: l, all };
  return all;
}

// ---------------------------------------------------------------- how much room they take

export const hits = (a: Box, b: Box, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;

const bare = (l: Layout, e: Thing): Box => ({ ...l.pos[e.id], w: e.w, h: e.h });
const named = (l: Layout, e: Thing): Box => ({ ...l.pos[e.id], w: e.w, h: e.h + LABEL });

/* Its frame, or null when it isn't open. */
export const frameOf = (things: Thing[], l: Layout, e: Thing): Box | null => {
  const inner = l.pos[e.id] && innerOf(things, l, e.id, e);
  return inner ? { x: l.pos[e.id].x, y: l.pos[e.id].y + e.h + l.opened[e.id].dy, w: inner.w, h: inner.h } : null;
};

export function headsHere(things: Thing[], l: Layout): Heading[] {
  const ids = new Set(here(things, l).map((e) => e.id));
  return l.heads.filter((h) => h.ids.some((id) => ids.has(id)));
}

/* The room that all of it takes, or only what's at these paths, each with its frame. */
export function bounds(things: Thing[], l: Layout, paths?: string[]): Box | null {
  const all = laid(things, l);
  const wanted = (one: { path: string }) => !paths || paths.includes(one.path);
  const boxes: Box[] = [...all.things.filter(wanted).map((one) => ({ ...one, h: one.h + LABEL })), ...all.frames.filter(wanted)];
  if (!paths) boxes.push(...headsHere(things, l).map((h) => ({ x: h.x, y: h.y, ...HEAD })));
  if (!boxes.length) return null;
  const x = Math.min(...boxes.map((b) => b.x));
  const y = Math.min(...boxes.map((b) => b.y));
  return { x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y };
}

// ---------------------------------------------------------------- in rows

/* About how wide its name is under it, with the button that opens it. By itself that's at 2x, the closest that names are shown at, and in a frame at 1x. */
const nameWidth = (e: Thing, inside: boolean) =>
  Math.ceil((64 + (inside ? shortOf(e) : nameOf(e)).length * 7 + (isEntry(e) && e.item.draft ? 42 : 0)) / (inside ? 1 : 2));
type Packed = Pick<Held, "thing" | "inner">;
const cellOf = ({ thing, inner }: Packed, inside: boolean) => Math.max(thing.w, inner?.w ?? 0, nameWidth(thing, inside));

/* About as wide as it's high, but for what's wider by itself. */
const wideFor = (held: Held[]) =>
  Math.min(
    900,
    Math.max(260, Math.ceil(1.4 * Math.sqrt(held.reduce((sum, one) => sum + (cellOf(one, true) + 10) * (one.thing.h + (one.inner?.h ?? 0) + 34), 0)))),
  );

/* Rows of things that stand on one line. Sounds start a row of their own, and so do backdrops, scenes and objects. */
function pack(list: Packed[], wide: number, inside = false): Size & { at: Pos[] } {
  const under = inside ? NAME : LABEL;
  const at: Pos[] = [];
  let [x, y, w] = [0, 0, 0];
  let kindBefore = "";
  let row: { n: number; x: number }[] = [];
  const flush = () => {
    const up = Math.max(...row.map((r) => list[r.n].thing.h));
    const down = Math.max(...row.map((r) => (list[r.n].inner ? list[r.n].inner!.h + under : 0)));
    for (const r of row) at[r.n] = { x: r.x, y: y + up - list[r.n].thing.h };
    y += up + down + under + 6;
    row = [];
    x = 0;
  };
  for (const [n, one] of list.entries()) {
    const e = one.thing;
    const cell = cellOf(one, inside);
    const kind = isScene(e) ? "scene" : isWhole(e) ? "object" : e.item.sound ? "sound" : e.asset.type === "backdrop" ? "backdrop" : "picture";
    if (row.length && (x + cell > wide || kind !== kindBefore)) flush();
    kindBefore = kind;
    row.push({ n, x: x + (one.inner ? 0 : Math.floor((cell - e.w) / 2)) });
    x += cell + 10;
    w = Math.max(w, x - 10);
  }
  if (row.length) flush();
  return { at, w, h: Math.max(0, y - 6) };
}

/* Everything that's on, under headings. Something under two of them goes under the first, and what isn't shown now goes below it all. */
export function tidied(things: Thing[], l: Layout, parts: Lined[], wide: number): Layout {
  const opened = Object.fromEntries(Object.keys(l.opened).map((path) => [path, { dy: LABEL, moved: {} }]));
  const next: Layout = { ...l, opened, pos: { ...l.pos }, heads: [] };
  const on = things.filter((e) => l.pos[e.id]);
  const byBase = Map.groupBy(on, baseOf);
  const hold = (thing: Thing) => ({ thing, inner: innerOf(things, next, thing.id, thing) });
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
    const list = bases.flatMap((id) => byBase.get(id) ?? []).filter((e) => !done.has(e) && isShown(e, l.show));
    if (!list.length) continue;
    next.heads.push({ ...head, id: `heading:${head.id}`, x: 0, y, ids: list.map((e) => e.id) });
    y += 18;
    line(list);
  }
  line(on.filter((e) => !done.has(e)));
  return next;
}

// ---------------------------------------------------------------- putting things on, and taking them off

/* The empty place nearest to where it's wanted, inside the view, or else below everything. */
export function freePlace(things: Thing[], l: Layout, need: Size, view: Box, near: Pos): Pos {
  const taken: Box[] = here(things, l).flatMap((o) => [named(l, o), frameOf(things, l, o) ?? []].flat());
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

/* Which versions aren't on, of the assets that have others there. */
function marked(things: Thing[], l: Layout): Layout {
  const entries = things.filter(isEntry);
  const on = new Set(entries.filter((e) => l.pos[e.id]).map(baseOf));
  return { ...l, off: Object.fromEntries(entries.filter((e) => on.has(baseOf(e)) && !l.pos[e.id]).map((e) => [e.id, true as const])) };
}

/* Put these on, in rows when there are several: around this place, or where there's room for them in the view. */
export function put(things: Thing[], l: Layout, list: Thing[], view: Box, wide: number, at?: Pos): Layout {
  const before = { ...l, pos: without(l.pos, (id) => list.some((e) => e.id === id)) };
  const block = pack(
    list.map((thing) => ({ thing, inner: null })),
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
  marked(things, forgotten({ ...l, pos: { ...l.pos, ...to } }, Object.keys(to)));

export function takeOff(things: Thing[], l: Layout, ids: string[]): Layout {
  const next = ids.reduce((now, id) => shut(things, now, id), l);
  return marked(things, { ...next, pos: without(next.pos, (id) => ids.includes(id)) });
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
    opened: without(l.opened, (path) => !path.split(IN).every((id) => have.has(id))),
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
 * Make room for the frame of an open one. All that's in its way moves down, with all that's below, so that it stays as it was to each other. A frame
 * that's in the way only goes farther from what it's of. What stands on a backdrop or a scene goes along with that. `because` is the one whose
 * opening it is, so that shutting that moves it all back.
 */
function roomFor(things: Thing[], l: Layout, e: Thing, because = e.id): Layout {
  const frame = frameOf(things, l, e);
  if (!frame) return l;
  const others = here(things, l).filter((o) => o.id !== e.id);
  const drops = others.filter(isUnder);
  if (drops.some((d) => hits(bare(l, e), bare(l, d)))) return l; // it's over the backdrop, as it is itself

  const below = (b: Box) => b.y >= frame.y || hits(frame, b, 6);
  const goes = (o: Thing): boolean => {
    if (hits(bare(l, o), bare(l, e))) return false; // it stands on this one
    const drop = !isUnder(o) && drops.find((d) => hits(bare(l, o), bare(l, d)));
    return drop ? goes(drop) : below(named(l, o));
  };
  const gone = others.filter(goes).map((o) => ({ id: o.id, box: named(l, o) }));
  const stretched = others.flatMap((o) => {
    const box = goes(o) ? null : frameOf(things, l, o);
    return box && below(box) ? [{ id: FRAME + o.id, box }] : [];
  });
  const heads = headsHere(things, l).map((h) => ({ id: h.id, box: { x: h.x, y: h.y, ...HEAD } }));
  const all = [...gone, ...stretched, ...heads.filter((h) => below(h.box))];
  const room = Math.max(0, ...all.filter((one) => hits(frame, one.box, 6)).map((one) => frame.y + frame.h + 10 - one.box.y));
  return room ? shifted(l, because, Object.fromEntries(all.map((one) => [one.id, room]))) : l;
}

/* A frame that moves down without what it's of goes by this and that one's ID. */
const FRAME = "frame:";

const lower = (l: Layout, by: Record<string, number>): Layout => ({
  ...l,
  pos: Object.fromEntries(Object.entries(l.pos).map(([id, at]) => [id, by[id] ? { x: at.x, y: at.y + by[id] } : at])),
  heads: l.heads.map((h) => (by[h.id] ? { ...h, y: h.y + by[h.id] } : h)),
  opened: Object.fromEntries(Object.entries(l.opened).map(([path, o]) => [path, by[FRAME + path] ? { ...o, dy: o.dy + by[FRAME + path] } : o])),
});

function shifted(l: Layout, because: string, by: Record<string, number>): Layout {
  const { dy, moved } = l.opened[because];
  const sum = { ...moved };
  for (const [id, room] of Object.entries(by)) sum[id] = (sum[id] ?? 0) + room;
  return lower({ ...l, opened: { ...l.opened, [because]: { dy, moved: sum } } }, by);
}

/* Room for every frame, for when what's in them has changed. Making room for one can put something in the way of another, so it goes on until it's done. */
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

export function openUp(things: Thing[], l: Layout, path: string): Layout {
  const root = thingAt(things, rootOf(path));
  if (l.opened[path] || !root || !l.pos[root.id]) return l;
  const next = { ...l, opened: { ...l.opened, [path]: { dy: LABEL, moved: {} } } };
  return roomy(things, roomFor(things, isInside(path) ? next : clearOfFrames(things, next, root), root, path));
}

/* A frame that opens goes under those of others in its row, instead of moving them. */
function clearOfFrames(things: Thing[], l: Layout, e: Thing): Layout {
  let frame = frameOf(things, l, e);
  if (!frame) return l;
  const under = l.pos[e.id].y + e.h;
  const frames = here(things, l).flatMap((o) => (o.id !== e.id && l.pos[o.id].y < under && frameOf(things, l, o)) || []);
  for (const f of frames.toSorted((a, b) => a.y - b.y)) if (hits(frame, f, 2)) frame = { ...frame, y: f.y + f.h + LABEL };
  return { ...l, opened: { ...l.opened, [e.id]: { ...l.opened[e.id], dy: frame.y - under } } };
}

/* Shut it and all that's open in it, and move back what made room. */
export function shut(things: Thing[], l: Layout, path: string): Layout {
  const mine = (one: string) => one === path || one.startsWith(path + IN);
  let next = l;
  for (const [one, { moved }] of Object.entries(l.opened))
    if (mine(one)) next = lower(next, Object.fromEntries(Object.entries(moved).map(([id, room]) => [id, -room])));
  return next === l ? l : roomy(things, { ...next, opened: without(next.opened, mine) });
}

/* These were moved by hand since, so they stay there when what they made room for is shut. */
export function forgotten(l: Layout, ids: string[]): Layout {
  const opened = Object.fromEntries(Object.entries(l.opened).map(([path, o]) => [path, { ...o, moved: without(o.moved, (id) => ids.includes(id)) }]));
  return { ...l, opened };
}
