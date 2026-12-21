import { useMemo } from "react";
import { useViewportStore } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { here, levelsOf, type Level } from "./layout.ts";
import { undo } from "./scene.ts";
import { expandTo, fit, removeAll, tidy, useCanvas, zoomBy } from "./store.ts";
import { zoomName } from "./zoom.ts";

export function Tools() {
  const layout = useCanvas((s) => s.layout);
  const things = useCanvas((s) => s.things);
  const past = useCanvas((s) => s.past.length);
  const on = here(things, layout);
  return (
    <div role="group" aria-label="Canvas tools" className="tools">
      <button type="button" className="tool square" aria-label="Undo" data-tip="Undo (Ctrl+Z)" onClick={undo} disabled={!past}>
        <Line name="undo" size={19} />
      </button>
      <span className="rule" />
      <button type="button" className="tool" data-tip="Line everything up" disabled={!on.length} onClick={tidy}>
        Tidy
      </button>
      <button type="button" className="tool" data-tip="Remove everything from the canvas" disabled={!Object.keys(layout.pos).length} onClick={removeAll}>
        Remove all
      </button>
      <OpenTo />
      <span className="rule" />
      <button type="button" className="tool square" aria-label="Zoom out" onClick={() => zoomBy(-1)}>
        <Line name="minus" />
      </button>
      <ZoomNow />
      <button type="button" className="tool square" aria-label="Zoom in" onClick={() => zoomBy(1)}>
        <Line name="plus" />
      </button>
      <button type="button" className="tool" onClick={() => fit()}>
        Fit
      </button>
    </div>
  );
}

const NAMED: Record<Level, string> = { scene: "Scenes", object: "Objects", state: "States", part: "Parts" };

/* How far everything on the canvas is open. */
function OpenTo() {
  const things = useCanvas((s) => s.things);
  const layout = useCanvas((s) => s.layout);
  const { levels, at } = useMemo(() => levelsOf(things, layout), [things, layout]);
  if (!levels.length) return null;
  return (
    <>
      <span className="rule" />
      <div role="group" aria-label="Open everything to" className="switch">
        <span className="to">Open to</span>
        {levels.map((level) => (
          <button key={level} type="button" className="tool" aria-pressed={level === at} onClick={() => level !== at && expandTo(level)}>
            {NAMED[level]}
          </button>
        ))}
      </div>
    </>
  );
}

function ZoomNow() {
  const zoom = useViewportStore((s) => s.transform[2]);
  return <span className="zoom">{zoomName(zoom)}</span>;
}
