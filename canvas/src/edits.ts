/*
 * What's changed of an object, its states and its assets' entries, as someone does it. Each is written in the docs at once, after whatever was changed
 * before it, and is one Undo. changing.ts works out what the docs say then.
 */
import * as api from "./api.ts";
import { freeId, idFrom, keysOf, pieceOf, refOf, takenIn, withoutPiece, withOther, type Said } from "./changing.ts";
import { choose, chooseAct, choosePlaced, openStep, show, showAgain, toStart } from "./editor.ts";
import { isEntry, isState, isWhole } from "./layout.ts";
import { have, inTurn, playedOf, useScene } from "./scene.ts";
import { keepEdit, refreshed, set, tookOf, useCanvas, willBe } from "./store.ts";
import { changeIn, withAct, withAdded, without, withoutPlaced, withPlaced, type Spot, type With } from "./scripting.ts";
import type { Asset, Entry, GameObject, SaidAct, SaidAdded, SaidPlaced, Scene, SceneDoc, Script, State, Thing } from "./types.ts";

const now = useCanvas.getState;
const objectRef = (id: string) => `object:${id}`;

/* `of` is the object that it's a change of, by its reference. What can't be done is said at the top of the editor. */
async function changed(what: api.Edit, of: string, renamed?: [string, string]): Promise<api.Said> {
  const shows = now().editing?.shows ?? null; // to go back to
  if (renamed) willBe(...renamed);
  useScene.setState({ wrong: "" });
  return inTurn(async () => {
    const said = await api.edit(what).catch((): api.Edited => ({ ok: false, said: "assetcraft doesn't answer." }));
    if (!said.ok) {
      useScene.setState({ wrong: said.said });
      return said;
    }
    const was = now().layout;
    await refreshed().catch(() => {});
    if (said.undo) keepEdit({ undo: said.undo, of, shows, renamed, took: what.do === "delete" ? tookOf(was, now().layout) : undefined });
    return said;
  });
}

const stateNow = (ref: string) => now().game!.states.find((s) => s.ref === ref);
const isOpen = (ref: string) => now().editing?.shows === ref;
/* Go to a state that's new, unless something else was opened since. */
const goTo = (object: string, ref: string) => now().editing?.object === object && show(ref);

// ---------------------------------------------------------------- a state's pieces

const playedNow = (state: State) => useScene.getState().tried[state.ref]?.pieces ?? state.newest.pieces ?? [];

/* The pieces are worked out once everything before this is written, since that can have changed them. */
async function putPieces(ref: string, how: (state: State) => Said[]): Promise<boolean> {
  await inTurn(async () => {});
  const state = stateNow(ref);
  if (!state) return false;
  return (await changed({ do: "change", what: ref, says: { pieces: how(state) } }, objectRef(state.object))).ok;
}

/* Pick the piece in this place, counted from the end when it's below 0. */
function pickAt(ref: string, n: number) {
  const state = stateNow(ref);
  if (!state || !isOpen(ref)) return;
  const key = keysOf(state.pieces).at(n);
  const piece = playedNow(state).find((p) => p.key === key);
  if (piece) choose(state.object, piece);
}

export async function addPiece(ref: string, asset: Asset, after?: number | string, middle: [number, number] | null = null) {
  if (await putPieces(ref, (s) => [...s.pieces, pieceOf(asset, after, middle)])) pickAt(ref, -1);
}

export async function removePiece(ref: string, key: string) {
  useScene.setState({ picked: null, panel: null });
  await putPieces(ref, (s) => withoutPiece(s.pieces, key, playedNow(s)));
}

/* Another asset in the place of this piece, which stays picked. The first one leads, and picking the state is picking that. */
export async function swapPiece(ref: string, key: string, asset: Asset) {
  const n = keysOf(stateNow(ref)?.pieces ?? []).indexOf(key);
  if (n < 0) return;
  useScene.setState({ picked: null });
  if ((await putPieces(ref, (s) => withOther(s.pieces, key, asset, playedNow(s)))) && n > 0) pickAt(ref, n);
}

// ---------------------------------------------------------------- states

export async function newState(object: GameObject, name: string, lead: Asset): Promise<api.Said> {
  const ref = `${objectRef(object.id)}#${idFrom(name)}`;
  const said = await changed({ do: "new", what: ref, says: { pieces: [{ shows: refOf(lead) }] } }, objectRef(object.id));
  if (said.ok) goTo(object.id, ref);
  return said;
}

/* All the states of its object, also those that aren't shown now. */
const beside = (state: State) => now().game!.states.filter((s) => s.object === state.object);

