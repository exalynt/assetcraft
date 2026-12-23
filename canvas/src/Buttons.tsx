/*
 * Putting things on the canvas and taking them off looks and is called the same everywhere: a plus adds, a minus removes, and an arrow goes to
 * what's there. In a list they're round, and where there's a word with it, it's Add or Remove.
 */
import { Line } from "./kinds.tsx";
import { baseOf, laid } from "./layout.ts";
import { add, goTo, remove, useCanvas } from "./store.ts";

/* `bases` are assets, with all of their versions, or one version by its own ID. What there is of these, which of it is on the canvas by itself, and the one that's seen there, which can be on a branch of something else. */
export function useOn(bases: string[]) {
  const all = useCanvas((s) => s.things);
  const pos = useCanvas((s) => s.layout.pos);
  const mine = all.filter((e) => bases.includes(baseOf(e)) || bases.includes(e.id)).map((e) => e.id);
  const on = mine.filter((id) => pos[id]);
  const seen = useCanvas((s) => on[0] ?? mine.find((id) => laid(s.things, s.layout).paths.has(id)) ?? null);
  return { mine, on, rest: mine.filter((id) => !on.includes(id)), seen };
}

const ADD = "Add to the canvas";
const REMOVE = "Remove from the canvas";

/* For one thing: it adds it, or removes it when it's there. With `listed`, it's for those of its, which are only some of what it has. */
export function AddOrRemove({ base, name, listed }: { base: string; name: string; listed?: string[] }) {
  const { mine, on } = useOn(listed ?? [base]);
  if (!mine.length) return null;
  const isOn = on.length > 0;
  const what = listed ? `the ${listed.length} listed of ${name}` : name;
  return (
    <button
      type="button"
      className={`mark${isOn ? " off" : ""}`}
      aria-label={isOn ? `Remove ${what} from the canvas` : `Add ${what} to the canvas`}
      data-tip={listed ? `${isOn ? "Remove" : "Add"} only the ${listed.length} listed under it` : isOn ? REMOVE : ADD}
      onClick={() => (isOn ? remove(on) : add(mine))}
    >
      <Line name={isOn ? "remove" : "add"} />
    </button>
  );
}

/* For all under a heading. Some of it can be there already, so then there's both to do. */
export function AddAndRemoveAll({ bases, name }: { bases: string[]; name: string }) {
  const { on, rest } = useOn(bases);
  return (
    <span className="alls">
      {rest.length > 0 && (
        <button
          type="button"
          className="mark all"
          aria-label={`Add all of ${name} to the canvas`}
          data-tip={`Add all ${rest.length} to the canvas`}
          onClick={() => add(rest)}
        >
          <Line name="add" />
          All
        </button>
      )}
      {on.length > 0 && (
        <button
          type="button"
          className="mark all off"
          aria-label={`Remove all of ${name} from the canvas`}
          data-tip={`Remove all ${on.length} from the canvas`}
          onClick={() => remove(on)}
        >
          <Line name="remove" />
          All
        </button>
      )}
    </span>
  );
}

/* Where a click on the thing itself does something else, this goes to it, or adds it when it isn't there by itself. */
export function GoOrAdd({ base, name }: { base: string; name: string }) {
  const { mine, on } = useOn([base]);
  if (!mine.length) return null;
  const there = on.length > 0;
  return (
    <button
      type="button"
      className={`mark${there ? " go" : ""}`}
      aria-label={there ? `Go to ${name} on the canvas` : `Add ${name} to the canvas`}
      data-tip={there ? "Go to it on the canvas" : ADD}
      onClick={() => goTo(mine)}
    >
      <Line name={there ? "goto" : "add"} />
    </button>
  );
}
