/* Everything the page knows, and everything that can be done to it. */
import type { ReactFlowInstance } from "@xyflow/react";
import { create } from "zustand";
import * as api from "./api.ts";
import { useGuides } from "./guides.ts";
import {
  bounds,
  called,
  empty,
  entriesOf,
  followed,
  hits,
  idAt,
  isInside,
  laid,
  letGo,
  movedTo,
  openTo,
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
  treeOf,
  wholesOf,
  LABEL,
  type Box,
  type By,
  type Laid,
  type Layout,
  type Level as Depth,
  type Pos,
} from "./layout.ts";
import { bothBack, withTried, type Over } from "./saving.ts";
import { lined, type Level, type Status } from "./tree.ts";
import { nextStep } from "./zoom.ts";
import type { Use } from "./api.ts";
import type { Asset, AssetType, Entry, Game, GameObject, Item, Mode, Ref, Scene, Stood, Thing } from "./types.ts";

/* What it goes to by itself. Only whole steps, so that a pixel of the art is as large as the one beside it. Zooming by hand goes by the smaller ones in zoom.ts. */
export const ZOOMS = [0.125, 0.25, 0.5, 1, 2, 3, 4, 6, 8];
const BAR = 64; // screen pixels at the bottom, where the tools are
const DETAILS = 332; // screen pixels at the right, where the details are. As in style.css
const PAST = 60;

/* One Undo: how the canvas was, and what to put back of what was changed or tried in a scene or a state, by its ID. */
export type Step = { layout: Layout; back?: Record<string, Over>; edit?: Edited };
/* A change in the docs that assetcraft takes back by its number. `of` is the object or the scene that it's of, and `shows` what was open in the editor. */
export type Edited = { undo: number; of: string; shows: string | null; renamed?: [string, string]; took?: Took };
/* What went off the canvas since it was deleted: where it was, and what was opened of it. */
export type Took = Pick<Layout, "pos" | "opened">;
export type Asking =
  /* What to publish, of a scene, an object or a state by its reference, or of the whole project. */
  | { what: "review"; of: string | null }
  /* With `all`, every draft of its asset, and not only this version. */
  /* `item` is the version that was picked, when it was one. */
  | { what: "delete"; asset: Asset; item: Item | null }
  | { what: "delete-object"; object: GameObject }
  /* A state that these scenes still show. */
  | { what: "used"; state: Scene; scenes: Use[] }
  | { what: "new-object" }
  | { what: "new-scene" }
  | { what: "new-state"; object: GameObject; lead?: Asset }
  /* An asset that's only described. `then` is what's done with it. */
  | { what: "new-asset"; object: GameObject; then?: (asset: Asset) => Promise<unknown> };

/*
 * What's in the editor: a scene, or an object with one of its states or assets, which `shows` is the ID of. When that was opened from a scene,
 * `scene` has it, with the moment and the step to go back to.
 */
export type Editing = { scene: Ref | null; object: string | null; shows: string | null; from: number | null; step?: number | null };
/* What a board that isn't open had, which only this page knows: its Undo, what was selected, and what was open in its editor. */
export type Away = { past: Step[]; selected: string[]; editing: Editing | null };

type State = {
  game: Game | null;
  /* All of them, in the order of their tabs. The one that's open has its layout in `layout`, and the others' are here. */
  boards: api.Board[];
  board: string;
  away: Record<string, Away>;
  /* The board whose name is being written, in its tab. */
  renaming: string | null;
  /* What was closed last, to have back, and the board it was beside. */
  closed: { boards: api.Board[]; after: string } | null;
  entries: Entry[];
  scenes: Stood[];
  /* Those, these and the objects, which is all that can be on the canvas. */
  things: Thing[];
  layout: Layout;
  /* What's shown of a scene or a state in place of what its doc says: what's only tried, and what's being written in there. */
  over: Record<string, Over>;
  past: Step[];
  /* By their paths, since something can be on the canvas and on a branch there too. */
  selected: string[];
  /* The ID of what's pointed at, wherever it's shown. */
  hover: string | null;
  dragging: boolean;
  /* What's being dragged off a branch, and where it is. */
  pulled: Record<string, Pos>;
  query: string;
  /* The only collection that the sidebar lists, by its ID, or "" for all of them. */
  collection: string;
  /* What the sidebar lists, and the only types of it when that's assets. */
  level: Level;
  only: AssetType[];
  status: Status;
  /* What was opened or folded by hand in the sidebar. */
  turned: Record<string, boolean>;
  /* The version of a sound that's heard by itself. */
  playing: string | null;
  /* Another number each time it's put at another moment, and none until it's heard. `heardAt` says where it is. */
  along: number | null;
  /* How loud sounds are in the sound balance, by their assets, where that isn't written yet. */
  loud: Record<string, number>;
  asking: Asking | null;
  editing: Editing | null;
  gone: boolean;
  /* What a link was to, when there's no such thing. */
  missing: string;
  flow: ReactFlowInstance | null;
  stage: HTMLElement | null;
};

