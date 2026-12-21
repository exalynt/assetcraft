/*
 * The large picture in the editor. It starts as large as it fits, and goes by whole steps, so that a pixel of the art is as large as the one beside it.
 * As on the canvas, Ctrl and the wheel zoom, and the wheel by itself moves it. So does dragging it anywhere but on something that can be moved.
 */
import {
  useEffect,
  useEffectEvent,
  useLayoutEffect,
  useRef,
  useState,
  type CSSProperties,
  type MouseEvent,
  type PointerEvent,
  type ReactNode,
  type RefObject,
} from "react";
import { dragsAlong } from "./along.ts";
import { Wave } from "./Frames.tsx";
import { Grid, GuideTools } from "./Guides.tsx";
import { KINDS, Line } from "./kinds.tsx";
import { allThere, usedIn } from "./pictures.ts";
import { pointAt, type Area } from "./player.ts";
import { playAt, useScene } from "./scene.ts";
import { Screen } from "./Screen.tsx";
import { Sign } from "./Sign.tsx";
import { useCanvas } from "./store.ts";
import type { Entry, Played } from "./types.ts";
import { fitted, heldIn, movedBy, stepFrom, zoomedTo, type View } from "./zoom.ts";

/* How much room there is in something, in screen pixels. */
export function useRoom<T extends HTMLElement>(): [RefObject<T | null>, [number, number]] {
  const ref = useRef<T>(null);
  const [room, setRoom] = useState<[number, number]>([0, 0]);
  useLayoutEffect(() => {
    const el = ref.current!;
    const measure = () => setRoom([el.clientWidth, el.clientHeight]);
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  return [ref, room];
}

/* What's drawn anywhere in a state while it plays, without the empty room around it. Null until its pictures are here. */
function useDrawn(id: string, played: Played): Area | null {
  const [drawn, setDrawn] = useState<{ id: string; area: Area } | null>(null);
  const had = drawn?.id === id;
  useEffect(() => {
    if (had || !played.size) return;
    let left = false;
    const [w, h] = played.size;
    const tracks = played.script?.tracks ?? played.still ?? [];
    void allThere(tracks).then(() => {
      if (left) return;
      const areas = tracks.flatMap((track) => {
        const [area, [x, y]] = [usedIn(track), pointAt(track, 0)];
        return area?.w ? [{ ...area, x: x + area.x, y: y + area.y }] : [];
      });
      setDrawn({ id, area: areas.length ? around(areas) : { x: 0, y: 0, w, h } });
    });
    return () => void (left = true);
  }, [id, played, had]);
  return had ? drawn.area : null;
}
const around = (areas: Area[]): Area => {
  const [x, y] = [Math.min(...areas.map((a) => a.x)), Math.min(...areas.map((a) => a.y))];
  return { x, y, w: Math.max(...areas.map((a) => a.x + a.w)) - x, h: Math.max(...areas.map((a) => a.y + a.h)) - y };
};

export function Viewer({ id, name, played }: { id: string; name: string; played: Played }) {
  const [ref, room] = useRoom<HTMLDivElement>();
  const entry = useCanvas((s) => s.entries.find((e) => e.id === id));
  const drawn = useDrawn(id, played);
  const [w, h] = room;
  return (
    <div ref={ref} className={`viewer${id.startsWith("scene:") ? " of-scene" : ""}`}>
      {w > 0 && h > 0 && played.size && drawn ? (
        <Large key={id} id={id} name={name} played={played} size={played.size} drawn={drawn} room={[w, h]} />
      ) : entry?.item.sound ? (
        <Waves entry={entry} />
      ) : (
        played.size && <Sign here="waiting" />
      )}
    </div>
  );
}

/* A sound that's open by itself, which plays from wherever its waveform is clicked. */
function Waves({ entry }: { entry: Entry }) {
  const length = entry.item.sound!.seconds * 1000;
  const along = useScene((s) => Math.min(100, ((s.t ?? 0) / length) * 100));
  return (
    <div className="heard along" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties} {...dragsAlong((share) => playAt(share * length))}>
      <Wave entry={entry} />
      <span className="head" style={{ animation: "none", width: `${along}%` }} />
    </div>
  );
}

type Shows = { id: string; name: string; played: Played; size: [number, number]; drawn: Area; room: [number, number] };

const FAR = 3; // screen pixels that a click can move

/*
 * A scene ends at its sides. A state is only as large as what's in it, and gets larger when a piece is moved out of that, so what leads it stays
 * where it is then.
 */
function Large({ id, name, played, size, drawn, room }: Shows) {
  const scene = id.startsWith("scene:");
  const feet = played.objects?.[0]?.at ?? [0, 0];
  const [first] = useState({ drawn, feet });
  /* Null for as long as it's shown as large as it fits, also when there's more room. */
  const [own, setOwn] = useState<View | null>(null);
  const fit = fitted(scene ? { x: 0, y: 0, w: size[0], h: size[1] } : first.drawn, room);
  const by = scene ? [0, 0] : [first.feet[0] - feet[0], first.feet[1] - feet[1]];
  const all: Area = { x: by[0], y: by[1], w: size[0], h: size[1] };
  const view = heldIn(own ?? fit, all);
  const { zoom } = view;
  const corner: [number, number] = [Math.round(room[0] / 2 - (view.x - by[0]) * zoom), Math.round(room[1] / 2 - (view.y - by[1]) * zoom)];
  /* What of a state's surroundings can be seen from anywhere in it, so that moving it draws nothing again. */
  const more = scene ? [0, 0] : [Math.ceil(room[0] / 2 / zoom) + 1, Math.ceil(room[1] / 2 / zoom) + 1];
  const go = (to: View) => setOwn(heldIn(to, all));
  const zoomBy = (step: 1 | -1, at?: [number, number]) => {
    const to = stepFrom(zoom, step, fit.zoom);
    if (to) go(zoomedTo(view, to, at));
  };
  const style = {
    left: corner[0] - more[0] * zoom,
    top: corner[1] - more[1] * zoom,
    width: size[0] + 2 * more[0],
    height: size[1] + 2 * more[1],
    transform: `scale(${zoom})`,
    "--zoom": zoom,
  } as CSSProperties & { width: number; height: number };
  return (
    <>
      <Ground view={view} go={go} zoomBy={zoomBy}>
        <div className="large" style={style}>
          <Screen
            {...{ id, name, size }}
            view={[style.width, style.height]}
            active
            moves={scene ? "objects" : id.startsWith("object:") ? "pieces" : undefined}
            origin={scene ? undefined : [more[0], more[1]]}
          />
        </div>
      </Ground>
      <Grid id={id} played={played} zoom={zoom} room={room} corner={corner} />
      <GuideTools id={id} played={played}>
        <div role="group" aria-label="Zoom" className="guide-tools">
          <button
            type="button"
            className="tool square"
            aria-label="Zoom out"
            data-tip="Zoom out (Ctrl and the wheel)"
            disabled={!stepFrom(zoom, -1, fit.zoom)}
            onClick={() => zoomBy(-1)}
          >
            <Line name="minus" size={19} />
          </button>
          <span className="zoom">{zoom < 1 ? `1/${Math.round(1 / zoom)}` : zoom}x</span>
          <button
            type="button"
            className="tool square"
            aria-label="Zoom in"
            data-tip="Zoom in (Ctrl and the wheel)"
            disabled={!stepFrom(zoom, 1, fit.zoom)}
            onClick={() => zoomBy(1)}
          >
            <Line name="plus" size={19} />
          </button>
          <button type="button" className="tool" data-tip="See all of it" disabled={!own} onClick={() => setOwn(null)}>
            Fit
          </button>
        </div>
      </GuideTools>
    </>
  );
}

type Moves = { view: View; go: (to: View) => void; zoomBy: (step: 1 | -1, at: [number, number]) => void; children: ReactNode };

/* What the picture is moved on. */
function Ground({ view, go, zoomBy, children }: Moves) {
  const ref = useRef<HTMLDivElement>(null);
  const from = useRef<{ x: number; y: number; view: View } | null>(null);
  /* Whether it was moved, so that letting go of it isn't a click on what's under it. */
  const [moving, setMoving] = useState(false);
  const moved = useRef(false);

  const zooms = useEffectEvent((e: WheelEvent) => {
    const { left, top, width, height } = ref.current!.getBoundingClientRect();
    zoomBy(e.deltaY < 0 ? 1 : -1, [e.clientX - left - width / 2, e.clientY - top - height / 2]);
  });
  const scrolls = useEffectEvent((e: WheelEvent) => {
    const [x, y] = e.shiftKey && !e.deltaX ? [e.deltaY, 0] : [e.deltaX, e.deltaY];
    go(movedBy(view, -x, -y));
  });
  useEffect(() => {
    const el = ref.current!;
    let last = 0;
    const wheel = (e: WheelEvent) => {
      e.preventDefault(); // or the browser zooms the whole page, which React's own listener can't stop
      if (from.current) return;
      if (!e.ctrlKey && !e.metaKey) return scrolls(e);
      if (e.timeStamp - last < 140) return;
      last = e.timeStamp;
      zooms(e);
    };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => el.removeEventListener("wheel", wheel);
  }, []);

  /* The picture gets this first, and says with `nodrag` that it's for something in it, as it does on the canvas. */
  const down = (e: PointerEvent) => {
    moved.current = false;
    if (e.button > 1 || (e.target as Element).closest(".nodrag")) return;
    if (e.button) e.preventDefault(); // the middle one would scroll
    from.current = { x: e.clientX, y: e.clientY, view };
  };
  const move = (e: PointerEvent<HTMLElement>) => {
    const start = from.current;
    if (!start) return;
    if (!e.buttons) return up(); // it was let go of somewhere else
    const [x, y] = [e.clientX - start.x, e.clientY - start.y];
    if (!moved.current) {
      if (Math.hypot(x, y) <= FAR) return;
      moved.current = true;
      setMoving(true);
      e.currentTarget.setPointerCapture(e.pointerId);
    }
    go(movedBy(start.view, x, y));
  };
  const up = () => {
    from.current = null;
    setMoving(false);
  };
  const click = (e: MouseEvent) => {
    if (moved.current) e.stopPropagation();
    moved.current = false;
  };
  return (
    <div
      ref={ref}
      className={`ground${moving ? " moving" : ""}`}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onClickCapture={click}
    >
      {children}
    </div>
  );
}
