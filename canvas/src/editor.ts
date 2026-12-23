/* Opening the editor on something, and what's done in it. What plays and what's tried there is in scene.ts, as on the canvas. */
import { idAt, isEntry, isScene, isState, isWhole, laid, parentOf, partsOf, thingAt } from "./layout.ts";
import { columnAt, later, startOf, stepped, type Columns } from "./lanes.ts";
import { forDoc } from "./saving.ts";
import { have, haveSelected, play, playedOf, scrub, settle, stop, tryOut, useScene } from "./scene.ts";
import { actAt, addedAt, idOf, stepsOf, type Spot } from "./scripting.ts";
import { playWith, set, tryIn, useCanvas, type Editing } from "./store.ts";
import type { Entry, Mode, Piece, Placed, Ref, Stood, Whole } from "./types.ts";

const now = useCanvas.getState;

/* What can be opened of an object: its states, and then what's in none of them, each asset only once. */
export function shownOf(object: string): { states: Stood[]; loose: Entry[] } {
  const { things, layout } = now();
  const whole = things.find((e): e is Whole => isWhole(e) && e.object.id === object);
  const parts = whole ? partsOf(things, whole, layout.mode) : [];
  const versions = Map.groupBy(parts.filter(isEntry), (e) => e.asset.id);
  const one = (list: Entry[]) => (layout.mode === "published" ? (list.find((e) => !e.item.draft) ?? list[0]) : (list.find((e) => e.item.draft) ?? list[0]));
  return { states: parts.filter(isScene), loose: [...versions.values()].map(one) };
}

/* Open whatever is at this path. An asset that's in a state is opened there, with that asset picked. */
export function edit(path: string) {
  const thing = thingAt(now().things, path);
  if (!thing) return;
  if (isWhole(thing)) return editObject(thing.object.id);
  if (isScene(thing)) return isState(thing.scene) ? editObject(thing.scene.object, thing.id) : editScene(thing.id);
  const within = thingAt(now().things, parentOf(path) || idAt(path));
  if (!within || !isScene(within) || !isState(within.scene)) return editObject(thing.asset.object, thing.id);
  editObject(within.scene.object, within.id);
  const pieces = within.scene[now().layout.mode].pieces ?? [];
  const piece = pieces.findIndex((p) => p.asset === thing.asset.id);
  if (piece > 0) choose(within.scene.object, pieces[piece]);
}

/* What was only tried in it on the canvas isn't what its doc says, so that's gone here. With a `step`, that's what's open. */
export function editScene(scene: Ref, t: number | null = null, step: number | null = null) {
  tryIn(scene, (over) => forDoc(scene, over));
  set({ editing: { scene, object: null, shows: null, from: null } });
  have(scene, t);
  if (step !== null) openStep(step, t ?? undefined);
}

// ---------------------------------------------------------------- what's picked in a scene

/* All of it again, from its start, where what's in it can be moved. */
export function toStart(what: { panel?: "add" | null } = {}) {
  settle();
  stop();
  useScene.setState({ step: null, act: null, picked: null, panel: null, ...what });
}

/* How this one is when the scene starts. */
export function choosePlaced(placed: Pick<Placed, "key" | "object" | "shows">) {
  toStart();
  useScene.setState({ picked: { key: placed.key, object: placed.object, asset: placed.shows } });
}

const partAt = (step: number) => playedOf(useScene.getState().id)?.script?.parts?.[step];

export function openStep(step: number, t?: number) {
  settle();
  scrub(t ?? partAt(step)?.at ?? 0);
  useScene.setState({ step, act: null, picked: null, panel: null });
}

/* Something in a step, at the moment that shows the most of it: once it's there, for what goes somewhere, and else just after it comes on. */
export function chooseAct(step: number, act: Spot) {
  settle();
  const { id } = useScene.getState();
  const doc = now().game!.scenes.find((s) => s.ref === id)?.doc;
  const said = doc ? stepsOf(doc)[step] : undefined;
  const [does, added] = [actAt(said, act), addedAt(said, act)];
  if (!doc || !(does ?? added)) return openStep(step);
  const part = partAt(step);
  const played = act.who === null ? part?.adds[act.n] : part?.acts.find((a) => a.who === act.who && a.n === act.n);
  const long = played?.ms ?? 240;
  if (played) scrub(does?.to ? played.at + long : played.at + Math.min(SOON, long / 3));
  const [object, name = ""] = (added?.shows ?? doc.objects.find((o) => idOf(o) === act.who)?.shows ?? "").replace("object:", "").split("#");
  const asset = added ? now().game!.assets.find((a) => a.object === object && a.name === name)?.id : "";
  useScene.setState({ step, act, panel: null, picked: { key: act.who, object, asset: asset ?? "" } });
}
const SOON = 60; // ms, since most effects start from nothing

