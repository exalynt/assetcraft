/*
 * What's going on in the scenes and the states on the canvas, and everything that can be done to one. They go by their references. The one that's selected can be played, and has
 * its objects picked and moved. How a scene looks at a moment is in player.ts. What's tried is in store.ts, so that Undo has it too,
 * and saving.ts says what of it goes in a doc.
 */
import { create } from "zustand";
import * as api from "./api.ts";
import { canPlay, idAt, isState, laid, type Layout } from "./layout.ts";
import { aloneOf, cellsAt, covers, onward, type Cell } from "./player.ts";
import { hush, ready, soundFrom } from "./sounds.ts";
import { backFrom, differs, forDoc, placesIn, without, withTried, type Over } from "./saving.ts";
import { goToScene, keep, keepOnce, notKept, putBack, refreshed, stepBack, tryIn, useCanvas, willBe } from "./store.ts";
import type { Entry, Placed, Played, Ref, Track, Tried } from "./types.ts";

/* Someone can be in the scene twice, so they go by their key. Something that only comes on has no key. `piece` is the key of one of a state's pieces. */
export type Picked = { key: string | null; object: string; asset: string; piece?: string };

type State = {
  /* The one that was selected last, or that's in the editor, where an asset can be by itself too. It goes on playing while something else is selected. */
  id: string | null;
  /* Which one of it on the canvas that is, as it can be on a branch too. The one in the editor isn't on it. */
  path: string | null;
  picked: Picked | null;
  /* Where its script is, in ms, or null while everything stands where it starts. */
  t: number | null;
  playing: boolean;
  /* It was asked to play, and its sounds are still on their way. */
  starting: boolean;
  /* Whether it starts over at its end, also when it wouldn't by itself. */
  again: boolean;
  heard: boolean;
  /* The scenes with something tried in them, as that makes them. */
  tried: Record<string, Played>;
  wrong: string;
  /* What's being dragged, by its key, and how far from where it was. It goes along with the pointer before it's tried. */
  shift: { id: string; key: string; x: number; y: number } | null;
  /* The layer that's pointed at in their list. */
  pointed: string | null;
  /* What the panel beside the picture is for in the editor, when it isn't for what's picked: all of the object or the scene, what to add, or another cue. */
  panel: "whole" | "add" | "cue" | null;
  /* Whether something is still being written in the docs. */
  busy: boolean;
};

const still = { picked: null, t: null, playing: false, starting: false, again: false, wrong: "", shift: null, pointed: null, panel: null };
export const useScene = create<State>(() => ({ id: null, path: null, heard: true, tried: {}, busy: false, ...still }));
const set = useScene.setState;
const now = useScene.getState;

const isStateId = (id: string) => {
  const scene = sceneOf(id);
  return !!scene && isState(scene);
};
const sceneOf = (id: string | null) => useCanvas.getState().scenes.find((s) => s.id === id)?.scene;

const modeOf = (s: { layout: Layout }) => s.layout.mode;

const entryOf = (s: { entries: Entry[] }, id: string | null) => s.entries.find((e) => e.id === id);

/* A scene or a state as it's shown now, or an asset by itself. */
export function usePlayed(id: string | null): Played | null {
  const scene = useCanvas((s) => s.scenes.find((one) => one.id === id)?.scene);
  const entry = useCanvas((s) => entryOf(s, id));
  const mode = useCanvas(modeOf);
  const tried = useScene((s) => (id ? s.tried[id] : undefined));
  return tried ?? scene?.[mode] ?? (entry ? aloneOf(entry) : null);
}
function playedOf(id: string | null): Played | null {
  const canvas = useCanvas.getState();
  const entry = entryOf(canvas, id);
  return (id && now().tried[id]) || (sceneOf(id)?.[modeOf(canvas)] ?? (entry ? aloneOf(entry) : null));
}
const played = () => playedOf(now().id);