export async function duplicate({ ref: like, object }: State) {
  await inTurn(async () => {});
  const state = stateNow(like);
  if (!state) return;
  const ref = `${objectRef(object)}#${freeId(state.id, takenIn(now().game!, object))}`;
  const says = { ...(state.description ? { description: state.description } : {}), pieces: state.pieces };
  if ((await changed({ do: "new", what: ref, says, at: beside(state).indexOf(state) + 2 }, objectRef(object))).ok) goTo(object, ref);
}

export async function renameState(state: State, name: string) {
  const to = `${objectRef(state.object)}#${idFrom(name)}`;
  if (to === state.ref) return;
  if (!(await changed({ do: "rename", what: state.ref, to }, objectRef(state.object), [state.ref, to])).ok) return;
  if (isOpen(to)) have(to, useScene.getState().t, true);
}

/* Call a version of an asset something else, which the agent and the commands know it by too. */
export const renameVersion = ({ asset, item }: Entry, to: string) => changed({ do: "label", asset: asset.id, item: item.id, to }, objectRef(asset.object));

export const describeState = (state: State, description: string) =>
  changed({ do: "change", what: state.ref, says: { description: description || null } }, objectRef(state.object));

/* Put it where this other one is now. The first is how the object is when nothing else is said. */
export function moveState(state: State, other: State) {
  const refs = beside(state).map((s) => s.ref);
  return changed({ do: "change", what: state.ref, says: {}, at: refs.indexOf(other.ref) + 1 }, objectRef(state.object));
}

/* When a scene shows it, it says where, and nothing is deleted. */
export async function deleteState(state: State) {
  const found = await api.wouldDeleteWhole(state.ref).catch(() => null);
  if (found?.ok && found.scenes.length) return set({ asking: { what: "used", state, scenes: found.scenes } });
  await changed({ do: "delete", what: state.ref }, objectRef(state.object));
}

// ---------------------------------------------------------------- a scene

/*
 * What its doc says once this is done to it. That's worked out once everything before it is written, since that can have changed it. With `soon`, the
 * panel shows it while it's still being written, which is for what's only another value of something that's there.
 */
export async function putScene(ref: string, how: (doc: SceneDoc, script?: Script) => SceneDoc, soon = false): Promise<boolean> {
  await inTurn(async () => {});
  const scene = now().game!.scenes.find((s) => s.ref === ref);
  if (!scene?.doc) return false;
  const was = scene.doc;
  const next = how(was, playedOf(ref)?.script);
  const says: Record<string, unknown> = {};
  for (const key of ["size", "repeat", "objects", "script"] as const) if (JSON.stringify(next[key]) !== JSON.stringify(was[key])) says[key] = next[key] ?? null;
  if (next.script && !next.script.length) says.script = null;
  if (!Object.keys(says).length) return true;
  const shown = soon ? { ref, doc: next } : null;
  if (shown) useScene.setState({ soon: shown });
  const { ok } = await changed({ do: "change", what: ref, says }, ref);
  if (useScene.getState().soon === shown) useScene.setState({ soon: null });
  return ok;
}

export const sayScene = (scene: Scene, says: { name?: string; description?: string }) => changed({ do: "change", what: scene.ref, says }, scene.ref);

/* Change one thing in a step. */
export const changeAct = (ref: string, step: number, spot: Spot, what: With<SaidAct & SaidAdded>, cues?: string[]) =>
  putScene(ref, (doc, script) => changeIn(doc, step, spot, what, script?.parts?.[step], cues), true);

/* The same, and then go to when it comes on now. */
export async function setAct(ref: string, step: number, spot: Spot, what: With<SaidAct & SaidAdded>, cues?: string[]) {
  if (await changeAct(ref, step, spot, what, cues)) showAgain(step, spot);
}

export async function removeAct(ref: string, step: number, spot: Spot) {
  useScene.setState({ picked: null, act: null, panel: null });
  await putScene(ref, (doc, script) => without(doc, step, spot, script?.parts?.[step]));
}

export async function takeOut(ref: string, key: string) {
  useScene.setState({ picked: null, act: null, panel: null });
  await putScene(ref, (doc, script) => withoutPlaced(doc, key, script?.parts));
}

/* Whether the editor still has this scene open, since writing it takes a moment. */
const isAt = (ref: string) => now().editing?.scene === ref && !now().editing?.object;

/* One more in the scene from its start, behind all the others or in front of them. */
export async function placeIn(ref: string, placed: SaidPlaced, back = false) {
  let key = "";
  const put = (doc: SceneDoc) => {
    const next = withPlaced(doc, placed, back);
    key = next.key;
    return next.doc;
  };
  if (!(await putScene(ref, put)) || !isAt(ref)) return;
  const one = playedOf(ref)?.objects?.find((o) => o.key === key);
  if (one) choosePlaced(one);
}