export const useCanvas = create<State>(() => ({
  game: null,
  boards: [],
  board: "",
  away: {},
  renaming: null,
  closed: null,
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
  query: "",
  collection: "",
  level: "all",
  only: [],
  status: "",
  turned: {},
  playing: null,
  along: null,
  loud: {},
  asking: null,
  editing: null,
  gone: false,
  missing: "",
  flow: null,
  stage: null,
}));

export const set = useCanvas.setState;
const now = useCanvas.getState;

// ---------------------------------------------------------------- the view

/* What's free of the canvas: it goes under the tools, and under the details of what's selected when there's room for those beside it, unless they're minimized. */
const size = () => {
  const [wide, high] = [now().stage?.clientWidth || 1100, now().stage?.clientHeight || 800];
  return { w: now().selected.length && useGuides.getState().details && wide >= 820 ? wide - DETAILS : wide, h: high - BAR };
};

/* What's in sight, in the game's own pixels. */
function view(): Box {
  const { x, y, zoom } = now().flow?.getViewport() ?? { x: 0, y: 0, zoom: 2 };
  const { w, h } = size();
  return { x: (8 - x) / zoom, y: (8 - y) / zoom, w: (w - 16) / zoom, h: (h - 16) / zoom };
}

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
/* `glides` there when what's seen changes, so that it's clear where it went. */
const look = (x: number, y: number, zoom: number, glides = false) => {
  aim = zoom;
  void now().flow?.setViewport({ x: Math.round(x), y: Math.round(y), zoom }, glides && !calm() ? { duration: 220 } : undefined);
};

/* How large it was made last, for when it's still gliding there. Null until then. */
let aim: number | null = null;
const zoomNow = () => aim ?? now().flow?.getViewport().zoom ?? 2;

/* As large as this goes by whole steps, in the middle of the view. */
const most = (box: Box, beside = 32, above = 24) => {
  const { w, h } = size();
  return ZOOMS.findLast((z) => box.w * z <= w - beside && box.h * z <= h - above) ?? ZOOMS[0];
};

/* This zoom when all of it fits then, also between two whole steps, or else as large as it goes. */
const upTo = (zoom: number, box: Box, beside: number, above: number) => {
  const { w, h } = size();
  return box.w * zoom <= w - beside && box.h * zoom <= h - above ? zoom : Math.min(zoom, most(box, beside, above));
};

/* All of it, as large as it goes. With `home`, no smaller than that, starting from the top left when there's more. */
export function fit(home = 0) {
  const { things, layout } = now();
  const box = bounds(things, layout);
  if (!box) return;
  const { w, h } = size();
  const zoom = home ? Math.min(4, Math.max(home, most(box))) : most(box);
  look(Math.max(16, (w - box.w * zoom) / 2) - box.x * zoom, Math.max(12, (h - box.h * zoom) / 2) - box.y * zoom, zoom);
}

const AROUND = { above: 60, below: 110 }; // screen pixels, for what can be done with a scene, and what plays it

/* Go to this scene or state, putting it on if it isn't, and have it fill the view. */
export function goToScene(id: string) {
  const [path] = placed([id]);
  if (!path) return;
  set({ selected: [path] });
  const { x, y, w: wide, h: high } = laid(now().things, now().layout).things.find((one) => one.path === path)!;
  const box = { x, y, w: wide, h: high + LABEL };
  const { w, h } = size();
  const zoom = most(box, 48, AROUND.above + AROUND.below);
  look((w - box.w * zoom) / 2 - box.x * zoom, AROUND.above + (h - AROUND.above - AROUND.below - box.h * zoom) / 2 - box.y * zoom, zoom, true);
}

