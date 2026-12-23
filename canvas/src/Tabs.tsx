/* The boards, as tabs across the top, and under them what goes for all of the one that's open. boards.ts has what's done with them. */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type HTMLAttributes, type KeyboardEvent, type PointerEvent } from "react";
import type { Board } from "./api.ts";
import { bringBack, closeBoards, copyBoard, MAIN, moveBoard, newBoard, renameBoard, toBoard } from "./boards.ts";
import { compare, MODES } from "./editor.ts";
import { Line } from "./kinds.tsx";
import { ReviewButton } from "./ReviewButton.tsx";
import { set, useCanvas } from "./store.ts";

type Menu = { id: string; x: number; y: number };

const [WIDEST, NARROWEST, PLUS, GAP] = [220, 64, 44, 2]; // screen pixels: of a tab, of + with the room around it, and between two tabs
const PULL = 4; // screen pixels that a tab is pulled before it's dragged, so that a click is never a drag

/*
 * Every tab is as wide as the others, as wide as there's room for, so that one coming or going moves the rest by the same amount, and they glide
 * there. Once one is closed with its ×, the rest keep their width until the pointer leaves them, so that the next × is under it.
 */
function useWidth(n: number) {
  const strip = useRef<HTMLDivElement>(null);
  const [room, setRoom] = useState(0);
  const [held, setHeld] = useState<number | null>(null);
  useLayoutEffect(() => {
    const el = strip.current;
    if (!el) return;
    const seen = new ResizeObserver(() => setRoom(el.clientWidth - 20)); // less the curves at either end
    seen.observe(el);
    return () => seen.disconnect();
  }, []);
  const width = Math.max(NARROWEST, Math.min(WIDEST, Math.floor((room - PLUS) / Math.max(1, n))));
  return { strip, width: held ?? width, hold: () => setHeld(held ?? width), letGo: () => setHeld(null) };
}

export function Tabs() {
  const name = useCanvas((s) => s.game?.name);
  const boards = useCanvas((s) => s.boards);
  const [menu, setMenu] = useState<Menu | null>(null);
  const { strip, width, hold, letGo } = useWidth(boards.length);
  // Those that were there when the page opened are there at once, and one that comes after that grows in.
  const [first, setFirst] = useState<string[] | null>(null);
  if (!first && boards.length) setFirst(boards.map((b) => b.id));
  const { shift, grab, pull, drop, dragged, settling } = useDrag(boards, width + GAP);
  return (
    <>
      <nav className="tabs" aria-label="Boards">
        <h1 className="named" data-tip={name}>
          {name}
        </h1>
        <div ref={strip} className="strip" style={{ "--tab": `${width}px` } as CSSProperties} onPointerLeave={letGo}>
          <div role="tablist" aria-label="Boards" className={`tablist${dragged ? " dragging" : ""}${settling ? " settling" : ""}`}>
            {boards.map((b, n) => (
              <Tab
                key={b.id}
                board={b}
                grows={!!first && !first.includes(b.id)}
                hold={hold}
                menu={(x, y) => setMenu({ id: b.id, x, y })}
                shift={shift(n, b.id)}
                dragged={dragged === b.id}
                drag={{ onPointerDown: (e) => grab(e, n, b.id), onPointerMove: pull, onPointerUp: drop, onPointerCancel: drop }}
              />
            ))}
          </div>
          <button type="button" className="new-board" aria-label="New board" data-tip="New board" onClick={newBoard}>
            <Line name="plus" size={18} />
          </button>
        </div>
      </nav>
      <Band />
      {menu && <TabMenu {...menu} done={() => setMenu(null)} />}
      <Closed />
    </>
  );
}

type Drag = { id: string; from: number; x: number; dx: number; moved: boolean };
type Handlers = Pick<HTMLAttributes<HTMLDivElement>, "onPointerDown" | "onPointerMove" | "onPointerUp" | "onPointerCancel">;

/*
 * A tab follows the pointer that drags it, and the others make room where it would go, as a browser's tabs do. They're all as wide, so where it
 * goes is how many widths it was pulled. Its new place is saved once it's let go, and just then nothing glides, since everything is where it was seen.
 */
function useDrag(boards: Board[], step: number) {
  const [drag, setDrag] = useState<Drag | null>(null);
  const [settling, setSettling] = useState(false);
  const last = boards.length - 1;
  const to = drag ? Math.max(1, Math.min(last, drag.from + Math.round(drag.dx / step))) : -1; // never before Main
  const shift = (n: number, id: string) => {
    if (!drag?.moved) return 0;
    if (id === drag.id) return drag.dx;
    if (drag.from < to && n > drag.from && n <= to) return -step;
    return to < drag.from && n >= to && n < drag.from ? step : 0;
  };
  const grab = (e: PointerEvent<HTMLDivElement>, from: number, id: string) => {
    if (e.button !== 0 || id === MAIN || (e.target as Element).closest(".shut, input")) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    setDrag({ id, from, x: e.clientX, dx: 0, moved: false });
  };
  const pull = (e: PointerEvent) => {
    if (!drag) return;
    const dx = Math.max((1 - drag.from) * step, Math.min((last - drag.from) * step, e.clientX - drag.x)); // only along the others, after Main
    setDrag({ ...drag, dx, moved: drag.moved || Math.abs(e.clientX - drag.x) > PULL });
  };
  const drop = () => {
    if (drag?.moved && to !== drag.from) {
      setSettling(true);
      moveBoard(drag.id, to);
      requestAnimationFrame(() => requestAnimationFrame(() => setSettling(false)));
    }
    setDrag(null);
  };
  return { shift, grab, pull, drop, dragged: drag?.moved ? drag.id : null, settling };
}

