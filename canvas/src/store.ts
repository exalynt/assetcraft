/* Everything the page knows, and everything that can be done to it. */
import type { ReactFlowInstance } from "@xyflow/react";
import { create } from "zustand";
import * as api from "./api.ts";
import { NAMES } from "./kinds.tsx";
import {
  bounds,
  empty,
  entriesOf,
  followed,
  freePlace,
  here,
  isShown,
  moves,
  openSheet,
  scenesOf,
  sections,
  shutSheet,
  tidied,
  waysToSort,
  LABEL,
  type Box,
  type By,
  type Heading,
  type Layout,
  type Pos,
  type Show,
} from "./layout.ts";
import type { Asset, AssetType, Entry, Game, Level, Stood, Thing, Tried } from "./types.ts";

/* Only whole steps, so that a pixel of the art is always as large as the one beside it. */
export const ZOOMS = [0.125, 0.25, 0.5, 1, 2, 3, 4, 6, 8];
const BAR = 64; // screen pixels at the bottom, where the tools are
const PAST = 60;

/* What's tried of each object in a scene. */
export type Over = Record<string, Tried>;
export type Asking = { what: "publish" | "throw-away"; entry: Entry };

type State = {
  game: Game | null;
  entries: Entry[];
  scenes: Stood[];
  /* Those and these, which is all that can be on the canvas. */
  things: Thing[];
  layout: Layout;
  over: Record<string, Over>;
  past: { layout: Layout; over: Record<string, Over> }[];
  selected: string[];
  hover: string | null;
  dragging: boolean;
  open: boolean;
  query: string;
  /* What the sidebar lists, and which types of it when that's the assets. */
  level: Level;
  only: AssetType[];
  folded: Record<string, true>;
  playing: string | null;
  asking: Asking | null;
  gone: boolean;
  flow: ReactFlowInstance | null;
  stage: HTMLElement | null;
};

export const useCanvas = create<State>(() => ({
  game: null,
  entries: [],
  scenes: [],
  things: [],
  layout: empty("object"),
  over: {},
  past: [],
  selected: [],
  hover: null,
  dragging: false,
  open: window.innerWidth >= 760,
  query: "",
  level: "asset",
  only: [],
  folded: {},
  playing: null,
  asking: null,
  gone: false,
  flow: null,
  stage: null,
}));

export const set = useCanvas.setState;
const now = useCanvas.getState;

// ---------------------------------------------------------------- the view

const size = () => ({ w: now().stage?.clientWidth || 1100, h: (now().stage?.clientHeight || 800) - BAR });

/* What's in sight, in the game's own pixels. */
function view(): Box {
  const { x, y, zoom } = now().flow?.getViewport() ?? { x: 0, y: 0, zoom: 2 };
  const { w, h } = size();
  return { x: (8 - x) / zoom, y: (8 - y) / zoom, w: (w - 16) / zoom, h: (h - 16) / zoom };
}

const look = (x: number, y: number, zoom: number) => void now().flow?.setViewport({ x: Math.round(x), y: Math.round(y), zoom });

/* As large as this goes by whole steps, in the middle of the view. */
const most = (box: Box, beside = 32, above = 24) => {
  const { w, h } = size();
  return ZOOMS.findLast((z) => box.w * z <= w - beside && box.h * z <= h - above) ?? ZOOMS[0];
};

/* All of it, as large as it goes. With `home`, no smaller than 2x, starting from the top left when there's more. */
export function fit(home = false) {
  const { things, layout } = now();
  const box = bounds(things, layout);
  if (!box) return;
  const { w, h } = size();
  const zoom = home ? Math.min(4, Math.max(2, most(box))) : most(box);
  look(Math.max(16, (w - box.w * zoom) / 2) - box.x * zoom, Math.max(12, (h - box.h * zoom) / 2) - box.y * zoom, zoom);
}

const AROUND = { above: 60, below: 110 }; // screen pixels, for what can be done with a scene, and what plays it

/* Put this scene or state on, select it, and have it fill the view. */
export function goToScene(id: string) {
  if (!onBoard([id])) return;
  set({ selected: [id] });
  const box = bounds(now().things, now().layout, [id])!;
  const { w, h } = size();
  const zoom = most(box, 48, AROUND.above + AROUND.below);
  look((w - box.w * zoom) / 2 - box.x * zoom, AROUND.above + (h - AROUND.above - AROUND.below - box.h * zoom) / 2 - box.y * zoom, zoom);
}