/* The scene or the state that's selected, when nothing else is. */
export function chosenOf(selected: string[]): Ref | null {
  const id = selected.length === 1 ? idAt(selected[0]) : "";
  return canPlay(id) ? id : null;
}
export const useChosen = () => useCanvas((s) => chosenOf(s.selected));

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/* What's in this scene at this moment. While it doesn't play, each thing goes on by itself, all from one moment. */
export function cellsNow(id: string): Cell[] {
  const p = playedOf(id);
  const t = now().id === id ? now().t : null;
  return p ? cellsAt((t === null ? p.still : p.script?.tracks) ?? [], t ?? (calm() ? 0 : performance.now())) : [];
}

/* An asset's object in the scene, or else what only comes on. */
export function pick(track: Track | Placed | null) {
  if (!track) return set({ picked: null, panel: null });
  if ("key" in track) return set({ picked: { key: track.key, object: track.object, asset: track.shows }, panel: null });
  set({ panel: null, picked: { key: track.owner, object: track.object, asset: track.asset, piece: track.piece } });
}

/* One of the assets that a state is put together from. */
export const pickAsset = (object: string, asset: string) => set({ picked: { key: object, object, asset } });

/* Have this one in the editor, at this moment. There's none when the object that's open has nothing yet. */
export function have(id: string | null, t: number | null, again = false) {
  hush();
  set({ ...still, id, path: null, t, again });
}

/* Back to the one that's selected on the canvas. */
export function haveSelected() {
  const { selected } = useCanvas.getState();
  hush();
  set({ ...still, id: chosenOf(selected), path: selected[0] ?? null });
}

// ---------------------------------------------------------------- playing

let frame = 0;
let last = 0;

function sound() {
  const { playing, heard, t } = now();
  if (playing && heard && t !== null) soundFrom(played()?.script?.sounds ?? [], t);
  else hush();
}

function tick(at: number) {
  const script = played()?.script;
  const { playing, again, t } = now();
  if (!playing) return;
  if (t === null || !script) return stop();
  const next = onward(t, Math.max(0, at - last), script.length, again || !!played()!.repeat);
  last = Math.max(last, at);
  set({ t: next.t, playing: !next.over });
  if (next.again) sound();
  if (!next.over) frame = requestAnimationFrame(tick);
}

export async function play() {
  const script = played()?.script;
  if (!script || now().playing || now().starting) return;
  const { id, t } = now();
  set({ starting: true });
  await ready(script.sounds);
  if (now().id !== id || !now().starting) return; // it was stopped before it began
  set({ t: t === null || t >= script.length - 1 ? 0 : t, playing: true, starting: false });
  sound();
  last = performance.now();
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(tick);
}

export function pause() {
  if (!now().playing && !now().starting) return;
  set({ playing: false, starting: false });
  hush();
}

/* Back to how it starts, where things can be moved. */
export function stop() {
  set({ t: null, playing: false, starting: false });
  hush();
}

export function scrub(t: number) {
  set({ t, playing: false, starting: false });
  hush();
}

export function hear(heard: boolean) {
  set({ heard });
  sound();
}

// ---------------------------------------------------------------- trying

const asked: Record<string, number> = {};
const working: Record<string, Promise<void>> = {};
const NOTHING: Over = {};
const NO_ANSWER = { ok: false, said: "assetcraft doesn't answer." };

export const overOf = (s: { over: Record<string, Over> }, id: string): Over => s.over[id] ?? NOTHING;

/* assetcraft works out the timing, so it's asked for the scene with what's tried. */
async function work(id: string) {
  const mine = (asked[id] = (asked[id] ?? 0) + 1);
  const canvas = useCanvas.getState();
  const over = overOf(canvas, id);
  const tries = !!sceneOf(id) && Object.keys(over).length > 0;
  const ask = isStateId(id) ? api.tryingState : api.trying;
  const found = tries ? await ask(id, modeOf(canvas), over).catch(() => null) : null;
  if (mine !== asked[id]) return;
  if (tries && (!found || !("notes" in found))) return set({ wrong: found && "said" in found ? found.said : NO_ANSWER.said });
  set((s) => {
    const tried = { ...s.tried };
    delete tried[id];
    return { tried: found ? { ...tried, [id]: found as Played } : tried, wrong: "" };
  });
  if (now().id === id && now().playing) sound();
}
const workAgain = (id: string) => (working[id] = work(id));

