import type { Layout } from "./layout.ts";
import type { Game, Item } from "./types.ts";

export type Said = { ok: boolean; said: string };
export type Saved = { layout?: Layout; view?: { x: number; y: number; zoom: number }; open?: boolean };

async function get<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path} answered ${r.status}`);
  return r.json() as Promise<T>;
}

async function post(path: string, body: unknown): Promise<Said> {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.json() as Promise<Said>;
}

export const getGame = () => get<Game>("/api/game");
export const getSaved = () => get<Saved>("/api/layout");
export const save = (saved: Saved) => post("/api/layout", saved);
export const accept = (asset: string, item: string, to: string) => post("/api/accept", { asset, item, to });
export const throwAway = (asset: string) => post("/api/throw-away", { asset });
export const fileUrl = (item: Item) => `/file/${item.file.split("/").map(encodeURIComponent).join("/")}?${item.stamp}`;

/* Calls `changed` with the game's stamp whenever it changes, and `there` when assetcraft stops or is back. */
export function watch(changed: (stamp: string) => void, there: (is: boolean) => void) {
  const source = new EventSource("/api/changes");
  source.onmessage = (e: MessageEvent<string>) => changed(e.data);
  source.onopen = () => there(true);
  source.onerror = () => there(false);
  return () => source.close();
}
