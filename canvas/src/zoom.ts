/* The steps that the canvas and the editors zoom by, how large the picture in an editor is, and what's in the middle of it. It knows nothing of React or the page. */
import type { Area } from "./player.ts";

/* Each is about a tenth more than the one before. Between whole ones, some pixels of the art are larger on the screen than others, so nothing goes there by itself. */
// prettier-ignore
const STEPS = [
  0.125, 0.14, 0.16, 0.18, 0.2, 0.22, 0.25, 0.28, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 0.9,
  1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2, 2.25, 2.5, 2.75, 3, 3.25, 3.5, 3.75,
  4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 9, 10, 11, 12, 13, 14, 15, 16,
];
const CLOSEST = 16; // in the editor, to see where each pixel goes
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

/* The next step between these two, or null at the end. */
export const nextStep = (zoom: number, by: 1 | -1, least: number, most: number): number | null =>
  (by > 0 ? STEPS.find((z) => z > zoom + 0.001 && z <= most) : STEPS.findLast((z) => z < zoom - 0.001 && z >= least)) ?? null;

/* The same in the editor. Out goes a little further than all of it, so that something can be put outside. */
export const stepFrom = (zoom: number, by: 1 | -1, fit: number) => nextStep(zoom, by, Math.min(1, fit / 2), CLOSEST);

/* What it's called on the page. */
export const zoomName = (zoom: number) => `${Math.round(zoom * 100) / 100}x`;

const ENOUGH = 8; // pixels of the wheel for a step. A notch of a mouse is far more, and fingers on a trackpad send many small ones
const LINE = 33; // pixels, for a browser that counts in lines
const APART = 40; // ms between two steps, at least

/* Which way each turn of the wheel zooms, or 0 while it's not enough for a step. */
export function wheelSteps() {
  let [sum, last, stepped] = [0, -Infinity, -Infinity];
  return ({ deltaY, deltaMode, timeStamp }: Pick<WheelEvent, "deltaY" | "deltaMode" | "timeStamp">): 1 | -1 | 0 => {
    if (timeStamp - last > 200 || sum * deltaY < 0) sum = 0;
    last = timeStamp;
    if (timeStamp - stepped < APART) return 0;
    sum += deltaMode ? deltaY * LINE : deltaY;
    if (Math.abs(sum) < ENOUGH) return 0;
    const by = sum < 0 ? 1 : -1;
    [sum, stepped] = [0, timeStamp];
    return by;
  };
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
