import { useLayoutEffect, useMemo, useRef, type CSSProperties } from "react";
import { Crop } from "./Crop.tsx";
import { useHere } from "./here.ts";
import { KINDS } from "./kinds.tsx";
import { draw } from "./pictures.ts";
import { cellAt, cellsAt, trackOf } from "./player.ts";
import { Sign } from "./Sign.tsx";
import type { Entry, Track } from "./types.ts";

/*
 * One thing as it moves in the game. It fills whatever it's in. Each frame is drawn on its own, from exactly its cell of the sheet: a sheet put
 * behind a box and slid along it shows the edge of the next cell wherever the box isn't a whole number of pixels, and so does a canvas that
 * isn't cleared between frames. All of them count from the same moment, so the same thing twice is always at the same frame.
 */
export function Frames({ entry }: { entry: Entry }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const here = useHere(useMemo(() => [entry.item], [entry.item]));
  const track = useMemo(() => trackOf(entry), [entry]);
  useLayoutEffect(() => {
    if (here !== "there") return;
    const ctx = canvas.current!.getContext("2d")!;
    const { w, h } = track;
    if (ctx.canvas.width !== w || ctx.canvas.height !== h) Object.assign(ctx.canvas, { width: w, height: h });
    const total = track.every ?? 0;
    const show = (t: number) =>
      draw(
        ctx,
        cellsAt([track], t).map((c) => ({ ...c, x: 0, y: 0 })),
      );
    if (track.steps.length < 2 || !total || matchMedia("(prefers-reduced-motion: reduce)").matches) return show(0);
    let frame = 0;
    let shown = -1;
    const next = () => {
      const t = performance.now() % total;
      const cell = cellAt(track, t);
      if (cell !== shown) show(t);
      shown = cell ?? -1;
      frame = requestAnimationFrame(next);
    };
    frame = requestAnimationFrame(next);
    return () => cancelAnimationFrame(frame);
  }, [track, here]);
  return (
    <>
      <canvas ref={canvas} aria-hidden="true" className="px fill" width={1} height={1} />
      <Sign here={here} />
    </>
  );
}

/* A sound's waveform, from its middle up and down. */
export function Wave({ entry }: { entry: Entry }) {
  const { wave } = entry.item.sound!;
  return (
    <svg aria-hidden="true" className="wave" viewBox={`0 0 ${wave.length * 2} 40`} preserveAspectRatio="none">
      <path d={wave.map((v, i) => `M${i * 2 + 1} ${20 - Math.max(0.8, v * 18)}V${20 + Math.max(0.8, v * 18)}`).join("")} />
    </svg>
  );
}

/* A small still of it, for wherever it's listed. */
export function Thumb({ entry, size = 30 }: { entry: Entry; size?: number }) {
  const { item, asset } = entry;
  const tracks = useMemo(() => (item.picture ? [stillOf(entry)] : []), [entry, item]);
  if (item.sound)
    return (
      <span className="heard" style={{ "--color": KINDS[asset.type].color } as CSSProperties}>
        <Wave entry={entry} />
      </span>
    );
  return <Crop tracks={tracks} t={0} of={asset.id} whole={[item.picture!.w, item.picture!.h]} size={size} />;
}

/* An effect starts from nothing, so a still of it is from its middle. */
const stillAt = (entry: Entry) => {
  const { steps } = entry.item.picture!;
  return steps[entry.asset.type === "effect" ? Math.floor(steps.length / 3) : 0]?.[0] ?? 0;
};

const stillOf = (entry: Entry): Track => ({ ...trackOf(entry), every: null, steps: [[stillAt(entry), 1]] });
