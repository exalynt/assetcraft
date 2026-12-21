/* What there is to review, in one place at the top right: of the whole project on the canvas, and in the editor of the object or the scene that's in it. */
import { useMemo } from "react";
import { set, useCanvas } from "./store.ts";
import { toReview, type Of } from "./review.ts";

/* An object goes by its ID, such as toad, and a scene by its reference, such as scene:pond. With neither, it's the whole project. */
export function ReviewButton({ object, scene }: { object?: string | null; scene?: string | null }) {
  const of: Of = object ? `object:${object}` : (scene ?? null);
  const game = useCanvas((s) => s.game);
  const scenes = useCanvas((s) => s.scenes);
  const n = useMemo(() => toReview({ game, scenes }, of).length, [game, scenes, of]);
  if (!n) return null;
  return (
    <button
      type="button"
      className="review-button"
      aria-label={`Review ${n} ${n > 1 ? "changes" : "change"}`}
      onClick={() => set({ asking: { what: "review", of } })}
    >
      Review
      <Badge n={n} />
    </button>
  );
}

export const Badge = ({ n }: { n: number }) => <span className="badge">{n}</span>;
