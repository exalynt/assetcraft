/*
 * The boards, which are the tabs at the top. Each has what's on it and where, and this page keeps its Undo, what's selected and what's open in its
 * editor, so opening one leaves the others as they were. The board that's open is always in the address, as #board:<id>, so that it's a link to it.
 * A command puts things on a board through assetcraft, which keeps them as what it `wants`, and they're put on here once it's open.
 */
import * as api from "./api.ts";
import { close, editObject, editScene } from "./editor.ts";
import { follow, goalOf } from "./links.ts";
import { haveSelected } from "./scene.ts";
import { fit, layoutOf, quiet, refreshed, set, useCanvas, type Away, type Editing } from "./store.ts";

const now = useCanvas.getState;
/* The board that's always there, first, and called Main, as assetcraft/canvas/boards.py has it. It's never closed, renamed or moved. */
export const MAIN = "main";

/* As assetcraft/canvas/boards.py has it: the same name is the same board, and a character that an address can't have is in it by its number. */
export const idOf = (name: string) =>
  name
    .normalize("NFC")
    .toLowerCase()
    .replace(/[\u0080-\u{10ffff}]/gu, (c) => `-${c.codePointAt(0)!.toString(16)}-`)
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "") || "board";

/* This, or the first of "<this> 2", "<this> 3" and on that no board is called, or has the ID of. */
export function freeName(boards: api.Board[], base: string): string {
  for (let n = 1; ; n++) {
    const name = n === 1 ? base : `${base} ${n}`;
    if (!boards.some((b) => b.name === name || b.id === idOf(name))) return name;
  }
}

/* The board that an address is to. */
export const boardIn = (hash: string) => /^#board:([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(hash)?.[1] ?? null;

/* What was open is kept with its board, to come back to. */
function leave() {
  const { board, layout, flow, past, selected, editing } = now();
  if (!board) return;
  const view = flow?.getViewport();
  set((s) => ({
    boards: s.boards.map((b) => (b.id === board ? { ...b, layout, view } : b)),
    away: { ...s.away, [board]: { past, selected, editing } },
  }));
  void api.saveBoard({ id: board, layout, view }).catch(() => {});
  if (editing) close();
}

function reopen(editing: Editing) {
  if (editing.object) editObject(editing.object, editing.shows ?? undefined, editing);
  else if (editing.scene) editScene(editing.scene, editing.from, editing.step ?? null);
}

/* Open this board, as it was left. Returns whether there's one like that. */
// docqet:implements capability:compare-assets-on-boards
export function toBoard(id: string): boolean {
  const board = now().boards.find((b) => b.id === id);
  if (!board) return false;
  if (now().board !== id) {
    leave();
    quiet();
    const away: Away = now().away[id] ?? { past: [], selected: [], editing: null };
    set({ board: id, layout: layoutOf(board), past: away.past, selected: away.selected, missing: "" });
    haveSelected();
    if (board.view) void now().flow?.setViewport(board.view);
    else requestAnimationFrame(() => fit(2));
    if (away.editing) reopen(away.editing);
  }
  history.replaceState(null, "", `#board:${id}`);
  sessionStorage.setItem("board", id); // what this tab goes back to, when it's opened again without a link
  void take();
  return true;
}

/* What was taken of what a board wanted, which assetcraft can still say it wants until it has been told. */
const taking = new Map<string, Set<string>>();

/* Put on what a command showed on the board that's open, and have it seen. */
async function take() {
  const { board, boards } = now();
  const mine = boards.find((b) => b.id === board);
  const wants = (mine?.wants ?? []).filter((to) => !taking.get(board)?.has(to));
  if (!mine || (!wants.length && !mine.fresh)) return;
  taking.set(board, new Set([...(taking.get(board) ?? []), ...wants]));
  set((s) => ({ boards: s.boards.map((b) => (b.id === board ? { ...b, wants: [], fresh: false } : b)) }));
  if (wants.length) {
    // What was only just made can still be missing from what the page knows.
    if (wants.some((to) => !goalOf(now().things, to))) await refreshed().catch(() => {});
    if (now().board === board) follow(wants);
  }
  await api.saveBoard({ id: board, took: wants, seen: true }).catch(() => {});
  for (const to of wants) taking.get(board)?.delete(to);
}

/* Another number after each change of this page's to which boards there are, and their names and order. */
let changes = 0;
const changed = () => changes++;

/* The boards as assetcraft has them now, after a command or another tab changed them. What's open here stays as it is here. What was
asked for before this page changed them is from before that, and another answer comes after it. */
export async function came() {
  const at = changes;
  const { boards } = await api.getBoards();
  if (at !== changes) return;
  const { board, layout } = now();
  set({ boards: boards.map((b) => (b.id === board ? { ...b, layout } : b)) });
  if (!boards.some((b) => b.id === board)) return opened(); // another tab closed it
  void take();
}

