/* How large the picture in the editor is, and what's in the middle of it. It knows nothing of React or the page. */
import type { Area } from "./player.ts";

/* Only whole steps, as on the canvas, but larger, to see where each pixel goes. */
const STEPS = [0.125, 0.25, 0.5, 1, 2, 3, 4, 5, 6, 8, 12, 16];
const LARGEST = 6; // that it is by itself
const BESIDE = 48; // screen pixels around it then

/* `zoom` is how large a pixel of the art is, and `x` and `y` are what's in the middle of the room, in the art's pixels. So it stays there when the room changes. */
export type View = { zoom: number; x: number; y: number };
type Pair = [number, number];

/* All of this, as large as it goes. */
export function fitted({ x, y, w, h }: Area, [wide, high]: Pair): View {
  const fits = Math.max(0.01, Math.min((wide - BESIDE) / w, (high - BESIDE) / h));
  return { zoom: fits >= 1 ? Math.min(LARGEST, Math.floor(fits)) : 1 / Math.ceil(1 / fits), x: x + w / 2, y: y + h / 2 };
}

/* The next step, or null at the end. Out goes a little further than all of it, so that something can be put outside. */
export function stepFrom(zoom: number, by: 1 | -1, fit: number): number | null {
  const least = Math.min(1, fit / 2);
  return (by > 0 ? STEPS.find((z) => z > zoom + 0.001) : STEPS.findLast((z) => z < zoom - 0.001 && z >= least)) ?? null;
}

/* At another zoom, with what's at this place still there. The place is in screen pixels from the middle of the room. */
export const zoomedTo = ({ zoom, x, y }: View, to: number, [dx, dy]: Pair = [0, 0]): View => ({
  zoom: to,
  x: x + dx / zoom - dx / to,
  y: y + dy / zoom - dy / to,
});

/* Moved by so many screen pixels. */
export const movedBy = (view: View, dx: number, dy: number): View => ({ ...view, x: view.x - dx / view.zoom, y: view.y - dy / view.zoom });

/* The middle is always somewhere in this, so that it can't be lost. */
export const heldIn = (view: View, { x, y, w, h }: Area): View => ({
  ...view,
  x: Math.min(x + w, Math.max(x, view.x)),
  y: Math.min(y + h, Math.max(y, view.y)),
});
