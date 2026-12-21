/*
 * What's going on in the scenes and the states on the canvas, and everything that can be done to one. They go by their references. The one that's selected can be played, and has
 * its objects picked and moved. How a scene looks at a moment is in player.ts. What's tried is in store.ts, so that Undo has it too.
 */
import { create } from "zustand";
import * as api from "./api.ts";
import { canPlay, idAt, laid } from "./layout.ts";
import { cellsAt, onward, type Cell } from "./player.ts";
import { hush, ready, soundFrom } from "./sounds.ts";
import { goToScene, keep, keepOnce, refreshed, useCanvas, type Over } from "./store.ts";
import type { Mode, Placed, Played, Ref, Track, Tried } from "./types.ts";

/* Someone can be in the scene twice, so they go by their key. Something that only comes on has no key. */
export type Picked = { key: string | null; object: string; asset: string };

type State = {
  /* The one that was selected last. It goes on playing while something else is selected, so it can be compared. */
  id: Ref | null;
  /* Which one of it on the canvas that is, as it can be in a frame too. */
  path: string | null;
  picked: Picked | null;
  /* Where its script is, in ms, or null while everything stands where it starts. */
  t: number | null;
  playing: boolean;
  heard: boolean;
  /* The scenes with something tried in them, as that makes them. */
  tried: Record<string, Played>;
  wrong: string;
};

const still = { picked: null, t: null, playing: false, wrong: "" };
export const useScene = create<State>(() => ({ id: null, path: null, heard: true, tried: {}, ...still }));
const set = useScene.setState;
const now = useScene.getState;

const sceneOf = (id: string | null) => useCanvas.getState().scenes.find((s) => s.id === id)?.scene;

/* "Published" shows only what's published, in a scene too. */
const modeOf = (s: { layout: { show: string } }): Mode => (s.layout.show === "published" ? "published" : "newest");

/* A scene as it's shown now. */
export function usePlayed(id: Ref | null): Played | null {
  const scene = useCanvas((s) => s.scenes.find((one) => one.id === id)?.scene);
  const mode = useCanvas(modeOf);
  const tried = useScene((s) => (id ? s.tried[id] : undefined));
  return tried ?? scene?.[mode] ?? null;
}
const playedOf = (id: string | null): Played | null => (id && now().tried[id]) || (sceneOf(id)?.[modeOf(useCanvas.getState())] ?? null);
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
  set({ picked: { key: track.owner, object: track.object, asset: track.asset } });
}

/* One of the assets that a state is put together from. */
export const pickAsset = (object: string, asset: string) => set({ picked: { key: object, object, asset } });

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
  const { playing, t } = now();
  if (!playing) return;
  if (t === null || !script) return stop();
  const next = onward(t, Math.max(0, at - last), script.length, !!played()!.repeat);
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
  const found = tries ? await api.trying(id, modeOf(canvas), over).catch(() => null) : null;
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

/* Try something else of an object. What's undefined is as the doc says again. It's over once that's shown. */
export function tryOut(id: string, key: string, what: Tried, nudged = false): Promise<void> {
  (nudged ? keepOnce : keep)();
  change(id, (over) => ({ ...over, [key]: Object.fromEntries(Object.entries({ ...over[key], ...what }).filter(([, v]) => v !== undefined)) }));
  return working[id] ?? Promise.resolve();
}

export function forget(id: string) {
  keep();
  change(id, () => ({}));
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
    if (s.selected !== before.selected) {
      const id = chosenOf(s.selected);
      if (id && id !== now().id) {
        hush();
        set({ ...still, id });
      } else if (!id) set({ picked: null });
      if (id) set({ path: s.selected[0] });
    }
    const other = modeOf(s) !== modeOf(before);
    if (other) stop();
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