/* The same for the versions of an asset, but no closer than anyone needs to see its pixels. */
export function goToVersions(ids: string[]) {
  const paths = placed(ids);
  const { things } = now();
  const draft = paths.find((path) => (thingAt(things, path) as Entry).item.draft);
  if (paths.length) set({ selected: [draft ?? paths[0]] });
  frame(paths);
}

/* Several things at once, as one link can have: each that isn't on by itself is put on, and all of them are selected, in the view together. */
export function goToAll(ids: string[]) {
  const off = ids.filter((id) => !now().layout.pos[id]);
  if (off.length) add(off);
  const paths = ids.filter((id) => now().layout.pos[id]);
  set({ selected: paths });
  frame(paths);
}

function frame(paths: string[]) {
  const box = bounds(now().things, now().layout, paths, true);
  if (!box) return;
  const { w, h } = size();
  const zoom = Math.min(4, most(box, 48, AROUND.above + AROUND.below));
  look((w - box.w * zoom) / 2 - box.x * zoom, Math.max(AROUND.above, (h - box.h * zoom) / 2) - box.y * zoom, zoom, true);
}

/* Go to this object, putting it on if it isn't, with all that it has open beside it. */
export function goToObject(id: string) {
  const [path] = placed([id]);
  if (!path) return;
  set({ selected: [path] });
  if (now().layout.opened[path]) revealOpen(path);
  else expand(path, true);
}

/* Have these in the middle, as close as it was, unless they don't fit or are too far away to see. */
function focus(paths: string[]) {
  const { things, layout, flow } = now();
  const box = bounds(things, layout, paths, true);
  if (!box || !flow) return;
  const { w, h } = size();
  const zoom = upTo(Math.max(zoomNow(), 1), box, 48, AROUND.above + AROUND.below);
  look((w - box.w * zoom) / 2 - box.x * zoom, Math.max(AROUND.above, (h - box.h * zoom) / 2) - box.y * zoom, zoom, true);
}

/* One step closer or farther, around this place on the screen or the middle. */
export function zoomBy(step: 1 | -1, at?: Pos) {
  const { flow } = now();
  if (!flow) return;
  const { x, y, zoom } = flow.getViewport();
  const next = nextStep(zoom, step, ZOOMS[0], ZOOMS.at(-1)!);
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
  const zoom = zoomNow();
  if (upTo(zoom, box, 48, AROUND.above) < zoom) return focus(paths);
  const { w, h } = size();
  const into = (from: number, start: number, length: number, room: number, before: number) =>
    Math.max(Math.min(from, room - 12 - (start + length) * zoom), before - start * zoom);
  look(into(at.x, box.x, box.w, w, 28), into(at.y, box.y, box.h, h, AROUND.above), zoom, true);
}

/* What was just opened, with as much of its branches as fits at a size that they can be read at. When there are more, it's in the middle of those. */
function revealOpen(path: string) {
  const { things, layout, flow } = now();
  const [box, own] = [bounds(things, layout, [path]), bounds(things, layout, [path], true)];
  if (!box || !own || !flow) return;
  const { w, h } = size();
  const zoom = Math.max(1, upTo(zoomNow(), box, 48, AROUND.above + 12));
  const room = h - AROUND.above - 12;
  if (box.h * zoom <= room && box.w * zoom <= w - 48) return reveal([path]);
  const top = Math.max(box.y, Math.min(own.y + own.h / 2 - room / zoom / 2, box.y + box.h - room / zoom));
  const left = Math.max(24, (w - box.w * zoom) / 2);
  look(
    left - box.x * zoom,
    (box.h * zoom <= room ? Math.max(AROUND.above, (h - box.h * zoom) / 2) : AROUND.above) - (box.h * zoom <= room ? box.y : top) * zoom,
    zoom,
    true,
  );
}

// ---------------------------------------------------------------- what's on it

