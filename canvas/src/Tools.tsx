import { useViewportStore } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { here, moves, waysToSort, type Show } from "./layout.ts";
import { fit, sheets, show, tidy, undo, useCanvas, zoomBy } from "./store.ts";

const SHOWS: { show: Show; name: string; title: string }[] = [
  { show: "all", name: "All", title: "Everything there is" },
  { show: "working", name: "Working on", title: "What has drafts, beside the published one if there is one" },
  { show: "published", name: "Published", title: "What's published, as the project has it" },
];

export function Tools() {
  const game = useCanvas((s) => s.game);
  const layout = useCanvas((s) => s.layout);
  const entries = useCanvas((s) => s.entries);
  const past = useCanvas((s) => s.past.length);
  const moving = here(entries, layout).filter(moves);
  const open = moving.length > 0 && moving.every((e) => layout.sheet[e.id]);
  const way = game && waysToSort(game).find((w) => w.by === layout.by);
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
      <button type="button" className="tool" onClick={tidy}>
        Tidy by {way?.name.toLowerCase() ?? "object"}
      </button>
      <button
        type="button"
        className="tool"
        aria-pressed={open}
        disabled={!moving.length}
        onClick={() =>
          sheets(
            moving.map((e) => e.id),
            !open,
          )
        }
      >
        Sprite sheets
        <span aria-hidden="true" className="knob" />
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
