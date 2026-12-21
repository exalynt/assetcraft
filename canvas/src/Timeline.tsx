/* What the editor has under the picture, the same for a scene and a state: lines with what comes on in them, and the moment that's shown over all of it. */
import { createContext, useContext, useEffect, useRef, useState, type PointerEvent, type ReactNode, type RefObject } from "react";
import { dragsAlong } from "./along.ts";
import { Icon } from "./kinds.tsx";
import { sight } from "./lanes.ts";
import type { Kind } from "./layout.ts";
import { Changed } from "./Name.tsx";
import { seek, useScene } from "./scene.ts";
import { useUnder } from "./Split.tsx";
import type { Asset, Thing } from "./types.ts";
import { useRoom } from "./Viewer.tsx";

export const NAMES = 176; // screen pixels at the left, for what each line is called. As in style.css
const SIDES = 28; // and what's free at both sides of it all
const Scroller = createContext<RefObject<HTMLDivElement | null>>({ current: null });

/* `long` is how wide the lines are, given the room there is. `at` is how far along the moment is that's shown. */
type TimelineProps = { label: string; long: (room: number) => number; at: (t: number, long: number) => number; children: (room: number) => ReactNode };

export function Timeline({ label, long, at, children }: TimelineProps) {
  const [ref, [wide]] = useRoom<HTMLDivElement>();
  const room = Math.max(0, wide - NAMES - SIDES);
  return (
    <div ref={ref} className="timeline under" style={useUnder()} role="group" aria-label={label}>
      <Scroller value={ref}>
        {room > 0 && (
          <div className="lines" style={{ width: NAMES + long(room) + SIDES }}>
            {children(room)}
            <Head at={(t) => at(t, long(room))} room={room} />
          </div>
        )}
      </Scroller>
    </div>
  );
}

/* The line over all of it. While it plays, it takes what's in sight along once it would leave it, and nothing moves when it all fits. */
function Head({ at, room }: { at: (t: number) => number; room: number }) {
  const scroller = useContext(Scroller);
  const x = useScene((s) => Math.round(at(s.t ?? 0)));
  const playing = useScene((s) => s.playing);
  const holds = useRef<number | null>(null);
  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const { left, hold } = sight(x, el.scrollLeft, room, playing ? holds.current : null);
    holds.current = playing ? hold : null;
    if (left !== el.scrollLeft) el.scrollTo({ left });
  }, [x, playing, room, scroller]);
  return <i aria-hidden="true" className="now" style={{ left: NAMES + x }} />;
}

/* Behind the times at the top, where a click or a drag goes to any moment. `to` says which one is so many pixels from the left. */
export const Rule = ({ to }: { to: (x: number) => number }) => (
  <span aria-hidden="true" className="seeks" {...dragsAlong((share, wide) => seek(to(share * wide)))} />
);

/* Have it in sight once it's picked. */
export function useSeen(on: boolean) {
  const ref = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (on) ref.current?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [on]);
  return ref;
}

/* `of` is what it's a line of, which can have drafts, and `head` what's at its left in place of a name. The `first` stays at the top. */
type RowProps = { name?: string; kind?: Kind; of?: Thing | Asset; head?: ReactNode; high: number; first?: boolean; children: ReactNode };

export function Row({ name, kind, of, head, high, first, children }: RowProps) {
  return (
    <div className={`line-of${first ? " first" : ""}`} style={{ height: high }}>
      <div className="who">
        {head}
        {kind && <Icon of={kind} size={17} />}
        {name && (
          <span className="name" data-tip={name}>
            {name}
          </span>
        )}
        <Changed of={of} />
      </div>
      <div className="lane">{children}</div>
    </div>
  );
}

type Grabbed = { from: number; by: number };

/*
 * Dragging something sideways by whole columns, or with `down`, up and down by whole rows. `by` is how many it's away by now, and `done` is only called when it's any.
 * When that takes a moment, it stays where it was let go of until then. A click is `clicked`.
 */
export function useSlide(wide: number, done: (by: number) => Promise<unknown> | void, clicked: () => void, can: boolean, down = false) {
  const at = (e: PointerEvent) => (down ? e.clientY : e.clientX);
  const from = useRef<Grabbed | null>(null);
  const [by, setBy] = useState(0);
  const end = (go: boolean) => {
    const g = from.current;
    from.current = null;
    const takes = go && g?.by ? done(g.by) : null;
    if (takes) void takes.finally(() => !from.current && setBy(0));
    else setBy(0);
    if (go && g && !g.by) clicked();
  };
  return {
    by,
    grab: {
      onPointerDown: (e: PointerEvent) => {
        if (e.button) return;
        e.currentTarget.setPointerCapture(e.pointerId);
        from.current = { from: at(e), by: 0 };
      },
      onPointerMove: (e: PointerEvent) => {
        const g = from.current;
        if (!g || !can) return;
        g.by = Math.round((at(e) - g.from) / wide);
        setBy(g.by);
      },
      onPointerUp: () => end(true),
      onPointerCancel: () => end(false),
    },
  };
}

/* Steps with the arrow keys, which are one change once they're over. `by` is how many there are that aren't done yet. */
export function useGathered(done: (by: number) => Promise<unknown>) {
  const [by, setBy] = useState(0);
  const waits = useRef({ sum: 0, going: 0, timer: 0, done });
  useEffect(() => {
    waits.current.done = done;
  });
  const go = () => {
    const w = waits.current;
    clearTimeout(w.timer);
    if (!w.sum) return;
    const mine = w.sum;
    w.going += mine;
    w.sum = 0;
    void w.done(mine).finally(() => {
      w.going -= mine;
      setBy(w.going + w.sum);
    });
  };
  const leave = useRef(go);
  useEffect(() => {
    const last = leave.current;
    return () => last();
  }, []);
  const add = (n: number) => {
    const w = waits.current;
    w.sum += n;
    setBy(w.going + w.sum);
    clearTimeout(w.timer);
    w.timer = window.setTimeout(go, 500);
  };
  return { by, add };
}
