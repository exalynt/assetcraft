/*
 * Where things are on the canvas. It's all in the game's own pixels, and none of
 * it knows about React or the page, so it can be tested by itself.
 */
import type { Asset, AssetType, Entry, Game, GameObject, Level, Ref, Scene, State, Stood, Thing } from "./types.ts";

export type Pos = { x: number; y: number };
export type Box = Pos & { w: number; h: number };
export type Heading = Pos & { id: string; name: string; type?: AssetType | Level; ids: string[] };
/* An open sprite sheet: how far under its sprite it is, and how much what's below moved to make room. */
export type Sheet = { dy: number; room: number };
/* What's sorted by: "collection", "object", "type", or "kind:level" for the groups whose kind is level. */
export type By = string;
export type Show = "all" | "working" | "published";

export type Layout = {
  pos: Record<string, Pos>;
  /* Taken off the canvas. Whatever isn't here is on it, so something new is too. */
  off: Record<string, true>;
  sheet: Record<string, Sheet>;
  heads: Heading[];
  /* Whether everything is still where Tidy put it. Then it's kept tidy as things change. */
  tidy: boolean;
  by: By;
  show: Show;
};

export const LABEL = 14; // the room for a name under each thing
export const HEAD: { w: number; h: number } = { w: 70, h: 14 };
export const SOUND = { w: 96, h: 22 };
const UNSIZED: [number, number] = [160, 90]; // a scene that doesn't say how big it is
const BIG = 400; // a picture larger than this isn't at its true size yet, so it's shown smaller
const ROWS: AssetType[] = ["sprite", "animation", "effect", "ui", "sfx", "music", "voice", "backdrop"];
export const TYPES: AssetType[] = ["sprite", "animation", "effect", "backdrop", "ui", "sfx", "music", "voice"];

export const empty = (by: By): Layout => ({ pos: {}, off: {}, sheet: {}, heads: [], tidy: true, by, show: "all" });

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
export const canPlay = (id: string): id is Ref => id.startsWith("scene:") || id.startsWith("object:");
export const isState = (s: Scene | State): s is State => "object" in s;

/* The states and the scenes, which are shown and played in the same way. */
export function scenesOf(game: Game): Stood[] {
  const assets = new Map(game.assets.map((a) => [a.id, a]));
  return [...game.states, ...game.scenes].map((scene) => {
    const [w, h] = scene.newest.size ?? UNSIZED;
    const all = [...(scene.newest.still ?? []), ...(scene.newest.script?.tracks ?? []), ...(scene.newest.script?.sounds ?? [])];
    const uses = [...new Set(all.map((t) => t.asset))].flatMap((id) => assets.get(id) ?? []);
    return { id: scene.ref, scene, w, h, working: uses.some((a) => a.working), published: uses.some((a) => a.items.some((i) => !i.draft)) };
  });
}

export const isScene = (e: Thing): e is Stood => "scene" in e;
export const isEntry = (e: Thing): e is Entry => !isScene(e);
export const nameOf = (e: Thing) => (isScene(e) ? e.scene.name : e.item.name);
/* What a thing is a version of. A scene has none, so it's only itself. */
export const baseOf = (e: Thing) => (isScene(e) ? e.id : e.asset.id);

export const moves = (e: Thing): e is Entry => !isScene(e) && !!e.item.picture && e.item.picture.steps.length > 0;
/* What other things are put on, to see them there. */
export function isUnder(e: Thing): boolean {
  if (isEntry(e)) return e.asset.type === "backdrop";
  return !isState(e.scene) || !!e.scene.newest.objects?.[0]?.shows.endsWith("/backdrop");
}

/* With "working", an asset that's being worked on has its published one beside its versions, to compare. */
export function isShown(e: Thing, show: Show): boolean {
  if (show === "all") return true;
  if (isScene(e)) return show === "working" ? e.working : e.published;
  return show === "working" ? e.asset.working : !e.item.draft;
}

export const here = <T extends Thing>(entries: T[], l: Layout): T[] => entries.filter((e) => !l.off[e.id] && l.pos[e.id] && isShown(e, l.show));

/* Every way there is to sort this game, with the one that says the most about it first. */
export function waysToSort(game: Game): { by: By; name: string }[] {
  const kinds = [...new Set(game.groups.map((g) => g.kind))];
  return [
    ...(game.collections.length > 1 ? [{ by: "collection", name: "Collection" }] : []),
    ...kinds.map((k) => ({ by: `kind:${k}`, name: k[0].toUpperCase() + k.slice(1) })),
    { by: "object", name: "Object" },
    { by: "type", name: "Type" },
    ...(game.collections.length === 1 ? [{ by: "collection", name: "Collection" }] : []),
  ];
}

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

