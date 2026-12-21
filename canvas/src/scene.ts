/*
 * What's going on in the scenes and the states on the canvas, and everything that can be done to one. They go by their references. The one that's selected can be played, and has
 * its objects picked and moved. How a scene looks at a moment is in player.ts. What's tried is in store.ts, so that Undo has it too,
 * and saving.ts says what of it goes in a doc.
 */
import { create } from "zustand";
import * as api from "./api.ts";
import { dropLoud } from "./balance.ts";
import { changeAct } from "./edits.ts";
import { canPlay, idAt, isState, laid, type Layout } from "./layout.ts";
import { turned } from "./moving.ts";
import { aloneOf, cellsAt, covers, onward, type Cell } from "./player.ts";
import { balanced, hush, ready, soundFrom } from "./sounds.ts";
import { backFrom, differs, forDoc, placesIn, without, withTried, type Over } from "./saving.ts";
import { keep, keepOnce, loudOf, notKept, putBack, quiet, refreshed, stepBack, tryIn, useCanvas, willBe } from "./store.ts";
import { actAt, addedAt, stepsOf, type Spot } from "./scripting.ts";
import type { Entry, Placed, Played, Ref, SceneDoc, StepPlayed, Track, Tried } from "./types.ts";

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
  /* What the panel beside the picture is for in the editor, when it isn't for what's picked: all of the object or the scene, what to add, another cue, or the sound balance. */
  panel: "whole" | "add" | "cue" | "balance" | null;
  /* The step of a scene's script that's open in the editor, from 0, and what's picked in it. */
  step: number | null;
  act: Spot | null;
  /* Whether only the step that's open plays, over and over. */
  only: boolean;
  /* What a scene's doc says once what's being written of it now is in there, for the panel to show at once. */
  soon: { ref: string; doc: SceneDoc } | null;
  /* Whether something is still being written in the docs. */
  busy: boolean;
};

