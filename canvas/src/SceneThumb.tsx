/* A small picture of a scene or a state, for wherever they're listed. */
import { useEffect, useRef } from "react";
import { Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { allThere, areaOf, draw } from "./pictures.ts";
import { cellsAt, telling } from "./player.ts";
import type { Scene, State } from "./types.ts";

const SIZE = 32;

/* How a scene starts. Of a state, its object at a moment that tells it from the others. Or an icon while nothing of that is made. */
export function SceneThumb({ scene }: { scene: Scene | State }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const state = isState(scene);
  const { size, still, script, objects } = scene.newest;
  const tracks = state ? script?.tracks : still;
  const drawn = !!size && !!tracks?.some((t) => t.file);
  const lead = state ? objects?.[0]?.shows : null;
  const t = state && script ? telling(script) : 0;
  useEffect(() => {
    let left = false;
    if (drawn)
      void allThere(tracks!).then(() => {
        const ctx = !left && canvas.current?.getContext("2d");
        if (!ctx) return;
        const cells = cellsAt(tracks!, t);
        const { x, y, w, h } = (lead && areaOf(cells.filter((c) => c.track.asset === lead))) || { x: 0, y: 0, w: size[0], h: size[1] };
        const k = SIZE / Math.max(w, h);
        Object.assign(ctx.canvas, { width: w, height: h });
        Object.assign(ctx.canvas.style, { width: `${w * k}px`, height: `${h * k}px` });
        draw(
          ctx,
          cells.map((c) => ({ ...c, x: c.x - x, y: c.y - y })),
        );
      });
    return () => void (left = true);
  }, [drawn, tracks, size, lead, t]);
  return (
    <span className={`thumb${drawn ? "" : " scenic"}`}>
      {drawn ? <canvas ref={canvas} aria-hidden="true" width={1} height={1} /> : <Line name={state ? "object" : "scene"} />}
    </span>
  );
}
