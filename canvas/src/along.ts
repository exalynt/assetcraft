/* Clicking or dragging along something that's laid out by its time. `to` gets how far along that is, from 0 to 1, and how wide it all is. */
import type { PointerEvent } from "react";

export function dragsAlong(to: (share: number, wide: number) => void) {
  const go = (e: PointerEvent<HTMLElement>) => {
    const { left, width } = e.currentTarget.getBoundingClientRect();
    to(Math.max(0, Math.min(1, (e.clientX - left) / width)), width);
  };
  return {
    onPointerDown: (e: PointerEvent<HTMLElement>) => {
      if (e.button) return;
      e.currentTarget.setPointerCapture(e.pointerId);
      go(e);
    },
    onPointerMove: (e: PointerEvent<HTMLElement>) => {
      if (e.currentTarget.hasPointerCapture(e.pointerId)) go(e);
    },
  };
}
