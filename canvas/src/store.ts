/* Everything the page knows, and everything that can be done to it. */
import type { ReactFlowInstance } from "@xyflow/react";
import { create } from "zustand";
import * as api from "./api.ts";
import {
  bounds,
  empty,
  entriesOf,
  followed,
  forgotten,
  frameOf,
  hits,
  idAt,
  isInside,
  isShown,
  laid,
  openUp,
  put,
  putAt,
  roomy,
  rootOf,
  scenesOf,
  shut,
  takeOff,
  thingAt,
  tidied,
  wholesOf,
  LABEL,
  type Box,
  type By,
  type Heading,
  type Layout,
  type Pos,
  type Show,
} from "./layout.ts";
import { lined, waysToGroup } from "./tree.ts";
import type { Asset, AssetType, Entry, Game, Stood, Thing, Tried } from "./types.ts";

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
  /* Those, these and the objects, which is all that can be on the canvas. */
  things: Thing[];
  layout: Layout;
  over: Record<string, Over>;
  past: { layout: Layout; over: Record<string, Over> }[];
  /* By their paths, since something can be on the canvas and in a frame there too. */
  selected: string[];
  /* The ID of what's pointed at, wherever it's shown. */
  hover: string | null;
  dragging: boolean;
  /* What's being dragged out of a frame, and where it is. */
  pulled: Record<string, Pos>;
  open: boolean;
  query: string;
  /* The only types of assets that the sidebar lists, when there are any. */
  only: AssetType[];
  /* What was opened or folded by hand in the sidebar. */
  turned: Record<string, boolean>;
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
  layout: empty(),
  over: {},
  past: [],
  selected: [],
  hover: null,
  dragging: false,
  pulled: {},
  open: window.innerWidth >= 760,
  query: "",
  only: [],
  turned: {},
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

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
/* `glides` there when what's seen changes, so that it's clear where it went. */
const look = (x: number, y: number, zoom: number, glides = false) =>
  void now().flow?.setViewport({ x: Math.round(x), y: Math.round(y), zoom }, glides && !calm() ? { duration: 220 } : undefined);

/* The nearest whole step, for when it's still gliding between two. */
const whole = (zoom: number) => ZOOMS.reduce((best, z) => (Math.abs(z - zoom) < Math.abs(best - zoom) ? z : best));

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

/* Go to this scene or state, putting it on if it isn't, and have it fill the view. */
export function goToScene(id: string) {
  const [path] = pathsOf([id]);
  if (!path) return;
  set({ selected: [path] });
  const { x, y, w: wide, h: high } = laid(now().things, now().layout).things.find((one) => one.path === path)!;
  const box = { x, y, w: wide, h: high + LABEL };
  const { w, h } = size();
  const zoom = most(box, 48, AROUND.above + AROUND.below);
  look((w - box.w * zoom) / 2 - box.x * zoom, AROUND.above + (h - AROUND.above - AROUND.below - box.h * zoom) / 2 - box.y * zoom, zoom, true);
}