/* What to add to the step that's open, for when what's picked in it comes on, or else for the moment that's shown. */
export function addHere() {
  settle();
  const { step, act } = useScene.getState();
  const part = step === null ? undefined : partAt(step);
  const played = act?.who === null ? part?.adds[act.n] : part?.acts.find((a) => a.who === act?.who && a.n === act.n);
  if (played) scrub(played.at);
  useScene.setState({ picked: null, act: null, panel: "add" });
}

/* Whether what's picked was changed, so that when it comes on is another moment now. */
export function showAgain(step: number, act: Spot) {
  const now = useScene.getState();
  if (now.step === step && now.act?.who === act.who && now.act.n === act.n && !now.playing) chooseAct(step, act);
}

/* From a scene to what's shown in it, with the way back. */
export function openFrom(scene: Ref, object: string, shows?: string) {
  settle();
  const { t, step } = useScene.getState();
  editObject(object, shows, { scene, from: t, step });
}

/* `from` is the scene that it's opened from, and the moment there. */
export function editObject(object: string, shows?: string, from: Pick<Editing, "scene" | "from" | "step"> = { scene: null, from: null }) {
  const { states, loose } = shownOf(object);
  const first = shows ?? states[0]?.id ?? loose[0]?.id ?? null;
  set({ editing: { ...from, object, shows: first } });
  open(first);
}

/* Another state or asset of the same object. */
export function show(shows: string) {
  const { editing } = now();
  if (editing) set({ editing: { ...editing, shows } });
  open(shows);
}

/* What moves plays over and over as soon as it's opened, until it's paused. A sound or a still picture waits for Play. */
function open(id: string | null) {
  have(id, 0, true);
  const moves = playedOf(id)?.script?.tracks.some((track) => track.steps.length > 1);
  if (moves && !matchMedia("(prefers-reduced-motion: reduce)").matches) void play();
}

export const MODES: { mode: Mode; name: string; about: string }[] = [
  { mode: "newest", name: "Newest", about: "Play every scene and state with the newest drafts" },
  { mode: "published", name: "Published", about: "Play every scene and state with only what's published" },
];

/* The newest or what's published. An asset that's open by itself is another version of it then. */
export function compare(mode: Mode) {
  playWith(mode);
  const { editing, things } = now();
  const open = things.find((e): e is Entry => isEntry(e) && e.id === editing?.shows);
  const other = open && editing!.object && shownOf(editing!.object).loose.find((e) => e.asset.id === open.asset.id);
  if (other && other.id !== open.id) show(other.id);
}

/* Back to the canvas, with what was seen last selected, when it's on there. */
export function close() {
  const { editing, things, layout, selected } = now();
  if (!editing) return;
  const last = editing.shows ?? (editing.object ? `object:${editing.object}` : editing.scene!);
  const path = selected.find((one) => idAt(one) === last) ?? laid(things, layout).paths.get(last);
  set({ editing: null, selected: path ? [path] : selected });
  haveSelected();
}

// ---------------------------------------------------------------- a state's pieces

/* Just after it comes on, since most effects start from nothing. */
const seen = (piece: Pick<Piece, "comes" | "ms" | "sound">) => piece.comes + (piece.sound ? 0 : Math.min(80, (piece.ms ?? 240) / 3));

/* Pick a piece, and go to where it comes on. */
export function choose(object: string, piece: Piece) {
  useScene.setState({ picked: { key: object, object, asset: piece.asset, piece: piece.key }, panel: null });
  scrub(seen(piece));
}

/* A cue of what leads it is picked as if it were a piece, since only one of all those is. */
const CUE = "cue:";
export const cueOf = (piece: string | undefined) => (piece?.startsWith(CUE) ? piece.slice(CUE.length) : null);
export function pickCue(object: string, asset: string, cue: string, at: number) {
  useScene.setState({ picked: { key: object, object, asset, piece: CUE + cue }, panel: null });
  scrub(at);
}

/* Have it there until the start of this column. */
export const endAt = (id: string, piece: Piece, columns: Columns, column: number) =>
  tryOut(id, piece.key, { ms: Math.max(1, startOf(columns, column) - piece.comes) });

/* Have it come on at the start of this column. It waits for the same cue as before, so it still goes along with that. */
export async function moveTo(id: string, piece: Piece, columns: Columns, column: number, nudged = false) {
  const comes = startOf(columns, column);
  if (comes === piece.comes) return;
  await tryOut(id, piece.key, { after: later(piece.after, comes - piece.comes) }, nudged);
  scrub(seen({ ...piece, comes }));
}

/* One frame earlier or later. */
export const step = (id: string, piece: Piece, columns: Columns, by: 1 | -1) =>
  moveTo(id, piece, columns, columnAt(columns, stepped(columns, piece.comes, by)), true);

/* Have a cue of the first piece on another frame, and with it all that waits for it. */
export async function moveCue(id: string, lead: Piece, cue: string, frame: number, nudged = false) {
  const [number, was] = [lead.numbers?.[frame], lead.starts?.findLastIndex((at) => at <= lead.cues![cue])];
  if (number === undefined || frame === was) return;
  await tryOut(id, lead.key, { cues: { [cue]: number } }, nudged);
  scrub(lead.starts![frame]);
}
