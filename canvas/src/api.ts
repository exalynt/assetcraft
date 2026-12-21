import type { Layout } from "./layout.ts";
import type { Game, Mode, Played, Tried } from "./types.ts";

export type Said = { ok: boolean; said: string };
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
export const publish = (asset: string, item: string, to: string) => post("/api/publish", { asset, item, to });
export const throwAway = (asset: string) => post("/api/throw-away", { asset });
export const trying = (scene: string, mode: Mode, over: Record<string, Tried>) => post<Played | Said>("/api/scene", { scene, mode, over });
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
