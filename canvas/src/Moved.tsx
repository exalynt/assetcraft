/* A row of the list at the left of the editor that's dragged up or down among the others, or moved with the arrow keys. */
import type { KeyboardEvent, ReactNode } from "react";
import { Line } from "./kinds.tsx";
import { useSlide } from "./Timeline.tsx";

const HIGH = 48; // of a row, in screen pixels. As in style.css

/* It's the `n`th of so many, and `to` puts it where another one is. */
type MovedProps = { n: number; count: number; name: string; to: (n: number) => Promise<unknown>; children: ReactNode };

export function Moved({ n, count, name, to, children }: MovedProps) {
  const target = (by: number) => Math.min(count - 1, Math.max(0, n + by));
  const go = (by: number) => (target(by) === n ? undefined : to(target(by)));
  const { by, grab } = useSlide(HIGH, go, () => {}, count > 1, true);
  const key = (e: KeyboardEvent) => {
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    e.preventDefault();
    e.stopPropagation();
    void go(e.key === "ArrowUp" ? -1 : 1);
  };
  return (
    <div className={`moved${by ? " moving" : ""}`} style={by ? { translate: `0 ${(target(by) - n) * HIGH}px` } : undefined}>
      {count > 1 && (
        <button type="button" className="grip" aria-label={`Move ${name} with the arrow keys`} data-tip="Drag it up or down" onKeyDown={key} {...grab}>
          <Line name="grip" size={18} />
        </button>
      )}
      {children}
    </div>
  );
}
