/*
 * What a scene's doc should say once something in it was changed: what's in it, its steps, and what's in those. It knows nothing about React or the page,
 * so it can be tested by itself. edits.ts has it written. Everything here gives back another doc, and leaves the one it's given as it is.
 */
import { freeId } from "./changing.ts";
import { tieOf } from "./lanes.ts";
import type { Game, Mode, Placed, SaidAct, SaidAdded, SaidPlaced, SaidStep, SceneDoc, StepPlayed } from "./types.ts";

/* One thing in a step: the `n`th that `who` does in it, or without `who`, the `n`th that's added. */
export type Spot = { who: string | null; n: number };
/* What's changed of something. What's null is taken out. */
export type With<T> = { [K in keyof T]?: T[K] | null };

const [ADD, WAIT] = ["add", "wait"];
/* The view does something in a step as an object does, by this name. */
export const VIEW = "view";
const PAUSE = 500; // ms that a step waits when there's nothing in it yet

const listOf = <T>(what: unknown): T[] => (what === undefined || what === null ? [] : Array.isArray(what) ? what : [what]) as T[];
const kept = <T extends object>(what: T): T => Object.fromEntries(Object.entries(what).filter(([, value]) => value !== undefined && value !== null)) as T;
const objectIn = (shows: string) => shows.replace("object:", "").split("#")[0];

export const stepsOf = (doc: SceneDoc): SaidStep[] => doc.script ?? [];
export const whoIn = (step: SaidStep) => Object.keys(step).filter((who) => who !== ADD && who !== WAIT);
export const actsOf = (step: SaidStep, who: string) => listOf<SaidAct>(step[who]);
export const addsOf = (step: SaidStep) => listOf<SaidAdded>(step.add);
export const isPause = (step: SaidStep) => !whoIn(step).length && !addsOf(step).length;
export const actAt = (step: SaidStep | undefined, { who, n }: Spot): SaidAct | undefined => (step && who !== null ? actsOf(step, who)[n] : undefined);
export const addedAt = (step: SaidStep | undefined, { who, n }: Spot): SaidAdded | undefined => (step && who === null ? addsOf(step)[n] : undefined);

// ---------------------------------------------------------------- what's in the scene

/* What the script calls it. */
export const idOf = (placed: SaidPlaced) => placed.id ?? objectIn(placed.shows);

/* What each goes by, as keys_of in assetcraft/scenes/timeline.py has it. */
export function keysIn(objects: SaidPlaced[]): string[] {
  const ids = objects.map(idOf);
  return ids.map((id, n) => (ids.indexOf(id) < n ? `${id}:${ids.slice(0, n).filter((one) => one === id).length + 1}` : id));
}
export const placedAt = (doc: SceneDoc, key: string): SaidPlaced | undefined => doc.objects[keysIn(doc.objects).indexOf(key)];

/* One more, in front of the others, or behind them all. A second one of the same object gets an ID of its own, so that the script can tell them apart. */
export function withPlaced(doc: SceneDoc, placed: SaidPlaced, back = false): { doc: SceneDoc; key: string } {
  const key = freeId(idOf(placed), [...doc.objects.map(idOf), ADD, WAIT, VIEW]);
  const one = key === objectIn(placed.shows) ? placed : { id: key, ...placed };
  return { doc: { ...doc, objects: back ? [one, ...doc.objects] : [...doc.objects, one] }, key };
}

export function changePlaced(doc: SceneDoc, key: string, what: With<SaidPlaced>): SceneDoc {
  const n = keysIn(doc.objects).indexOf(key);
  return n < 0 ? doc : { ...doc, objects: doc.objects.with(n, kept({ ...doc.objects[n], ...what } as SaidPlaced)) };
}

/* Put it where the one is that's at this place from the back now. */
export function movePlaced(doc: SceneDoc, key: string, to: number): SceneDoc {
  const n = keysIn(doc.objects).indexOf(key);
  return n < 0 ? doc : { ...doc, objects: doc.objects.toSpliced(n, 1).toSpliced(to, 0, doc.objects[n]) };
}

