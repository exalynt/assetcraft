/* The sound balance: how loud each sound is beside the others, wherever it's played. A state's or a scene's own volume of it comes on top. */
import { isSound } from "./changing.ts";
import { actsOf, addsOf, stepsOf } from "./scripting.ts";
import type { Asset, Game, GameObject, Played, Scene, State } from "./types.ts";

export const percent = (volume: number) => `${Math.round(volume * 100)}%`;

const LEAST = 0.01; // what one of several never goes under, or how loud it is beside the others would be lost
const fine = (volume: number) => Math.round(volume * 1000) / 1000;

/*
 * What changes when this one is moved to there, from how loud they all were when that began. When it's one of those that are picked, the others change
 * by the same share, so that they stay as they are beside each other, and none of them goes over 100%. One that's at nothing has no share, so it moves alone.
 */
export function movedTo(from: Record<string, number>, picked: string[], id: string, to: number): Record<string, number> {
  const those = picked.includes(id) ? picked.filter((one) => one in from) : [id];
  if (those.length < 2 || !from[id]) return { [id]: fine(Math.min(1, Math.max(0, to))) };
  const by = Math.min(Math.max(to, LEAST) / from[id], 1 / Math.max(...those.map((one) => from[one])));
  return Object.fromEntries(those.map((one) => [one, fine(from[one] * by)]));
}

/* Another click on what's picked by itself lets go of it, and with `more`, it only goes with the others or no longer does. */
export const pickedWith = (picked: string[], ids: string[], more = false) => {
  if (more) return ids.every((id) => picked.includes(id)) ? picked.filter((id) => !ids.includes(id)) : [...new Set([...picked, ...ids])];
  return isAll(picked, ids) ? [] : ids;
};
export const isAll = (picked: string[], ids: string[]) => ids.length > 0 && ids.length === picked.length && ids.every((id) => picked.includes(id));

/* The sounds of one object, under its name. */
export type Group = { id: string; name: string; sounds: Asset[] };

const refOf = (asset: Asset) => `object:${asset.object}#${asset.name}`;
const grouped = (game: Game, is: (asset: Asset) => boolean, called = (object: GameObject) => object.name): Group[] =>
  game.objects
    .map((o) => ({ id: o.id, name: called(o), sounds: game.assets.filter((a) => a.object === o.id && isSound(a) && is(a)) }))
    .filter((group) => group.sounds.length);

const shownIn = (states: State[]) => new Set(states.flatMap((s) => s.pieces.map((p) => p.shows)));

/* All of its own, and after those, the ones of others that its states play. */
export function soundsOf(game: Game, object: GameObject): Group[] {
  const played = shownIn(game.states.filter((s) => s.object === object.id));
  const called = (o: GameObject) => (o.id === object.id ? o.name : `${o.name}, in ${object.name}’s states`);
  const all = grouped(game, (a) => a.object === object.id || played.has(refOf(a)), called);
  return all.toSorted((a, b) => Number(b.id === object.id) - Number(a.id === object.id));
}

/* All that's heard in a scene: what's there all the time, what a step brings on, and what the states in it play. */
export function soundsIn(game: Game, scene: Pick<Scene, "doc">, played: Played | null): Group[] {
  const heard = new Set([...(played?.objects ?? []).map((o) => o.shows), ...(played?.script?.sounds ?? []).map((s) => s.asset)]);
  const steps = scene.doc ? stepsOf(scene.doc) : [];
  const added = new Set(steps.flatMap((step) => addsOf(step).map((a) => a.shows)));
  const does = (played?.objects ?? []).flatMap((o) =>
    [o.state, ...steps.flatMap((step) => actsOf(step, o.key).map((act) => act.play))].map((id) => `object:${o.object}#${id}`),
  );
  const pieces = shownIn(game.states.filter((s) => does.includes(s.ref)));
  return grouped(game, (a) => heard.has(a.id) || added.has(refOf(a)) || pieces.has(refOf(a)));
}

/* The states and the scenes that have a sound come on by themselves, and how loud it is there without the balance. */
export type Plays = { ref: string; kind: "state" | "scene"; name: string; volumes: number[] };

export function playsIn(game: Game, asset: Asset): Plays[] {
  const ref = refOf(asset);
  const those = (list: { shows: string; volume?: unknown }[]) => [...new Set(list.filter((one) => one.shows === ref).map((one) => Number(one.volume ?? 1)))];
  const states = game.states.map((s) => ({ ref: s.ref, kind: "state" as const, name: s.object === asset.object ? s.short : s.name, volumes: those(s.pieces) }));
  const scenes = game.scenes.map((s) => ({
    ...{ ref: s.ref, kind: "scene" as const, name: s.name },
    volumes: s.doc ? those([...s.doc.objects, ...stepsOf(s.doc).flatMap(addsOf)]) : [],
  }));
  return [...states, ...scenes].filter((one) => one.volumes.length);
}