const still = {
  picked: null,
  t: null,
  playing: false,
  starting: false,
  again: false,
  wrong: "",
  shift: null,
  pointed: null,
  panel: null,
  step: null,
  act: null,
};
export const useScene = create<State>(() => ({ id: null, path: null, heard: true, only: true, tried: {}, soon: null, busy: false, ...still }));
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
export function playedOf(id: string | null): Played | null {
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

/* The step that's open in the editor, as it's played and as the doc says it, or null. It can have been deleted since. */
export function stepOpen(): { n: number; doc: SceneDoc; part?: StepPlayed } | null {
  const { id, step } = now();
  const doc = step === null ? null : sceneOf(id)?.doc;
  return doc && stepsOf(doc)[step!] ? { n: step!, doc, part: playedOf(id)?.script?.parts?.[step!] } : null;
}

/* What was clicked in the editor's picture is what it does in the step that's open, at this moment or else at first. What a step adds is picked in that one. */
function spotOf(track: Track): { step: number; act: Spot } | null {
  const { id, path, t } = now();
  if (path || isStateId(id ?? "")) return null;
  if (track.part) return { step: track.part[0], act: { who: null, n: track.part[1] } };
  const open = stepOpen();
  const mine = open?.part?.acts.filter((a) => a.who === track.owner) ?? [];
  const one = mine.findLast((a) => a.at <= (t ?? 0)) ?? mine[0];
  return one ? { step: open!.n, act: { who: one.who, n: one.n } } : null;
}

/* An asset's object in the scene, or else what only comes on. */
export function pick(track: Track | Placed | null) {
  settle();
  if (!track) return set({ picked: null, act: null, panel: null });
  if ("key" in track) return set({ picked: { key: track.key, object: track.object, asset: track.shows }, act: null, panel: null });
  set({ panel: null, act: null, ...spotOf(track), picked: { key: track.owner, object: track.object, asset: track.asset, piece: track.piece } });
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
  if (playing && heard && t !== null) soundFrom(played()?.script?.sounds ?? [], t, loudOf);
  else hush();
}

/* What's played: all of it, or in the editor only the step that's open. */
function range(): [number, number] | null {
  const part = now().only ? stepOpen()?.part : null;
  return part ? [part.at, Math.max(part.at + 1, part.ends)] : null;
}

function tick(at: number) {
  const script = played()?.script;
  const { playing, again, t } = now();
  if (!playing) return;
  if (t === null || !script) return stop();
  const only = range();
  const [from, to] = only ?? [0, script.length];
  const next = onward(t - from, Math.max(0, at - last), to - from, !!only || again || !!played()!.repeat);
  last = Math.max(last, at);
  set({ t: from + next.t, playing: !next.over });
  if (next.again) sound();
  if (!next.over) frame = requestAnimationFrame(tick);
}

export async function play() {
  const script = played()?.script;
  if (!script || now().playing || now().starting) return;
  const { id } = now();
  quiet(); // what's heard by itself
  set({ starting: true });
  await ready(script.sounds);
  if (now().id !== id || !now().starting) return; // it was stopped before it began
  const [from, to] = range() ?? [0, script.length];
  const { t } = now(); // it can have been put elsewhere since
  set({ t: t === null || t < from || t >= to - 1 ? from : t, playing: true, starting: false });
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

/* Go to another moment, and on from there if it's playing. Only outside the step that plays by itself does it stop. */
export function seek(t: number) {
  const { playing, starting } = now();
  const to = Math.max(0, Math.min(Math.round(t), (played()?.script?.length ?? 1) - 1));
  const only = range();
  if (starting) return set({ t: to });
  if (!playing || (only && (to < only[0] || to >= only[1]))) return scrub(to);
  set({ t: to });
  last = performance.now();
  sound();
}

/* Hear it from this moment on, whether it's playing already or not. */
export function playAt(t: number) {
  seek(Math.min(t, (played()?.script?.length ?? 0) - 50));
  void play();
}

/* Only one is heard at a time: a scene, or a sound by itself. */
useCanvas.subscribe((s, before) => {
  if (s.playing && !before.playing) pause();
});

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
export function placeOf(id: string, key: string): { field: "at" | "offset" | "to"; at: [number, number]; spot?: Spot } | null {
  const p = playedOf(id);
  const mine = !isStateId(id) && now().id === id ? placeInStep(key) : null;
  if (mine) return mine;
  if (!isStateId(id) && now().t !== null) return null;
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

/* Where what's picked in a step goes to, or is, while it's shown right there. What follows an object is where that is. */
function placeInStep(key: string): ReturnType<typeof placeOf> {
  const { act, t } = now();
  const open = act && stepOpen();
  if (!act || !open?.part || t === null) return null;
  const step = stepsOf(open.doc)[open.n];
  const near = (at: number) => Math.abs(t - at) <= NEAR;
  const [does, added] = [actAt(step, act), addedAt(step, act)];
  const played = act.who === null ? open.part.adds[act.n] : open.part.acts.find((a) => a.who === act.who && a.n === act.n);
  if (!played) return null;
  const [starts, ends] = [played.at, played.at + (played.ms ?? 0)];
  if (does && key === act.who) {
    if (does.to) return near(ends) ? { field: "to", at: does.to, spot: act } : null;
    return does.at && t >= starts && t <= ends + NEAR ? { field: "at", at: does.at, spot: act } : null;
  }
  if (!added?.at || added.follows || key !== `+${now().picked?.asset}`) return null;
  if (!added.to) return { field: "at", at: added.at, spot: act };
  if (near(ends)) return { field: "to", at: added.to, spot: act };
  return near(starts) ? { field: "at", at: added.at, spot: act } : null;
}
const NEAR = 60; // ms, since most effects start from nothing

/*
 * Whether it can be moved now. In a scene that's where it starts, or where a step has it go, since that's what its doc says, and what fills it stays where
 * it is. A piece is moved at any moment.
 */
export function canMove(id: string, key: string): boolean {
  const place = placeOf(id, key);
  if (!place) return false;
  if (isStateId(id) || place.spot) return true;
  const { size, still } = playedOf(id)!;
  const lead = still?.find((track) => track.owner === key);
  return now().t === null && !!lead && !covers({ track: lead, cell: 0, x: lead.points[0][1], y: lead.points[0][2] }, size!);
}

async function moveBy(id: string, key: string, x: number, y: number, nudged = false): Promise<void> {
  const place = placeOf(id, key);
  // A piece's place is in its first piece's own frame, which can be turned.
  const lead = isStateId(id) ? playedOf(id)?.pieces?.[0].turn : 0;
  if (lead) [x, y] = turned(x, y, -lead).map(Math.round);
  if (place?.spot) return void (await changeAct(id, now().step!, place.spot, { [place.field]: [place.at[0] + x, place.at[1] + y] }));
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

let resting = 0;
/* What was moved with the arrow keys goes in the doc now, before anything else is picked. */
export function settle() {
  if (!resting) return;
  clearTimeout(resting);
  resting = 0;
  void drop();
}
const ARROWS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

/* Move the one that's picked with an arrow key, by eight pixels with Shift. Says whether it did. */
export function nudge({ key, shiftKey }: { key: string; shiftKey: boolean }): boolean {
  const { id, picked } = now();
  const mine = id && (isStateId(id) ? picked?.piece : (picked?.key ?? (picked && `+${picked.asset}`)));
  const by = ARROWS[key];
  if (!by || !mine || !canMove(id, mine)) return false;
  const far = shiftKey ? 8 : 1;
  if (placeOf(id, mine)?.spot) {
    // Each change of a step takes assetcraft a moment, so many small steps are one.
    const { shift } = now();
    const [x, y] = shift?.key === mine ? [shift.x, shift.y] : [0, 0];
    drag(id, mine, x + by[0] * far, y + by[1] * far);
    clearTimeout(resting);
    resting = window.setTimeout(settle, 500);
    return true;
  }
  void moveBy(id, mine, by[0] * far, by[1] * far, true);
  return true;
}

export function undo() {
  if (dropLoud()) return;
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

/* Has the scenes go along with what's selected, tried and shown on the canvas. Returns how to stop. */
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
    if (s.loud !== before.loud || s.game !== before.game) balanced(loudOf);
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
  return () => {
    stops();
    hush();
    document.removeEventListener("visibilitychange", away);
  };
}
