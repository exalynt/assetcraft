/* The round button beside something on the canvas, where its branches start. It opens them, or closes them, and says how many there are. */
import { Line } from "./kinds.tsx";
import { expand } from "./store.ts";

export function Turn({ path, name, count, open }: { path: string; name: string; count: number; open: boolean }) {
  if (!count) return null;
  return (
    <button
      type="button"
      className="turn nodrag nopan"
      aria-expanded={open}
      aria-label={`${open ? "Close" : "Open"} ${name}, ${count} in it`}
      data-tip={open ? "Close it" : "See what it's made of"}
      onClick={(e) => {
        e.stopPropagation();
        expand(path, !open);
      }}
      onDoubleClick={(e) => e.stopPropagation()}
    >
      {open ? <Line name="minus" size={14} /> : count}
    </button>
  );
}