export type Section = { id: string; name: string; level: Level; type?: AssetType; assets: Asset[]; scenes: (Scene | State)[] };

/* Everything under its headings: the scenes, then each object with its states, and then the assets. No ID has a colon, so none is used twice. */
export function sections(game: Game, by: By, names: Record<AssetType, string>): Section[] {
  const states = Map.groupBy(game.states, (s) => s.object);
  const each = game.objects.map((o): Section => ({ id: `:object/${o.id}`, name: o.name, level: "object", assets: [], scenes: states.get(o.id) ?? [] }));
  return [...scenesUnder(game, by), ...each, ...assetsUnder(game, by, names)];
}

/* A scene is under its collection, or the group that all it's about is in. When there's none, it's with the others like it. */
function scenesUnder(game: Game, by: By): Section[] {
  const kind = by.startsWith("kind:") ? by.slice(5) : null;
  const groups = new Map(game.objects.map((o) => [o.id, o.groups]));
  const all = (s: Scene, group: string) => aboutOf(game, s).length > 0 && aboutOf(game, s).every((o) => groups.get(o)?.includes(group));
  let found: { id: string; name: string; scenes: Scene[] }[] = [];
  if (kind) found = game.groups.filter((g) => g.kind === kind).map((g) => ({ id: g.id, name: g.name, scenes: game.scenes.filter((s) => all(s, g.id)) }));
  else if (by === "collection" && game.collections.length > 1)
    found = game.collections.map((c) => ({ id: c.id, name: c.name, scenes: game.scenes.filter((s) => s.collection === c.id) }));
  const placed = new Set(found.flatMap((s) => s.scenes));
  found.unshift({ id: "", name: "Scenes", scenes: game.scenes.filter((s) => !placed.has(s)) });
  return found.filter((s) => s.scenes.length).map((s) => ({ ...s, id: `:scene/${s.id}`, level: "scene", assets: [] }));
}

/* The assets of an object that's in two levels are under both, and what has none comes last. */
function assetsUnder(game: Game, by: By, names: Record<AssetType, string>): Section[] {
  const objects = new Map(game.objects.map((o) => [o.id, o]));
  const of = (id: string, name: string, has: (object: GameObject) => boolean): Section => ({
    ...{ id, name, level: "asset", scenes: [] },
    assets: game.assets.filter((a) => has(objects.get(a.object)!)),
  });
  let found: Section[];
  if (by === "type")
    found = TYPES.map((t) => ({ ...of(t, names[t], () => true), type: t })).map((s) => ({ ...s, assets: s.assets.filter((a) => a.type === s.type) }));
  else if (by === "object") found = game.objects.map((o) => of(o.id, o.name, (one) => one === o));
  else {
    const kind = by.startsWith("kind:") ? by.slice(5) : null;
    if (kind) found = game.groups.filter((g) => g.kind === kind).map((g) => of(g.id, g.name, (o) => o.groups.includes(g.id)));
    else found = game.collections.map((c) => of(c.id, c.name, (o) => o.collection === c.id));
    const inside = new Set(found.flatMap((s) => s.assets));
    found.push({ ...of("", kind ? `No ${kind}` : "No collection", () => true), assets: game.assets.filter((a) => !inside.has(a)) });
  }
  return found.filter((s) => s.assets.length).map((s) => ({ ...s, assets: inRows(s.assets) }));
}

const inRows = (assets: Asset[]) => ROWS.flatMap((t) => assets.filter((a) => a.type === t));

// ---------------------------------------------------------------- how much room they take

