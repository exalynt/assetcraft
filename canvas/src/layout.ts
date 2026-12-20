/*
 * Where things are on the canvas. It's all in the game's own pixels, and none of
 * it knows about React or the page, so it can be tested by itself.
 */
import type { Asset, AssetType, Entry, Game, Scene, Wanted } from "./types.ts";

export type Pos = { x: number; y: number };
export type Box = Pos & { w: number; h: number };
export type Heading = Pos & { id: string; name: string; type?: AssetType; ids: string[] };
/* An open sprite sheet: how far under its sprite it is, and how much what's below moved to make room. */
export type Sheet = { dy: number; room: number };
/* What's sorted by: "collection", "object", "type", or "kind:level" for the groups whose kind is level. */
export type By = string;
export type Show = "all" | "working" | "settled";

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

export const moves = (e: Entry) => !!e.item.picture && e.item.picture.steps.length > 0;

/* With "working", an asset that's being worked on has its accepted one beside its versions, to compare. */
export const isShown = (e: Entry, show: Show) => show === "all" || (show === "working" ? e.asset.working : !e.item.draft);

export const here = (entries: Entry[], l: Layout) => entries.filter((e) => !l.off[e.id] && l.pos[e.id] && isShown(e, l.show));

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

/* The scenes that are looked for, by their ID, their name and what's said of them, and by whoever is in them. */
export function scenesFor(game: Game, query: string, only: Wanted[]): Scene[] {
  if (only.length && !only.includes("scene")) return [];
  const names = new Map(game.objects.map((o) => [o.id, o.name]));
  const within = (s: Scene) => game.collections.find((c) => c.id === s.collection)?.name;
  return game.scenes.filter((s) => said(query, [s.id, s.name, s.description, "scenes", within(s), ...s.uses.flatMap((o) => [o, names.get(o)])]));
}

export type Section = { id: string; name: string; type?: AssetType; assets: Asset[] };

/* The assets under their headings. One in two levels is under both, and what has none comes last. */
export function sections(game: Game, by: By, names: Record<AssetType, string>): Section[] {
  const objects = new Map(game.objects.map((o) => [o.id, o]));
  const rest = (name: string, inside: Set<Asset>) => ({ id: "", name, assets: game.assets.filter((a) => !inside.has(a)) });
  let found: Section[];
  if (by === "type") found = TYPES.map((t) => ({ id: t, name: names[t], type: t, assets: game.assets.filter((a) => a.type === t) }));
  else if (by === "object") found = game.objects.map((o) => ({ id: o.id, name: o.name, assets: game.assets.filter((a) => a.object === o.id) }));
  else {
    const kind = by.startsWith("kind:") ? by.slice(5) : null;
    found = kind
      ? game.groups
          .filter((g) => g.kind === kind)
          .map((g) => ({ id: g.id, name: g.name, assets: game.assets.filter((a) => objects.get(a.object)!.groups.includes(g.id)) }))
      : game.collections.map((c) => ({ id: c.id, name: c.name, assets: game.assets.filter((a) => objects.get(a.object)!.collection === c.id) }));
    found.push(rest(kind ? `No ${kind}` : "No collection", new Set(found.flatMap((s) => s.assets))));
  }
  return found.filter((s) => s.assets.length).map((s) => ({ ...s, assets: inRows(s.assets) }));
}

const inRows = (assets: Asset[]) => ROWS.flatMap((t) => assets.filter((a) => a.type === t));

// ---------------------------------------------------------------- how much room they take