/* The board in the address, or the one this tab had open, or the first. There's always one. */
export function opened() {
  const asked = boardIn(location.hash);
  if (!now().boards.length) set({ boards: [{ id: MAIN, name: "Main" }] }); // assetcraft always has it, but for a page from before
  if (asked && toBoard(asked)) return;
  const before = sessionStorage.getItem("board");
  if (!(before && toBoard(before))) toBoard(now().boards[0].id);
  if (asked) set({ missing: `board:${asked}` });
}

/* A new board beside the one that's open, with nothing on it unless it's a copy of another. Returns its ID. */
export function startBoard(name = freeName(now().boards, "Board"), from?: api.Board): string {
  changed();
  const after = now().board;
  const board: api.Board = { id: idOf(name), name, layout: from?.layout, view: from?.view };
  set((s) => {
    const at = s.boards.findIndex((b) => b.id === after) + 1 || s.boards.length;
    return { boards: [...s.boards.slice(0, at), board, ...s.boards.slice(at)] };
  });
  void api.saveBoard({ ...board, start: true, after }).catch(() => {});
  toBoard(board.id);
  return board.id;
}

/* What + does: a board with nothing on it, with its name to write. */
export const newBoard = () => set({ renaming: startBoard() });

export function copyBoard(id: string) {
  const { boards, board, layout, flow } = now();
  const from = boards.find((b) => b.id === id);
  if (!from) return;
  startBoard(freeName(boards, `${from.name} copy`), id === board ? { ...from, layout, view: flow?.getViewport() } : from);
}

/* Its ID stays, so that links to it go on working. A name that's nothing leaves it as it was. */
export function renameBoard(id: string, name: string) {
  const to = id === MAIN ? "" : name.trim();
  changed();
  set((s) => ({ renaming: null, boards: to ? s.boards.map((b) => (b.id === id ? { ...b, name: to } : b)) : s.boards }));
  if (to) void api.saveBoard({ id, name: to }).catch(() => {});
}

/* Close these, which Undo in what says so brings back. When the one that's open is among them, the one beside it is opened. */
export function closeBoards(all: string[]) {
  const ids = all.filter((id) => id !== MAIN);
  const { boards, board, layout, flow } = now();
  const going = boards.filter((b) => ids.includes(b.id)).map((b) => (b.id === board ? { ...b, layout, view: flow?.getViewport() } : b));
  if (!going.length) return;
  changed();
  const first = boards.indexOf(boards.find((b) => b.id === going[0].id)!);
  const left = boards.filter((b) => !ids.includes(b.id));
  set({ closed: { boards: going, after: left.filter((b) => boards.indexOf(b) < first).at(-1)?.id ?? "" } });
  if (ids.includes(board)) {
    const next = left.find((b) => boards.indexOf(b) > first) ?? left.at(-1);
    if (now().editing) close();
    set({ board: "" }); // it's going, so nothing of it is kept
    toBoard(next?.id ?? MAIN);
  }
  set((s) => ({ boards: s.boards.filter((b) => !ids.includes(b.id)), away: Object.fromEntries(Object.entries(s.away).filter(([id]) => !ids.includes(id))) }));
  for (const id of ids) void api.closeBoard(id).catch(() => {});
}

/* What was closed last, back where it was, with what commands showed on it, so that what they make next goes on it again. */
export function bringBack() {
  const { closed } = now();
  if (!closed) return;
  changed();
  set((s) => {
    const at = s.boards.findIndex((b) => b.id === closed.after) + 1;
    const back = closed.boards.filter((b) => !s.boards.some((one) => one.id === b.id));
    return { closed: null, boards: [...s.boards.slice(0, at), ...back, ...s.boards.slice(at)] };
  });
  let after = closed.after;
  for (const b of closed.boards) {
    void api.saveBoard({ ...b, start: true, after }).catch(() => {});
    after = b.id;
  }
  toBoard(closed.boards[0].id);
}

/* Where a tab was dragged to, among the others. */
export function moveBoard(id: string, at: number) {
  const { boards } = now();
  const [from, to] = [boards.findIndex((b) => b.id === id), Math.max(1, at)]; // after Main
  if (from < 1 || from === to) return;
  changed();
  const rest = boards.filter((b) => b.id !== id);
  set({ boards: [...rest.slice(0, to), boards[from], ...rest.slice(to)] });
  void api.orderBoards(now().boards.map((b) => b.id)).catch(() => {});
}