/* Before every change, so that Undo has something to go back to. */
let keptAt = 0;
export function keep(back?: Step["back"]) {
  keptAt = 0;
  set((s) => ({ past: [...s.past.slice(1 - PAST), { layout: s.layout, back }] }));
}
/* Moving something with the arrow keys is many changes, and one Undo. */
export function keepOnce(back?: Step["back"]) {
  if (Date.now() - keptAt > 800) keep(back);
  else if (back)
    set((s) => {
      const last = s.past.at(-1)!;
      const all = Object.fromEntries(Object.entries(back).map(([id, over]) => [id, bothBack(last.back?.[id] ?? {}, over)]));
      return { past: [...s.past.slice(0, -1), { ...last, back: { ...last.back, ...all } }] };
    });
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

/* What Undo takes back, by its place in `past`, or -1. In the editor that's only what was changed in what's open there, since the canvas isn't seen. */
export function nextUndo({ past, editing }: Pick<State, "past" | "editing">): number {
  if (!editing) return past.length - 1;
  const inIt = (id: string) => (editing.object ? id.split("#")[0] === `object:${editing.object}` : id === editing.scene);
  return past.findLastIndex((step) => [...Object.keys(step.back ?? {}), step.edit?.of ?? ""].some(inIt));
}

/* The last change to this couldn't be written, so there's nothing to undo of it. */
export const notKept = (id: string) =>
  set((s) => {
    const n = s.past.findLastIndex((step) => step.back?.[id]);
    return { past: s.past.filter((_, i) => i !== n) };
  });

/* Returns the scenes and the states that something was put back of, and the change that assetcraft has to take back. `undo` in scene.ts has that written. */
export function stepBack(): { put: string[]; edit?: Edited } {
  const { past, editing } = now();
  const n = nextUndo(now());
  if (n < 0) return { put: [] };
  const { layout, back = {}, edit } = past[n];
  keptAt = 0;
  set((s) => ({ past: s.past.filter((_, i) => i !== n) }));
  for (const [id, over] of Object.entries(back)) tryIn(id, (before) => withTried(before, over));
  if (!editing) change(() => layout);
  return { put: Object.keys(back), edit };
}

/* Something was changed in the docs, as assetcraft says it. */
export function keepEdit(edit: Edited) {
  keptAt = 0;
  set((s) => ({ past: [...s.past.slice(1 - PAST), { layout: s.layout, edit }] }));
}

/* What's in one and not in the other. */
const lost = <T>(was: Record<string, T>, now: Record<string, T>) => Object.fromEntries(Object.entries(was).filter(([key]) => !(key in now)));
export const tookOf = (was: Layout, { pos, opened }: Layout): Took => ({ pos: lost(was.pos, pos), opened: lost(was.opened, opened) });

/* It's in the docs again, so it goes back to where it was. */
export const putBack = ({ pos, opened }: Took) =>
  set(({ things, layout }) => ({ layout: followed(things, { ...layout, pos: { ...pos, ...layout.pos }, opened: { ...opened, ...layout.opened } }, view()) }));

/* It's deleted for good, so nothing that was changed of it can be taken back. */
export const forget = (of: string) => set((s) => ({ past: s.past.filter((step) => step.edit?.of !== of) }));

/* Show something else of a scene or a state in place of what its doc says. */
export const tryIn = (id: string, how: (over: Over) => Over) =>
  set((s) => {
    const over = { ...s.over, [id]: how(s.over[id] ?? {}) };
    if (!Object.keys(over[id]).length) delete over[id];
    return { over };
  });

/* Put these on by themselves, there or where there's room, and select them. */
export function add(ids: string[], at?: Pos) {
  const list = now().things.filter((e) => ids.includes(e.id));
  if (!list.length) return;
  keep();
  set((s) => ({ layout: put(s.things, s.layout, list, view(), wide(), at), selected: list.map((e) => e.id) }));
  if (!at) reveal(list.map((e) => e.id));
}

/* Take these off. What's on a branch is there because of what it's in, so only that can be. */
export function remove(ids: string[]) {
  const on = ids.filter((id) => !isInside(id));
  if (!on.length) return;
  keep();
  change((s) => takeOff(s.things, s.layout, on));
}

export const removeAll = () => remove(Object.keys(now().layout.pos));

/* Those of these that are on the canvas by themselves. When none is, they're put on, even if one is on a branch of something else. */
function placed(ids: string[]): string[] {
  const on = () => ids.filter((id) => now().layout.pos[id]);
  if (!on().length) add(ids);
  return on();
}

/* What a click in the sidebar does: put them on by themselves, or when they are already, go to them. */
export function goTo(ids: string[]) {
  const before = now().layout;
  const paths = placed(ids);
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
  fit(Object.keys(now().layout.opened).length ? 1 : 2);
}

export const groupBy = (by: By) => set((s) => ({ layout: { ...s.layout, by }, turned: {} }));

/* Have every scene and state play the newest drafts, or only what's published. */
export function playWith(mode: Mode) {
  keep();
  change((s) => roomy(s.things, { ...s.layout, mode }));
}

const placeOf = (path: string): Laid | undefined => laid(now().things, now().layout).things.find((one) => one.path === path);

/* Show what this is made of, or no longer. */
export function expand(path: string, open: boolean) {
  const before = placeOf(path);
  keep();
  change((s) => (open ? openUp(s.things, s.layout, path) : shut(s.things, s.layout, path)));
  // A card is beside the middle of what it opens to, so it can move. It stays where it was on the screen, under the pointer.
  const [after, at] = [placeOf(path), now().flow?.getViewport()];
  if (before && after && at && (after.x !== before.x || after.y !== before.y))
    look(at.x + (before.x - after.x) * at.zoom, at.y + (before.y - after.y) * at.zoom, at.zoom);
  if (open) revealOpen(path);
}

/* Have everything on the canvas open as far as this, and no farther. */
export function expandTo(level: Depth) {
  keep();
  change((s) => openTo(s.things, s.layout, level));
  fit(1); // the cards can be read from there
}

// ---------------------------------------------------------------- the sidebar

/* Look for something else. What was folded in what was found before is forgotten. */
export const lookFor = (what: { query?: string; collection?: string; level?: Level; only?: AssetType[]; status?: Status }) =>
  set((s) => ({ ...what, turned: Object.fromEntries(Object.entries(s.turned).filter(([key]) => !key.startsWith("found/"))) }));

// ---------------------------------------------------------------- moving by hand

export function dragStarts() {
  keep();
  set({ dragging: true, hover: null });
}

/* What was dragged off its branch is put there by itself. Dropped among the branches, it's back where it was. */
export function dragEnds() {
  const { pulled, things, layout } = now();
  const out = Object.entries(pulled).filter(([path, at]) => {
    const e = thingAt(things, path);
    const tree = treeOf(things, layout, thingAt(things, rootOf(path))!);
    return e && tree && !hits({ ...at, w: 1, h: 1 }, tree);
  });
  set({ dragging: false, pulled: {} });
  if (out.length) {
    const to = Object.fromEntries(out.map(([path, at]) => [idAt(path), at]));
    set({ layout: putAt(things, layout, to), selected: Object.keys(to) });
    return;
  }
  const before = now().past.at(-1)?.layout;
  if (layout === before)
    set((s) => ({ past: s.past.slice(0, -1) })); // nothing moved
  else if (before) set({ layout: letGo(things, layout, before) });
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
    const layout = movedTo(s.things, s.layout, Object.fromEntries(mine));
    return { layout: dragging ? layout : letGo(s.things, layout, s.layout) };
  });
}