export const hits = (a: Box, b: Box, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;

const sheetSize = (e: Entry) => ({ w: e.item.picture!.cols * e.w, h: e.item.picture!.rows * e.h });

export function stripOf(l: Layout, e: Thing): Box | null {
  const open = l.sheet[e.id];
  const at = l.pos[e.id];
  return open && at && moves(e) ? { x: at.x, y: at.y + e.h + open.dy, ...sheetSize(e) } : null;
}

export function boxOf(l: Layout, e: Thing): Box {
  const at = l.pos[e.id];
  const strip = stripOf(l, e);
  return { ...at, w: strip ? Math.max(e.w, strip.w) : e.w, h: strip ? strip.y + strip.h - at.y : e.h + LABEL };
}

const headsHere = (entries: Thing[], l: Layout) => {
  const ids = new Set(here(entries, l).map((e) => e.id));
  return l.heads.filter((h) => h.ids.some((id) => ids.has(id)));
};
export { headsHere };

export function bounds(entries: Thing[], l: Layout, ids?: string[]): Box | null {
  const boxes = here(entries, l)
    .filter((e) => !ids || ids.includes(e.id))
    .map((e) => boxOf(l, e));
  if (!ids) boxes.push(...headsHere(entries, l).map((h) => ({ x: h.x, y: h.y, ...HEAD })));
  if (!boxes.length) return null;
  const x = Math.min(...boxes.map((b) => b.x));
  const y = Math.min(...boxes.map((b) => b.y));
  return { x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y };
}

// ---------------------------------------------------------------- tidy

/* About how wide its name is under it at 2x, the closest that names are shown at. */
const nameWidth = (e: Thing) => Math.ceil((30 + nameOf(e).length * 7 + (!isScene(e) && e.item.draft ? 42 : 0)) / 2);

/* Rows of things that stand on one line. Sounds start a row of their own, and so do backdrops and scenes. */
function pack(l: Layout, list: Thing[], x0: number, y0: number, wide: number) {
  const pos: Record<string, Pos> = {};
  let y = y0;
  let x = 0;
  let last = "";
  let row: { e: Thing; x: number }[] = [];
  const flush = () => {
    const up = Math.max(...row.map((r) => r.e.h));
    const down = Math.max(...row.map((r) => (l.sheet[r.e.id] && moves(r.e) ? sheetSize(r.e).h + LABEL : 0)));
    for (const r of row) pos[r.e.id] = { x: x0 + r.x, y: y + up - r.e.h };
    y += up + down + LABEL + 6;
    row = [];
    x = 0;
  };
  for (const e of list) {
    const open = !!l.sheet[e.id];
    const w = open && moves(e) ? Math.max(e.w, sheetSize(e).w) : e.w;
    const cell = Math.max(w, nameWidth(e));
    const kind = isScene(e) ? "scene" : e.item.sound ? "sound" : e.asset.type === "backdrop" ? "backdrop" : "picture";
    if (row.length && (x + cell > wide || kind !== last)) flush();
    last = kind;
    row.push({ e, x: x + (open ? 0 : Math.floor((cell - e.w) / 2)) });
    x += cell + 10;
  }
  if (row.length) flush();
  return { pos, y };
}

/* Everything that's on, under the headings it's sorted by. Something under two of them goes under the first. */
export function tidied(entries: Thing[], l: Layout, parts: Section[], wide: number): Layout {
  const on = entries.filter((e) => !l.off[e.id] && isShown(e, l.show));
  const byBase = Map.groupBy(on, baseOf);
  const sheet = Object.fromEntries(Object.keys(l.sheet).map((id) => [id, { dy: LABEL, room: 0 }]));
  const next: Layout = { ...l, sheet, pos: { ...l.pos }, heads: [], tidy: true };
  const done = new Set<string>();
  let y = 0;
  for (const part of parts) {
    const mine = [...part.assets.map((a) => a.id), ...part.scenes.map((s) => s.ref)].filter((id) => !done.has(id));
    const list = mine.flatMap((id) => byBase.get(id) ?? []);
    mine.forEach((id) => done.add(id));
    if (!list.length) continue;
    // An object's states are under its name too, so its assets say that they're those.
    const name = part.level === "asset" && !part.type ? `${part.name} assets` : part.name;
    const type = part.type ?? (part.level === "asset" ? undefined : part.level);
    next.heads.push({ id: `heading:${part.id}`, name, type, x: 0, y, ids: list.map((e) => e.id) });
    const out = pack(next, list, 0, y + 18, wide);
    Object.assign(next.pos, out.pos);
    y = out.y + 8;
  }
  return next;
}

// ---------------------------------------------------------------- putting one more on

/* The empty place nearest to where it's wanted, inside the view, or else below everything. */
export function freePlace(entries: Thing[], l: Layout, e: Thing, view: Box, near: Pos): Pos {
  const taken: Box[] = here(entries, l)
    .filter((o) => o.id !== e.id)
    .map((o) => boxOf(l, o));
  taken.push(...headsHere(entries, l).map((h) => ({ x: h.x, y: h.y, ...HEAD })));
  const need = { w: e.w, h: e.h + LABEL };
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
  const all = bounds(entries, l);
  return all ? { x: all.x, y: all.y + all.h + 10 } : { x: 0, y: 0 };
}

/*
 * The layout for the game as it is now. One that's published takes the place of
 * the version it was, a new version goes beside the others, and what's gone is
 * forgotten.
 */
export function followed(entries: Thing[], l: Layout, view: Box): Layout {
  const have = new Set(entries.map((e) => e.id));
  const left: Record<string, Pos[]> = {};
  for (const [id, at] of Object.entries(l.pos)) if (!have.has(id) && !l.off[id]) (left[id.split("@")[0]] ??= []).push(at);
  const keep = <T>(all: Record<string, T>) => Object.fromEntries(Object.entries(all).filter(([id]) => have.has(id)));
  const swap = (ids: string[]) => [
    ...new Set(ids.flatMap((id) => (have.has(id) ? [id] : entries.filter((e) => baseOf(e) === id.split("@")[0]).map((e) => e.id)))),
  ];
  const next: Layout = { ...l, pos: keep(l.pos), off: keep(l.off), sheet: keep(l.sheet), heads: l.heads.map((h) => ({ ...h, ids: swap(h.ids) })) };
  for (const e of entries) {
    if (next.pos[e.id] || next.off[e.id]) continue;
    const beside = entries.find((o) => baseOf(o) === baseOf(e) && next.pos[o.id] && !next.off[o.id]);
    const middle = { x: view.x + (view.w - e.w) / 2, y: view.y + (view.h - e.h) / 2 };
    const near = beside ? { x: next.pos[beside.id].x + beside.w + 10, y: next.pos[beside.id].y + beside.h - e.h } : middle;
    next.pos[e.id] = left[baseOf(e)]?.shift() ?? freePlace(entries, next, e, beside ? around(near, view) : view, near);
  }
  return next;
}

/* As much room as the view has, around a place that may be out of sight. */
const around = (at: Pos, view: Box): Box => ({ x: at.x - view.w / 2, y: at.y - view.h / 2, w: view.w, h: view.h });

// ---------------------------------------------------------------- sprite sheets

/* Open its sheet under it. What's below makes room, but what stands on a backdrop or a scene stays on it. */
export function openSheet(entries: Thing[], l: Layout, e: Entry): Layout {
  const at = l.pos[e.id];
  const under = at.y + e.h;
  const others = here(entries, l).filter((o) => o.id !== e.id);
  const strips = others.map((o) => stripOf(l, o)).filter((s) => !!s);
  let sheet: Box = { x: at.x, y: under + LABEL, ...sheetSize(e) };
  for (let n = 0; n < 40; n++) {
    const hit = strips.find((s) => hits(sheet, s, 2));
    if (!hit) break;
    sheet = { ...sheet, y: hit.y + hit.h + 6 };
  }
  const bare = (o: Thing): Box => ({ ...l.pos[o.id], w: o.w, h: o.h });
  const drops = others.filter(isUnder);
  const stays = (o: Thing) => l.pos[o.id].y < under || drops.some((d) => d !== o && l.pos[d.id].y < under && hits(bare(o), bare(d)));
  const below = others.filter((o) => !stays(o));
  const heads = headsHere(entries, l).filter((h) => h.y >= under);
  const tops = [
    ...below.filter((o) => hits(sheet, boxOf(l, o), 6)).map((o) => l.pos[o.id].y),
    ...heads.filter((h) => hits(sheet, { x: h.x, y: h.y, ...HEAD }, 6)).map((h) => h.y),
  ];
  const onDrop = drops.some((d) => hits(bare(e), bare(d)));
  const room = onDrop || !tops.length ? 0 : Math.max(0, sheet.y + sheet.h + 10 - Math.min(...tops));
  const pos = { ...l.pos };
  if (room) for (const o of below) pos[o.id] = { x: pos[o.id].x, y: pos[o.id].y + room };
  return {
    ...l,
    pos,
    heads: l.heads.map((h) => (room && heads.includes(h) ? { ...h, y: h.y + room } : h)),
    sheet: { ...l.sheet, [e.id]: { dy: sheet.y - under, room } },
  };
}

export function shutSheet(entries: Thing[], l: Layout, e: Entry): Layout {
  const { room } = l.sheet[e.id];
  const from = l.pos[e.id].y + e.h + room;
  const sheet = { ...l.sheet };
  delete sheet[e.id];
  if (!room) return { ...l, sheet };
  const pos = { ...l.pos };
  for (const o of here(entries, l)) if (o !== e && pos[o.id].y >= from) pos[o.id] = { x: pos[o.id].x, y: pos[o.id].y - room };
  return { ...l, pos, sheet, heads: l.heads.map((h) => (h.y >= from ? { ...h, y: h.y - room } : h)) };
}
