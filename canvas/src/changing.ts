/*
 * What an object's docs should say once something of it was changed: a state's pieces with one more, one less or another in its place, and the IDs that
 * go with a name. It knows nothing about React or the page, so it can be tested by itself. edits.ts has it written.
 */
import { tieOf } from "./lanes.ts";
import type { Asset, Game, Piece } from "./types.ts";

/* A piece as a doc says it. */
export type Said = { shows: string } & Record<string, unknown>;

export const refOf = (asset: Pick<Asset, "object" | "name">) => `object:${asset.object}#${asset.name}`;
export const idIn = (ref: string) => ref.slice(ref.indexOf("#") + 1);

/* What each piece goes by, as keys_of_pieces in assetcraft/scenes/states.py has it. */
export function keysOf(pieces: Said[]): string[] {
  const ids = pieces.map((p) => idIn(p.shows));
  return ids.map((id, n) => (ids.indexOf(id) < n ? `${id}:${ids.slice(0, n).filter((one) => one === id).length + 1}` : id));
}

/* The ID that goes with a name, such as fire-breath for "Fire breath!". */
export const idFrom = (name: string) =>
  name
    .normalize("NFD")
    .replace(/[\u0300-\u036f'’]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

/* The first of these that isn't taken: toad, toad-2, toad-3. */
export function freeId(id: string, taken: string[]): string {
  let n = 1;
  while (taken.includes(n > 1 ? `${id}-${n}` : id)) n++;
  return n > 1 ? `${id}-${n}` : id;
}

/* The IDs that a new state of this object can't have. */
export const takenIn = (game: Game, object: string) => [
  ...game.states.filter((s) => s.object === object).map((s) => s.id),
  ...game.assets.filter((a) => a.object === object).map((a) => a.name),
];

/* Why a new asset can't be called this, or "". */
export function wrongId(game: Game, object: { id: string; name: string }, name: string): string {
  const id = idFrom(name);
  if (!id) return "It needs a name, with letters or numbers in it.";
  return takenIn(game, object.id).includes(id) ? `${object.name} has something called ${id} already.` : "";
}

/* Why a state can't be called this, or "". `itself` is the ID that it has now. */
export function wrongName(game: Game, object: { id: string; name: string }, name: string, itself = ""): string {
  const id = idFrom(name);
  if (!id) return "It needs a name, with letters or numbers in it.";
  if (id === itself) return "";
  if (game.states.some((s) => s.object === object.id && s.id === id)) return `${object.name} has a state called ${id.replaceAll("-", " ")} already.`;
  if (game.assets.some((a) => a.object === object.id && a.name === id)) return `${object.name} has an asset called ${id}, so the state needs another name.`;
  return "";
}

const entries = (what: object) => Object.entries(what).filter(([, value]) => value !== undefined && value !== null);
const asSaid = (what: object) => Object.fromEntries(entries(what)) as Said;

/*
 * What waited for a cue of this asset waits for the same cue of the one in its place, when that has one, and otherwise comes on when it did. `played` is
 * how the pieces come on now.
 */
function tiedTo(pieces: Said[], keys: string[], was: string, now: Asset | null, played: Piece[]): Said[] {
  if (pieces.some((p) => idIn(p.shows) === was)) return pieces; // there's another one of it
  return pieces.map((piece, n) => {
    const tie = tieOf(piece.after as Piece["after"]);
    const [who, cue] = tie?.to.split(".") ?? [];
    if (!tie || who !== was) return piece;
    if (now?.cues.includes(cue)) return { ...piece, after: String(piece.after).replace(`${was}.`, `${now.name}.`) };
    return asSaid({ ...piece, after: played.find((p) => p.key === keys[n])?.comes || null });
  });
}

/* Without this one. */
export function withoutPiece(pieces: Said[], key: string, played: Piece[]): Said[] {
  const keys = keysOf(pieces);
  const n = keys.indexOf(key);
  if (n < 0) return pieces;
  return tiedTo(pieces.toSpliced(n, 1), keys.toSpliced(n, 1), idIn(pieces[n].shows), null, played);
}

/* With another asset in the place of this one, which comes on when and where that did. The first one is what the others go along with. */
export function withOther(pieces: Said[], key: string, asset: Asset, played: Piece[]): Said[] {
  const keys = keysOf(pieces);
  const n = keys.indexOf(key);
  if (n < 0) return pieces;
  const next = tiedTo(pieces.with(n, { ...pieces[n], shows: refOf(asset) }), keys, idIn(pieces[n].shows), asset, played);
  const whose = (ref: string) => ref.split("#")[0];
  if (n || whose(pieces[0].shows) === refOf(asset).split("#")[0]) return next;
  // The spots that they follow are the other object's.
  return next.map((piece, i) => (piece.follows ? asSaid({ ...piece, follows: null, offset: null, at: played.find((p) => p.key === keys[i])?.place }) : piece));
}

/* When something new comes on: at the moment that's shown, or with the cue that's on it. */
export function comesAt(lead: Piece | undefined, frame: { from: number; to: number } | null): number | string | undefined {
  if (!lead || !frame || frame.from <= 0) return undefined;
  const cue = Object.entries(lead.cues ?? {}).find(([, at]) => at >= frame.from && at < frame.to)?.[0];
  return cue ? `${lead.key}.${cue}` : Math.round(frame.from);
}

/* A new piece: an effect starts out in the middle of what leads, and anything else stands where that does. */
export function pieceOf(asset: Asset, after: number | string | undefined, middle: [number, number] | null): Said {
  return asSaid({ shows: refOf(asset), at: asset.type === "effect" ? middle : null, after });
}

export const SOUNDS = ["sfx", "music", "voice"];
export const isSound = (asset: Pick<Asset, "type">) => SOUNDS.includes(asset.type);
/* What can lead a state, or be a piece of it. An overlay is only ever worn, and a spot is only followed. */
export const canShow = (asset: Asset) => asset.kind !== "overlay" && !asset.points;
export const canLead = (asset: Asset) => canShow(asset) && !isSound(asset);
/* The spots on this object that something can go along with. */
export const spotsOf = (game: Game, object: string) => game.assets.filter((a) => a.object === object && !!a.points);

/* Those of these assets that are looked for, by their objects: this one's first. */
export function byObject(game: Game, object: string, fits: (asset: Asset) => boolean, query = "") {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const has = (name: string, a: Asset) => words.every((word) => `${name} ${a.name} ${a.type} ${a.description}`.toLowerCase().includes(word));
  return game.objects
    .toSorted((a, b) => Number(b.id === object) - Number(a.id === object))
    .map((o) => ({ object: o, assets: game.assets.filter((a) => a.object === o.id && fits(a) && has(o.name, a)) }))
    .filter((group) => group.assets.length);
}
