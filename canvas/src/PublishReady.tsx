/* For an object or a state with drafts: publish all of it that there's nothing to choose of. */
import { Line } from "./kinds.tsx";
import { set, useCanvas } from "./store.ts";

export function PublishReady({ id, name }: { id: string; name: string }) {
  const some = useCanvas((s) => s.things.some((e) => e.id === id && "hasDrafts" in e && e.hasDrafts));
  if (!some) return null;
  return (
    <div className="settle">
      <button type="button" className="do yes" onClick={() => set({ asking: { what: "publish-ready", id, name } })}>
        <Line name="check" size={17} />
        Publish what's ready
      </button>
    </div>
  );
}
