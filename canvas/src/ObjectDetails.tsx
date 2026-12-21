/* What there is to say of an object as a whole. What it's made of is in its frame, and under it in the sidebar. */
import { Line } from "./kinds.tsx";
import { goToScene, useCanvas } from "./store.ts";
import type { Whole } from "./types.ts";

const many = (n: number, what: string) => `${n} ${what}${n === 1 ? "" : "s"}`;

export function ObjectDetails({ whole: { id, object } }: { whole: Whole }) {
  const game = useCanvas((s) => s.game!);
  const states = game.states.filter((s) => s.object === object.id);
  const assets = game.assets.filter((a) => a.object === object.id);
  const seen = game.scenes.filter((s) => s.uses.includes(object.id));
  const within = [...game.collections.filter((c) => c.id === object.collection), ...game.groups.filter((g) => object.groups.includes(g.id))];
  return (
    <>
      <h2>{object.name}</h2>
      <p className="facts called">{id}</p>
      <p>
        {many(states.length, "state")}, {many(assets.length, "asset")}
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
            <span key={c} title={c} style={{ background: c }} />
          ))}
        </div>
      )}
      {seen.length > 0 && (
        <>
          <h3>Scenes with {object.name}</h3>
          <div className="also">
            {seen.map((s) => (
              <button key={s.ref} type="button" className="do" onClick={() => goToScene(s.ref)}>
                <Line name="scene" size={17} />
                {s.name}
              </button>
            ))}
          </div>
        </>
      )}
    </>
  );
}
