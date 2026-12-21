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
/* A version to publish. One without anything to look at has no `item`. */
export type Version = { asset: string; item: string | null };
/*
 * What came of publishing one: where the project's copies are, and those that were left as they are, `changed` since they were put there or `taken`
 * by another file. `said` is what else is wrong.
 */
export type Done = { asset: string; ok: boolean; to: string[]; left: Record<string, "changed" | "taken">; said: string };
export const publish = (picks: Version[]) => post<{ ok: true; done: Done[] } | Refused>("/api/publish", { picks });
/* Put the project's copy in the place of what's there, which is lost. */
export const replace = (asset: string) => post<({ ok: true } & Omit<Done, "asset" | "ok">) | Refused>("/api/replace", { asset });
/* Only this version, or all of an asset's drafts. */
export const throwAway = (asset: string, item?: string) => post("/api/throw-away", { asset, item });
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
