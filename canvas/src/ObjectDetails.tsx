/* What there is to say of an object as a whole. What it's made of is on its branches, and under it in the sidebar. */
import { PublishReady } from "./PublishReady.tsx";
import { SeenIn } from "./SeenIn.tsx";
import { useCanvas } from "./store.ts";
import type { Whole } from "./types.ts";

const many = (n: number, what: string) => `${n} ${what}${n === 1 ? "" : "s"}`;

export function ObjectDetails({ whole: { id, object } }: { whole: Whole }) {
  const game = useCanvas((s) => s.game!);
  const states = game.states.filter((s) => s.object === object.id);
  const assets = game.assets.filter((a) => a.object === object.id);
  const seen = game.scenes.filter((s) => s.uses.includes(object.id));
  const within = game.collections.filter((c) => object.collections.includes(c.id));
  return (
    <>
      <h2>{object.name}</h2>
      <p className="facts called">{id}</p>
      <p>
        {[states.length && many(states.length, "state"), assets.length && many(assets.length, "asset")].filter(Boolean).join(", ") || "Nothing of it yet"}
        {within.length > 0 && (
          <>
            <br />
            In {within.map((one) => one.name).join(", ")}
          </>
        )}
      </p>
      {object.palette.length > 0 && object.palette.length <= 64 && (
        <div className="colors" role="group" aria-label="Its palette">
          {object.palette.map((c) => (
            <span key={c} data-tip={c} style={{ background: c }} />
          ))}
        </div>
      )}
      <PublishReady id={id} name={object.name} />
      <SeenIn title={`Scenes with ${object.name}`} scenes={seen} />
    </>
  );
}
