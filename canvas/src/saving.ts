/*
 * What's changed of a scene or a state goes in its doc by itself, and Undo writes what was there before. This works out what goes in there, and what
 * was there, with no React in it. scene.ts does the writing.
 */
import type { Mode, Scene, State, Tried } from "./types.ts";

/* What's tried of each object in a scene, or of each piece of a state, by its key. */
export type Over = Record<string, Tried>;

const isState = (id: string) => id.startsWith("object:");
const some = (over: Over): Over => Object.fromEntries(Object.entries(over).filter(([, tried]) => Object.keys(tried).length));
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
const only = (tried: Tried, keeps: (field: keyof Tried) => boolean): Tried =>
  Object.fromEntries(Object.entries(tried).filter(([field, value]) => value !== undefined && keeps(field as keyof Tried)));

/* What goes in the doc: all that's changed of a state's pieces, and where a scene's objects start. What else is tried in a scene never does. */
const goesIn = (id: string, field: keyof Tried) => isState(id) || field === "at";
export const forDoc = (id: string, over: Over): Over => some(Object.fromEntries(Object.entries(over).map(([key, t]) => [key, only(t, (f) => goesIn(id, f))])));

/* What's still to be shown in place of the doc, once this is in there. What was changed since stays. */
export const without = (over: Over, done: Over): Over =>
  some(Object.fromEntries(Object.entries(over).map(([key, t]) => [key, only(t, (f) => !done[key] || !(f in done[key]) || !same(t[f], done[key][f]))])));

/* What's tried now, with this too. What's undefined is no longer tried. */
export function withTried(over: Over, more: Over): Over {
  const next = { ...over };
  for (const [key, what] of Object.entries(more)) {
    const cues = what.cues ? { cues: { ...over[key]?.cues, ...what.cues } } : {};
    const sways = what.sways ? { sways: { ...over[key]?.sways, ...what.sways } } : {};
    next[key] = only({ ...over[key], ...what, ...cues, ...sways }, () => true);
  }
  return some(next);
}

/* What two changes in a row are together to Undo: the first of them knows how it was. */
export function bothBack(first: Over, then: Over): Over {
  const all = { ...then, ...first };
  for (const key of Object.keys(first).filter((k) => then[k])) {
    const cues = { ...then[key].cues, ...first[key].cues };
    const sways = then[key].sways && first[key].sways ? { sways: { ...then[key].sways, ...first[key].sways } } : {};
    all[key] = { ...then[key], ...first[key], ...(Object.keys(cues).length ? { cues } : {}), ...sways };
  }
  return all;
}

/* The settings of a state's piece as its doc has them. It goes by the same keys as keys_of_pieces in assetcraft/scenes/states.py. */
function pieceOf(state: State, key: string): Partial<Record<string, unknown>> {
  const ids = state.pieces.map((p) => p.shows.split("#")[1]);
  const keys = ids.map((id, i) => (ids.indexOf(id) < i ? `${id}:${ids.slice(0, i).filter((one) => one === id).length + 1}` : id));
  return state.pieces[keys.indexOf(key)] ?? {};
}

/* The number of the frame that a cue is on. */
function numberOf(scene: Scene, mode: Mode, cue: string): number | undefined {
  const lead = scene[mode].pieces?.[0];
  return lead?.numbers?.[lead.starts?.findLastIndex((at) => at <= lead.cues![cue]) ?? -1];
}

/* What to put back to undo this: what was tried before it, or else what the doc has. Null is a setting that it hasn't. */
export function backFrom(scene: Scene | State, mode: Mode, over: Over, key: string, what: Tried): Tried {
  const before = over[key] ?? {};
  const inDoc = (field: keyof Tried): unknown =>
    isState(scene.ref) ? pieceOf(scene as State, key)[field] : scene[mode].objects?.find((o) => o.key === key)?.[field as "at"];
  const back: Record<string, unknown> = {};
  for (const field of Object.keys(what) as (keyof Tried)[]) {
    if (field === "cues") {
      const cues = Object.keys(what.cues!).map((cue) => [cue, before.cues?.[cue] ?? numberOf(scene, mode, cue)] as const);
      back.cues = Object.fromEntries(cues.filter(([, number]) => number !== undefined));
    } else if (field === "sways" && what.sways && before.sways !== null) {
      // Only some of its settings can be changed, and one that wasn't there is taken out again.
      const was = { ...(inDoc("sways") as Tried["sways"]), ...before.sways } as Record<string, unknown>;
      back.sways = Object.keys(was).length ? Object.fromEntries(Object.keys(what.sways).map((part) => [part, was[part] ?? null])) : null;
    } else back[field] = before[field] !== undefined || !goesIn(scene.ref, field) ? before[field] : (inDoc(field) ?? null);
  }
  return back as Tried;
}

/* Whether this is any different from what's there. */
export const differs = (what: Tried, back: Tried) => (Object.keys(what) as (keyof Tried)[]).some((field) => !same(what[field], back[field]));

export const placesIn = (over: Over) => Object.fromEntries(Object.entries(over).flatMap(([key, { at }]) => (at ? [[key, at] as const] : [])));