type TabProps = { board: Board; grows: boolean; hold: () => void; menu: (x: number, y: number) => void; shift: number; dragged: boolean; drag: Handlers };

function Tab({ board, grows, hold, menu, shift, dragged, drag }: TabProps) {
  const open = useCanvas((s) => s.board === board.id);
  const editing = useCanvas((s) => (s.board === board.id ? !!s.editing : !!s.away[board.id]?.editing));
  const renaming = useCanvas((s) => s.renaming === board.id);
  const main = board.id === MAIN; // which is always there, and can't be closed, renamed or moved
  const key = (e: KeyboardEvent) => {
    if (e.target !== e.currentTarget) return;
    if (e.key === "F2" && !main) set({ renaming: board.id });
    else if (e.key === "Enter" || e.key === " ") toBoard(board.id);
    else return;
    e.preventDefault();
  };
  return (
    <div
      role="tab"
      aria-selected={open}
      tabIndex={open ? 0 : -1}
      className={`tab${open ? " open" : ""}${main ? " main" : ""}${grows ? " grows" : ""}${dragged ? " dragged" : ""}`}
      style={shift ? { transform: `translateX(${shift}px)` } : undefined}
      {...drag}
      data-tip={renaming ? undefined : main ? board.name : `${board.name}. Double-click to rename it, or drag it to move it`}
      onClick={() => toBoard(board.id)}
      onDoubleClick={(e) => !main && !(e.target as Element).closest(".shut") && set({ renaming: board.id })}
      onContextMenu={(e) => {
        e.preventDefault();
        menu(e.clientX, e.clientY);
      }}
      onKeyDown={key}
    >
      {board.fresh && !open && <span className="changed" role="img" aria-label="New on it" />}
      {renaming ? <Rename board={board} /> : <span className="name">{board.name}</span>}
      {editing && <span className="tag">Editor</span>}
      {!main && (
        <button
          type="button"
          className="shut"
          aria-label={`Close ${board.name}`}
          data-tip="Close the board"
          onDoubleClick={(e) => e.stopPropagation()}
          onClick={(e) => {
            e.stopPropagation();
            hold();
            closeBoards([board.id]);
          }}
        >
          <Line name="close" size={14} />
        </button>
      )}
    </div>
  );
}

function Rename({ board }: { board: Board }) {
  const done = useRef(false);
  const end = (name: string | null) => {
    if (done.current) return;
    done.current = true;
    if (name === null) set({ renaming: null });
    else renameBoard(board.id, name);
  };
  return (
    <input
      className="rename"
      aria-label="The board's name"
      defaultValue={board.name}
      autoFocus
      onFocus={(e) => e.currentTarget.select()}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => e.stopPropagation()}
      onBlur={(e) => end(e.currentTarget.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter") end(e.currentTarget.value);
        else if (e.key === "Escape") end(null);
        else return;
        e.preventDefault();
      }}
    />
  );
}

/* What the right button has, on a tab. */
function TabMenu({ id, x, y, done }: Menu & { done: () => void }) {
  const boards = useCanvas((s) => s.boards);
  const menu = useRef<HTMLDivElement>(null);
  useEffect(() => {
    menu.current?.querySelector("button")?.focus();
    const away = (e: Event) => !menu.current?.contains(e.target as Node) && done();
    const key = (e: globalThis.KeyboardEvent) => e.key === "Escape" && done();
    addEventListener("pointerdown", away);
    addEventListener("keydown", key);
    return () => (removeEventListener("pointerdown", away), removeEventListener("keydown", key));
  }, [done]);
  const item = (name: string, how: () => void, disabled = false) => (
    <button
      type="button"
      role="menuitem"
      className="tool"
      disabled={disabled}
      onClick={() => {
        done();
        how();
      }}
    >
      {name}
    </button>
  );
  return (
    <div ref={menu} role="menu" aria-label="The board" className="tab-menu" style={{ left: x, top: y }}>
      {item("Rename", () => set({ renaming: id }), id === MAIN)}
      {item("Duplicate", () => copyBoard(id))}
      {item("Close", () => closeBoards([id]), id === MAIN)}
      {item("Close the other boards", () => closeBoards(boards.filter((b) => b.id !== id).map((b) => b.id)), !boards.some((b) => b.id !== id && b.id !== MAIN))}
    </div>
  );
}

/* What's closed can be had back for a moment. */
function Closed() {
  const closed = useCanvas((s) => s.closed);
  useEffect(() => {
    if (!closed) return;
    const timer = setTimeout(() => set({ closed: null }), 8000);
    return () => clearTimeout(timer);
  }, [closed]);
  if (!closed) return null;
  const [one, ...more] = closed.boards;
  return (
    <div role="status" className="closed">
      <span>Closed {more.length ? `${more.length + 1} boards` : one.name}</span>
      <button type="button" className="tool" onClick={bringBack}>
        Undo
      </button>
    </div>
  );
}

/* Under the tabs, for all of the board that's open. */
function Band() {
  const mode = useCanvas((s) => s.layout.mode);
  return (
    <div className="band">
      <div role="group" aria-label="Play every scene and state with" className="switch">
        <span className="to">Show</span>
        {MODES.map((one) => (
          <button
            key={one.mode}
            type="button"
            className="tool"
            aria-pressed={mode === one.mode}
            data-tip={`${one.about}, on this board`}
            onClick={() => mode !== one.mode && compare(one.mode)}
          >
            {one.name}
          </button>
        ))}
      </div>
      <span className="end">
        <ReviewButton />
      </span>
    </div>
  );
}