/* Have these in the middle, as close as it was, unless they don't fit or are too far away to see. */
function focus(paths: string[]) {
  const { things, layout, flow } = now();
  const box = bounds(things, layout, paths);
  if (!box || !flow) return;
  const before = whole(flow.getViewport().zoom);
  const { w, h } = size();
  const zoom = Math.min(Math.max(before, 1), most(box, 48, AROUND.above + AROUND.below));
  look((w - box.w * zoom) / 2 - box.x * zoom, Math.max(AROUND.above, (h - box.h * zoom) / 2) - box.y * zoom, zoom, true);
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

/* Move the view just enough that these are in it, and farther away only when they don't fit. */
function reveal(paths: string[]) {
  const { things, layout, flow } = now();
  const box = bounds(things, layout, paths);
  if (!box || !flow) return;
  const at = flow.getViewport();
  const zoom = whole(at.zoom);
  if (most(box, 48, AROUND.above) < zoom) return focus(paths);
  const { w, h } = size();
  const into = (from: number, start: number, length: number, room: number, before: number) =>
    Math.max(Math.min(from, room - 12 - (start + length) * zoom), before - start * zoom);
  look(into(at.x, box.x, box.w, w, 28), into(at.y, box.y, box.h, h, AROUND.above), zoom, true);
}

/* What was just opened, with its name and as much of its frame as fits at a size that names can be read at. */
function revealOpen(paths: string[]) {
  const { things, layout, flow } = now();
  const box = bounds(things, layout, paths);
  if (!box || !flow) return;
  const { w, h } = size();
  const zoom = Math.max(1, Math.min(whole(flow.getViewport().zoom), most(box, 48, AROUND.above + 12)));
  const tall = box.h * zoom > h - AROUND.above - 12;
  const wide = box.w * zoom > w - 48;
  if (!tall && !wide) return reveal(paths);
  look(
    wide ? 24 - box.x * zoom : (w - box.w * zoom) / 2 - box.x * zoom,
    tall ? AROUND.above - box.y * zoom : (h - box.h * zoom) / 2 - box.y * zoom,
    zoom,
    true,
  );
}

// ---------------------------------------------------------------- what's on it

/* Before every change, so that Undo has something to go back to. */
export const keep = () => set((s) => ({ past: [...s.past.slice(1 - PAST), { layout: s.layout, over: s.over }] }));
let keptAt = 0;
/* Moving something with the arrow keys is many changes, and one Undo. */
export function keepOnce() {
  if (Date.now() - keptAt > 800) keep();
  keptAt = Date.now();
}
const wide = () => Math.max(220, Math.floor((size().w - 48) / 2));
/* Only what's still seen stays selected. */
const change = (how: (s: State) => Layout) =>
  set((s) => {
    const layout = how(s);
    const seen = new Set(laid(s.things, layout).things.map((one) => one.path));
    return { layout, hover: null, selected: s.selected.filter((path) => seen.has(path)) };
  });

export function undo() {
  const { past } = now();
  if (!past.length) return;
  set({ past: past.slice(0, -1), over: past.at(-1)!.over });
  change(() => past.at(-1)!.layout);
}

/* Put these on by themselves, there or where there's room, and select them. What isn't shown now is shown again. */
export function add(ids: string[], at?: Pos) {
  const list = now().things.filter((e) => ids.includes(e.id));
  if (!list.length) return;
  keep();
  if (!list.every((e) => isShown(e, now().layout.show))) change((s) => roomy(s.things, { ...s.layout, show: "all" }));
  set((s) => ({ layout: put(s.things, s.layout, list, view(), wide(), at), selected: list.map((e) => e.id) }));
  if (!at) reveal(list.map((e) => e.id));
}

/* Take these off. What's in a frame is there because of what it's in, so only that can be. */
export function remove(ids: string[]) {
  const on = ids.filter((id) => !isInside(id));
  if (!on.length) return;
  keep();
  change((s) => takeOff(s.things, s.layout, on));
}

export const clear = () => remove(Object.keys(now().layout.pos));

/* Where these are on the canvas: by themselves, or else in a frame. They're put on when they're nowhere. */
function pathsOf(ids: string[]): string[] {
  const { things, layout } = now();
  const { paths } = laid(things, layout);
  const found = ids.flatMap((id) => paths.get(id) ?? []);
  if (found.length) return found.some((path) => !isInside(path)) ? found.filter((path) => !isInside(path)) : found;
  add(ids);
  return ids.filter((id) => now().layout.pos[id]);
}

/* What a click in the sidebar does: put them on, or when they're there already, go to them. */
export function goTo(ids: string[]) {
  const before = now().layout;
  const paths = pathsOf(ids);
  if (now().layout !== before || !paths.length) return; // they were just put on, in sight
  const { things } = now();
  const draft = paths.find((path) => (thingAt(things, path) as Entry).item?.draft);
  set({ selected: [draft ?? paths[0]] });
  focus(paths);
}

export const showOnBoard = (asset: Asset) => goTo(asset.items.map((i) => i.id));

export function tidy() {
  keep();
  set((s) => ({ layout: tidied(s.things, s.layout, lined(s.game!, s.layout.by), wide()) }));
  fit(true);
}

export const groupBy = (by: By) => set((s) => ({ layout: { ...s.layout, by }, turned: {} }));

export function show(what: Show) {
  keep();
  change((s) => roomy(s.things, { ...s.layout, show: what }));
}

/* Show what these are made of, or no longer. */
export function expand(paths: string[], open: boolean) {
  keep();
  const how = open ? openUp : shut;
  change((s) => paths.reduce((l, path) => how(s.things, l, path), s.layout));
  if (open) revealOpen(paths);
}

// ---------------------------------------------------------------- the sidebar

/* Look for something else. What was folded in what was found before is forgotten. */
export const lookFor = (what: { query?: string; only?: AssetType[] }) =>
  set((s) => ({ ...what, turned: Object.fromEntries(Object.entries(s.turned).filter(([key]) => !key.startsWith("found/"))) }));

// ---------------------------------------------------------------- moving by hand

export function dragStarts() {
  keep();
  set({ dragging: true, hover: null });
}

/* What was dragged out of a frame is put there by itself. Dropped in the frame, it's back where it was. */
export function dragEnds() {
  const { pulled, things, layout } = now();
  const out = Object.entries(pulled).filter(([path, at]) => {
    const e = thingAt(things, path);
    const frame = frameOf(things, layout, thingAt(things, rootOf(path))!);
    return e && frame && !hits({ ...at, w: e.w, h: e.h }, frame);
  });
  set({ dragging: false, pulled: {} });
  if (out.length) {
    const to = Object.fromEntries(out.map(([path, at]) => [idAt(path), at]));
    set({ layout: putAt(things, layout, to), selected: Object.keys(to) });
  } else if (layout === now().past.at(-1)?.layout) set((s) => ({ past: s.past.slice(0, -1) })); // nothing moved
}

/* Where React Flow says things are now. A heading takes all that's under it along. */
export function moved(to: Record<string, Pos>) {
  const { dragging } = now();
  const inside = Object.entries(to).filter(([path]) => isInside(path));
  if (inside.length && dragging) set((s) => ({ pulled: { ...s.pulled, ...Object.fromEntries(inside) } }));
  const mine = Object.entries(to).filter(([path]) => !isInside(path));
  if (!mine.length) return;
  if (!dragging) keepOnce();
  set((s) => {
    const pos = { ...s.layout.pos };
    const heads = s.layout.heads.map((h): Heading => {
      const at = to[h.id];
      if (!at) return h;
      for (const id of h.ids) if (pos[id] && !to[id]) pos[id] = { x: pos[id].x + at.x - h.x, y: pos[id].y + at.y - h.y };
      return { ...h, ...at };
    });
    for (const [id, at] of mine) if (pos[id]) pos[id] = at;
    const by = [...mine.map(([id]) => id), ...heads.flatMap((h) => (to[h.id] ? h.ids : []))];
    return { layout: forgotten({ ...s.layout, pos, heads }, by) };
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
  return { game, entries, scenes, things: [...entries, ...scenes, ...wholesOf(game, entries, scenes)] };
};

export async function load() {
  const [game, saved] = await Promise.all([api.getGame(), api.getSaved()]);
  const all = allOf(game);
  // From before things were put on one by one, a layout has all of them on it, and says nothing of what was opened.
  const before = saved.layout?.opened ? saved.layout : empty();
  const by = waysToGroup(game).some((w) => w.by === before.by) ? before.by : "";
  set((s) => ({ ...all, layout: followed(all.things, { ...before, by }, view()), open: saved.open ?? s.open }));
  return saved;
}

/* Something was made, published, changed or thrown away since. */
export const refresh = async (stamp: string) => void (now().game?.stamp !== stamp && (await refreshed()));

export async function refreshed() {
  const all = allOf(await api.getGame());
  set((s) => {
    const layout = followed(all.things, s.layout, view());
    const seen = new Set(laid(all.things, layout).things.map((one) => one.path));
    return {
      ...all,
      layout,
      past: s.past.map((one) => ({ ...one, layout: followed(all.things, one.layout, view()) })),
      selected: s.selected.filter((path) => seen.has(path)),
    };
  });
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