/*
 * Change something of an object, or of a state's piece. What goes in its doc is written there by itself, and what's undefined is no longer tried. With
 * `nudged` it's one of many small steps, which are written once they're over. This is over once the change is shown.
 */
export function tryOut(id: string, key: string, what: Tried, nudged = false): Promise<void> {
  const canvas = useCanvas.getState();
  const scene = sceneOf(id);
  if (!scene) return Promise.resolve();
  const back = backFrom(scene, modeOf(canvas), overOf(canvas, id), key, what);
  if (!differs(what, back)) return Promise.resolve();
  (nudged ? keepOnce : keep)({ [id]: { [key]: back } });
  tryIn(id, (over) => withTried(over, { [key]: what }));
  save(id, nudged ? 600 : 0);
  return working[id] ?? Promise.resolve();
}

// ---------------------------------------------------------------- moving things

/* The place of a state's piece, or of an object where a scene starts, and what its doc calls that. Null when there's no such place. */
function placeOf(id: string, key: string): { field: "at" | "offset"; at: [number, number] } | null {
  const p = playedOf(id);
  const tried = overOf(useCanvas.getState(), id)[key];
  if (!isStateId(id)) {
    const one = p?.objects?.find((o) => o.key === key && !o.sound);
    return one ? { field: "at", at: tried?.at ?? one.at } : null;
  }
  const piece = p?.pieces?.slice(1).find((one) => one.key === key);
  // One that follows a spot is only moved away from that, and still goes where it goes.
  if (piece?.follows) return piece.place ? { field: "offset", at: tried?.offset ?? piece.offset ?? [0, 0] } : null;
  const at = tried?.at ?? piece?.place;
  return at ? { field: "at", at } : null;
}

/*
 * Whether it can be moved now. In a scene that's only where it starts, since that's what its doc says, and what fills it stays where it is. A piece is
 * moved at any moment.
 */
export function canMove(id: string, key: string): boolean {
  if (!placeOf(id, key)) return false;
  if (isStateId(id)) return true;
  const { size, still } = playedOf(id)!;
  const lead = still?.find((track) => track.owner === key);
  return now().t === null && !!lead && !covers({ track: lead, cell: 0, x: lead.points[0][1], y: lead.points[0][2] }, size!);
}

function moveBy(id: string, key: string, x: number, y: number, nudged = false): Promise<void> {
  const place = placeOf(id, key);
  return place ? tryOut(id, key, { [place.field]: [place.at[0] + x, place.at[1] + y] }, nudged) : Promise.resolve();
}

export const drag = (id: string, key: string, x: number, y: number) => set({ shift: { id, key, x, y } });

/* It stays where it was let go of until that's what is shown anyway. */
export async function drop() {
  const { shift } = now();
  if (!shift) return;
  if (shift.x || shift.y) await moveBy(shift.id, shift.key, shift.x, shift.y);
  if (now().shift === shift) set({ shift: null });
}

const ARROWS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

/* Move the one that's picked with an arrow key, by eight pixels with Shift. Says whether it did. */
export function nudge({ key, shiftKey }: { key: string; shiftKey: boolean }): boolean {
  const { id, picked } = now();
  const mine = id && (isStateId(id) ? picked?.piece : picked?.key);
  const by = ARROWS[key];
  if (!by || !mine || !canMove(id, mine)) return false;
  const far = shiftKey ? 8 : 1;
  void moveBy(id, mine, by[0] * far, by[1] * far, true);
  return true;
}