/* Without it, and without all that it does in the script. What went along with it goes too, since it would be nowhere. */
export function withoutPlaced(doc: SceneDoc, key: string, parts: StepPlayed[] = []): SceneDoc {
  const n = keysIn(doc.objects).indexOf(key);
  if (n < 0) return doc;
  const id = idOf(doc.objects[n]);
  const objects = doc.objects.toSpliced(n, 1);
  if (!doc.script || objects.some((one) => idOf(one) === id)) return { ...doc, objects }; // the script means the other one
  const script = doc.script.map((step, i) => {
    const adds = addsOf(step)
      .map((one, k) => ({ one, k }))
      .filter(({ one }) => one.follows?.split(".")[0] !== id);
    const next = put(
      put(step, id, []),
      null,
      adds.map(({ one }) => (one.behind === id ? kept({ ...one, behind: undefined }) : one)),
    );
    const was = parts[i] && { ...parts[i], adds: adds.map(({ k }) => parts[i].adds[k]) };
    return filled(
      untied(next, was, (who) => who === id),
      parts[i],
    );
  });
  return { ...doc, objects, script };
}

/* What it wears once this version of one overlay is on it, or without `n`, once nothing is said of that. Null when it's nothing at all. */
export function withWorn(wears: Record<string, number> = {}, name: string, n: number | null): Record<string, number> | null {
  const next = Object.fromEntries(Object.entries({ ...wears, [name]: n }).filter((one): one is [string, number] => one[1] !== null));
  return Object.keys(next).length ? next : null;
}

// ---------------------------------------------------------------- steps

const withSteps = (doc: SceneDoc, script: SaidStep[]): SceneDoc => ({ ...doc, script });

/* All that this one does in a step, or without `who`, all that's added. One thing is written without a list, unless it was in one. */
function put(step: SaidStep, who: string | null, list: object[]): SaidStep {
  const key = who ?? ADD;
  const next: SaidStep = { ...step };
  delete next[key];
  if (!list.length) return next;
  const value = list.length === 1 && !(Array.isArray(step[key]) && (step[key] as unknown[]).length === 1) ? list[0] : list;
  if (key in step) return Object.fromEntries(Object.entries(step).map(([one, was]) => [one, one === key ? value : was]));
  // What's added comes after what everyone does.
  return who !== null && ADD in next ? Object.fromEntries(Object.entries(next).flatMap(([one, was]) => (one === ADD ? [[who, value], [one, was]] : [[one, was]]))) : { ...next, [key]: value }; // prettier-ignore
}

/* A step has to have something in it, so what's empty is a pause for as long as it took. */
const filled = (step: SaidStep, was?: StepPlayed): SaidStep => (Object.keys(step).length ? step : { [WAIT]: (was && Math.round(was.ends - was.at)) || PAUSE });

const changeStep = (doc: SceneDoc, n: number, how: (step: SaidStep) => SaidStep): SceneDoc =>
  stepsOf(doc)[n] ? withSteps(doc, stepsOf(doc).with(n, how(stepsOf(doc)[n]))) : doc;

/* A new one, which is only a pause at first, at this place. */
export const withStep = (doc: SceneDoc, at: number): SceneDoc => withSteps(doc, stepsOf(doc).toSpliced(at, 0, { [WAIT]: PAUSE }));
export const withoutStep = (doc: SceneDoc, n: number): SceneDoc => withSteps(doc, stepsOf(doc).toSpliced(n, 1));
export const copyStep = (doc: SceneDoc, n: number): SceneDoc => withSteps(doc, stepsOf(doc).toSpliced(n + 1, 0, stepsOf(doc)[n]));
export const moveStep = (doc: SceneDoc, n: number, to: number): SceneDoc => withSteps(doc, stepsOf(doc).toSpliced(n, 1).toSpliced(to, 0, stepsOf(doc)[n]));

/* How long it lasts at least. */
export const waitFor = (doc: SceneDoc, n: number, ms: number): SceneDoc =>
  changeStep(doc, n, (step) => {
    const next: SaidStep = { ...step };
    if (ms > 0) next.wait = ms;
    else if (!isPause(step)) delete next.wait;
    return next;
  });

// ---------------------------------------------------------------- what's in a step

/*
 * When a cue is gone that something in the step waited for, that comes on when it did. `lost` says which cues those are. An object's next thing waits
 * from the end of the one before it, and everything else from the start of the step.
 */
