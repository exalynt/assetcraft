import { useViewportStore } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { countOf, here, isInside, type Show } from "./layout.ts";
import { clear, expand, fit, show, tidy, undo, useCanvas, zoomBy } from "./store.ts";

const SHOWS: { show: Show; name: string; title: string }[] = [
  { show: "all", name: "All", title: "Everything there is" },
  { show: "drafts", name: "Drafts", title: "What has drafts, beside the published one if there is one" },
  { show: "published", name: "Published", title: "What's published, as the project has it" },
];

export function Tools() {
  const layout = useCanvas((s) => s.layout);
  const things = useCanvas((s) => s.things);
  const past = useCanvas((s) => s.past.length);
  const on = here(things, layout);
  const opened = Object.keys(layout.opened).filter((path) => !isInside(path));
  const opens = on.filter((e) => countOf(things, e, layout.show) > 0).map((e) => e.id);
  return (
    <div role="group" aria-label="Canvas tools" className="tools">
      <button type="button" className="tool square" aria-label="Undo" title="Undo (Ctrl+Z)" onClick={undo} disabled={!past}>
        <Line name="undo" size={19} />
      </button>
      <span className="rule" />
      <div role="group" aria-label="Show" className="switch">
        {SHOWS.map((s) => (
          <button key={s.show} type="button" className="tool" aria-pressed={layout.show === s.show} title={s.title} onClick={() => show(s.show)}>
            {s.name}
          </button>
        ))}
      </div>
      <span className="rule" />
      <button type="button" className="tool" title="Line everything up" disabled={!on.length} onClick={tidy}>
        Tidy
      </button>
      <button
        type="button"
        className="tool"
        title={opened.length ? "Hide what everything is made of" : "Show what everything here is made of"}
        disabled={!opened.length && !opens.length}
        onClick={() => (opened.length ? expand(opened, false) : expand(opens, true))}
      >
        {opened.length ? "Collapse all" : "Expand all"}
      </button>
      <button type="button" className="tool" title="Take everything off the canvas" disabled={!Object.keys(layout.pos).length} onClick={clear}>
        Clear
      </button>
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

function ZoomNow() {
  const zoom = useViewportStore((s) => s.transform[2]);
  return <span className="zoom">{zoom < 1 ? `1/${Math.round(1 / zoom)}` : zoom}x</span>;
}