/* One more thing in a step: something that `who` does, or without that, something that's added. */
export async function addToStep(ref: string, step: number, who: string | null, what: SaidAct | SaidAdded) {
  let spot: Spot = { who, n: 0 };
  const put = (doc: SceneDoc) => {
    const next = who === null ? withAdded(doc, step, what as SaidAdded) : withAct(doc, step, who, what as SaidAct);
    spot = next.spot;
    return next.doc;
  };
  if ((await putScene(ref, put)) && isAt(ref)) chooseAct(step, spot);
}

/* Change the steps themselves, and then open this one, or all of it again. */
export async function changeSteps(ref: string, how: (doc: SceneDoc) => SceneDoc, open: number | null) {
  if (!(await putScene(ref, how)) || !isAt(ref)) return;
  if (open === null) toStart();
  else openStep(open);
}

export async function newScene(
  name: string,
  says: Omit<SceneDoc, "script"> & { description: string; script?: SceneDoc["script"] },
): Promise<api.Said & { ref: Scene["ref"] }> {
  const id = freeId(
    idFrom(name),
    now().game!.scenes.map((s) => s.id),
  );
  const ref: Scene["ref"] = `scene:${id}`;
  return { ...(await changed({ do: "new", what: ref, says: { name: name.trim(), ...says } }, ref)), ref };
}

/* The name of a copy of this one, such as Rooftop fight 2. */
export function copyName(name: string, taken: string[]): string {
  let n = 2;
  while (taken.includes(`${name} ${n}`)) n++;
  return `${name} ${n}`;
}

export const deleteScene = (scene: Scene) => changed({ do: "delete", what: scene.ref }, scene.ref);

/* Whatever it is, take it out of the project. What has files is asked first, a scene too, and Undo has the rest back. */
export function deleteIt(thing: Thing) {
  if (isEntry(thing)) return set({ asking: { what: "delete", asset: thing.asset, item: thing.item } });
  if (isWhole(thing)) return set({ asking: { what: "delete-object", object: thing.object } });
  if (!isState(thing.scene)) return set({ asking: { what: "delete-scene", scene: thing.scene } });
  void deleteState(thing.scene);
}

// ---------------------------------------------------------------- an object, and what its doc says of its assets

/* One that something was only made for has no doc yet, and gets it with this. */
export const sayOf = (object: GameObject, says: { name?: string; description?: string; collections?: string[] | null }) =>
  changed({ do: object.doc ? "change" : "new", what: objectRef(object.id), says: object.doc ? says : { name: object.name, ...says } }, objectRef(object.id));

export async function newObject(name: string, description: string, collections: string[]): Promise<api.Said & { id: string }> {
  const taken = now().game!.objects.map((o) => o.id);
  const id = freeId(idFrom(name), taken);
  const says = { name: name.trim(), description: description.trim(), ...(collections.length ? { collections } : {}) };
  return { ...(await changed({ do: "new", what: objectRef(id), says }, objectRef(id))), id };
}

/* An asset that there's nothing of yet, for an agent to go by when it makes it. */
export const describeAsset = (object: GameObject, id: string, type: Asset["type"], description: string) =>
  changed({ do: "new", what: `${objectRef(object.id)}#${id}`, says: { type, description: description.trim() } }, objectRef(object.id));

/* What its doc says of an asset. One that isn't in there is put there with it. */
function sayOfAsset(of: string, asset: Asset, says: Record<string, unknown>) {
  if (asset.listed) return changed({ do: "change", what: refOf(asset), says }, objectRef(of));
  const first = { type: asset.type, description: asset.name.replaceAll("-", " ") };
  return changed({ do: "new", what: refOf(asset), says: { ...first, ...says } }, objectRef(of));
}
export const sayWhatItIs = (asset: Asset, description: string) => sayOfAsset(asset.object, asset, { description });

export const sayHowShown = (asset: Asset, how: { light?: true | null; pivot?: [number, number] | null }) => sayOfAsset(asset.object, asset, how);

/* How loud these sounds are in the sound balance, by <object>/<asset>. They can be of several objects, and `of` is what they were changed in. */
export const sayBalance = (volumes: Record<string, number>, of: string) => changed({ do: "balance", volumes }, of);

/* Change the cues of an asset, each with the number of its frame. `of` is the object that's open, which can show another's. */
export async function sayCues(of: string, id: string, how: (cues: Record<string, number>) => Record<string, number>): Promise<api.Said> {
  await inTurn(async () => {}); // one that was just moved counts too
  const asset = now().game!.assets.find((a) => a.id === id);
  if (!asset) return { ok: false, said: "That asset isn't there anymore." };
  const cues = how(asset.moments);
  return sayOfAsset(of, asset, { cues: Object.keys(cues).length ? cues : null });
}