function untied(step: SaidStep, was: StepPlayed | undefined, lost: (who: string, cue: string) => boolean): SaidStep {
  const free = <T extends SaidAct | SaidAdded>(one: T, at: number | undefined, since: number): T => {
    const [who, cue] = tieOf(one.after)?.to.split(".") ?? [];
    if (who === undefined || !lost(who, cue)) return one;
    const ms = Math.round((at ?? since) - since);
    return kept({ ...one, after: ms > 0 ? ms : undefined });
  };
  const start = was?.at ?? 0;
  let next = step;
  for (const who of whoIn(step)) {
    const played = (was?.acts ?? []).filter((a) => a.who === who);
    const list = actsOf(step, who).map((act, n) => free(act, played[n]?.at, n && played[n - 1] ? played[n - 1].at + played[n - 1].ms : start));
    next = put(next, who, list);
  }
  return addsOf(step).length ? put(next, null, addsOf(step).map((one, n) => free(one, was?.adds[n]?.at, start))) : next; // prettier-ignore
}

/* Without what a new step says while there's nothing in it. */
const begun = (step: SaidStep): SaidStep => (isPause(step) && step.wait === PAUSE ? {} : step);

/* One more thing for this one to do, after what it does there already. */
export function withAct(doc: SceneDoc, n: number, who: string, act: SaidAct): { doc: SceneDoc; spot: Spot } {
  const step = stepsOf(doc)[n];
  return { doc: changeStep(doc, n, () => put(begun(step), who, [...actsOf(step, who), act])), spot: { who, n: actsOf(step, who).length } };
}
export function withAdded(doc: SceneDoc, n: number, added: SaidAdded): { doc: SceneDoc; spot: Spot } {
  const step = stepsOf(doc)[n];
  return { doc: changeStep(doc, n, () => put(begun(step), null, [...addsOf(step), added])), spot: { who: null, n: addsOf(step).length } };
}

/* `cues` are those that it has once it's changed, for when it plays something else now. */
export function changeIn(doc: SceneDoc, n: number, spot: Spot, what: With<SaidAct & SaidAdded>, was?: StepPlayed, cues?: string[]): SceneDoc {
  return changeStep(doc, n, (step) => {
    const list: object[] = spot.who === null ? addsOf(step) : actsOf(step, spot.who);
    if (!list[spot.n]) return step;
    const next = put(step, spot.who, list.with(spot.n, kept({ ...list[spot.n], ...what })));
    if (!cues || spot.who === null) return next;
    const others = (was?.acts ?? []).filter((a) => a.who === spot.who && a.n !== spot.n).flatMap((a) => Object.keys(a.cues));
    return untied(next, was, (who, cue) => who === spot.who && !cues.includes(cue) && !others.includes(cue));
  });
}

export function without(doc: SceneDoc, n: number, { who, n: k }: Spot, was?: StepPlayed): SceneDoc {
  return changeStep(doc, n, (step) => {
    const list: object[] = who === null ? addsOf(step) : actsOf(step, who);
    const next = put(step, who, list.toSpliced(k, 1));
    const left = was && {
      ...was,
      acts: was.acts.filter((a) => a.who !== who || a.n !== k),
      adds: who === null ? was.adds.toSpliced(k, 1) : was.adds,
    };
    const others = (left?.acts ?? []).filter((a) => a.who === who).flatMap((a) => Object.keys(a.cues));
    return filled(who === null ? next : untied(next, left, (one, cue) => one === who && !others.includes(cue)), was);
  });
}

const REST = 600; // ms that one that plays once stands still before it does again. As in assetcraft/canvas/shown.py
const UNMADE = 600; // ms that something takes when there's nothing of it here. As in assetcraft/scenes/timeline.py

/* How long a state or an asset takes by itself, in ms, or null for what goes on and on, and the cues that it has. */
export function lastsOf(game: Game, mode: Mode, shows: string): { ms: number | null; cues: string[] } {
  const state = game.states.find((s) => s.ref === shows);
  const lead = state?.[mode].pieces?.[0];
  if (lead) return { ms: lead.ms, cues: Object.keys(lead.cues ?? {}) };
  const [object, name] = shows.replace("object:", "").split("#");
  const asset = game.assets.find((a) => a.object === object && a.name === name);
  const item = (mode === "newest" && asset?.items.find((i) => i.draft)) || asset?.items.find((i) => !i.draft) || asset?.items[0];
  if (!item) return { ms: UNMADE, cues: asset?.cues ?? [] };
  const cues = Object.keys(item.cues ?? {});
  if (item.sound) return { ms: Math.round(item.sound.seconds * 1000), cues };
  const { steps = [], loop } = item.picture ?? {};
  return { ms: steps.length && !loop ? steps.reduce((sum, [, ms]) => sum + ms, -REST) : null, cues };
}

