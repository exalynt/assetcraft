/*
 * What's going on in the scenes and the states on the canvas, and everything that can be done to one. They go by their references. The one that's selected can be played, and has
 * its objects picked and moved. How a scene looks at a moment is in player.ts. What's tried is in store.ts, so that Undo has it too.
 */
import { create } from "zustand";
import * as api from "./api.ts";
import { canPlay, idAt, isState, laid, type Layout } from "./layout.ts";
import { aloneOf, cellsAt, onward, type Cell } from "./player.ts";
import { hush, ready, soundFrom } from "./sounds.ts";
import { goToScene, keep, keepOnce, refreshed, useCanvas, type Over } from "./store.ts";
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
  /* Whether it starts over at its end, also when it wouldn't by itself. */
  again: boolean;
  heard: boolean;
  /* The scenes with something tried in them, as that makes them. */
  tried: Record<string, Played>;
  wrong: string;
};

const still = { picked: null, t: null, playing: false, again: false, wrong: "" };
export const useScene = create<State>(() => ({ id: null, path: null, heard: true, tried: {}, ...still }));
const set = useScene.setState;
const now = useScene.getState;

export const isStateId = (id: string) => {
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
  if (!track) return set({ picked: null });
  if ("key" in track) return set({ picked: { key: track.key, object: track.object, asset: track.shows } });
  set({ picked: { key: track.owner, object: track.object, asset: track.asset, piece: track.piece } });
}

/* One of the assets that a state is put together from. */
export const pickAsset = (object: string, asset: string) => set({ picked: { key: object, object, asset } });

/* Have this one in the editor, at this moment. */
export function have(id: string, t: number | null, again = false) {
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
  if (!script || now().playing) return;
  const { id, t } = now();
  await ready(script.sounds);
  if (now().id !== id || now().playing) return;
  set({ t: t === null || t >= script.length - 1 ? 0 : t, playing: true });
  sound();
  last = performance.now();
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(tick);
}

export function pause() {
  if (!now().playing) return;
  set({ playing: false });
  hush();
}

/* Back to how it starts, where things can be moved. */
export function stop() {
  set({ t: null, playing: false });
  hush();
}

export function scrub(t: number) {
  set({ t, playing: false });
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
  if (tries && (!found || !("notes" in found))) return set({ wrong: found && "said" in found ? found.said : "assetcraft doesn't answer." });
  set((s) => {
    const tried = { ...s.tried };
    delete tried[id];
    return { tried: found ? { ...tried, [id]: found as Played } : tried, wrong: "" };
  });
  if (now().id === id && now().playing) sound();
}
const workAgain = (id: string) => (working[id] = work(id));

const change = (id: string, how: (over: Over) => Over) =>
  useCanvas.setState((s) => {
    const next = Object.fromEntries(Object.entries(how(overOf(s, id))).filter(([, tried]) => Object.keys(tried).length));
    const rest = { ...s.over };
    delete rest[id];
    return { over: Object.keys(next).length ? { ...rest, [id]: next } : rest };
  });

/* Try something else of an object, or of a state's piece. What's undefined is as the doc says again. It's over once that's shown. */
export function tryOut(id: string, key: string, what: Tried, nudged = false): Promise<void> {
  (nudged ? keepOnce : keep)();
  const cues = (before: Tried | undefined) => (what.cues ? { cues: { ...before?.cues, ...what.cues } } : {});
  change(id, (over) => ({
    ...over,
    [key]: Object.fromEntries(Object.entries({ ...over[key], ...what, ...cues(over[key]) }).filter(([, v]) => v !== undefined)),
  }));
  return working[id] ?? Promise.resolve();
}

export function forget(...ids: string[]) {
  keep();
  for (const id of ids) change(id, () => ({}));
}

export const placesOf = (over: Over) =>
  Object.fromEntries(Object.entries(over).flatMap(([key, o]) => (o.at ? [[key, o.at] as const] : []))) as Record<string, [number, number]>;

/* Write where things stand in the scene's doc. What else is tried stays tried. */
export async function savePlaces(id: string) {
  const at = placesOf(overOf(useCanvas.getState(), id));
  if (!Object.keys(at).length) return;
  const said = await api.place(id, at).catch(() => ({ ok: false, said: "assetcraft doesn't answer." }));
  if (!said.ok) return set({ wrong: said.said });
  await refreshed().catch(() => {});
  change(id, (over) =>
    Object.fromEntries(
      Object.entries(over).map(([key, { at: there, ...rest }]) => [key, there && there.join() !== at[key]?.join() ? { ...rest, at: there } : rest]),
    ),
  );
}

/* Write all that's tried of a state's pieces in its object's doc, the cues too. What was tried since stays tried. */
export async function savePieces(id: string) {
  const over = overOf(useCanvas.getState(), id);
  if (!Object.keys(over).length) return;
  const said = await api.tune(id, over).catch(() => ({ ok: false, said: "assetcraft doesn't answer." }));
  if (!said.ok) return set({ wrong: said.said });
  await refreshed().catch(() => {});
  change(id, (now) => Object.fromEntries(Object.entries(now).filter(([key, tried]) => tried !== over[key])));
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
  const away = () => document.hidden && pause();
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