// ---------------------------------------------------------------- sounds

let audio: HTMLAudioElement | null = null;
let turns = 0;

/* How loud a sound is in the sound balance, by its asset. */
export const loudOf = (asset: string): number => now().loud[asset] ?? now().game?.assets.find((a) => a.id === asset)?.volume ?? 1;

/* Stop the one that's heard by itself. */
export function quiet() {
  audio?.pause();
  if (audio?.src) URL.revokeObjectURL(audio.src);
  audio = null;
  if (now().playing) set({ playing: null, along: null });
}

export function play(entry: Entry) {
  if (now().playing === entry.id) quiet();
  else playFrom(entry, 0);
}

/* The second that's heard now, of the one that's heard by itself. */
export const heardAt = () => audio?.currentTime ?? 0;

/* Hear it from this second on, whether it's playing already or not. */
export function playFrom(entry: Entry, second: number) {
  const { seconds } = entry.item.sound!;
  const at = Math.max(0, Math.min(second, seconds - 0.05));
  if (now().playing !== entry.id) return void start(entry, at);
  audio!.currentTime = at;
  if (now().along) set({ along: ++turns });
}

/* It's fetched whole first, since a browser can only go to another moment of what it has, or of what a server sends in parts. */
async function start(entry: Entry, at: number) {
  quiet();
  const mine = new Audio();
  mine.volume = loudOf(entry.asset.id);
  mine.currentTime = at;
  mine.onended = () => audio === mine && quiet();
  audio = mine;
  set({ playing: entry.id });
  try {
    const got = await fetch(api.fileUrl(entry.item));
    if (!got.ok) throw new Error(got.statusText);
    const file = await got.blob();
    if (audio !== mine) return;
    const from = mine.currentTime; // another moment may have been asked for since
    mine.src = URL.createObjectURL(file);
    mine.currentTime = from;
    await mine.play();
    if (audio === mine) set({ along: ++turns });
  } catch {
    if (audio === mine) quiet();
  }
}

