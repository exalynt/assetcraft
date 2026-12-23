import type { Layout } from "./layout.ts";
import type { Game, Mode, PieceTried, Played, Tried } from "./types.ts";

export type Said = { ok: boolean; said: string };
export type Refused = { ok: false; said: string };
export type View = { x: number; y: number; zoom: number };
/* What's on one board, as it's kept. `wants` is what a command showed on it, by the names that `assetcraft look` takes, which isn't on it yet,
and `fresh` says that nobody has looked at it since. */
export type Board = { id: string; name: string; layout?: Layout; view?: View; wants?: string[]; fresh?: boolean };
/* `took` is what was put on of what it wanted, `seen` that it was looked at, and `start` that it's new, beside the one `after` it. */
export type BoardSaved = Partial<Board> & { id: string; took?: string[]; seen?: boolean; start?: boolean; after?: string };

async function get<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path} answered ${r.status}`);
  return r.json() as Promise<T>;
}

const ask = (path: string, body: unknown) => fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const post = async <T = Said>(path: string, body: unknown) => (await ask(path, body)).json() as Promise<T>;

export const getGame = () => get<Game>("/api/game");
/* What's read and written of the boards goes one after the other, so that nothing that's read is from before what this page wrote. */
let boardsNow: Promise<unknown> = Promise.resolve();
function inOrder<T>(how: () => Promise<T>): Promise<T> {
  const next = boardsNow.then(how, how);
  boardsNow = next.catch(() => {});
  return next;
}
export const getBoards = () => inOrder(() => get<{ boards: Board[] }>("/api/boards"));
/* `there` is false for one that was closed since, which it isn't saved as then. */
export const saveBoard = (board: BoardSaved) => inOrder(() => post<{ ok: boolean; there: boolean }>("/api/board", board));
export const closeBoard = (id: string) => inOrder(() => post("/api/close-board", { id }));
export const orderBoards = (ids: string[]) => inOrder(() => post("/api/order-boards", { ids }));
/* A version to publish. One without anything to look at has no `item`. */
export type Version = { asset: string; item: string | null };
/*
 * What came of publishing one: where the project's copies are, and those that were left as they are, `changed` since they were put there or `taken`
 * by another file. `said` is what else is wrong. It's `unsure` when assetcraft stopped answering before it said.
 */
export type Done = { asset: string; ok: boolean; to: string[]; left: Record<string, "changed" | "taken">; said: string; unsure?: boolean };
/* What it says while it publishes: that it begins with one, and then what came of that. */
export type Step = { asset: string; doing: true } | Done;

/* Each whole line, as soon as it's here. */
async function* linesOf(r: Response): AsyncGenerator<string> {
  const [reader, text] = [r.body!.getReader(), new TextDecoder()];
  let rest = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    const lines = (rest + text.decode(value, { stream: true })).split("\n");
    rest = lines.pop()!;
    yield* lines;
  }
}

/* Publishes these one by one, and calls `tell` with each step. What it never got to hear of is unsure. */
export async function publish(picks: Version[], tell: (step: Step) => void): Promise<{ ok: true; done: Done[] } | Refused> {
  const r = await ask("/api/publish", { picks });
  if (!r.ok) return r.json() as Promise<Refused>;
  const done: Done[] = [];
  try {
    for await (const line of linesOf(r)) {
      const step = JSON.parse(line) as Step;
      if (!("doing" in step)) done.push(step);
      tell(step);
    }
  } catch {
    // It stopped in the middle. What's missing is said below.
  }
  const heard = new Set(done.map((d) => d.asset));
  const unsure = picks.filter((p) => !heard.has(p.asset)).map(({ asset }): Done => ({ asset, ok: false, to: [], left: {}, said: "", unsure: true }));
  return { ok: true, done: [...done, ...unsure] };
}
/* Put the project's copy in the place of what's there, which is lost. */
export const replace = (asset: string) => post<({ ok: true } & Omit<Done, "asset" | "ok">) | Refused>("/api/replace", { asset });
/* Delete only this version, or all of an asset's drafts. */
export const throwAway = (asset: string, item?: string) => post("/api/throw-away", { asset, item });
/* What still uses an asset, and in words, what would go with it. */
export type Goes = { ok: true; uses: string[]; goes: string[] };
export const wouldDelete = (asset: string) => post<Goes | Refused>("/api/would-delete", { asset });
export const deleteAsset = (asset: string) => post("/api/delete", { asset });
/* The same for an object with all it has, or a state, by its reference. `scenes` has where each shows it: from the start, and in which steps, from 1. */
export type Use = { scene: string; name: string; start: boolean; steps: number[] };
export type WholeGoes = Goes & { scenes: Use[]; lost?: string[] };
export const wouldDeleteWhole = (what: string) => post<WholeGoes | Refused>("/api/would-delete", { what });
export const deleteWhole = (what: string) => post("/api/delete", { what });
/* What's only written in the docs, which goes in there at once. `undo` is what takes that back, for as long as assetcraft runs. */
export type Edit =
  | { do: "new" | "change"; what: string; says: Record<string, unknown>; at?: number }
  | { do: "rename"; what: string; to: string }
  | { do: "delete"; what: string }
  /* How loud sounds are in the sound balance, by <object>/<asset>. */
  | { do: "balance"; volumes: Record<string, number> };
export type Edited = Said & { undo?: number | null };
export const edit = (what: Edit) => post<Edited>("/api/edit", what);
export const undo = (n: number) => post("/api/undo", { undo: n });
export const trying = (scene: string, mode: Mode, over: Record<string, Tried>) => post<Played | Said>("/api/scene", { scene, mode, over });
export const tryingState = (state: string, mode: Mode, over: Record<string, PieceTried>) => post<Played | Said>("/api/state", { state, mode, over });
export const tune = (state: string, over: Record<string, PieceTried>) => post("/api/tune", { state, over });
export const place = (scene: string, at: Record<string, [number, number]>) => post("/api/place", { scene, at });
export const fileUrl = (item: { file: string; stamp: string }) => `/file/${item.file.split("/").map(encodeURIComponent).join("/")}?${item.stamp}`;

/*
 * Calls `changed` with the game's stamp whenever it changes, and `there` when assetcraft stops or is back. Only while the page is seen: a browser has
 * six connections for all of its tabs together, so with a few of them open, none would be left to get the pictures with. While it's hidden, it says
 * each minute that it's still there, since a canvas that was started by itself stops once nobody has had it open for an hour.
 */
export function watch(changed: (stamp: string) => void, there: (is: boolean) => void, boards: () => void) {
  let source: EventSource | null = null;
  let still: ReturnType<typeof setInterval> | undefined;
  const letGo = () => {
    source?.close();
    source = null;
  };
  const look = () => {
    clearInterval(still);
    if (document.hidden) {
      still = setInterval(() => void fetch("/api/here").catch(() => {}), STILL);
      return letGo();
    }
    if (source) return;
    source = new EventSource("/api/changes"); // the first it says is the stamp as it is now, so nothing is missed
    source.onmessage = (e: MessageEvent<string>) => changed(e.data);
    source.addEventListener("boards", boards); // a command put something on one, or another tab changed them
    source.onopen = () => there(true);
    source.onerror = () => there(false);
  };
  document.addEventListener("visibilitychange", look);
  look();
  return () => {
    document.removeEventListener("visibilitychange", look);
    clearInterval(still);
    letGo();
  };
}
const STILL = 60_000; // ms, which is as often as a browser lets a hidden page do anything
