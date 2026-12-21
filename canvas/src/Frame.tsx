/* One frame of an animation, without the empty room around all of them, so that what moves in it is seen. */
import { useEffect, useRef, useState } from "react";
import { scaled } from "./Crop.tsx";
import { allThere, draw, usedIn } from "./pictures.ts";
import type { Area } from "./player.ts";
import type { Track } from "./types.ts";

/* The part of the frame that the whole animation needs, once its sheet is there. */
export function useUsed(track: Track | undefined): Area | null {
  const [found, setFound] = useState<{ track: Track; area: Area | null } | null>(null);
  useEffect(() => {
    let left = false;
    if (track) void allThere([track]).then(() => !left && setFound({ track, area: usedIn(track) }));
    return () => void (left = true);
  }, [track]);
  return found && found.track === track ? found.area : null;
}

export function Frame({ track, cell, area, size: [w, h] }: { track: Track; cell: number; area: Area; size: [number, number] }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = canvas.current!.getContext("2d")!;
    scaled(ctx, area, [w, h], 2);
    draw(ctx, [{ track: { ...track, flip: false }, cell, x: -area.x, y: -area.y }]);
  }, [track, cell, area, w, h]);
  return <canvas ref={canvas} aria-hidden="true" width={1} height={1} />;
}
