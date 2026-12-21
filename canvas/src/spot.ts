/* Where a tip goes, in the screen's own pixels. None of it knows about React or the page, so it can be tested by itself. */
import type { Pos, Size } from "./layout.ts";

const GAP = 8;
const EDGE = 8; // what's kept free at the sides of the window

/*
 * Under what it's about, or over it when there's no room there. In a list that would cover what comes next, so there it goes past `beside`,
 * which is where the list ends.
 */
export function spot(of: { left: number; right: number; top: number; bottom: number }, tip: Size, room: Size, beside?: number): Pos {
  const within = (at: number, size: number, all: number) => Math.round(Math.max(EDGE, Math.min(at, all - size - EDGE)));
  if (beside !== undefined && beside + GAP + tip.w + EDGE <= room.w) return { x: beside + GAP, y: within((of.top + of.bottom - tip.h) / 2, tip.h, room.h) };
  const under = of.bottom + GAP;
  const y = under + tip.h + EDGE <= room.h ? under : of.top - GAP - tip.h;
  return { x: within((of.left + of.right - tip.w) / 2, tip.w, room.w), y: within(y, tip.h, room.h) };
}