export function undo() {
  const { put, edit } = stepBack();
  for (const id of put) save(id);
  if (!edit) return;
  if (edit.renamed) willBe(edit.renamed[1], edit.renamed[0]);
  void inTurn(async () => {
    const said = await api.undo(edit.undo).catch(() => NO_ANSWER);
    if (!said.ok) return set({ wrong: said.said });
    await refreshed().catch(() => {});
    if (edit.took) putBack(edit.took);
    const { editing, things } = useCanvas.getState();
    if (!editing?.object || (editing.shows === edit.shows && now().id === edit.shows)) return;
    useCanvas.setState({ editing: { ...editing, shows: edit.shows } });
    if (things.some((e) => e.id === edit.shows)) have(edit.shows!, 0, true);
  });
}

// ---------------------------------------------------------------- writing it in the docs

const waiting = new Map<string, number>();
/* One after the other, since two states can be in the same file. */
let writing: Promise<unknown> = Promise.resolve();
let left = 0;

/* Do this once all that was changed before it is written. */
export function inTurn<T>(does: () => Promise<T>): Promise<T> {
  saveNow();
  left++;
  set({ busy: true });
  const mine = writing.then(does).finally(() => set({ busy: --left > 0 || waiting.size > 0 }));
  writing = mine.catch(() => {});
  return mine;
}

function save(id: string, after = 0) {
  clearTimeout(waiting.get(id));
  waiting.delete(id);
  set({ busy: true });
  if (after) waiting.set(id, window.setTimeout(save, after, id));
  else void inTurn(() => write(id));
}
const saveNow = () => [...waiting.keys()].forEach((id) => save(id));

/* What can't be written is put back, with why. */
async function write(id: string) {
  const what = forDoc(id, overOf(useCanvas.getState(), id));
  if (!Object.keys(what).length) return;
  const said = await (id.startsWith("scene:") ? api.place(id, placesIn(what)) : api.tune(id, what)).catch(() => NO_ANSWER);
  if (said.ok) await refreshed().catch(() => {});
  else notKept(id);
  tryIn(id, (over) => without(over, what));
  if (said.ok) return;
  await working[id];
  set({ wrong: said.said });
}

// ---------------------------------------------------------------- going along with the canvas

/* A link to a scene or a state goes to it. It's gone from the address then, so that opening the page again leaves the view where it was. */
function followLink(): boolean {
  const id = decodeURIComponent(location.hash.slice(1));
  if (!canPlay(id)) return false;
  history.replaceState(null, "", location.pathname);
  goToScene(id);
  return true;
}

/* Has the scenes go along with what's selected, tried and shown on the canvas. Returns whether a link went to one, and how to stop. */
export function keepUp() {
  const stops = useCanvas.subscribe((s, before) => {
    if (s.selected !== before.selected && !s.editing) {
      const id = chosenOf(s.selected);
      if (id && id !== now().id) {
        hush();
        set({ ...still, id });
      } else if (!id) set({ picked: null });
      if (id) set({ path: s.selected[0] });
    }
    const other = modeOf(s) !== modeOf(before);
    if (other) {
      if (s.editing?.object) scrub(0);
      else stop();
    }
    if (s.over !== before.over || s.game !== before.game || other)
      for (const id of new Set([...Object.keys(s.over), ...Object.keys(before.over)]))
        if (s.game !== before.game || other || s.over[id] !== before.over[id]) void workAgain(id);
    const { path, t } = now();
    if (path && t !== null && (s.layout !== before.layout || s.things !== before.things) && !laid(s.things, s.layout).things.some((one) => one.path === path))
      stop();
  });
  // A page that isn't seen gets no frames, and its sounds would go on alone.
  const away = () => {
    if (!document.hidden) return;
    pause();
    saveNow();
  };
  document.addEventListener("visibilitychange", away);
  addEventListener("hashchange", followLink);
  const stopAll = () => {
    stops();
    hush();
    document.removeEventListener("visibilitychange", away);
    removeEventListener("hashchange", followLink);
  };
  return { linked: followLink(), stop: stopAll };
}