/* Whether this is anything that an object can do by itself, without playing something. */
export const doesMore = (act: SaidAct) => !!act.to || !!act.at || act.flip !== undefined || act.turn !== undefined || !!act.wears;

/* The cues in a step that something else in it can wait for, each with when it comes. */
export const cuesFor = (part: StepPlayed | undefined, spot: Spot): { to: string; who: string; cue: string; at: number }[] => {
  const found = (part?.acts ?? [])
    .filter((a) => a.who !== spot.who)
    .flatMap((a) => Object.entries(a.cues).map(([cue, ms]) => ({ to: `${a.who}.${cue}`, who: a.who, cue, at: a.at + ms })));
  return found.filter((one, n) => found.findIndex((other) => other.to === one.to) === n);
};

/* When something that's added at this moment comes on: with the cue that's just then, or so many ms into the step. */
export function afterAt(part: StepPlayed | undefined, t: number | null): number | string | undefined {
  if (!part || t === null || t <= part.at || t >= part.ends) return undefined;
  const cue = cuesFor(part, { who: null, n: 0 }).find((one) => Math.abs(one.at - t) < 1);
  return cue ? cue.to : Math.round((t - part.at) / 10) * 10 || undefined;
}

// ---------------------------------------------------------------- finding things in it

/* What to call one that's in the scene: its object's name, and what tells it apart when there are more of those. */
export function calledIn(game: Pick<Game, "objects">, objects: { key: string; object: string }[], key: string): string {
  const found = objects.find((o) => o.key === key)?.object;
  if (!found && key === VIEW) return "The view";
  const object = found ?? key;
  const name = game.objects.find((o) => o.id === object)?.name ?? object;
  if (key === object || objects.filter((o) => o.object === object).length < 2) return name;
  const own = key.replaceAll("-", " ");
  return key.startsWith(`${object}-`) || key.startsWith(`${object}:`) ? `${name} ${own.slice(object.length + 1)}` : own[0].toUpperCase() + own.slice(1);
}

/* What its picture is of: the state that it shows, or else the asset by itself, and never all of its object when it's only a part of that. */
export function pictured<T extends { id: string }, A extends { id: string }, E>(
  { object, shows, state }: Pick<Placed, "object" | "shows" | "state">,
  assets: A[],
  things: T[],
  shown: (asset: A) => E | undefined,
): T | E | undefined {
  if (state) return things.find((e) => e.id === `object:${object}#${state}`);
  const asset = assets.find((a) => a.id === shows);
  return asset && shown(asset);
}

type Found = { step: number; act: Spot | null };

/* The step at this moment, and what this one does in it then. */
export function whatDoes(parts: StepPlayed[], who: string, t: number): Found | null {
  const step = parts.findLastIndex((part) => part.at <= t + 1);
  const act = parts[step]?.acts.findLast((a) => a.who === who && a.at <= t + 1 && t < a.at + Math.max(1, a.ms));
  return step < 0 ? null : { step, act: act ? { who, n: act.n } : null };
}

/* What brings this asset on at this moment: a step adds it, or else it's in what's played then. */
export function whatBrings(doc: SceneDoc, parts: StepPlayed[], shows: string, t: number): Found | null {
  for (const [step, part] of parts.entries()) {
    const n = addsOf(stepsOf(doc)[step] ?? {}).findIndex((added, k) => added.shows === shows && Math.abs((part.adds[k]?.at ?? -9) - t) <= 1);
    if (n >= 0) return { step, act: { who: null, n } };
  }
  const step = parts.findLastIndex((part) => part.at <= t + 1);
  const act = parts[step]?.acts.filter((a) => a.who !== VIEW && a.at <= t + 1 && t < a.at + a.ms).toSorted((a, b) => b.at - a.at)[0];
  return step < 0 ? null : { step, act: act ? { who: act.who, n: act.n } : null };
}

/* Where this one stands before the `n`th thing that it does in a step, when it starts at `at`. */
export function standsAt(doc: SceneDoc, who: string, at: [number, number], step: number, n: number): [number, number] {
  const before = stepsOf(doc)
    .slice(0, step + 1)
    .flatMap((one, i) => (i < step ? actsOf(one, who) : actsOf(one, who).slice(0, n)));
  const last = before.findLast((act) => act.to ?? act.at);
  return last?.to ?? last?.at ?? at;
}

/* Whether what's added now is there for as long as it plays. What goes on and on, or stands still, has to be told for how long. */
export const lasting = (ms: number | null) => (ms === null ? { ms: ROUND } : {});
const ROUND = 1000;
