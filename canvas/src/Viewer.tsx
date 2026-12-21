/* The large picture in the editor. It's as large as it fits by whole steps, so that a pixel of the art is as large as the one beside it. */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type RefObject } from "react";
import { Wave } from "./Frames.tsx";
import { Grid, GuideTools } from "./Guides.tsx";
import { KINDS } from "./kinds.tsx";
import { allThere, usedIn } from "./pictures.ts";
import { pointAt, type Area } from "./player.ts";
import { Screen } from "./Screen.tsx";
import { Sign } from "./Sign.tsx";
import { useCanvas } from "./store.ts";
import type { Played } from "./types.ts";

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

const zoomFor = ([w, h]: [number, number], [wide, high]: [number, number]) => {
  const fits = Math.min(wide / w, high / h);
  return fits >= 1 ? Math.min(6, Math.floor(fits)) : 1 / Math.ceil(1 / fits);
};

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
        <div className="heard" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
          <Wave entry={entry} />
        </div>
      ) : (
        played.size && <Sign here="waiting" />
      )}
    </div>
  );
}

type Shows = { id: string; name: string; played: Played; size: [number, number]; drawn: Area; room: [number, number] };

/*
 * A scene ends at its sides. A state is only as large as what's in it, and gets larger when a piece is moved out of that, so it's in the middle once,
 * and then what leads it stays where it is.
 */
function Large({ id, name, played, size, drawn, room }: Shows) {
  const scene = id.startsWith("scene:");
  const feet = played.objects?.[0]?.at ?? [0, 0];
  const [first] = useState({ drawn, feet });
  const zoom = Math.min(zoomFor(scene ? size : [first.drawn.w, first.drawn.h], [room[0] - 48, room[1] - 48]), 6);
  const across = [Math.floor(room[0] / zoom), Math.floor(room[1] / zoom)] as [number, number];
  const { x, y, w, h } = first.drawn;
  const corner = [Math.floor((across[0] - w) / 2) - x + first.feet[0] - feet[0], Math.floor((across[1] - h) / 2) - y + first.feet[1] - feet[1]];
  const view = scene ? size : across;
  const at = scene ? [(room[0] - size[0] * zoom) / 2, (room[1] - size[1] * zoom) / 2] : [0, 0];
  const style = {
    left: Math.round(at[0]),
    top: Math.round(at[1]),
    width: view[0],
    height: view[1],
    transform: `scale(${zoom})`,
    "--zoom": zoom,
  } as CSSProperties & { left: number; top: number };
  return (
    <>
      <div className="large" style={style}>
        <Screen
          {...{ id, name, size, view }}
          active
          moves={scene ? "objects" : id.startsWith("object:") ? "pieces" : undefined}
          origin={scene ? undefined : [corner[0], corner[1]]}
        />
      </div>
      <Grid id={id} played={played} zoom={zoom} room={room} corner={scene ? [style.left, style.top] : [corner[0] * zoom, corner[1] * zoom]} />
      <GuideTools id={id} played={played} />
    </>
  );
}
