import type { Layout } from "./layout.ts";
import type { Game, Mode, PieceTried, Played, Tried } from "./types.ts";

export type Said = { ok: boolean; said: string };
export type Refused = { ok: false; said: string };
export type Saved = { layout?: Layout; view?: { x: number; y: number; zoom: number }; open?: boolean };

async function get<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path} answered ${r.status}`);
  return r.json() as Promise<T>;
}

async function post<T = Said>(path: string, body: unknown): Promise<T> {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.json() as Promise<T>;
}

export const getGame = () => get<Game>("/api/game");
export const getSaved = () => get<Saved>("/api/layout");
export const save = (saved: Saved) => post("/api/layout", saved);
export const publish = (asset: string, item: string) => post("/api/publish", { asset, item });
/* Only this version, or all of an asset's drafts. */
export const throwAway = (asset: string, item?: string) => post("/api/throw-away", { asset, item });
/* What an object or a state has that can be published at once, what there are more versions of to choose from, and what's in no doc. */
export type Ready = { ok: true; ready: string[]; choose: string[]; left: string[] };
export const ready = (what: string) => post<Ready | Refused>("/api/ready", { what });
export const publishReady = (what: string) => post("/api/publish-ready", { what });
/* What still uses an asset, and in words, what would go with it. */
export type Goes = { ok: true; uses: string[]; goes: string[] };
export const wouldDelete = (asset: string) => post<Goes | Refused>("/api/would-delete", { asset });
export const deleteAsset = (asset: string) => post("/api/delete", { asset });
export const trying = (scene: string, mode: Mode, over: Record<string, Tried>) => post<Played | Said>("/api/scene", { scene, mode, over });
export const tryingState = (state: string, mode: Mode, over: Record<string, PieceTried>) => post<Played | Said>("/api/state", { state, mode, over });
export const tune = (state: string, over: Record<string, PieceTried>) => post("/api/tune", { state, over });
export const place = (scene: string, at: Record<string, [number, number]>) => post("/api/place", { scene, at });
export const fileUrl = (item: { file: string; stamp: string }) => `/file/${item.file.split("/").map(encodeURIComponent).join("/")}?${item.stamp}`;

/* Calls `changed` with the game's stamp whenever it changes, and `there` when assetcraft stops or is back. */
export function watch(changed: (stamp: string) => void, there: (is: boolean) => void) {
  const source = new EventSource("/api/changes");
  source.onmessage = (e: MessageEvent<string>) => changed(e.data);
  source.onopen = () => there(true);
  source.onerror = () => there(false);
  return () => source.close();
}
