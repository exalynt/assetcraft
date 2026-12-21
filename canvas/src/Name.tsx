/* What a thing is called, under it on the canvas, with the button that shows what it's made of. */
import type { ReactNode } from "react";
import { Line } from "./kinds.tsx";
import { countOf, isInside, nameOf, shortOf } from "./layout.ts";
import { expand, useCanvas } from "./store.ts";
import type { Thing } from "./types.ts";

export function Name({ path, thing, strong, icon, children }: { path: string; thing: Thing; strong: boolean; icon: ReactNode; children?: ReactNode }) {
  const count = useCanvas((s) => countOf(s.things, thing, s.layout.show));
  const open = useCanvas((s) => !!s.layout.opened[path]);
  return (
    <div className={`label${strong ? " strong" : ""}${isInside(path) ? " inside" : ""}`}>
      {icon}
      {isInside(path) ? shortOf(thing) : nameOf(thing)}
      {children}
      {count > 0 && (
        <button
          type="button"
          className="more nodrag nopan"
          aria-expanded={open}
          aria-label={`${open ? "Collapse" : "Expand"} ${nameOf(thing)}`}
          title={open ? "Collapse it" : "Expand it, to see what it's made of"}
          onClick={(e) => {
            e.stopPropagation();
            expand([path], !open);
          }}
        >
          {count}
          <Line name="turn" size={13} />
        </button>
      )}
    </div>
  );
}
