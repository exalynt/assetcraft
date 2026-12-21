/* Opening the editor on something, and what's done in it. What plays and what's tried there is in scene.ts, as on the canvas. */
import { idAt, isEntry, isScene, isState, isWhole, laid, parentOf, partsOf, thingAt } from "./layout.ts";
import { columnAt, later, startOf, stepped, type Columns } from "./lanes.ts";
import { have, haveSelected, scrub, tryOut, useScene } from "./scene.ts";
import { playWith, set, useCanvas, type Editing } from "./store.ts";
import type { Entry, Mode, Piece, Ref, Stood, Whole } from "./types.ts";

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

export function editScene(scene: Ref, t: number | null = null) {
  set({ editing: { scene, object: null, shows: null, from: null } });
  have(scene, t);
}

/* `from` is the scene that it's opened from, and the moment there. */
export function editObject(object: string, shows?: string, from: Pick<Editing, "scene" | "from"> = { scene: null, from: null }) {
  const { states, loose } = shownOf(object);
  const first = shows ?? states[0]?.id ?? loose[0]?.id ?? null;
  set({ editing: { ...from, object, shows: first } });
  have(first, 0, true);
}

/* Another state or asset of the same object. */
export function show(shows: string) {
  const { editing } = now();
  if (editing) set({ editing: { ...editing, shows } });
  have(shows, 0, true);
}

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