export const hits = (a: Box, b: Box, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;

const sheetSize = (e: Entry) => ({ w: e.item.picture!.cols * e.w, h: e.item.picture!.rows * e.h });

export function stripOf(l: Layout, e: Entry): Box | null {
  const open = l.sheet[e.id];
  const at = l.pos[e.id];
  return open && at && moves(e) ? { x: at.x, y: at.y + e.h + open.dy, ...sheetSize(e) } : null;
}

export function boxOf(l: Layout, e: Entry): Box {
  const at = l.pos[e.id];
  const strip = stripOf(l, e);
  return { ...at, w: strip ? Math.max(e.w, strip.w) : e.w, h: strip ? strip.y + strip.h - at.y : e.h + LABEL };
}

const headsHere = (entries: Entry[], l: Layout) => {
  const ids = new Set(here(entries, l).map((e) => e.id));
  return l.heads.filter((h) => h.ids.some((id) => ids.has(id)));
};
export { headsHere };

export function bounds(entries: Entry[], l: Layout, ids?: string[]): Box | null {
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
const nameWidth = (e: Entry) => Math.ceil((30 + e.item.name.length * 7 + (e.item.draft ? 42 : 0)) / 2);

/* Rows of things that stand on one line. Sounds start a row of their own, and so do backdrops. */
function pack(l: Layout, list: Entry[], x0: number, y0: number, wide: number) {
  const pos: Record<string, Pos> = {};
  let y = y0;
  let x = 0;
  let last = "";
  let row: { e: Entry; x: number }[] = [];
  const flush = () => {
    const up = Math.max(...row.map((r) => r.e.h));
    const down = Math.max(...row.map((r) => (l.sheet[r.e.id] ? sheetSize(r.e).h + LABEL : 0)));
    for (const r of row) pos[r.e.id] = { x: x0 + r.x, y: y + up - r.e.h };
    y += up + down + LABEL + 6;
    row = [];
    x = 0;
  };
  for (const e of list) {
    const open = !!l.sheet[e.id];
    const w = open ? Math.max(e.w, sheetSize(e).w) : e.w;
    const cell = Math.max(w, nameWidth(e));
    const kind = e.item.sound ? "sound" : e.asset.type === "backdrop" ? "backdrop" : "picture";
    if (row.length && (x + cell > wide || kind !== last)) flush();
    last = kind;
    row.push({ e, x: x + (open ? 0 : Math.floor((cell - e.w) / 2)) });
    x += cell + 10;
  }
  if (row.length) flush();
  return { pos, y };
}

/* Everything that's on, under the headings it's sorted by. Something under two of them goes under the first. */
export function tidied(entries: Entry[], l: Layout, parts: Section[], wide: number): Layout {
  const on = entries.filter((e) => !l.off[e.id] && isShown(e, l.show));
  const byAsset = Map.groupBy(on, (e) => e.asset);
  const sheet = Object.fromEntries(Object.keys(l.sheet).map((id) => [id, { dy: LABEL, room: 0 }]));
  const next: Layout = { ...l, sheet, pos: { ...l.pos }, heads: [], tidy: true };
  const done = new Set<Asset>();
  let y = 0;
  for (const part of parts) {
    const list = part.assets.filter((a) => !done.has(a)).flatMap((a) => byAsset.get(a) ?? []);
    part.assets.forEach((a) => done.add(a));
    if (!list.length) continue;
    next.heads.push({ id: `heading:${part.id}`, name: part.name, type: part.type, x: 0, y, ids: list.map((e) => e.id) });
    const out = pack(next, list, 0, y + 18, wide);
    Object.assign(next.pos, out.pos);
    y = out.y + 8;
  }
  return next;
}

// ---------------------------------------------------------------- putting one more on

/* The empty place nearest to where it's wanted, inside the view, or else below everything. */
export function freePlace(entries: Entry[], l: Layout, e: Entry, view: Box, near: Pos): Pos {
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
 * The layout for the game as it is now. One that's accepted takes the place of
 * the version it was, a new version goes beside the others, and what's gone is
 * forgotten.
 */
export function followed(entries: Entry[], l: Layout, view: Box): Layout {
  const have = new Set(entries.map((e) => e.id));
  const left: Record<string, Pos[]> = {};
  for (const [id, at] of Object.entries(l.pos)) if (!have.has(id) && !l.off[id]) (left[id.split("@")[0]] ??= []).push(at);
  const keep = <T>(all: Record<string, T>) => Object.fromEntries(Object.entries(all).filter(([id]) => have.has(id)));
  const swap = (ids: string[]) => [
    ...new Set(ids.flatMap((id) => (have.has(id) ? [id] : entries.filter((e) => e.asset.id === id.split("@")[0]).map((e) => e.id)))),
  ];
  const next: Layout = { ...l, pos: keep(l.pos), off: keep(l.off), sheet: keep(l.sheet), heads: l.heads.map((h) => ({ ...h, ids: swap(h.ids) })) };
  for (const e of entries) {
    if (next.pos[e.id] || next.off[e.id]) continue;
    const beside = entries.find((o) => o.asset === e.asset && next.pos[o.id] && !next.off[o.id]);
    const middle = { x: view.x + (view.w - e.w) / 2, y: view.y + (view.h - e.h) / 2 };
    const near = beside ? { x: next.pos[beside.id].x + beside.w + 10, y: next.pos[beside.id].y + beside.h - e.h } : middle;
    next.pos[e.id] = left[e.asset.id]?.shift() ?? freePlace(entries, next, e, beside ? around(near, view) : view, near);
  }
  return next;
}

/* As much room as the view has, around a place that may be out of sight. */
const around = (at: Pos, view: Box): Box => ({ x: at.x - view.w / 2, y: at.y - view.h / 2, w: view.w, h: view.h });

// ---------------------------------------------------------------- sprite sheets

/* Open its sheet under it. What's below makes room, but what stands on a backdrop stays on it. */
export function openSheet(entries: Entry[], l: Layout, e: Entry): Layout {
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
  const bare = (o: Entry): Box => ({ ...l.pos[o.id], w: o.w, h: o.h });
  const drops = others.filter((o) => o.asset.type === "backdrop");
  const stays = (o: Entry) => l.pos[o.id].y < under || drops.some((d) => d !== o && l.pos[d.id].y < under && hits(bare(o), bare(d)));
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

export function shutSheet(entries: Entry[], l: Layout, e: Entry): Layout {
  const { room } = l.sheet[e.id];
  const from = l.pos[e.id].y + e.h + room;
  const sheet = { ...l.sheet };
  delete sheet[e.id];
  if (!room) return { ...l, sheet };
  const pos = { ...l.pos };
  for (const o of here(entries, l)) if (o !== e && pos[o.id].y >= from) pos[o.id] = { x: pos[o.id].x, y: pos[o.id].y - room };
  return { ...l, pos, sheet, heads: l.heads.map((h) => (h.y >= from ? { ...h, y: h.y - room } : h)) };
}
