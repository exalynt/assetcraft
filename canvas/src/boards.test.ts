import { beforeEach, describe, expect, it, vi } from "vitest";
import { asset, CROAK, game, showing, thingsOf, TOAD } from "./bog.ts";
import { empty, isScene } from "./layout.ts";
import type { Board } from "./api.ts";

const api = vi.hoisted(() => ({ getGame: vi.fn(), getBoards: vi.fn(), saveBoard: vi.fn(), closeBoard: vi.fn(), orderBoards: vi.fn() }));
vi.mock("./api.ts", () => api);
const sounds = vi.hoisted(() => ({ ready: vi.fn(), hush: vi.fn(), soundFrom: vi.fn(), balanced: vi.fn() }));
vi.mock("./sounds.ts", () => sounds);
const address = { hash: "", pathname: "/" };
const kept = new Map<string, string>();
vi.stubGlobal("window", Object.assign(globalThis, { innerWidth: 1000 }));
vi.stubGlobal("location", address);
vi.stubGlobal("history", { replaceState: (_: unknown, __: string, to: string) => (address.hash = to) });
vi.stubGlobal("sessionStorage", { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => kept.set(k, v) });
vi.stubGlobal("requestAnimationFrame", () => 0);
vi.stubGlobal("matchMedia", () => ({ matches: true }));
const { bringBack, came, closeBoards, idOf, moveBoard, newBoard, opened, renameBoard, toBoard } = await import("./boards.ts");
const { editObject } = await import("./editor.ts");
const { add, set, useCanvas } = await import("./store.ts");
const now = useCanvas.getState;

const bog = () => game([TOAD, CROAK], { scenes: [showing("pond", TOAD)] });
const things = thingsOf(bog());
const board = (id: string, more: Partial<Board> = {}): Board => ({ id, name: id.toUpperCase(), ...more });
const ids = () => now().boards.map((b) => b.id);

beforeEach(() => {
  address.hash = "";
  kept.clear();
  for (const f of Object.values(api)) f.mockReset().mockResolvedValue({ ok: true, there: true });
  api.getGame.mockResolvedValue(bog());
  set({ game: bog(), things, scenes: things.filter(isScene), layout: empty(), selected: [], editing: null, asking: null, missing: "", past: [] });
  set({ boards: [board("main"), board("a"), board("b"), board("c")], board: "", away: {}, closed: null, renaming: null });
});

// docqet:verifies capability:compare-assets-on-boards
describe("a board", () => {
  it("is what the address says, or else the one this tab had open, or the first", () => {
    address.hash = "#board:b";
    opened();
    expect([now().board, address.hash]).toEqual(["b", "#board:b"]);
    set({ board: "" });
    address.hash = "#board:gone";
    opened();
    expect([now().board, now().missing]).toEqual(["b", "board:gone"]);
  });
  it("keeps what's on it, its Undo and its editor when another is opened, and has them again on the way back", () => {
    toBoard("a");
    add([TOAD.items[0].id]);
    editObject("toad");
    toBoard("b");
    expect([now().layout.pos, now().past, now().editing, address.hash]).toEqual([{}, [], null, "#board:b"]);
    expect(api.saveBoard).toHaveBeenCalledWith(
      expect.objectContaining({ id: "a", layout: expect.objectContaining({ pos: { [TOAD.items[0].id]: expect.anything() } }) }),
    );
    toBoard("a");
    expect([Object.keys(now().layout.pos), now().past.length, now().editing?.object]).toEqual([[TOAD.items[0].id], 1, "toad"]);
  });
  it("has what a command showed on it put on once it's opened, and says so to assetcraft", async () => {
    set({ boards: [board("a"), board("b", { wants: ["toad/croak", "scene:pond"], fresh: true })] });
    toBoard("a");
    expect(now().boards[1].fresh).toBe(true);
    toBoard("b");
    await vi.waitFor(() => expect(api.saveBoard).toHaveBeenCalledWith({ id: "b", took: ["toad/croak", "scene:pond"], seen: true }));
    expect([Object.keys(now().layout.pos), now().boards[1].fresh]).toEqual([[...CROAK.items.map((i) => i.id), "scene:pond"], false]);
  });
  it("finds what a command showed that was only just made", async () => {
    const hop = asset("toad", "hop", "animation", ["hop-sheet.webp"], 64, 4);
    api.getGame.mockResolvedValue({ ...game([TOAD, CROAK, hop], { scenes: [showing("pond", TOAD)] }), stamp: "2" });
    set({ boards: [board("a", { wants: ["toad/hop"] })] });
    toBoard("a");
    await vi.waitFor(() => expect(now().selected).toEqual(["toad/hop/animation@hop-sheet.webp"]));
  });
});

describe("boards", () => {
  it("start beside the one that's open, with the name to write", () => {
    toBoard("a");
    newBoard();
    expect([ids(), now().board, now().renaming]).toEqual([["main", "a", "board", "b", "c"], "board", "board"]);
    expect(api.saveBoard).toHaveBeenCalledWith(expect.objectContaining({ id: "board", name: "Board", start: true, after: "a" }));
  });
  it("have the same ID for a name as assetcraft gives it", () => {
    const names = ["ボス", "敵", "Boss", "Pokémon", "Poke\u0301mon"];
    expect(names.map(idOf)).toEqual(["30dc-30b9", "6575", "boss", "pok-e9-mon", "pok-e9-mon"]); // as test_canvas.py has them
  });
  it("close, with the one beside it opened, and come back where they were, with what was shown on them", () => {
    const b = board("b", { shown: ["toad/croak"], at: 2 });
    set({ boards: now().boards.map((one) => (one.id === "b" ? b : one)) });
    toBoard("b");
    closeBoards(["b"]);
    expect([ids(), now().board, api.closeBoard.mock.calls]).toEqual([["main", "a", "c"], "c", [["b"]]]);
    bringBack();
    expect([ids(), now().board]).toEqual([["main", "a", "b", "c"], "b"]);
    expect(api.saveBoard).toHaveBeenCalledWith(expect.objectContaining({ id: "b", start: true, after: "a", shown: ["toad/croak"], at: 2 }));
  });
  it("aren't had back by what assetcraft said of them before they were closed", async () => {
    toBoard("a");
    let answer: (boards: { boards: Board[] }) => void = () => {};
    api.getBoards.mockReturnValue(new Promise((done) => (answer = done)));
    const coming = came();
    closeBoards(["b"]);
    answer({ boards: [board("main"), board("a"), board("b"), board("c")] });
    await coming;
    expect(ids()).toEqual(["main", "a", "c"]);
  });
  it("go where one is dragged to, and their order is saved", () => {
    moveBoard("a", 3);
    expect(ids()).toEqual(["main", "b", "c", "a"]);
    expect(api.orderBoards).toHaveBeenCalledWith(["main", "b", "c", "a"]);
  });
  it("always have Main first, which never closes, is never renamed, and has nothing put before it", () => {
    toBoard("a");
    closeBoards(["a", "b", "c", "main"]);
    moveBoard("main", 2);
    renameBoard("main", "Mine");
    expect([ids(), now().board, now().boards[0].name]).toEqual([["main"], "main", "MAIN"]);
    set({ boards: [board("main"), board("a")] });
    moveBoard("a", 0);
    expect(ids()).toEqual(["main", "a"]);
  });
});