/* How many seconds it goes back or on by: 5, or a tenth of one that's short. */
export const stepOf = (seconds: number) => Math.min(5, seconds / 10);

/* Go back or on in what's heard by itself. Says whether there was anything to do that in. */
export function skip(by: 1 | -1): boolean {
  const entry = now().entries.find((e) => e.id === now().playing);
  if (!audio || !entry) return false;
  playFrom(entry, audio.currentTime + by * stepOf(entry.item.sound!.seconds));
  return true;
}
/* It gets louder or quieter while it's heard. */
useCanvas.subscribe((s, before) => {
  if (audio && s.playing && (s.loud !== before.loud || s.game !== before.game)) audio.volume = loudOf(s.playing.split("@")[0]);
});

// ---------------------------------------------------------------- the game, and where things were put

const allOf = (game: Game) => {
  const [entries, scenes] = [entriesOf(game), scenesOf(game)];
  return { game, entries, scenes, things: [...entries, ...scenes, ...wholesOf(game, entries, scenes)] };
};

export async function load() {
  const [game, saved] = await Promise.all([api.getGame(), api.getBoards()]);
  set({ ...allOf(game), boards: saved.boards });
}

/* A board's layout, as it can be shown now. One from before things were put on one by one has all of them on it, and says nothing of what was opened. */
export function layoutOf(board: api.Board | undefined): Layout {
  const before = board?.layout?.opened ? board.layout : empty();
  const by = now().game?.collections.length ? before.by : "";
  return followed(now().things, { ...before, by, mode: before.mode ?? "newest" }, view());
}

/* Something was made, published, changed or thrown away since. */
export const refresh = async (stamp: string) => void (now().game?.stamp !== stamp && (await refreshed()));

/* What has another ID now, by the old one. It stays where it was on the canvas, whenever the page gets to know of it. */
const renamed = new Map<string, string>();
export function willBe(from: string, to: string) {
  renamed.set(from, to);
  renamed.delete(to);
}

export async function refreshed() {
  const all = allOf(await api.getGame());
  const ids = new Set(all.things.map((e) => e.id));
  const moved = [...renamed].filter(([from, to]) => !ids.has(from) && ids.has(to));
  const kept = (layout: Layout) => moved.reduce((l, [from, to]) => called(l, from, to), layout);
  set((s) => {
    const layout = followed(all.things, kept(s.layout), view());
    const seen = new Set(laid(all.things, layout).things.map((one) => one.path));
    return {
      ...all,
      layout,
      // What's open in the editor stays open there, by its new ID.
      editing: s.editing && { ...s.editing, shows: moved.find(([from]) => from === s.editing!.shows)?.[1] ?? s.editing.shows },
      past: s.past.map((one) => ({ ...one, layout: followed(all.things, kept(one.layout), view()) })),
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
      const { layout, flow, game, board } = now();
      if (game && board) api.saveBoard({ id: board, layout, view: flow?.getViewport() }).catch(() => {}); // it's kept the next time
    }, 600);
  };
  const stop = useCanvas.subscribe((s, before) => {
    if (s.layout !== before.layout) later();
  });
  return { later, stop: () => (clearTimeout(timer), stop()) };
}