/* One step closer or farther, around this place on the screen or the middle. */
export function zoomBy(step: 1 | -1, at?: Pos) {
  const { flow } = now();
  if (!flow) return;
  const { x, y, zoom } = flow.getViewport();
  const next = step > 0 ? ZOOMS.find((z) => z > zoom + 0.001) : ZOOMS.findLast((z) => z < zoom - 0.001);
  if (!next) return;
  const { w, h } = size();
  const c = at ?? { x: w / 2, y: h / 2 };
  look(c.x - ((c.x - x) * next) / zoom, c.y - ((c.y - y) * next) / zoom, next);
}

/* Move the view just enough that these are in it. */
function reveal(ids: string[]) {
  const { things, layout, flow } = now();
  const box = bounds(things, layout, ids);
  if (!box || !flow) return;
  const { zoom, ...at } = flow.getViewport();
  const { w, h } = size();
  const into = (from: number, start: number, length: number, room: number) => {
    const end = Math.min(from, room - 12 - (start + length) * zoom);
    return Math.max(end, 28 - start * zoom);
  };
  look(into(at.x, box.x, box.w, w), into(at.y, box.y, box.h, h), zoom);
}

// ---------------------------------------------------------------- what's on it

export const keep = () => set((s) => ({ past: [...s.past.slice(1 - PAST), { layout: s.layout, over: s.over }] }));

let keptAt = 0;

/* By the arrow keys. A few of them in a row are one thing to undo. */
export function keepOnce() {
  if (Date.now() - keptAt > 800) keep();
  keptAt = Date.now();
}
const wide = () => Math.max(220, Math.floor((size().w - 48) / 2));
const tidyOf = (s: State, l: Layout) => tidied(s.things, l, sections(s.game!, l.by, NAMES), wide());
/* While nothing has been moved by hand, it stays tidy. */
const settled = (s: State, l: Layout) => (l.tidy ? tidyOf(s, l) : l);
const change = (how: (s: State) => Layout) => set((s) => ({ layout: settled(s, how(s)) }));

export function undo() {
  set((s) => (s.past.length ? { ...s.past.at(-1)!, past: s.past.slice(0, -1) } : {}));
}

export function add(ids: string[], at?: Pos) {
  keep();
  set((s) => {
    const off = { ...s.layout.off };
    ids.forEach((id) => delete off[id]);
    let layout: Layout = { ...s.layout, off };
    if (layout.tidy && !at) layout = tidyOf(s, layout);
    else {
      const seen = view();
      for (const e of s.things.filter((e) => ids.includes(e.id))) {
        const middle = at ?? { x: seen.x + seen.w / 2, y: seen.y + seen.h / 2 };
        const near = { x: Math.round(middle.x - e.w / 2), y: Math.round(middle.y - e.h / 2) };
        const free = at && ids.length === 1;
        // Unplaced first, or it would be in its own way where it was before.
        const pos = { ...layout.pos };
        delete pos[e.id];
        layout = { ...layout, tidy: false, pos: { ...pos, [e.id]: free ? near : freePlace(s.things, { ...layout, pos }, e, seen, near) } };
      }
    }
    return { layout, selected: ids };
  });
  if (!at) reveal(ids);
}

export function remove(ids: string[]) {
  keep();
  change((s) => ({ ...s.layout, off: { ...s.layout.off, ...Object.fromEntries(ids.map((id) => [id, true as const])) } }));
  set((s) => ({ hover: null, selected: s.selected.filter((id) => !ids.includes(id)) }));
}

/* Have these on the canvas, whatever it's narrowed down to. Returns whether there are any. */
function onBoard(ids: string[]): boolean {
  const mine = now().things.filter((e) => ids.includes(e.id));
  if (!mine.length) return false;
  if (!mine.some((e) => isShown(e, now().layout.show))) show("all");
  const off = mine.filter((e) => now().layout.off[e.id]).map((e) => e.id);
  if (off.length) add(off);
  return true;
}

/* Put this asset in sight, and select its newest version. */
export function showOnBoard(asset: Asset) {
  const mine = now().entries.filter((e) => e.asset.id === asset.id);
  if (!onBoard(mine.map((e) => e.id))) return;
  const seen = here(mine, now().layout);
  const first = seen.find((e) => e.item.draft) ?? seen[0];
  set({ selected: [first.id] });
  reveal([first.id]);
}

