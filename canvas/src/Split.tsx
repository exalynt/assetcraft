/* Between the picture in the editor and the lines under it. It's dragged to give one of them more room, and stays there whatever is opened. */
import { useRef, type CSSProperties, type KeyboardEvent, type PointerEvent } from "react";
import { keepGuides, LINES, shared, useGuides } from "./guides.ts";

/* For what's under the picture. It's as high whatever is in it, so that nothing moves when a step or a state is opened. */
export const useUnder = (): CSSProperties => ({ flexBasis: `${useGuides((s) => s.lines)}%` });

const STEP = 24; // screen pixels, with the arrow keys

function sizesOf(split: HTMLElement) {
  const work = split.parentElement!;
  const high = (of: string) => work.querySelector<HTMLElement>(of)?.offsetHeight ?? 0;
  return { lines: high(".under"), picture: high(".viewer"), all: work.offsetHeight };
}

export function Split() {
  const from = useRef<{ y: number; is: ReturnType<typeof sizesOf> } | null>(null);
  const share = useGuides((s) => s.lines);
  const move = (e: PointerEvent) => {
    const start = from.current;
    if (start) useGuides.setState({ lines: shared(start.is.lines, start.is.picture, start.y - e.clientY, start.is.all) });
  };
  const end = () => {
    if (from.current) keepGuides();
    from.current = null;
  };
  const key = (e: KeyboardEvent<HTMLElement>) => {
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    const { lines, picture, all } = sizesOf(e.currentTarget);
    keepGuides({ lines: shared(lines, picture, e.key === "ArrowUp" ? STEP : -STEP, all) });
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <div
      role="separator"
      tabIndex={0}
      aria-orientation="horizontal"
      aria-label="Between the picture and the lines. Move it with the arrow keys"
      aria-valuenow={Math.round(share)}
      className="split"
      data-tip="Drag it for a larger picture or more lines. Double-click it to put it back"
      onPointerDown={(e) => {
        if (e.button) return;
        e.currentTarget.setPointerCapture(e.pointerId);
        from.current = { y: e.clientY, is: sizesOf(e.currentTarget) };
      }}
      onPointerMove={move}
      onPointerUp={end}
      onPointerCancel={end}
      onDoubleClick={() => keepGuides({ lines: LINES })}
      onKeyDown={key}
    />
  );
}
