/* A small picture without the empty room around it, for wherever things are listed. */
import { useEffect, useRef, useState } from "react";
import { useSeen } from "./here.ts";
import { allThere, areaOf, draw, hereOf, usedIn, type Here } from "./pictures.ts";
import { cellsAt, pointAt, type Area } from "./player.ts";
import { useCanvas } from "./store.ts";
import type { Track } from "./types.ts";

/* As large as this fits, by whole steps when it's larger than it is. */
export function scaled(ctx: CanvasRenderingContext2D, { w, h }: Area, size: [number, number], most = 4) {
  const fits = Math.min(size[0] / w, size[1] / h);
  const k = fits > 1 ? Math.min(most, Math.floor(fits)) : fits;
  if (ctx.canvas.width !== w || ctx.canvas.height !== h) Object.assign(ctx.canvas, { width: w, height: h });
  Object.assign(ctx.canvas.style, { width: `${w * k}px`, height: `${h * k}px`, imageRendering: k < 1 ? "auto" : "pixelated" });
}

const moved = (tracks: Track[], t: number, { x, y }: Area) => cellsAt(tracks, t).map((c) => ({ ...c, x: c.x - x, y: c.y - y }));

/*
 * All of these at this moment, around the asset that it's about when there's one. What's tiny is made larger by whole steps, so that it can be seen.
 * Each needs its whole sheet, however small it's shown, so it's only asked for once it's in sight.
 */
export function Crop({ tracks, t, of, whole, size }: { tracks: Track[]; t: number; of?: string | null; whole: [number, number]; size: number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const seen = useSeen(canvas);
  const gone = useCanvas((s) => s.gone);
  const [here, setHere] = useState<Here>("waiting");
  const [wide, high] = whole;
  useEffect(() => {
    if (!seen) return;
    let left = false;
    void allThere(tracks).then(() => {
      const ctx = !left && canvas.current?.getContext("2d");
      if (!ctx) return;
      setHere(hereOf(tracks));
      const area = (of && areaOf(cellsAt(tracks, t).filter((c) => c.track.asset === of))) || { x: 0, y: 0, w: wide, h: high };
      scaled(ctx, area, [size, size]);
      draw(ctx, moved(tracks, t, area));
    });
    return () => void (left = true);
  }, [tracks, t, of, wide, high, size, seen, gone]);
  return <canvas ref={canvas} aria-hidden="true" className={here} width={1} height={1} />;
}

/* The same, around all that the asset ever takes, so that it stays where it is while it moves. It only does when it's `live`, and else is at this moment. */
export function Moving({ tracks, t, of, whole, size, live }: Parameters<typeof Crop>[0] & { live: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const seen = useSeen(canvas);
  const gone = useCanvas((s) => s.gone);
  const [here, setHere] = useState<Here>("waiting");
  const [wide, high] = whole;
  useEffect(() => {
    if (!seen) return;
    let left = false;
    let frame = 0;
    void allThere(tracks).then(() => {
      const ctx = !left && canvas.current?.getContext("2d");
      if (!ctx) return;
      setHere(hereOf(tracks));
      const lead = of ? tracks.find((track) => track.asset === of) : undefined;
      const inside = lead && usedIn(lead);
      const [x, y] = lead ? pointAt(lead, 0) : [0, 0];
      const area = inside ? { ...inside, x: x + inside.x, y: y + inside.y } : { x: 0, y: 0, w: wide, h: high };
      scaled(ctx, area, [size, size]);
      const show = (at: number) => draw(ctx, moved(tracks, at, area));
      if (!live || matchMedia("(prefers-reduced-motion: reduce)").matches) return show(t);
      const next = (now: number) => {
        show(now);
        frame = requestAnimationFrame(next);
      };
      frame = requestAnimationFrame(next);
    });
    return () => {
      left = true;
      cancelAnimationFrame(frame);
    };
  }, [tracks, t, of, wide, high, size, live, seen, gone]);
  return <canvas ref={canvas} aria-hidden="true" className={here} width={1} height={1} />;
}