export function tidy() {
  keep();
  set((s) => ({ layout: tidyOf(s, s.layout) }));
  fit(true);
}

export function sortBy(by: By) {
  keep();
  change((s) => ({ ...s.layout, by }));
}

export function show(what: Show) {
  keep();
  change((s) => ({ ...s.layout, show: what }));
  set((s) => ({ selected: s.selected.filter((id) => here(s.things, s.layout).some((e) => e.id === id)) }));
}

export function sheets(ids: string[], open: boolean) {
  keep();
  set((s) => {
    let l = s.layout;
    const list = s.entries.filter((e) => ids.includes(e.id) && moves(e) && !!l.sheet[e.id] !== open).sort((a, b) => l.pos[a.id].y - l.pos[b.id].y);
    if (l.tidy) {
      const sheet = { ...l.sheet };
      for (const e of list)
        if (open) sheet[e.id] = { dy: LABEL, room: 0 };
        else delete sheet[e.id];
      return { layout: tidyOf(s, { ...l, sheet }) };
    }
    for (const e of open ? list : list.reverse()) l = open ? openSheet(s.things, l, e) : shutSheet(s.things, l, e);
    return { layout: l };
  });
  if (open && ids.length === 1) reveal(ids);
}

// ---------------------------------------------------------------- moving by hand

export function dragStarts() {
  keep();
  set({ dragging: true, hover: null });
}
export const dragEnds = () => set({ dragging: false });

/* Where React Flow says things are now. A heading takes all that's under it along. */
export function moved(to: Record<string, Pos>) {
  if (!now().dragging) keepOnce();
  set((s) => {
    const pos = { ...s.layout.pos };
    const heads = s.layout.heads.map((h): Heading => {
      const at = to[h.id];
      if (!at) return h;
      for (const id of h.ids) if (pos[id] && !to[id]) pos[id] = { x: pos[id].x + at.x - h.x, y: pos[id].y + at.y - h.y };
      return { ...h, ...at };
    });
    for (const [id, at] of Object.entries(to)) if (pos[id]) pos[id] = at;
    return { layout: { ...s.layout, pos, heads, tidy: false } };
  });
}

// ---------------------------------------------------------------- sounds

let audio: HTMLAudioElement | null = null;

export function play(entry: Entry) {
  audio?.pause();
  audio = null;
  if (now().playing === entry.id) return set({ playing: null });
  const mine = new Audio(api.fileUrl(entry.item));
  audio = mine;
  set({ playing: entry.id });
  const over = () => audio === mine && set({ playing: null });
  mine.onended = over;
  mine.play().catch(over);
}

// ---------------------------------------------------------------- the game, and where things were put

const allOf = (game: Game) => {
  const [entries, scenes] = [entriesOf(game), scenesOf(game)];
  return { game, entries, scenes, things: [...entries, ...scenes] };
};

export async function load() {
  const [game, saved] = await Promise.all([api.getGame(), api.getSaved()]);
  const all = allOf(game);
  const ways = waysToSort(game);
  const before = saved.layout;
  const layout = before ? { ...before, by: ways.some((w) => w.by === before.by) ? before.by : ways[0].by } : empty(ways[0].by);
  set((s) => ({ ...all, layout: settled({ ...s, ...all }, followed(all.things, layout, view())), open: saved.open ?? s.open }));
  return saved;
}

/* Something was made, published, changed or thrown away since. */
export const refresh = async (stamp: string) => void (now().game?.stamp !== stamp && (await refreshed()));

export async function refreshed() {
  const all = allOf(await api.getGame());
  const ids = new Set(all.things.map((e) => e.id));
  set((s) => ({
    ...all,
    layout: settled({ ...s, ...all }, followed(all.things, s.layout, view())),
    past: s.past.map((one) => ({ ...one, layout: followed(all.things, one.layout, view()) })),
    selected: s.selected.filter((id) => ids.has(id)),
  }));
}

/* Keep where things are, a moment after they were last moved. */
export function keepSaving() {
  let timer = 0;
  const later = () => {
    clearTimeout(timer);
    timer = window.setTimeout(() => {
      const { layout, open, flow, game } = now();
      if (game) api.save({ layout, open, view: flow?.getViewport() }).catch(() => {}); // it's kept the next time
    }, 600);
  };
  const stop = useCanvas.subscribe((s, before) => {
    if (s.layout !== before.layout || s.open !== before.open) later();
  });
  return { later, stop: () => (clearTimeout(timer), stop()) };
}
