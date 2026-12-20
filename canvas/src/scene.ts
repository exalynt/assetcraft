/* The scene that's open: what's known of it, and everything that can be done to it. How it's shown at a moment is in player.ts. */
import { create } from "zustand";
import * as api from "./api.ts";
import { cellsAt, onward } from "./player.ts";
import { hush, ready, soundFrom } from "./sounds.ts";
import { refreshed, showOnBoard, useCanvas } from "./store.ts";
import type { Asset, Mode, Placed, Played, Scene, Track, Tried } from "./types.ts";

/* Someone can be in the scene twice, so they go by their key. Something that only comes on has no key. */
export type Picked = { key: string | null; object: string; asset: string };

type State = {
  id: string | null;
  mode: Mode;
  /* What's tried of each object, and the scene as that makes it. */
  over: Record<string, Tried>;
  tried: Played | null;
  picked: Picked | null;
  /* Where the script is, in ms, or null while everything stands where it starts. */
  t: number | null;
  playing: boolean;
  heard: boolean;
  wrong: string;
};

const closed = { over: {}, tried: null, picked: null, t: null, playing: false, wrong: "" };
export const useScene = create<State>(() => ({ id: null, mode: "newest", heard: true, ...closed }));
const set = useScene.setState;
const now = useScene.getState;

export const sceneOf = (id: string | null): Scene | undefined => useCanvas.getState().game?.scenes.find((s) => s.id === id);

/* The scene as it's shown now. */
export const playedOf = (s: State, scene: Scene | undefined): Played | null => s.tried ?? scene?.[s.mode] ?? null;
export function usePlayed(): Played | null {
  const id = useScene((s) => s.id);
  const scene = useCanvas((s) => s.game?.scenes.find((one) => one.id === id));
  return useScene((s) => playedOf(s, scene));
}
const played = () => playedOf(now(), sceneOf(now().id));

/* Its pictures at this moment: those of the script, or everything as it stands. */
export function tracksNow(p: Played, t: number | null): Track[] {
  return (t === null ? p.still : p.script?.tracks) ?? [];
}

// ---------------------------------------------------------------- opening

const HASH = "#scene:";

export function openScene(id: string) {
  if (now().id === id) return;
  hush();
  set({ id, ...closed });
  if (location.hash !== HASH + id) location.hash = HASH + id;
}

export function closeScene() {
  hush();
  set({ id: null, ...closed });
  if (location.hash.startsWith(HASH)) history.pushState(null, "", location.pathname);
}

/* Back and forward in the browser go from scene to scene, and to the canvas. */
export function followHash() {
  const go = () => {
    const id = location.hash.startsWith(HASH) ? decodeURIComponent(location.hash.slice(HASH.length)) : null;
    if (id && sceneOf(id)) openScene(id);
    else if (now().id) closeScene();
  };
  go();
  addEventListener("hashchange", go);
  addEventListener("popstate", go);
  return () => (removeEventListener("hashchange", go), removeEventListener("popstate", go));
}

/* Out of the scene, to where this asset is on the canvas. */
export function toBoard(asset: Asset) {
  closeScene();
  showOnBoard(asset);
}

/* An asset's object in the scene, or else what only comes on. */
export function pick(track: Track | Placed | null) {
  if (!track) return set({ picked: null });
  if ("key" in track) return set({ picked: { key: track.key, object: track.object, asset: track.shows } });
  set({ picked: { key: track.owner, object: track.object, asset: track.asset } });
}

// ---------------------------------------------------------------- playing

function sound() {
  const { playing, heard, t } = now();
  const sounds = played()?.script?.sounds ?? [];
  if (playing && heard && t !== null) soundFrom(sounds, t);
  else hush();
}

export async function play() {
  const script = played()?.script;
  if (!script || now().playing) return;
  const id = now().id;
  const t = now().t;
  await ready(script.sounds);
  if (now().id !== id) return;
  set({ t: t === null || t >= script.length - 1 ? 0 : t, playing: true });
  sound();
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

/* So many ms went by. */
export function tick(ms: number) {
  const p = played();
  const { playing, t } = now();
  if (!playing || t === null || !p?.script) return;
  const next = onward(t, ms, p.script.length, !!p.repeat);
  set({ t: next.t, playing: !next.over });
  if (next.again) sound();
}

export function hear(heard: boolean) {
  set({ heard });
  sound();
}

// ---------------------------------------------------------------- trying

let asked = 0;

/* assetcraft works out the timing, so it's asked for the scene with what's tried. */
async function work() {
  const mine = ++asked;
  const { id, mode, over } = now();
  if (!id) return;
  const tries = Object.values(over).some((o) => Object.keys(o).length);
  const tried = tries ? await api.trying(id, mode, over).catch(() => null) : null;
  if (mine !== asked || now().id !== id) return;
  if (tries && (!tried || !("notes" in tried))) return set({ wrong: tried && "said" in tried ? tried.said : "assetcraft doesn't answer." });
  set({ tried: tried as Played | null, wrong: "" });
  sound();
}

export function show(mode: Mode) {
  set({ mode, tried: null });
  void work();
}

/* Try something else of an object. What's undefined is as the doc says again. */
export function tryOut(key: string, what: Tried) {
  set((s) => {
    const mine = Object.fromEntries(Object.entries({ ...s.over[key], ...what }).filter(([, v]) => v !== undefined)) as Tried;
    return { over: { ...s.over, [key]: mine } };
  });
  return work();
}

export function forget() {
  set({ over: {}, tried: null, wrong: "" });
  return work();
}

export const placesOf = (over: Record<string, Tried>) =>
  Object.fromEntries(Object.entries(over).flatMap(([key, o]) => (o.at ? [[key, o.at] as const] : []))) as Record<string, [number, number]>;

/* Write where things stand in the scene's doc. What else is tried stays tried. */
export async function savePlaces() {
  const { id, over } = now();
  const at = placesOf(over);
  if (!id || !Object.keys(at).length) return;
  const said = await api.place(id, at).catch(() => ({ ok: false, said: "assetcraft doesn't answer." }));
  if (!said.ok) return set({ wrong: said.said });
  await refreshed().catch(() => {});
  if (now().id !== id) return;
  set((s) => ({
    over: Object.fromEntries(
      Object.entries(s.over).map(([key, { at: there, ...rest }]) => [key, there && there.join() !== at[key]?.join() ? { ...rest, at: there } : rest]),
    ),
  }));
  await work();
}

/* The game changed, so what's tried is worked out again with it. */
export function keepUp() {
  return useCanvas.subscribe((s, before) => {
    const { id } = now();
    if (!id || !s.game || s.game === before.game) return;
    if (!s.game.scenes.some((one) => one.id === id)) return closeScene();
    void work();
  });
}

/* What's there at this moment, for whoever points at it. */
export function cellsNow(still: number) {
  const p = played();
  const { t } = now();
  return p ? cellsAt(tracksNow(p, t), t ?? still) : [];
}
