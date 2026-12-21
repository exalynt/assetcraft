/* A small picture of a scene or a state, for wherever they're listed. */
import { Crop } from "./Crop.tsx";
import { isState } from "./layout.ts";
import { telling } from "./player.ts";
import type { Scene, State } from "./types.ts";

/* How a scene starts. Of a state, its object at a moment that tells it from the others. It's empty while nothing of that is made. */
export function SceneThumb({ scene }: { scene: Scene | State }) {
  const state = isState(scene);
  const { size, still, script, objects } = scene.newest;
  const tracks = state ? script?.tracks : still;
  return (
    <span className="thumb">
      {size && tracks?.some((t) => t.file) && (
        <Crop tracks={tracks} t={state && script ? telling(script) : 0} of={state ? objects?.[0]?.shows : null} whole={size} size={32} />
      )}
    </span>
  );
}
